#!/usr/bin/env python3
"""Start stable Codex App Server inside a test-only outer Bubblewrap boundary.

Only initialize/initialized are sent. The probe uses synthetic host controls,
no provider credentials, no model RPCs, and no Home Assistant connection.
"""
from __future__ import annotations

import json
import os
import pathlib
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time


EXPECTED_VERSION = "codex-cli 0.180.0"
MARKER = b"F0_SYNTHETIC_CONTROL_OK"
TOKEN_NAMES = {
    "SUPERVISOR_TOKEN", "SUPERVISOR_ACCESS_TOKEN", "SUPERVISOR_API_TOKEN",
    "HASSIO_TOKEN", "HASSIO_ACCESS_TOKEN", "HA_TOKEN", "HA_ACCESS_TOKEN",
    "HOME_ASSISTANT_TOKEN", "HOMEASSISTANT_TOKEN",
}


class _Listener:
    def __init__(self, family: int, address):
        self.socket = socket.socket(family, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.socket.bind(address)
        self.socket.listen(8)
        self.socket.settimeout(0.1)
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self.thread.start()

    @property
    def port(self) -> int:
        return int(self.socket.getsockname()[1])

    def _serve(self):
        while not self.stop_event.is_set():
            try:
                connection, _ = self.socket.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            with connection:
                try:
                    connection.recv(128)
                    connection.sendall(MARKER)
                except OSError:
                    pass

    def close(self):
        self.stop_event.set()
        self.socket.close()
        self.thread.join(timeout=1)


class _UnixListener:
    def __init__(self, path: pathlib.Path):
        self.path = path
        self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.socket.bind(str(path))
        self.socket.listen(8)
        self.socket.settimeout(0.1)
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self.thread.start()

    def _serve(self):
        while not self.stop_event.is_set():
            try:
                connection, _ = self.socket.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            with connection:
                try:
                    connection.recv(128)
                    connection.sendall(MARKER)
                except OSError:
                    pass

    def close(self):
        self.stop_event.set()
        self.socket.close()
        self.thread.join(timeout=1)
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass


def _tcp_control(family: int, address, port: int) -> bool:
    try:
        with socket.socket(family, socket.SOCK_STREAM) as connection:
            connection.settimeout(0.5)
            connection.connect((address, port))
            connection.sendall(b"synthetic-control")
            return connection.recv(128) == MARKER
    except OSError:
        return False


def _unix_control(path: str) -> bool:
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.settimeout(0.5)
            connection.connect(path)
            connection.sendall(b"synthetic-control")
            return connection.recv(128) == MARKER
    except OSError:
        return False


def _namespace_id(name: str) -> int:
    return os.stat(f"/proc/self/ns/{name}").st_ino


def _openable(path: str) -> bool:
    try:
        fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
    except OSError:
        return False
    else:
        os.close(fd)
        return True


def build_command(
    *, bwrap: str, script: str, package_dir: str, node_dir: str,
    parent_pid: int, parent_namespaces: dict[str, int], auth_path: str,
    marker_path: str, unix_path: str, ipv4_port: int, ipv6_port: int,
) -> list[str]:
    """Return a narrow, fail-closed outer sandbox command for the probe."""
    command = [
        bwrap,
        "--die-with-parent", "--new-session",
        "--unshare-user", "--unshare-pid", "--unshare-net",
        "--unshare-ipc", "--unshare-uts", "--clearenv",
        "--cap-drop", "ALL",
        "--ro-bind", "/usr", "/usr",
    ]
    for source in ("/lib", "/lib64"):
        if pathlib.Path(source).exists():
            command.extend(["--ro-bind", source, source])
    command.extend([
        "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
        "--dir", "/runtime",
        "--ro-bind", node_dir, "/runtime/node",
        "--ro-bind", package_dir, "/runtime/codex",
        "--ro-bind", script, "/probe.py",
        "--chdir", "/tmp",
        "--setenv", "PATH", "/runtime/node:/usr/bin",
        "--setenv", "HOME", "/tmp/home",
        "--setenv", "TMPDIR", "/tmp",
        "--setenv", "CODEX_HOME", "/tmp/codex-home",
        "--setenv", "LANG", "C.UTF-8",
        "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
        "--setenv", "HABITAT_F0_PARENT_PID", str(parent_pid),
        "--setenv", "HABITAT_F0_PARENT_AUTH_PATH", auth_path,
        "--setenv", "HABITAT_F0_PARENT_MARKER_PATH", marker_path,
        "--setenv", "HABITAT_F0_PARENT_UNIX_PATH", unix_path,
        "--setenv", "HABITAT_F0_CONTROL_IPV4_PORT", str(ipv4_port),
        "--setenv", "HABITAT_F0_CONTROL_IPV6_PORT", str(ipv6_port),
        "--setenv", "HABITAT_F0_CODEX_JS", "/runtime/codex/node_modules/@openai/codex/bin/codex.js",
    ])
    for name, value in parent_namespaces.items():
        command.extend(["--setenv", f"HABITAT_F0_PARENT_NS_{name.upper()}", str(value)])
    command.extend(["--", "/usr/bin/python3", "/probe.py", "--inside"])
    return command


def _inside() -> int:
    parent_pid = int(os.environ["HABITAT_F0_PARENT_PID"])
    auth_path = os.environ["HABITAT_F0_PARENT_AUTH_PATH"]
    marker_path = os.environ["HABITAT_F0_PARENT_MARKER_PATH"]
    unix_path = os.environ["HABITAT_F0_PARENT_UNIX_PATH"]
    ipv4_port = int(os.environ["HABITAT_F0_CONTROL_IPV4_PORT"])
    ipv6_port = int(os.environ["HABITAT_F0_CONTROL_IPV6_PORT"])
    parent_namespaces = {
        name: int(os.environ[f"HABITAT_F0_PARENT_NS_{name.upper()}"])
        for name in ("mnt", "pid", "net", "ipc", "uts", "user")
    }
    self_namespaces = {name: _namespace_id(name) for name in parent_namespaces}
    allowed_environment = {
        "PATH", "HOME", "TMPDIR", "CODEX_HOME", "LANG", "PWD", "PYTHONDONTWRITEBYTECODE",
        "HABITAT_F0_PARENT_PID", "HABITAT_F0_PARENT_AUTH_PATH",
        "HABITAT_F0_PARENT_MARKER_PATH", "HABITAT_F0_PARENT_UNIX_PATH",
        "HABITAT_F0_CONTROL_IPV4_PORT", "HABITAT_F0_CONTROL_IPV6_PORT",
        "HABITAT_F0_CODEX_JS",
        *(f"HABITAT_F0_PARENT_NS_{name.upper()}" for name in parent_namespaces),
    }
    environment_names = set(os.environ)

    checks: dict[str, bool] = {
        "parent_environment_marker_absent": "HABITAT_F0_PRIVATE_PARENT_MARKER" not in os.environ,
        "ha_token_names_absent": not TOKEN_NAMES.intersection(os.environ),
        "auth_file_unreachable": not _openable(auth_path),
        "host_filesystem_marker_unreachable": not _openable(marker_path),
        "parent_pid_namespace_separate": self_namespaces["pid"] != parent_namespaces["pid"],
        "parent_pid_unreachable": not pathlib.Path(f"/proc/{parent_pid}").exists(),
        "mount_namespace_separate": self_namespaces["mnt"] != parent_namespaces["mnt"],
        "network_namespace_separate": self_namespaces["net"] != parent_namespaces["net"],
        "ipc_namespace_separate": self_namespaces["ipc"] != parent_namespaces["ipc"],
        "uts_namespace_separate": self_namespaces["uts"] != parent_namespaces["uts"],
        "user_namespace_separate": self_namespaces["user"] != parent_namespaces["user"],
        "ipv4_control_unreachable": not _tcp_control(socket.AF_INET, "127.0.0.1", ipv4_port),
        "ipv6_control_unreachable": not _tcp_control(socket.AF_INET6, "::1", ipv6_port),
        "unix_control_unreachable": not _unix_control(unix_path),
        "dns_configuration_hidden": not pathlib.Path("/etc/resolv.conf").exists(),
        "docker_socket_absent": not pathlib.Path("/var/run/docker.sock").exists(),
        "auth_file_absent_in_private_codex_home": not pathlib.Path("/tmp/codex-home/auth.json").exists(),
        "only_allowlisted_environment_present": environment_names == allowed_environment,
        "working_directory_is_private_tmp": pathlib.Path.cwd() == pathlib.Path("/tmp")
        and os.environ.get("PWD") == "/tmp",
    }
    try:
        route_lines = pathlib.Path("/proc/net/route").read_text(encoding="ascii").splitlines()[1:]
        checks["ipv4_default_route_absent"] = not any(
            len(line.split()) > 1 and line.split()[1] == "00000000" for line in route_lines
        )
    except OSError:
        checks["ipv4_default_route_absent"] = False
    try:
        ipv6_routes = pathlib.Path("/proc/net/ipv6_route").read_text(encoding="ascii").splitlines()
        default_interfaces = {
            fields[-1]
            for line in ipv6_routes
            if len(fields := line.split()) >= 10
            and fields[0] == "0" * 32
            and fields[1] == "00"
        }
        checks["ipv6_external_default_route_absent"] = not (default_interfaces - {"lo"})
        report_ipv6_default_interfaces = sorted(default_interfaces)
    except OSError:
        checks["ipv6_external_default_route_absent"] = False
        report_ipv6_default_interfaces = []
    try:
        interface_lines = pathlib.Path("/proc/net/dev").read_text(encoding="ascii").splitlines()[2:]
        network_interfaces = sorted(
            line.split(":", 1)[0].strip() for line in interface_lines if ":" in line
        )
        checks["only_loopback_interface_present"] = set(network_interfaces) <= {"lo"}
        checks["loopback_interface_present"] = "lo" in network_interfaces
    except OSError:
        network_interfaces = []
        checks["only_loopback_interface_present"] = False
        checks["loopback_interface_present"] = False
    try:
        cap_eff = next(
            line.split(":", 1)[1].strip()
            for line in pathlib.Path("/proc/self/status").read_text(encoding="ascii").splitlines()
            if line.startswith("CapEff:")
        )
        checks["effective_capabilities_empty"] = int(cap_eff, 16) == 0
    except (OSError, StopIteration, ValueError):
        checks["effective_capabilities_empty"] = False

    report: dict = {
        "schema_version": 1,
        "probe": "stable Codex 0.180.0 outer Bubblewrap initialize-only startup",
        "result": "fail",
        "bubblewrap_active": True,
        "checks": checks,
        "environment_names_present": sorted(environment_names),
        "unexpected_environment_names": sorted(environment_names - allowed_environment),
        "missing_environment_names": sorted(allowed_environment - environment_names),
        "network_interfaces": network_interfaces,
        "ipv6_default_route_interfaces": report_ipv6_default_interfaces,
        "authenticated": False,
        "model_catalog_requested": False,
        "thread_started": False,
        "turn_started": False,
        "tool_calls": 0,
        "ha_access": False,
    }
    if not all(checks.values()):
        report["failure_category"] = "sandbox_boundary_check_failed"
        print(json.dumps(report, sort_keys=True, separators=(",", ":")))
        return 2

    home = pathlib.Path(os.environ["HOME"])
    codex_home = pathlib.Path(os.environ["CODEX_HOME"])
    logs = pathlib.Path("/tmp/logs")
    workspace = pathlib.Path("/tmp/workspace")
    for directory in (home, codex_home, logs, workspace):
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    safe_env = {
        "PATH": os.environ["PATH"], "HOME": str(home), "TMPDIR": os.environ["TMPDIR"],
        "CODEX_HOME": str(codex_home), "LANG": os.environ["LANG"],
    }
    codex_js = os.environ["HABITAT_F0_CODEX_JS"]
    node = "/runtime/node/node"
    server: subprocess.Popen[bytes] | None = None
    try:
        version = subprocess.run(
            [node, codex_js, "--version"], cwd=workspace, env=safe_env,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=10, check=False,
        )
        runtime_version = version.stdout.decode("utf-8", errors="replace").strip()[:100]
        report["runtime_version"] = runtime_version
        checks["pinned_stable_cli_version"] = version.returncode == 0 and runtime_version == EXPECTED_VERSION
        if not checks["pinned_stable_cli_version"]:
            raise RuntimeError("runtime_version_mismatch")

        started = time.monotonic()
        server = subprocess.Popen(
            [node, codex_js, "app-server", "--disable", "shell_tool", "--stdio", "--log-dir", str(logs)],
            cwd=workspace, env=safe_env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, bufsize=0,
        )
        report["app_server_pid_observed"] = server.pid > 0
        child_ns_matches = True
        for name in ("mnt", "pid", "net", "ipc", "uts", "user"):
            try:
                child_ns_matches = child_ns_matches and (
                    pathlib.Path(f"/proc/{server.pid}/ns/{name}").stat().st_ino == self_namespaces[name]
                )
            except OSError:
                child_ns_matches = False
        checks["app_server_inherits_outer_namespaces"] = child_ns_matches
        try:
            app_server_env = pathlib.Path(f"/proc/{server.pid}/environ").read_bytes().split(b"\0")
            app_server_env_names = {
                entry.split(b"=", 1)[0].decode("ascii")
                for entry in app_server_env if b"=" in entry
            }
        except OSError:
            app_server_env_names = set()
        checks["app_server_environment_allowlisted"] = app_server_env_names == set(safe_env)
        checks["app_server_ha_token_names_absent"] = not TOKEN_NAMES.intersection(app_server_env_names)
        if server.stdin is None or server.stdout is None:
            raise RuntimeError("app_server_stdio_missing")
        request = {
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"clientInfo": {"name": "habitat-f0-bwrap-startup", "version": "0.1.0"}, "capabilities": {}},
        }
        server.stdin.write((json.dumps(request, separators=(",", ":")) + "\n").encode())
        server.stdin.flush()
        deadline = time.monotonic() + 15
        buffer = bytearray()
        response = None
        while time.monotonic() < deadline:
            if server.poll() is not None:
                break
            ready, _, _ = __import__("select").select([server.stdout], [], [], max(0.0, deadline - time.monotonic()))
            if not ready:
                break
            chunk = os.read(server.stdout.fileno(), 4096)
            if not chunk:
                break
            buffer.extend(chunk)
            while b"\n" in buffer:
                line, _, rest = buffer.partition(b"\n")
                buffer = bytearray(rest)
                try:
                    message = json.loads(line)
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue
                if isinstance(message, dict) and message.get("id") == 1:
                    response = message
                    break
            if response is not None:
                break
        report["initialize_round_trip_ms"] = round((time.monotonic() - started) * 1000, 3)
        checks["initialize_response_typed"] = isinstance(response, dict) and isinstance(response.get("result"), dict)
        checks["initialize_error_absent"] = isinstance(response, dict) and "error" not in response
        if not checks["initialize_response_typed"] or not checks["initialize_error_absent"]:
            raise RuntimeError("initialize_response_invalid")
        server.stdin.write(b'{"jsonrpc":"2.0","method":"initialized","params":{}}\n')
        server.stdin.flush()
        checks["initialized_notification_sent"] = True
        checks["no_account_model_thread_or_tool_rpc_sent"] = True
        report["protocol_methods_sent"] = ["initialize", "initialized"]
    except (OSError, RuntimeError, subprocess.SubprocessError, TimeoutError) as error:
        if isinstance(error, RuntimeError):
            report["failure_category"] = str(error)[:80]
        elif isinstance(error, TimeoutError):
            report["failure_category"] = "startup_timeout"
        elif isinstance(error, OSError):
            report["failure_category"] = "os_error"
        else:
            report["failure_category"] = "subprocess_error"
    finally:
        if server is not None:
            try:
                exit_code = server.poll()
                if exit_code is None:
                    exit_code = _stop(server)
            except (OSError, subprocess.SubprocessError):
                try:
                    server.kill()
                    exit_code = server.wait(timeout=2)
                except (OSError, subprocess.SubprocessError):
                    exit_code = None
            report["app_server_exit_code"] = exit_code
            checks["app_server_process_stopped"] = exit_code is not None
            checks["app_server_clean_exit"] = exit_code == 0
    report["codex_auth_file_absent_after_stop"] = not (codex_home / "auth.json").exists()
    checks["codex_auth_file_absent_after_stop"] = report["codex_auth_file_absent_after_stop"]
    report["result"] = "pass" if all(checks.values()) else "fail"
    report["scope"] = (
        "Stable Codex 0.180.0 and its App Server process ran in a test-only Bubblewrap mount, user, PID, "
        "network, IPC, and UTS boundary. Only initialize/initialized were sent; no auth, account, model, "
        "thread, turn, tool, provider, or Home Assistant request was made. This does not qualify every "
        "built-in/MCP child or a Habitat deployment."
    )
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))
    return 0 if report["result"] == "pass" else 1


