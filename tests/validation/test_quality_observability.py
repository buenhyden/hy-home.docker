"""Static contract checks for SPEC-0203 quality telemetry."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ALLOY = ROOT / "infra/06-observability/alloy/config/config.home.alloy"
K6_DASHBOARD = ROOT / "infra/06-observability/grafana/dashboards/Infrastructure/k6.json"
GRAFANA_README = ROOT / "infra/06-observability/grafana/README.md"


class QualityObservabilityContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.config = ALLOY.read_text(encoding="utf-8")
        cls.dashboard = json.loads(K6_DASHBOARD.read_text(encoding="utf-8"))

    def test_quality_metrics_use_only_the_authenticated_receiver(self) -> None:
        receiver = self.config.index('otelcol.receiver.otlp "quality" {')
        block = self.config[receiver : self.config.index("\n}\n", receiver)]
        self.assertIn("auth     = otelcol.auth.bearer.quality.handler", block)
        self.assertIn('endpoint = "0.0.0.0:4319"', block)
        self.assertIn(
            "metrics = [otelcol.processor.transform.quality_metrics.input]", block
        )
        self.assertEqual(
            1,
            self.config.count(
                "metrics = [otelcol.processor.transform.quality_metrics.input]"
            ),
        )
        self.assertIn('filename  = "/run/secrets/quality_otlp_token"', self.config)
        default = self.config.index('otelcol.receiver.otlp "default" {')
        default_block = self.config[default : self.config.index("\n}\n", default)]
        self.assertNotIn("metrics", default_block.split("output {")[1])
        self.assertIn("traces = [otelcol.processor.batch.default.input]", default_block)
        self.assertIn("traces = [otelcol.exporter.otlp.tempo.input]", self.config)
        compose = (ROOT / "infra/06-observability/docker-compose.yml").read_text()
        self.assertNotIn(
            "4319", compose.split("    ports:")[1].split("    depends_on:")[0]
        )

    def test_metric_labels_are_allowlisted_and_required(self) -> None:
        # Rate condition, response class and producer instance must reach
        # delta-to-cumulative; unbounded names and URLs must not (SPEC-0214).
        self.assertIn(
            'keep_keys(attributes, ["project_id", "environment", "service_name", '
            '"condition", "expected_response", "method", "status", "scenario"])',
            self.config,
        )
        self.assertIn('"service.instance.id"])', self.config)
        for unbounded in ('"name"', '"url"', '"user_id"'):
            self.assertNotIn(unbounded + ",", self.config.split("keep_keys")[2])
        self.assertIn(
            'source_labels = ["project_id", "environment", "service_name"]',
            self.config,
        )
        self.assertIn(
            'regex  = "__name__|project_id|environment|service_name|instance|'
            'condition|expected_response|method|status|scenario|le|quantile"',
            self.config,
        )
        self.assertNotIn("resource_to_telemetry_conversion = true", self.config)

    def test_batches_and_remote_write_queue_are_bounded(self) -> None:
        for setting in (
            'max_stale   = "5m"',
            "max_streams = 10000",
            "send_batch_max_size = 1024",
            "max_cache_size = 2048",
            "capacity             = 5000",
            "max_shards           = 2",
            'sample_age_limit     = "5m"',
        ):
            self.assertIn(setting, self.config)
        self.assertIn('url = "http://prometheus:9090/api/v1/write"', self.config)

    def test_delta_temporality_conversion_is_explicitly_enabled(self) -> None:
        compose = (ROOT / "infra/06-observability/docker-compose.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "metrics = [otelcol.processor.deltatocumulative.quality_metrics.input]",
            self.config,
        )
        self.assertIn(
            "metrics = [otelcol.processor.batch.quality_metrics.input]",
            self.config,
        )
        self.assertIn("--stability.level=experimental", compose)

    def k6_expressions(self):
        stack = list(self.dashboard["panels"])
        while stack:
            panel = stack.pop()
            stack.extend(panel.get("panels", []))
            for target in panel.get("targets", []) or []:
                if "k6_" in target.get("expr", ""):
                    yield panel, target["expr"]

    def test_k6_dashboard_filters_every_query_by_run_identity(self) -> None:
        # The OTLP path carries the run as instance "<run_id>-a<attempt>"
        # (executor resource attributes); run_id/attempt/testid tags are
        # dropped by the bounded label allowlist (SPEC-0214).
        variables = {
            item["name"]: item
            for item in self.dashboard["templating"]["list"]
            if "name" in item
        }
        self.assertTrue({"project_id", "instance", "quantile"} <= variables.keys())
        self.assertFalse({"run_id", "attempt", "testid"} & variables.keys())
        self.assertEqual(".*", variables["instance"].get("allValue"))
        expressions = [expression for _, expression in self.k6_expressions()]
        self.assertTrue(expressions)
        for expression in expressions:
            with self.subTest(expression=expression):
                self.assertIn('project_id=~"$project_id"', expression)
                self.assertIn('instance=~"$instance"', expression)
                self.assertNotIn("run_id", expression)

    def test_k6_dashboard_shows_millisecond_trends_with_live_variables(self) -> None:
        # OTLP trends arrive as *_milliseconds histograms, so a seconds unit
        # would mislabel every latency panel by 1000x.
        text = json.dumps(self.dashboard)
        self.assertNotIn("$quantile_stat", text)
        self.assertNotRegex(text, r'"(unit|value)": "s"')

    def test_k6_dashboard_does_not_average_reported_percentiles(self) -> None:
        for _, expression in self.k6_expressions():
            with self.subTest(expression=expression):
                self.assertNotIn("avg(k6_http_req_duration_", expression)
                self.assertNotIn("_$quantile_stat", expression)
                if "_milliseconds_bucket" in expression:
                    self.assertTrue(expression.startswith("histogram_quantile("))
                    self.assertIn("sum by (le", expression)
        failed = [
            expression
            for _, expression in self.k6_expressions()
            if "k6_http_req_failed_total" in expression
        ]
        self.assertTrue(failed)
        for expression in failed:
            self.assertIn('condition="nonzero"', expression)
        requests_panel = next(
            panel
            for panel, _ in self.k6_expressions()
            if panel.get("title") == "Requests by method and status"
        )
        group_by = next(
            item
            for item in requests_panel["transformations"]
            if item["id"] == "groupBy"
        )
        fields = group_by["options"]["fields"]
        self.assertNotIn("name", fields)
        for field in ("Value #B", "Value #C", "Value #D", "Value #E"):
            self.assertEqual(["lastNotNull"], fields[field]["aggregations"])

    def test_relay_egress_network_reaches_only_alloy_internally(self) -> None:
        # A per-run relay joins this network and its run network only; being
        # internal, it gives the relay no route beyond HOME Alloy.
        root = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        block = root[root.index("  quality_otlp_net:") :].split("\n  project_net:")[0]
        self.assertIn("internal: true", block)
        self.assertIn("subnet: 10.250.17.0/24", block)
        observability = (ROOT / "infra/06-observability/docker-compose.yml").read_text(
            encoding="utf-8"
        )
        alloy = observability[observability.index("\n  alloy:") :].split(
            "\n  grafana:"
        )[0]
        self.assertIn("quality_otlp_net: {}", alloy)
        self.assertEqual(1, observability.count("quality_otlp_net: {}"))

    def test_k6_dashboard_separates_absent_from_zero(self) -> None:
        # k6 sends dropped_iterations and checks only once one occurs or a
        # check exists, so "no series" must not read as 0 or as 0% passing.
        panels = {panel["title"]: panel for panel, _ in self.k6_expressions()}
        dropped = [
            expression
            for _, expression in self.k6_expressions()
            if "k6_dropped_iterations_total" in expression
        ]
        self.assertEqual(1, len(dropped))
        self.assertIn("or (0 * sum(k6_iterations_total{", dropped[0])
        checks = panels["Checks Success Rate (aggregate individual checks)"]
        self.assertEqual(
            "No checks reported", checks["fieldConfig"]["defaults"]["noValue"]
        )

    def test_perf_results_use_rls_view_and_sql_literal_filters(self) -> None:
        dashboard = json.loads((K6_DASHBOARD.parent / "perf-results.json").read_text())
        variables = {v["name"]: v for v in dashboard["templating"]["list"]}
        self.assertEqual("datasource", variables["DS_PERF_DB"]["type"])
        self.assertEqual({}, variables["DS_PERF_DB"]["current"])
        self.assertEqual("", variables["project_id"]["current"]["value"])
        for panel in dashboard["panels"]:
            sql = panel["targets"][0]["rawSql"]
            self.assertIn("quality.run_results", sql)
            self.assertIn("LIMIT 500", sql)
            self.assertNotIn("*' IN (${project_id", sql)
            for name in ("project_id", "run_id", "attempt"):
                self.assertIn("${" + name + ":sqlstring}", sql)
            self.assertNotIn("${project_id:raw}", sql)
        queries = "\n".join(p["targets"][0]["rawSql"] for p in dashboard["panels"])
        for required in (
            "evidence_state",
            "official_verdict",
            "object_ref",
            "baseline_values",
            "baseline_run_id:sqlstring",
        ):
            self.assertIn(required, queries)

    def test_perf_datasource_example_is_not_automatically_provisioned(self) -> None:
        import yaml

        contract = (
            ROOT
            / "infra/06-observability/grafana/provisioning/contracts"
            / "perf-db.datasource.yml.example"
        )
        datasource = yaml.safe_load(contract.read_text())["datasources"][0]
        self.assertEqual("perf_db", datasource["jsonData"]["database"])
        self.assertEqual(2, datasource["jsonData"]["maxOpenConns"])
        self.assertNotEqual("datasources", contract.parent.name)
        self.assertTrue(contract.name.endswith(".example"))
        self.assertIn("PERF_DB_READER_LOGIN", datasource["user"])
        self.assertNotIn("perf_owner", contract.read_text())
        active = (contract.parent.parent / "datasources/datasource.yml").read_text()
        self.assertNotIn("perf_db", active)

    def test_synthetic_metrics_fixture_reuses_exact_bounded_source(self) -> None:
        import importlib.util

        fixture = ROOT / "examples/operations/quality-metrics"
        spec = importlib.util.spec_from_file_location(
            "metrics_acceptance", fixture / "acceptance.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        extracted = module.metrics_config(self.config)
        start = self.config.index('otelcol.processor.transform "quality_metrics" {')
        end = self.config.index(
            "/*****************************************************************", start
        )
        self.assertTrue(extracted.startswith(self.config[start:end]))
        self.assertNotIn("discovery.docker", extracted)
        self.assertNotIn("tempo", extracted)
        import yaml

        model = yaml.safe_load((fixture / "docker-compose.yml").read_text())
        self.assertTrue(model["networks"]["metrics"]["internal"])
        self.assertNotIn("volumes", model)
        self.assertNotIn("secrets", model)
        for service in model["services"].values():
            self.assertNotIn("ports", service)
            self.assertNotIn("container_name", service)
            self.assertTrue(service["read_only"])
            self.assertEqual(["ALL"], service["cap_drop"])
            self.assertIn("mem_limit", service)
            self.assertIn("cpus", service)

    def test_locust_lab_is_not_claimed_as_root_observability_coverage(self) -> None:
        readme = GRAFANA_README.read_text(encoding="utf-8")
        self.assertNotIn("| 11-quality | `locust-master` |", readme)
        self.assertNotIn("| 11-quality | `locust-worker` |", readme)
        self.assertIn("`lab-locust-master`", readme)
        self.assertIn("`lab-locust-worker`", readme)
        self.assertIn("`hy-home-infra`만 유지", readme)


HERMES_DASHBOARD = (
    ROOT / "infra/06-observability/grafana/dashboards/Applications/hermes-research.json"
)
AGENT_DASHBOARD = (
    ROOT / "infra/06-observability/grafana/dashboards/Applications/hermes-agent.json"
)
HERMES_SECRET = "hermes_otlp_token"


class HermesObservabilityContractTest(unittest.TestCase):
    """Host-run Hermes exports OTLP over an authenticated, loopback-only path."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.config = ALLOY.read_text(encoding="utf-8")
        cls.compose = (ROOT / "infra/06-observability/docker-compose.yml").read_text(
            encoding="utf-8"
        )

    def block(self, header: str) -> str:
        start = self.config.index(header)
        return self.config[start : self.config.index("\n}\n", start)]

    def test_receiver_requires_the_bearer_token_and_fans_out_by_signal(self) -> None:
        self.assertIn('filename  = "/run/secrets/hermes_otlp_token"', self.config)
        self.assertIn(
            "token = local.file.hermes_otlp_token.content",
            self.block('otelcol.auth.bearer "hermes" {'),
        )
        receiver = self.block('otelcol.receiver.otlp "hermes" {')
        self.assertIn("auth     = otelcol.auth.bearer.hermes.handler", receiver)
        self.assertIn('endpoint = "0.0.0.0:4320"', receiver)
        self.assertNotIn("grpc", receiver)
        self.assertIn("traces  = [otelcol.processor.batch.default.input]", receiver)
        self.assertIn(
            "logs    = [otelcol.processor.transform.hermes_logs.input]", receiver
        )
        self.assertIn(
            "metrics = [otelcol.processor.transform.hermes_metrics.input]", receiver
        )
        # The unauthenticated 4317/4318 receiver still carries traces only.
        default = self.block('otelcol.receiver.otlp "default" {')
        self.assertNotIn("hermes", default)
        self.assertNotIn("logs", default.split("output {")[1])

    def test_logs_reach_loki_and_metrics_are_bounded_and_identity_checked(self) -> None:
        self.assertIn(
            'set(attributes["loki.resource.labels"], "service.name")',
            self.block('otelcol.processor.transform "hermes_logs" {'),
        )
        self.assertIn(
            "forward_to = [loki.write.local_loki.receiver]",
            self.block('otelcol.exporter.loki "hermes" {'),
        )
        transform = self.block('otelcol.processor.transform "hermes_metrics" {')
        # The datapoint keep list is what reaches Prometheus: it holds the
        # bounded attribute keys hermes-otel defines per instrument.
        self.assertIn(
            'keep_keys(attributes, ["service_name", "platform", "reason", "type", "model", "provider", "token_type", "query_source", "api_mode", "cache_result", "cost_status", "tool_name", "gen_ai.tool.name", "gen_ai.operation.name", "gen_ai.provider.name", "gen_ai.request.model", "gen_ai.response.model", "gen_ai.token.type", "error.type", "error_type", "status_class", "retryable", "status", "role", "choice", "outcome", "job_kind", "blocked_reason"])',
            transform,
        )
        self.assertIn("otelcol.processor.batch.hermes_metrics.input", transform)
        self.assertIn(
            "otelcol.exporter.prometheus.hermes_metrics.input",
            self.block('otelcol.processor.batch "hermes_metrics" {'),
        )
        self.assertIn(
            "prometheus.relabel.hermes_metrics.receiver",
            self.block('otelcol.exporter.prometheus "hermes_metrics" {'),
        )
        relabel = self.block('prometheus.relabel "hermes_metrics" {')
        self.assertIn('source_labels = ["service_name"]', relabel)
        self.assertIn('regex         = "hermes-(agent|gateway|research)"', relabel)
        self.assertIn('action = "labelkeep"', relabel)
        # hermes-otel bounds each instrument to these attribute keys (dots
        # become underscores in Prometheus); anything else is dropped.
        self.assertIn(
            'regex  = "__name__|service_name|instance|platform|reason|type|model|provider|token_type|query_source|api_mode|cache_result|cost_status|tool_name|gen_ai_tool_name|gen_ai_operation_name|gen_ai_provider_name|gen_ai_request_model|gen_ai_response_model|gen_ai_token_type|error_type|status_class|retryable|status|role|choice|outcome|job_kind|blocked_reason|le|quantile"',
            relabel,
        )
        self.assertIn("max_cache_size = 2048", relabel)
        self.assertIn(
            "forward_to     = [prometheus.remote_write.local_prometheus.receiver]",
            relabel,
        )
        for unbounded in ("trace_id", "span_id", "session", "user"):
            self.assertNotIn(unbounded, relabel)

    def test_hermes_receiver_is_unpublished_with_the_secret(self) -> None:
        # The Linux Hermes loopback (127.0.0.1:4320) was removed after the
        # move to server B; only Traefik's hermes-otlp route reaches 4320.
        self.assertNotIn(":4320'", self.compose)
        self.assertNotIn("ALLOY_HERMES_OTLP_HOST_PORT", self.compose)
        self.assertIn(f"      - {HERMES_SECRET}\n", self.compose)
        root = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        self.assertIn(
            f"  {HERMES_SECRET}:\n    file: ./secrets/observability/alloy/"
            f"{HERMES_SECRET}.txt\n",
            root,
        )

    def test_secret_is_catalogued(self) -> None:
        catalog = json.loads(
            (ROOT / "infra/03-security/openbao/secret-catalog.json").read_text()
        )
        rows = [
            entry
            for entry in catalog["entries"]
            if entry.get("source_path")
            == f"secrets/observability/alloy/{HERMES_SECRET}.txt"
        ]
        self.assertEqual(["OBS-016"], [row["id"] for row in rows])
        self.assertEqual("Token", rows[0]["value_type"])

    def test_research_dashboard_keeps_only_report_panels(self) -> None:
        panels = json.loads(HERMES_DASHBOARD.read_text(encoding="utf-8"))["panels"]
        self.assertFalse([p for p in panels if p["datasource"]["uid"] != "Prometheus"])

    def test_agent_dashboard_has_the_requested_panels(self) -> None:
        dashboard = json.loads(AGENT_DASHBOARD.read_text(encoding="utf-8"))
        self.assertEqual("hyhome-hermes-agent", dashboard["uid"])
        self.assertTrue(dashboard["description"].startswith("Local dashboard"))
        panels = {p["title"]: p for p in dashboard["panels"]}
        expected = {
            "Active sessions": ("stat", "hermes_gateway_active_agents"),
            "Loop exit reasons": ("piechart", "hermes.turn.exit_reason"),
            "Cumulative cost (USD)": ("stat", "hermes_cost_usage"),
            "Tool execution latency (p95)": (
                "timeseries",
                "gen_ai_execute_tool_duration_seconds_bucket",
            ),
            "Time to first token (TTFT)": (
                "heatmap",
                "hermes_api_time_to_first_chunk_seconds_bucket",
            ),
            "Input/output token throughput": ("timeseries", "hermes_token_usage_total"),
        }
        for title, (kind, needle) in expected.items():
            with self.subTest(panel=title):
                self.assertEqual(kind, panels[title]["type"])
                exprs = json.dumps(panels[title]["targets"])
                self.assertIn(needle, exprs)
                self.assertIn(
                    "hermes-gateway" if title == "Active sessions" else "hermes-agent",
                    exprs,
                )
        self.assertIn("token_type", json.dumps(panels["Input/output token throughput"]))
        # Subscription models are not priced, so no cost series exists: show $0.
        self.assertIn("or vector(0)", json.dumps(panels["Cumulative cost (USD)"]))
        self.assertIn(
            "gen_ai_tool_name", json.dumps(panels["Tool execution latency (p95)"])
        )

    def test_agent_dashboard_has_loki_logs_and_tempo_trace_panels(self) -> None:
        panels = json.loads(AGENT_DASHBOARD.read_text(encoding="utf-8"))["panels"]
        logs = [p for p in panels if p["type"] == "logs"]
        traces = [p for p in panels if p["datasource"]["uid"] == "Tempo"]
        self.assertEqual(1, len(logs))
        self.assertEqual({"type": "loki", "uid": "Loki"}, logs[0]["datasource"])
        self.assertEqual(
            '{service_name=~"hermes-(agent|gateway)"}', logs[0]["targets"][0]["expr"]
        )
        self.assertEqual(1, len(traces))
        target = traces[0]["targets"][0]
        self.assertEqual({"type": "tempo", "uid": "Tempo"}, target["datasource"])
        self.assertEqual("traceql", target["queryType"])
        self.assertIn(
            'resource.service.name =~ "hermes-(agent|gateway)"', target["query"]
        )


