"""Windows operator read-only logins on dev-pg and mng-pg (SPEC-0276 TSK-0040).

Static checks of the provisioning SQL and its one-shot Compose jobs: the
login reads only what the owner approved, every session is read-only, the
password comes from a mounted secret and PUBLIC loses CONNECT on exactly the
five operations databases that still had it.
"""

import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
MNG = ROOT / "infra/04-data/mng-db"
DEV = ROOT / "infra/04-data/dev-db"


def _sql(path):
    # Drop comments so prose never satisfies or breaks a check.
    return "\n".join(
        line
        for line in path.read_text().splitlines()
        if not line.lstrip().startswith("--")
    )


def _quoted(block):
    return set(re.findall(r"'([a-z0-9_]+)'", block))


class WindowsReaderSqlTests(unittest.TestCase):
    def test_mng_reader_reads_operations_databases_but_not_keycloak(self):
        sql = _sql(MNG / "pg/provision/windows-reader.sql")
        connect = re.search(
            r"GRANT CONNECT ON DATABASE.*?WHERE datname IN \(([^)]*)\)", sql, re.S
        )
        self.assertEqual(
            {
                "airflow",
                "app_db",
                "mlflow",
                "n8n",
                "pact_broker",
                "sonarqube",
                "superset",
            },
            _quoted(connect.group(1)),
        )
        revoke = re.search(
            r"FROM PUBLIC', datname\).*?WHERE datname IN \(([^)]*)\)", sql, re.S
        )
        self.assertEqual(
            {"airflow", "app_db", "keycloak", "n8n", "sonarqube"},
            _quoted(revoke.group(1)),
        )
        self.assertIn("GRANT pg_read_all_data TO win_ops_reader;", sql)
        self.assertNotIn("pg_write_all_data", sql)
        self.assertNotRegex(sql, r"GRANT\s+(TEMP|CREATE|ALL)")

    def test_dev_reader_reads_only_ops_flow(self):
        sql = _sql(DEV / "pg/provision/windows-reader.sql")
        self.assertEqual(
            ["opsflow_dev"], re.findall(r"GRANT CONNECT ON DATABASE (\w+)", sql)
        )
        self.assertIn("GRANT SELECT ON ALL TABLES IN SCHEMA ops_flow", sql)
        self.assertIn("FOR ROLE opsflow_owner IN SCHEMA ops_flow", sql)
        self.assertNotRegex(
            sql, r"GRANT\s+(INSERT|UPDATE|DELETE|TRUNCATE|TEMP|CREATE|ALL)"
        )
        self.assertNotRegex(
            sql, r"GRANT \w+ TO win_opsflow_reader"
        )  # no role membership

    def test_both_logins_are_bounded_read_only_and_secret_fed(self):
        for path, role, env, limit in (
            (
                MNG / "pg/provision/windows-reader.sql",
                "win_ops_reader",
                "WIN_OPS_READER_PASSWORD",
                10,
            ),
            (
                DEV / "pg/provision/windows-reader.sql",
                "win_opsflow_reader",
                "WIN_OPSFLOW_READER_PASSWORD",
                5,
            ),
        ):
            sql = _sql(path)
            with self.subTest(role=role):
                self.assertIn(f"\\getenv reader_secret {env}", sql)
                self.assertIn(
                    "NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS "
                    f"CONNECTION LIMIT {limit} ",
                    sql,
                )
                self.assertIn(
                    f"ALTER ROLE {role} SET default_transaction_read_only = on;", sql
                )
                self.assertIn("SET log_statement = 'none';", sql)
                self.assertIn("\\unset reader_secret", sql)
                self.assertNotRegex(sql, r"PASSWORD\s+'")  # never a literal
                # A READ WRITE transaction overrides the read-only default, so
                # the job fails closed if the login can create temp tables in
                # any database it can connect to (TSK-0040 negative fixture).
                self.assertIn(
                    f"has_database_privilege('{role}', datname, 'CONNECT')", sql
                )
                self.assertIn(f"has_database_privilege('{role}', datname, 'TEMP')", sql)

    def test_mng_postgres_database_loses_public_temp_but_keeps_connect(self):
        sql = _sql(MNG / "pg/provision/windows-reader.sql")
        temp_only = re.search(
            r"REVOKE TEMPORARY ON DATABASE %I FROM PUBLIC'.*?WHERE datname IN \(([^)]*)\)",
            sql,
            re.S,
        )
        self.assertIsNotNone(temp_only)
        self.assertEqual(_quoted(temp_only.group(1)), {"postgres"})


class WindowsReaderJobTests(unittest.TestCase):
    def _job(self, folder, name, secret):
        services = yaml.safe_load((folder / "docker-compose.yml").read_text())[
            "services"
        ]
        self.assertIn(name, services)
        job = services[name]
        self.assertIn(secret, job["secrets"])
        self.assertIn(f"{secret.upper()}", "".join(job["environment"].values()).upper())
        self.assertEqual(
            "/provision/windows-reader.sql", job["environment"]["PROVISION_SQL"]
        )
        self.assertNotIn("ports", job)
        return job

    def test_mng_job(self):
        job = self._job(
            MNG, "mng-pg-windows-reader-provision", "mng_pg_win_ops_reader_password"
        )
        self.assertEqual({"mng_data_net"}, set(job["networks"]))

    def test_dev_job(self):
        job = self._job(
            DEV, "dev-pg-windows-reader-provision", "dev_pg_win_opsflow_reader_password"
        )
        self.assertEqual({"dev_data_net"}, set(job["networks"]))


if __name__ == "__main__":
    unittest.main()
