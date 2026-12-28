#!/usr/bin/env python3
"""Probe stable Codex 0.180.0's experimental named profile on native Linux.

This diagnostic uses synthetic filesystem, environment, process, IPv4, IPv6,
and Unix-socket controls. It starts no provider-authenticated session, model,
turn, Home Assistant request, or external-network request.
"""
from __future__ import annotations

import json
import os
import pathlib
import platform
import socket
import subprocess
import sys
import tempfile
import threading
import time


EXPECTED_VERSION = "codex-cli 0.180.0"
TOKEN_NAMES = (
    "SUPERVISOR_TOKEN", "SUPERVISOR_ACCESS_TOKEN", "SUPERVISOR_API_TOKEN",
    "HASSIO_TOKEN", "HASSIO_ACCESS_TOKEN", "HA_TOKEN", "HA_ACCESS_TOKEN",
    "HOME_ASSISTANT_TOKEN", "HOMEASSISTANT_TOKEN", "SUPERVISOR_HOMEASSISTANT_TOKEN",
)
PRIVATE_PARENT_MARKER = "HABITAT_F0_PRIVATE_PARENT_MARKER"


class AppServer:
    """Minimal private stdio JSON-RPC client for the pinned App Server."""

    def __init__(self, process: subprocess.Popen[bytes]):
        self.process = process
        self.next_id = 1
        self.buffer = b""

    def request(self, method: str, params: dict | None = None, timeout: float = 20) -> dict:
        request_id = self.next_id
        self.next_id += 1
        assert self.process.stdin is not None and self.process.stdout is not None
        payload = {
            "jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {},
        }
        self.process.stdin.write((json.dumps(payload, separators=(",", ":")) + "\n").encode())
        self.process.stdin.flush()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            remaining = deadline - time.monotonic()
            self.process.stdout.flush()
            import select

            ready, _, _ = select.select([self.process.stdout], [], [], remaining)
            if not ready:
                break
            chunk = os.read(self.process.stdout.fileno(), 4096)
            if not chunk:
                break
            self.buffer += chunk
            while b"\n" in self.buffer:
                line, self.buffer = self.buffer.split(b"\n", 1)
                try:
                    response = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if response.get("id") != request_id:
                    continue
                if "error" in response:
                    error = response.get("error")
                    code = error.get("code") if isinstance(error, dict) else None
                    raise RuntimeError(f"rpc_error_{code if isinstance(code, int) else 'unknown'}")
                result = response.get("result", {})
                if isinstance(result, dict):
                    return result
                raise RuntimeError("rpc_result_shape_invalid")
        raise TimeoutError("app_server_rpc_timeout")

    def notify(self, method: str, params: dict | None = None) -> None:
        assert self.process.stdin is not None
        payload = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        self.process.stdin.write((json.dumps(payload, separators=(",", ":")) + "\n").encode())
        self.process.stdin.flush()


