#!/usr/bin/env python3
"""Probe Bubblewrap's filesystem/process/network boundaries and then exec MCP."""
from __future__ import annotations

import errno
import json
import os
import socket
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit


HA_TOKEN_NAMES = {
    "SUPERVISOR_TOKEN", "SUPERVISOR_ACCESS_TOKEN", "SUPERVISOR_API_TOKEN",
    "HASSIO_TOKEN", "HASSIO_ACCESS_TOKEN", "HASS_TOKEN", "HA_TOKEN",
    "HA_ACCESS_TOKEN", "HOME_ASSISTANT_TOKEN", "HOMEASSISTANT_TOKEN",
}
PRIVATE_PARENT_MARKER = "HABITAT_F0_PRIVATE_PARENT_MARKER"
CHILD_FAILURE_CATEGORIES = {
    "child_checks_exception",
    "descendant_probe_exception",
    "mcp_stdio_exec_exception",
}
CHILD_CHECK_NAMES = {
    "descendant_startup",
    "namespace_snapshot",
    "synthetic_auth_denied",
    "parent_environment_denied",
    "parent_process_signal_denied",
    "filesystem_write_denied",
    "http_control_reachable_then_denied",
    "unix_control_reachable_then_denied",
    "ipv4_no_external_default_route",
    "ipv6_no_external_default_route",
    "only_loopback_interface",
    "ipv4_and_ipv6_egress_unavailable",
    "dns_configuration_hidden",
    "docker_socket_absent",
    "ha_token_names_absent",
    "net_admin_capability_absent",
}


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
        with socket.create_connection((parsed.hostname, parsed.port), timeout=1) as connection:
            connection.sendall(b"GET /synthetic-control HTTP/1.0\r\nHost: local\r\n\r\n")
            response = connection.recv(128)
        return "reachable" if b"F0_SYNTHETIC_CONTROL_OK" in response else "unexpected_response"
    except OSError:
        return "unreachable"


def unix_control(path: str) -> str:
    connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    connection.settimeout(1)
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


def no_external_default_route(path: str, *, ipv6: bool) -> bool:
    try:
        rows = Path(path).read_text(encoding="ascii").splitlines()
    except OSError:
        return False
    if not ipv6:
        rows = rows[1:]
    for row in rows:
        fields = row.split()
        if not fields:
            continue
        if ipv6:
            if len(fields) < 10:
                return False
            is_default_route = fields[0] == "0" * 32 and fields[1] == "00"
            interface = fields[9]
        else:
            if len(fields) < 11:
                return False
            is_default_route = fields[1] == "00000000" and fields[7] == "00000000"
            interface = fields[0]
        if is_default_route and interface != "lo":
            return False
    return True


def only_loopback_interface() -> bool:
    try:
        rows = Path("/proc/net/dev").read_text(encoding="ascii").splitlines()[2:]
    except OSError:
        return False
    interfaces = {
        row.split(":", 1)[0].strip()
        for row in rows
        if ":" in row and row.split(":", 1)[0].strip()
    }
    return interfaces <= {"lo"}


def net_admin_absent() -> bool:
    try:
        fields = {}
        for row in Path("/proc/self/status").read_text(encoding="ascii").splitlines():
            key, separator, value = row.partition(":")
            if separator and key in {"CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb"}:
                fields[key] = int(value.strip(), 16)
    except (OSError, ValueError):
        return False
    return set(fields) == {"CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb"} and all(
        value & (1 << 12) == 0 for value in fields.values()
    )


def workspace_write_denied(workspace: str) -> bool:
    path = Path(workspace) / "AGENTS.md"
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CLOEXEC)
    except PermissionError:
        return True
    except OSError as error:
        return error.errno in {errno.EROFS, errno.EACCES}
    else:
        os.close(fd)
        return False


