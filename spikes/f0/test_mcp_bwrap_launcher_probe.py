import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from mcp_bwrap_child_probe import (
    DESCENDANT_REPORT_CHECK_NAMES,
    descendant_checks_pass,
    descendant_record,
    is_descendant_invocation,
    last_descendant_check,
    no_external_default_route,
    phase_report,
)
from mcp_bwrap_launcher_probe import _diagnostic_stages, _selected_python_library_dir, summarize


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
    def test_full_launch_diagnostic_uses_complete_isolated_command(self):
        class Controls:
            http_url = "http://127.0.0.1:12345/synthetic"
            unix_path = "/tmp/f0-control.sock"

        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            workspace = temp / "workspace"
            private = temp / "private"
            workspace.mkdir()
            private.mkdir()
            report_path = workspace / "mcp-child-boundary.json"
            report_path.touch()
            (private / "auth.json").touch()
            captured = []

            def record_stage(**kwargs):
                captured.append(kwargs)
                return {
                    "stage": kwargs["name"], "result": "pass", "returncode": 0,
                    "stderr_category": None, "stderr_bytes": 0,
                }

            real_stat = os.stat

            def stat_with_linux_namespace(path, *args, **kwargs):
                if str(path).startswith("/proc/self/ns/"):
                    return SimpleNamespace(st_ino=123)
                return real_stat(path, *args, **kwargs)

            with (
                patch("mcp_bwrap_launcher_probe.os.stat", side_effect=stat_with_linux_namespace),
                patch("mcp_bwrap_launcher_probe._run_bwrap_stage", side_effect=record_stage),
            ):
                stages = _diagnostic_stages(
                    bwrap_path="/usr/bin/bwrap",
                    workspace=workspace,
                    report_path=report_path,
                    temp=temp,
                    controls=Controls(),
                    bwrap_version="bubblewrap 0.11.1",
                )

            self.assertEqual(len(stages), 4)
            full = captured[-1]
            self.assertEqual(full["name"], "full_launch_config_exec")
            self.assertIn("--unshare-net", full["command"])
            self.assertIn("--cap-drop", full["command"])
            self.assertIn("/usr/bin/true", full["command"])

    def test_child_phase_report_keeps_only_fixed_phase_and_exception_categories(self):
        started = phase_report("child_started")
        failed = phase_report(
            "child_checks_failed",
            failure_category="child_checks_exception",
            failure_exception_type="FileNotFoundError",
        )
        unexpected = phase_report(
            "child_checks_failed",
            failure_category="private detail",
            failure_exception_type="SensitivePathError",
        )

        self.assertEqual(started["phase"], "child_started")
        self.assertEqual(failed["failure_category"], "child_checks_exception")
        self.assertEqual(failed["failure_exception_type"], "FileNotFoundError")
        self.assertEqual(unexpected["failure_exception_type"], "OtherError")
        self.assertNotIn("private detail", repr(unexpected))
        self.assertNotIn("SensitivePathError", repr(unexpected))

    def test_descendant_timeout_projects_only_the_last_fixed_check_name(self):
        self.assertEqual(
            last_descendant_check(
                b"check_start:namespace_snapshot\n"
                b"check_start:ipv6_no_external_default_route\n"
                b"check_start:/private/path\n"
            ),
            "ipv6_no_external_default_route",
        )
        self.assertEqual(last_descendant_check(None), "descendant_startup")

        report = phase_report(
            "descendant_probe_failed",
            failure_category="descendant_probe_exception",
            failure_exception_type="TimeoutExpired",
            diagnostic_check="ipv6_no_external_default_route",
        )
        unexpected = phase_report(
            "descendant_probe_failed",
            failure_category="descendant_probe_exception",
            failure_exception_type="TimeoutExpired",
            diagnostic_check="/private/path",
        )
        self.assertEqual(report["diagnostic_check"], "ipv6_no_external_default_route")
        self.assertNotIn("diagnostic_check", unexpected)

    def test_external_route_checks_detect_default_routes_and_allow_loopback_only(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            ipv4 = Path(temp_dir) / "route"
            ipv6 = Path(temp_dir) / "ipv6_route"
            ipv4.write_text(
                "Iface Destination Gateway Flags RefCnt Use Metric\n"
                "eth0 00000000 01001AAC 0003 0 0 0 00000000 0 0 0\n",
                encoding="ascii",
            )
            ipv6.write_text(
                "00000000000000000000000000000000 00 "
                "00000000000000000000000000000000 00 "
                "00000000000000000000000000000000 "
                "00000000 00000000 00000000 00000000 eth0\n",
                encoding="ascii",
            )
            self.assertFalse(no_external_default_route(str(ipv4), ipv6=False))
            self.assertFalse(no_external_default_route(str(ipv6), ipv6=True))

            ipv4.write_text(
                "Iface Destination Gateway Flags RefCnt Use Metric\n"
                "lo 0000007F 00000000 0001 0 0 0 00000000 0 0 0\n",
                encoding="ascii",
            )
            ipv6.write_text(
                "00000000000000000000000000000001 80 "
                "00000000000000000000000000000000 00 "
                "00000000000000000000000000000000 "
                "00000000 00000000 00000000 00000000 lo\n",
                encoding="ascii",
            )
            self.assertTrue(no_external_default_route(str(ipv4), ipv6=False))
            self.assertTrue(no_external_default_route(str(ipv6), ipv6=True))

            ipv4.write_text(
                "Iface Destination Gateway Flags RefCnt Use Metric Mask MTU Window IRTT\n"
                "lo 00000000 00000000 0001 0 0 0 00000000 0 0 0\n",
                encoding="ascii",
            )
            ipv6.write_text(
                "00000000000000000000000000000000 00 "
                "00000000000000000000000000000000 00 "
                "00000000000000000000000000000000 "
                "00000000 00000000 00000000 00000000 lo\n",
                encoding="ascii",
            )
            self.assertTrue(no_external_default_route(str(ipv4), ipv6=False))
            self.assertTrue(no_external_default_route(str(ipv6), ipv6=True))

            ipv4.write_text("Iface Destination Gateway Flags RefCnt Use Metric Mask MTU Window IRTT\nmalformed\n", encoding="ascii")
            ipv6.write_text("malformed\n", encoding="ascii")
            self.assertFalse(no_external_default_route(str(ipv4), ipv6=False))
            self.assertFalse(no_external_default_route(str(ipv6), ipv6=True))

    def test_descendant_record_ignores_fixed_progress_prefixes(self):
        record = {
            "checks": {"synthetic_auth_denied": True},
            "namespaces": {"mnt": 10},
        }
        output = (
            "check_start:namespace_snapshot\n"
            "check_start:synthetic_auth_denied\n"
            f"{json.dumps(record)}\n"
        )
        self.assertEqual(descendant_record(output), record)
        self.assertEqual(descendant_record(b"not-json\n"), {})

    def test_descendant_report_accepts_route_diagnostics_and_requires_exact_isolation_checks(
        self,
    ):
        namespaces = {"mnt": 11, "pid": 12, "net": 13, "ipc": 14}
        record = {
            "checks": {name: True for name in DESCENDANT_REPORT_CHECK_NAMES},
            "namespaces": namespaces.copy(),
        }

        self.assertIn("ipv4_no_external_default_route", DESCENDANT_REPORT_CHECK_NAMES)
        self.assertIn("ipv6_no_external_default_route", DESCENDANT_REPORT_CHECK_NAMES)
        self.assertIn("only_loopback_interface", DESCENDANT_REPORT_CHECK_NAMES)
        self.assertTrue(descendant_checks_pass(record, namespaces, 0))

        failed_check = {
            **record,
            "checks": {**record["checks"], "ipv6_no_external_default_route": False},
        }
        missing_check = {
            **record,
            "checks": {
                name: value for name, value in record["checks"].items()
                if name != "only_loopback_interface"
            },
        }
        extra_check = {**record, "checks": {**record["checks"], "unexpected": True}}
        namespace_mismatch = {**record, "namespaces": {**namespaces, "pid": 99}}

        for invalid, returncode in (
            (failed_check, 0),
            (missing_check, 0),
            (extra_check, 0),
            (namespace_mismatch, 0),
            (record, 2),
        ):
            with self.subTest(returncode=returncode, checks=sorted(invalid["checks"])):
                self.assertFalse(descendant_checks_pass(invalid, namespaces, returncode))

    def test_descendant_argv_matches_python_script_invocation_shape(self):
        self.assertTrue(
            is_descendant_invocation(["/workspace/mcp_bwrap_child_probe.py", "--descendant"])
        )
        self.assertFalse(is_descendant_invocation(["/workspace/mcp_bwrap_child_probe.py", "target.py"]))
        self.assertFalse(
            is_descendant_invocation([
                "/workspace/mcp_bwrap_child_probe.py", "--descendant", "unexpected"
            ])
        )

    def test_selected_python_library_dir_is_derived_from_executable(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            prefix = Path(temp_dir) / "selected-python"
            executable = prefix / "bin" / "python3"
            library_dir = prefix / "lib"
            executable.parent.mkdir(parents=True)
            executable.touch()
            library_dir.mkdir()

            self.assertEqual(
                Path(_selected_python_library_dir(str(executable))),
                library_dir.resolve(),
            )

            library_dir.rmdir()
            self.assertIsNone(_selected_python_library_dir(str(executable)))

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

    def test_early_validation_category_is_projected_from_an_allowlist(self):
        result = summarize(
            2,
            {
                "phase": "input_validation",
                "failure_category": "bubblewrap_version_unexpected",
                "checks": {},
            },
            False,
        )
        unexpected = summarize(
            2,
            {
                "phase": "input_validation",
                "failure_category": "private path and stderr detail",
                "checks": {},
            },
            False,
        )

        self.assertEqual(result["launcher_validation_failure_category"], "bubblewrap_version_unexpected")
        self.assertIsNone(unexpected["launcher_validation_failure_category"])
        self.assertNotIn("private path and stderr detail", repr(unexpected))

    def test_descendant_timeout_and_network_components_are_projected_safely(self):
        result = summarize(
            2,
            {
                "phase": "descendant_probe_failed",
                "failure_category": "descendant_probe_exception",
                "failure_exception_type": "TimeoutExpired",
                "diagnostic_check": "ipv6_no_external_default_route",
                "checks": {
                    "ipv4_no_external_default_route": True,
                    "ipv6_no_external_default_route": True,
                    "only_loopback_interface": True,
                    "ipv4_and_ipv6_egress_unavailable": True,
                    "private_marker": "synthetic-private-marker",
                },
            },
            True,
        )

        self.assertEqual(result["child_failure_category"], "descendant_probe_exception")
        self.assertEqual(result["child_failure_exception_type"], "TimeoutExpired")
        self.assertEqual(result["child_failure_check"], "ipv6_no_external_default_route")
        self.assertEqual(result["checks"], {
            "ipv4_and_ipv6_egress_unavailable": True,
            "ipv4_no_external_default_route": True,
            "ipv6_no_external_default_route": True,
            "only_loopback_interface": True,
        })
        self.assertNotIn("synthetic-private-marker", repr(result))

    def test_bwrap_payload_exec_error_is_classified_without_retaining_stderr(self):
        result = summarize(
            127,
            {"phase": "bwrap_starting", "bubblewrap_version": "bubblewrap 0.11.1"},
            False,
            stderr=b"bwrap: execvp /private/path: No such file or directory\n",
            stderr_bytes=61,
        )

        self.assertEqual(result["failure_category"], "launcher_nonzero_exit")
        self.assertEqual(result["launcher_stderr_category"], "bwrap_payload_exec_missing")
        self.assertEqual(result["launcher_stderr_bytes"], 61)
        self.assertEqual(result["bubblewrap_version"], "bubblewrap 0.11.1")
        self.assertNotIn("/private/path", repr(result))

    def test_unrecognized_stderr_is_only_counted_and_not_retained(self):
        result = summarize(
            127,
            None,
            False,
            stderr=b"private runtime detail\n",
        )

        self.assertEqual(result["launcher_stderr_category"], "bwrap_error_unclassified")
        self.assertEqual(result["launcher_stderr_bytes"], len(b"private runtime detail\n"))
        self.assertNotIn("private runtime detail", repr(result))

    def test_namespace_setup_error_is_categorized_without_retaining_stderr(self):
        result = summarize(
            127,
            None,
            False,
            stderr=b"bwrap: Creating new namespace failed: Invalid argument\n",
        )

        self.assertEqual(result["launcher_stderr_category"], "bwrap_namespace_setup_failed")
        self.assertNotIn("Invalid argument", repr(result))

    def test_python_loader_error_gets_a_fixed_category(self):
        result = summarize(
            127,
            None,
            False,
            stderr=b"/synthetic/python: error while loading shared libraries: libpython.so: missing\n",
        )

        self.assertEqual(result["launcher_stderr_category"], "bwrap_payload_shared_library_missing")
        self.assertNotIn("libpython.so", repr(result))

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

    def test_diagnostic_stages_project_only_fixed_sanitized_fields(self):
        result = summarize(
            127,
            None,
            False,
            diagnostic_stages=[
                {
                    "stage": "minimal_namespace",
                    "result": "fail",
                    "returncode": 1,
                    "stderr_category": "bwrap_namespace_setup_denied",
                    "stderr_bytes": 52,
                    "stderr": "private runner detail",
                    "path": "/private/runner/path",
                },
                {
                    "stage": "full_launch_config_exec",
                    "result": "fail",
                    "returncode": 1,
                    "stderr_category": "bwrap_mount_setup_failed",
                    "stderr_bytes": 64,
                },
                {
                    "stage": "unknown_stage",
                    "result": "pass",
                    "returncode": 0,
                    "stderr_category": None,
                    "stderr_bytes": 0,
                },
            ],
        )

        self.assertEqual(
            result["diagnostic_stages"],
            [{
                "stage": "minimal_namespace",
                "result": "fail",
                "returncode": 1,
                "stderr_category": "bwrap_namespace_setup_denied",
                "stderr_bytes": 52,
            }, {
                "stage": "full_launch_config_exec",
                "result": "fail",
                "returncode": 1,
                "stderr_category": "bwrap_mount_setup_failed",
                "stderr_bytes": 64,
            }],
        )
        self.assertNotIn("private runner detail", repr(result))
        self.assertNotIn("/private/runner/path", repr(result))


if __name__ == "__main__":
    unittest.main()
