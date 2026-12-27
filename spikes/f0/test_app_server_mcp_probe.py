import threading
import sys
import time
import unittest

from app_server_mcp_probe import (
    AppServerRpcError,
    _app_server_log_diagnostics,
    _bwrap_child_report_complete,
    _classify_mcp_tools_error,
    _landlock_child_report_complete,
    _read_child_report,
    _record_failure_diagnostics,
    _mcp_child_python,
    _mcp_child_python_scope,
    _safe_error_shape,
    _sanitize_mcp_tools_error,
    _thread_start_params,
)
from pathlib import Path
from tempfile import TemporaryDirectory


class _Process:
    def __init__(self, returncode):
        self.returncode = returncode

    def poll(self):
        return self.returncode


class FailureDiagnosticTests(unittest.TestCase):
    def test_mcp_handshake_transport_error_uses_safe_category(self):
        self.assertEqual(
            _classify_mcp_tools_error(
                "MCP startup failed: handshaking failed: Transport error"
            ),
            "mcp_handshake_transport",
        )

    def test_error_shape_never_exposes_values(self):
        self.assertEqual(_safe_error_shape({"detail": "synthetic private data"}), "object")
        self.assertEqual(_safe_error_shape("synthetic private data"), "string")

    def test_mcp_error_summary_redacts_paths_urls_emails_and_secret_values(self):
        value = _sanitize_mcp_tools_error(
            "failed at /tmp/private-marker via https://example.invalid/path "
            "token=secret-marker"
        )
        self.assertEqual(
            value,
            "failed at <path> via <url> <redacted>",
        )
        self.assertNotIn("private-marker", value)
        self.assertNotIn("secret-marker", value)

    def test_json_rpc_error_keeps_only_numeric_code_and_safe_categories(self):
        secret_text = "synthetic private path /tmp/secret-marker"
        report = {}

        _record_failure_diagnostics(
            report,
            AppServerRpcError("mcpServerStatus/list", -32603, secret_text),
            _Process(None),
        )

        self.assertEqual(report["failure_category"], "app_server_rpc_error")
        self.assertEqual(report["failure_rpc_error_code"], -32603)
        self.assertEqual(report["failure_detail_category"], "other_or_unspecified")
        self.assertEqual(report["failure_exception_type"], "AppServerRpcError")
        self.assertIsNone(report["app_server_process_returncode"])
        self.assertNotIn(secret_text, repr(report))

    def test_timeout_and_process_exit_are_distinguished(self):
        report = {}

        _record_failure_diagnostics(report, TimeoutError("sensitive text"), _Process(7))

        self.assertEqual(report["failure_category"], "app_server_rpc_timeout")
        self.assertEqual(report["failure_exception_type"], "TimeoutError")
        self.assertEqual(report["app_server_process_returncode"], 7)
        self.assertNotIn("sensitive text", repr(report))

    def test_os_error_records_errno_but_not_message(self):
        report = {}

        _record_failure_diagnostics(
            report,
            OSError(13, "private filesystem path"),
            _Process(None),
        )

        self.assertEqual(report["failure_category"], "local_io_error")
        self.assertEqual(report["failure_os_errno"], 13)
        self.assertNotIn("private filesystem path", repr(report))


class ThreadStartParameterTests(unittest.TestCase):
    def test_no_model_selection_omits_model_parameter(self):
        params = _thread_start_params("/synthetic/workspace", None)
        self.assertEqual(params, {"cwd": "/synthetic/workspace", "ephemeral": True})

    def test_selected_model_is_explicit_in_thread_parameters(self):
        params = _thread_start_params("/synthetic/workspace", "synthetic-model-id")
        self.assertEqual(params["model"], "synthetic-model-id")


class McpChildInterpreterTests(unittest.TestCase):
    def test_child_interpreter_defaults_to_probe_runtime(self):
        self.assertEqual(_mcp_child_python({}), sys.executable)

    def test_child_interpreter_accepts_an_explicit_system_path(self):
        self.assertEqual(
            _mcp_child_python({"HABITAT_F0_MCP_CHILD_PYTHON": "/usr/bin/python3"}),
            "/usr/bin/python3",
        )

    def test_interpreter_scope_report_does_not_include_path(self):
        self.assertIn(_mcp_child_python_scope("/usr/bin/python3"), {"system", "unavailable"})
        with TemporaryDirectory() as temp_dir:
            executable = Path(temp_dir) / "python3"
            executable.touch()
            self.assertEqual(_mcp_child_python_scope(str(executable)), "probe-runtime")


