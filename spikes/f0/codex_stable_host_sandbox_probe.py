"""Probe stable Codex sandbox startup directly on a Linux host.

This diagnostic runs only ``codex sandbox -- /usr/bin/true`` with a private,
empty Codex home. It retains no command output beyond byte counts and fixed
error categories.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import tempfile
from pathlib import Path
from typing import Any


EXPECTED_VERSION = "codex-cli 0.180.0"
SANDBOX_COMMAND = ("sandbox", "--", "/usr/bin/true")
SAFE_PATH_SUFFIX = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"


def _stderr_summary(stderr: bytes) -> dict[str, Any]:
    text = stderr.decode("utf-8", errors="replace").lower()
    markers: list[str] = []
    if "bubblewrap" in text or "bwrap" in text:
        markers.append("bubblewrap")
    if any(token in text for token in ("namespace", "unshare", "uid map", "userns")):
        markers.append("namespace")
    category = "namespace_setup" if "namespace" in markers else "other_or_unspecified"
    return {
        "stderr_bytes": len(stderr),
        "stderr_category": category,
        "stderr_markers": markers,
    }


def _safe_environment(node_path: str, private: Path) -> dict[str, str]:
    node_dir = str(Path(node_path).resolve().parent)
    home = private / "home"
    codex_home = private / "codex-home"
    xdg_config = private / "xdg-config"
    xdg_cache = private / "xdg-cache"
    temp = private / "tmp"
    for path in (home, codex_home, xdg_config, xdg_cache, temp):
        path.mkdir(mode=0o700)
    return {
        "PATH": f"{node_dir}:{SAFE_PATH_SUFFIX}",
        "HOME": str(home),
        "CODEX_HOME": str(codex_home),
        "XDG_CONFIG_HOME": str(xdg_config),
        "XDG_CACHE_HOME": str(xdg_cache),
        "TMPDIR": str(temp),
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
    }


def _run_bounded(
    command: list[str],
    env: dict[str, str],
    cwd: Path,
    timeout: float,
    expected_stdout: bytes | None = None,
) -> dict[str, Any]:
    try:
        process = subprocess.Popen(
            command,
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
    except OSError as error:
        return {
            "exit_code": None,
            "stdout_bytes": 0,
            "timed_out": False,
            "launch_error_type": type(error).__name__,
            "stdout_matches_expected": False if expected_stdout is not None else None,
            **_stderr_summary(b""),
        }

    timed_out = False
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        stdout, stderr = process.communicate()

    return {
        "exit_code": process.returncode,
        "stdout_bytes": len(stdout),
        "timed_out": timed_out,
        "launch_error_type": None,
        "stdout_matches_expected": (
            stdout.strip() == expected_stdout.strip() if expected_stdout is not None else None
        ),
        **_stderr_summary(stderr),
    }


def run_probe(codex_path: str, node_path: str, temp_root: str | None = None) -> dict[str, Any]:
    codex = Path(codex_path)
    node = Path(node_path)
    if not codex.is_absolute() or not codex.is_file() or not os.access(codex, os.X_OK):
        raise ValueError("codex path must be an absolute executable")
    if not node.is_absolute() or not node.is_file() or not os.access(node, os.X_OK):
        raise ValueError("node path must be an absolute executable")

    with tempfile.TemporaryDirectory(prefix="habitat-f0-codex-host-sandbox-", dir=temp_root) as root:
        private = Path(root)
        env = _safe_environment(str(node), private)
        version_result = _run_bounded(
            [str(codex), "--version"],
            env,
            private,
            timeout=5,
            expected_stdout=EXPECTED_VERSION.encode("utf-8"),
        )
        version_matches = (
            version_result["exit_code"] == 0
            and version_result["stdout_matches_expected"] is True
            and version_result["stderr_bytes"] == 0
        )
        if not version_matches:
            return {
                "schema_version": 1,
                "probe": "stable Codex 0.180.0 direct host sandbox startup",
                "result": "fail",
                "runtime_version_expected": EXPECTED_VERSION,
                "runtime_version_probe_exit_code": version_result["exit_code"],
                "runtime_version_matches_lock": False,
                "command": "codex sandbox -- /usr/bin/true",
                "sandbox_command_started": False,
                "sandbox_exit_code": None,
                "sandbox_stdout_bytes": 0,
                "sandbox_stderr_bytes": 0,
                "sandbox_stderr_category": "not_run",
                "sandbox_stderr_markers": [],
                "sandbox_timed_out": False,
                "sandbox_launch_error_type": None,
                "private_codex_home_used": True,
                "private_auth_file_present": False,
                "authenticated": False,
                "model_catalog_requested": False,
                "turn_started": False,
                "ha_access": False,
                "runner_process_egress_isolated": False,
                "raw_stdout_retained": False,
                "raw_stderr_retained": False,
            }
        sandbox_result = _run_bounded(
            [str(codex), *SANDBOX_COMMAND], env, private, timeout=20
        )
        auth_file_absent = not (Path(env["CODEX_HOME"]) / "auth.json").exists()
        result = "pass" if version_matches and sandbox_result["exit_code"] == 0 and not sandbox_result["timed_out"] else "fail"
        return {
            "schema_version": 1,
            "probe": "stable Codex 0.180.0 direct host sandbox startup",
            "result": result,
            "runtime_version_expected": EXPECTED_VERSION,
            "runtime_version_probe_exit_code": version_result["exit_code"],
            "runtime_version_matches_lock": version_matches,
            "command": "codex sandbox -- /usr/bin/true",
            "sandbox_command_started": True,
            "sandbox_exit_code": sandbox_result["exit_code"],
            "sandbox_stdout_bytes": sandbox_result["stdout_bytes"],
            "sandbox_stderr_bytes": sandbox_result["stderr_bytes"],
            "sandbox_stderr_category": sandbox_result["stderr_category"],
            "sandbox_stderr_markers": sandbox_result["stderr_markers"],
            "sandbox_timed_out": sandbox_result["timed_out"],
            "sandbox_launch_error_type": sandbox_result["launch_error_type"],
            "private_codex_home_used": True,
            "private_auth_file_present": not auth_file_absent,
            "authenticated": False,
            "model_catalog_requested": False,
            "turn_started": False,
            "ha_access": False,
            "runner_process_egress_isolated": False,
            "raw_stdout_retained": False,
            "raw_stderr_retained": False,
        }


def main() -> int:
    package_dir = os.environ.get("HABITAT_F0_CODEX_PACKAGE_DIR", "")
    node_path = os.environ.get("HABITAT_F0_NODE", "")
    temp_root = os.environ.get("RUNNER_TEMP") or None
    codex_path = str(Path(package_dir) / "node_modules/.bin/codex")
    try:
        report = run_probe(codex_path, node_path, temp_root=temp_root)
    except (OSError, ValueError) as error:
        report = {
            "schema_version": 1,
            "probe": "stable Codex 0.180.0 direct host sandbox startup",
            "result": "fail",
            "failure_category": "preflight",
            "failure_type": type(error).__name__,
            "authenticated": False,
            "model_catalog_requested": False,
            "turn_started": False,
            "ha_access": False,
            "runner_process_egress_isolated": False,
            "raw_stdout_retained": False,
            "raw_stderr_retained": False,
        }
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))
    return 0 if report.get("result") == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
