#!/usr/bin/env python3
"""No-model integration probe for App Server and an isolated HTTP broker."""
from __future__ import annotations

import json
import os
import pathlib
import platform
import secrets
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from urllib.request import Request, urlopen

from app_server_mcp_probe import AppServer
from app_server_remote_mcp_probe import (
    CODEX,
    SERVER_NAME,
    add_private_authorization_header,
    call_tool,
    wait_for_health,
)
MODEL = "gpt-6.3-astra"
EXPECTED_TOOLS = [
    "get_home_model",
    "list_sources",
    "propose_patch",
    "request_clarification",
    "validate_model",
]


def stop_app_server(process: subprocess.Popen[bytes] | None) -> list[str]:
    if process is None or process.poll() is not None:
        return []
    attempts: list[str] = []
    if process.stdin is not None:
        process.stdin.close()
        attempts.append("stdin-eof")
    try:
        process.wait(timeout=2)
        return attempts
    except subprocess.TimeoutExpired:
        pass
    process.terminate()
    attempts.append("SIGTERM")
    try:
        process.wait(timeout=2)
        return attempts
    except subprocess.TimeoutExpired:
        pass
    process.kill()
    attempts.append("SIGKILL")
    process.wait(timeout=2)
    return attempts


def host_post(url: str, payload: dict, host_bearer: str) -> tuple[int, dict | None]:
    request = Request(
        url,
        data=json.dumps(payload, separators=(",", ":")).encode(),
        headers={"Authorization": f"Bearer {host_bearer}", "Content-Type": "application/json"},
    )
    with urlopen(request, timeout=3) as response:
        raw = response.read()
        return response.status, json.loads(raw) if raw else None


