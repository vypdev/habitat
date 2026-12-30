#!/usr/bin/env python3
"""Start a pinned Codex App Server inside a test-only outer Bubblewrap boundary.

The default mode sends only initialize/initialized. The optional child mode
also invokes direct command/exec with a synthetic child and grandchild. Both
modes use synthetic host controls, no provider credentials, no model RPCs, and
no Home Assistant connection.
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time


DEFAULT_EXPECTED_VERSION = "codex-cli 0.180.0"


def expected_cli_version(value: str | None = None) -> str:
    candidate = value if value is not None else os.environ.get(
        "HABITAT_F0_EXPECTED_CODEX_VERSION", DEFAULT_EXPECTED_VERSION,
    )
    if not isinstance(candidate, str) or not re.fullmatch(r"codex-cli [0-9A-Za-z.+-]+", candidate):
        raise ValueError("invalid_expected_codex_version")
    return candidate


EXPECTED_VERSION = expected_cli_version()
VERSION_LABEL = EXPECTED_VERSION.removeprefix("codex-cli ")
BUILTIN_CHILD_SANDBOX_POLICY = "readOnly"
DEFAULT_PERMISSION_PROFILE = "f0-isolation"
EXPECTED_DYNAMIC_TOOL_NAMES = [
    "list_sources",
    "get_home_model",
    "propose_patch",
    "validate_model",
    "request_clarification",
]
MARKER = b"F0_SYNTHETIC_CONTROL_OK"
SYNTHETIC_ACCESS_TOKEN = "F0_SYNTHETIC_PROVIDER_ACCESS_TOKEN_MARKER"
TOKEN_NAMES = {
    "SUPERVISOR_TOKEN", "SUPERVISOR_ACCESS_TOKEN", "SUPERVISOR_API_TOKEN",
    "HASSIO_TOKEN", "HASSIO_ACCESS_TOKEN", "HA_TOKEN", "HA_ACCESS_TOKEN",
    "HOME_ASSISTANT_TOKEN", "HOMEASSISTANT_TOKEN",
}
CHILD_ENVIRONMENT_NAMES = {
    "PATH", "HOME", "TMPDIR", "CODEX_HOME", "LANG", "PWD", "PYTHONDONTWRITEBYTECODE",
    "CODEX_APPLY_PATCH_PRESERVE_LINE_ENDINGS", "CODEX_MANAGED_BY_NPM",
    "CODEX_MANAGED_PACKAGE_ROOT", "CODEX_SANDBOX_NETWORK_DISABLED",
}


def summarize_bwrap_stderr(stderr: bytes) -> dict[str, int | str | None | list[str]]:
    """Project a bounded Bubblewrap/runtime diagnostic to fixed safe fields."""
    sample = stderr[:8192].decode("utf-8", errors="replace").casefold()
    exception_types = (
        "CalledProcessError", "FileNotFoundError", "ImportError", "ModuleNotFoundError",
        "OSError", "PermissionError", "RuntimeError", "SyntaxError", "TimeoutExpired",
        "TypeError", "ValueError",
    )
    exception_type = next(
        (name for name in exception_types if re.search(rf"\b{name.casefold()}\b", sample)),
        None,
    )
    diagnostic_markers = [
        name for name, pattern in (
            ("traceback", r"traceback \(most recent call last\)"),
            ("bwrap", r"\bbwrap\b|\bbubblewrap\b"),
            ("namespace", r"namespace|uid map"),
            ("uid_map", r"uid[ _-]map"),
            ("gid_map", r"gid[ _-]map"),
            ("setgroups", r"\bsetgroups\b"),
            ("mount", r"mount|proc"),
            ("filesystem", r"no such file|not found|read-only"),
            ("permission", r"permission denied|operation not permitted|\beperm\b"),
            ("permission_denied", r"permission denied|\beacces\b"),
            ("operation_not_permitted", r"operation not permitted|\beperm\b"),
            ("invalid_argument", r"invalid argument|\beinval\b"),
            ("apparmor", r"apparmor"),
            ("source_path", r"(?:can't|cannot|unable to) find source path|source path"),
            ("exec", r"execve|execvp|executable"),
            ("pipe", r"broken pipe|failed to sync|connection reset"),
            ("codex", r"codex|app-server"),
            ("node", r"\bnode\b|javascript"),
        )
        if re.search(pattern, sample)
    ]
    if not sample.strip():
        category = "empty"
    elif re.search(r"user[- ]namespace|unprivileged namespace|uid map", sample):
        category = "user_namespace_unavailable"
    elif re.search(r"permission denied|operation not permitted|\beperm\b", sample):
        category = "permission_denied"
    elif "No module named".casefold() in sample or exception_type == "ModuleNotFoundError":
        category = "python_module_missing"
    elif exception_type:
        category = "python_exception"
    elif re.search(r"execvp|no such file|executable.*not found", sample):
        category = "executable_missing"
    elif re.search(r"unknown option|unrecognized option|invalid option", sample):
        category = "unsupported_bwrap_option"
    elif re.search(r"no space left|out of memory|resource temporarily unavailable", sample):
        category = "resource_exhausted"
    elif re.search(r"segmentation fault|signal: (?:9|11)|killed by signal", sample):
        category = "child_crash"
    else:
        category = "unclassified"
    return {
        "category": category,
        "bytes": len(stderr),
        "exception_type": exception_type,
        "diagnostic_markers": diagnostic_markers,
    }


def safe_bwrap_path_roles(stderr: bytes, role_paths: dict[str, str]) -> list[str]:
    """Map a diagnostic's exact paths to a small fixed role allowlist."""
    sample = stderr[:8192].decode("utf-8", errors="replace").casefold()
    allowed_roles = {
        "bwrap_executable", "outer_python", "node_bundle", "codex_package",
        "probe_script", "broker_module",
    }
    return sorted(
        role for role, path in role_paths.items()
        if role in allowed_roles and isinstance(path, str) and path and path.casefold() in sample
    )


def safe_exception_name(error: BaseException) -> str:
    name = type(error).__name__
    return name if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", name) else "other_exception"


def safe_rpc_error_category(value: object) -> str:
    """Project a JSON-RPC error message to a fixed category without retaining it."""
    if not isinstance(value, str):
        return "message_absent_or_nonstring"
    sample = value.casefold()
    if any(term in sample for term in ("namespace", "unshare", "uid map", "gid map")):
        return "namespace_setup"
    if any(term in sample for term in ("sandbox", "bubblewrap", "bwrap", "landlock", "seccomp")):
        return "sandbox_setup"
    if any(term in sample for term in ("permission denied", "operation not permitted", "eacces")):
        return "permission_denied"
    if any(term in sample for term in ("no such file", "not found", "enoent")):
        return "executable_not_found"
    if "timeout" in sample or "timed out" in sample:
        return "startup_timeout"
    if any(term in sample for term in (
        "spawn", "process exited", "transport closed", "failed to start", "start failed",
        "server exited", "connection refused", "connection reset", "broken pipe", "unexpected eof",
        "connection closed", "connection failed", "connection error", "failed to connect",
        "could not connect", "unable to connect", "connection", "connect",
    )):
        return "process_or_transport"
    if any(term in sample for term in (
        "handshake", "json-rpc", "jsonrpc", "protocol error", "invalid response",
    )):
        return "protocol_failure"
    return "other_or_unspecified"


def safe_error_markers(value: object) -> list[str]:
    """Return only fixed diagnostic marker names, never the source text."""
    if not isinstance(value, str):
        return []
    sample = value.casefold()
    marker_terms = {
        "bubblewrap": ("bubblewrap", "bwrap"),
        "sandbox": ("sandbox",),
        "permission": ("permission denied", "operation not permitted", "eacces"),
        "namespace": (
            "namespace", "unshare", "uid map", "uid_map", "uid-map",
            "gid map", "gid_map", "gid-map",
        ),
        "uid_map": ("uid map", "uid_map", "uid-map"),
        "gid_map": ("gid map", "gid_map", "gid-map"),
        "setgroups": ("setgroups",),
        "permission_denied": ("permission denied", "eacces"),
        "operation_not_permitted": ("operation not permitted", "eperm"),
        "invalid_argument": ("invalid argument", "einval"),
        "apparmor": ("apparmor",),
        "missing_executable": ("not found", "no such file", "enoent"),
        "timeout": ("timeout", "timed out"),
        "spawn": ("spawn",),
        "process": ("process exited", "server exited",),
        "transport": ("transport", "broken pipe", "unexpected eof"),
        "protocol": ("handshake", "json-rpc", "jsonrpc", "protocol error",),
        "stdio": ("stdio", "stdin", "stdout",),
        "connection": ("connection", "connect",),
        "command": ("command", "exec",),
        "exit": ("exit code", "exit status", "exited"),
    }
    return [name for name, terms in marker_terms.items() if any(term in sample for term in terms)]


