import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from codex_stable_host_sandbox_probe import (
    EXPECTED_VERSION,
    _run_bounded,
    _safe_environment,
    _stderr_summary,
    run_probe,
)


class StableHostSandboxProbeTests(unittest.TestCase):
    @staticmethod
    def process_result(
        exit_code: int,
        *,
        stdout_matches: bool | None = None,
        stdout_bytes: int = 0,
        stderr_bytes: int = 0,
        stderr_category: str = "other_or_unspecified",
        stderr_markers: list[str] | None = None,
    ) -> dict:
        return {
            "exit_code": exit_code,
            "stdout_bytes": stdout_bytes,
            "stdout_matches_expected": stdout_matches,
            "stderr_bytes": stderr_bytes,
            "stderr_category": stderr_category,
            "stderr_markers": stderr_markers or [],
            "timed_out": False,
            "launch_error_type": None,
        }

    def test_exact_runtime_and_host_sandbox_success_pass(self):
        with tempfile.TemporaryDirectory() as temp:
            version = self.process_result(0, stdout_matches=True, stdout_bytes=len(EXPECTED_VERSION))
            command = self.process_result(0)
            with patch(
                "codex_stable_host_sandbox_probe._run_bounded",
                side_effect=[version, command],
            ):
                report = run_probe(sys.executable, sys.executable, temp_root=temp)

        self.assertEqual(report["result"], "pass")
        self.assertTrue(report["runtime_version_matches_lock"])
        self.assertTrue(report["sandbox_command_started"])
        self.assertEqual(report["sandbox_exit_code"], 0)
        self.assertEqual(report["sandbox_stderr_bytes"], 0)
        self.assertTrue(report["private_codex_home_used"])
        self.assertFalse(report["private_auth_file_present"])

    def test_namespace_failure_keeps_only_safe_category_and_markers(self):
        raw_error = "bubblewrap: no permissions to create new namespace /private/tmp/secret-auth-path"
        with tempfile.TemporaryDirectory() as temp:
            version = self.process_result(0, stdout_matches=True, stdout_bytes=len(EXPECTED_VERSION))
            command = self.process_result(
                1,
                stderr_bytes=len(raw_error.encode("utf-8")),
                stderr_category="namespace_setup",
                stderr_markers=["bubblewrap", "namespace"],
            )
            with patch(
                "codex_stable_host_sandbox_probe._run_bounded",
                side_effect=[version, command],
            ):
                report = run_probe(sys.executable, sys.executable, temp_root=temp)

        self.assertEqual(report["result"], "fail")
        self.assertEqual(report["sandbox_exit_code"], 1)
        self.assertEqual(report["sandbox_stderr_category"], "namespace_setup")
        self.assertEqual(report["sandbox_stderr_markers"], ["bubblewrap", "namespace"])
        self.assertNotIn(raw_error, json.dumps(report))
        self.assertFalse(report["raw_stderr_retained"])

    def test_runtime_version_mismatch_fails_before_sandbox_command(self):
        with tempfile.TemporaryDirectory() as temp:
            version = self.process_result(0, stdout_matches=False, stdout_bytes=27)
            with patch(
                "codex_stable_host_sandbox_probe._run_bounded",
                return_value=version,
            ) as bounded:
                report = run_probe(sys.executable, sys.executable, temp_root=temp)

        self.assertEqual(report["result"], "fail")
        self.assertFalse(report["runtime_version_matches_lock"])
        self.assertFalse(report["sandbox_command_started"])
        self.assertIsNone(report["sandbox_exit_code"])
        self.assertEqual(bounded.call_count, 1)

    def test_bounded_process_projects_expected_version_without_retaining_stdout(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result = _run_bounded(
                [sys.executable, "-c", "print('codex-cli 0.180.0')"],
                {"PATH": os.path.dirname(sys.executable)},
                root,
                timeout=2,
                expected_stdout=EXPECTED_VERSION.encode("utf-8"),
            )

        self.assertEqual(result["exit_code"], 0)
        self.assertTrue(result["stdout_matches_expected"])
        self.assertGreater(result["stdout_bytes"], 0)
        self.assertNotIn("stdout", result)

    def test_unrecognized_stderr_projects_only_fixed_category_and_byte_count(self):
        summary = _stderr_summary(b"secret path and provider token value")
        self.assertEqual(summary, {
            "stderr_bytes": 36,
            "stderr_category": "other_or_unspecified",
            "stderr_markers": [],
        })

    def test_bubblewrap_marker_alone_does_not_claim_namespace_failure(self):
        summary = _stderr_summary(b"bubblewrap helper failed")
        self.assertEqual(summary["stderr_category"], "other_or_unspecified")
        self.assertEqual(summary["stderr_markers"], ["bubblewrap"])

    def test_safe_environment_does_not_inherit_ambient_secrets(self):
        with tempfile.TemporaryDirectory() as temp:
            env = _safe_environment(sys.executable, Path(temp))

        self.assertEqual(set(env), {
            "PATH", "HOME", "CODEX_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME",
            "TMPDIR", "LANG", "LC_ALL",
        })
        self.assertNotIn("SUPERVISOR_TOKEN", env)
        self.assertNotIn("OPENAI_API_KEY", env)


if __name__ == "__main__":
    unittest.main()