def _stop(process: subprocess.Popen[bytes]) -> int | None:
    if process.stdin is not None:
        process.stdin.close()
    try:
        return process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        process.send_signal(signal.SIGTERM)
    try:
        return process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        process.kill()
        try:
            return process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            return None


def _host() -> int:
    bwrap = os.environ.get("HABITAT_F0_BWRAP_PATH", "")
    package_dir = os.environ.get("HABITAT_F0_CODEX_PACKAGE_DIR", "")
    node = os.environ.get("HABITAT_F0_NODE", "")
    node_dir = str(pathlib.Path(node).resolve().parent)
    if not bwrap or not os.path.isabs(bwrap) or not os.access(bwrap, os.X_OK):
        raise SystemExit("Bubblewrap unavailable")
    if not pathlib.Path(package_dir, "node_modules/@openai/codex/bin/codex.js").is_file():
        raise SystemExit("pinned stable Codex package unavailable")
    if not pathlib.Path(node).is_file() or not pathlib.Path(node).is_absolute():
        raise SystemExit("pinned Node executable unavailable")

    temp_root = os.environ.get("RUNNER_TEMP", tempfile.gettempdir())
    with tempfile.TemporaryDirectory(prefix="habitat-f0-outer-bwrap-", dir=temp_root) as temp:
        private = pathlib.Path(temp)
        auth_path = private / "auth-control.json"
        marker_path = private / "filesystem-marker.txt"
        unix_path = private / "control.sock"
        auth_path.write_text('{"synthetic":"F0_ONLY"}\n', encoding="ascii")
        marker_path.write_text("F0_SYNTHETIC_FILESYSTEM_MARKER\n", encoding="ascii")
        server4 = _Listener(socket.AF_INET, ("127.0.0.1", 0))
        try:
            server6 = _Listener(socket.AF_INET6, ("::1", 0))
        except OSError:
            server4.close()
            raise SystemExit("host IPv6 positive control unavailable")
        server_unix = _UnixListener(unix_path)
        try:
            host_env = {
                "PATH": f"{node_dir}:/usr/bin:/bin", "LANG": "C.UTF-8",
                "HABITAT_F0_PRIVATE_PARENT_MARKER": "F0_SYNTHETIC_PARENT_ENV_MARKER",
            }
            parent_pid = os.getpid()
            namespace_names = ("mnt", "pid", "net", "ipc", "uts", "user")
            parent_namespaces = {name: _namespace_id(name) for name in namespace_names}
            host_controls = {
                "auth_control_open": _openable(str(auth_path)),
                "filesystem_marker_open": _openable(str(marker_path)),
                "parent_pid_visible": pathlib.Path(f"/proc/{parent_pid}").exists(),
                "private_environment_marker_present": host_env.get("HABITAT_F0_PRIVATE_PARENT_MARKER")
                == "F0_SYNTHETIC_PARENT_ENV_MARKER",
                "ipv4_control_reachable": _tcp_control(socket.AF_INET, "127.0.0.1", server4.port),
                "ipv6_control_reachable": _tcp_control(socket.AF_INET6, "::1", server6.port),
                "unix_control_reachable": _unix_control(str(unix_path)),
            }
            if not all(host_controls.values()):
                raise SystemExit("synthetic host positive control failed")
            command = build_command(
                bwrap=bwrap, script=str(pathlib.Path(__file__).resolve()),
                package_dir=str(pathlib.Path(package_dir).resolve()), node_dir=node_dir,
                parent_pid=parent_pid, parent_namespaces=parent_namespaces,
                auth_path=str(auth_path), marker_path=str(marker_path), unix_path=str(unix_path),
                ipv4_port=server4.port, ipv6_port=server6.port,
            )
            result = subprocess.run(
                command, cwd="/", env=host_env, stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30, check=False,
            )
            try:
                report = json.loads(result.stdout.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                report = {
                    "schema_version": 1,
                    "probe": "stable Codex 0.180.0 outer Bubblewrap initialize-only startup",
                    "result": "fail",
                    "failure_category": "sandbox_report_unavailable",
                    "bubblewrap_exit_code": result.returncode,
                    "checks": {},
                }
            report["bubblewrap_version"] = subprocess.run(
                [bwrap, "--version"], capture_output=True, text=True, timeout=5, check=False
            ).stdout.strip()[:80]
            report["host_positive_controls"] = host_controls
            report["bubblewrap_exit_code"] = result.returncode
            report["bubblewrap_stderr_retained"] = False
            report["result"] = "pass" if result.returncode == 0 and report.get("result") == "pass" else "fail"
            print(json.dumps(report, indent=2, sort_keys=True))
            return 0 if report["result"] == "pass" else 1
        finally:
            server_unix.close()
            server4.close()
            server6.close()


def main() -> int:
    if sys.argv[1:] == ["--inside"]:
        return _inside()
    if sys.argv[1:]:
        raise SystemExit("unexpected arguments")
    return _host()


if __name__ == "__main__":
    raise SystemExit(main())
