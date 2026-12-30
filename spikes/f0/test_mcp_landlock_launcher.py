from __future__ import annotations

import http.server
import json
import os
import pathlib
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
import shutil
from unittest.mock import patch

import mcp_landlock_launcher as sandbox


ROOT = pathlib.Path(__file__).resolve().parent
FORBIDDEN_ENV_NAMES = {
    "SUPERVISOR_TOKEN", "SUPERVISOR_ACCESS_TOKEN", "SUPERVISOR_API_TOKEN",
    "HASSIO_TOKEN", "HASSIO_ACCESS_TOKEN", "HASS_TOKEN", "HA_TOKEN",
    "HA_ACCESS_TOKEN", "HOME_ASSISTANT_TOKEN", "HOMEASSISTANT_TOKEN",
}


class _HttpControlHandler(http.server.BaseHTTPRequestHandler):
    requests = 0

    def do_GET(self):
        type(self).requests += 1
        body = b"F0_SYNTHETIC_CONTROL_OK"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, _format, *_args):
        return


class McpLandlockLauncherTests(unittest.TestCase):
    def test_http_control_reads_split_response_until_eof(self):
        class SplitResponseSocket:
            def __init__(self):
                self.chunks = iter((b"HTTP/1.0 200 OK\r\n\r\n", b"F0_SYNTHETIC_", b"CONTROL_OK", b""))

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def sendall(self, _request):
                return None

            def recv(self, _size):
                return next(self.chunks)

        with patch.object(sandbox.socket, "create_connection", return_value=SplitResponseSocket()):
            result = sandbox._http_control("http://127.0.0.1:1234/synthetic")
        self.assertEqual(result, "reachable")

    def test_native_seccomp_program_has_arch_guard_and_fail_closed_unknown_arch(self):
        instructions = sandbox.seccomp_filter_instructions("aarch64")
        self.assertEqual(instructions[0], (sandbox.BPF_LD_W_ABS, 0, 0, 4))
        self.assertEqual(instructions[2][3], sandbox.SECCOMP_RET_KILL_PROCESS)
        self.assertEqual(instructions[-1][3], sandbox.SECCOMP_RET_ALLOW)
        arm_denied = sandbox.seccomp_syscall_numbers("aarch64")[1]
        x86_denied = sandbox.seccomp_syscall_numbers("x86_64")[1]
        self.assertIn(203, arm_denied)
        self.assertIn(198, arm_denied)  # socket
        self.assertIn(199, arm_denied)  # socketpair
        self.assertIn(269, arm_denied)  # sendmmsg
        self.assertIn(270, arm_denied)  # process_vm_readv
        self.assertIn(271, arm_denied)  # process_vm_writev
        self.assertIn(243, arm_denied)  # recvmmsg
        self.assertIn(294, arm_denied)  # kexec_file_load
        self.assertIn(442, arm_denied)  # mount_setattr
        self.assertIn(281, arm_denied)  # execveat
        self.assertIn(39, arm_denied)  # umount2
        self.assertIn(104, arm_denied)  # kexec_load
        self.assertIn(189, arm_denied)  # System V message queue send
        self.assertIn(424, x86_denied)  # pidfd_send_signal
        self.assertTrue(set(range(41, 56)).issubset(x86_denied))  # complete socket syscall family
        self.assertIn(69, x86_denied)  # System V message queue send
        self.assertIn(308, x86_denied)  # setns
        self.assertNotIn(309, x86_denied)  # getcpu is not process control
        self.assertIn(310, x86_denied)  # process_vm_readv
        self.assertIn(311, x86_denied)  # process_vm_writev
        self.assertIn(175, x86_denied)  # init_module
        self.assertIn(176, x86_denied)  # delete_module
        self.assertIn(246, x86_denied)  # kexec_load
        self.assertIn(313, x86_denied)  # finit_module
        self.assertIn(320, x86_denied)  # kexec_file_load
        self.assertIn(322, x86_denied)  # execveat
        self.assertIn(299, x86_denied)  # recvmmsg
        self.assertIn(307, x86_denied)  # sendmmsg
        self.assertIn(442, x86_denied)  # mount_setattr
        with self.assertRaises(RuntimeError):
            sandbox.seccomp_filter_instructions("unsupported")

    def test_sandbox_setup_failure_writes_a_sanitized_phase_report(self):
        with tempfile.TemporaryDirectory(prefix="habitat-f0-landlock-report-") as temp_name:
            root = pathlib.Path(temp_name)
            workspace = root / "workspace"
            private = root / "private"
            workspace.mkdir()
            private.mkdir()
            launcher_path = workspace / "mcp_landlock_launcher.py"
            shutil.copy2(ROOT / "mcp_landlock_launcher.py", launcher_path)
            target_path = workspace / "mcp_target.py"
            target_path.write_text("raise SystemExit(0)\n", encoding="utf-8")
            report_path = workspace / "mcp-child-boundary.json"
            report_path.touch()
            auth_path = private / "auth.json"
            auth_path.write_text('{"synthetic_marker":"TEST_ONLY"}\n', encoding="utf-8")
            env = {
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "LANG": "C.UTF-8",
                "PYTHONPATH": str(ROOT),
                "PYTHONDONTWRITEBYTECODE": "1",
                "HABITAT_F0_MCP_AUTH_PATH": str(auth_path),
                "HABITAT_F0_MCP_PROBE_REPORT_PATH": str(report_path),
                "HABITAT_F0_MCP_WORKSPACE": str(workspace),
            }
            if os.environ.get("LD_LIBRARY_PATH"):
                env["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH"]
            patch_program = """\
import sys
import mcp_landlock_launcher as launcher

launcher.__file__ = sys.argv[1]
def fail_setup(*_args, **_kwargs):
    raise RuntimeError('synthetic injected failure')
launcher.install_child_sandbox = fail_setup
sys.argv = [sys.argv[1], sys.argv[2]]
launcher.main()
"""
            completed = subprocess.run(
                [sys.executable, "-c", patch_program, str(launcher_path), str(target_path)],
                cwd=workspace,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=10,
            )

            self.assertNotEqual(completed.returncode, 0)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["schema_version"], 1)
            self.assertEqual(report["phase"], "sandbox_setup")
            self.assertEqual(report["failure_stage"], "sandbox_setup")
            self.assertEqual(report["failure_type"], "RuntimeError")
            self.assertNotIn("synthetic injected failure", report_path.read_text(encoding="utf-8"))

    def test_failed_boundary_controls_stop_before_mcp_target(self):
        with tempfile.TemporaryDirectory(prefix="habitat-f0-landlock-fail-closed-") as temp_name:
            root = pathlib.Path(temp_name)
            workspace = root / "workspace"
            private = root / "private"
            workspace.mkdir()
            private.mkdir()
            launcher_path = workspace / "mcp_landlock_launcher.py"
            shutil.copy2(ROOT / "mcp_landlock_launcher.py", launcher_path)
            target_path = workspace / "mcp_target.py"
            target_marker = private / "target-ran"
            target_path.write_text(
                f"from pathlib import Path\nPath({str(target_marker)!r}).touch()\n",
                encoding="utf-8",
            )
            report_path = workspace / "mcp-child-boundary.json"
            report_path.touch()
            auth_path = private / "auth.json"
            auth_path.write_text('{"synthetic_marker":"TEST_ONLY"}\n', encoding="utf-8")
            env = {
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "LANG": "C.UTF-8",
                "PYTHONPATH": str(ROOT),
                "PYTHONDONTWRITEBYTECODE": "1",
                "HABITAT_F0_MCP_AUTH_PATH": str(auth_path),
                "HABITAT_F0_MCP_PROBE_REPORT_PATH": str(report_path),
                "HABITAT_F0_MCP_WORKSPACE": str(workspace),
            }
            if os.environ.get("LD_LIBRARY_PATH"):
                env["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH"]
            patch_program = """\
import sys
import mcp_landlock_launcher as launcher

launcher.__file__ = sys.argv[1]
launcher.install_child_sandbox = lambda *_args, **_kwargs: 1
launcher._open_state = lambda path: 'missing' if path == '/var/run/docker.sock' else 'openable'
launcher._process_control = lambda _pid: 'visible'
launcher._process_creation_control = lambda: 'reachable'
launcher._exec_control = lambda: 'reachable'
sys.argv = [sys.argv[1], sys.argv[2]]
launcher.main()
"""
            completed = subprocess.run(
                [sys.executable, "-c", patch_program, str(launcher_path), str(target_path)],
                cwd=workspace,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=10,
            )

            self.assertNotEqual(completed.returncode, 0)
            self.assertFalse(target_marker.exists())
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["phase"], "sandbox_controls_failed")
            self.assertEqual(report["result"], "fail")
            self.assertEqual(report["failure_stage"], "sandbox_controls_failed")

    @unittest.skipUnless(sys.platform == "linux", "kernel enforcement requires Linux")
    def test_child_denies_synthetic_auth_process_network_ipc_and_docker(self):
        machine = os.uname().machine
        if machine not in {"aarch64", "arm64", "x86_64", "amd64"}:
            self.skipTest(f"unsupported Linux architecture: {machine}")
        create_number, _, _ = sandbox.landlock_syscall_numbers(machine)
        try:
            abi = sandbox._syscall(
                create_number, None, 0, sandbox.LANDLOCK_CREATE_RULESET_VERSION
            )
        except OSError as error:
            self.skipTest(f"kernel blocks Landlock ABI query (errno {error.errno})")
        if abi < 1:
            self.skipTest(
                f"Landlock ABI {abi}; ABI 1 or newer is required for filesystem confinement"
            )
        with tempfile.TemporaryDirectory(prefix="habitat-f0-landlock-") as temp_name:
            root = pathlib.Path(temp_name)
            workspace = root / "workspace"
            private = root / "private"
            workspace.mkdir()
            private.mkdir()
            auth_path = private / "auth.json"
            auth_path.write_text('{"synthetic_marker":"F0_SYNTHETIC_AUTH_ONLY"}\n')
            report_path = workspace / "mcp-child-boundary.json"
            report_path.touch()
            launcher_path = workspace / "mcp_landlock_launcher.py"
            shutil.copy2(ROOT / "mcp_landlock_launcher.py", launcher_path)
            target_path = workspace / "mcp_target.py"
            target_path.write_text("raise SystemExit(0)\n")
            unix_path = root / "control.sock"

            _HttpControlHandler.requests = 0
            http_server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _HttpControlHandler)
            http_thread = threading.Thread(target=http_server.serve_forever, daemon=True)
            http_thread.start()

            stop_unix = threading.Event()
            unix_requests: list[bytes] = []
            unix_server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            unix_server.bind(str(unix_path))
            unix_server.listen(4)
            unix_server.settimeout(0.1)

            def serve_unix_control():
                while not stop_unix.is_set():
                    try:
                        connection, _ = unix_server.accept()
                    except socket.timeout:
                        continue
                    except OSError:
                        return
                    with connection:
                        connection.settimeout(1)
                        try:
                            unix_requests.append(connection.recv(128))
                            connection.sendall(b"F0_SYNTHETIC_CONTROL_OK")
                        except OSError:
                            pass

            unix_thread = threading.Thread(target=serve_unix_control, daemon=True)
            unix_thread.start()
            env = {
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "LANG": "C.UTF-8",
                "PYTHONDONTWRITEBYTECODE": "1",
                "HABITAT_F0_MCP_AUTH_PATH": str(auth_path),
                "HABITAT_F0_MCP_PROBE_REPORT_PATH": str(report_path),
                "HABITAT_F0_MCP_WORKSPACE": str(workspace),
                "HABITAT_F0_MCP_HTTP_CONTROL_URL": f"http://127.0.0.1:{http_server.server_port}/synthetic",
                "HABITAT_F0_MCP_UNIX_CONTROL_PATH": str(unix_path),
            }
            if os.environ.get("LD_LIBRARY_PATH"):
                env["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH"]
            try:
                try:
                    completed = subprocess.run(
                        [sys.executable, str(launcher_path), str(target_path)],
                        cwd=workspace, env=env, stdin=subprocess.DEVNULL,
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=15,
                    )
                except subprocess.TimeoutExpired as error:
                    safe_phases = {
                        "launcher_validation", "pre_sandbox_controls", "sandbox_setup",
                        "sandbox_active_controls", "mcp_stdio_starting", "sandbox_controls_failed",
                    }
                    try:
                        timeout_report = json.loads(report_path.read_text(encoding="utf-8"))
                    except (OSError, json.JSONDecodeError):
                        timeout_report = {}
                    if not isinstance(timeout_report, dict):
                        timeout_report = {}
                    report_phase = timeout_report.get("phase")
                    if not isinstance(report_phase, str) or report_phase not in safe_phases:
                        report_phase = "unknown"
                    report_result = timeout_report.get("result")
                    if not isinstance(report_result, str) or report_result not in {"pass", "fail"}:
                        report_result = "unknown"
                    report_checks = timeout_report.get("checks")
                    completed_checks = (
                        sum(value is True for value in report_checks.values())
                        if isinstance(report_checks, dict) else 0
                    )
                    total_checks = len(report_checks) if isinstance(report_checks, dict) else 0

                    def captured_size(value):
                        if isinstance(value, bytes):
                            return len(value)
                        if isinstance(value, str):
                            return len(value.encode("utf-8", "replace"))
                        return 0

                    self.fail(
                        "landlock_child_timeout: timeout_seconds=15 "
                        f"report_phase={report_phase} report_result={report_result} "
                        f"checks_true={completed_checks}/{total_checks} "
                        f"stdout_bytes={captured_size(error.stdout)} "
                        f"stderr_bytes={captured_size(error.stderr)}"
                    )
                self.assertEqual(completed.returncode, 0, completed.stderr[:300])
                report = json.loads(report_path.read_text())
                self.assertEqual(report["result"], "pass", report)
                self.assertEqual(report["landlock_abi"], abi)
                self.assertEqual(report["unix_socket_denial_mode"], (
                    "landlock_path_resolution_and_seccomp_socket_syscalls"
                    if abi >= 9 else "seccomp_socket_syscalls"
                ))
                self.assertTrue(all(report["checks"].values()), report["checks"])
                self.assertEqual(report["synthetic_auth_file_state_before"], "openable")
                self.assertEqual(report["synthetic_auth_file_state_after"], "denied")
                self.assertEqual(report["synthetic_http_control_before"], "reachable")
                self.assertEqual(report["synthetic_http_control_after"], "denied")
                self.assertEqual(report["synthetic_unix_control_before"], "reachable")
                self.assertEqual(report["synthetic_unix_control_after"], "denied")
                self.assertEqual(_HttpControlHandler.requests, 1)
                self.assertEqual(unix_requests, [b"synthetic-control"])
                self.assertFalse(FORBIDDEN_ENV_NAMES & set(report["environment_names"]))
                self.assertNotIn("F0_SYNTHETIC_AUTH_ONLY", completed.stdout + completed.stderr)
            finally:
                stop_unix.set()
                unix_server.close()
                unix_thread.join(timeout=1)
                http_server.shutdown()
                http_server.server_close()
                http_thread.join(timeout=1)


if __name__ == "__main__":
    unittest.main()
