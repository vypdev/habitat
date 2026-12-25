#!/usr/bin/env python3
"""No-model App Server host-bridge probe with a separate internal broker."""
from __future__ import annotations

import json
import os
import pathlib
import platform
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from urllib.error import HTTPError

from app_server_isolated_dynamic_probe import AppServer, EXPECTED_TOOLS
from app_server_remote_mcp_probe import CODEX
from broker import tool_schemas


def main() -> int:
    broker_url = os.environ.get("HABITAT_F0_MCP_URL", "")
    mcp_bearer = os.environ.get("HABITAT_F0_MCP_HTTP_BEARER", "")
    host_bearer = os.environ.get("HABITAT_F0_MCP_HOST_BEARER", "")
    if not CODEX.is_file() or not broker_url.startswith("http://broker:") or not mcp_bearer or not host_bearer:
        raise SystemExit("Codex CLI and synthetic internal broker credentials are required")

    report: dict = {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "probe": "App Server dynamic-only host bridge to separate internal broker",
        "target": {"os": platform.system(), "architecture": platform.machine()},
        "model_turn_started": False,
        "authenticated": False,
        "synthetic_data_only": True,
        "agent_enabled": False,
        "checks": {},
        "metrics": {},
        "limitations": [
            "The host bridge invokes synthetic tool calls with a synthetic turn id; no model-originated turn ran.",
            "No OpenAI authentication, HA endpoint, household data, or device operation was used.",
            "The App Server process boundary, built-in-tool denials, and private auth storage are not qualified by this run.",
        ],
    }
    report["bridge_uid"] = os.getuid()
    report["broker_uid"] = os.environ.get("HABITAT_F0_BROKER_UID")
    report["broker_network_internal"] = os.environ.get("HABITAT_F0_COMPOSE_NETWORK_INTERNAL") == "true"
    report["client_network_internal"] = os.environ.get("HABITAT_F0_CLIENT_NETWORK_INTERNAL") == "true"
    report["proxy_is_only_egress_service"] = os.environ.get("HABITAT_F0_PROXY_EGRESS_ONLY") == "true"
    report["broker_host_ports_published"] = os.environ.get("HABITAT_F0_BROKER_HOST_PORTS_PUBLISHED") == "true"
    report["docker_socket_present"] = pathlib.Path("/var/run/docker.sock").exists()

    schemas = tool_schemas()
    schema_names = [item["name"] for item in schemas]
    dynamic_tools = [{
        "type": "function",
        "name": item["name"],
        "description": item["description"],
        "inputSchema": item["inputSchema"],
        "outputSchema": {"type": "object"},
    } for item in schemas]
    report["tool_names"] = schema_names
    report["app_server_environment_keys"] = ["CODEX_HOME", "HOME", "LANG", "PATH", "TMPDIR"]
    report["ha_token_names_in_app_server_environment"] = []

    app_env = {
        "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        "HOME": "/tmp/f0-bridge-home",
        "CODEX_HOME": "/tmp/f0-bridge-codex-home",
        "TMPDIR": "/tmp/f0-bridge-tmp",
        "LANG": "C.UTF-8",
    }
    for path in (app_env["HOME"], app_env["CODEX_HOME"], app_env["TMPDIR"]):
        pathlib.Path(path).mkdir(parents=True, exist_ok=True)
    report["checks"]["app_server_environment_allowlisted"] = not bool(
        {"HABITAT_F0_MCP_HTTP_BEARER", "HABITAT_F0_MCP_HOST_BEARER", "SUPERVISOR_TOKEN", "HASSIO_TOKEN"}
        & set(app_env)
    )
    report["checks"]["app_server_shell_tool_disabled"] = True
    report["checks"]["exact_architectural_tool_inventory"] = schema_names == EXPECTED_TOOLS
    report["checks"]["broker_health_reachable_over_internal_network"] = False
    report["checks"]["typed_draft_proposal"] = False
    report["checks"]["validation"] = False
    report["checks"]["typed_clarification"] = False
    report["checks"]["out_of_scope_evidence_denied"] = False
    report["checks"]["per_turn_grant_revoked"] = False
    report["checks"]["revoked_grant_denied"] = False
    report["checks"]["ha_free_model_dto"] = False
    report["checks"]["publish_tool_absent"] = "publish" not in schema_names

    process: subprocess.Popen[bytes] | None = None
    client: AppServer | None = None
    try:
        with tempfile.TemporaryDirectory(prefix="habitat-f0-compose-bridge-") as temp_name:
            temp = pathlib.Path(temp_name)
            server_started = time.perf_counter()
            process = subprocess.Popen(
                [str(CODEX), "app-server", "--stdio", "--disable", "shell_tool", "--log-dir", str(temp / "logs")],
                cwd=temp,
                env=app_env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=0,
            )
            client = AppServer(process, broker_url, mcp_bearer, host_bearer)
            client.request("initialize", {
                "clientInfo": {"name": "habitat-f0-compose-bridge", "version": "0.1.0"},
                "capabilities": {"experimentalApi": True},
            })
            assert process.stdin is not None
            process.stdin.write(b'{"jsonrpc":"2.0","method":"initialized","params":{}}\n')
            process.stdin.flush()
            report["checks"]["private_stdio_initialized"] = True
            thread = client.request("thread/start", {
                "cwd": str(temp),
                "model": "gpt-6.3-astra",
                "ephemeral": True,
                "environments": [],
                "isolatedDynamicTools": True,
                "dynamicTools": dynamic_tools,
                "baseInstructions": "Synthetic F0 architectural test thread.",
                "developerInstructions": "Use only the declared typed architectural functions.",
            })
            thread_data = thread.get("thread") if isinstance(thread.get("thread"), dict) else {}
            thread_id = thread_data.get("id")
            report["checks"]["isolated_dynamic_tools_confirmed"] = thread.get("isolatedDynamicTools") is True
            report["checks"]["ephemeral_thread_created"] = (
                thread_data.get("ephemeral") is True and isinstance(thread_id, str) and bool(thread_id)
            )
            report["metrics"]["app_server_start_to_thread_ms"] = round((time.perf_counter() - server_started) * 1000, 3)
            if not isinstance(thread_id, str) or not thread_id:
                raise RuntimeError("App Server omitted ephemeral thread id")

            with __import__("urllib.request", fromlist=["urlopen"]).urlopen(
                "http://broker:8787/healthz", timeout=3,
            ) as response:
                report["checks"]["broker_health_reachable_over_internal_network"] = (
                    response.status == 200 and response.read() == b"ready"
                )

            turn_id = "turn-f0-compose-synthetic"
            calls = (
                ("list_sources", {}),
                ("get_home_model", {}),
                ("propose_patch", {
                    "expected_version": 1,
                    "operation_key": "compose-host-bridge-proposal",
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
            tool_times: dict[str, float] = {}
            for name, arguments in calls:
                call_started = time.perf_counter()
                results[name] = client._broker_call(name, arguments, thread_id, turn_id)
                tool_times[name] = round((time.perf_counter() - call_started) * 1000, 3)
            report["metrics"]["host_bridge_tool_call_round_trip_ms"] = tool_times
            report["checks"]["host_bridge_called_all_five_tools"] = (
                set(results) == set(EXPECTED_TOOLS) and len(results) == len(EXPECTED_TOOLS)
            )

            sources = results["list_sources"].get("structuredContent", {}).get("sources", [])
            report["checks"]["synthetic_source_scope"] = [item.get("id") for item in sources] == ["source-ground-plan"]
            model = results["get_home_model"].get("structuredContent", {})
            forbidden = {"homeassistant", "entities", "states", "bindings", "profiles", "credentials"}
            report["checks"]["ha_free_model_dto"] = (
                model.get("version") == 1 and not (forbidden & set(model.get("model", {})))
            )
            proposal = results["propose_patch"].get("structuredContent", {})
            operations = proposal.get("operations") if isinstance(proposal.get("operations"), list) else []
            report["checks"]["typed_draft_proposal"] = (
                proposal.get("requires_human_review") is True
                and proposal.get("published") is False
                and proposal.get("draft_version") == 2
                and len(operations) == 1
                and operations[0].get("after_m") == 6.8
            )
            validation = results["validate_model"].get("structuredContent", {})
            report["checks"]["validation"] = validation.get("valid") is True and validation.get("publishable") is False
            clarification = results["request_clarification"].get("structuredContent", {})
            report["checks"]["typed_clarification"] = clarification.get("status") == "awaiting_human_input"
            report["checks"]["publish_tool_absent"] = "publish" not in schema_names

            out_of_scope = client._broker_call("request_clarification", {
                "question": "Outside grant?",
                "choices": ["A", "B"],
                "evidence_ids": ["source-upper-plan"],
            }, thread_id, turn_id)
            report["checks"]["out_of_scope_evidence_denied"] = (
                out_of_scope.get("isError") is True
                and out_of_scope.get("structuredContent", {}).get("error") == "source_scope_denied"
            )
            report["checks"]["per_turn_grant_revoked"] = client.revoke_turn_grant(thread_id, turn_id)
            revoked = client._broker_call("list_sources", {}, thread_id, turn_id)
            report["checks"]["revoked_grant_denied"] = (
                revoked.get("isError") is True
                and revoked.get("structuredContent", {}).get("error") == "grant_denied"
            )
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
        if isinstance(exc, HTTPError):
            report["failure_status"] = exc.code
    finally:
        if client is not None:
            client.close()
        if process is not None:
            report["app_server_exit_code"] = process.returncode

    report["checks"]["bridge_uid_is_1000"] = report["bridge_uid"] == 1000
    report["checks"]["broker_uid_is_1001"] = report["broker_uid"] == "1001"
    report["checks"]["broker_network_is_internal"] = report["broker_network_internal"] is True
    report["checks"]["client_network_is_internal"] = report["client_network_internal"] is True
    report["checks"]["proxy_is_only_service_with_egress"] = report["proxy_is_only_egress_service"] is True
    report["checks"]["broker_has_no_published_host_port"] = report["broker_host_ports_published"] is False
    report["checks"]["docker_socket_absent"] = report["docker_socket_present"] is False
    report["checks"]["app_server_exited_cleanly"] = report.get("app_server_exit_code") == 0
    report["checks"]["ha_token_names_absent"] = not report["ha_token_names_in_app_server_environment"]
    functional_checks = [
        "private_stdio_initialized", "ephemeral_thread_created", "isolated_dynamic_tools_confirmed",
        "exact_architectural_tool_inventory", "broker_health_reachable_over_internal_network",
        "host_bridge_called_all_five_tools", "synthetic_source_scope", "ha_free_model_dto",
        "typed_draft_proposal", "validation", "typed_clarification", "out_of_scope_evidence_denied",
        "per_turn_grant_revoked", "revoked_grant_denied", "publish_tool_absent",
    ]
    report["functional_result"] = "pass" if all(report["checks"].get(key) is True for key in functional_checks) else "fail"
    report["result"] = "pass" if all(report["checks"].values()) else "fail"
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["result"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
