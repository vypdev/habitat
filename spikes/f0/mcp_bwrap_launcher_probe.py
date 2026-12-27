#!/usr/bin/env python3
"""Exercise the test-only Bubblewrap launcher without starting App Server."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from app_server_mcp_landlock_probe import SyntheticControlEndpoints
from app_server_mcp_probe import _bwrap_child_report_complete


ROOT = Path(__file__).parent
HA_TOKEN_NAMES = (
    "SUPERVISOR_TOKEN",
    "SUPERVISOR_ACCESS_TOKEN",
    "SUPERVISOR_API_TOKEN",
    "HASSIO_TOKEN",
    "HASSIO_ACCESS_TOKEN",
    "HASS_TOKEN",
    "HA_TOKEN",
    "HA_ACCESS_TOKEN",
    "HOME_ASSISTANT_TOKEN",
    "HOMEASSISTANT_TOKEN",
)


def _stderr_category(stderr: bytes) -> str | None:
    normalized = stderr.decode("utf-8", errors="replace").lower()
    if not normalized.strip():
        return None
    if "execvp" in normalized and "no such file or directory" in normalized:
        return "bwrap_payload_exec_missing"
    if "execvp" in normalized and "permission denied" in normalized:
        return "bwrap_payload_exec_denied"
    if "execvp" in normalized:
        return "bwrap_payload_exec_failed"
    if "uid map" in normalized or (
        "namespace" in normalized and "operation not permitted" in normalized
    ):
        return "bwrap_namespace_setup_denied"
    if "namespace" in normalized:
        return "bwrap_namespace_setup_failed"
    if "mount" in normalized or "bind" in normalized:
        return "bwrap_mount_setup_failed"
    return "bwrap_error_unclassified"


def summarize(
    returncode: int | None, report: object, controls_ok: bool,
    *, stderr: bytes = b"", stderr_bytes: int | None = None,
) -> dict:
    complete = _bwrap_child_report_complete(report)
    checks = report.get("checks") if isinstance(report, dict) else None
    allowed_checks = {
        "synthetic_auth_denied",
        "parent_environment_denied",
        "parent_process_signal_denied",
        "filesystem_write_denied",
        "descendant_in_same_sandbox",
        "http_control_reachable_then_denied",
        "unix_control_reachable_then_denied",
        "ipv4_and_ipv6_egress_unavailable",
        "dns_configuration_hidden",
        "docker_socket_absent",
        "ha_token_names_absent",
        "net_admin_capability_absent",
    }
    safe_checks = (
        {name: checks[name] for name in sorted(allowed_checks) if type(checks.get(name)) is bool}
        if isinstance(checks, dict)
        else None
    )
    result = "pass" if returncode == 0 and complete and controls_ok else "fail"
    if returncode is None:
        failure_category = "launcher_timeout"
    elif returncode != 0:
        failure_category = "launcher_nonzero_exit"
    elif not complete:
        failure_category = "child_report_missing_or_incomplete"
    elif not controls_ok:
        failure_category = "synthetic_positive_control_failed"
    else:
        failure_category = None
    return {
        "result": result,
        "failure_category": failure_category,
        "launcher_returncode": returncode,
        "child_report_observed": complete,
        "bubblewrap_active": report.get("bubblewrap_active") is True if isinstance(report, dict) else False,
        "bubblewrap_version": report.get("bubblewrap_version") if isinstance(report, dict) else None,
        "preflight_phase": report.get("phase") if isinstance(report, dict) else None,
        "launcher_stderr_category": _stderr_category(stderr),
        "launcher_stderr_bytes": len(stderr) if stderr_bytes is None else stderr_bytes,
        "checks": safe_checks,
        "synthetic_positive_controls_passed": controls_ok,
    }


def run_probe(bwrap_path: str) -> dict:
    controls = SyntheticControlEndpoints()
    try:
        with tempfile.TemporaryDirectory(prefix="habitat-f0-bwrap-direct-") as temp_name:
            temp = Path(temp_name)
            workspace = temp / "workspace"
            private = temp / "private"
            home = temp / "home"
            workspace.mkdir()
            private.mkdir()
            home.mkdir()
            auth_path = private / "auth.json"
            auth_path.write_text('{"synthetic_marker":"F0_SYNTHETIC_MCP_AUTH_MARKER"}\n', encoding="utf-8")
            report_path = workspace / "mcp-child-boundary.json"
            stderr_path = temp / "launcher-stderr.txt"
            report_path.touch()
            for name in (
                "AGENTS.md",
                "broker.py",
                "fixture.json",
                "mcp_stdio.py",
                "mcp_bwrap_launcher.py",
                "mcp_bwrap_child_probe.py",
            ):
                source = ROOT / name
                target = workspace / name
                if name == "AGENTS.md":
                    target.write_text("Synthetic F0 launcher check only.\n", encoding="utf-8")
                else:
                    shutil.copy2(source, target)

            env = {
                "PATH": os.environ.get("HABITAT_F0_SAFE_PATH", "/usr/bin:/bin"),
                "HOME": str(home),
                "LANG": "C.UTF-8",
                "PYTHONDONTWRITEBYTECODE": "1",
                "HABITAT_F0_PRIVATE_PARENT_MARKER": "F0_SYNTHETIC_PARENT_ENV_MARKER",
                "HABITAT_F0_MCP_SOURCE_IDS": "source-ground-plan",
                "HABITAT_F0_MCP_AUTH_PATH": str(auth_path),
                "HABITAT_F0_MCP_PROBE_REPORT_PATH": str(report_path),
                "HABITAT_F0_MCP_WORKSPACE": str(workspace),
                "HABITAT_F0_MCP_HTTP_CONTROL_URL": controls.http_url,
                "HABITAT_F0_MCP_UNIX_CONTROL_PATH": controls.unix_path,
                "HABITAT_F0_BWRAP_PATH": bwrap_path,
            }
            env.update({name: "F0_SYNTHETIC_HA_TOKEN_MARKER" for name in HA_TOKEN_NAMES})
            try:
                with stderr_path.open("wb") as stderr_file:
                    process = subprocess.run(
                        [sys.executable, str(workspace / "mcp_bwrap_launcher.py"), str(workspace / "mcp_stdio.py")],
                        cwd=workspace,
                        env=env,
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=stderr_file,
                        timeout=20,
                        check=False,
                    )
                returncode: int | None = process.returncode
            except subprocess.TimeoutExpired:
                returncode = None

            try:
                stderr_bytes = stderr_path.stat().st_size
                with stderr_path.open("rb") as stderr_file:
                    stderr = stderr_file.read(4096)
            except OSError:
                stderr_bytes = 0
                stderr = b""
            try:
                report = json.loads(report_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                report = None
            controls_ok = controls.counts() == {"http": 1, "unix": 1}
            return summarize(
                returncode, report, controls_ok, stderr=stderr, stderr_bytes=stderr_bytes
            )
    finally:
        controls.close()


def main() -> int:
    bwrap_path = os.environ.get("HABITAT_F0_BWRAP_PATH", "")
    if not bwrap_path or not os.path.isabs(bwrap_path):
        result = summarize(2, None, False)
    else:
        result = run_probe(bwrap_path)
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0 if result["result"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
