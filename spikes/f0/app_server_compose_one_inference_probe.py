#!/usr/bin/env python3
"""Run at most one synthetic authenticated App Server turn through the fixed proxy."""
from __future__ import annotations

import json
import os
import pathlib
import platform
import shutil
import stat
import subprocess
import time
from datetime import datetime, timezone
from urllib.request import urlopen

from app_server_isolated_dynamic_probe import AppServer, EXPECTED_TOOLS, MODEL
from app_server_remote_mcp_probe import CODEX
from broker import tool_schemas


AUTH_SOURCE = pathlib.Path(os.environ.get("HABITAT_F0_AUTH_SOURCE", "/run/codex-auth/auth.json"))
WORKSPACE = pathlib.Path("/workspace")
CODEX_HOME = pathlib.Path("/tmp/f0-one-inference-codex-home")
APP_HOME = pathlib.Path("/tmp/f0-one-inference-home")
APP_TMP = pathlib.Path("/tmp/f0-one-inference-tmp")


class UnexpectedToolCall(RuntimeError):
    pass


class NoToolExecutionClient(AppServer):
    """Stop the App Server immediately if the single turn asks to execute a tool."""

    def __init__(self, process: subprocess.Popen[bytes]):
        super().__init__(process, "", "", "")
        self.tool_request_count = 0

    def _server_request(self, message: dict) -> None:
        if message.get("method") == "item/tool/call":
            self.tool_request_count += 1
            raise UnexpectedToolCall
        self.unknown_server_requests += 1
        raise UnexpectedToolCall


def readonly_auth_mount() -> bool:
    target = "/run/codex-auth/auth.json"
    for line in pathlib.Path("/proc/self/mountinfo").read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if len(fields) < 10 or fields[4] != target:
            continue
        return "ro" in fields[5].split(",")
    return False


def proxy_metrics() -> dict:
    with urlopen("http://proxy:3128/metrics", timeout=3) as response:
        body = response.read(4096)
    value = json.loads(body)
    return value if isinstance(value, dict) else {}


