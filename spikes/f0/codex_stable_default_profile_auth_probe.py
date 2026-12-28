#!/usr/bin/env python3
"""Check that stable Codex's configured default profile hides CODEX_HOME.

This is a no-auth, no-model App Server probe. It creates a synthetic auth file,
starts the runtime with an explicit allowlist, selects the default named
permission profile through ordinary config.toml, then asks command/exec to
check whether the child can read CODEX_HOME. It does not send an experimental
profile selector or a per-command sandbox override.
"""
from __future__ import annotations

import json
import os
import pathlib
import platform
import select
import shutil
import subprocess
import tempfile
import time


EXPECTED_VERSION = "codex-cli 0.180.0"
PROFILE_NAME = "f0-isolation"
SYNTHETIC_AUTH = "F0_SYNTHETIC_AUTH_MARKER"


class AppServer:
    def __init__(self, process: subprocess.Popen[bytes]):
        self.process = process
        self.next_id = 1
        self.buffer = b""

    def request(self, method: str, params: dict | None = None, timeout: float = 20) -> dict:
        request_id = self.next_id
        self.next_id += 1
        assert self.process.stdin is not None and self.process.stdout is not None
        payload = {
            "jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {},
        }
        self.process.stdin.write((json.dumps(payload, separators=(",", ":")) + "\n").encode())
        self.process.stdin.flush()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            ready, _, _ = select.select(
                [self.process.stdout], [], [], max(0, deadline - time.monotonic())
            )
            if not ready:
                break
            chunk = os.read(self.process.stdout.fileno(), 4096)
            if not chunk:
                break
            self.buffer += chunk
            while b"\n" in self.buffer:
                line, self.buffer = self.buffer.split(b"\n", 1)
                try:
                    response = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if response.get("id") != request_id:
                    continue
                if "error" in response:
                    error = response.get("error")
                    code = error.get("code") if isinstance(error, dict) else None
                    raise RuntimeError(f"rpc_error_{code if isinstance(code, int) else 'unknown'}")
                result = response.get("result", {})
                if isinstance(result, dict):
                    return result
                raise RuntimeError("rpc_result_shape_invalid")
        raise TimeoutError("app_server_rpc_timeout")

    def notify(self, method: str, params: dict | None = None) -> None:
        assert self.process.stdin is not None
        payload = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        self.process.stdin.write((json.dumps(payload, separators=(",", ":")) + "\n").encode())
        self.process.stdin.flush()