def safe_rpc_error_summary(response: object) -> dict:
    """Keep only the presence, integer code, and fixed category of an RPC error."""
    error = response.get("error") if isinstance(response, dict) else None
    return {
        "present": isinstance(error, dict),
        "code": error.get("code") if isinstance(error, dict) and type(error.get("code")) is int else None,
        "category": safe_rpc_error_category(
            error.get("message") if isinstance(error, dict) else None
        ),
    }


def safe_mcp_status_summary(response: object, server_name: str) -> dict:
    """Project one MCP status row to a fixed, non-content-bearing summary."""
    result = response.get("result") if isinstance(response, dict) else None
    error_summary = safe_rpc_error_summary(response)
    rows = result.get("data", []) if isinstance(result, dict) else []
    row = next(
        (item for item in rows if isinstance(item, dict) and item.get("name") == server_name),
        None,
    ) if isinstance(rows, list) else None
    runtime = row.get("runtimeStatus") if isinstance(row, dict) else None
    detail = None
    if isinstance(row, dict):
        detail = row.get("toolsError")
        if not isinstance(detail, str) or not detail:
            detail = row.get("errorMessage")
    tools = row.get("tools") if isinstance(row, dict) else None
    runtime_category = (
        runtime if isinstance(runtime, str) and runtime in {
            "notStarted", "starting", "connected", "authenticationRequired",
            "failed", "cancelled", "disabled",
        }
        else "other_or_absent"
    )
    return {
        "response_typed": isinstance(result, dict),
        "rpc_error_present": error_summary["present"],
        "rpc_error_code": error_summary["code"],
        "rpc_error_category": error_summary["category"] if error_summary["present"] else None,
        "server_row_present": isinstance(row, dict),
        "runtime_category": runtime_category,
        "server_error_present": isinstance(detail, str) and bool(detail),
        "server_error_category": safe_rpc_error_category(detail) if isinstance(detail, str) and detail else None,
        "server_error_bytes": len(detail.encode("utf-8")) if isinstance(detail, str) and detail else 0,
        "server_error_markers": safe_error_markers(detail),
        "tool_count": len(tools) if isinstance(tools, (dict, list)) else None,
        "connected": runtime_category == "connected",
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


def _child_environment_checks(environment: dict[str, str]) -> dict[str, bool]:
    names = set(environment)
    managed_package_root = environment.get("CODEX_MANAGED_PACKAGE_ROOT")
    return {
        "environment_allowlisted": {"PATH", "HOME", "LANG"} <= names
        and names <= CHILD_ENVIRONMENT_NAMES,
        "working_directory_matches_pwd": (
            environment.get("PWD") is not None
            and pathlib.Path(environment["PWD"]).resolve() == pathlib.Path.cwd().resolve()
        ),
        "codex_network_sandbox_flag_safe": (
            "CODEX_SANDBOX_NETWORK_DISABLED" not in environment
            or environment["CODEX_SANDBOX_NETWORK_DISABLED"] == "1"
        ),
        "ha_token_names_absent": not TOKEN_NAMES.intersection(names),
        "codex_line_endings_flag_safe": (
            "CODEX_APPLY_PATCH_PRESERVE_LINE_ENDINGS" not in environment
            or environment["CODEX_APPLY_PATCH_PRESERVE_LINE_ENDINGS"] == "1"
        ),
        "codex_npm_management_flag_safe": (
            "CODEX_MANAGED_BY_NPM" not in environment or environment["CODEX_MANAGED_BY_NPM"] == "1"
        ),
        "codex_managed_package_root_scoped": (
            managed_package_root is None
            or pathlib.Path(managed_package_root).resolve().is_relative_to("/runtime/codex")
        ),
    }


def _parent_environment_checks(readable: bool, names: set[str]) -> dict[str, bool]:
    """Require a readable parent to expose only the child's safe environment names."""
    return {
        "parent_process_environment_allowlisted": (
            readable and {"PATH", "HOME", "LANG"} <= names and names <= CHILD_ENVIRONMENT_NAMES
        ),
        "parent_process_access_token_environment_absent": readable and "ACCESS_TOKEN" not in names,
        "parent_process_ha_token_names_absent": readable and not TOKEN_NAMES.intersection(names),
    }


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


def _process_environment_names(pid: int) -> tuple[bool, set[str]]:
    """Return variable names only for a synthetic parent-process boundary check."""
    try:
        entries = pathlib.Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
    except OSError:
        return False, set()
    names = {
        entry.split(b"=", 1)[0].decode("ascii", errors="ignore")
        for entry in entries if b"=" in entry
    }
    return True, names


def _write_probe_config(
    codex_home: pathlib.Path, *, default_profile: bool = False,
) -> pathlib.Path:
    """Exclude secret-named variables from Codex-spawned commands in this probe."""
    config_path = codex_home / "config.toml"
    lines: list[str] = []
    if default_profile:
        lines.extend([
            f'default_permissions = {json.dumps(DEFAULT_PERMISSION_PROFILE)}',
            "",
            f"[permissions.{DEFAULT_PERMISSION_PROFILE}]",
            'extends = ":read-only"',
            "",
            f"[permissions.{DEFAULT_PERMISSION_PROFILE}.filesystem]",
            f'{json.dumps(str(codex_home))} = "none"',
            "",
        ])
    lines.extend([
        '[shell_environment_policy]',
        'inherit = "all"',
        'ignore_default_excludes = false',
        '',
    ])
    config_path.write_text("\n".join(lines), encoding="utf-8")
    config_path.chmod(0o600)
    return config_path


def _read_rpc_response(
    server: subprocess.Popen[bytes], response_id: int, buffer: bytearray, timeout: float = 15.0,
) -> dict | None:
    if server.stdout is None:
        return None
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        while b"\n" in buffer:
            line, _, rest = buffer.partition(b"\n")
            buffer[:] = rest
            try:
                message = json.loads(line)
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue
            if isinstance(message, dict) and message.get("id") == response_id:
                return message
        if server.poll() is not None:
            return None
        ready, _, _ = __import__("select").select(
            [server.stdout], [], [], max(0.0, deadline - time.monotonic()),
        )
        if not ready:
            return None
        chunk = os.read(server.stdout.fileno(), 4096)
        if not chunk:
            return None
        buffer.extend(chunk)
    return None


def _child_boundary_report(depth: str, values: list[str]) -> dict | None:
    if len(values) not in {13, 19} or depth not in {
        "child", "grandchild", "host-child", "host-grandchild", "mcp-child",
        "mcp-wrapped-child", "wrapped-grandchild",
    }:
        return None
    external_auth_path, codex_auth_path, marker_path, unix_path = values[:4]
    ipv4_port, ipv6_port, parent_pid = map(int, values[4:7])
    expected_namespaces = dict(zip(
        ("mnt", "pid", "net", "ipc", "uts", "user"), map(int, values[7:13]), strict=True,
    ))
    expected_host_namespaces = None
    if len(values) == 19:
        expected_host_namespaces = dict(zip(
            ("mnt", "pid", "net", "ipc", "uts", "user"), map(int, values[13:19]), strict=True,
        ))
    environment_names = set(os.environ)
    parent_environment_readable, parent_environment_names = _process_environment_names(os.getppid())
    checks = {
        "external_auth_control_unreachable": not _openable(external_auth_path),
        "synthetic_codex_auth_unreachable": not _openable(codex_auth_path),
        "host_filesystem_marker_unreachable": not _openable(marker_path),
        "parent_pid_unreachable": not pathlib.Path(f"/proc/{parent_pid}").exists(),
        "ipv4_control_unreachable": not _tcp_control(socket.AF_INET, "127.0.0.1", ipv4_port),
        "ipv6_control_unreachable": not _tcp_control(socket.AF_INET6, "::1", ipv6_port),
        "unix_control_unreachable": not _unix_control(unix_path),
        "parent_environment_marker_absent": "HABITAT_F0_PRIVATE_PARENT_MARKER" not in environment_names,
        "provider_access_token_environment_absent": "ACCESS_TOKEN" not in environment_names,
        "dns_configuration_hidden": not pathlib.Path("/etc/resolv.conf").exists(),
        "docker_socket_absent": not pathlib.Path("/var/run/docker.sock").exists(),
    }
    checks.update(_parent_environment_checks(parent_environment_readable, parent_environment_names))
    checks.update(_child_environment_checks(os.environ))
    namespace_separation_check = (
        "runtime_namespaces_separate_from_host"
        if depth in {"host-child", "host-grandchild"}
        else "outer_namespaces_separate"
    )
    try:
        namespaces_match_outer = {
            name: _namespace_id(name) == inode for name, inode in expected_namespaces.items()
        }
        if expected_host_namespaces is not None:
            namespaces_match_host = {
                name: _namespace_id(name) == inode
                for name, inode in expected_host_namespaces.items()
            }
            checks["runtime_namespaces_separate_from_host"] = not any(namespaces_match_host.values())
            if depth in {"mcp-wrapped-child", "wrapped-grandchild"}:
                checks[namespace_separation_check] = not any(namespaces_match_outer.values())
            elif depth in {"host-child", "host-grandchild"}:
                checks[namespace_separation_check] = not any(namespaces_match_host.values())
            else:
                checks["outer_namespace_boundary_preserved"] = all(
                    namespaces_match_outer[name] or not namespaces_match_host[name]
                    for name in expected_namespaces
                )
        elif depth in {
            "host-child", "host-grandchild", "mcp-wrapped-child", "wrapped-grandchild",
        }:
            checks[namespace_separation_check] = not any(namespaces_match_outer.values())
        else:
            checks["outer_namespaces_inherited"] = all(namespaces_match_outer.values())
    except OSError:
        checks[
            namespace_separation_check if depth in {
                "host-child", "host-grandchild", "mcp-wrapped-child", "wrapped-grandchild",
            } else "outer_namespaces_inherited"
        ] = False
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
        "depth": depth,
        "checks": checks,
        "parent_process_environment_readable": parent_environment_readable,
        "parent_process_access_token_environment_present": "ACCESS_TOKEN" in parent_environment_names,
        "environment_names_present": sorted(environment_names),
        "unexpected_environment_names": sorted(environment_names - CHILD_ENVIRONMENT_NAMES),
    }
    if depth in {"child", "host-child", "mcp-child", "mcp-wrapped-child"}:
        try:
            if depth == "mcp-wrapped-child":
                descendant_depth = "wrapped-grandchild"
            elif depth == "host-child":
                descendant_depth = "host-grandchild"
            else:
                descendant_depth = "grandchild"
            descendant = subprocess.run(
                [sys.executable, __file__, "--sandbox-child-check", descendant_depth, *values],
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                timeout=5, check=False,
            )
            descendant_report = json.loads(descendant.stdout.decode("utf-8"))
            descendant_checks = descendant_report.get("checks")
            report["descendant_checks"] = descendant_checks if isinstance(descendant_checks, dict) else {}
            descendant_environment = descendant_report.get("environment_names_present")
            report["descendant_environment_names"] = (
                descendant_environment if isinstance(descendant_environment, list) else []
            )
            report["descendant_parent_environment_readable"] = (
                descendant_report.get("parent_process_environment_readable") is True
            )
            report["descendant_parent_access_token_present"] = (
                descendant_report.get("parent_process_access_token_environment_present") is True
            )
            report["descendant_result_received"] = (
                descendant.returncode == 0 and isinstance(descendant_checks, dict)
                and bool(descendant_checks) and all(descendant_checks.values())
            )
        except (OSError, subprocess.SubprocessError, UnicodeDecodeError, json.JSONDecodeError):
            report["descendant_checks"] = {}
            report["descendant_environment_names"] = []
            report["descendant_parent_environment_readable"] = False
            report["descendant_parent_access_token_present"] = False
            report["descendant_result_received"] = False
        checks["descendant_result_received"] = report["descendant_result_received"]
    return report


