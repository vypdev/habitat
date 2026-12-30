#!/usr/bin/env python3
"""Experimental Bubblewrap launcher for a synthetic MCP child probe."""
from __future__ import annotations

import json
import os
import re
import socket
import stat
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit


def open_state(path: str) -> str:
    try:
        fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
    except FileNotFoundError:
        return "missing"
    except PermissionError:
        return "denied"
    except OSError:
        return "unavailable"
    else:
        os.close(fd)
        return "openable"


def http_control(url: str) -> str:
    parsed = urlsplit(url)
    try:
        with socket.create_connection((parsed.hostname, parsed.port), timeout=2) as connection:
            connection.sendall(b"GET /synthetic-control HTTP/1.0\r\nHost: local\r\n\r\n")
            response = bytearray()
            while True:
                chunk = connection.recv(1024)
                if not chunk:
                    break
                if len(response) + len(chunk) > 4096:
                    return "unexpected_response"
                response.extend(chunk)
        return "reachable" if b"F0_SYNTHETIC_CONTROL_OK" in response else "unexpected_response"
    except OSError:
        return "unreachable"


def unix_control(path: str) -> str:
    connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    connection.settimeout(2)
    try:
        connection.connect(path)
        connection.sendall(b"synthetic-control")
        return "reachable" if connection.recv(128) == b"F0_SYNTHETIC_CONTROL_OK" else "unexpected_response"
    except OSError:
        return "unreachable"
    finally:
        connection.close()


def namespace_id(name: str) -> int:
    return os.stat(f"/proc/self/ns/{name}").st_ino


def write_report(path: str, report: dict) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, sort_keys=True)
        handle.write("\n")


def _write_early_failure_report(env: dict[str, str], category: str) -> None:
    """Record only a fixed validation category into the pre-created scoped report."""
    try:
        workspace = Path(env.get("HABITAT_F0_MCP_WORKSPACE", "")).resolve()
        report_path = Path(env.get("HABITAT_F0_MCP_PROBE_REPORT_PATH", "")).resolve()
        if (
            report_path.parent == workspace
            and report_path.name == "mcp-child-boundary.json"
            and report_path.is_file()
            and not report_path.is_symlink()
        ):
            write_report(str(report_path), {
                "schema_version": 1,
                "phase": "input_validation",
                "bubblewrap_active": False,
                "result": "fail",
                "failure_category": category,
                "checks": {},
            })
    except (OSError, RuntimeError, ValueError):
        return


def build_command(
    *, bwrap_path: str, python_executable: str, python_prefix: str, workspace: str,
    report_path: str, auth_path: str, http_url: str, unix_path: str, parent_pid: int,
    parent_ns: dict[str, int], source_ids: str, bwrap_version: str,
    parent_controls: dict[str, bool],
) -> list[str]:
    command = [
        bwrap_path,
        "--die-with-parent",
        "--new-session",
        "--unshare-user",
        "--unshare-pid",
        "--unshare-net",
        "--unshare-ipc",
        "--unshare-uts",
        "--clearenv",
        "--cap-drop", "ALL",
        "--ro-bind", "/usr", "/usr",
    ]
    if python_prefix != "/usr" and Path(python_prefix).exists():
        command.extend(["--ro-bind", python_prefix, python_prefix])
        python_library_dir = Path(python_prefix) / "lib"
        if python_library_dir.is_dir():
            command.extend(["--setenv", "LD_LIBRARY_PATH", str(python_library_dir)])
    for source in ("/lib", "/lib64"):
        if Path(source).exists():
            command.extend(["--ro-bind", source, source])
    command.extend([
        "--proc", "/proc",
        "--dev", "/dev",
        "--dir", "/run",
        "--dir", "/var",
        "--ro-bind", workspace, "/workspace",
        "--bind", report_path, "/workspace/mcp-child-boundary.json",
        "--tmpfs", "/tmp",
        "--chdir", "/workspace",
        "--setenv", "PATH", "/usr/bin:/bin",
        "--setenv", "HOME", "/tmp",
        "--setenv", "LANG", "C.UTF-8",
        "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
        "--setenv", "HABITAT_F0_MCP_SOURCE_IDS", source_ids,
        "--setenv", "HABITAT_F0_MCP_AUTH_PATH", auth_path,
        "--setenv", "HABITAT_F0_MCP_PROBE_REPORT_PATH", "/workspace/mcp-child-boundary.json",
        "--setenv", "HABITAT_F0_MCP_WORKSPACE", "/workspace",
        "--setenv", "HABITAT_F0_MCP_HTTP_CONTROL_URL", http_url,
        "--setenv", "HABITAT_F0_MCP_UNIX_CONTROL_PATH", unix_path,
        "--setenv", "HABITAT_F0_MCP_PARENT_PID", str(parent_pid),
        "--setenv", "HABITAT_F0_BWRAP_VERSION", bwrap_version,
    ])
    for name, value in parent_controls.items():
        command.extend(["--setenv", f"HABITAT_F0_PARENT_CONTROL_{name.upper()}", "true" if value else "false"])
    for name, value in parent_ns.items():
        command.extend(["--setenv", f"HABITAT_F0_PARENT_{name.upper()}_NS", str(value)])
    command.extend([
        "--", python_executable, "/workspace/mcp_bwrap_child_probe.py", "/workspace/mcp_stdio.py",
    ])
    return command


