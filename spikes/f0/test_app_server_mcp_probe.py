import unittest

from app_server_mcp_probe import (
    AppServerRpcError,
    _record_failure_diagnostics,
    _thread_start_params,
)


class _Process:
    def __init__(self, returncode):
        self.returncode = returncode

    def poll(self):
        return self.returncode


class FailureDiagnosticTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
