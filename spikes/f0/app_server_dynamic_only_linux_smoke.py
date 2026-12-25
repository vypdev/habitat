"""No-model Linux smoke for App Server's experimental dynamic-only policy.

Uses an empty temporary Codex home and synthetic architectural schemas. It
does not authenticate, access HA, or start a model turn.
"""
from __future__ import annotations

import json
import os
import pathlib
import select
import signal
import subprocess
import sys
import time


CODEX = os.environ.get("HABITAT_F0_CODEX", "/usr/local/bin/codex")
ROOT = pathlib.Path("/workspace")
HOME = pathlib.Path("/tmp/f0-app-server-smoke")
WORKSPACE = HOME / "workspace"
CODEX_HOME = HOME / "codex-home"
TMP = HOME / "tmp"
LOGS = HOME / "logs"


class Client:
    def __init__(self, process: subprocess.Popen[bytes]):
        self.process = process
        self.buffer = b""
        self.next_id = 1

    def send(self, payload: dict) -> None:
        assert self.process.stdin is not None
        self.process.stdin.write((json.dumps(payload, separators=(",", ":")) + "\n").encode())
        self.process.stdin.flush()

    def read_message(self, timeout: float = 20) -> dict:
        assert self.process.stdout is not None
        deadline = time.monotonic() + timeout
        fd = self.process.stdout.fileno()
        while b"\n" not in self.buffer:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([fd], [], [], remaining)[0]:
                raise TimeoutError("App Server JSON-RPC response timed out")
            chunk = os.read(fd, 4096)
            if not chunk:
                raise RuntimeError("App Server exited before its response")
            self.buffer += chunk
        line, self.buffer = self.buffer.split(b"\n", 1)
        value = json.loads(line)
        if not isinstance(value, dict):
            raise RuntimeError("App Server returned a non-object message")
        return value

    def request(self, method: str, params: dict) -> dict:
        request_id = self.next_id
        self.next_id += 1
        self.send({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params})
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            message = self.read_message(max(0.1, deadline - time.monotonic()))
            if message.get("id") != request_id or "method" in message:
                continue
            if "error" in message:
                error = message.get("error")
                code = error.get("code") if isinstance(error, dict) else "unknown"
                raise RuntimeError(f"App Server RPC {method} failed with code {code}")
            result = message.get("result")
            if not isinstance(result, dict):
                raise RuntimeError("App Server RPC result was not an object")
            return result
        raise TimeoutError("App Server JSON-RPC response timed out")


def load_dynamic_tools() -> tuple[list[dict], list[str]]:
    payload = subprocess.check_output([
        sys.executable, "-c", "import json; from broker import tool_schemas; print(json.dumps(tool_schemas()))",
    ], cwd=ROOT, env={"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": str(HOME), "LANG": "C.UTF-8"})
    schemas = json.loads(payload)
    tools = [{
        "type": "function", "name": item["name"],
        "description": item["description"], "inputSchema": item["inputSchema"],
        "outputSchema": {"type": "object"},
    } for item in schemas]
    return tools, [item["name"] for item in schemas]


def process_rss_kb(pid: int) -> int | None:
    try:
        for line in pathlib.Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1])
    except (OSError, ValueError, IndexError):
        return None
    return None


def process_cpu_ms(pid: int) -> float | None:
    try:
        raw = pathlib.Path(f"/proc/{pid}/stat").read_text()
        fields = raw[raw.rfind(")") + 2:].split()
        user_ticks, system_ticks = int(fields[11]), int(fields[12])
        return round((user_ticks + system_ticks) * 1000 / os.sysconf("SC_CLK_TCK"), 3)
    except (OSError, ValueError, IndexError):
        return None


def cgroup_oom_kills() -> int | None:
    try:
        for line in pathlib.Path("/sys/fs/cgroup/memory.events").read_text().splitlines():
            key, value = line.split()
            if key == "oom_kill":
                return int(value)
    except (OSError, ValueError):
        return None
    return None