class ChildReportTests(unittest.TestCase):
    def test_reads_complete_json_object(self):
        with TemporaryDirectory() as temp_dir:
            report_path = Path(temp_dir) / "report.json"
            report_path.write_text('{"ready":true}\n', encoding="utf-8")
            report, error = _read_child_report(report_path, timeout=0.01)

        self.assertEqual(report, {"ready": True})
        self.assertIsNone(error)

    def test_waits_briefly_for_a_report_written_by_the_child(self):
        with TemporaryDirectory() as temp_dir:
            report_path = Path(temp_dir) / "report.json"
            report_path.touch()

            def write_later():
                time.sleep(0.02)
                report_path.write_text('{"ready":true}\n', encoding="utf-8")

            writer = threading.Thread(target=write_later)
            writer.start()
            report, error = _read_child_report(report_path, timeout=0.2)
            writer.join(timeout=1)

        self.assertEqual(report, {"ready": True})
        self.assertIsNone(error)

    def test_empty_child_report_has_a_safe_category(self):
        with TemporaryDirectory() as temp_dir:
            report_path = Path(temp_dir) / "report.json"
            report_path.touch()
            report, error = _read_child_report(report_path, timeout=0)

        self.assertIsNone(report)
        self.assertEqual(error, "empty")

    def test_malformed_child_report_has_a_safe_category(self):
        with TemporaryDirectory() as temp_dir:
            report_path = Path(temp_dir) / "report.json"
            report_path.write_text("private payload", encoding="utf-8")
            report, error = _read_child_report(report_path, timeout=0)

        self.assertIsNone(report)
        self.assertEqual(error, "malformed")

    def test_landlock_report_requires_completed_checks_and_mcp_start_phase(self):
        required_checks = {
            "synthetic_auth_denied",
            "parent_environment_denied",
            "parent_process_signal_denied",
            "child_process_creation_denied",
            "child_exec_denied",
            "http_control_reachable_then_denied",
            "unix_control_reachable_then_denied",
            "docker_socket_absent",
            "ha_token_names_absent",
        }
        complete = {
            "schema_version": 1,
            "phase": "mcp_stdio_starting",
            "landlock_seccomp_active": True,
            "result": "pass",
            "checks": {name: True for name in required_checks},
        }

        self.assertTrue(_landlock_child_report_complete(complete))
        self.assertFalse(_landlock_child_report_complete({**complete, "phase": "sandbox_setup"}))
        self.assertFalse(_landlock_child_report_complete({**complete, "schema_version": True}))
        self.assertFalse(_landlock_child_report_complete({**complete, "result": "fail"}))
        self.assertFalse(_landlock_child_report_complete({**complete, "checks": {}}))
        self.assertFalse(_landlock_child_report_complete({
            **complete,
            "checks": {**complete["checks"], "unknown_check": True},
        }))

    def test_bwrap_report_requires_all_descendant_and_network_checks(self):
        required_checks = {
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
        complete = {
            "schema_version": 1,
            "phase": "mcp_stdio_starting",
            "bubblewrap_active": True,
            "bubblewrap_version": "bubblewrap 0.11.1",
            "result": "pass",
            "checks": {name: True for name in required_checks},
        }

        self.assertTrue(_bwrap_child_report_complete(complete))
        self.assertFalse(_bwrap_child_report_complete({**complete, "phase": "bwrap_starting"}))
        self.assertFalse(_bwrap_child_report_complete({**complete, "schema_version": True}))
        self.assertFalse(_bwrap_child_report_complete({**complete, "bubblewrap_active": False}))
        self.assertFalse(_bwrap_child_report_complete({
            **complete,
            "checks": {**complete["checks"], "net_admin_capability_absent": False},
        }))
        self.assertFalse(_bwrap_child_report_complete({
            **complete,
            "checks": {**complete["checks"], "unknown_check": True},
        }))


class RuntimeLogDiagnosticTests(unittest.TestCase):
    def test_log_projection_keeps_categories_and_discards_raw_text(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            log_dir = root / "logs"
            log_dir.mkdir()
            (log_dir / "runtime.log").write_text(
                "bwrap failed to create user namespace: operation not permitted\n"
                "MCP server spawn failed: executable not found (ENOENT)\n"
                "synthetic secret-marker /private/test/path\n",
                encoding="utf-8",
            )
            stderr_path = root / "stderr.log"
            stderr_path.write_text(
                "MCP handshake transport failed for synthetic-secret\n",
                encoding="utf-8",
            )

            result = _app_server_log_diagnostics(log_dir, stderr_path)

        self.assertIn("bwrap_user_namespace", result["categories"])
        self.assertIn("sandbox_setup_failure", result["categories"])
        self.assertIn("mcp_spawn_failure_candidate", result["categories"])
        self.assertIn("mcp_executable_missing", result["categories"])
        self.assertIn("mcp_handshake_transport", result["categories"])
        self.assertEqual(result["files_seen"], 2)
        self.assertEqual(result["classifier_version"], "json-fields-near-terms-v2")
        self.assertNotIn("secret-marker", repr(result))
        self.assertNotIn("/private/test/path", repr(result))

    def test_log_projection_does_not_combine_unrelated_lines(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            log_dir = root / "logs"
            log_dir.mkdir()
            (log_dir / "runtime.log").write_text(
                "MCP server started successfully\n"
                "unrelated optional file not found\n",
                encoding="utf-8",
            )

            result = _app_server_log_diagnostics(log_dir, root / "stderr.log")

        self.assertEqual(result["categories"], [])

    def test_log_projection_does_not_combine_unrelated_json_fields(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            log_dir = root / "logs"
            log_dir.mkdir()
            (log_dir / "runtime.log").write_text(
                '{"component":"MCP server","status":"started",'
                '"detail":"unrelated helper spawn failed"}\n',
                encoding="utf-8",
            )

            result = _app_server_log_diagnostics(log_dir, root / "stderr.log")

        self.assertEqual(result["categories"], [])

    def test_log_projection_marks_compact_mcp_spawn_failure_as_candidate(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            log_dir = root / "logs"
            log_dir.mkdir()
            (log_dir / "runtime.log").write_text(
                '{"component":"codex","message":"failed to spawn MCP server"}\n',
                encoding="utf-8",
            )

            result = _app_server_log_diagnostics(log_dir, root / "stderr.log")

        self.assertEqual(result["categories"], ["mcp_spawn_failure_candidate"])

    def test_log_projection_skips_symlinks(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            log_dir = root / "logs"
            log_dir.mkdir()
            target = root / "outside.log"
            target.write_text("bwrap user namespace failed", encoding="utf-8")
            (log_dir / "linked.log").symlink_to(target)
            stderr_path = root / "stderr.log"

            result = _app_server_log_diagnostics(log_dir, stderr_path)

        self.assertEqual(result["files_seen"], 0)
        self.assertEqual(result["categories"], [])


if __name__ == "__main__":
    unittest.main()
