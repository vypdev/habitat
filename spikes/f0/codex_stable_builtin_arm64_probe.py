#!/usr/bin/env python3
"""Run stable 0.180.0's built-in child probe on native ARM64 Compose."""
from __future__ import annotations

import contextlib
import io
import json
import os
import platform
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from codex_stable_runtime_probe import PREFIX, main as startup_probe


def _capture_json(call, argv: list[str] | None = None) -> tuple[int, dict]:
    previous_argv = sys.argv
    output = io.StringIO()
    try:
        if argv is not None:
            sys.argv = argv
        with contextlib.redirect_stdout(output):
            exit_code = int(call())
        value = json.loads(output.getvalue())
        if isinstance(value, dict):
            return exit_code, value
    except Exception as error:
        return 2, {
            "result": "fail",
            "failure_category": "sanitized_report_unavailable",
            "failure_exception_type": type(error).__name__,
        }
    finally:
        sys.argv = previous_argv
    return 2, {
        "result": "fail",
        "failure_category": "sanitized_report_unavailable",
        "failure_exception_type": "InvalidReport",
    }


def _startup_summary(report: dict) -> dict:
    return {
        "result": report.get("result"),
        "candidate_package_lock_sha256": report.get("candidate_package_lock_sha256"),
        "cli_version": report.get("cli_version"),
        "node_version": report.get("node_version"),
        "checks": report.get("checks", {}),
        "metrics": report.get("metrics", {}),
        "proxy_connect_counts": report.get("proxy_connect_counts", {}),
        "denied_connect_destinations": report.get("denied_connect_destinations", []),
    }


def main() -> int:
    report = {
        "schema_version": 1,
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "probe": "stable Codex 0.180.0 ARM64 built-in child and MCP boundary diagnostic",
        "target": {"os": platform.system(), "architecture": platform.machine()},
        "provider_authentication": False,
        "model_catalog_requested": False,
        "inference": False,
        "home_assistant_access": False,
        "household_data_used": False,
        "result": "fail",
    }
    startup_exit, startup_report = _capture_json(startup_probe)
    report["runtime_startup"] = _startup_summary(startup_report)
    if startup_exit != 0 or startup_report.get("result") != "pass":
        report["failure_stage"] = "stable_runtime_startup"
        report["failure_category"] = startup_report.get(
            "error_stage", startup_report.get("failure_category", "startup_probe_failed")
        )
        print(json.dumps(report, indent=2, sort_keys=True))
        return 2

    bwrap = shutil.which("bwrap")
    node = shutil.which("node")
    if not bwrap or not node or not Path(bwrap).is_absolute() or not Path(node).is_absolute():
        report["failure_stage"] = "probe_prerequisite"
        report["failure_category"] = "pinned_runtime_or_bubblewrap_missing"
        print(json.dumps(report, indent=2, sort_keys=True))
        return 2

    runner_temp = Path("/tmp/f0-runner-temp")
    runner_temp.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.environ.update({
        "HABITAT_F0_BWRAP_PATH": bwrap,
        "HABITAT_F0_CODEX_PACKAGE_DIR": str(PREFIX),
        "HABITAT_F0_NODE": node,
        "RUNNER_TEMP": str(runner_temp),
    })
    from app_server_bwrap_startup_probe import main as built_in_probe

    probe_exit, probe_report = _capture_json(
        built_in_probe,
        ["app_server_bwrap_startup_probe.py", "--direct-host-builtin-child"],
    )
    report["direct_builtin_child"] = probe_report
    report["result"] = (
        "pass" if probe_exit == 0 and probe_report.get("result") == "pass" else "fail"
    )
    if report["result"] != "pass":
        report["failure_stage"] = "direct_builtin_child"
        report["failure_category"] = probe_report.get(
            "failure_category", probe_report.get("failure_exception_type", "builtin_probe_failed")
        )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["result"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
