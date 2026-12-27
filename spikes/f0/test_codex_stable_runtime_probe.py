import json
import subprocess
import sys
import unittest

import codex_stable_mcp_runtime_probe as stable_mcp_runtime
import codex_stable_runtime_probe as stable_runtime


class StableRuntimeFailureClassificationTests(unittest.TestCase):
    def test_failure_diagnostic_is_categorized_without_retaining_text(self):
        cases = (
            ("", {"kind": "empty_stderr"}),
            (
                "Error loading shared library /tmp/private-marker.so",
                {"kind": "missing_native_runtime_library"},
            ),
            (
                "Error: Cannot find module '/tmp/private-marker.js'",
                {"kind": "missing_node_module"},
            ),
            (
                "Error [ERR_DLOPEN_FAILED]: /tmp/private-marker.node",
                {"kind": "node_error_code", "code": "ERR_DLOPEN_FAILED"},
            ),
            (
                "spawn /tmp/private-marker ENOENT",
                {"kind": "system_error_code", "code": "ENOENT"},
            ),
            (
                "TypeError: unexpected diagnostic /tmp/private-marker",
                {"kind": "javascript_exception", "type": "TypeError"},
            ),
            (
                "Error: unexpected diagnostic /tmp/private-marker",
                {"kind": "unclassified_nonempty_stderr"},
            ),
        )
        for stderr, expected in cases:
            with self.subTest(expected=expected):
                observed = stable_runtime.classify_cli_version_failure(stderr)
                self.assertEqual(observed, expected)
                self.assertNotIn("private-marker", repr(observed))

    def test_sanitized_diagnostic_drops_paths_urls_emails_and_secret_values(self):
        value = stable_runtime.sanitize_diagnostic_line(
            "Error reading /tmp/private-marker from https://registry.example/item "
            "for person@example.com token=secret-value"
        )
        self.assertEqual(value, "Error reading <path> from <url> for <email> <redacted>")
        self.assertNotIn("private-marker", value)
        self.assertNotIn("secret-value", value)


class StableRuntimeProtocolSummaryTests(unittest.TestCase):
    def test_initialized_is_sent_only_after_initialize_response(self):
        script = """
import json, select, sys
request = json.loads(sys.stdin.readline())
ready, _, _ = select.select([sys.stdin], [], [], 0.05)
notification_was_buffered_early = bool(ready)
print(json.dumps({
    "jsonrpc": "2.0",
    "id": request["id"],
    "result": {"userAgent": "synthetic", "platformFamily": "unix", "platformOs": "linux"},
}), flush=True)
notification = json.loads(sys.stdin.readline())
if notification.get("method") != "initialized":
    raise SystemExit(2)
print(json.dumps({
    "jsonrpc": "2.0",
    "method": "synthetic/observation",
    "params": {"notification_was_buffered_early": notification_was_buffered_early},
}), flush=True)
"""
        process = subprocess.Popen(
            [sys.executable, "-c", script],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        exchange = stable_runtime.run_stdio_initialize_handshake(
            process, timeout=2, shutdown_timeout=2,
        )

        self.assertEqual(process.returncode, 0)
        self.assertTrue(exchange["initialized_notification_sent"])
        self.assertEqual(exchange["initialize_response"]["id"], 1)
        observation = next(
            value for value in exchange["messages"]
            if value.get("method") == "synthetic/observation"
        )
        self.assertFalse(observation["params"]["notification_was_buffered_early"])

    def test_initialize_result_summary_keeps_only_shape(self):
        summary = stable_runtime.summarize_initialize_result(
            {
                "userAgent": "private-runtime-name",
                "platformFamily": "unix",
                "platformOs": "linux",
                "capabilities": {"opaque": "private-value"},
            }
        )
        self.assertEqual(
            summary["result_keys"],
            ["capabilities", "platformFamily", "platformOs", "userAgent"],
        )
        self.assertEqual(
            summary["contract_fields_present"],
            {"userAgent": True, "platformFamily": True, "platformOs": True},
        )
        self.assertNotIn("private-runtime-name", repr(summary))
        self.assertNotIn("private-value", repr(summary))

    def test_initialize_result_summary_handles_missing_contract_fields(self):
        summary = stable_runtime.summarize_initialize_result({})
        self.assertEqual(summary["result_keys"], [])
        self.assertEqual(
            summary["contract_fields_present"],
            {"userAgent": False, "platformFamily": False, "platformOs": False},
        )

    def test_combined_probe_summary_keeps_only_initialize_shape(self):
        summary = stable_mcp_runtime._startup_summary({
            "result": "fail",
            "checks": {"jsonrpc_initialize_succeeded": False},
            "initialize_response_present": True,
            "initialize_response_error": True,
            "initialize_response_error_code": -32603,
            "initialize_response_shape": {
                "result_type": "NoneType",
                "private_value": "not forwarded",
            },
            "private_error_text": "never forwarded",
        })

        self.assertTrue(summary["initialize_response_error"])
        self.assertEqual(summary["initialize_response_error_code"], -32603)
        self.assertNotIn("private_error_text", summary)
        self.assertNotIn("never forwarded", repr(summary))


if __name__ == "__main__":
    unittest.main()