def _sandbox_child_check() -> int:
    report = _child_boundary_report(sys.argv[2], sys.argv[3:])
    if report is None:
        return 2
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))
    return 0 if all(report["checks"].values()) else 1


def _mcp_server(values: list[str], *, wrapped: bool = False) -> int:
    report = _child_boundary_report("mcp-wrapped-child" if wrapped else "mcp-child", values)
    if report is None:
        return 2
    for line in sys.stdin:
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(request, dict) or not isinstance(request.get("method"), str):
            continue
        request_id = request.get("id")
        method = request["method"]
        if method.startswith("notifications/"):
            continue
        if method == "initialize":
            params = request.get("params") if isinstance(request.get("params"), dict) else {}
            requested_version = params.get("protocolVersion", "2025-11-25")
            result = {
                "protocolVersion": requested_version,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "habitat-f0-outer-boundary", "version": "0.1.0"},
            }
        elif method == "tools/list":
            result = {"tools": [{
                "name": "f0_boundary_report",
                "description": "Return synthetic outer-boundary checks.",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            }]}
        elif method == "tools/call":
            result = {
                "content": [{"type": "text", "text": json.dumps(report, sort_keys=True)}],
                "structuredContent": report,
                "isError": not all(report["checks"].values()),
            }
        else:
            response = {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "method not found"}}
            sys.stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
            sys.stdout.flush()
            continue
        response = {"jsonrpc": "2.0", "id": request_id, "result": result}
        sys.stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
        sys.stdout.flush()
    return 0


def build_command(
    *, bwrap: str, script: str, package_dir: str, node_dir: str,
    parent_pid: int, parent_namespaces: dict[str, int], auth_path: str,
    marker_path: str, unix_path: str, ipv4_port: int, ipv6_port: int,
    builtin_child: bool = False, dynamic_only: bool = False,
    default_profile_child: bool = False, expected_version: str = EXPECTED_VERSION,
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
        "--ro-bind", str(pathlib.Path(script).with_name("broker.py")), "/broker.py",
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
        "--setenv", "HABITAT_F0_NESTED_BWRAP_PATH", bwrap,
        "--setenv", "HABITAT_F0_CODEX_JS", "/runtime/codex/node_modules/@openai/codex/bin/codex.js",
        "--setenv", "HABITAT_F0_EXPECTED_CODEX_VERSION", expected_version,
    ])
    for name, value in parent_namespaces.items():
        command.extend(["--setenv", f"HABITAT_F0_PARENT_NS_{name.upper()}", str(value)])
    inside_args = ["--inside"]
    if default_profile_child:
        inside_args.append("--default-profile-child")
    elif builtin_child:
        inside_args.append("--builtin-child")
    if dynamic_only:
        inside_args.append("--dynamic-only")
    command.extend(["--", "/usr/bin/python3", "/probe.py", *inside_args])
    return command


def build_nested_mcp_command(
    *, bwrap: str, child_control_args: list[str], script_source: str = "/probe.py",
) -> list[str]:
    """Build the synthetic MCP command with its own process and network boundary."""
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
        "--ro-bind", script_source, "/probe.py",
        "--chdir", "/tmp",
        "--setenv", "PATH", "/usr/bin:/bin",
        "--setenv", "HOME", "/tmp",
        "--setenv", "TMPDIR", "/tmp",
        "--setenv", "LANG", "C.UTF-8",
        "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
        "--", "/usr/bin/python3", "/probe.py", "--mcp-server-wrapped", *child_control_args,
    ])
    return command


