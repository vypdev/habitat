import json
import sys
import tempfile
import unittest
from pathlib import Path

from codex_stable_host_sandbox_probe import _safe_environment, _stderr_summary, run_probe


class StableHostSandboxProbeTests(unittest.TestCase):
    def make_cli(self, root: Path, version: str, sandbox_stderr: str = "", sandbox_exit: int = 0) -> Path:
        cli = root / "codex"
        cli.write_text(
            "#!/usr/bin/env python3\n"
            "import sys\n"
            f"VERSION = {version!r}\n"
            f"SANDBOX_STDERR = {sandbox_stderr!r}\n"
            f"SANDBOX_EXIT = {sandbox_exit!r}\n"
            "if sys.argv[1:] == ['--version']:\n"
            "    print(VERSION)\n"
            "else:\n"
            "    sys.stderr.write(SANDBOX_STDERR)\n"
            "    raise SystemExit(SANDBOX_EXIT)\n",
            encoding="utf-8",
        )
        cli.chmod(0o700)
        return cli

    def test_exact_runtime_and_host_sandbox_success_pass(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            cli = self.make_cli(root, "codex-cli 0.180.0")
            report = run_probe(str(cli), sys.executable, temp_root=temp)

        self.assertEqual(report["result"], "pass")
        self.assertTrue(report["runtime_version_matches_lock"])
        self.assertEqual(report["sandbox_exit_code"], 0)
        self.assertEqual(report["sandbox_stderr_bytes"], 0)
        self.assertTrue(report["private_codex_home_used"])
        self.assertFalse(report["private_auth_file_present"])

    def test_namespace_failure_keeps_only_safe_category_and_markers(self):
        raw_error = "bubblewrap: no permissions to create new namespace /private/tmp/secret-auth-path"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            cli = self.make_cli(root, "codex-cli 0.180.0", raw_error, 1)
            report = run_probe(str(cli), sys.executable, temp_root=temp)

        self.assertEqual(report["result"], "fail")
        self.assertEqual(report["sandbox_exit_code"], 1)
        self.assertEqual(report["sandbox_stderr_category"], "namespace_setup")
        self.assertEqual(report["sandbox_stderr_markers"], ["bubblewrap", "namespace"])
        self.assertNotIn(raw_error, json.dumps(report))
        self.assertFalse(report["raw_stderr_retained"])

    def test_runtime_version_mismatch_fails_before_sandbox_command(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            cli = self.make_cli(root, "codex-cli 0.181.0-alpha.32")
            report = run_probe(str(cli), sys.executable, temp_root=temp)

        self.assertEqual(report["result"], "fail")
        self.assertFalse(report["runtime_version_matches_lock"])
        self.assertFalse(report["sandbox_command_started"])
        self.assertIsNone(report["sandbox_exit_code"])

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