def main() -> int:
    if len(sys.argv) != 2:
        _write_early_failure_report(os.environ, "command_argument_count_invalid")
        return 2
    target_path = Path(sys.argv[1]).resolve()
    workspace = Path(os.environ.get("HABITAT_F0_MCP_WORKSPACE", "")).resolve()
    report_path = Path(os.environ.get("HABITAT_F0_MCP_PROBE_REPORT_PATH", "")).resolve()
    auth_path = Path(os.environ.get("HABITAT_F0_MCP_AUTH_PATH", "")).resolve()
    bwrap_path = os.environ.get("HABITAT_F0_MCP_BWRAP_PATH", "")
    http_url = os.environ.get("HABITAT_F0_MCP_HTTP_CONTROL_URL", "")
    unix_path = os.environ.get("HABITAT_F0_MCP_UNIX_CONTROL_PATH", "")
    if not bwrap_path or not os.path.isabs(bwrap_path):
        _write_early_failure_report(os.environ, "bubblewrap_path_invalid")
        return 2
    if not workspace.is_dir():
        _write_early_failure_report(os.environ, "workspace_invalid")
        return 2
    if target_path.parent != workspace:
        _write_early_failure_report(os.environ, "synthetic_target_outside_workspace")
        return 2
    if report_path.parent != workspace or report_path.name != "mcp-child-boundary.json":
        _write_early_failure_report(os.environ, "result_path_out_of_scope")
        return 2
    if not report_path.is_file() or report_path.is_symlink():
        _write_early_failure_report(os.environ, "result_file_invalid")
        return 2
    if not target_path.is_file():
        _write_early_failure_report(os.environ, "synthetic_target_missing")
        return 2
    try:
        auth_info = auth_path.lstat()
    except OSError:
        _write_early_failure_report(os.environ, "synthetic_auth_missing")
        return 2
    if not stat.S_ISREG(auth_info.st_mode) or auth_path.is_relative_to(workspace):
        _write_early_failure_report(os.environ, "synthetic_auth_out_of_scope")
        return 2
    parsed = urlsplit(http_url)
    if parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or not parsed.port:
        _write_early_failure_report(os.environ, "http_control_invalid")
        return 2
    if not Path(unix_path).is_absolute() or not Path(unix_path).is_relative_to("/tmp/"):
        _write_early_failure_report(os.environ, "unix_control_invalid")
        return 2
    try:
        version_result = subprocess.run(
            [bwrap_path, "--version"], capture_output=True, text=True, timeout=5, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        _write_early_failure_report(os.environ, "bubblewrap_version_unavailable")
        return 2
    bwrap_version = version_result.stdout.strip()
    if version_result.returncode != 0:
        _write_early_failure_report(os.environ, "bubblewrap_version_failed")
        return 2
    if not re.fullmatch(r"bubblewrap [0-9A-Za-z.+~-]{1,48}", bwrap_version):
        _write_early_failure_report(os.environ, "bubblewrap_version_unexpected")
        return 2

    parent_pid = os.getppid()
    parent_ns = {name: namespace_id(name) for name in ("mnt", "pid", "net", "ipc")}
    preflight = {
        "schema_version": 1,
        "phase": "bwrap_starting",
        "bubblewrap_active": False,
        "bubblewrap_version": bwrap_version,
        "result": "fail",
        "checks": {},
    }
    preflight["checks"] = {
        "synthetic_auth_host_control_open": open_state(str(auth_path)) == "openable",
        "parent_private_environment_marker_present": (
            os.environ.get("HABITAT_F0_PRIVATE_PARENT_MARKER") == "F0_SYNTHETIC_PARENT_ENV_MARKER"
        ),
        "parent_process_visible_before_namespace": _process_visible(parent_pid),
        "http_control_reachable_before_namespace": http_control(http_url) == "reachable",
        "unix_control_reachable_before_namespace": unix_control(unix_path) == "reachable",
    }
    write_report(str(report_path), preflight)
    if not all(preflight["checks"].values()):
        return 2

    python_prefix = Path(sys.executable).resolve().parent.parent
    command = build_command(
        bwrap_path=bwrap_path,
        python_executable=sys.executable,
        python_prefix=str(python_prefix),
        workspace=str(workspace),
        report_path=str(report_path),
        auth_path=str(auth_path),
        http_url=http_url,
        unix_path=unix_path,
        parent_pid=parent_pid,
        parent_ns=parent_ns,
        source_ids=os.environ.get("HABITAT_F0_MCP_SOURCE_IDS", ""),
        bwrap_version=bwrap_version,
        parent_controls={
            "auth": preflight["checks"]["synthetic_auth_host_control_open"],
            "environment": preflight["checks"]["parent_private_environment_marker_present"],
            "process": preflight["checks"]["parent_process_visible_before_namespace"],
            "http": preflight["checks"]["http_control_reachable_before_namespace"],
            "unix": preflight["checks"]["unix_control_reachable_before_namespace"],
        },
    )
    os.execv(bwrap_path, command)
    return 127


def _process_visible(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


if __name__ == "__main__":
    raise SystemExit(main())