def main() -> int:
    if not CODEX.is_file():
        raise SystemExit("official Codex CLI is unavailable in the container")
    mcp_url = os.environ.get("HABITAT_F0_MCP_URL", "")
    token = os.environ.get("HABITAT_F0_MCP_HTTP_BEARER", "")
    host_bearer = os.environ.get("HABITAT_F0_MCP_HOST_BEARER", "")
    if mcp_url != "http://broker:8787" or not token or not host_bearer:
        raise SystemExit("synthetic broker URL and host credentials are required")
    mcp_endpoint = mcp_url.rstrip("/")
    if not mcp_endpoint.endswith("/mcp"):
        mcp_endpoint += "/mcp"
    host_endpoint = mcp_url.rstrip("/")
    session_token = secrets.token_urlsafe(32)

    report: dict = {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "probe": "App Server remote MCP with durable per-session turn grant",
        "target": {"os": platform.system(), "architecture": platform.machine()},
        "model_turn_started": False,
        "authenticated": False,
        "synthetic_data_only": True,
        "agent_enabled": False,
        "checks": {},
        "metrics": {},
        "limitations": [
            "No model inference, OpenAI authentication, HA endpoint, household data, or device operation was used.",
            "The grant is bound to the App Server thread and a synthetic host turn ID; this is no-model transport evidence, not a model-originated turn.",
            "Remote MCP avoids an App Server-launched MCP child, but this run does not qualify every built-in capability or the separate worker identity boundary.",
        ],
    }
    report["checks"]["mcp_endpoint_path_is_explicit"] = mcp_endpoint.endswith("/mcp")
    register_status, _ = host_post(
        f"{host_endpoint}/host/sessions/register", {"session_token": session_token}, host_bearer
    )
    report["checks"]["host_registered_hashed_mcp_session"] = register_status == 204
    app_env = {
        "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        "HOME": "/tmp/f0-bridge-home",
        "CODEX_HOME": "/tmp/f0-bridge-codex-home",
        "TMPDIR": "/tmp/f0-bridge-tmp",
        "LANG": "C.UTF-8",
    }
    for path in (app_env["HOME"], app_env["CODEX_HOME"], app_env["TMPDIR"]):
        pathlib.Path(path).mkdir(parents=True, exist_ok=True)
    report["bridge_uid"] = os.getuid()
    report["broker_uid"] = os.environ.get("HABITAT_F0_BROKER_UID")
    report["broker_network_internal"] = os.environ.get("HABITAT_F0_COMPOSE_NETWORK_INTERNAL") == "true"
    report["broker_host_ports_published"] = os.environ.get("HABITAT_F0_BROKER_HOST_PORTS_PUBLISHED") == "true"
    report["docker_socket_present"] = pathlib.Path("/var/run/docker.sock").exists()
    report["app_server_environment_keys"] = sorted(app_env)
    report["ha_token_names_in_app_server_environment"] = sorted(
        name for name in (
            "SUPERVISOR_TOKEN", "SUPERVISOR_ACCESS_TOKEN", "SUPERVISOR_API_TOKEN",
            "HASSIO_TOKEN", "HASSIO_ACCESS_TOKEN", "HASS_TOKEN", "HA_TOKEN",
            "HA_ACCESS_TOKEN", "HOME_ASSISTANT_TOKEN", "HOMEASSISTANT_TOKEN",
        ) if name in app_env
    )

    with tempfile.TemporaryDirectory(prefix="habitat-f0-compose-bridge-") as temp_name:
        temp = pathlib.Path(temp_name)
        codex_home = pathlib.Path(app_env["CODEX_HOME"])
        app_env["CODEX_HOME"] = str(codex_home)
        add_started = time.perf_counter()
        add = subprocess.run(
            [str(CODEX), "mcp", "add", SERVER_NAME, "--url", mcp_endpoint],
            cwd=temp,
            env=app_env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=15,
            check=False,
        )
        report["metrics"]["codex_mcp_registration_ms"] = round((time.perf_counter() - add_started) * 1000, 3)
        report["checks"]["official_remote_mcp_registration"] = add.returncode == 0
        if add.returncode != 0:
            report["result"] = "fail"
            report["failure_type"] = "mcp_registration_failed"
            print(json.dumps(report, indent=2, sort_keys=True))
            return 1
        report["checks"]["synthetic_header_written_to_private_config"] = add_private_authorization_header(
            codex_home / "config.toml", session_token
        )
        report["checks"]["session_and_host_tokens_absent_from_app_server_environment"] = not (
            {"HABITAT_F0_MCP_HTTP_BEARER", "HABITAT_F0_MCP_HOST_BEARER"} & set(app_env)
        )

        process: subprocess.Popen[bytes] | None = None
        client: AppServer | None = None
        try:
            started = time.perf_counter()
            process = subprocess.Popen(
                [str(CODEX), "app-server", "--stdio", "--disable", "shell_tool", "--log-dir", str(temp / "logs")],
                cwd=temp,
                env=app_env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=0,
            )
            client = AppServer(process)
            client.request("initialize", {
                "clientInfo": {"name": "habitat-f0-compose-http-probe", "version": "0.1.0"},
                "capabilities": {"experimentalApi": True},
            })
            assert process.stdin is not None
            process.stdin.write(b'{"jsonrpc":"2.0","method":"initialized","params":{}}\n')
            process.stdin.flush()
            report["checks"]["private_stdio_initialized"] = True

            wait_for_health("http://broker:8787/healthz", None)
            report["checks"]["broker_health_reachable_over_internal_network"] = True
            thread = client.request("thread/start", {
                "cwd": str(temp),
                "model": MODEL,
                "ephemeral": True,
                "environments": [],
                "baseInstructions": "Synthetic F0 transport diagnostic; no model turn is started.",
            })
            thread_id = (thread.get("thread") or {}).get("id")
            if not isinstance(thread_id, str) or not thread_id:
                raise RuntimeError("App Server omitted ephemeral thread id")
            report["checks"]["ephemeral_thread_created"] = (thread.get("thread") or {}).get("ephemeral") is True
            report["metrics"]["app_server_start_to_thread_ms"] = round((time.perf_counter() - started) * 1000, 3)

            turn_id = "turn-f0-compose-remote-mcp"
            grant_status, grant_response = host_post(f"{host_endpoint}/host/grants", {
                "thread_id": thread_id,
                "turn_id": turn_id,
                "source_ids": ["source-ground-plan"],
                "operations": EXPECTED_TOOLS,
                "ttl_seconds": 180,
            }, host_bearer)
            if grant_status != 200 or not isinstance(grant_response, dict):
                raise RuntimeError("host could not issue the synthetic turn-scoped broker grant")
            grant_id = grant_response.get("grant_id")
            if not isinstance(grant_id, str) or not grant_id:
                raise RuntimeError("host grant response did not contain a grant id")
            bind_status, _ = host_post(f"{host_endpoint}/host/sessions/bind", {
                "session_token": session_token,
                "grant_id": grant_id,
            }, host_bearer)
            report["checks"]["grant_bound_to_actual_thread_and_synthetic_turn"] = bind_status == 204

            status_started = time.perf_counter()
            status = client.request("mcpServerStatus/list", {
                "serverName": SERVER_NAME,
                "threadId": thread_id,
                "detail": "full",
                "limit": 10,
            })
            report["metrics"]["mcp_status_request_ms"] = round((time.perf_counter() - status_started) * 1000, 3)
            entry = next((item for item in status.get("data", []) if item.get("name") == SERVER_NAME), None)
            tool_names = sorted((entry or {}).get("tools", {}).keys())
            report["tool_names"] = tool_names
            report["mcp_runtime_status"] = (entry or {}).get("runtimeStatus")
            report["mcp_tool_count"] = len(tool_names)
            report["mcp_tools_error_present"] = isinstance((entry or {}).get("toolsError"), str)
            report["checks"]["app_server_connected_to_broker"] = isinstance(entry, dict) and entry.get("runtimeStatus") == "connected"
            report["checks"]["exact_architectural_tool_inventory"] = tool_names == EXPECTED_TOOLS

            calls = (
                ("list_sources", {}),
                ("get_home_model", {}),
                ("propose_patch", {
                    "expected_version": 1,
                    "operation_key": "compose-http-synthetic-proposal",
                    "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 6.8}],
                    "evidence_ids": ["source-ground-plan"],
                }),
                ("validate_model", {"expected_version": 2}),
                ("request_clarification", {
                    "question": "Which synthetic wall length should the draft keep?",
                    "choices": ["6.8 m", "7.0 m"],
                    "evidence_ids": ["source-ground-plan"],
                }),
            )
            results: dict[str, dict] = {}
            call_times: dict[str, float] = {}
            for name, arguments in calls:
                call_started = time.perf_counter()
                results[name] = call_tool(client, thread_id, name, arguments)
                call_times[name] = round((time.perf_counter() - call_started) * 1000, 3)
            report["metrics"]["tool_call_round_trip_ms"] = call_times

            sources = results["list_sources"].get("sources", [])
            report["checks"]["synthetic_source_scope"] = [item.get("id") for item in sources] == ["source-ground-plan"]
            model = results["get_home_model"]
            forbidden = {"homeassistant", "entities", "states", "bindings", "profiles", "credentials"}
            report["checks"]["ha_free_model_dto"] = (
                model.get("version") == 1 and not (forbidden & set(model.get("model", {})))
            )
            proposal = results["propose_patch"]
            report["checks"]["typed_draft_proposal"] = (
                proposal.get("requires_human_review") is True
                and proposal.get("published") is False
                and proposal.get("draft_version") == 2
            )
            report["checks"]["validation"] = results["validate_model"].get("valid") is True
            report["checks"]["typed_clarification"] = (
                results["request_clarification"].get("status") == "awaiting_human_input"
            )
            out_of_scope = client.request("mcpServer/tool/call", {
                "server": SERVER_NAME,
                "threadId": thread_id,
                "tool": "request_clarification",
                "arguments": {
                    "question": "Outside grant?",
                    "choices": ["A", "B"],
                    "evidence_ids": ["source-upper-plan"],
                },
            })
            report["checks"]["out_of_scope_evidence_denied"] = (
                out_of_scope.get("isError") is True
                and out_of_scope.get("structuredContent", {}).get("error") == "source_scope_denied"
            )
            revoke_status, _ = host_post(f"{host_endpoint}/host/revoke", {"grant_id": grant_id}, host_bearer)
            report["checks"]["per_turn_grant_revoked_by_host"] = revoke_status == 204
            after_revoke = client.request("mcpServer/tool/call", {
                "server": SERVER_NAME,
                "threadId": thread_id,
                "tool": "list_sources",
                "arguments": {},
            })
            report["checks"]["revoked_session_cannot_read_sources"] = (
                after_revoke.get("isError") is True
                and after_revoke.get("structuredContent", {}).get("error") == "grant_denied"
            )
            report["checks"]["publish_tool_absent"] = "publish" not in tool_names
            report["metrics"]["app_server_rss_kb_after_calls"] = None
            try:
                for line in pathlib.Path(f"/proc/{process.pid}/status").read_text().splitlines():
                    if line.startswith("VmRSS:"):
                        report["metrics"]["app_server_rss_kb_after_calls"] = int(line.split()[1])
                        break
            except (OSError, ValueError, IndexError):
                pass
        except Exception as exc:
            report["failure_type"] = type(exc).__name__
        finally:
            report["app_server_shutdown_attempts"] = stop_app_server(process)
            if process is not None:
                report["app_server_exit_code"] = process.returncode
            report["app_server_clean_shutdown"] = process is None or process.returncode == 0

    required = [
        "mcp_endpoint_path_is_explicit",
        "host_registered_hashed_mcp_session",
        "official_remote_mcp_registration",
        "synthetic_header_written_to_private_config",
        "session_and_host_tokens_absent_from_app_server_environment",
        "private_stdio_initialized",
        "broker_health_reachable_over_internal_network",
        "ephemeral_thread_created",
        "app_server_connected_to_broker",
        "exact_architectural_tool_inventory",
        "synthetic_source_scope",
        "ha_free_model_dto",
        "typed_draft_proposal",
        "validation",
        "typed_clarification",
        "out_of_scope_evidence_denied",
        "grant_bound_to_actual_thread_and_synthetic_turn",
        "per_turn_grant_revoked_by_host",
        "revoked_session_cannot_read_sources",
        "publish_tool_absent",
    ]
    report["checks"]["bridge_uid_is_1000"] = report["bridge_uid"] == 1000
    report["checks"]["broker_uid_is_1001"] = report["broker_uid"] == "1001"
    report["checks"]["broker_network_is_internal"] = report["broker_network_internal"] is True
    report["checks"]["broker_has_no_published_host_port"] = report["broker_host_ports_published"] is False
    report["checks"]["docker_socket_absent"] = report["docker_socket_present"] is False
    report["checks"]["ha_token_names_absent"] = not report["ha_token_names_in_app_server_environment"]
    required.extend([
        "bridge_uid_is_1000", "broker_uid_is_1001", "broker_network_is_internal",
        "broker_has_no_published_host_port", "docker_socket_absent", "ha_token_names_absent",
    ])
    report["functional_result"] = (
        "pass" if all(report["checks"].get(name) is True for name in required) else "fail"
    )
    report["checks"]["app_server_exited_cleanly"] = report.get("app_server_exit_code") == 0
    report["result"] = (
        "pass" if report["functional_result"] == "pass" and report["checks"]["app_server_exited_cleanly"]
        else "fail"
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["result"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