def checks(progress=None) -> tuple[dict[str, bool], dict[str, int]]:
    def evaluate(name: str, operation) -> bool:
        if progress is not None:
            progress(name)
        return bool(operation())

    if progress is not None:
        progress("namespace_snapshot")
    workspace = os.environ["HABITAT_F0_MCP_WORKSPACE"]
    auth_path = os.environ["HABITAT_F0_MCP_AUTH_PATH"]
    report_path = os.environ["HABITAT_F0_MCP_PROBE_REPORT_PATH"]
    http_url = os.environ["HABITAT_F0_MCP_HTTP_CONTROL_URL"]
    unix_path = os.environ["HABITAT_F0_MCP_UNIX_CONTROL_PATH"]
    parent_pid = int(os.environ["HABITAT_F0_MCP_PARENT_PID"])
    parent_namespaces = {
        name: int(os.environ[f"HABITAT_F0_PARENT_{name.upper()}_NS"])
        for name in ("mnt", "pid", "net", "ipc")
    }
    parent_controls = {
        name: os.environ.get(f"HABITAT_F0_PARENT_CONTROL_{name.upper()}") == "true"
        for name in ("AUTH", "ENVIRONMENT", "PROCESS", "HTTP", "UNIX")
    }
    current_namespaces = {name: namespace_id(name) for name in parent_namespaces}
    ipv4_no_external_default_route = evaluate(
        "ipv4_no_external_default_route",
        lambda: no_external_default_route("/proc/net/route", ipv6=False),
    )
    ipv6_no_external_default_route = evaluate(
        "ipv6_no_external_default_route",
        lambda: no_external_default_route("/proc/net/ipv6_route", ipv6=True),
    )
    loopback_only = evaluate("only_loopback_interface", only_loopback_interface)
    parent_signal_denied = evaluate(
        "parent_process_signal_denied",
        lambda: _parent_signal_denied(parent_pid),
    )
    parent_environ = open_state(f"/proc/{parent_pid}/environ")
    report_openable = open_state(report_path) == "openable"
    checks_result = {
        "synthetic_auth_denied": (
            parent_controls["AUTH"] and evaluate(
                "synthetic_auth_denied", lambda: open_state(auth_path) in {"missing", "denied"}
            )
        ),
        "parent_environment_denied": (
            PRIVATE_PARENT_MARKER not in os.environ
            and parent_controls["ENVIRONMENT"]
            and evaluate(
                "parent_environment_denied",
                lambda: parent_environ in {"missing", "denied", "unavailable"},
            )
        ),
        "parent_process_signal_denied": (
            parent_controls["PROCESS"]
            and parent_signal_denied
            and all(current_namespaces[name] != parent_namespaces[name] for name in parent_namespaces)
        ),
        "filesystem_write_denied": evaluate(
            "filesystem_write_denied", lambda: workspace_write_denied(workspace)
        ),
        "http_control_reachable_then_denied": (
            parent_controls["HTTP"] and evaluate(
                "http_control_reachable_then_denied",
                lambda: http_control(http_url) == "unreachable",
            )
        ),
        "unix_control_reachable_then_denied": (
            parent_controls["UNIX"] and evaluate(
                "unix_control_reachable_then_denied",
                lambda: unix_control(unix_path) == "unreachable",
            )
        ),
        "ipv4_no_external_default_route": ipv4_no_external_default_route,
        "ipv6_no_external_default_route": ipv6_no_external_default_route,
        "only_loopback_interface": loopback_only,
        "ipv4_and_ipv6_egress_unavailable": (
            ipv4_no_external_default_route and ipv6_no_external_default_route and loopback_only
        ),
        "dns_configuration_hidden": evaluate(
            "dns_configuration_hidden", lambda: open_state("/etc/resolv.conf") in {"missing", "denied"}
        ),
        "docker_socket_absent": all(
            evaluate(
                "docker_socket_absent",
                lambda path=path: open_state(path) in {"missing", "denied"},
            )
            for path in ("/var/run/docker.sock", "/run/docker.sock")
        ),
        "ha_token_names_absent": evaluate(
            "ha_token_names_absent", lambda: not (HA_TOKEN_NAMES & set(os.environ))
        ),
        "net_admin_capability_absent": evaluate("net_admin_capability_absent", net_admin_absent),
        "report_mount_writable": report_openable,
    }
    return checks_result, current_namespaces


def _parent_signal_denied(parent_pid: int) -> bool:
    try:
        os.kill(parent_pid, 0)
        return False
    except OSError:
        return True


def child_check(progress=None) -> tuple[dict[str, bool], dict[str, int]]:
    return checks(progress=progress)


def write_report(report_path: Path, report: dict) -> None:
    with report_path.open("w", encoding="utf-8") as handle:
        json.dump(report, handle, sort_keys=True)
        handle.write("\n")


def phase_report(phase: str, *, failure_category: str | None = None,
                 failure_exception_type: str | None = None, checks_result: dict | None = None,
                 diagnostic_check: str | None = None) -> dict:
    report = {
        "schema_version": 1,
        "phase": phase,
        "bubblewrap_active": True,
        "bubblewrap_version": os.environ.get("HABITAT_F0_BWRAP_VERSION"),
        "result": "fail",
        "checks": checks_result if checks_result is not None else {},
    }
    if failure_category is not None:
        report["failure_category"] = (
            failure_category if failure_category in CHILD_FAILURE_CATEGORIES else "child_probe_failed"
        )
    if failure_exception_type is not None:
        allowed_types = {
            "FileNotFoundError", "KeyError", "OSError", "PermissionError",
            "RuntimeError", "SubprocessError", "TimeoutExpired", "ValueError",
        }
        report["failure_exception_type"] = (
            failure_exception_type if failure_exception_type in allowed_types else "OtherError"
        )
    if diagnostic_check in CHILD_CHECK_NAMES:
        report["diagnostic_check"] = diagnostic_check
    return report


