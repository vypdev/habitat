import contextlib
import io
import json
import sys
import types
import unittest
from unittest.mock import patch

import codex_stable_builtin_arm64_probe as probe


class StableBuiltinArm64ProbeTests(unittest.TestCase):
    def test_startup_failure_skips_builtin_probe_and_fails_closed(self):
        output = io.StringIO()
        with patch.object(
            probe, "_capture_json",
            return_value=(2, {"result": "fail", "error_stage": "package_install"}),
        ) as capture, contextlib.redirect_stdout(output):
            result = probe.main()

        report = json.loads(output.getvalue())
        self.assertEqual(result, 2)
        self.assertEqual(capture.call_count, 1)
        self.assertEqual(report["failure_stage"], "stable_runtime_startup")
        self.assertEqual(report["failure_category"], "package_install")
        self.assertFalse(report["provider_authentication"])
        self.assertFalse(report["inference"])

    def test_builtin_failure_remains_fail_after_runtime_startup_passes(self):
        output = io.StringIO()
        fake_module = types.ModuleType("app_server_bwrap_startup_probe")
        fake_module.main = lambda: 0
        capture_results = [
            (0, {"result": "pass", "checks": {"exact_stable_package_install": True}}),
            (2, {"result": "fail", "failure_category": "namespace_setup"}),
        ]
        with (
            patch.object(probe, "_capture_json", side_effect=capture_results),
            patch.object(probe.shutil, "which", side_effect=["/usr/bin/bwrap", "/usr/bin/node"]),
            patch.object(probe.Path, "mkdir"),
            patch.dict(probe.os.environ, {}, clear=False),
            patch.dict(sys.modules, {"app_server_bwrap_startup_probe": fake_module}),
            contextlib.redirect_stdout(output),
        ):
            result = probe.main()

        report = json.loads(output.getvalue())
        self.assertEqual(result, 2)
        self.assertEqual(report["result"], "fail")
        self.assertEqual(report["failure_stage"], "direct_builtin_child")
        self.assertEqual(report["failure_category"], "namespace_setup")

    def test_capture_rejects_non_object_report(self):
        def malformed_probe():
            print("[]")
            return 0

        result, report = probe._capture_json(malformed_probe)
        self.assertEqual(result, 2)
        self.assertEqual(report["failure_category"], "sanitized_report_unavailable")
        self.assertEqual(report["failure_exception_type"], "InvalidReport")


if __name__ == "__main__":
    unittest.main()