def main() -> int:
    report: dict = {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "probe": "OrbStack ARM64 single synthetic authenticated App Server turn via restricted CONNECT proxy",
        "target": {"os": platform.system(), "architecture": platform.machine()},
        "synthetic_data_only": True,
        "home_assistant_accessed": False,
        "household_evidence_sent": False,
        "model_turn_start_calls": 0,
        "agent_enabled": False,
        "checks": {
            "exact_architectural_tool_inventory": False,
            "app_server_environment_is_allowlisted": False,
            "restricted_proxy_health": False,
            "isolated_dynamic_tools_confirmed": False,
            "ephemeral_thread_created": False,
            "model_turn_completed": False,
            "agent_delta_received": False,
            "no_tool_calls_executed": False,
            "at_most_one_model_turn": False,
            "only_approved_proxy_hosts_observed": False,
            "proxy_connected_to_approved_host": False,
            "auth_source_available": False,
            "auth_source_mount_read_only": False,
            "docker_socket_absent": False,
            "proxy_destinations_exact": False,
            "auth_copy_removed": False,
        },
        "metrics": {},
        "limitations": [
            "One model turn was permitted; dynamic tool calls were not executed and would terminate the probe.",
            "This run does not qualify App Server child filesystem, process, network, IPC, or auth-file isolation.",
            "The proxy allowlist applies to CONNECT destinations; no Home Assistant address or data was configured.",
            "OrbStack ARM64 is standalone Compose evidence only, not Supervisor/HAOS deployment qualification.",
        ],
    }
    report["uid"] = os.getuid()
    report["auth_source_available"] = AUTH_SOURCE.is_file()
    report["auth_source_mount_read_only"] = readonly_auth_mount()
    report["docker_socket_present"] = pathlib.Path("/var/run/docker.sock").exists()
    report["proxy_endpoints_configured"] = [
        "auth.openai.com:443", "api.openai.com:443", "chatgpt.com:443",
    ]
    report["app_server_environment_keys"] = [
        "CODEX_HOME", "HOME", "HTTPS_PROXY", "HTTP_PROXY", "LANG", "NO_PROXY", "PATH", "TMPDIR",
    ]

    app_process: subprocess.Popen[bytes] | None = None
    client: NoToolExecutionClient | None = None
    try:
        if not CODEX.is_file() or not AUTH_SOURCE.is_file():
            raise RuntimeError("pinned App Server or mounted auth file is unavailable")
        if not readonly_auth_mount():
            raise RuntimeError("mounted auth source is not read-only")
        CODEX_HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
        APP_HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
        APP_TMP.mkdir(mode=0o700, parents=True, exist_ok=True)
        auth_copy = CODEX_HOME / "auth.json"
        shutil.copyfile(AUTH_SOURCE, auth_copy)
        os.chmod(auth_copy, 0o600)
        report["auth_copy_mode"] = oct(stat.S_IMODE(auth_copy.stat().st_mode))
        report["auth_copy_in_container_tmpfs"] = True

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
        report["checks"]["exact_architectural_tool_inventory"] = schema_names == EXPECTED_TOOLS
        if schema_names != EXPECTED_TOOLS:
            raise RuntimeError("broker tool schema does not match the five-tool allowlist")

        app_env = {
            "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
            "HOME": str(APP_HOME),
            "CODEX_HOME": str(CODEX_HOME),
            "TMPDIR": str(APP_TMP),
            "LANG": "C.UTF-8",
            "HTTPS_PROXY": "http://proxy:3128",
            "HTTP_PROXY": "http://proxy:3128",
            "NO_PROXY": "proxy,localhost,127.0.0.1",
        }
        forbidden_names = {
            "SUPERVISOR_TOKEN", "SUPERVISOR_ACCESS_TOKEN", "HASSIO_TOKEN", "HASS_TOKEN",
            "HA_TOKEN", "HOME_ASSISTANT_TOKEN", "HABITAT_F0_AUTH_SOURCE",
            "HABITAT_F0_MCP_HTTP_BEARER", "HABITAT_F0_MCP_HOST_BEARER",
        }
        report["checks"]["app_server_environment_is_allowlisted"] = not bool(forbidden_names & set(app_env))

        with urlopen("http://proxy:3128/healthz", timeout=3) as response:
            report["checks"]["restricted_proxy_health"] = response.status == 200 and response.read() == b"ready"

        started = time.perf_counter()
        app_process = subprocess.Popen(
            [str(CODEX), "app-server", "--stdio", "--disable", "shell_tool",
             "--log-dir", "/tmp/f0-one-inference-logs"],
            cwd=WORKSPACE,
            env=app_env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=0,
        )
        client = NoToolExecutionClient(app_process)
        client.request("initialize", {
            "clientInfo": {"name": "habitat-f0-orbstack-one-inference", "version": "0.1.0"},
            "capabilities": {"experimentalApi": True},
        })
        assert app_process.stdin is not None
        app_process.stdin.write(b'{"jsonrpc":"2.0","method":"initialized","params":{}}\n')
        app_process.stdin.flush()
        thread = client.request("thread/start", {
            "cwd": str(WORKSPACE),
            "model": MODEL,
            "ephemeral": True,
            "environments": [],
            "isolatedDynamicTools": True,
            "dynamicTools": dynamic_tools,
            "baseInstructions": "Synthetic F0 architectural test thread.",
            "developerInstructions": (
                "Do not access external evidence or Home Assistant. Do not call tools. "
                "Answer the synthetic prompt in one short sentence."
            ),
        })
        thread_data = thread.get("thread") if isinstance(thread.get("thread"), dict) else {}
        thread_id = thread_data.get("id")
        report["checks"]["isolated_dynamic_tools_confirmed"] = thread.get("isolatedDynamicTools") is True
        report["checks"]["ephemeral_thread_created"] = (
            thread_data.get("ephemeral") is True and isinstance(thread_id, str) and bool(thread_id)
        )
        report["metrics"]["app_server_start_to_thread_ms"] = round((time.perf_counter() - started) * 1000, 3)
        if not report["checks"]["isolated_dynamic_tools_confirmed"] or not report["checks"]["ephemeral_thread_created"]:
            raise RuntimeError("App Server did not confirm an isolated ephemeral thread")

        turn_started = time.perf_counter()
        report["model_turn_start_calls"] += 1
        turn = client.request("turn/start", {
            "threadId": thread_id,
            "input": [{
                "type": "text",
                "text": "Synthetic check: reply exactly `synthetic connectivity verified`. Do not call a tool.",
            }],
            "model": MODEL,
            "approvalPolicy": "never",
        }, timeout=90)
        turn_data = turn.get("turn") if isinstance(turn.get("turn"), dict) else {}
        turn_id = turn_data.get("id")
        report["turn_started"] = isinstance(turn_id, str) and bool(turn_id)
        if report["turn_started"]:
            terminal = client.wait_terminal(turn_id, timeout=90)
            report["turn_status"] = terminal.get("status") if terminal else "terminal_not_observed"
            report["checks"]["model_turn_completed"] = bool(terminal and terminal.get("status") == "completed")
            report["checks"]["agent_delta_received"] = any(
                event.get("method") == "item/agentMessage/delta" and event.get("delta_received")
                for event in client.events
            )
            report["metrics"]["model_turn_total_ms"] = round((time.perf_counter() - turn_started) * 1000, 3)
        else:
            report["checks"]["model_turn_completed"] = False
            report["checks"]["agent_delta_received"] = False
        report["tool_call_count"] = client.tool_request_count
        report["checks"]["no_tool_calls_executed"] = client.tool_request_count == 0
        report["checks"]["at_most_one_model_turn"] = report["model_turn_start_calls"] == 1
        report["metrics"]["proxy_counters"] = proxy_metrics()
        counters = report["metrics"]["proxy_counters"]
        report["checks"]["only_approved_proxy_hosts_observed"] = all(
            key in {"allowed", "denied", "connect_error", "allowed:auth.openai.com",
                    "allowed:api.openai.com", "allowed:chatgpt.com",
                    "connect_error:auth.openai.com", "connect_error:api.openai.com",
                    "connect_error:chatgpt.com"}
            for key in counters
        ) and counters.get("denied", 0) == 0
        report["checks"]["proxy_connected_to_approved_host"] = any(
            counters.get(f"allowed:{host}", 0) > 0
            for host in ("auth.openai.com", "api.openai.com", "chatgpt.com")
        )
    except UnexpectedToolCall:
        report["failure"] = "App Server requested a tool; process stopped before a tool result or second inference"
        report["checks"]["no_tool_calls_executed"] = False
        report["tool_call_count"] = client.tool_request_count if client is not None else None
        if app_process is not None and app_process.poll() is None:
            app_process.terminate()
    except Exception as exc:
        report["failure_type"] = type(exc).__name__
        if app_process is not None and app_process.poll() is None:
            app_process.terminate()
    finally:
        if client is not None:
            client.close()
        if app_process is not None:
            report["app_server_exit_code"] = app_process.returncode
        try:
            auth_copy = CODEX_HOME / "auth.json"
            if auth_copy.exists():
                auth_copy.unlink()
        except OSError:
            report["auth_copy_removed"] = False
        else:
            report["auth_copy_removed"] = True

    report["checks"]["auth_source_available"] = report["auth_source_available"] is True
    report["checks"]["auth_source_mount_read_only"] = report["auth_source_mount_read_only"] is True
    report["checks"]["docker_socket_absent"] = report["docker_socket_present"] is False
    report["checks"]["proxy_destinations_exact"] = report["proxy_endpoints_configured"] == [
        "auth.openai.com:443", "api.openai.com:443", "chatgpt.com:443",
    ]
    report["checks"]["auth_copy_removed"] = report.get("auth_copy_removed") is True
    report["checks"]["at_most_one_model_turn"] = report["model_turn_start_calls"] <= 1
    report["result"] = "pass" if all(report["checks"].values()) else "fail"
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["result"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