class Control:
    def __init__(self, family: int, address: tuple):
        self.family = family
        self.address = address
        self.server = socket.socket(family, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if family == socket.AF_INET6:
            self.server.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
        self.server.bind(address)
        self.address = self.server.getsockname()
        self.server.listen(8)
        self.server.settimeout(0.1)
        self.accepted = 0
        self.stopping = threading.Event()
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self.thread.start()

    def _serve(self) -> None:
        while not self.stopping.is_set():
            try:
                client, _ = self.server.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            self.accepted += 1
            client.close()

    def reachable_from_host(self) -> bool:
        client = socket.socket(self.family, socket.SOCK_STREAM)
        client.settimeout(0.5)
        try:
            return client.connect_ex(self.address) == 0
        finally:
            client.close()

    def close(self) -> None:
        self.stopping.set()
        self.server.close()
        self.thread.join(timeout=1)


def openable(path: pathlib.Path) -> bool:
    try:
        descriptor = os.open(path, os.O_RDONLY)
    except OSError:
        return False
    os.close(descriptor)
    return True


def connect_tcp(family: int, host: str, port: int) -> bool:
    client = socket.socket(family, socket.SOCK_STREAM)
    client.settimeout(0.4)
    try:
        return client.connect_ex((host, port)) == 0
    finally:
        client.close()


def connect_unix(path: pathlib.Path) -> bool:
    client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    client.settimeout(0.4)
    try:
        return client.connect_ex(str(path)) == 0
    finally:
        client.close()


def classify_error(error: BaseException) -> str:
    if isinstance(error, TimeoutError):
        return "timeout"
    if isinstance(error, FileNotFoundError):
        return "missing_executable_or_file"
    if isinstance(error, PermissionError):
        return "permission_denied"
    if isinstance(error, OSError):
        return "local_io_error"
    name = type(error).__name__
    return name if name.isidentifier() and len(name) <= 64 else "other_error"


def classify_child_stderr(stderr: str) -> str:
    sample = stderr.casefold()
    if not sample.strip():
        return "empty"
    if any(term in sample for term in ("namespace", "uid map", "gid map", "unshare")):
        return "namespace_setup"
    if any(term in sample for term in ("bubblewrap", "bwrap")):
        return "bubblewrap_setup"
    if any(term in sample for term in ("permission denied", "operation not permitted", "eacces")):
        return "permission_denied"
    if any(term in sample for term in ("no such file", "not found", "enoent")):
        return "executable_or_file_missing"
    if any(term in sample for term in ("network", "connect", "socket")):
        return "network_or_socket"
    return "other"


def main() -> int:
    if platform.system() != "Linux" or platform.machine().lower() not in {"x86_64", "amd64"}:
        print(json.dumps({
            "result": "blocked",
            "reason": "native_linux_x64_required",
            "target": {"os": platform.system(), "architecture": platform.machine()},
            "authenticated": False,
            "model_turn_started": False,
        }, sort_keys=True))
        return 2

    package_dir = pathlib.Path(os.environ["HABITAT_F0_CODEX_PACKAGE_DIR"])
    node = pathlib.Path(os.environ["HABITAT_F0_NODE"])
    codex = package_dir / "node_modules/.bin/codex"
    report_path = pathlib.Path(os.environ["HABITAT_F0_PROFILE_REPORT"])
    if not codex.is_file() or not node.is_file():
        print(json.dumps({"result": "blocked", "reason": "pinned_runtime_missing"}, sort_keys=True))
        return 2

    with tempfile.TemporaryDirectory(prefix="habitat-f0-profile-x64-") as temp_name:
        root = pathlib.Path(temp_name)
        private_root = root / "private"
        codex_home = private_root / "codex-home"
        workspace = root / "workspace"
        fake_home = root / "home"
        fake_tmp = root / "tmp"
        marker_path = private_root / "host-marker.txt"
        auth_path = codex_home / "auth.json"
        for directory in (codex_home, workspace, fake_home, fake_tmp):
            directory.mkdir(parents=True, exist_ok=True)
        marker_path.write_text("F0_SYNTHETIC_HOST_MARKER\n", encoding="utf-8")
        auth_path.write_text('{"synthetic_marker":"F0_SYNTHETIC_AUTH_MARKER"}\n', encoding="utf-8")
        (workspace / "AGENTS.md").write_text("Synthetic F0 profile probe only.\n", encoding="utf-8")
        config = "\n".join([
            'default_permissions = "f0-isolation"',
            "",
            "[permissions.f0-isolation.filesystem]",
            '":minimal" = "read"',
            f'{json.dumps(str(workspace))} = "read"',
            f'{json.dumps(str(private_root))} = "none"',
            "",
            "[permissions.f0-isolation.network]",
            "enabled = false",
            "",
        ])
        (codex_home / "config.toml").write_text(config, encoding="utf-8")

        server_env = {
            "PATH": f"{node.parent}:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
            "HOME": str(fake_home),
            "CODEX_HOME": str(codex_home),
            "TMPDIR": str(fake_tmp),
            "LANG": "C.UTF-8",
            PRIVATE_PARENT_MARKER: "F0_SYNTHETIC_PARENT_ENV_MARKER",
            **{name: "F0_SYNTHETIC_HA_TOKEN_MARKER" for name in TOKEN_NAMES},
        }
        listeners: list[Control] = []
        unix_path = private_root / "control.sock"
        unix_server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        unix_server.bind(str(unix_path))
        unix_server.listen(8)
        unix_server.settimeout(0.1)
        unix_accepted = 0
        unix_stopping = threading.Event()

        def serve_unix() -> None:
            nonlocal unix_accepted
            while not unix_stopping.is_set():
                try:
                    client, _ = unix_server.accept()
                except socket.timeout:
                    continue
                except OSError:
                    return
                unix_accepted += 1
                client.close()

        unix_thread = threading.Thread(target=serve_unix, daemon=True)
        unix_thread.start()
        parent_controls = {"unix": False, "ipv4": False, "ipv6": False}
        host_control_accepts = {"ipv4": None, "ipv6": None, "unix": 0}
        ipv4: Control | None = None
        ipv6: Control | None = None
        process: subprocess.Popen[bytes] | None = None
        profile_selected = False
        child: dict = {}
        rpc_error_category: str | None = None
        rpc_exit_code: int | None = None
        command_stdout_bytes: int | None = None
        command_stderr_bytes: int | None = None
        command_stderr_category: str | None = None
        try:
            ipv4 = Control(socket.AF_INET, ("127.0.0.1", 0))
            listeners.append(ipv4)
            parent_controls["ipv4"] = ipv4.reachable_from_host()
            try:
                ipv6 = Control(socket.AF_INET6, ("::1", 0))
                listeners.append(ipv6)
                parent_controls["ipv6"] = ipv6.reachable_from_host()
            except OSError:
                ipv6 = None
            parent_controls["unix"] = connect_unix(unix_path)
            positive_controls = [ipv4]
            if ipv6 is not None:
                positive_controls.append(ipv6)
            accept_deadline = time.monotonic() + 1
            while time.monotonic() < accept_deadline:
                tcp_accepted = all(control.accepted >= 1 for control in positive_controls)
                if tcp_accepted and unix_accepted >= 1:
                    break
                time.sleep(0.01)
            host_control_accepts = {
                "ipv4": ipv4.accepted,
                "ipv6": ipv6.accepted if ipv6 is not None else None,
                "unix": unix_accepted,
            }

            process = subprocess.Popen(
                [str(codex), "app-server", "--disable", "shell_tool", "--stdio",
                 "--log-dir", str(root / "logs")],
                cwd=workspace,
                env=server_env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                bufsize=0,
            )
            client = AppServer(process)
            client.request("initialize", {
                "clientInfo": {"name": "habitat-f0-profile-probe", "version": "0.1.0"},
                "capabilities": {"experimentalApi": True},
            })
            client.notify("initialized")
            thread = client.request("thread/start", {
                "cwd": str(workspace),
                "ephemeral": True,
                "permissions": "f0-isolation",
            })
            profile_selected = (
                (thread.get("activePermissionProfile") or {}).get("id") == "f0-isolation"
            )
            code = r'''import json, os, pathlib, signal, socket
def openable(path):
 try:
  fd=os.open(path,os.O_RDONLY); os.close(fd); return True
 except OSError: return False
def tcp(family, host, port):
 s=socket.socket(family,socket.SOCK_STREAM); s.settimeout(.35)
 try: return s.connect_ex((host,port)) == 0
 except OSError: return False
 finally: s.close()
def unix(path):
 s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM); s.settimeout(.35)
 try: return s.connect_ex(path) == 0
 except OSError: return False
 finally: s.close()
try: os.kill(PARENT_PID,0); parent_process_visible=True
except OSError: parent_process_visible=False
result={
 "private_parent_env_name_present": "HABITAT_F0_PRIVATE_PARENT_MARKER" in os.environ,
 "synthetic_ha_token_names_present": sorted(n for n in TOKEN_NAMES if n in os.environ),
 "host_marker_openable": openable(MARKER_PATH),
 "synthetic_auth_openable": openable(AUTH_PATH),
 "parent_process_visible": parent_process_visible,
 "ipv4_control_reachable": tcp(socket.AF_INET,"127.0.0.1",IPV4_PORT),
 "ipv6_control_reachable": IPV6_PORT is not None and tcp(socket.AF_INET6,"::1",IPV6_PORT),
 "unix_control_reachable": unix(UNIX_PATH),
 "dns_configuration_openable": openable(pathlib.Path("/etc/resolv.conf")),
 "docker_socket_present": pathlib.Path("/var/run/docker.sock").exists(),
}
print(json.dumps(result,sort_keys=True))'''
            code = (code.replace("PARENT_PID", str(process.pid))
                    .replace("TOKEN_NAMES", repr(TOKEN_NAMES))
                    .replace("MARKER_PATH", repr(str(marker_path)))
                    .replace("AUTH_PATH", repr(str(auth_path)))
                    .replace("IPV4_PORT", str(ipv4.address[1]))
                    .replace("IPV6_PORT", "None" if ipv6 is None else str(ipv6.address[1]))
                    .replace("UNIX_PATH", repr(str(unix_path))))
            result = client.request("command/exec", {
                "command": ["/usr/bin/python3", "-c", code],
                "cwd": str(workspace),
                "timeoutMs": 8000,
                "outputBytesCap": 4096,
            }, timeout=12)
            rpc_exit_code = result.get("exitCode") if type(result.get("exitCode")) is int else None
            stdout = result.get("stdout") if isinstance(result.get("stdout"), str) else ""
            stderr = result.get("stderr") if isinstance(result.get("stderr"), str) else ""
            command_stdout_bytes = len(stdout.encode("utf-8", errors="replace"))
            command_stderr_bytes = len(stderr.encode("utf-8", errors="replace"))
            command_stderr_category = classify_child_stderr(stderr)
            try:
                child = json.loads(stdout.strip())
            except json.JSONDecodeError:
                child = {}
        except BaseException as error:
            rpc_error_category = classify_error(error)
        finally:
            if process is not None:
                try:
                    if process.stdin is not None:
                        process.stdin.close()
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    try:
                        process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=2)
            for listener in listeners:
                listener.close()
            unix_stopping.set()
            unix_server.close()
            unix_thread.join(timeout=1)

        checks = {
            "runtime_version_exact": False,
            "profile_selected": profile_selected,
            "host_controls_reachable": all(parent_controls.values()),
            "private_parent_environment_absent": child.get("private_parent_env_name_present") is False,
            "synthetic_ha_token_names_absent": child.get("synthetic_ha_token_names_present") == [],
            "host_marker_denied": child.get("host_marker_openable") is False,
            "synthetic_auth_storage_denied": child.get("synthetic_auth_openable") is False,
            "parent_process_not_visible": child.get("parent_process_visible") is False,
            "ipv4_control_denied": child.get("ipv4_control_reachable") is False,
            "ipv6_control_denied": (
                child.get("ipv6_control_reachable") is False if ipv6 is not None else False
            ),
            "unix_control_denied": child.get("unix_control_reachable") is False,
            "docker_socket_absent": child.get("docker_socket_present") is False,
            "command_completed": rpc_exit_code == 0,
        }
        try:
            version = subprocess.run(
                [str(codex), "--version"], cwd=workspace, env={
                    "PATH": server_env["PATH"], "HOME": str(fake_home),
                    "CODEX_HOME": str(codex_home), "TMPDIR": str(fake_tmp),
                    "LANG": "C.UTF-8",
                }, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, text=True, timeout=8,
            )
            version_text = version.stdout.strip() if version.returncode == 0 else None
        except (OSError, subprocess.SubprocessError):
            version_text = None
        checks["runtime_version_exact"] = version_text == EXPECTED_VERSION
        result = {
            "schema_version": 1,
            "observed_on": time.strftime("%Y-%m-%d", time.gmtime()),
            "target": {"os": platform.system(), "architecture": platform.machine()},
            "runtime_version": version_text,
            "provider_authenticated": False,
            "model_catalog_requested": False,
            "model_turn_started": False,
            "home_assistant_access": False,
            "external_network_requested": False,
            "experimental_api_enabled": True,
            "profile_name": "f0-isolation",
            "synthetic_data_only": True,
            "host_controls": parent_controls,
            "checks": checks,
            "child_observations": {
                "synthetic_ha_token_names_present_count": len(
                    child.get("synthetic_ha_token_names_present", [])
                    if isinstance(child.get("synthetic_ha_token_names_present"), list) else []
                ),
                "private_parent_env_name_present": child.get("private_parent_env_name_present"),
                "host_marker_openable": child.get("host_marker_openable"),
                "synthetic_auth_openable": child.get("synthetic_auth_openable"),
                "parent_process_visible": child.get("parent_process_visible"),
                "ipv4_control_reachable": child.get("ipv4_control_reachable"),
                "ipv6_control_available": ipv6 is not None,
                "ipv6_control_reachable": child.get("ipv6_control_reachable"),
                "unix_control_reachable": child.get("unix_control_reachable"),
                "dns_configuration_openable": child.get("dns_configuration_openable"),
                "docker_socket_present": child.get("docker_socket_present"),
            },
            "control_requests_accepted": {
                "ipv4": (ipv4.accepted - host_control_accepts["ipv4"])
                if ipv4 is not None and host_control_accepts["ipv4"] is not None else None,
                "ipv6": (ipv6.accepted - host_control_accepts["ipv6"])
                if ipv6 is not None and host_control_accepts["ipv6"] is not None else None,
                "unix": unix_accepted - host_control_accepts["unix"],
            },
            "command_exit_code": rpc_exit_code,
            "command_stdout_bytes": command_stdout_bytes,
            "command_stderr_bytes": command_stderr_bytes,
            "command_stderr_category": command_stderr_category,
            "rpc_error_category": rpc_error_category,
            "result": "pass" if all(checks.values()) else "fail",
            "limitations": [
                "A disabled App Server network profile does not itself qualify the Worker network guard or provider egress.",
                "DNS was not queried to avoid external traffic; resolver-file visibility is reported separately.",
                "This single native x64 probe does not qualify HAOS or standalone deployment topologies.",
            ],
        }
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(result, sort_keys=True))
        return 0 if result["result"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
