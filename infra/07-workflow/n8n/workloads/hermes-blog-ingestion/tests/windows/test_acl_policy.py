import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from publisher import acl_policy as ap

USER = "S-1-5-21-111-222-333-1001"
OTHER = "S-1-5-21-111-222-333-1002"


def sddl(owner, flags, *aces):
    return f"O:{owner}G:{owner}D:{flags}" + "".join(f"({a})" for a in aces)


class ParseSddl(unittest.TestCase):
    def test_owner_aliases_and_aces(self):
        p = ap.parse_sddl(sddl("BA", "PAI", "A;OICI;FA;;;SY", f"A;OICI;FA;;;{USER}"))
        self.assertEqual(p["owner"], ap.SID_ADMINISTRATORS)
        self.assertEqual([a["trustee"] for a in p["aces"]], [ap.SID_SYSTEM, USER])
        self.assertEqual(p["dacl_flags"], "PAI")

    def test_no_dacl_section_is_none(self):
        self.assertIsNone(ap.parse_sddl(f"O:{USER}G:{USER}")["aces"])

    def test_sacl_is_not_read_as_dacl(self):
        p = ap.parse_sddl(sddl(USER, "P", f"A;;FA;;;{USER}") + "S:(AU;SA;FA;;;WD)")
        self.assertEqual(len(p["aces"]), 1)

    def test_garbage_raises(self):
        for bad in (
            "",
            None,
            "D:P(A;;FA;;;SY)",
            f"O:{USER}D:P(A;;FA;;;SY",
            f"O:{USER}D:P(A;FA)",
        ):
            with self.assertRaises(ap.SddlError):
                ap.parse_sddl(bad)


class PrivateAcl(unittest.TestCase):
    def check(self, text, **kw):
        return ap.private_acl_problems(text, USER, **kw)

    def test_account_system_admins_only_is_private(self):
        text = sddl(
            USER, "PAI", f"A;OICI;FA;;;{USER}", "A;OICI;FA;;;SY", "A;OICI;FA;;;BA"
        )
        self.assertEqual(self.check(text, require_protected=True), [])

    def test_owner_rights_placeholder_is_private(self):
        # What CPython 3.13+ os.mkdir(path, 0o700) writes.
        text = sddl(USER, "PAI", "A;OICI;FA;;;SY", "A;OICI;FA;;;BA", "A;OICI;FA;;;OW")
        self.assertEqual(self.check(text, require_protected=True), [])

    def test_every_broad_principal_is_refused(self):
        for alias in ("WD", "AU", "BU", "IU", "AN", "NU", OTHER):
            text = sddl(USER, "P", f"A;;FA;;;{USER}", f"A;;0x1200a9;;;{alias}")
            problems = self.check(text)
            self.assertTrue(problems, alias)
            self.assertIn("access granted", problems[0])

    def test_deny_entry_for_others_is_harmless(self):
        text = sddl(USER, "P", f"D;;FA;;;{OTHER}", f"A;;FA;;;{USER}")
        self.assertEqual(self.check(text), [])

    def test_foreign_owner_refused_admin_owner_only_when_elevated(self):
        text = sddl("BA", "P", f"A;;FA;;;{USER}")
        self.assertTrue(self.check(text))
        self.assertEqual(self.check(text, elevated=True), [])
        self.assertTrue(self.check(sddl(OTHER, "P", f"A;;FA;;;{USER}"), elevated=True))

    def test_null_dacl_refused(self):
        self.assertIn("NULL DACL", " ".join(self.check(f"O:{USER}G:{USER}")))

    def test_unprotected_dacl_refused_for_created_dirs_only(self):
        text = sddl(USER, "AI", f"A;;FA;;;{USER}")
        self.assertEqual(self.check(text), [])
        self.assertTrue(self.check(text, require_protected=True))

    def test_unparseable_is_a_problem_not_an_exception(self):
        self.assertTrue(self.check("nonsense"))

    def test_private_dir_sddl_is_itself_private(self):
        text = ap.private_dir_sddl(USER)
        self.assertEqual(
            self.check(f"O:{USER}G:{USER}" + text, require_protected=True), []
        )
        with self.assertRaises(ValueError):
            ap.private_dir_sddl("S-1-5-21-1-2)(A;;FA;;;WD")


class WriteAccess(unittest.TestCase):
    def check(self, text, **kw):
        return ap.write_access_problems(text, USER, **kw)

    def test_read_only_grants_to_others_are_fine_for_policy_files(self):
        for rights in ("FR", "GR", "GRGX", "0x1200a9", "FRFX", "RC"):
            text = sddl(USER, "AI", f"A;;FA;;;{USER}", f"A;;{rights};;;BU")
            self.assertEqual(self.check(text), [], rights)

    def test_any_write_grant_to_others_is_refused(self):
        for rights in (
            "FA",
            "FW",
            "GW",
            "GA",
            "0x1301bf",
            "0x2",
            "SD",
            "WD",
            "WO",
            "0x10000",
            "0x40000",
            "ZZ",
            "0xzz",
        ):
            text = sddl(USER, "AI", f"A;;FA;;;{USER}", f"A;;{rights};;;BU")
            problems = self.check(text)
            self.assertTrue(problems, rights)

    def test_owner_and_null_dacl(self):
        self.assertTrue(self.check(sddl(OTHER, "P", f"A;;FA;;;{USER}")))
        self.assertTrue(self.check(f"O:{USER}G:{USER}"))
        self.assertTrue(self.check("garbage"))
        self.assertEqual(self.check(sddl("BA", "P", "A;;FA;;;SY"), elevated=True), [])

    def test_trusted_principals_may_write(self):
        text = sddl(
            USER, "AI", "A;;FA;;;SY", "A;;FA;;;BA", f"A;;FA;;;{USER}", "A;;FA;;;OW"
        )
        self.assertEqual(self.check(text), [])


