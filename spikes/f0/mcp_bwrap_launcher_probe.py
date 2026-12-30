#!/usr/bin/env python3
"""Exercise the test-only Bubblewrap launcher without starting App Server."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from app_server_mcp_landlock_probe import SyntheticControlEndpoints
from app_server_mcp_probe import _bwrap_child_report_complete
from mcp_bwrap_launcher import build_command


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
EARLY_VALIDATION_CATEGORIES = {
    "command_argument_count_invalid",
    "bubblewrap_path_invalid",
    "workspace_invalid",
    "synthetic_target_outside_workspace",
    "result_path_out_of_scope",
    "result_file_invalid",
    "synthetic_target_missing",
    "synthetic_auth_missing",
    "synthetic_auth_out_of_scope",
    "http_control_invalid",
    "unix_control_invalid",
    "bubblewrap_version_unavailable",
    "bubblewrap_version_failed",
    "bubblewrap_version_unexpected",
}
CHILD_FAILURE_CATEGORIES = {
    "child_checks_exception",
    "descendant_probe_exception",
    "mcp_stdio_exec_exception",
    "child_probe_failed",
}
SAFE_EXCEPTION_TYPES = {
    "FileNotFoundError", "KeyError", "OSError", "PermissionError",
    "RuntimeError", "SubprocessError", "TimeoutExpired", "ValueError", "OtherError",
}


def _stderr_category(stderr: bytes) -> str | None:
    normalized = stderr.decode("utf-8", errors="replace").lower()
    if not normalized.strip():
        return None
    if "error while loading shared libraries" in normalized:
        return "bwrap_payload_shared_library_missing"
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


def _selected_python_library_dir(executable: str) -> str | None:
    prefix = Path(executable).resolve().parent.parent
    library_dir = prefix / "lib"
    return str(library_dir) if library_dir.is_dir() else None


def _run_bwrap_stage(
    *, name: str, command: list[str], env: dict[str, str], stderr_path: Path,
) -> dict:
    try:
        with stderr_path.open("wb") as stderr_file:
            process = subprocess.run(
                command,
                cwd="/",
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=stderr_file,
                timeout=8,
                check=False,
            )
        returncode: int | None = process.returncode
    except subprocess.TimeoutExpired:
        returncode = None
    except OSError:
        returncode = 127
    try:
        stderr_bytes = stderr_path.stat().st_size
        with stderr_path.open("rb") as stderr_file:
            stderr = stderr_file.read(4096)
    except OSError:
        stderr_bytes = 0
        stderr = b""
    return {
        "stage": name,
        "result": "pass" if returncode == 0 else "fail",
        "returncode": returncode,
        "stderr_category": _stderr_category(stderr),
        "stderr_bytes": stderr_bytes,
    }


def _diagnostic_stages(
    *, bwrap_path: str, workspace: Path, report_path: Path, temp: Path,
    controls: SyntheticControlEndpoints, bwrap_version: str,
) -> list[dict]:
    base = [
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
    python_prefix = Path(sys.executable).resolve().parent.parent
    for source in ("/lib", "/lib64"):
        if Path(source).exists():
            base.extend(["--ro-bind", source, source])
    if str(python_prefix) != "/usr" and python_prefix.exists():
        base.extend(["--ro-bind", str(python_prefix), str(python_prefix)])
        python_library_dir = _selected_python_library_dir(sys.executable)
        if python_library_dir is not None:
            base.extend(["--setenv", "LD_LIBRARY_PATH", python_library_dir])
    setup = [
        "--proc", "/proc",
        "--dev", "/dev",
        "--dir", "/run",
        "--dir", "/var",
        "--ro-bind", str(workspace), "/workspace",
        "--bind", str(report_path), "/workspace/mcp-child-boundary.json",
        "--tmpfs", "/tmp",
        "--chdir", "/workspace",
        "--setenv", "PATH", "/usr/bin:/bin",
        "--setenv", "HOME", "/tmp",
        "--setenv", "LANG", "C.UTF-8",
        "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
    ]
    minimal = [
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
    for source in ("/lib", "/lib64"):
        if Path(source).exists():
            minimal.extend(["--ro-bind", source, source])
    minimal.extend([
        "--proc", "/proc",
        "--dev", "/dev",
        "--tmpfs", "/tmp",
        "--", "/usr/bin/true",
    ])
    environment = {
        "PATH": os.environ.get("HABITAT_F0_SAFE_PATH", "/usr/bin:/bin"),
        "LANG": "C.UTF-8",
    }
    commands = [
        ("minimal_namespace", minimal),
        ("workspace_mounts", base + setup + ["--", "/usr/bin/true"]),
        ("python_payload_exec", base + setup + ["--", sys.executable, "-c", "pass"]),
    ]
    stages = [
        _run_bwrap_stage(
            name=name,
            command=command,
            env=environment,
            stderr_path=temp / f"bwrap-stage-{index}.stderr",
        )
        for index, (name, command) in enumerate(commands, start=1)
    ]
    if re.fullmatch(r"bubblewrap [0-9A-Za-z.+~-]{1,48}", bwrap_version):
        parent_ns = {name: os.stat(f"/proc/self/ns/{name}").st_ino for name in ("mnt", "pid", "net", "ipc")}
        full_command = build_command(
            bwrap_path=bwrap_path,
            python_executable="/usr/bin/true",
            python_prefix="/usr",
            workspace=str(workspace),
            report_path=str(report_path),
            auth_path=str(temp / "private" / "auth.json"),
            http_url=controls.http_url,
            unix_path=controls.unix_path,
            parent_pid=os.getpid(),
            parent_ns=parent_ns,
            source_ids="source-ground-plan",
            bwrap_version=bwrap_version,
            parent_controls={name: True for name in ("auth", "environment", "process", "http", "unix")},
        )
        stages.append(_run_bwrap_stage(
            name="full_launch_config_exec",
            command=full_command,
            env=environment,
            stderr_path=temp / "bwrap-stage-full-launch-config.stderr",
        ))
    return stages


def summarize(
    returncode: int | None, report: object, controls_ok: bool,
    *, stderr: bytes = b"", stderr_bytes: int | None = None,
    diagnostic_stages: list[dict] | None = None,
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
        "ipv4_no_external_default_route",
        "ipv6_no_external_default_route",
        "only_loopback_interface",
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
    safe_stages = None
    if diagnostic_stages is not None:
        allowed_stages = {
            "minimal_namespace", "workspace_mounts", "python_payload_exec", "full_launch_config_exec",
        }
        allowed_stderr_categories = {
            "bwrap_payload_exec_missing",
            "bwrap_payload_exec_denied",
            "bwrap_payload_exec_failed",
            "bwrap_payload_shared_library_missing",
            "bwrap_namespace_setup_denied",
            "bwrap_namespace_setup_failed",
            "bwrap_mount_setup_failed",
            "bwrap_error_unclassified",
        }
        safe_stages = [
            {
                "stage": stage["stage"],
                "result": stage["result"],
                "returncode": stage["returncode"],
                "stderr_category": (
                    stage["stderr_category"]
                    if stage["stderr_category"] in allowed_stderr_categories
                    else None
                ),
                "stderr_bytes": stage["stderr_bytes"],
            }
            for stage in diagnostic_stages
            if isinstance(stage, dict)
            and stage.get("stage") in allowed_stages
            and stage.get("result") in {"pass", "fail"}
            and (stage.get("returncode") is None or type(stage.get("returncode")) is int)
            and (stage.get("stderr_category") is None or isinstance(stage.get("stderr_category"), str))
            and type(stage.get("stderr_bytes")) is int
            and stage.get("stderr_bytes", -1) >= 0
        ]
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
        "launcher_validation_failure_category": (
            report.get("failure_category")
            if isinstance(report, dict)
            and report.get("phase") == "input_validation"
            and isinstance(report.get("failure_category"), str)
            and report.get("failure_category") in EARLY_VALIDATION_CATEGORIES
            else None
        ),
        "reported_phase": (
            report.get("phase")
            if isinstance(report, dict)
            and isinstance(report.get("phase"), str)
            and report.get("phase") in {
                "input_validation", "bwrap_starting", "child_started", "child_checks_failed",
                "descendant_probe_failed", "mcp_stdio_starting", "mcp_stdio_exec_failed",
            }
            else None
        ),
        "child_failure_category": (
            report.get("failure_category")
            if isinstance(report, dict)
            and isinstance(report.get("failure_category"), str)
            and report.get("failure_category") in CHILD_FAILURE_CATEGORIES
            else None
        ),
        "child_failure_exception_type": (
            report.get("failure_exception_type")
            if isinstance(report, dict)
            and isinstance(report.get("failure_exception_type"), str)
            and report.get("failure_exception_type") in SAFE_EXCEPTION_TYPES
            else None
        ),
        "child_failure_check": (
            report.get("diagnostic_check")
            if isinstance(report, dict)
            and report.get("diagnostic_check") in {
                "descendant_startup", "namespace_snapshot", "synthetic_auth_denied",
                "parent_environment_denied", "parent_process_signal_denied",
                "filesystem_write_denied", "http_control_reachable_then_denied",
                "unix_control_reachable_then_denied", "ipv4_no_external_default_route",
                "ipv6_no_external_default_route", "only_loopback_interface",
                "ipv4_and_ipv6_egress_unavailable", "dns_configuration_hidden",
                "docker_socket_absent", "ha_token_names_absent", "net_admin_capability_absent",
            }
            else None
        ),
        "checks": safe_checks,
        "synthetic_positive_controls_passed": controls_ok,
        "diagnostic_stages": safe_stages,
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
                "HABITAT_F0_MCP_BWRAP_PATH": bwrap_path,
                "HABITAT_F0_BWRAP_PATH": bwrap_path,
            }
            python_library_dir = _selected_python_library_dir(sys.executable)
            if python_library_dir is not None:
                env["LD_LIBRARY_PATH"] = python_library_dir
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
                        timeout=65,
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
            preliminary = summarize(
                returncode, report, controls_ok, stderr=stderr, stderr_bytes=stderr_bytes
            )
            diagnostic_stages = None
            if preliminary["result"] != "pass":
                diagnostic_stages = _diagnostic_stages(
                    bwrap_path=bwrap_path,
                    workspace=workspace,
                    report_path=report_path,
                    temp=temp,
                    controls=controls,
                    bwrap_version=(
                        report.get("bubblewrap_version", "")
                        if isinstance(report, dict)
                        else ""
                    ),
                )
            return summarize(
                returncode,
                report,
                controls_ok,
                stderr=stderr,
                stderr_bytes=stderr_bytes,
                diagnostic_stages=diagnostic_stages,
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
