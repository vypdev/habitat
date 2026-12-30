#!/usr/bin/env python3
"""Run stable Codex startup, then a no-model synthetic MCP child probe."""
from __future__ import annotations

import contextlib
import io
import json
import os
import platform
from datetime import datetime, timezone

from codex_stable_runtime_probe import PREFIX, main as startup_probe


def _capture_json(call):
    output = io.StringIO()
    try:
        with contextlib.redirect_stdout(output):
            exit_code = call()
        value = json.loads(output.getvalue())
        if not isinstance(value, dict):
            raise ValueError("probe output was not an object")
        return int(exit_code), value
    except Exception as error:
        return 2, {
            "result": "fail",
            "failure_category": "sanitized_report_unavailable",
            "failure_exception_type": type(error).__name__,
        }


def _startup_summary(report: dict) -> dict:
    return {
        "result": report.get("result"),
        "requested_package": report.get("requested_package"),
        "candidate_package_lock_sha256": report.get("candidate_package_lock_sha256"),
        "cli_version": report.get("cli_version"),
        "node_version": report.get("node_version"),
        "npm_version": report.get("npm_version"),
        "native_package": report.get("native_package"),
        "target": report.get("target"),
        "checks": report.get("checks", {}),
        "metrics": report.get("metrics", {}),
        "stdio_json_message_count": report.get("stdio_json_message_count"),
        "initialize_response_present": report.get("initialize_response_present"),
        "initialize_response_error": report.get("initialize_response_error"),
        "initialize_response_error_code": report.get("initialize_response_error_code"),
        "initialize_response_shape": report.get("initialize_response_shape"),
        "app_server_stdout_bytes": report.get("app_server_stdout_bytes"),
        "app_server_stdout_nonempty_line_count": report.get("app_server_stdout_nonempty_line_count"),
        "app_server_stderr_bytes": report.get("app_server_stderr_bytes"),
        "app_server_stderr_kind": report.get("app_server_stderr_kind"),
        "app_server_stderr_summary": report.get("app_server_stderr_summary"),
        "app_server_exit_code": report.get("app_server_exit_code"),
        "error_stage": report.get("error_stage"),
        "error_kind": report.get("error_kind"),
        "proxy_connect_counts": report.get("proxy_connect_counts", {}),
        "denied_connect_destinations": report.get("denied_connect_destinations", []),
    }


def main() -> int:
    startup_exit, startup_report = _capture_json(startup_probe)
    report = {
        "schema_version": 1,
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "probe": "stable Codex 0.180.0 ARM64 startup and no-model synthetic MCP child probe",
        "target": {"os": platform.system(), "architecture": platform.machine()},
        "runtime_startup": _startup_summary(startup_report),
        "app_server_mcp_child_probe": None,
        "external_requests": {
            "npm_registry_package_retrieval": True,
            "provider_authentication": False,
            "model_selected": False,
            "model_turn_started": False,
            "inference": False,
            "home_assistant": False,
        },
        "result": "fail",
    }
    if startup_exit != 0 or startup_report.get("result") != "pass":
        report["failure_stage"] = "stable_runtime_startup"
        report["failure_category"] = startup_report.get(
            "error_stage", startup_report.get("failure_category", "startup_probe_failed")
        )
        print(json.dumps(report, indent=2, sort_keys=True))
        return 2

    os.environ["HABITAT_F0_CODEX"] = str(PREFIX / "node_modules/.bin/codex")
    os.environ["HABITAT_F0_SAFE_PATH"] = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
    os.environ["HABITAT_F0_MCP_REPORT"] = "/tmp/codex-stable-mcp-report.json"

    from app_server_mcp_landlock_probe import SyntheticControlEndpoints
    from app_server_mcp_probe import main as app_server_mcp_probe

    controls = SyntheticControlEndpoints()
    try:
        mcp_exit, mcp_report = _capture_json(
            lambda: app_server_mcp_probe(
                landlock=True,
                control_endpoints=controls,
                model_name=None,
            )
        )
    finally:
        controls.close()
    report["app_server_mcp_child_probe"] = mcp_report
    report["result"] = (
        "pass" if mcp_exit == 0 and mcp_report.get("result") == "pass" else "fail"
    )
    if report["result"] != "pass":
        report["failure_stage"] = mcp_report.get("failure_stage", "mcp_probe")
        report["failure_category"] = mcp_report.get(
            "failure_category", "app_server_mcp_probe_error"
        )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["result"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
