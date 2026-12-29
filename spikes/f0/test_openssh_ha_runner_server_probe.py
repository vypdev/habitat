from __future__ import annotations

import pathlib
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from openssh_ha_runner_server_probe import (  # noqa: E402
    EXPECTED_SSHD_SETTINGS,
    PORT,
    ProbeError,
    _effective_settings,
    _one_shot_claim_statement,
    _parse_public_key,
    _port_bind_failure_category,
    _write_launcher,
)
import openssh_ha_runner_server_probe as probe  # noqa: E402


class OpenSSHHaRunnerServerProbeTests(unittest.TestCase):
    def test_ha_terminal_probe_uses_the_preflighted_alternate_port(self) -> None:
        self.assertEqual(PORT, 2223)
        repository = pathlib.Path(__file__).resolve().parents[2]
        workflow = (repository / ".github/workflows/f0-pr-tests.yml").read_text(encoding="utf-8")
        self.assertIn("temporary host-key-pinned SSH endpoint on runner port 2223", workflow)

    def test_one_shot_claim_allows_only_the_first_forced_command(self) -> None:
        with tempfile.TemporaryDirectory(prefix="worker claim '") as name:
            claim_file = pathlib.Path(name) / "session.claimed"
            statement = _one_shot_claim_statement(claim_file)
            shell = statement + "; printf 'worker_started\\n'"

            with ThreadPoolExecutor(max_workers=8) as pool:
                results = list(pool.map(
                    lambda _index: subprocess.run(
                        ["/bin/sh", "-c", shell], capture_output=True, text=True, check=False,
                    ),
                    range(8),
                ))

            accepted = [result for result in results if result.returncode == 0]
            rejected = [result for result in results if result.returncode == 73]
            self.assertEqual(len(accepted), 1)
            self.assertEqual(accepted[0].stdout, "worker_started\n")
            self.assertEqual(len(rejected), 7)
            self.assertTrue(all(result.stdout == "" for result in rejected))

    def test_ha_runner_job_sets_up_node_before_locked_runtime_install(self) -> None:
        repository = pathlib.Path(__file__).resolve().parents[2]
        workflow = (repository / ".github/workflows/f0-pr-tests.yml").read_text(encoding="utf-8")
        self.assertNotRegex(workflow, r"(?m)^\s*push:")

        job = workflow.split("  ha-runner-app-server-ssh:", 1)[1]
        job = job.split("\n  ha-runner-ssh-identity:", 1)[0]
        self.assertIn("if: github.event_name == 'workflow_dispatch' && inputs.run_ha_runner_app_server_ssh_probe", job)
        self.assertLess(
            job.index("actions/setup-node@949feb2413d6458794dcd2491c4babbbce0c15c1"),
            job.index("npm ci --ignore-scripts"),
        )
        self.assertIn('test "$(node --version)" = v24.20.0', job)
        self.assertIn("npm --version", job)

    def test_runner_port_diagnostic_is_bind_only_and_has_no_push_trigger(self) -> None:
        repository = pathlib.Path(__file__).resolve().parents[2]
        workflow = (repository / ".github/workflows/f0-pr-tests.yml").read_text(encoding="utf-8")
        self.assertNotRegex(workflow, r"(?m)^\s*push:")
        self.assertIn("run_runner_ssh_port_preflight:", workflow)
        self.assertIn("if: github.event_name == 'pull_request' || inputs.run_runner_ssh_port_preflight", workflow)
        self.assertIn("python3 spikes/f0/runner_ssh_port_preflight_probe.py", workflow)
        probe_source = (repository / "spikes/f0/runner_ssh_port_preflight_probe.py").read_text(encoding="utf-8")
        self.assertNotIn(".listen(", probe_source)
        self.assertIn("PORTS = (2222, 2223)", probe_source)

    def test_port_bind_failures_have_safe_fixed_categories(self) -> None:
        import errno

        self.assertEqual(
            _port_bind_failure_category(OSError(errno.EADDRINUSE, "private detail")),
            "temporary_ssh_port_in_use",
        )

    def test_public_key_accepts_only_one_ed25519_line(self) -> None:
        self.assertEqual(
            _parse_public_key("ssh-ed25519 YWJj synthetic-comment"),
            ("ssh-ed25519", "YWJj"),
        )

    def test_public_key_rejects_other_key_types_and_multiple_lines(self) -> None:
        with self.assertRaises(ProbeError) as key_type_error:
            _parse_public_key("ssh-rsa YWJj synthetic-comment")
        self.assertEqual(key_type_error.exception.category, "client_key_must_be_ed25519")
        with self.assertRaises(ProbeError) as shape_error:
            _parse_public_key("ssh-ed25519 YWJj\nssh-ed25519 ZGVm")
        self.assertEqual(shape_error.exception.category, "client_key_shape_invalid")

    def test_effective_settings_parse_all_required_deny_controls(self) -> None:
        output = "\n".join(f"{key} {value}" for key, value in EXPECTED_SSHD_SETTINGS.items())
        self.assertEqual(_effective_settings(output), EXPECTED_SSHD_SETTINGS)

    def test_launcher_is_fixed_and_clears_the_worker_environment(self) -> None:
        with tempfile.TemporaryDirectory(prefix="worker path '") as name:
            root = pathlib.Path(name)
            launcher = root / "launcher"
            _write_launcher(
                launcher,
                package_dir=root / "codex package",
                node_path=pathlib.Path("/usr/bin/node"),
                completion_file=root / "worker status",
            )
            content = launcher.read_text(encoding="ascii")
            self.assertIn("--unshare-user --unshare-pid --unshare-net --unshare-ipc --unshare-uts", content)
            self.assertIn("--clearenv --cap-drop ALL", content)
            self.assertIn("--disable shell_tool --stdio", content)
            self.assertIn("/runtime/codex/node_modules/@openai/codex/bin/codex.js", content)
            self.assertIn("worker status", content)
            self.assertLess(content.index("set -C"), content.index("/usr/bin/bwrap"))
            self.assertEqual(launcher.stat().st_mode & 0o777, 0o700)

    def test_launcher_mounts_lib64_when_the_host_has_it(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = pathlib.Path(name)
            launcher = root / "launcher"
            exists = lambda path: str(path) == "/lib64"
            with mock.patch.object(probe.pathlib.Path, "exists", exists):
                _write_launcher(
                    launcher,
                    package_dir=root,
                    node_path=pathlib.Path("/usr/bin/node"),
                    completion_file=root / "done",
                )
            content = launcher.read_text(encoding="ascii")
            self.assertIn("--ro-bind /lib64 /lib64 \\\n  --proc", content)
            self.assertNotIn("\n+", content)


if __name__ == "__main__":
    unittest.main()