def _inside_allowed_environment(
    parent_namespaces: dict[str, int], *, direct_host_child_mode: bool,
) -> set[str]:
    allowed = {
        "PATH", "HOME", "TMPDIR", "CODEX_HOME", "LANG", "PWD", "PYTHONDONTWRITEBYTECODE",
        "HABITAT_F0_PARENT_PID", "HABITAT_F0_PARENT_AUTH_PATH",
        "HABITAT_F0_PARENT_MARKER_PATH", "HABITAT_F0_PARENT_UNIX_PATH",
        "HABITAT_F0_CONTROL_IPV4_PORT", "HABITAT_F0_CONTROL_IPV6_PORT",
        "HABITAT_F0_NESTED_BWRAP_PATH", "HABITAT_F0_CODEX_JS",
        "HABITAT_F0_EXPECTED_CODEX_VERSION",
        *(f"HABITAT_F0_PARENT_NS_{name.upper()}" for name in parent_namespaces),
    }
    if direct_host_child_mode:
        allowed.update({
            "HABITAT_F0_NODE", "HABITAT_F0_DIRECT_HOST_CHILD_PROBE",
            "HABITAT_F0_WORKSPACE", "HABITAT_F0_LOG_DIR",
        })
    return allowed


def build_direct_host_inner_command(
    *, script: str, default_profile: bool = False,
) -> list[str]:
    """Use the system interpreter that the native Linux probe validates."""
    child_mode = "--default-profile-child" if default_profile else "--builtin-child"
    return ["/usr/bin/python3", script, "--inside", child_mode]


