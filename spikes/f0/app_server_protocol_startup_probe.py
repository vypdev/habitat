#!/usr/bin/env python3
"""Start the pinned App Server, initialize stdio JSON-RPC, and stop it.

This probe sends only initialize/initialized. It never requests account state,
model catalogs, threads, tools, or turns.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import platform
import selectors
import signal
import subprocess
import time


CODEX = pathlib.Path(os.environ.get("HABITAT_F0_CODEX", "/usr/local/bin/codex"))
CODEX_VERSION_PROFILES = {
    "legacy_alpha_0_180_0_5_1": "codex-cli 0.180.0-alpha.5.1",
    "stable_0_180_0": "codex-cli 0.180.0",
}
CODEX_HOME = pathlib.Path(os.environ.get("CODEX_HOME", "/run/f0-protocol/codex-home"))
HOME = pathlib.Path(os.environ.get("HOME", "/run/f0-protocol/home"))
TMPDIR = pathlib.Path(os.environ.get("TMPDIR", "/run/f0-protocol/tmp"))
LOG_DIR = pathlib.Path(os.environ.get("HABITAT_F0_LOG_DIR", "/run/f0-protocol/logs"))
WORKSPACE = pathlib.Path(os.environ.get("HABITAT_F0_WORKSPACE", "/workspace"))
SAFE_ENV = {
    "PATH": os.environ.get(
        "HABITAT_F0_SAFE_PATH",
        "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
    ),
    "HOME": str(HOME),
    "TMPDIR": str(TMPDIR),
    "LANG": "C.UTF-8",
    "CODEX_HOME": str(CODEX_HOME),
}


def expected_codex_cli_version(profile: str | None = None) -> str:
    selected = profile or os.environ.get(
        "HABITAT_F0_CODEX_PROFILE", "legacy_alpha_0_180_0_5_1"
    )
    expected = CODEX_VERSION_PROFILES.get(selected)
    if expected is None:
        raise RuntimeError("unsupported_codex_version_profile")
    return expected


def read_response(process: subprocess.Popen[bytes], request_id: int, timeout: float) -> dict:
    if process.stdout is None:
        raise RuntimeError("stdout_pipe_missing")
    selector = selectors.DefaultSelector()
    selector.register(process.stdout, selectors.EVENT_READ)
    buffer = bytearray()
    deadline = time.monotonic() + timeout
    try:
        while time.monotonic() < deadline:
            remaining = deadline - time.monotonic()
            if not selector.select(remaining):
                break
            chunk = os.read(process.stdout.fileno(), 4096)
            if not chunk:
                break
            buffer.extend(chunk)
            while b"\n" in buffer:
                line, _, rest = buffer.partition(b"\n")
                buffer = bytearray(rest)
                try:
                    message = json.loads(line)
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue
                if isinstance(message, dict) and message.get("id") == request_id:
                    return message
    finally:
        selector.close()
    raise TimeoutError("initialize_response_timeout")


def stop_process(process: subprocess.Popen[bytes]) -> tuple[int | None, str]:
    if process.stdin is not None:
        try:
            process.stdin.close()
        except OSError:
            pass
    try:
        return process.wait(timeout=3), "stdin_eof"
    except subprocess.TimeoutExpired:
        process.send_signal(signal.SIGTERM)
    try:
        return process.wait(timeout=3), "sigterm"
    except subprocess.TimeoutExpired:
        process.kill()
        try:
            return process.wait(timeout=2), "sigkill"
        except subprocess.TimeoutExpired:
            return None, "still_running"


def main() -> int:
    CODEX_HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
    HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
    TMPDIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    LOG_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    WORKSPACE.mkdir(mode=0o700, parents=True, exist_ok=True)

    report: dict = {
        "observed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "probe": "Codex App Server stdio protocol startup only",
        "runtime_path": str(CODEX),
        "authenticated": False,
        "model_selected": False,
        "model_catalog_requested": False,
        "thread_started": False,
        "turn_started": False,
        "tool_calls": 0,
        "ha_access": False,
        "home_assistant_token_names_in_child_environment": [],
        "codex_auth_file_present_before_start": (CODEX_HOME / "auth.json").exists(),
        "app_server_environment_names": sorted(SAFE_ENV),
        "checks": {},
    }
    report["checks"]["codex_auth_file_absent_before_start"] = not report["codex_auth_file_present_before_start"]
    report["checks"]["ha_token_names_absent_from_child_environment"] = not any(
        name in SAFE_ENV for name in (
            "SUPERVISOR_TOKEN", "SUPERVISOR_ACCESS_TOKEN", "SUPERVISOR_API_TOKEN",
            "HASSIO_TOKEN", "HASSIO_ACCESS_TOKEN", "HA_TOKEN", "HA_ACCESS_TOKEN",
            "HOME_ASSISTANT_TOKEN", "HOMEASSISTANT_TOKEN",
        )
    )
    report["checks"]["account_rpc_not_sent"] = True
    report["checks"]["model_selection_not_requested"] = True
    report["checks"]["thread_turn_and_tool_rpcs_not_sent"] = True
    process: subprocess.Popen[bytes] | None = None
    try:
        version = subprocess.run(
            [str(CODEX), "--version"],
            cwd=WORKSPACE,
            env=SAFE_ENV,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=10,
            check=False,
        )
        report["version_command_exit_code"] = version.returncode
        report["runtime_version"] = version.stdout.decode("utf-8", errors="replace").strip()[:100]
        expected_version = expected_codex_cli_version()
        report["checks"]["pinned_cli_version_available"] = (
            version.returncode == 0 and report["runtime_version"] == expected_version
        )
        if not report["checks"]["pinned_cli_version_available"]:
            raise RuntimeError("version_command_failed")

        process = subprocess.Popen(
            [
                str(CODEX), "app-server", "--disable", "shell_tool", "--stdio",
                "--log-dir", str(LOG_DIR),
            ],
            cwd=WORKSPACE,
            env=SAFE_ENV,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=0,
        )
        report["startup_pid_observed"] = process.pid > 0
        started = time.perf_counter()
        if process.stdin is None:
            raise RuntimeError("stdin_pipe_missing")
        request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "clientInfo": {"name": "habitat-f0-protocol-probe", "version": "0.1.0"},
                "capabilities": {},
            },
        }
        process.stdin.write((json.dumps(request, separators=(",", ":")) + "\n").encode())
        process.stdin.flush()
        response = read_response(process, 1, 15)
        report["initialize_round_trip_ms"] = round((time.perf_counter() - started) * 1000, 3)
        result = response.get("result") if isinstance(response, dict) else None
        report["checks"]["initialize_error_absent"] = "error" not in response
        report["checks"]["initialize_result_typed"] = isinstance(result, dict)
        if "error" in response or not isinstance(result, dict):
            raise RuntimeError("initialize_response_invalid")
        report["initialize_result_keys"] = sorted(str(key) for key in result)
        platform_family = result.get("platformFamily")
        platform_os = result.get("platformOs")
        user_agent = result.get("userAgent")
        report["platform_family"] = platform_family if isinstance(platform_family, str) else None
        report["platform_os"] = platform_os if isinstance(platform_os, str) else None
        report["user_agent_present"] = isinstance(user_agent, str) and bool(user_agent)
        report["codex_home_matches"] = result.get("codexHome") == str(CODEX_HOME)
        report["checks"]["initialize_contract_matches_v1_schema"] = (
            report["codex_home_matches"]
            and platform_family == "unix"
            and platform_os == "linux"
            and report["user_agent_present"]
        )
        if not report["checks"]["initialize_contract_matches_v1_schema"]:
            raise RuntimeError("initialize_contract_mismatch")

        process.stdin.write(b'{"jsonrpc":"2.0","method":"initialized","params":{}}\n')
        process.stdin.flush()
        report["checks"]["initialized_notification_sent"] = True
        report["protocol_methods_sent"] = ["initialize", "initialized"]
        report["checks"]["model_or_tool_rpc_not_sent"] = True
    except (OSError, RuntimeError, subprocess.SubprocessError, TimeoutError) as error:
        report["failure_type"] = str(error)[:80]
    finally:
        if process is not None:
            exit_code, stop_method = stop_process(process)
            report["app_server_exit_code"] = exit_code
            report["shutdown_method"] = stop_method
            report["checks"]["app_server_process_stopped"] = exit_code is not None
            report["checks"]["app_server_clean_exit"] = exit_code == 0
        report["codex_auth_file_present_after_stop"] = (CODEX_HOME / "auth.json").exists()
        report["checks"]["codex_auth_file_absent_after_stop"] = not report["codex_auth_file_present_after_stop"]

    protocol_ok = all(
        report["checks"].get(key) is True
        for key in (
            "codex_auth_file_absent_before_start",
            "ha_token_names_absent_from_child_environment",
            "account_rpc_not_sent",
            "model_selection_not_requested",
            "thread_turn_and_tool_rpcs_not_sent",
            "pinned_cli_version_available",
            "initialize_error_absent",
            "initialize_result_typed",
            "initialize_contract_matches_v1_schema",
            "initialized_notification_sent",
            "model_or_tool_rpc_not_sent",
            "app_server_process_stopped",
            "app_server_clean_exit",
            "codex_auth_file_absent_after_stop",
        )
    )
    report["result"] = "pass" if protocol_ok else "fail"
    report["checks"]["protocol_startup_passed"] = protocol_ok
    report["scope"] = (
        f"Linux {platform.machine()} protocol startup only. No auth, account read, model selection/list, "
        "thread, turn, tool, Home Assistant request, or household data. This probe does not enforce "
        "process-level network isolation."
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if protocol_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