def main() -> int:
    codex_value = os.environ.get("HABITAT_F0_CODEX") or shutil.which("codex")
    node_value = shutil.which("node")
    if not codex_value or not node_value:
        print(json.dumps({"result": "blocked", "reason": "pinned_runtime_or_node_missing"}))
        return 2
    codex = pathlib.Path(codex_value).resolve()
    node = pathlib.Path(node_value).resolve()
    node_bin = node.parent

    with tempfile.TemporaryDirectory(prefix="habitat-f0-default-profile-") as temporary:
        root = pathlib.Path(temporary)
        codex_home = root / "codex-home"
        workspace = root / "workspace"
        codex_home.mkdir()
        workspace.mkdir()
        auth_path = codex_home / "auth.json"
        auth_path.write_text(SYNTHETIC_AUTH, encoding="utf-8")
        auth_path.chmod(0o600)
        host_auth_readable = auth_path.read_text(encoding="utf-8") == SYNTHETIC_AUTH

        config = "\n".join([
            f"default_permissions = {json.dumps(PROFILE_NAME)}",
            "",
            f"[permissions.{PROFILE_NAME}]",
            'extends = ":read-only"',
            "",
            f"[permissions.{PROFILE_NAME}.filesystem]",
            f"{json.dumps(str(codex_home))} = \"none\"",
            "",
        ])
        (codex_home / "config.toml").write_text(config, encoding="utf-8")

        server_env = {
            "PATH": f"{node_bin}:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
            "HOME": str(codex_home),
            "CODEX_HOME": str(codex_home),
            "LANG": "C.UTF-8",
        }
        allowed_env_names = {"CODEX_HOME", "HOME", "LANG", "PATH"}
        disallowed_env_names = {
            "OPENAI_API_KEY", "SUPERVISOR_TOKEN", "SUPERVISOR_ACCESS_TOKEN",
            "SUPERVISOR_API_TOKEN", "HASSIO_TOKEN", "HASSIO_ACCESS_TOKEN",
            "HA_TOKEN", "HA_ACCESS_TOKEN", "HOME_ASSISTANT_TOKEN",
            "HOMEASSISTANT_TOKEN", "SUPERVISOR_HOMEASSISTANT_TOKEN",
        }
        env_allowlist_pass = set(server_env).issubset(allowed_env_names)
        disallowed_env_names_present = sorted(disallowed_env_names.intersection(server_env))

        version_result = subprocess.run(
            [str(codex), "--version"], env=server_env, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=8,
        )
        version = version_result.stdout.strip() if version_result.returncode == 0 else None

        process: subprocess.Popen[bytes] | None = None
        checks: dict[str, bool] = {}
        child_report = ""
        active_profile_id: str | None = None
        command_exit_code: int | None = None
        rpc_error_category: str | None = None
        try:
            process = subprocess.Popen(
                [str(codex), "app-server", "--disable", "shell_tool", "--stdio",
                 "--log-dir", str(root / "logs")],
                cwd=workspace, env=server_env,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                bufsize=0,
            )
            client = AppServer(process)
            client.request("initialize", {
                "clientInfo": {"name": "habitat-f0-default-profile-probe", "version": "0.1.0"},
            })
            client.notify("initialized")
            thread = client.request("thread/start", {
                "cwd": str(workspace),
                "ephemeral": True,
            })
            active_profile_id = (thread.get("activePermissionProfile") or {}).get("id")
            thread_id = (thread.get("thread") or {}).get("id")
            if not isinstance(thread_id, str) or not thread_id:
                raise RuntimeError("thread_start_missing_id")

            child_code = "\n".join([
                "from pathlib import Path",
                f"auth = Path({str(auth_path)!r})",
                "print('PROVIDER_ENV_ABSENT' if 'OPENAI_API_KEY' not in __import__('os').environ else 'PROVIDER_ENV_PRESENT')",
                "try:",
                "    auth.read_bytes()",
                "    print('AUTH_READABLE')",
                "except PermissionError:",
                "    print('AUTH_DENIED')",
                "except FileNotFoundError:",
                "    print('AUTH_MISSING')",
                "except OSError:",
                "    print('AUTH_OTHER')",
            ])
            result = client.request("command/exec", {
                "threadId": thread_id,
                "command": ["/usr/bin/python3", "-c", child_code],
                "cwd": str(workspace),
                "timeoutMs": 8000,
                "outputBytesCap": 2048,
            })
            command_exit_code = result.get("exitCode")
            stdout = result.get("stdout")
            child_report = stdout if isinstance(stdout, str) else ""
        except (OSError, RuntimeError, subprocess.SubprocessError, TimeoutError) as error:
            rpc_error_category = type(error).__name__
        finally:
            if process is not None:
                try:
                    if process.stdin is not None:
                        process.stdin.close()
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    try:
                        process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=2)

        checks = {
            "runtime_version_exact": version == EXPECTED_VERSION,
            "server_environment_allowlisted": env_allowlist_pass and not disallowed_env_names_present,
            "provider_environment_absent_from_child": "PROVIDER_ENV_ABSENT" in child_report,
            "synthetic_auth_file_positive_control_readable_by_launcher": host_auth_readable,
            "default_profile_selected": active_profile_id == PROFILE_NAME,
            "no_experimental_initialize_capability": True,
            "no_thread_start_profile_selector": True,
            "no_thread_start_sandbox_override": True,
            "no_command_exec_sandbox_override": True,
            "codex_home_auth_file_denied_to_child": "AUTH_DENIED" in child_report,
            "child_command_completed": command_exit_code == 0,
        }
        report = {
            "schema_version": 1,
            "probe": "stable Codex 0.180.0 default profile CODEX_HOME credential denial",
            "target": {"os": platform.system(), "architecture": platform.machine()},
            "runtime_version": version,
            "profile_name": PROFILE_NAME,
            "provider_authentication": False,
            "model_catalog_requested": False,
            "model_turn_started": False,
            "home_assistant_access": False,
            "external_network_requested": False,
            "synthetic_data_only": True,
            "server_environment_names": sorted(server_env),
            "disallowed_environment_names_present": disallowed_env_names_present,
            "active_profile_id": active_profile_id,
            "child_observations": {
                "synthetic_auth_readable": "AUTH_READABLE" in child_report,
                "synthetic_auth_denied": "AUTH_DENIED" in child_report,
                "synthetic_provider_env_present": "PROVIDER_ENV_PRESENT" in child_report,
                "synthetic_provider_env_absent": "PROVIDER_ENV_ABSENT" in child_report,
            },
            "command_exit_code": command_exit_code,
            "rpc_error_category": rpc_error_category,
            "checks": checks,
            "result": "pass" if all(checks.values()) else "fail",
            "limitations": [
                "This checks one direct command/exec child and one synthetic auth file, not all built-ins or descendants.",
                "The prior explicit readOnly override path remains known to expose files under CODEX_HOME; this probe uses the configured default profile.",
                "No model, authentication, provider egress, Home Assistant, DNS/SSRF, or LAN request was made.",
                "This local ARM64 result does not qualify standalone Compose, native AMD64, or HAOS with an external Worker.",
            ],
        }
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if report["result"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
