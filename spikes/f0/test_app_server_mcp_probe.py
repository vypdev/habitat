import json
import threading
import sys
import time
import unittest
from unittest.mock import patch

from app_server_mcp_probe import (
    AppServerRpcError,
    _app_server_log_diagnostics,
    _bwrap_child_report_complete,
    _bwrap_server_command,
    _classify_mcp_tools_error,
    _landlock_child_report_complete,
    _mcp_registration_command,
    _read_child_report,
    _record_failure_diagnostics,
    _mcp_child_python,
    _mcp_child_python_scope,
    _safe_error_shape,
    _sanitize_mcp_tools_error,
    _synthetic_control_endpoints_used_only_before_sandbox,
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


class SyntheticControlEndpointTests(unittest.TestCase):
    def test_exact_pre_sandbox_controls_are_required(self):
        class Controls:
            def __init__(self, counts):
                self._counts = counts

            def counts(self):
                return self._counts

        self.assertTrue(
            _synthetic_control_endpoints_used_only_before_sandbox(
                Controls({"http": 1, "unix": 1})
            )
        )
        self.assertFalse(
            _synthetic_control_endpoints_used_only_before_sandbox(
                Controls({"http": 2, "unix": 1})
            )
        )


class McpRegistrationCommandTests(unittest.TestCase):
    def test_registration_starts_bubblewrap_directly_without_outer_child_environment(self):
        command = _mcp_registration_command(
            Path("/tmp/codex"),
            "habitat_f0_synthetic_broker",
            [],
            [
                "/usr/bin/bwrap",
                "--unshare-user",
                "--clearenv",
                "--",
                "/usr/bin/python3",
                "/workspace/mcp_bwrap_child_probe.py",
                "/workspace/mcp_stdio.py",
            ],
        )

        separator = command.index("--")
        self.assertEqual(command[separator + 1], "/usr/bin/bwrap")
        self.assertNotIn("--env", command)
        self.assertNotIn("mcp_bwrap_launcher.py", command)
        self.assertEqual(command[-3:], [
            "/usr/bin/python3",
            "/workspace/mcp_bwrap_child_probe.py",
            "/workspace/mcp_stdio.py",
        ])

    def test_bwrap_command_keeps_synthetic_probe_inside_namespace(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            workspace = root / "workspace"
            workspace.mkdir()
            auth_path = root / "private" / "auth.json"
            auth_path.parent.mkdir()
            auth_path.write_text('{"synthetic_marker":"F0_SYNTHETIC_MCP_AUTH_MARKER"}\n')
            bwrap_path = root / "bwrap"
            bwrap_path.write_text("#!/bin/sh\nexit 0\n")
            bwrap_path.chmod(0o700)
            report_path = workspace / "mcp-child-boundary.json"
            safe_env = {
                "HABITAT_F0_PRIVATE_PARENT_MARKER": "F0_SYNTHETIC_PARENT_ENV_MARKER",
                "SUPERVISOR_TOKEN": "F0_SYNTHETIC_HA_TOKEN_MARKER",
            }
            completed = type("Completed", (), {"returncode": 0, "stdout": "bubblewrap 0.11.1\n"})()

            with (
                patch.dict("os.environ", {"HABITAT_F0_BWRAP_PATH": str(bwrap_path)}),
                patch("app_server_mcp_probe.os.access", return_value=True),
                patch("app_server_mcp_probe.subprocess.run", return_value=completed),
                patch("mcp_bwrap_launcher.namespace_id", side_effect=[11, 12, 13, 14]),
                patch("mcp_bwrap_launcher.open_state", return_value="openable"),
                patch("mcp_bwrap_launcher._process_visible", return_value=True),
                patch("mcp_bwrap_launcher.http_control", return_value="reachable"),
                patch("mcp_bwrap_launcher.unix_control", return_value="reachable"),
            ):
                command = _bwrap_server_command(
                    workspace=workspace,
                    report_path=report_path,
                    auth_path=auth_path,
                    http_url="http://127.0.0.1:12345/synthetic",
                    unix_path="/tmp/f0-control.sock",
                    source_ids="source-ground-plan",
                    child_python=sys.executable,
                    safe_env=safe_env,
                )

            self.assertEqual(command[0], str(bwrap_path))
            self.assertIn("--clearenv", command)
            self.assertNotIn("mcp_bwrap_launcher.py", command)
            self.assertIn("/workspace/mcp_bwrap_child_probe.py", command)
            self.assertNotIn("F0_SYNTHETIC_PARENT_ENV_MARKER", command)
            self.assertNotIn("F0_SYNTHETIC_HA_TOKEN_MARKER", command)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["phase"], "bwrap_starting")
            self.assertTrue(all(report["checks"].values()))

    def test_bwrap_command_fails_closed_when_executable_is_unavailable(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            workspace = root / "workspace"
            workspace.mkdir()
            bwrap_path = root / "bwrap"
            with (
                patch.dict("os.environ", {"HABITAT_F0_BWRAP_PATH": str(bwrap_path)}),
                patch("app_server_mcp_probe.os.access", return_value=False),
            ):
                with self.assertRaisesRegex(
                    RuntimeError, "configured Bubblewrap executable is unavailable",
                ):
                    _bwrap_server_command(
                        workspace=workspace,
                        report_path=workspace / "report.json",
                        auth_path=root / "auth.json",
                        http_url="http://127.0.0.1:12345/synthetic",
                        unix_path="/tmp/f0-control.sock",
                        source_ids="source-ground-plan",
                        child_python=sys.executable,
                        safe_env={},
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