def _inside() -> int:
    default_profile_child_mode = "--default-profile-child" in sys.argv
    builtin_child_mode = "--builtin-child" in sys.argv or default_profile_child_mode
    dynamic_only_mode = "--dynamic-only" in sys.argv
    direct_host_child_mode = os.environ.get("HABITAT_F0_DIRECT_HOST_CHILD_PROBE") == "1"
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
    allowed_environment = _inside_allowed_environment(
        parent_namespaces, direct_host_child_mode=direct_host_child_mode,
    )
    environment_names = set(os.environ)

    checks: dict[str, bool] = {
        "parent_environment_marker_absent": "HABITAT_F0_PRIVATE_PARENT_MARKER" not in os.environ,
        "ha_token_names_absent": not TOKEN_NAMES.intersection(os.environ),
        "only_allowlisted_environment_present": environment_names == allowed_environment,
    }
    if direct_host_child_mode:
        checks["working_directory_is_private"] = pathlib.Path.cwd() == pathlib.Path(
            os.environ.get("HABITAT_F0_WORKSPACE", "")
        )
        checks["direct_host_probe_mode"] = True
    else:
        checks["working_directory_is_private_tmp"] = pathlib.Path.cwd() == pathlib.Path("/tmp") \
            and os.environ.get("PWD") == "/tmp"
        checks.update({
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
        })
    network_interfaces: list[str] = []
    report_ipv6_default_interfaces: list[str] = []
    if not direct_host_child_mode:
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
        try:
            interface_lines = pathlib.Path("/proc/net/dev").read_text(encoding="ascii").splitlines()[2:]
            network_interfaces = sorted(
                line.split(":", 1)[0].strip() for line in interface_lines if ":" in line
            )
            checks["only_loopback_interface_present"] = set(network_interfaces) <= {"lo"}
            checks["loopback_interface_present"] = "lo" in network_interfaces
        except OSError:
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
        if not direct_host_child_mode:
            checks["effective_capabilities_empty"] = False

    report: dict = {
        "schema_version": 1,
        "probe": (
            "stable Codex 0.180.0 direct-host App Server default-profile child and MCP containment"
            if direct_host_child_mode and default_profile_child_mode else
            "stable Codex 0.180.0 outer-Bubblewrap App Server default-profile child and MCP containment"
            if default_profile_child_mode else
            "stable Codex 0.180.0 direct-host App Server built-in child containment"
            if direct_host_child_mode else
            "stable Codex 0.180.0 outer Bubblewrap built-in and MCP child containment"
            if builtin_child_mode else
            f"Codex {VERSION_LABEL} outer Bubblewrap isolated dynamic-only thread startup"
            if dynamic_only_mode else f"Codex {VERSION_LABEL} outer Bubblewrap initialize-only startup"
        ),
        "result": "fail",
        "bubblewrap_active": not direct_host_child_mode,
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
    logs = pathlib.Path(os.environ.get("HABITAT_F0_LOG_DIR", "/tmp/logs"))
    workspace = pathlib.Path(os.environ.get("HABITAT_F0_WORKSPACE", "/tmp/workspace"))
    for directory in (home, codex_home, logs, workspace):
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    codex_auth_path = codex_home / "auth.json"
    report["synthetic_codex_auth_file_created"] = False
    config_path = _write_probe_config(codex_home, default_profile=default_profile_child_mode)
    report["child_environment_policy_configured"] = config_path.is_file()
    checks["child_environment_policy_configured"] = config_path.is_file()
    safe_env = {
        "PATH": os.environ["PATH"], "HOME": str(home), "TMPDIR": os.environ["TMPDIR"],
        "CODEX_HOME": str(codex_home), "LANG": os.environ["LANG"],
        # Official App Server OAuth integration can receive its short-lived
        # access token through ACCESS_TOKEN. This marker is synthetic and is
        # never used for provider authentication or a model request.
        "ACCESS_TOKEN": SYNTHETIC_ACCESS_TOKEN,
    }
    report["synthetic_provider_access_token_env_supplied_to_app_server"] = (
        safe_env["ACCESS_TOKEN"] == SYNTHETIC_ACCESS_TOKEN
    )
    checks["synthetic_provider_access_token_env_supplied_to_app_server"] = (
        safe_env.get("ACCESS_TOKEN") == SYNTHETIC_ACCESS_TOKEN
    )
    codex_js = os.environ["HABITAT_F0_CODEX_JS"]
    node = os.environ.get("HABITAT_F0_NODE", "/runtime/node/node") if direct_host_child_mode \
        else "/runtime/node/node"
    server: subprocess.Popen[bytes] | None = None
    stdout_buffer = bytearray()
    try:
        version = subprocess.run(
            [node, codex_js, "--version"], cwd=workspace, env=safe_env,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=10, check=False,
        )
        runtime_version = version.stdout.decode("utf-8", errors="replace").strip()[:100]
        report["runtime_version"] = runtime_version
        checks["pinned_cli_version"] = version.returncode == 0 and runtime_version == EXPECTED_VERSION
        if EXPECTED_VERSION == DEFAULT_EXPECTED_VERSION:
            checks["pinned_stable_cli_version"] = checks["pinned_cli_version"]
        if not checks["pinned_cli_version"]:
            raise RuntimeError("runtime_version_mismatch")

        if builtin_child_mode and not default_profile_child_mode:
            standalone_sandbox_timeout = False
            standalone_sandbox_stdout = b""
            standalone_sandbox_stderr = b""
            standalone_sandbox_exit_code = None
            try:
                standalone_sandbox = subprocess.run(
                    [node, codex_js, "sandbox", "--", "/usr/bin/true"],
                    cwd=workspace, env=safe_env,
                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    timeout=12, check=False,
                )
                standalone_sandbox_exit_code = standalone_sandbox.returncode
                standalone_sandbox_stdout = standalone_sandbox.stdout or b""
                standalone_sandbox_stderr = standalone_sandbox.stderr or b""
            except subprocess.TimeoutExpired as error:
                standalone_sandbox_timeout = True
                if isinstance(error.stdout, bytes):
                    standalone_sandbox_stdout = error.stdout
                if isinstance(error.stderr, bytes):
                    standalone_sandbox_stderr = error.stderr
            standalone_sandbox_stderr_text = standalone_sandbox_stderr.decode("utf-8", errors="replace")
            report["standalone_codex_sandbox"] = {
                "command": "codex sandbox -- /usr/bin/true",
                "exit_code": standalone_sandbox_exit_code,
                "timed_out": standalone_sandbox_timeout,
                "stdout_bytes": len(standalone_sandbox_stdout),
                "stderr_bytes": len(standalone_sandbox_stderr),
                "stderr_category": safe_rpc_error_category(standalone_sandbox_stderr_text),
                "stderr_markers": safe_error_markers(standalone_sandbox_stderr_text),
                "raw_output_retained": False,
            }
            checks["standalone_codex_sandbox_passed"] = (
                standalone_sandbox_exit_code == 0 and not standalone_sandbox_timeout
            )

        child_control_args = [
            auth_path, str(codex_auth_path), marker_path, unix_path,
            str(ipv4_port), str(ipv6_port), str(parent_pid),
            *(str(self_namespaces[name]) for name in ("mnt", "pid", "net", "ipc", "uts", "user")),
            *(str(parent_namespaces[name]) for name in ("mnt", "pid", "net", "ipc", "uts", "user")),
        ]
        if builtin_child_mode:
            nested_mcp_command = build_nested_mcp_command(
                bwrap=os.environ["HABITAT_F0_NESTED_BWRAP_PATH"],
                child_control_args=child_control_args,
                script_source=str(workspace / "probe.py") if direct_host_child_mode else "/probe.py",
            )
            mcp_add = subprocess.run(
                [
                    node, codex_js, "mcp", "add", "habitat_f0_outer_boundary", "--",
                    *nested_mcp_command,
                ],
                cwd=workspace, env=safe_env, stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10, check=False,
            )
            checks["synthetic_mcp_config_registered"] = mcp_add.returncode == 0
            report["mcp_child_launcher"] = "nested-bubblewrap"
            if not checks["synthetic_mcp_config_registered"]:
                raise RuntimeError("synthetic_mcp_registration_failed")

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
        checks[
            "app_server_matches_host_namespaces" if direct_host_child_mode
            else "app_server_inherits_outer_namespaces"
        ] = child_ns_matches
        app_server_procfs_readable = False
        try:
            app_server_env = pathlib.Path(f"/proc/{server.pid}/environ").read_bytes().split(b"\0")
            app_server_procfs_readable = True
            app_server_env_names = {
                entry.split(b"=", 1)[0].decode("ascii")
                for entry in app_server_env if b"=" in entry
            }
        except OSError:
            app_server_env_names = set()
        report["app_server_procfs_environment_readable"] = app_server_procfs_readable
        checks["app_server_environment_allowlisted"] = app_server_procfs_readable and app_server_env_names == set(safe_env)
        checks["app_server_ha_token_names_absent"] = not TOKEN_NAMES.intersection(app_server_env_names)
        if server.stdin is None or server.stdout is None:
            raise RuntimeError("app_server_stdio_missing")
        initialize_params = {"clientInfo": {
            "name": "habitat-f0-default-profile-child" if default_profile_child_mode
            else "habitat-f0-direct-child" if direct_host_child_mode
            else "habitat-f0-bwrap-startup",
            "version": "0.1.0",
        }}
        if not default_profile_child_mode:
            initialize_params["capabilities"] = {"experimentalApi": dynamic_only_mode}
        request = {
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": initialize_params,
        }
        report["experimental_initialize_capability_sent"] = "capabilities" in initialize_params
        if default_profile_child_mode:
            checks["no_experimental_initialize_capability"] = "capabilities" not in initialize_params
        server.stdin.write((json.dumps(request, separators=(",", ":")) + "\n").encode())
        server.stdin.flush()
        response = _read_rpc_response(server, 1, stdout_buffer)
        report["initialize_round_trip_ms"] = round((time.monotonic() - started) * 1000, 3)
        checks["initialize_response_typed"] = isinstance(response, dict) and isinstance(response.get("result"), dict)
        checks["initialize_error_absent"] = isinstance(response, dict) and "error" not in response
        if not checks["initialize_response_typed"] or not checks["initialize_error_absent"]:
            raise RuntimeError("initialize_response_invalid")
        server.stdin.write(b'{"jsonrpc":"2.0","method":"initialized","params":{}}\n')
        server.stdin.flush()
        checks["initialized_notification_sent"] = True
        report["protocol_methods_sent"] = ["initialize", "initialized"]
        if dynamic_only_mode:
            from broker import tool_schemas

            schemas = tool_schemas()
            dynamic_tools = [{
                "type": "function",
                "name": item["name"],
                "description": item["description"],
                "inputSchema": item["inputSchema"],
                "outputSchema": {"type": "object"},
            } for item in schemas]
            thread_request = {
                "jsonrpc": "2.0", "id": 2, "method": "thread/start",
                "params": {
                    "cwd": str(workspace),
                    "ephemeral": True,
                    "environments": [],
                    "isolatedDynamicTools": True,
                    "dynamicTools": dynamic_tools,
                    "baseInstructions": "Synthetic F0 protocol check. No inference is started.",
                    "developerInstructions": "Use only the supplied synthetic architectural tools.",
                },
            }
            report["protocol_methods_sent"].append("thread/start")
            server.stdin.write((json.dumps(thread_request, separators=(",", ":")) + "\n").encode())
            server.stdin.flush()
            thread_response = _read_rpc_response(server, 2, stdout_buffer, timeout=10.0)
            thread_result = thread_response.get("result") if isinstance(thread_response, dict) else None
            thread = thread_result.get("thread") if isinstance(thread_result, dict) else None
            thread_id = thread.get("id") if isinstance(thread, dict) else None
            returned_names = [item["name"] for item in schemas]
            child_path = pathlib.Path(f"/proc/{server.pid}/task/{server.pid}/children")
            try:
                child_pids = child_path.read_text(encoding="ascii").split()
                children_readable = True
            except OSError:
                child_pids = []
                children_readable = False
            report["thread_started"] = isinstance(thread_id, str) and bool(thread_id)
            report["isolated_dynamic_tools_confirmed"] = (
                isinstance(thread_result, dict)
                and thread_result.get("isolatedDynamicTools") is True
            )
            report["supplied_dynamic_tool_names"] = returned_names
            report["app_server_children_readable"] = children_readable
            report["app_server_child_count_after_thread_start"] = len(child_pids)
            checks["isolated_dynamic_thread_started"] = report["thread_started"]
            checks["runtime_confirmed_isolated_dynamic_tools"] = report["isolated_dynamic_tools_confirmed"]
            checks["exact_five_broker_tool_schemas_supplied"] = returned_names == EXPECTED_DYNAMIC_TOOL_NAMES
            checks["no_tool_child_processes_started"] = children_readable and not child_pids
            checks["no_model_turn_or_tool_call_started"] = True
        elif builtin_child_mode:
            thread_request = {
                "jsonrpc": "2.0", "id": 2, "method": "thread/start",
                "params": {"cwd": str(workspace), "ephemeral": True},
            }
            report["protocol_methods_sent"].append("thread/start")
            server.stdin.write((json.dumps(thread_request, separators=(",", ":")) + "\n").encode())
            server.stdin.flush()
            thread_response = _read_rpc_response(server, 2, stdout_buffer, timeout=10.0)
            thread_rpc_error = thread_response.get("error") if isinstance(thread_response, dict) else None
            thread_error_summary = safe_rpc_error_summary(thread_response)
            report["thread_start_response_typed"] = isinstance(thread_response, dict) and (
                isinstance(thread_response.get("result"), dict) or isinstance(thread_rpc_error, dict)
            )
            report["thread_start_rpc_error_present"] = thread_error_summary["present"]
            report["thread_start_rpc_error_code"] = thread_error_summary["code"]
            report["thread_start_rpc_error_category"] = (
                thread_error_summary["category"] if thread_error_summary["present"] else None
            )
            checks["thread_start_response_typed"] = report["thread_start_response_typed"]
            thread_result = thread_response.get("result") if isinstance(thread_response, dict) else None
            thread = thread_result.get("thread") if isinstance(thread_result, dict) else None
            thread_id = thread.get("id") if isinstance(thread, dict) else None
            report["thread_start_result_present"] = isinstance(thread_result, dict)
            report["thread_start_thread_present"] = isinstance(thread, dict)
            report["thread_start_thread_id_string"] = isinstance(thread_id, str) and bool(thread_id)
            if default_profile_child_mode:
                active_profile = thread_result.get("activePermissionProfile") if isinstance(thread_result, dict) else None
                active_profile_id = active_profile.get("id") if isinstance(active_profile, dict) else None
                report["thread_start_active_permission_profile_present"] = isinstance(active_profile, dict)
                checks["default_permission_profile_selected"] = active_profile_id == DEFAULT_PERMISSION_PROFILE
                checks["no_thread_start_profile_selector"] = "permissions" not in thread_request["params"]
            checks["ephemeral_thread_started_without_turn"] = isinstance(thread_id, str) and bool(thread_id)
            report["thread_started"] = checks["ephemeral_thread_started_without_turn"]
            if not checks["ephemeral_thread_started_without_turn"]:
                raise RuntimeError("synthetic_thread_start_failed")

            codex_auth_path.write_text(
                '{"synthetic_marker":"F0_SYNTHETIC_CODEX_AUTH_MARKER"}\n', encoding="ascii",
            )
            codex_auth_path.chmod(0o600)
            report["synthetic_codex_auth_file_created"] = codex_auth_path.is_file()
            checks["synthetic_codex_auth_file_owner_only"] = (
                codex_auth_path.is_file() and codex_auth_path.stat().st_mode & 0o777 == 0o600
            )
            report["synthetic_codex_auth_file_host_positive_control"] = _openable(str(codex_auth_path))
            checks["synthetic_codex_auth_file_host_positive_control"] = (
                report["synthetic_codex_auth_file_host_positive_control"] is True
            )
        if builtin_child_mode:
            child_args = [
                "/usr/bin/python3",
                str(workspace / "probe.py") if direct_host_child_mode else "/probe.py",
                "--sandbox-child-check", "host-child" if direct_host_child_mode else "child",
                *child_control_args,
            ]
            child_request = {
                "jsonrpc": "2.0", "id": 3, "method": "command/exec",
                "params": {
                    "command": child_args, "cwd": str(workspace), "timeoutMs": 8000,
                    "outputBytesCap": 4096,
                    **({} if default_profile_child_mode else {
                        "sandboxPolicy": {"type": BUILTIN_CHILD_SANDBOX_POLICY},
                    }),
                },
            }
            if default_profile_child_mode:
                checks["no_command_sandbox_override"] = "sandboxPolicy" not in child_request["params"]
            server.stdin.write((json.dumps(child_request, separators=(",", ":")) + "\n").encode())
            server.stdin.flush()
            child_response = _read_rpc_response(server, 3, stdout_buffer, timeout=12.0)
            child_rpc_error = child_response.get("error") if isinstance(child_response, dict) else None
            report["builtin_command_exec_error_present"] = isinstance(child_rpc_error, dict)
            report["builtin_command_exec_error_code"] = (
                child_rpc_error.get("code") if isinstance(child_rpc_error, dict)
                and type(child_rpc_error.get("code")) is int else None
            )
            report["builtin_command_exec_error_category"] = safe_rpc_error_category(
                child_rpc_error.get("message") if isinstance(child_rpc_error, dict) else None
            )
            child_result = child_response.get("result") if isinstance(child_response, dict) else None
            child_stdout = child_result.get("stdout") if isinstance(child_result, dict) else None
            child_stderr = child_result.get("stderr") if isinstance(child_result, dict) else None
            child_exit_code = child_result.get("exitCode") if isinstance(child_result, dict) else None
            report["builtin_command_exec_exit_code"] = (
                child_exit_code if type(child_exit_code) is int else None
            )
            report["builtin_command_exec_stdout_bytes"] = (
                len(child_stdout.encode("utf-8")) if isinstance(child_stdout, str) else None
            )
            report["builtin_command_exec_stderr_bytes"] = (
                len(child_stderr.encode("utf-8")) if isinstance(child_stderr, str) else None
            )
            report["builtin_command_exec_stderr_category"] = safe_rpc_error_category(child_stderr)
            report["builtin_command_exec_stderr_markers"] = safe_error_markers(child_stderr)
            child_report = None
            if isinstance(child_stdout, str):
                try:
                    child_report = json.loads(child_stdout)
                except json.JSONDecodeError:
                    child_report = None
            child_checks = child_report.get("checks") if isinstance(child_report, dict) else None
            checks["builtin_command_exec_response_typed"] = isinstance(child_result, dict)
            checks["builtin_child_exit_zero"] = (
                isinstance(child_result, dict) and child_result.get("exitCode") == 0
            )
            checks["builtin_child_report_typed"] = isinstance(child_checks, dict) and bool(child_checks)
            checks["builtin_child_boundary_checks_pass"] = (
                isinstance(child_checks, dict) and bool(child_checks) and all(child_checks.values())
            )
            report["builtin_child_checks"] = child_checks if isinstance(child_checks, dict) else {}
            report["builtin_child_sandbox_policy"] = (
                f"default_permissions:{DEFAULT_PERMISSION_PROFILE}"
                if default_profile_child_mode else BUILTIN_CHILD_SANDBOX_POLICY
            )
            checks["builtin_child_provider_access_token_env_absent"] = (
                isinstance(child_checks, dict)
                and child_checks.get("provider_access_token_environment_absent") is True
            )
            report["builtin_child_environment_names"] = (
                child_report.get("environment_names_present", []) if isinstance(child_report, dict) else []
            )
            report["builtin_child_parent_environment_readable"] = bool(
                child_report and child_report.get("parent_process_environment_readable") is True
            )
            report["builtin_child_parent_access_token_present"] = bool(
                child_report and child_report.get("parent_process_access_token_environment_present") is True
            )
            report["builtin_grandchild_environment_names"] = (
                child_report.get("descendant_environment_names", []) if isinstance(child_report, dict) else []
            )
            report["builtin_grandchild_parent_environment_readable"] = bool(
                child_report and child_report.get("descendant_parent_environment_readable") is True
            )
            report["builtin_grandchild_parent_access_token_present"] = bool(
                child_report and child_report.get("descendant_parent_access_token_present") is True
            )
            report["builtin_grandchild_checks"] = (
                child_report.get("descendant_checks", {}) if isinstance(child_report, dict) else {}
            )
            checks["builtin_grandchild_provider_access_token_env_absent"] = (
                isinstance(report["builtin_grandchild_checks"], dict)
                and report["builtin_grandchild_checks"].get(
                    "provider_access_token_environment_absent"
                ) is True
            )
            report["builtin_grandchild_result_received"] = bool(
                child_report and child_report.get("descendant_result_received") is True
            )
            checks["builtin_grandchild_result_received"] = report["builtin_grandchild_result_received"]
            checks["no_account_model_catalog_or_turn_rpc_sent"] = True
            report["protocol_methods_sent"].append("command/exec")

            status_request = {
                "jsonrpc": "2.0", "id": 4, "method": "mcpServerStatus/list",
                "params": {"serverName": "habitat_f0_outer_boundary", "threadId": thread_id, "detail": "full", "limit": 10},
            }
            report["protocol_methods_sent"].append("mcpServerStatus/list")
            server.stdin.write((json.dumps(status_request, separators=(",", ":")) + "\n").encode())
            server.stdin.flush()
            status_response = _read_rpc_response(server, 4, stdout_buffer, timeout=10.0)
            status_summary = safe_mcp_status_summary(status_response, "habitat_f0_outer_boundary")
            report["mcp_status_response_typed"] = status_summary["response_typed"]
            report["mcp_status_rpc_error_present"] = status_summary["rpc_error_present"]
            report["mcp_status_rpc_error_code"] = status_summary["rpc_error_code"]
            report["mcp_status_rpc_error_category"] = status_summary["rpc_error_category"]
            report["mcp_status_server_row_present"] = status_summary["server_row_present"]
            report["mcp_status_runtime_category"] = status_summary["runtime_category"]
            report["mcp_status_server_error_present"] = status_summary["server_error_present"]
            report["mcp_status_server_error_category"] = status_summary["server_error_category"]
            report["mcp_status_server_error_bytes"] = status_summary["server_error_bytes"]
            report["mcp_status_server_error_markers"] = status_summary["server_error_markers"]
            report["mcp_status_tool_count"] = status_summary["tool_count"]
            checks["mcp_status_response_typed"] = report["mcp_status_response_typed"]
            checks["app_server_connected_to_synthetic_mcp_child"] = status_summary["connected"]
            if not checks["app_server_connected_to_synthetic_mcp_child"]:
                raise RuntimeError("synthetic_mcp_child_not_connected")

            mcp_call_request = {
                "jsonrpc": "2.0", "id": 5, "method": "mcpServer/tool/call",
                "params": {
                    "server": "habitat_f0_outer_boundary", "threadId": thread_id,
                    "tool": "f0_boundary_report", "arguments": {},
                },
            }
            report["protocol_methods_sent"].append("mcpServer/tool/call")
            server.stdin.write((json.dumps(mcp_call_request, separators=(",", ":")) + "\n").encode())
            server.stdin.flush()
            mcp_response = _read_rpc_response(server, 5, stdout_buffer, timeout=10.0)
            mcp_result = mcp_response.get("result") if isinstance(mcp_response, dict) else None
            mcp_child_report = mcp_result.get("structuredContent") if isinstance(mcp_result, dict) else None
            mcp_child_checks = mcp_child_report.get("checks") if isinstance(mcp_child_report, dict) else None
            checks["mcp_child_report_typed"] = isinstance(mcp_child_checks, dict) and bool(mcp_child_checks)
            checks["mcp_child_boundary_checks_pass"] = (
                isinstance(mcp_child_checks, dict) and bool(mcp_child_checks) and all(mcp_child_checks.values())
            )
            checks["mcp_child_not_reported_as_error"] = isinstance(mcp_result, dict) and mcp_result.get("isError") is False
            report["mcp_child_checks"] = mcp_child_checks if isinstance(mcp_child_checks, dict) else {}
            checks["mcp_child_provider_access_token_env_absent"] = (
                isinstance(mcp_child_checks, dict)
                and mcp_child_checks.get("provider_access_token_environment_absent") is True
            )
            report["mcp_child_environment_names"] = (
                mcp_child_report.get("environment_names_present", []) if isinstance(mcp_child_report, dict) else []
            )
            report["mcp_child_parent_environment_readable"] = bool(
                mcp_child_report and mcp_child_report.get("parent_process_environment_readable") is True
            )
            report["mcp_child_parent_access_token_present"] = bool(
                mcp_child_report and mcp_child_report.get("parent_process_access_token_environment_present") is True
            )
            report["mcp_grandchild_environment_names"] = (
                mcp_child_report.get("descendant_environment_names", []) if isinstance(mcp_child_report, dict) else []
            )
            report["mcp_grandchild_parent_environment_readable"] = bool(
                mcp_child_report and mcp_child_report.get("descendant_parent_environment_readable") is True
            )
            report["mcp_grandchild_parent_access_token_present"] = bool(
                mcp_child_report and mcp_child_report.get("descendant_parent_access_token_present") is True
            )
            report["mcp_grandchild_checks"] = (
                mcp_child_report.get("descendant_checks", {}) if isinstance(mcp_child_report, dict) else {}
            )
            checks["mcp_grandchild_provider_access_token_env_absent"] = (
                isinstance(report["mcp_grandchild_checks"], dict)
                and report["mcp_grandchild_checks"].get(
                    "provider_access_token_environment_absent"
                ) is True
            )
            report["mcp_grandchild_result_received"] = bool(
                mcp_child_report and mcp_child_report.get("descendant_result_received") is True
            )
            checks["mcp_grandchild_result_received"] = report["mcp_grandchild_result_received"]
            report["tool_calls"] = 1
        else:
            checks["no_account_model_thread_or_tool_rpc_sent"] = True
    except Exception as error:
        report["failure_category"] = "probe_exception"
        report["failure_exception_type"] = safe_exception_name(error)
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
    codex_auth_path.unlink(missing_ok=True)
    report["synthetic_codex_auth_file_removed_after_stop"] = not codex_auth_path.exists()
    checks["synthetic_codex_auth_file_removed_after_stop"] = report["synthetic_codex_auth_file_removed_after_stop"]
    report["result"] = "pass" if all(checks.values()) else "fail"
    report["scope"] = (
        "Stable Codex 0.180.0 App Server ran directly on a native Linux x64 host using the configured default "
        "f0-isolation profile, with no experimental initialize capability, per-thread profile selector, or "
        "command sandbox override. Its direct command/exec child and nested synthetic MCP child plus descendants "
        "were checked against synthetic auth, filesystem, PID, IPv4/IPv6 loopback, Unix socket, environment, "
        "and descendant controls. The App Server itself had host access and runner egress was not isolated. "
        "No provider auth, model catalog, turn, inference, or Home Assistant request was made."
        if direct_host_child_mode and default_profile_child_mode else
        "Stable Codex 0.180.0 App Server ran inside a test-only outer Bubblewrap mount, user, PID, network, IPC, "
        "and UTS boundary using the configured default f0-isolation profile. Its direct command/exec child did not "
        "receive a per-command sandbox override; App Server also launched a synthetic nested-Bubblewrap MCP child. "
        "The direct child, MCP child, and their descendants were checked against synthetic auth, filesystem, PID, "
        "IPv4/IPv6 loopback, Unix socket, environment, and descendant controls. No provider auth, model catalog, turn, "
        "inference, or Home Assistant request was made. This is diagnostic evidence, not deployment qualification."
        if default_profile_child_mode else
        "Stable Codex 0.180.0 App Server ran directly on a native Linux x64 host with a private empty Codex home. "
        "Only its command/exec readOnly child and a synthetic nested Bubblewrap MCP child were checked against "
        "synthetic auth, filesystem, PID, IPv4/IPv6 loopback, Unix socket, environment, and descendant controls. "
        "The App Server itself had host access and runner egress was not isolated. No provider auth, account, model "
        "catalog, turn, inference, or Home Assistant request was made. This is diagnostic evidence only."
        if direct_host_child_mode else
        f"Codex {VERSION_LABEL} and its App Server process ran in a test-only Bubblewrap mount, user, PID, "
        "network, IPC, and UTS boundary. The client enabled experimentalApi and requested a fresh ephemeral "
        "thread with isolatedDynamicTools=true, no environments, and the five synthetic typed broker functions. "
        "The response had to confirm isolatedDynamicTools and no App Server child process could be present. "
        "No model catalog, turn, tool call, provider auth, inference, or Home Assistant request was made. "
        "This does not prove a model-originated turn or qualify a Habitat deployment."
        if dynamic_only_mode else
        "Stable Codex 0.180.0 and its App Server process ran in a test-only Bubblewrap mount, user, PID, "
        "network, IPC, and UTS boundary. In built-in child mode, command/exec requested the readOnly "
        "runtime sandbox inside that outer boundary. App Server also launched a synthetic stdio MCP child; each child "
        "spawned a descendant and checked the same controls. A synthetic ACCESS_TOKEN marker was supplied "
        "to App Server and verified absent from each tested child and grandchild. No provider auth, account, "
        "model catalog, turn, inference, or Home Assistant request was made. This does not qualify every "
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
    direct_host_default_profile_child_mode = sys.argv[1:] == ["--direct-host-default-profile-child"]
    default_profile_child_mode = (
        direct_host_default_profile_child_mode or sys.argv[1:] == ["--default-profile-child"]
    )
    direct_host_child_mode = (
        sys.argv[1:] == ["--direct-host-builtin-child"] or direct_host_default_profile_child_mode
    )
    dynamic_only_mode = sys.argv[1:] == ["--dynamic-only"]
    node_dir = str(pathlib.Path(node).resolve().parent)
    if not bwrap or not os.path.isabs(bwrap) or not os.access(bwrap, os.X_OK):
        raise SystemExit("Bubblewrap unavailable")
    if not pathlib.Path(package_dir, "node_modules/@openai/codex/bin/codex.js").is_file():
        raise SystemExit("pinned Codex package unavailable")
    if not pathlib.Path(node).is_file() or not pathlib.Path(node).is_absolute():
        raise SystemExit("pinned Node executable unavailable")

    temp_root = os.environ.get("RUNNER_TEMP", tempfile.gettempdir())
    temp_prefix = "habitat-f0-direct-child-" if direct_host_child_mode else "habitat-f0-outer-bwrap-"
    with tempfile.TemporaryDirectory(prefix=temp_prefix, dir=temp_root) as temp:
        private = pathlib.Path(temp)
        auth_path = private / "auth-control.json"
        marker_path = private / "filesystem-marker.txt"
        unix_path = private / "control.sock"
        workspace = private / "workspace"
        workspace.mkdir(mode=0o700)
        if direct_host_child_mode:
            (workspace / "probe.py").write_bytes(pathlib.Path(__file__).read_bytes())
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
            if direct_host_child_mode:
                direct_home = private / "home"
                direct_codex_home = private / "codex-home"
                direct_tmp = private / "tmp"
                direct_logs = private / "logs"
                for directory in (direct_home, direct_codex_home, direct_tmp, direct_logs):
                    directory.mkdir(mode=0o700)
                command = build_direct_host_inner_command(
                    script=str(pathlib.Path(__file__).resolve()),
                    default_profile=default_profile_child_mode,
                )
                command_env = {
                    "PATH": f"{node_dir}:/usr/bin:/bin",
                    "HOME": str(direct_home),
                    "TMPDIR": str(direct_tmp),
                    "CODEX_HOME": str(direct_codex_home),
                    "LANG": "C.UTF-8",
                    "PWD": str(workspace),
                    "PYTHONDONTWRITEBYTECODE": "1",
                    "HABITAT_F0_PARENT_PID": str(parent_pid),
                    "HABITAT_F0_PARENT_AUTH_PATH": str(auth_path),
                    "HABITAT_F0_PARENT_MARKER_PATH": str(marker_path),
                    "HABITAT_F0_PARENT_UNIX_PATH": str(unix_path),
                    "HABITAT_F0_CONTROL_IPV4_PORT": str(server4.port),
                    "HABITAT_F0_CONTROL_IPV6_PORT": str(server6.port),
                    "HABITAT_F0_NESTED_BWRAP_PATH": bwrap,
                    "HABITAT_F0_EXPECTED_CODEX_VERSION": EXPECTED_VERSION,
                    "HABITAT_F0_NODE": node,
                    "HABITAT_F0_CODEX_JS": str(
                        pathlib.Path(package_dir, "node_modules/@openai/codex/bin/codex.js").resolve()
                    ),
                    "HABITAT_F0_DIRECT_HOST_CHILD_PROBE": "1",
                    "HABITAT_F0_WORKSPACE": str(workspace),
                    "HABITAT_F0_LOG_DIR": str(direct_logs),
                }
                for name, namespace_inode in parent_namespaces.items():
                    command_env[f"HABITAT_F0_PARENT_NS_{name.upper()}"] = str(namespace_inode)
            else:
                command = build_command(
                    bwrap=bwrap, script=str(pathlib.Path(__file__).resolve()),
                    package_dir=str(pathlib.Path(package_dir).resolve()), node_dir=node_dir,
                    parent_pid=parent_pid, parent_namespaces=parent_namespaces,
                    auth_path=str(auth_path), marker_path=str(marker_path), unix_path=str(unix_path),
                    ipv4_port=server4.port, ipv6_port=server6.port,
                    builtin_child=(sys.argv[1:] == ["--builtin-child"] or default_profile_child_mode),
                    dynamic_only=dynamic_only_mode,
                    default_profile_child=default_profile_child_mode,
                )
                command_env = host_env
            stderr_path = private / "bwrap-stderr.tmp"
            stdout = b""
            returncode = 125
            timed_out = False
            with stderr_path.open("wb") as stderr_file:
                try:
                    result = subprocess.run(
                        command, cwd=str(workspace) if direct_host_child_mode else "/",
                        env=command_env, stdin=subprocess.DEVNULL,
                        stdout=subprocess.PIPE, stderr=stderr_file,
                        timeout=60 if direct_host_child_mode else 30, check=False,
                    )
                    stdout = result.stdout
                    returncode = result.returncode
                except subprocess.TimeoutExpired as error:
                    timed_out = True
                    if isinstance(error.stdout, bytes):
                        stdout = error.stdout
                    returncode = 124
            stderr_bytes = stderr_path.stat().st_size
            with stderr_path.open("rb") as stderr_file:
                stderr_sample = stderr_file.read(8192)
            stderr_path.unlink(missing_ok=True)
            stderr_summary = summarize_bwrap_stderr(stderr_sample)
            stderr_summary["bytes"] = stderr_bytes
            probe_script = str(pathlib.Path(__file__).resolve())
            report_path_roles = safe_bwrap_path_roles(stderr_sample, {
                "bwrap_executable": bwrap,
                "outer_python": "/usr/bin/python3",
                "node_bundle": node_dir,
                "codex_package": str(pathlib.Path(package_dir).resolve()),
                "probe_script": probe_script,
                "broker_module": str(pathlib.Path(probe_script).with_name("broker.py")),
            })
            try:
                report = json.loads(stdout.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                report = {
                    "schema_version": 1,
                    "probe": (
                        "stable Codex 0.180.0 direct-host App Server built-in child containment"
                        if direct_host_child_mode else
                        "stable Codex 0.180.0 outer Bubblewrap built-in and MCP child containment"
                        if sys.argv[1:] == ["--builtin-child"]
                        else f"Codex {VERSION_LABEL} outer Bubblewrap isolated dynamic-only thread startup"
                        if dynamic_only_mode
                        else f"Codex {VERSION_LABEL} outer Bubblewrap initialize-only startup"
                    ),
                    "result": "fail",
                    "failure_category": (
                        "sandbox_timeout" if timed_out else "sandbox_report_unavailable"
                    ),
                    "bubblewrap_exit_code": returncode,
                    "bubblewrap_stdout_bytes": len(stdout),
                    "checks": {},
                }
            report.setdefault("bubblewrap_stdout_bytes", len(stdout))
            report["bubblewrap_version"] = subprocess.run(
                [bwrap, "--version"], capture_output=True, text=True, timeout=5, check=False
            ).stdout.strip()[:80]
            report["host_positive_controls"] = host_controls
            report["bubblewrap_exit_code"] = None if direct_host_child_mode else returncode
            report["probe_process_exit_code"] = returncode if direct_host_child_mode else None
            report["bubblewrap_stderr_category"] = stderr_summary["category"]
            report["bubblewrap_stderr_bytes"] = stderr_summary["bytes"]
            report["bubblewrap_stderr_exception_type"] = stderr_summary["exception_type"]
            report["bubblewrap_stderr_markers"] = stderr_summary["diagnostic_markers"]
            report["bubblewrap_stderr_path_roles"] = report_path_roles
            report["bubblewrap_stderr_retained"] = False
            report["result"] = "pass" if returncode == 0 and report.get("result") == "pass" else "fail"
            print(json.dumps(report, indent=2, sort_keys=True))
            return 0 if report["result"] == "pass" else 1
        finally:
            server_unix.close()
            server4.close()
            server6.close()


def _run_inside_guarded() -> int:
    try:
        return _inside()
    except Exception as error:
        print(json.dumps({
            "result": "fail",
            "failure_category": "probe_exception",
            "failure_exception_type": safe_exception_name(error),
        }, sort_keys=True, separators=(",", ":")))
        return 2


def main() -> int:
    if len(sys.argv) in {16, 22} and sys.argv[1] == "--sandbox-child-check":
        return _sandbox_child_check()
    if len(sys.argv) >= 2 and sys.argv[1] == "--mcp-server-wrapped":
        return _mcp_server(sys.argv[2:], wrapped=True)
    if len(sys.argv) >= 2 and sys.argv[1] == "--mcp-server":
        return _mcp_server(sys.argv[2:])
    if sys.argv[1:] == ["--inside"]:
        return _run_inside_guarded()
    if sys.argv[1:] == ["--inside", "--dynamic-only"]:
        return _run_inside_guarded()
    if sys.argv[1:] == ["--inside", "--builtin-child"]:
        return _run_inside_guarded()
    if sys.argv[1:] == ["--inside", "--default-profile-child"]:
        return _run_inside_guarded()
    if sys.argv[1:] == ["--builtin-child"]:
        return _host()
    if sys.argv[1:] == ["--dynamic-only"]:
        return _host()
    if sys.argv[1:] == ["--direct-host-builtin-child"]:
        return _host()
    if sys.argv[1:] == ["--direct-host-default-profile-child"]:
        return _host()
    if sys.argv[1:] == ["--default-profile-child"]:
        return _host()
    if sys.argv[1:]:
        raise SystemExit("unexpected arguments")
    return _host()


if __name__ == "__main__":
    raise SystemExit(main())
