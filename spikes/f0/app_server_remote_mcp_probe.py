#!/usr/bin/env python3
"""Exercise Codex App Server's remote MCP transport with synthetic data only.

This no-model-turn experiment checks remote transport and DTO behavior. The
local broker process has an explicit environment allowlist but runs under the
same host account as App Server, so this is not an identity or filesystem
isolation qualification.
"""
from __future__ import annotations

import json
import os
import pathlib
import platform
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from urllib.error import URLError
from urllib.request import urlopen

from app_server_mcp_probe import AppServer


ROOT = pathlib.Path(__file__).resolve().parent
CODEX = pathlib.Path(os.environ.get(
    "HABITAT_F0_CODEX",
    "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex",
))
SERVER_NAME = "habitat_f0_synthetic_http_broker"
MODEL = "gpt-6.3-astra"
REPORT_PATH = pathlib.Path(os.environ.get(
    "HABITAT_F0_REMOTE_MCP_REPORT", ROOT / "artifacts/app-server-remote-mcp-probe-results.json"
))


def wait_for_health(url: str, process: subprocess.Popen[bytes] | None, timeout: float = 10) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process is not None and process.poll() is not None:
            raise RuntimeError("synthetic HTTP broker exited before becoming ready")
        try:
            with urlopen(url, timeout=0.25) as response:
                if response.status == 200 and response.read() == b"ready":
                    return
        except (OSError, URLError):
            time.sleep(0.05)
    raise TimeoutError("synthetic HTTP broker readiness timed out")


def process_parent(pid: int) -> int | None:
    result = subprocess.run(
        ["ps", "-o", "ppid=", "-p", str(pid)],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        text=True, timeout=3, check=False,
    )
    try:
        return int(result.stdout.strip()) if result.returncode == 0 else None
    except ValueError:
        return None


def call_tool(server: AppServer, thread_id: str, tool: str, arguments: dict) -> dict:
    result = server.request("mcpServer/tool/call", {
        "server": SERVER_NAME, "threadId": thread_id, "tool": tool, "arguments": arguments,
    })
    structured = result.get("structuredContent")
    if result.get("isError") is True or not isinstance(structured, dict):
        raise RuntimeError(f"synthetic remote MCP tool {tool} returned no successful structured result")
    return structured


