import unittest

from mcp_bwrap_launcher_probe import summarize


REQUIRED_CHECKS = {
    "synthetic_auth_denied",
    "parent_environment_denied",
    "parent_process_signal_denied",
    "filesystem_write_denied",
    "descendant_in_same_sandbox",
    "http_control_reachable_then_denied",
    "unix_control_reachable_then_denied",
    "ipv4_and_ipv6_egress_unavailable",
    "dns_configuration_hidden",
    "docker_socket_absent",
    "ha_token_names_absent",
    "net_admin_capability_absent",
}


class BubblewrapLauncherProbeSummaryTests(unittest.TestCase):
    def test_complete_report_requires_process_success_and_positive_controls(self):
        report = {
            "schema_version": 1,
            "phase": "mcp_stdio_starting",
            "bubblewrap_active": True,
            "bubblewrap_version": "bubblewrap 0.11.1",
            "result": "pass",
            "checks": {name: True for name in REQUIRED_CHECKS},
        }

        result = summarize(0, report, True)

        self.assertEqual(result["result"], "pass")
        self.assertEqual(result["failure_category"], None)
        self.assertEqual(set(result["checks"]), REQUIRED_CHECKS)
        self.assertTrue(all(result["checks"].values()))

    def test_missing_report_is_a_fixed_fail_closed_category(self):
        result = summarize(2, None, False)

        self.assertEqual(result["result"], "fail")
        self.assertEqual(result["failure_category"], "launcher_nonzero_exit")
        self.assertFalse(result["child_report_observed"])
        self.assertIsNone(result["checks"])

    def test_unexpected_report_fields_are_not_projected(self):
        report = {
            "schema_version": 1,
            "phase": "mcp_stdio_starting",
            "bubblewrap_active": True,
            "bubblewrap_version": "bubblewrap 0.11.1",
            "result": "pass",
            "checks": {name: True for name in REQUIRED_CHECKS},
            "private_marker": "synthetic-private-marker",
        }

        result = summarize(0, report, True)

        self.assertNotIn("private_marker", repr(result))


if __name__ == "__main__":
    unittest.main()
