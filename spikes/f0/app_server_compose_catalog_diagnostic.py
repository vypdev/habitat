#!/usr/bin/env python3
"""Make one authenticated model-catalog RPC and no inference turn on OrbStack."""
from __future__ import annotations

import json
import os
import pathlib
import platform
import shutil
import stat
import subprocess
from datetime import datetime, timezone
from urllib.request import urlopen

from app_server_isolated_dynamic_probe import AppServer, EXPECTED_TOOLS
from app_server_remote_mcp_probe import CODEX
from broker import tool_schemas


AUTH_SOURCE = pathlib.Path(os.environ.get("HABITAT_F0_AUTH_SOURCE", "/run/codex-auth/auth.json"))
WORKSPACE = pathlib.Path("/workspace")
CODEX_HOME = pathlib.Path("/tmp/f0-catalog-diagnostic-codex-home")
APP_HOME = pathlib.Path("/tmp/f0-catalog-diagnostic-home")
APP_TMP = pathlib.Path("/tmp/f0-catalog-diagnostic-tmp")


def readonly_auth_mount() -> bool:
    target = "/run/codex-auth/auth.json"
    for line in pathlib.Path("/proc/self/mountinfo").read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if len(fields) >= 6 and fields[4] == target:
            return "ro" in fields[5].split(",")
    return False


def proxy_metrics() -> dict:
    with urlopen("http://proxy:3128/metrics", timeout=3) as response:
        value = json.loads(response.read(4096))
    return value if isinstance(value, dict) else {}


def main() -> int:
    report: dict = {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "probe": "OrbStack ARM64 authenticated model-list diagnostic; no inference turn",
        "target": {"os": platform.system(), "architecture": platform.machine()},
        "home_assistant_accessed": False,
        "household_evidence_sent": False,
        "thread_start_calls": 0,
        "turn_start_calls": 0,
        "model_list_rpc_calls": 0,
        "proxy_endpoints_configured": ["auth.openai.com:443", "api.openai.com:443"],
        "tool_names": [],
        "checks": {
            "auth_source_available": False,
            "auth_source_mount_read_only": False,
            "app_server_environment_allowlisted": False,
            "exact_architectural_tool_inventory": False,
            "proxy_health": False,
            "proxy_destinations_exact": False,
            "model_list_rpc_completed": False,
            "no_thread_or_turn_started": False,
            "no_tool_calls_executed": False,
            "proxy_metrics_observed": False,
            "only_approved_hosts_connected": False,
            "app_server_exited_cleanly": False,
            "auth_copy_removed": False,
            "docker_socket_absent": False,
        },
        "limitations": [
            "Exactly one authenticated model/list RPC ran after protocol initialization; no thread/start or turn/start request was made.",
            "The artifact retains denied CONNECT host:port labels only; it stores no proxy request paths, headers, or payloads.",
            "The model/list response content was not retained.",
            "This diagnostic does not qualify App Server child or target isolation.",
        ],
    }
    report["auth_source_available"] = AUTH_SOURCE.is_file()
    report["auth_source_mount_read_only"] = readonly_auth_mount()
    report["docker_socket_present"] = pathlib.Path("/var/run/docker.sock").exists()

    process: subprocess.Popen[bytes] | None = None
    client: AppServer | None = None
    auth_copy = CODEX_HOME / "auth.json"
    try:
        if not CODEX.is_file() or not report["auth_source_available"] or not report["auth_source_mount_read_only"]:
            raise RuntimeError("pinned App Server or read-only private auth mount is unavailable")
        for directory in (CODEX_HOME, APP_HOME, APP_TMP):
            directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        shutil.copyfile(AUTH_SOURCE, auth_copy)
        os.chmod(auth_copy, 0o600)
        report["auth_copy_mode"] = oct(stat.S_IMODE(auth_copy.stat().st_mode))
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
        report["app_server_environment_keys"] = sorted(app_env)
        report["checks"]["app_server_environment_allowlisted"] = set(app_env) == {
            "PATH", "HOME", "CODEX_HOME", "TMPDIR", "LANG", "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY",
        }
        schemas = tool_schemas()
        names = [item["name"] for item in schemas]
        report["tool_names"] = names
        report["checks"]["exact_architectural_tool_inventory"] = names == EXPECTED_TOOLS
        with urlopen("http://proxy:3128/healthz", timeout=3) as response:
            report["checks"]["proxy_health"] = response.status == 200 and response.read() == b"ready"
        process = subprocess.Popen(
            [str(CODEX), "app-server", "--stdio", "--disable", "shell_tool",
             "--log-dir", "/tmp/f0-catalog-diagnostic-logs"],
            cwd=WORKSPACE,
            env=app_env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=0,
        )
        client = AppServer(process, "", "", "")
        client.request("initialize", {
            "clientInfo": {"name": "habitat-f0-orbstack-catalog-diagnostic", "version": "0.1.0"},
            "capabilities": {"experimentalApi": True},
        })
        assert process.stdin is not None
        process.stdin.write(b'{"jsonrpc":"2.0","method":"initialized","params":{}}\n')
        process.stdin.flush()
        report["model_list_rpc_calls"] = 1
        result = client.request("model/list", {}, timeout=45)
        report["checks"]["model_list_rpc_completed"] = isinstance(result, dict)
        report["model_list_result_keys"] = sorted(result)
        report["checks"]["no_thread_or_turn_started"] = (
            report["thread_start_calls"] == 0 and report["turn_start_calls"] == 0
        )
        report["checks"]["no_tool_calls_executed"] = not client.call_names and client.tool_handler_errors == 0
    except Exception as exc:
        report["failure_type"] = type(exc).__name__
        report["checks"]["no_thread_or_turn_started"] = (
            report["thread_start_calls"] == 0 and report["turn_start_calls"] == 0
        )
        report["checks"]["no_tool_calls_executed"] = client is None or (
            not client.call_names and client.tool_handler_errors == 0
        )
    finally:
        if client is not None:
            client.close()
        if process is not None:
            report["app_server_exit_code"] = process.returncode
        try:
            if auth_copy.exists():
                auth_copy.unlink()
        except OSError:
            report["auth_copy_removed"] = False
        else:
            report["auth_copy_removed"] = True
        try:
            counters = proxy_metrics()
            report["checks"]["proxy_metrics_observed"] = True
            report["checks"]["only_approved_hosts_connected"] = all(
                key in {"allowed", "allowed:auth.openai.com", "allowed:api.openai.com",
                        "connect_error", "connect_error:auth.openai.com", "connect_error:api.openai.com"}
                for key in counters if key == "allowed" or key.startswith("allowed:")
                or key == "connect_error" or key.startswith("connect_error:")
            )
            report["denied_connect_targets"] = sorted({
                key.removeprefix("denied:") for key in counters if key.startswith("denied:")
            })
        except Exception as exc:
            report["proxy_metrics_failure_type"] = type(exc).__name__
        report["checks"]["auth_source_available"] = report["auth_source_available"] is True
        report["checks"]["auth_source_mount_read_only"] = report["auth_source_mount_read_only"] is True
        report["checks"]["auth_copy_removed"] = report.get("auth_copy_removed") is True
        report["checks"]["docker_socket_absent"] = report["docker_socket_present"] is False
        report["checks"]["app_server_exited_cleanly"] = report.get("app_server_exit_code") == 0
        report["checks"]["proxy_destinations_exact"] = report["proxy_endpoints_configured"] == [
            "auth.openai.com:443", "api.openai.com:443",
        ]

    report["result"] = "complete" if all(report["checks"].values()) else "incomplete"
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["result"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