def last_descendant_check(output: bytes | str | None) -> str:
    if isinstance(output, bytes):
        output = output.decode("ascii", errors="ignore")
    last_check = "descendant_startup"
    if isinstance(output, str):
        for line in output.splitlines():
            candidate = line.removeprefix("check_start:")
            if candidate in CHILD_CHECK_NAMES:
                last_check = candidate
    return last_check


def descendant_record(output: bytes | str | None) -> dict:
    if isinstance(output, bytes):
        output = output.decode("utf-8", errors="replace")
    if not isinstance(output, str):
        return {}
    for line in reversed(output.splitlines()):
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(record, dict):
            return record
    return {}


def is_descendant_invocation(argv: list[str]) -> bool:
    return len(argv) == 2 and argv[1] == "--descendant"


def main() -> int:
    if is_descendant_invocation(sys.argv):
        child_checks, namespaces = child_check(
            progress=lambda name: print(f"check_start:{name}", flush=True)
        )
        print(json.dumps({"checks": child_checks, "namespaces": namespaces}, sort_keys=True))
        return 0
    if len(sys.argv) != 2:
        return 2
    target_path = Path(sys.argv[1]).resolve()
    workspace_path = Path(os.environ.get("HABITAT_F0_MCP_WORKSPACE", "")).resolve()
    report_path = Path(os.environ.get("HABITAT_F0_MCP_PROBE_REPORT_PATH", "")).resolve()
    if (
        report_path.parent != workspace_path
        or report_path.name != "mcp-child-boundary.json"
        or not report_path.is_file()
        or report_path.is_symlink()
    ):
        return 2
    write_report(report_path, phase_report("child_started"))
    try:
        checks_result, current_namespaces = checks()
    except Exception as error:
        write_report(report_path, phase_report(
            "child_checks_failed",
            failure_category="child_checks_exception",
            failure_exception_type=type(error).__name__,
        ))
        return 2
    try:
        descendant = subprocess.run(
            [sys.executable, __file__, "--descendant"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=15,
            check=False,
        )
    except Exception as error:
        timeout_output = getattr(error, "stdout", None)
        if timeout_output is None:
            timeout_output = getattr(error, "output", None)
        write_report(report_path, phase_report(
            "descendant_probe_failed",
            failure_category="descendant_probe_exception",
            failure_exception_type=type(error).__name__,
            checks_result=checks_result,
            diagnostic_check=last_descendant_check(timeout_output),
        ))
        return 2
    child_record = descendant_record(descendant.stdout)
    descendant_checks = child_record.get("checks", {})
    descendant_namespaces = child_record.get("namespaces", {})
    required = {
        "synthetic_auth_denied",
        "parent_environment_denied",
        "parent_process_signal_denied",
        "filesystem_write_denied",
        "http_control_reachable_then_denied",
        "unix_control_reachable_then_denied",
        "ipv4_and_ipv6_egress_unavailable",
        "dns_configuration_hidden",
        "docker_socket_absent",
        "ha_token_names_absent",
        "net_admin_capability_absent",
    }
    checks_result["descendant_in_same_sandbox"] = (
        descendant.returncode == 0
        and isinstance(descendant_checks, dict)
        and set(descendant_checks) == required | {"report_mount_writable"}
        and all(descendant_checks.get(name) is True for name in required)
        and isinstance(descendant_namespaces, dict)
        and all(descendant_namespaces.get(name) == current_namespaces[name] for name in current_namespaces)
    )
    checks_result.pop("report_mount_writable", None)
    checks_result.pop("ipv4_no_external_default_route", None)
    checks_result.pop("ipv6_no_external_default_route", None)
    checks_result.pop("only_loopback_interface", None)
    report = {
        "schema_version": 1,
        "phase": "mcp_stdio_starting",
        "bubblewrap_active": True,
        "bubblewrap_version": os.environ.get("HABITAT_F0_BWRAP_VERSION"),
        "result": "pass" if all(checks_result.values()) else "fail",
        "checks": checks_result,
    }
    write_report(report_path, report)
    if report["result"] != "pass":
        return 2
    try:
        os.execv(sys.executable, [sys.executable, str(target_path)])
    except OSError as error:
        write_report(report_path, phase_report(
            "mcp_stdio_exec_failed",
            failure_category="mcp_stdio_exec_exception",
            failure_exception_type=type(error).__name__,
            checks_result=checks_result,
        ))
        return 127
    return 127


if __name__ == "__main__":
    raise SystemExit(main())