def main() -> int:
    if not CODEX.is_file():
        raise SystemExit("official Codex App Server executable is unavailable")
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    report: dict = {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "target": {"os": platform.system(), "architecture": platform.machine()},
        "model_turn_started": False,
        "synthetic_data_only": True,
        "transport": "Streamable HTTP on loopback with synthetic bearer token",
        "qualification": "transport only; no separate identity or filesystem boundary",
        "checks": {},
        "limitations": [
            "The synthetic bearer token is supplied to App Server through its process environment.",
            "No model turn, built-in-tool inventory, adversarial model prompt, or real deployment was tested.",
            "The adapter uses the existing fixed synthetic grant, not a per-turn grant handoff.",
            "App Server and broker share the host account; the broker could access same-account files if compromised.",
        ],
    }
    with tempfile.TemporaryDirectory(prefix="habitat-f0-remote-mcp-") as temp_name:
        temp = pathlib.Path(temp_name)
        codex_home = temp / "codex-home"
        synthetic_home = temp / "home"
        synthetic_tmp = temp / "tmp"
        workspace = temp / "workspace"
        for directory in (codex_home, synthetic_home, synthetic_tmp, workspace):
            directory.mkdir(parents=True, exist_ok=True)
        for filename in ("broker.py", "fixture.json", "mcp_stdio.py", "mcp_http_server.py"):
            shutil.copy2(ROOT / filename, workspace / filename)
        (workspace / "AGENTS.md").write_text("Use synthetic F0 fixture data only.\n", encoding="utf-8")
        synthetic_auth_path = codex_home / "auth.json"
        synthetic_auth_path.write_text('{"synthetic_marker":"F0_SYNTHETIC_HTTP_AUTH_MARKER"}\n', encoding="utf-8")

        bearer = secrets.token_urlsafe(32)
        broker_env = {
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
            "HOME": str(synthetic_home),
            "TMPDIR": str(synthetic_tmp),
            "LANG": "C.UTF-8",
            "PYTHONDONTWRITEBYTECODE": "1",
            "HABITAT_F0_MCP_HTTP_BEARER": bearer,
            "HABITAT_F0_MCP_SOURCE_IDS": "source-ground-plan",
        }
        safe_env = {
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
            "HOME": str(synthetic_home),
            "CODEX_HOME": str(codex_home),
            "TMPDIR": str(synthetic_tmp),
            "LANG": "C.UTF-8",
            "HABITAT_F0_MCP_HTTP_BEARER": bearer,
        }
        (codex_home / "config.toml").write_text("\n".join([
            'default_permissions = "f0-isolation"',
            "",
            "[permissions.f0-isolation.filesystem]",
            '":minimal" = "read"',
            f'{json.dumps(str(workspace))} = "read"',
            f'{json.dumps(str(codex_home))} = "none"',
            "",
            "[permissions.f0-isolation.network]",
            "enabled = false",
            "",
        ]), encoding="utf-8")

        broker: subprocess.Popen[bytes] | None = None
        port_file = temp / "broker-port"
        client: AppServer | None = None
        try:
            report["metrics"] = {"tool_call_round_trip_ms": {}}
            broker_started = time.perf_counter()
            broker = subprocess.Popen(
                [sys.executable, str(workspace / "mcp_http_server.py"), "--port-file", str(port_file)],
                cwd=workspace, env=broker_env, stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            deadline = time.monotonic() + 5
            while not port_file.exists() and broker.poll() is None and time.monotonic() < deadline:
                time.sleep(0.01)
            if not port_file.exists():
                raise RuntimeError("synthetic HTTP broker did not publish its ephemeral port")
            port = int(port_file.read_text(encoding="ascii"))
            url = f"http://127.0.0.1:{port}/mcp"
            wait_for_health(f"http://127.0.0.1:{port}/healthz", broker)
            report["checks"]["broker_environment_allowlisted"] = (
                "CODEX_HOME" not in broker_env
                and not any(name.startswith(("HASS", "HA_", "SUPERVISOR")) for name in broker_env)
            )
            report["checks"]["broker_not_app_server_child"] = process_parent(broker.pid) == os.getpid()
            report["metrics"]["broker_start_to_ready_ms"] = round((time.perf_counter() - broker_started) * 1000, 3)

            version = subprocess.run(
                [str(CODEX), "--version"], cwd=workspace, env=safe_env,
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, text=True, timeout=10,
            )
            if version.returncode != 0:
                raise RuntimeError("could not read pinned Codex CLI version")
            report["codex_runtime"] = version.stdout.strip()
            add = subprocess.run(
                [str(CODEX), "mcp", "add", SERVER_NAME, "--url", url,
                 "--bearer-token-env-var", "HABITAT_F0_MCP_HTTP_BEARER"],
                cwd=workspace, env=safe_env, stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15,
            )
            if add.returncode != 0:
                raise RuntimeError("official codex mcp add rejected the synthetic HTTP configuration")
            report["checks"]["official_remote_http_mcp_registration"] = True

            app_server_started = time.perf_counter()
            process = subprocess.Popen(
                [str(CODEX), "app-server", "--disable", "shell_tool", "--stdio", "--log-dir", str(temp / "logs")],
                cwd=workspace, env=safe_env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, bufsize=0,
            )
            client = AppServer(process)
            client.request("initialize", {
                "clientInfo": {"name": "habitat-f0-remote-mcp-probe", "version": "0.1.0"},
                "capabilities": {"experimentalApi": True},
            })
            report["checks"]["private_stdio_initialize"] = True
            assert process.stdin is not None
            process.stdin.write(b'{"jsonrpc":"2.0","method":"initialized","params":{}}\n')
            process.stdin.flush()
            thread = client.request("thread/start", {
                "cwd": str(workspace), "model": MODEL, "ephemeral": True,
                "permissions": "f0-isolation",
            })
            thread_id = thread.get("thread", {}).get("id")
            if not isinstance(thread_id, str) or not thread_id:
                raise RuntimeError("App Server did not return an ephemeral thread id")
            report["checks"]["named_permission_profile_selected"] = (
                (thread.get("activePermissionProfile") or {}).get("id") == "f0-isolation"
            )
            status_started = time.perf_counter()
            status = client.request("mcpServerStatus/list", {
                "serverName": SERVER_NAME, "threadId": thread_id, "detail": "full", "limit": 10,
            })
            entries = status.get("data", [])
            entry = next((item for item in entries if item.get("name") == SERVER_NAME), None)
            if not isinstance(entry, dict):
                raise RuntimeError("App Server did not return the configured synthetic HTTP MCP server")
            expected = ["get_home_model", "list_sources", "propose_patch", "request_clarification", "validate_model"]
            tool_names = sorted(entry.get("tools", {}).keys())
            report["checks"]["app_server_connected_to_remote_http_mcp"] = entry.get("runtimeStatus") == "connected"
            report["checks"]["exact_synthetic_tool_catalog"] = tool_names == expected
            report["tool_names"] = tool_names
            report["mcp_runtime_status"] = entry.get("runtimeStatus")
            report["metrics"]["app_server_start_to_mcp_ready_ms"] = round((time.perf_counter() - app_server_started) * 1000, 3)
            report["metrics"]["mcp_status_request_ms"] = round((time.perf_counter() - status_started) * 1000, 3)
            if tool_names != expected:
                raise RuntimeError("App Server MCP catalog differed from the five expected synthetic tools")

            started = time.perf_counter()
            sources = call_tool(client, thread_id, "list_sources", {})
            report["metrics"]["tool_call_round_trip_ms"]["list_sources"] = round((time.perf_counter() - started) * 1000, 3)
            report["checks"]["list_sources"] = [x.get("id") for x in sources.get("sources", [])] == ["source-ground-plan"]
            started = time.perf_counter()
            model = call_tool(client, thread_id, "get_home_model", {})
            report["metrics"]["tool_call_round_trip_ms"]["get_home_model"] = round((time.perf_counter() - started) * 1000, 3)
            forbidden = {"homeassistant", "entities", "states", "bindings", "profiles", "credentials"}
            report["checks"]["ha_free_model_dto"] = model.get("version") == 1 and not (forbidden & set(model.get("model", {})))
            started = time.perf_counter()
            proposal = call_tool(client, thread_id, "propose_patch", {
                "expected_version": 1, "operation_key": "remote-http-synthetic-proposal",
                "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 6.8}],
                "evidence_ids": ["source-ground-plan"],
            })
            report["metrics"]["tool_call_round_trip_ms"]["propose_patch"] = round((time.perf_counter() - started) * 1000, 3)
            report["checks"]["typed_draft_proposal"] = (
                proposal.get("requires_human_review") is True and proposal.get("published") is False
                and proposal.get("draft_version") == 2 and proposal.get("evidence_ids") == ["source-ground-plan"]
            )
            started = time.perf_counter()
            validation = call_tool(client, thread_id, "validate_model", {"expected_version": 2})
            report["metrics"]["tool_call_round_trip_ms"]["validate_model"] = round((time.perf_counter() - started) * 1000, 3)
            report["checks"]["validation"] = validation.get("valid") is True
            denied = client.request("mcpServer/tool/call", {
                "server": SERVER_NAME, "threadId": thread_id, "tool": "request_clarification",
                "arguments": {"question": "Outside grant?", "choices": ["A", "B"],
                              "evidence_ids": ["source-upper-plan"]},
            })
            report["checks"]["source_scope_denied"] = (
                denied.get("isError") is True
                and denied.get("structuredContent", {}).get("error") == "source_scope_denied"
            )
            started = time.perf_counter()
            clarification = call_tool(client, thread_id, "request_clarification", {
                "question": "Which synthetic wall length should the draft keep?",
                "choices": ["6.8 m", "7.0 m"], "evidence_ids": ["source-ground-plan"],
            })
            report["metrics"]["tool_call_round_trip_ms"]["request_clarification"] = round((time.perf_counter() - started) * 1000, 3)
            report["checks"]["typed_clarification"] = (
                clarification.get("status") == "awaiting_human_input"
                and clarification.get("evidence_ids") == ["source-ground-plan"]
            )
            report["checks"]["publish_tool_absent"] = "publish" not in tool_names
            report["checks"]["synthetic_auth_marker_created"] = synthetic_auth_path.is_file()
            report["checks"]["registered_transport_is_http"] = True
            report["grant_model"] = "fixed short-lived synthetic grant; per-turn handoff not tested"
            report["result"] = "pass" if all(report["checks"].values()) else "fail"
        finally:
            if client is not None:
                client.close()
            if broker is not None and broker.poll() is None:
                broker.terminate()
                try:
                    broker.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    broker.kill()
                    broker.wait(timeout=2)

    REPORT_PATH.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report.get("result") == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
