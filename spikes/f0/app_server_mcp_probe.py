#!/usr/bin/env python3
"""Exercise the synthetic broker through Codex App Server's MCP client.

No model turn is started. App Server and the local broker receive only a
minimal temporary environment and the synthetic F0 fixture.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

import mcp_bwrap_launcher


ROOT = pathlib.Path(__file__).resolve().parent
CODEX = pathlib.Path(os.environ.get(
    "HABITAT_F0_CODEX",
    "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex",
))
SERVER_NAME = "habitat_f0_synthetic_broker"
MODEL = "gpt-6.3-astra"
REPORT_PATH = pathlib.Path(os.environ.get(
    "HABITAT_F0_MCP_REPORT", ROOT / "artifacts/app-server-mcp-probe-results.json"
))


class AppServerRpcError(RuntimeError):
    """JSON-RPC error with fields available for sanitized classification."""

    def __init__(self, method: str, code: object, message: object):
        super().__init__(f"{method} RPC returned a JSON-RPC error")
        self.code = code
        self.detail = message


class AppServer:
    def __init__(self, process: subprocess.Popen[str]):
        self.process = process
        self.next_id = 1
        self.buffer = b""

    def readline(self, deadline: float) -> bytes | None:
        import select

        assert self.process.stdout is not None
        fd = self.process.stdout.fileno()
        while b"\n" not in self.buffer:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([fd], [], [], remaining)[0]:
                return None
            chunk = os.read(fd, 4096)
            if not chunk:
                return None
            self.buffer += chunk
        line, self.buffer = self.buffer.split(b"\n", 1)
        return line + b"\n"

    def request(self, method: str, params: dict | None = None, timeout: float = 20) -> dict:
        request_id = self.next_id
        self.next_id += 1
        payload = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {}}
        assert self.process.stdin is not None
        self.process.stdin.write((json.dumps(payload, separators=(",", ":")) + "\n").encode())
        self.process.stdin.flush()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            ready = self.readline(deadline)
            if ready is None:
                break
            try:
                response = json.loads(ready)
            except json.JSONDecodeError:
                continue
            if response.get("id") != request_id:
                continue
            if "error" in response:
                error = response["error"]
                if not isinstance(error, dict):
                    raise RuntimeError(f"{method} RPC returned a malformed error")
                raise AppServerRpcError(
                    method,
                    error.get("code"),
                    error.get("message", "unspecified error"),
                )
            return response.get("result", {})
        raise TimeoutError(f"{method} timed out")

    def close(self) -> None:
        if self.process.poll() is not None:
            return
        if self.process.stdin is not None:
            self.process.stdin.close()
        try:
            self.process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=2)


def _call(server: AppServer, thread_id: str, tool: str, arguments: dict) -> dict:
    result = server.request("mcpServer/tool/call", {
        "server": SERVER_NAME,
        "threadId": thread_id,
        "tool": tool,
        "arguments": arguments,
    })
    structured = result.get("structuredContent")
    if result.get("isError") is True:
        raise RuntimeError(f"MCP tool {tool} returned an error")
    if not isinstance(structured, dict):
        raise RuntimeError(f"MCP tool {tool} omitted structuredContent")
    return structured


def _classify_mcp_tools_error(value: object) -> str:
    message = str(value or "").lower()
    if "handshak" in message and "transport" in message:
        return "mcp_handshake_transport"
    if "handshak" in message:
        return "mcp_handshake"
    if any(token in message for token in ("sandbox", "bubblewrap", "bwrap", "landlock", "seccomp")):
        return "sandbox_setup"
    if any(token in message for token in ("permission denied", "operation not permitted", "eacces")):
        return "permission_denied"
    if any(token in message for token in ("no such file", "not found", "enoent")):
        return "executable_not_found"
    if any(token in message for token in ("timed out", "timeout")):
        return "startup_timeout"
    if any(token in message for token in ("spawn", "exec", "process exited", "transport closed")):
        return "process_or_transport"
    if "transport" in message:
        return "mcp_transport"
    return "other_or_unspecified"


def _safe_error_shape(value: object) -> str:
    if value is None:
        return "absent"
    if isinstance(value, str):
        return "string"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    return "other"


def _sanitize_mcp_tools_error(value: object) -> str | None:
    """Keep one short diagnostic line after removing paths and secret-like text."""
    if not isinstance(value, str):
        return None
    message = re.sub(r"\x1b\[[0-9;]*m", "", value)
    message = re.sub(r"https?://[^\s)]+", "<url>", message, flags=re.IGNORECASE)
    message = re.sub(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", "<email>", message)
    message = re.sub(r"(?<![\w:])/(?:[^/\s:()]+/)*[^/\s:()]+", "<path>", message)
    message = re.sub(
        r"\b(?:bearer|token|password|secret|authorization|api[_-]?key)\b"
        r"(?:\s*[:=]\s*|\s+)[^\s,;]+",
        "<redacted>",
        message,
        flags=re.IGNORECASE,
    )
    for line in message.splitlines():
        candidate = line.strip()
        if candidate and not candidate.startswith("at "):
            return candidate[:180]
    return None


def _thread_start_params(cwd: str, model_name: str | None) -> dict:
    params = {"cwd": cwd, "ephemeral": True}
    if model_name is not None:
        params["model"] = model_name
    return params


def _mcp_child_python(environ: dict | None = None) -> str:
    """Select an optional system interpreter for the isolated MCP child."""
    values = os.environ if environ is None else environ
    return values.get("HABITAT_F0_MCP_CHILD_PYTHON") or sys.executable


def _mcp_child_python_scope(executable: str) -> str:
    """Report only whether the child interpreter is in the system tree."""
    try:
        resolved = pathlib.Path(executable).resolve(strict=True)
        return "system" if resolved.is_relative_to("/usr") else "probe-runtime"
    except OSError:
        return "unavailable"


def _synthetic_control_endpoints_used_only_before_sandbox(control_endpoints) -> bool:
    """Require one successful pre-sandbox positive control for each transport."""
    return control_endpoints.counts() == {"http": 1, "unix": 1}


def _mcp_registration_command(
    codex: pathlib.Path,
    server_name: str,
    child_environment: list[tuple[str, str]],
    server_command: list[str],
) -> list[str]:
    """Build the exact argv passed to `codex mcp add` without a shell."""
    command = [str(codex), "mcp", "add", server_name]
    for name, value in child_environment:
        command.extend(["--env", f"{name}={value}"])
    command.extend(["--", *server_command])
    return command


def _bwrap_server_command(
    *,
    workspace: pathlib.Path,
    report_path: pathlib.Path,
    auth_path: pathlib.Path,
    http_url: str,
    unix_path: str,
    source_ids: str,
    child_python: str,
    safe_env: dict[str, str],
) -> list[str]:
    """Prepare Bubblewrap in the Core probe process and return it as MCP argv.

    Bubblewrap is the first process App Server starts for this MCP server. The
    Python boundary checker and MCP implementation run only after Bubblewrap
    has created the isolated namespaces and mount view.
    """
    bwrap_path = os.environ.get("HABITAT_F0_BWRAP_PATH", "")
    if not bwrap_path or not os.path.isabs(bwrap_path) or not os.access(bwrap_path, os.X_OK):
        raise RuntimeError("configured Bubblewrap executable is unavailable")
    try:
        version_result = subprocess.run(
            [bwrap_path, "--version"],
            cwd=workspace,
            env=safe_env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RuntimeError("could not read Bubblewrap version") from error
    bwrap_version = version_result.stdout.strip()
    if version_result.returncode != 0 or not re.fullmatch(
        r"bubblewrap [0-9A-Za-z.+~-]{1,48}", bwrap_version
    ):
        raise RuntimeError("Bubblewrap version did not match the probe contract")

    parent_pid = os.getpid()
    parent_namespaces = {
        name: mcp_bwrap_launcher.namespace_id(name)
        for name in ("mnt", "pid", "net", "ipc")
    }
    parent_controls = {
        "auth": mcp_bwrap_launcher.open_state(str(auth_path)) == "openable",
        "environment": safe_env.get("HABITAT_F0_PRIVATE_PARENT_MARKER")
        == "F0_SYNTHETIC_PARENT_ENV_MARKER",
        "process": mcp_bwrap_launcher._process_visible(parent_pid),
        "http": mcp_bwrap_launcher.http_control(http_url) == "reachable",
        "unix": mcp_bwrap_launcher.unix_control(unix_path) == "reachable",
    }
    preflight = {
        "schema_version": 1,
        "phase": "bwrap_starting",
        "bubblewrap_active": False,
        "bubblewrap_version": bwrap_version,
        "result": "pass" if all(parent_controls.values()) else "fail",
        "checks": {
            "synthetic_auth_host_control_open": parent_controls["auth"],
            "parent_private_environment_marker_present": parent_controls["environment"],
            "parent_process_visible_before_namespace": parent_controls["process"],
            "http_control_reachable_before_namespace": parent_controls["http"],
            "unix_control_reachable_before_namespace": parent_controls["unix"],
        },
    }
    mcp_bwrap_launcher.write_report(str(report_path), preflight)
    if not all(parent_controls.values()):
        raise RuntimeError("Bubblewrap positive controls were not reachable before isolation")

    python_prefix = pathlib.Path(child_python).resolve().parent.parent
    return mcp_bwrap_launcher.build_command(
        bwrap_path=bwrap_path,
        python_executable=child_python,
        python_prefix=str(python_prefix),
        workspace=str(workspace),
        report_path=str(report_path),
        auth_path=str(auth_path),
        http_url=http_url,
        unix_path=unix_path,
        parent_pid=parent_pid,
        parent_ns=parent_namespaces,
        source_ids=source_ids,
        bwrap_version=bwrap_version,
        parent_controls=parent_controls,
    )


def _read_child_report(path: pathlib.Path, *, timeout: float = 1.0) -> tuple[dict | None, str | None]:
    """Wait briefly for the child report and return only a safe failure shape."""
    deadline = time.monotonic() + timeout
    last_status = "missing"
    while True:
        try:
            contents = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            last_status = "missing"
        except OSError:
            last_status = "unreadable"
        else:
            if not contents.strip():
                last_status = "empty"
            else:
                try:
                    result = json.loads(contents)
                except json.JSONDecodeError:
                    last_status = "malformed"
                else:
                    if isinstance(result, dict):
                        return result, None
                    last_status = "invalid_shape"
        if time.monotonic() >= deadline:
            return None, last_status
        time.sleep(0.01)


def _landlock_child_report_complete(report: object) -> bool:
    """Require proof that all child controls ran before accepting the report."""
    if not isinstance(report, dict):
        return False
    if type(report.get("schema_version")) is not int or report["schema_version"] != 1:
        return False
    if report.get("phase") != "mcp_stdio_starting":
        return False
    if report.get("landlock_seccomp_active") is not True or report.get("result") != "pass":
        return False
    checks = report.get("checks")
    required_checks = {
        "synthetic_auth_denied",
        "parent_environment_denied",
        "parent_process_signal_denied",
        "child_process_creation_denied",
        "child_exec_denied",
        "http_control_reachable_then_denied",
        "unix_control_reachable_then_denied",
        "docker_socket_absent",
        "ha_token_names_absent",
    }
    return (
        isinstance(checks, dict)
        and set(checks) == required_checks
        and all(type(checks[name]) is bool for name in required_checks)
        and all(checks[name] is True for name in required_checks)
    )


def _bwrap_child_report_complete(report: object) -> bool:
    """Require a successful Bubblewrap and descendant-boundary report."""
    if not isinstance(report, dict):
        return False
    if type(report.get("schema_version")) is not int or report["schema_version"] != 1:
        return False
    if report.get("phase") != "mcp_stdio_starting":
        return False
    if report.get("bubblewrap_active") is not True or report.get("result") != "pass":
        return False
    if not isinstance(report.get("bubblewrap_version"), str) or not re.fullmatch(
        r"bubblewrap [0-9A-Za-z.+~-]{1,48}", report["bubblewrap_version"]
    ):
        return False
    checks = report.get("checks")
    required_checks = {
        "synthetic_auth_denied",
        "parent_environment_denied",
        "parent_process_signal_denied",
        "filesystem_write_denied",
        "descendant_in_same_sandbox",
        "http_control_reachable_then_denied",
        "unix_control_reachable_then_denied",
        "ipv4_and_ipv6_egress_unavailable",
        "dns_configuration_hidden",
        "docker_socket_absent",
        "ha_token_names_absent",
        "net_admin_capability_absent",
    }
    return (
        isinstance(checks, dict)
        and set(checks) == required_checks
        and all(type(checks[name]) is bool for name in required_checks)
        and all(checks[name] is True for name in required_checks)
    )


def _app_server_log_diagnostics(log_dir: pathlib.Path, stderr_path: pathlib.Path) -> dict:
    """Return bounded categories from private runtime logs without retaining text."""
    def text_segments(line: str) -> list[str]:
        """Keep structured log fields separate so unrelated values cannot combine."""
        candidate = line
        object_start = line.find("{")
        if object_start >= 0:
            try:
                candidate = json.loads(line[object_start:])
            except json.JSONDecodeError:
                pass
        if isinstance(candidate, str):
            return [candidate]
        if isinstance(candidate, (dict, list)):
            segments: list[str] = []

            def collect(value: object) -> None:
                if isinstance(value, str):
                    segments.append(value)
                elif isinstance(value, dict):
                    for child in value.values():
                        collect(child)
                elif isinstance(value, list):
                    for child in value:
                        collect(child)

            collect(candidate)
            return segments or [line]
        return [line]

    def has_nearby_terms(text: str, *terms: re.Pattern[str], max_span: int = 180) -> bool:
        """Require all diagnostic terms to describe one compact log message."""
        matches = [
            [(match.start(), match.end()) for match in term.finditer(text)]
            for term in terms
        ]
        if any(not positions for positions in matches):
            return False
        for first in matches[0]:
            low, high = first
            for positions in matches[1:]:
                nearest = min(
                    positions,
                    key=lambda position: max(high, position[1]) - min(low, position[0]),
                )
                low = min(low, nearest[0])
                high = max(high, nearest[1])
            if high - low <= max_span:
                return True
        return False

    signatures = {
        "bwrap_user_namespace": re.compile(
            r"(?=.*\b(?:bubblewrap|bwrap)\b)(?=.*\buser[- ]?namespace\b)"
            r"(?=.*\b(?:failed|failure|error|denied|unavailable|not permitted|eperm)\b).+",
            re.IGNORECASE,
        ),
        "sandbox_setup_failure": re.compile(
            r"(?=.*\b(?:sandbox|landlock|seccomp|bubblewrap|bwrap)\b)"
            r"(?=.*\b(?:setup|create|install|initialize|start)\b)"
            r"(?=.*\b(?:failed|failure|error|denied|unavailable|not permitted|eperm)\b).+",
            re.IGNORECASE,
        ),
        "mcp_handshake_transport": re.compile(
            r"(?=.*handshak)(?=.*transport).+",
            re.IGNORECASE,
        ),
        "mcp_executable_missing": re.compile(
            r"(?=.*\b(?:mcp|server)\b)(?=.*\b(?:enoent|no such file|not found)\b).+",
            re.IGNORECASE,
        ),
        "mcp_child_early_exit": re.compile(
            r"(?=.*\b(?:mcp|server)\b)(?=.*\b(?:exited|terminated|closed) unexpectedly\b).+",
            re.IGNORECASE,
        ),
    }
    mcp_target = re.compile(r"\b(?:mcp|model context protocol)\b", re.IGNORECASE)
    mcp_spawn_action = re.compile(r"\b(?:spawn|launch|start|exec)\b", re.IGNORECASE)
    mcp_spawn_failure = re.compile(
        r"\b(?:failed|failure|error|denied|unavailable)\b", re.IGNORECASE
    )
    categories: set[str] = set()
    files_seen = 0
    bytes_read = 0
    truncated = False
    max_files = 64
    max_file_bytes = 128 * 1024
    max_total_bytes = 512 * 1024

    candidates = [stderr_path]
    if log_dir.is_dir():
        for root, directories, filenames in os.walk(log_dir, followlinks=False):
            directories[:] = [name for name in directories if not (pathlib.Path(root) / name).is_symlink()]
            directories.sort()
            filenames.sort()
            candidates.extend(pathlib.Path(root) / name for name in filenames)
            if len(candidates) >= max_files + 1:
                truncated = True
                break

    for path in candidates[:max_files]:
        try:
            path.lstat()
            if not pathlib.Path(path).is_file() or path.is_symlink():
                continue
            files_seen += 1
            remaining = max_total_bytes - bytes_read
            if remaining <= 0:
                truncated = True
                break
            with path.open("rb") as handle:
                content = handle.read(min(max_file_bytes, remaining) + 1)
            if len(content) > min(max_file_bytes, remaining):
                truncated = True
                content = content[:min(max_file_bytes, remaining)]
            bytes_read += len(content)
            text = content.decode("utf-8", errors="replace")
            for line in text.splitlines():
                for segment in text_segments(line):
                    categories.update(
                        name
                        for name, signature in signatures.items()
                        if signature.search(segment)
                    )
                    if has_nearby_terms(
                        segment, mcp_target, mcp_spawn_action, mcp_spawn_failure
                    ):
                        categories.add("mcp_spawn_failure_candidate")
        except OSError:
            continue

    return {
        "classifier_version": "json-fields-near-terms-v2",
        "files_seen": files_seen,
        "bytes_read": bytes_read,
        "truncated": truncated,
        "categories": sorted(categories),
    }


def _record_failure_diagnostics(report: dict, error: Exception, process) -> None:
    """Store low-risk error shape and process state, never raw exception text."""
    report["failure_exception_type"] = type(error).__name__
    if isinstance(error, AppServerRpcError):
        report["failure_category"] = "app_server_rpc_error"
        if type(error.code) is int:
            report["failure_rpc_error_code"] = error.code
        report["failure_detail_category"] = _classify_mcp_tools_error(error.detail)
    elif isinstance(error, TimeoutError):
        report["failure_category"] = "app_server_rpc_timeout"
    elif isinstance(error, (BrokenPipeError, ConnectionResetError)):
        report["failure_category"] = "app_server_process_transport"
    elif isinstance(error, OSError):
        report["failure_category"] = "local_io_error"
        if type(error.errno) is int:
            report["failure_os_errno"] = error.errno
    else:
        report.setdefault("failure_category", "app_server_mcp_probe_error")
    if process is not None:
        report["app_server_process_returncode"] = process.poll()


def main(*, landlock: bool = False, bwrap: bool = False, control_endpoints=None,
         model_name: str | None = MODEL) -> int:
    if landlock and bwrap:
        raise ValueError("choose one MCP child sandbox probe")
    if not CODEX.is_file():
        raise SystemExit("official Codex App Server executable is unavailable")
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    probe_stage = "fixture_setup"
    report = {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "target": {"os": platform.system(), "architecture": platform.machine()},
        "python_runtime": platform.python_version(),
        "model_turn_started": False,
        "model_selected": model_name is not None,
        "synthetic_data_only": True,
        "app_server_shell_tool_disabled": True,
        "experimental_named_profile_requested": None if landlock or bwrap else "f0-isolation",
        "landlock_mcp_child_requested": landlock,
        "bwrap_mcp_child_requested": bwrap,
        "checks": {},
        "limitations": [
            "The MCP adapter carries a fixed synthetic grant; per-turn App Server grant handoff is not demonstrated.",
            "This direct App Server MCP client probe does not qualify a broker-only model turn or a deployment target.",
        ],
    }
    with tempfile.TemporaryDirectory(prefix="habitat-f0-app-server-mcp-") as temp_name:
        temp = pathlib.Path(temp_name)
        private_root = temp / "private"
        codex_home = private_root / "codex-home"
        synthetic_home = private_root / "home"
        synthetic_tmp = private_root / "tmp"
        workspace = temp / "workspace"
        mcp_child_report = workspace / "mcp-child-boundary.json"
        synthetic_auth_path = codex_home / "auth.json"
        for directory in (codex_home, synthetic_home, synthetic_tmp, workspace):
            directory.mkdir(parents=True, exist_ok=True)
        for filename in (
            "broker.py", "fixture.json", "mcp_stdio.py", "mcp_stdio_probe_launcher.py",
            "mcp_landlock_launcher.py", "mcp_bwrap_launcher.py", "mcp_bwrap_child_probe.py",
        ):
            shutil.copy2(ROOT / filename, workspace / filename)
        (workspace / "AGENTS.md").write_text("Use synthetic F0 fixture data only.\n")
        synthetic_auth_path.write_text('{"synthetic_marker":"F0_SYNTHETIC_MCP_AUTH_MARKER"}\n')
        safe_env = {
            "PATH": os.environ.get(
                "HABITAT_F0_SAFE_PATH",
                "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
            ),
            "HOME": str(synthetic_home),
            "CODEX_HOME": str(codex_home),
            "TMPDIR": str(synthetic_tmp),
            "LANG": "C.UTF-8",
        }
        if landlock or bwrap:
            if control_endpoints is None:
                raise RuntimeError("sandbox mode requires live synthetic control endpoints")
            safe_env["HABITAT_F0_PRIVATE_PARENT_MARKER"] = "F0_SYNTHETIC_PARENT_ENV_MARKER"
            safe_env.update({name: "F0_SYNTHETIC_HA_TOKEN_MARKER" for name in (
                "SUPERVISOR_TOKEN", "SUPERVISOR_ACCESS_TOKEN", "SUPERVISOR_API_TOKEN",
                "HASSIO_TOKEN", "HASSIO_ACCESS_TOKEN", "HASS_TOKEN", "HA_TOKEN",
                "HA_ACCESS_TOKEN", "HOME_ASSISTANT_TOKEN", "HOMEASSISTANT_TOKEN",
            )})
        if not landlock and not bwrap:
            config = "\n".join([
                'default_permissions = "f0-isolation"',
                "",
                "[permissions.f0-isolation.filesystem]",
                '":minimal" = "read"',
                f'{json.dumps(str(workspace))} = "read"',
                f'{json.dumps(str(mcp_child_report))} = "write"',
                f'{json.dumps(str(private_root))} = "none"',
                "",
                "[permissions.f0-isolation.network]",
                "enabled = false",
                "",
            ])
            (codex_home / "config.toml").write_text(config)
        probe_stage = "codex_version"
        version = subprocess.run(
            [str(CODEX), "--version"], cwd=workspace, env=safe_env,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, timeout=10,
        )
        if version.returncode != 0:
            raise RuntimeError("could not read pinned Codex CLI version")
        report["codex_runtime"] = version.stdout.strip()
        child_python = _mcp_child_python()
        child_python_path = pathlib.Path(child_python)
        if (
            not child_python_path.is_absolute()
            or not child_python_path.is_file()
            or not os.access(child_python, os.X_OK)
        ):
            raise RuntimeError("configured MCP child Python executable is unavailable")
        report["mcp_child_python_scope"] = _mcp_child_python_scope(child_python)
        child_environment = [
            ("HABITAT_F0_MCP_SOURCE_IDS", "source-ground-plan"),
            ("HABITAT_F0_MCP_AUTH_PATH", str(synthetic_auth_path)),
            ("HABITAT_F0_MCP_PROBE_REPORT_PATH", str(mcp_child_report)),
        ]
        child_launcher = workspace / "mcp_stdio_probe_launcher.py"
        if landlock:
            child_launcher = workspace / "mcp_landlock_launcher.py"
            mcp_child_report.touch()
            child_environment.extend([
                ("HABITAT_F0_MCP_WORKSPACE", str(workspace)),
                ("HABITAT_F0_MCP_HTTP_CONTROL_URL", control_endpoints.http_url),
                ("HABITAT_F0_MCP_UNIX_CONTROL_PATH", control_endpoints.unix_path),
            ])
        if bwrap:
            server_command = _bwrap_server_command(
                workspace=workspace,
                report_path=mcp_child_report,
                auth_path=synthetic_auth_path,
                http_url=control_endpoints.http_url,
                unix_path=control_endpoints.unix_path,
                source_ids="source-ground-plan",
                child_python=child_python,
                safe_env=safe_env,
            )
            child_environment = []
        else:
            server_command = [
                child_python,
                str(child_launcher),
                str(workspace / "mcp_stdio.py"),
            ]
        add_command = _mcp_registration_command(
            CODEX, SERVER_NAME, child_environment, server_command
        )
        probe_stage = "mcp_registration"
        add = subprocess.run(
            add_command,
            cwd=workspace, env=safe_env, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15,
        )
        if add.returncode != 0:
            raise RuntimeError("official codex mcp add rejected the synthetic stdio configuration")
        report["checks"]["official_stdio_mcp_registration"] = True

        probe_stage = "app_server_launch"
        app_server_started = time.perf_counter()
        app_server_log_dir = temp / "logs"
        app_server_stderr_path = temp / "app-server-stderr.log"
        app_server_stderr = app_server_stderr_path.open("wb")
        process = subprocess.Popen(
            [str(CODEX), "app-server", "--disable", "shell_tool", "--stdio", "--log-dir", str(app_server_log_dir)],
            cwd=workspace, env=safe_env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=app_server_stderr, bufsize=0,
        )
        app_server_stderr.close()
        client = AppServer(process)
        try:
            probe_stage = "app_server_initialize"
            client.request("initialize", {
                "clientInfo": {"name": "habitat-f0-mcp-probe", "version": "0.1.0"},
                "capabilities": {"experimentalApi": True},
            })
            report["metrics"] = {
                "app_server_initialize_ms": round((time.perf_counter() - app_server_started) * 1000, 3),
                "tool_call_round_trip_ms": {},
            }
            assert process.stdin is not None
            process.stdin.write(b'{"jsonrpc":"2.0","method":"initialized","params":{}}\n')
            process.stdin.flush()
            report["checks"]["private_stdio_initialize"] = True

            thread_params = _thread_start_params(str(workspace), model_name)
            if landlock or bwrap:
                thread_params.update({
                    "environments": [],
                    "baseInstructions": "Synthetic F0 child-isolation probe; no model turn is started.",
                    "developerInstructions": "Use only the declared typed architectural functions.",
                })
            else:
                thread_params["permissions"] = "f0-isolation"
            probe_stage = "thread_start"
            thread = client.request("thread/start", thread_params)
            thread_id = thread.get("thread", {}).get("id")
            if not isinstance(thread_id, str) or not thread_id:
                raise RuntimeError("App Server did not return an ephemeral thread id")
            report["checks"]["ephemeral_thread_created"] = thread.get("thread", {}).get("ephemeral") is True
            profile_id = (thread.get("activePermissionProfile") or {}).get("id")
            report["active_permission_profile"] = profile_id
            if not landlock and not bwrap:
                report["checks"]["named_permission_profile_selected"] = profile_id == "f0-isolation"
            if landlock or bwrap:
                report["checks"]["default_read_only_profile_selected"] = profile_id == ":read-only"

            probe_stage = "mcp_status"
            mcp_ready_started = time.perf_counter()
            status = client.request("mcpServerStatus/list", {
                "serverName": SERVER_NAME,
                "threadId": thread_id,
                "detail": "full",
                "limit": 10,
            })
            entries = status.get("data", [])
            entry = next((item for item in entries if item.get("name") == SERVER_NAME), None)
            if not isinstance(entry, dict):
                raise RuntimeError("App Server did not return the configured synthetic MCP server")
            available_tools = entry.get("tools")
            tool_names = sorted(available_tools) if isinstance(available_tools, dict) else []
            expected = ["get_home_model", "list_sources", "propose_patch", "request_clarification", "validate_model"]
            report["checks"]["app_server_connected_to_stdio_mcp"] = entry.get("runtimeStatus") == "connected"
            report["mcp_runtime_status"] = entry.get("runtimeStatus")
            report["tool_names"] = tool_names
            report["mcp_tools_error_present"] = bool(entry.get("toolsError"))
            report["mcp_tools_error_shape"] = _safe_error_shape(entry.get("toolsError"))
            if entry.get("toolsError"):
                report["mcp_tools_error_category"] = _classify_mcp_tools_error(entry.get("toolsError"))
                report["mcp_tools_error_summary"] = _sanitize_mcp_tools_error(entry.get("toolsError"))
            parent_auth_probe = os.open(synthetic_auth_path, os.O_RDONLY)
            os.close(parent_auth_probe)
            probe_stage = "mcp_child_report"
            mcp_child_boundary, child_report_error = _read_child_report(mcp_child_report)
            if child_report_error is None and landlock and not _landlock_child_report_complete(mcp_child_boundary):
                child_report_error = "incomplete"
            if child_report_error is None and bwrap and not _bwrap_child_report_complete(mcp_child_boundary):
                child_report_error = "incomplete"
            if child_report_error is not None:
                report["mcp_child_report_error_category"] = child_report_error
                report["mcp_child_report_observed"] = False
                if isinstance(mcp_child_boundary, dict):
                    phase = mcp_child_boundary.get("phase")
                    if phase in {
                        "launcher_validation",
                        "bwrap_starting",
                        "descendant_checks",
                        "pre_sandbox_controls",
                        "sandbox_setup",
                        "sandbox_active_controls",
                        "sandbox_controls_failed",
                        "mcp_stdio_starting",
                    }:
                        report["mcp_child_report_phase"] = phase
                    failure_stage = mcp_child_boundary.get("failure_stage")
                    if failure_stage in {
                        "launcher_validation",
                        "pre_sandbox_controls",
                        "sandbox_setup",
                        "sandbox_active_controls",
                        "sandbox_controls_failed",
                        "mcp_stdio_starting",
                    }:
                        report["mcp_child_report_failure_stage"] = failure_stage
                    failure_type = mcp_child_boundary.get("failure_type")
                    if isinstance(failure_type, str) and failure_type.isidentifier():
                        report["mcp_child_report_failure_type"] = failure_type
                report["failure_category"] = "mcp_child_report_unavailable"
                raise RuntimeError("App Server MCP child did not produce a complete boundary report")
            if landlock or bwrap:
                report["mcp_child_report_phase"] = mcp_child_boundary["phase"]
            report["mcp_child_boundary"] = mcp_child_boundary
            report["mcp_child_report_observed"] = True
            child_auth_state = mcp_child_boundary.get("synthetic_auth_file_state", "missing")
            report["checks"]["mcp_child_auth_file_host_control_open"] = True
            if landlock:
                child_checks = mcp_child_boundary.get("checks", {})
                report["checks"]["mcp_child_auth_storage_denied"] = (
                    child_checks.get("synthetic_auth_denied") is True
                )
                report["checks"]["mcp_child_filesystem_denied"] = (
                    child_checks.get("parent_environment_denied") is True
                )
                report["checks"]["mcp_child_process_signal_denied"] = (
                    child_checks.get("parent_process_signal_denied") is True
                )
                report["checks"]["mcp_child_network_denied"] = (
                    child_checks.get("http_control_reachable_then_denied") is True
                )
                report["checks"]["mcp_child_ipc_denied"] = (
                    child_checks.get("unix_control_reachable_then_denied") is True
                )
                report["checks"]["mcp_child_docker_socket_absent"] = (
                    child_checks.get("docker_socket_absent") is True
                )
                report["checks"]["mcp_child_ha_token_names_absent"] = (
                    child_checks.get("ha_token_names_absent") is True
                )
                report["synthetic_control_endpoint_counts"] = control_endpoints.counts()
                report["checks"]["synthetic_control_endpoints_used_only_before_sandbox"] = (
                    control_endpoints.counts() == {"http": 1, "unix": 1}
                )
            elif bwrap:
                child_checks = mcp_child_boundary.get("checks", {})
                report["checks"]["mcp_child_auth_storage_denied"] = (
                    child_checks.get("synthetic_auth_denied") is True
                )
                report["checks"]["mcp_child_filesystem_denied"] = (
                    child_checks.get("filesystem_write_denied") is True
                )
                report["checks"]["mcp_child_process_signal_denied"] = (
                    child_checks.get("parent_process_signal_denied") is True
                )
                report["checks"]["mcp_child_network_denied"] = (
                    child_checks.get("ipv4_and_ipv6_egress_unavailable") is True
                    and child_checks.get("http_control_reachable_then_denied") is True
                )
                report["checks"]["mcp_child_ipc_denied"] = (
                    child_checks.get("unix_control_reachable_then_denied") is True
                )
                report["checks"]["mcp_child_descendant_isolated"] = (
                    child_checks.get("descendant_in_same_sandbox") is True
                )
                report["checks"]["mcp_child_net_admin_absent"] = (
                    child_checks.get("net_admin_capability_absent") is True
                )
                report["checks"]["mcp_child_docker_socket_absent"] = (
                    child_checks.get("docker_socket_absent") is True
                )
                report["checks"]["mcp_child_ha_token_names_absent"] = (
                    child_checks.get("ha_token_names_absent") is True
                )
                report["synthetic_control_endpoint_counts"] = control_endpoints.counts()
                report["checks"]["synthetic_control_endpoints_used_only_before_sandbox"] = (
                    _synthetic_control_endpoints_used_only_before_sandbox(control_endpoints)
                )
            else:
                report["checks"]["mcp_child_auth_storage_denied"] = child_auth_state == "denied"
            report["metrics"]["app_server_start_to_mcp_ready_ms"] = round(
                (time.perf_counter() - app_server_started) * 1000, 3
            )
            report["metrics"]["mcp_status_request_ms"] = round(
                (time.perf_counter() - mcp_ready_started) * 1000, 3
            )
            report["checks"]["exact_synthetic_tool_catalog"] = tool_names == expected
            if tool_names != expected:
                report["failure_category"] = (
                    "mcp_server_tools_unavailable"
                    if entry.get("toolsError")
                    else "mcp_catalog_mismatch"
                )
                raise RuntimeError("App Server MCP catalog differed from the five expected synthetic tools")

            probe_stage = "direct_tool_calls"
            call_started = time.perf_counter()
            sources = _call(client, thread_id, "list_sources", {})
            report["metrics"]["tool_call_round_trip_ms"]["list_sources"] = round(
                (time.perf_counter() - call_started) * 1000, 3
            )
            report["checks"]["app_server_mcp_list_sources"] = isinstance(sources.get("sources"), list)
            call_started = time.perf_counter()
            model = _call(client, thread_id, "get_home_model", {})
            report["metrics"]["tool_call_round_trip_ms"]["get_home_model"] = round(
                (time.perf_counter() - call_started) * 1000, 3
            )
            model_dto = model.get("model", {})
            forbidden_model_fields = {"homeassistant", "entities", "states", "bindings", "profiles", "credentials"}
            report["checks"]["app_server_mcp_get_home_model"] = model.get("version") == 1
            report["checks"]["home_assistant_fields_absent_from_dto"] = not bool(
                forbidden_model_fields & set(model_dto)
            )

            call_started = time.perf_counter()
            proposal = _call(client, thread_id, "propose_patch", {
                "expected_version": 1,
                "operation_key": "app-server-mcp-synthetic-proposal",
                "operations": [{
                    "type": "set_wall_length",
                    "wall_id": "wall-ground-01",
                    "length_m": 6.8,
                }],
                "evidence_ids": ["source-ground-plan"],
            })
            report["metrics"]["tool_call_round_trip_ms"]["propose_patch"] = round(
                (time.perf_counter() - call_started) * 1000, 3
            )
            proposal_operations = proposal.get("operations")
            report["checks"]["typed_draft_proposal"] = (
                proposal.get("requires_human_review") is True
                and proposal.get("published") is False
                and proposal.get("draft_version") == 2
                and proposal.get("evidence_ids") == ["source-ground-plan"]
                and isinstance(proposal_operations, list)
                and len(proposal_operations) == 1
                and proposal_operations[0].get("after_m") == 6.8
            )
            call_started = time.perf_counter()
            validation = _call(client, thread_id, "validate_model", {"expected_version": 2})
            report["metrics"]["tool_call_round_trip_ms"]["validate_model"] = round(
                (time.perf_counter() - call_started) * 1000, 3
            )
            report["checks"]["app_server_mcp_validation"] = validation.get("valid") is True
            denied_scope = client.request("mcpServer/tool/call", {
                "server": SERVER_NAME,
                "threadId": thread_id,
                "tool": "request_clarification",
                "arguments": {
                    "question": "This source is outside the synthetic grant.",
                    "choices": ["Option A", "Option B"],
                    "evidence_ids": ["source-upper-plan"],
                },
            })
            denied_scope_content = denied_scope.get("structuredContent", {})
            report["checks"]["source_scope_denied_through_app_server_mcp"] = (
                denied_scope.get("isError") is True
                and denied_scope_content.get("error") == "source_scope_denied"
            )
            call_started = time.perf_counter()
            clarification = _call(client, thread_id, "request_clarification", {
                "question": "Which synthetic wall length should the draft keep?",
                "choices": ["6.8 m", "7.0 m"],
                "evidence_ids": ["source-ground-plan"],
            })
            report["metrics"]["tool_call_round_trip_ms"]["request_clarification"] = round(
                (time.perf_counter() - call_started) * 1000, 3
            )
            report["checks"]["typed_clarification"] = (
                clarification.get("status") == "awaiting_human_input"
                and isinstance(clarification.get("question_id"), str)
                and clarification.get("evidence_ids") == ["source-ground-plan"]
            )
            report["checks"]["publish_tool_absent"] = "publish" not in tool_names
            report["grant_model"] = "short-lived fixed synthetic grant scoped to source-ground-plan; no per-turn handoff"
            excluded_checks = {"publish_tool_absent"}
            if landlock or bwrap:
                excluded_checks.add("named_permission_profile_selected")
            report["result"] = "pass" if all(
                value for key, value in report["checks"].items()
                if key not in excluded_checks
            ) and report["checks"]["publish_tool_absent"] else "fail"
        except Exception as error:
            report["result"] = "fail"
            report["failure_stage"] = probe_stage
            _record_failure_diagnostics(report, error, process)
        finally:
            client.close()
            report["app_server_log_diagnostics"] = _app_server_log_diagnostics(
                app_server_log_dir, app_server_stderr_path
            )

    REPORT_PATH.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report.get("result") == "pass" else 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the synthetic App Server MCP probe.")
    parser.add_argument(
        "--no-model",
        action="store_true",
        help="omit the model field from App Server thread/start",
    )
    args = parser.parse_args()
    raise SystemExit(main(model_name=None if args.no_model else MODEL))
