import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import unittest
from urllib.parse import urlparse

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
            "candidate_package_lock_sha256": stable_runtime.EXPECTED_CANDIDATE_LOCK_SHA256,
            "native_package": {"platform_package_lock_entry_present": True},
            "node_version": "v24.20.0",
            "npm_version": "11.19.0",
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
        self.assertEqual(
            summary["candidate_package_lock_sha256"],
            stable_runtime.EXPECTED_CANDIDATE_LOCK_SHA256,
        )
        self.assertEqual(summary["native_package"], {"platform_package_lock_entry_present": True})
        self.assertEqual(summary["node_version"], "v24.20.0")
        self.assertEqual(summary["npm_version"], "11.19.0")
        self.assertNotIn("private_error_text", summary)
        self.assertNotIn("never forwarded", repr(summary))


class StableCandidateLockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package_dir = Path(__file__).parent / "codex-runtime" / "stable-candidate"
        cls.manifest = json.loads((cls.package_dir / "package.json").read_text(encoding="utf-8"))
        cls.lock_bytes = (cls.package_dir / "package-lock.json").read_bytes()
        cls.lock = json.loads(cls.lock_bytes)
        cls.packages = cls.lock["packages"]

    def test_candidate_package_graph_is_exact_and_digest_pinned(self):
        _, locked_bytes, digest = stable_runtime.load_stable_candidate_lock(self.package_dir)
        self.assertEqual(self.manifest["private"], True)
        self.assertEqual(self.manifest["dependencies"], {"@openai/codex": "0.180.0"})
        self.assertEqual(self.lock["lockfileVersion"], 3)
        self.assertEqual(digest, stable_runtime.EXPECTED_CANDIDATE_LOCK_SHA256)
        self.assertEqual(sha256(locked_bytes).hexdigest(), digest)
        self.assertEqual(
            self.packages[""]["dependencies"], {"@openai/codex": "0.180.0"}
        )

    def test_all_optional_platform_packages_are_locked_with_registry_integrity(self):
        wrapper = self.packages["node_modules/@openai/codex"]
        self.assertEqual(wrapper["version"], "0.180.0")
        platforms = {
            "@openai/codex-darwin-arm64": ("darwin", "arm64"),
            "@openai/codex-darwin-x64": ("darwin", "x64"),
            "@openai/codex-linux-arm64": ("linux", "arm64"),
            "@openai/codex-linux-x64": ("linux", "x64"),
            "@openai/codex-win32-arm64": ("win32", "arm64"),
            "@openai/codex-win32-x64": ("win32", "x64"),
        }
        self.assertEqual(set(wrapper["optionalDependencies"]), set(platforms))
        for package_name, (operating_system, cpu) in platforms.items():
            record = self.packages[f"node_modules/{package_name}"]
            version = f"0.180.0-{operating_system}-{cpu}"
            self.assertEqual(record["version"], version)
            self.assertEqual(record["name"], "@openai/codex")
            self.assertEqual(record["os"], [operating_system])
            self.assertEqual(record["cpu"], [cpu])
            self.assertEqual(wrapper["optionalDependencies"][package_name], f"npm:@openai/codex@{version}")
            self.assertTrue(record["integrity"].startswith("sha512-"))
        resolved = [package for package in self.packages.values() if "resolved" in package]
        self.assertEqual(len(resolved), 7)
        for package in resolved:
            parsed = urlparse(package["resolved"])
            self.assertEqual(parsed.scheme, "https")
            self.assertEqual(parsed.netloc, "registry.npmjs.org")
            self.assertTrue(package["integrity"].startswith("sha512-"))

    def test_stable_install_uses_ci_from_lock_and_disables_scripts(self):
        command = stable_runtime.stable_npm_ci_command(Path("/tmp/candidate"))
        self.assertEqual(command[:4], ["npm", "ci", "--prefix", "/tmp/candidate"])
        self.assertIn("--ignore-scripts", command)
        self.assertIn("--registry=https://registry.npmjs.org", command)
        self.assertNotIn("install", command)


if __name__ == "__main__":
    unittest.main()