def main() -> int:
    for path in (HOME, WORKSPACE, CODEX_HOME, TMP, LOGS):
        path.mkdir(parents=True, exist_ok=True)
    auth_file_absent_before_launch = not (CODEX_HOME / "auth.json").exists()
    tools, tool_names = load_dynamic_tools()
    child_env = {
        "CODEX_HOME": str(CODEX_HOME), "HOME": str(HOME), "LANG": "C.UTF-8",
        "PATH": "/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin", "TMPDIR": str(TMP),
    }
    appserver_ha_names = [name for name in (
        "SUPERVISOR_TOKEN", "SUPERVISOR_ACCESS_TOKEN", "SUPERVISOR_API_TOKEN",
        "HASSIO_TOKEN", "HASSIO_ACCESS_TOKEN", "HA_TOKEN", "HA_ACCESS_TOKEN",
        "HOME_ASSISTANT_TOKEN", "HOMEASSISTANT_TOKEN", "SUPERVISOR_HOMEASSISTANT_TOKEN",
    ) if name in child_env]
    app_server_started = time.perf_counter()
    process = subprocess.Popen(
        [CODEX, "app-server", "--stdio", "--disable", "shell_tool", "--log-dir", str(LOGS)],
        cwd=WORKSPACE, env=child_env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, bufsize=0,
    )
    result: dict = {
        "probe": "App Server Linux dynamic-only thread start",
        "authenticated": False,
        "model_turn_started": False,
        "network_mode": "none",
        "auth_file_absent_before_launch": auth_file_absent_before_launch,
        "app_server_environment_keys": sorted(child_env),
        "ha_token_names_in_app_server_environment": appserver_ha_names,
        "tool_names": tool_names,
    }
    client = Client(process)
    try:
        client.request("initialize", {
            "clientInfo": {"name": "habitat-f0-linux-smoke", "version": "0.1.0"},
            "capabilities": {"experimentalApi": True},
        })
        client.send({"jsonrpc": "2.0", "method": "initialized", "params": {}})
        thread = client.request("thread/start", {
            "cwd": str(WORKSPACE), "model": "gpt-6.3-astra", "ephemeral": True,
            "environments": [], "isolatedDynamicTools": True, "dynamicTools": tools,
            "baseInstructions": "Synthetic F0 architectural test thread.",
            "developerInstructions": "Use only the declared typed architectural functions.",
        })
        thread_info = thread.get("thread") if isinstance(thread.get("thread"), dict) else {}
        result.update({
            "isolated_dynamic_tools_confirmed": thread.get("isolatedDynamicTools") is True,
            "ephemeral_thread_created": thread_info.get("ephemeral") is True and isinstance(thread_info.get("id"), str),
            "thread_id_present": isinstance(thread_info.get("id"), str),
            "app_server_start_to_thread_ms": round((time.perf_counter() - app_server_started) * 1000, 3),
            "app_server_alive_after_thread_start": process.poll() is None,
            "app_server_rss_kb_after_thread_start": process_rss_kb(process.pid),
            "app_server_cpu_ms_after_thread_start": process_cpu_ms(process.pid),
            "container_oom_kill_count": cgroup_oom_kills(),
            "thread_start_passed": (
                thread.get("isolatedDynamicTools") is True
                and thread_info.get("ephemeral") is True
                and process.poll() is None
                and auth_file_absent_before_launch
                and not appserver_ha_names
            ),
        })
    except Exception as exc:
        result.update({"passed": False, "failure_type": type(exc).__name__, "failure": str(exc)})
    finally:
        shutdown_attempts: list[dict[str, object]] = []
        if process.poll() is None:
            try:
                if process.stdin is not None:
                    process.stdin.close()
            except OSError:
                pass
            shutdown_attempts.append({"method": "stdin-eof"})
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.send_signal(signal.SIGINT)
                shutdown_attempts.append({"method": "SIGINT"})
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    shutdown_attempts.append({"method": "SIGTERM"})
                    try:
                        process.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        shutdown_attempts.append({"method": "SIGKILL"})
                        process.wait(timeout=2)
        stderr = process.stderr.read() if process.stderr is not None else b""
        lowered = stderr.lower()
        result["app_server_exit_code"] = process.returncode
        result["shutdown_attempts"] = shutdown_attempts
        result["forced_kill_during_probe_cleanup"] = "SIGKILL" in shutdown_attempts
        result["graceful_shutdown"] = process.returncode == 0
        result["passed"] = result.get("thread_start_passed") is True and result["graceful_shutdown"]
        result["unparsed_stdout_bytes"] = len(client.buffer)
        result["startup_error_classification"] = {
            "bubblewrap_user_namespace_denied": b"needs access to create user namespaces" in lowered,
            "permission_denied": b"operation not permitted" in lowered or b"permission denied" in lowered,
            "logged_startup_error": b"error" in lowered,
        }
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result.get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