OPENCLAW_ROUTE = ROOT / "infra/01-gateway/traefik/dynamic/openclaw-otlp.yml"


class K8sObservabilityContractTest(unittest.TestCase):
    """The k8s cluster's Alloy exports OTLP/HTTP with its own token (2026-12-02)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.config = ALLOY.read_text(encoding="utf-8")
        cls.compose = (ROOT / "infra/06-observability/docker-compose.yml").read_text(
            encoding="utf-8"
        )

    def block(self, header: str) -> str:
        start = self.config.index(header)
        return self.config[start : self.config.index("\n}\n", start)]

    def test_receiver_requires_its_own_token_and_fans_out_by_signal(self) -> None:
        self.assertIn('filename  = "/run/secrets/k8s_otlp_token"', self.config)
        self.assertIn(
            "token = local.file.k8s_otlp_token.content",
            self.block('otelcol.auth.bearer "k8s" {'),
        )
        receiver = self.block('otelcol.receiver.otlp "k8s" {')
        self.assertIn("auth     = otelcol.auth.bearer.k8s.handler", receiver)
        self.assertIn('endpoint = "0.0.0.0:4322"', receiver)
        self.assertNotIn("grpc", receiver)
        # Traces also carry cluster="hy-k8s" before they join the Tempo path.
        self.assertIn(
            "traces = [otelcol.processor.transform.k8s_traces.input]", receiver
        )
        traces = self.block('otelcol.processor.transform "k8s_traces" {')
        self.assertIn('set(attributes["cluster"], "hy-k8s")', traces)
        self.assertIn("traces = [otelcol.processor.batch.default.input]", traces)
        self.assertIn("otelcol.processor.transform.k8s_logs.input", receiver)
        # hy-home.k8s 2026-12-03 (revised): metrics stay on remote_write, so
        # this receiver carries traces and logs only.
        self.assertNotIn("metrics", receiver)
        self.assertNotIn('"k8s_metrics"', self.config)
        logs = self.block('otelcol.processor.transform "k8s_logs" {')
        self.assertIn('set(attributes["cluster"], "hy-k8s")', logs)
        # hy-home.k8s 2026-12-03: the current k8s log queries keep working.
        for label, attribute in (
            ("namespace", "k8s.namespace.name"),
            ("pod", "k8s.pod.name"),
            ("container", "k8s.container.name"),
            ("node", "k8s.node.name"),
        ):
            self.assertIn(
                f'set(attributes["{label}"], attributes["{attribute}"])', logs
            )
        # app, env and job come from the attributes k8s sends.
        self.assertIn(
            'set(attributes["env"], attributes["deployment.environment"])', logs
        )
        self.assertIn('set(attributes["app"], attributes["service.name"])', logs)
        self.assertIn('set(attributes["job"], "kubernetes-events")', logs)
        hinted = logs.split('"loki.resource.labels"], "', 1)[1].split('"', 1)[0]
        self.assertEqual(
            {h.strip() for h in hinted.split(",")},
            {
                "service.name",
                "cluster",
                "namespace",
                "pod",
                "container",
                "node",
                "app",
                "env",
                "job",
            },
        )
        self.assertIn(
            "forward_to = [loki.write.local_loki.receiver]",
            self.block('otelcol.exporter.loki "k8s" {'),
        )
        # The unauthenticated default receiver is unchanged.
        self.assertNotIn("k8s", self.block('otelcol.receiver.otlp "default" {'))

    def test_receiver_is_published_on_the_lan_with_its_secret(self) -> None:
        alloy = self.compose.split("      - k8s_otlp_token\n", 1)[1]
        ports = alloy.split("ports:", 1)[1].split("depends_on:", 1)[0]
        self.assertIn(
            "'${HOST_LAN_BIND_IP:-192.168.0.13}:${ALLOY_K8S_OTLP_HOST_PORT:-4322}:4322'",
            ports,
        )
        self.assertIn("      - k8s_otlp_token\n", self.compose)
        root = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        self.assertIn(
            "  k8s_otlp_token:\n    file: ./secrets/observability/alloy/k8s_otlp_token.txt\n",
            root,
        )


class OpenClawObservabilityContractTest(unittest.TestCase):
    """OpenClaw on server B exports OTLP through Traefik to an authenticated receiver."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.config = ALLOY.read_text(encoding="utf-8")
        cls.compose = (ROOT / "infra/06-observability/docker-compose.yml").read_text(
            encoding="utf-8"
        )
        cls.route = OPENCLAW_ROUTE.read_text(encoding="utf-8")

    def block(self, header: str) -> str:
        start = self.config.index(header)
        return self.config[start : self.config.index("\n}\n", start)]

    def test_receiver_requires_its_own_token_and_fans_out_by_signal(self) -> None:
        self.assertIn('filename  = "/run/secrets/openclaw_otlp_token"', self.config)
        self.assertIn(
            "token = local.file.openclaw_otlp_token.content",
            self.block('otelcol.auth.bearer "openclaw" {'),
        )
        receiver = self.block('otelcol.receiver.otlp "openclaw" {')
        self.assertIn("auth     = otelcol.auth.bearer.openclaw.handler", receiver)
        self.assertIn('endpoint = "0.0.0.0:4321"', receiver)
        self.assertNotIn("grpc", receiver)
        self.assertIn("traces  = [otelcol.processor.batch.default.input]", receiver)
        self.assertIn("otelcol.processor.transform.openclaw_logs.input", receiver)
        self.assertIn("otelcol.processor.transform.openclaw_metrics.input", receiver)
        self.assertIn(
            "forward_to = [loki.write.local_loki.receiver]",
            self.block('otelcol.exporter.loki "openclaw" {'),
        )
        relabel = self.block('prometheus.relabel "openclaw_metrics" {')
        self.assertIn('regex         = "openclaw-gateway"', relabel)
        self.assertIn("prometheus.remote_write.local_prometheus.receiver", relabel)

    def test_receiver_is_reached_only_through_the_server_b_route(self) -> None:
        # Not published on the host: Traefik reaches it on alloy_ingress_net.
        self.assertNotIn(
            ":4321", self.compose.split("ports:")[1].split("depends_on:")[0]
        )
        self.assertIn("      - openclaw_otlp_token\n", self.compose)
        root = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        self.assertIn(
            "  openclaw_otlp_token:\n    file: ./secrets/observability/alloy/openclaw_otlp_token.txt\n",
            root,
        )
        self.assertIn(
            'Host(`otlp.{{ env "DEFAULT_URL" }}`) && Method(`POST`) && (Path(`/v1/traces`) || Path(`/v1/metrics`) || Path(`/v1/logs`))',
            self.route,
        )
        self.assertIn("'{{ env \"OPENCLAW_OTLP_SOURCE_IP\" }}/32'", self.route)
        self.assertIn("- openclaw-otlp-source\n", self.route)
        self.assertIn("url: http://alloy:4321", self.route)
        traefik = (ROOT / "infra/01-gateway/traefik/docker-compose.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "OPENCLAW_OTLP_SOURCE_IP: ${OPENCLAW_OTLP_SOURCE_IP:-192.168.0.22}", traefik
        )
        self.assertIn("      alloy_ingress_net: {}", traefik)

    def test_dashboard_reads_only_the_openclaw_gateway_signals(self) -> None:
        dashboard = json.loads(
            (
                ROOT
                / "infra/06-observability/grafana/dashboards/Applications/openclaw-gateway.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual("hyhome-openclaw-gateway", dashboard["uid"])
        self.assertTrue(dashboard["description"].startswith("Local dashboard"))
        kinds = set()
        for panel in dashboard["panels"]:
            for target in panel["targets"]:
                kind = target["datasource"]["type"]
                kinds.add(kind)
                if kind == "prometheus":
                    self.assertIn('service_name="openclaw-gateway"', target["expr"])
                elif kind == "loki":
                    self.assertEqual(
                        '{service_name="openclaw-gateway"}', target["expr"]
                    )
                else:
                    self.assertIn(
                        'resource.service.name = "openclaw-gateway"', target["query"]
                    )
        self.assertEqual({"prometheus", "loki", "tempo"}, kinds)


if __name__ == "__main__":
    unittest.main()


class OtlpRouteBreakerTest(unittest.TestCase):
    """One 502 on a low-volume OTLP route tripped the shared circuit breaker
    (NetworkErrorRatio > 0.30) and answered 503 for ~30 s (SPEC-0276 TSK-0044,
    2026-12-06 03:48 UTC); the OTLP routes use the machine chain instead."""

    DYNAMIC = ROOT / "infra/01-gateway/traefik/dynamic"

    def test_otlp_routes_skip_breaker_and_standard_chain_keeps_it(self) -> None:
        import yaml

        middlewares = yaml.safe_load((self.DYNAMIC / "middleware.yml").read_text())[
            "http"
        ]["middlewares"]

        def resolved(names: list[str]) -> set[str]:
            out: set[str] = set()
            for name in names:
                local = name.removesuffix("@file")
                out.add(local)
                chain = middlewares.get(local, {}).get("chain")
                if chain:
                    out |= resolved(chain["middlewares"])
            return out

        self.assertIn(
            "req-circuit-breaker",
            middlewares["gateway-standard-chain"]["chain"]["middlewares"],
        )
        for route in ("hermes-otlp", "openclaw-otlp"):
            router = yaml.safe_load((self.DYNAMIC / f"{route}.yml").read_text())[
                "http"
            ]["routers"][route]
            chain = resolved(router["middlewares"])
            self.assertNotIn("req-circuit-breaker", chain, route)
            self.assertNotIn("req-retry", chain, route)
            self.assertIn("req-rate-limit", chain, route)
            self.assertIn(f"{route}-source", chain, route)
