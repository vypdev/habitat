import unittest

from bwrap_nested_namespace_probe import (
    SAFE_ENVIRONMENT,
    _bwrap_command,
    _read_inner_report,
    capabilities_are_empty,
    profile_category,
    stderr_category,
)


class BubblewrapDiagnosticProjectionTests(unittest.TestCase):
    def test_namespace_and_proc_failures_have_fixed_categories(self):
        self.assertEqual(
            stderr_category(b"bwrap: No permissions to create a new namespace"),
            "namespace_setup",
        )
        self.assertEqual(
            stderr_category(b"bwrap: Can't mount proc on /proc: Operation not permitted"),
            "proc_mount",
        )
        self.assertEqual(stderr_category(b"permission denied"), "permission_denied")
        self.assertEqual(stderr_category(b"private host path /tmp/private"), "other_or_unspecified")
        self.assertEqual(stderr_category(b""), "empty")

    def test_profile_projection_keeps_only_known_categories(self):
        self.assertEqual(profile_category("unconfined\n"), "unconfined")
        self.assertEqual(profile_category("bwrap//&unpriv_bwrap (enforce)\n"), "unpriv_bwrap")
        self.assertEqual(profile_category("private-profile /path/to/host"), "other_or_absent")
        self.assertEqual(profile_category(None), "other_or_absent")

    def test_capability_projection_reads_only_effective_capability_bitset(self):
        self.assertTrue(capabilities_are_empty("Name:\tpython\nCapEff:\t0000000000000000\n"))
        self.assertFalse(capabilities_are_empty("CapEff:\t0000000000000001\n"))
        self.assertIsNone(capabilities_are_empty("Name:\tpython\n"))
        self.assertIsNone(capabilities_are_empty(None))

    def test_command_is_unprivileged_network_isolated_and_environment_cleared(self):
        command = _bwrap_command("/usr/bin/bwrap", ["/usr/bin/true"])
        self.assertIn("--unshare-user", command)
        self.assertIn("--unshare-pid", command)
        self.assertIn("--unshare-net", command)
        self.assertIn("--unshare-ipc", command)
        self.assertIn("--unshare-uts", command)
        self.assertIn("--clearenv", command)
        self.assertIn("--cap-drop", command)
        self.assertIn("ALL", command)
        self.assertNotIn("--share-net", command)
        self.assertEqual(SAFE_ENVIRONMENT, {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"})

    def test_inner_report_requires_one_fixed_json_line_and_categories(self):
        valid = (
            b'{"apparmor_profile_category":"unpriv_bwrap",'
            b'"effective_capabilities_empty":true,'
            b'"nested_bwrap":{"exit_code":1,"timed_out":false,"stdout_bytes":0,'
            b'"stderr_bytes":44,"stderr_category":"namespace_setup"}}\n'
        )
        projected = _read_inner_report(valid)
        self.assertIsNotNone(projected)
        self.assertEqual(projected["apparmor_profile_category"], "unpriv_bwrap")
        self.assertIsNone(_read_inner_report(b"/private/path\n"))
        self.assertIsNone(_read_inner_report(valid + valid))


if __name__ == "__main__":
    unittest.main()