class NullDaclFlags(unittest.TestCase):
    """NO_ACCESS_CONTROL is a NULL DACL; unknown DACL flags fail closed."""

    NULL = (f"O:{USER}D:NO_ACCESS_CONTROL", f"O:{USER}D:PNO_ACCESS_CONTROL")

    def test_no_access_control_is_a_null_dacl(self):
        for text in self.NULL:
            with self.subTest(text=text):
                self.assertIsNone(ap.parse_sddl(text)["aces"])
                for check in (ap.private_acl_problems, ap.write_access_problems):
                    self.assertIn("NULL DACL", " ".join(check(text, USER)))

    def test_unknown_dacl_flag_is_refused(self):
        for flags in ("PX", "Q", "P AI"):
            text = sddl(USER, flags, f"A;;FA;;;{USER}")
            with self.subTest(flags=flags):
                self.assertTrue(ap.private_acl_problems(text, USER))
                self.assertTrue(ap.write_access_problems(text, USER))

    def test_known_flags_still_parse(self):
        text = sddl(USER, "PARAI", f"A;;FA;;;{USER}")
        self.assertEqual(
            ap.private_acl_problems(text, USER, require_protected=True), []
        )


class MalformedDescriptors(unittest.TestCase):
    """Shapes Windows never prints are refused, not skipped (Hermes review t_cfda37c2)."""

    OWN = f"(A;OICI;FA;;;{USER})"

    def assert_refused(self, descriptor):
        with self.assertRaises(ap.SddlError):
            ap.parse_sddl(descriptor)
        for problems in (
            ap.private_acl_problems(descriptor, USER, require_protected=True),
            ap.write_access_problems(descriptor, USER),
        ):
            self.assertTrue(problems)

    def test_text_after_the_entries(self):
        self.assert_refused(sddl(USER, "P", self.OWN[1:-1]) + "junk")

    def test_text_between_entries(self):
        self.assert_refused(f"O:{USER}G:{USER}D:P{self.OWN}junk(A;;FA;;;SY)")

    def test_audit_entry_in_the_dacl(self):
        self.assert_refused(sddl(USER, "P", self.OWN[1:-1], "AU;SA;FA;;;WD"))

    def test_unknown_entry_type(self):
        self.assert_refused(sddl(USER, "P", self.OWN[1:-1], "ZZ;;FA;;;WD"))

    def test_repeated_flag(self):
        self.assert_refused(sddl(USER, "PP", self.OWN[1:-1]))

    def test_deny_and_object_entries_still_parse(self):
        p = ap.parse_sddl(
            sddl(USER, "PAI", self.OWN[1:-1], "D;;FW;;;WD", "OA;;FA;;;SY")
        )
        self.assertEqual([a["type"] for a in p["aces"]], ["A", "D", "OA"])


class Names(unittest.TestCase):
    def test_outbox_name_has_no_stream_separator_and_roundtrips(self):
        logical = "6eabd835f969:6eabd835f969-0123abcd.json"
        encoded = ap.encode_name(logical)
        self.assertNotIn(":", encoded)
        self.assertEqual(encoded, "6eabd835f969%3A6eabd835f969-0123abcd.json")
        self.assertEqual(ap.decode_name(encoded), logical)

    def test_case_variants_never_alias(self):
        names = {"Report.md", "report.md", "REPORT.MD"}
        self.assertEqual(len({ap.encode_name(n).lower() for n in names}), 3)

    def test_roundtrip_of_awkward_names(self):
        for logical in (
            "a b",
            "x%41",
            "é.json",
            "trail.",
            'a<b>|?*"',
            "con.md",
            "NUL",
            "lpt1",
            "%",
            ".tmp-ab",
        ):
            self.assertEqual(ap.decode_name(ap.encode_name(logical)), logical, logical)

    def test_encoded_names_are_safe_on_ntfs(self):
        for logical in ("con.md", "NUL", "aux", "x:y", "dot.", "q?"):
            e = ap.encode_name(logical)
            self.assertFalse(ap.is_reserved_name(e), e)
            self.assertFalse(set(e) & set('<>:"/\\|?*'), e)
            self.assertFalse(e.endswith((".", " ")), e)

    def test_foreign_name_is_returned_unchanged(self):
        self.assertEqual(ap.decode_name("%zz"), "%zz")
        self.assertEqual(ap.decode_name("%FF"), "%FF")  # not valid UTF-8

    def test_reserved(self):
        for n in ("con", "CON.md", "Aux.txt", "com1", "LPT9.x", "nul "):
            self.assertTrue(ap.is_reserved_name(n), n)
        for n in ("console.md", "report.md", "com10"):
            self.assertFalse(ap.is_reserved_name(n), n)


class Paths(unittest.TestCase):
    def test_msys_drive_paths(self):
        self.assertEqual(ap.msys_to_windows("/c/Users/hy/x.md"), "C:\\Users\\hy\\x.md")
        self.assertEqual(ap.msys_to_windows("/d"), "D:\\")
        self.assertEqual(ap.msys_to_windows("/tmp/tmp.abc/r.md"), "/tmp/tmp.abc/r.md")
        self.assertEqual(ap.msys_to_windows("C:\\x"), "C:\\x")


if __name__ == "__main__":
    unittest.main()
