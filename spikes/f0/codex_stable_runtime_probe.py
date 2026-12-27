#!/usr/bin/env python3
"""Disposable, unauthenticated Codex 0.180.0 App Server startup check."""
from __future__ import annotations

import json
import os
import platform
import re
import secrets
import selectors
import shutil
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

EXPECTED_VERSION = "0.180.0"
NATIVE_PACKAGE_NAME = "@openai/codex-linux-arm64"
PREFIX = Path("/tmp/codex-stable")
HOME = Path("/tmp/f0-home")
CODEX_HOME = Path("/tmp/f0-codex-home")
TMP = Path("/tmp/f0-tmp")
LOGS = Path("/tmp/f0-logs")
PROXY = "http://proxy:3128"


def classify_cli_version_failure(stderr: str) -> dict[str, object]:
    """Return a fixed, path-free failure category; never retain stderr text."""
    diagnostic = stderr.casefold()
    if not diagnostic.strip():
        return {"kind": "empty_stderr"}
    if "error loading shared library" in diagnostic or "cannot open shared object file" in diagnostic:
        return {"kind": "missing_native_runtime_library"}
    if "permission denied" in diagnostic:
        return {"kind": "native_execution_denied"}
    if "unsupported platform" in diagnostic:
        return {"kind": "platform_not_supported"}
    if "exec format error" in diagnostic:
        return {"kind": "exec_format_error"}
    if "illegal instruction" in diagnostic:
        return {"kind": "illegal_instruction"}
    if "cannot find module" in diagnostic or "module_not_found" in diagnostic:
        return {"kind": "missing_node_module"}
    if "no such file or directory" in diagnostic:
        return {"kind": "missing_file_or_directory"}
    code = re.search(r"\bERR_[A-Z0-9_]{1,60}\b", stderr, re.IGNORECASE)
    if code:
        return {"kind": "node_error_code", "code": code.group(0).upper()}
    code = re.search(
        r"\b(?:EACCES|EPERM|ENOENT|ENOTDIR|ENOEXEC|ELIBBAD|ELIBACC|ENOSYS|EINVAL|EIO|ETXTBSY|SIGILL|SIGABRT)\b",
        stderr,
        re.IGNORECASE,
    )
    if code:
        return {"kind": "system_error_code", "code": code.group(0).upper()}
    error_type = re.search(
        r"\b(?:TypeError|RangeError|SyntaxError|ReferenceError|URIError|EvalError)\b",
        stderr,
    )
    if error_type:
        return {"kind": "javascript_exception", "type": error_type.group(0)}
    return {"kind": "unclassified_nonempty_stderr"}


def sanitize_diagnostic_line(stderr: str) -> str:
    """Keep one short error line after removing paths, URLs, emails, and secrets."""
    value = re.sub(r"\x1b\[[0-9;]*m", "", stderr)
    value = re.sub(r"https?://[^\s)]+", "<url>", value, flags=re.IGNORECASE)
    value = re.sub(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", "<email>", value)
    value = re.sub(r"(?<![\w:])/(?:[^/\s:()]+/)*[^/\s:()]+", "<path>", value)
    value = re.sub(
        r"\b(?:bearer|token|password|secret|authorization)\b(?:\s*[:=]\s*|\s+)[^\s,;]+",
        "<redacted>",
        value,
        flags=re.IGNORECASE,
    )
    for line in value.splitlines():
        candidate = line.strip()
        if candidate and not candidate.startswith("at "):
            return candidate[:180]
    return ""


def summarize_initialize_result(value: object) -> dict[str, object]:
    """Record response shape only; discard all server-provided values."""
    if not isinstance(value, dict):
        return {"result_type": type(value).__name__}
    summary: dict[str, object] = {
        "result_type": "object",
        "result_keys": sorted(str(key)[:80] for key in value)[:40],
    }
    summary["contract_fields_present"] = {
        key: isinstance(value.get(key), str) and bool(value.get(key))
        for key in ("userAgent", "platformFamily", "platformOs")
    }
    return summary


def _append_json_lines(buffer: bytearray, messages: list[dict], *, final: bool = False) -> bytearray:
    while b"\n" in buffer:
        line, _, rest = buffer.partition(b"\n")
        buffer = bytearray(rest)
        try:
            value = json.loads(line)
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
        if isinstance(value, dict):
            messages.append(value)
    if final and buffer.strip():
        try:
            value = json.loads(buffer)
        except (UnicodeDecodeError, json.JSONDecodeError):
            pass
        else:
            if isinstance(value, dict):
                messages.append(value)
        buffer.clear()
    return buffer


def run_stdio_initialize_handshake(
    process: subprocess.Popen[bytes], *, timeout: float = 15, shutdown_timeout: float = 15,
) -> dict[str, object]:
    """Send initialize, wait for its response, then send initialized and EOF."""
    if process.stdin is None or process.stdout is None:
        raise RuntimeError("app_server_stdio_pipe_missing")

    initialize_request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "clientInfo": {
                "name": "habitat-f0-stable-runtime-probe",
                "version": "0.1.0",
            },
            "capabilities": {"experimentalApi": True},
        },
    }
    initialized_notification = {
        "jsonrpc": "2.0", "method": "initialized", "params": {},
    }
    process.stdin.write((json.dumps(initialize_request, separators=(",", ":")) + "\n").encode())
    process.stdin.flush()

    selector = selectors.DefaultSelector()
    selector.register(process.stdout, selectors.EVENT_READ)
    buffer = bytearray()
    messages: list[dict] = []
    stdout_bytes = 0
    response: dict | None = None
    started = time.perf_counter()
    deadline = started + timeout
    try:
        while time.monotonic() < deadline:
            ready = selector.select(deadline - time.monotonic())
            if not ready:
                break
            chunk = os.read(process.stdout.fileno(), 4096)
            if not chunk:
                break
            stdout_bytes += len(chunk)
            if stdout_bytes > 1_048_576:
                raise RuntimeError("app_server_stdout_limit_exceeded")
            buffer.extend(chunk)
            previous_count = len(messages)
            buffer = _append_json_lines(buffer, messages)
            for value in messages[previous_count:]:
                if value.get("id") == 1:
                    response = value
                    break
            if response is not None:
                break
    finally:
        selector.close()

    initialize_rpc_ms = round((time.perf_counter() - started) * 1000, 3)
    notification_sent = False
    if isinstance(response, dict) and isinstance(response.get("result"), dict):
        process.stdin.write(
            (json.dumps(initialized_notification, separators=(",", ":")) + "\n").encode()
        )
        process.stdin.flush()
        notification_sent = True
        process.stdin.close()
        process.wait(timeout=shutdown_timeout)
        trailing = process.stdout.read()
        stdout_bytes += len(trailing)
        if stdout_bytes > 1_048_576:
            raise RuntimeError("app_server_stdout_limit_exceeded")
        buffer.extend(trailing)
        _append_json_lines(buffer, messages, final=True)
        process.stdout.close()

    return {
        "messages": messages,
        "initialize_response": response,
        "initialize_rpc_ms": initialize_rpc_ms,
        "stdout_bytes": stdout_bytes,
        "initialized_notification_sent": notification_sent,
    }


def native_package_diagnostics(npm_env: dict[str, str]) -> dict[str, object]:
    """Inspect only the expected Linux ARM64 package and executable metadata."""
    wrapper_manifest = PREFIX / "node_modules/@openai/codex/package.json"
    native_name = NATIVE_PACKAGE_NAME
    native_dir = PREFIX / "node_modules" / "@openai" / "codex-linux-arm64"
    result: dict[str, object] = {
        "platform_package_name": native_name,
        "platform_package_declared": False,
        "platform_package_present": native_dir.is_dir(),
    }
    try:
        wrapper = json.loads(wrapper_manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        result["wrapper_manifest_present"] = False
        return result
    result["wrapper_manifest_present"] = True
    result["wrapper_version"] = str(wrapper.get("version", ""))[:40]
    optional = wrapper.get("optionalDependencies")
    result["platform_package_declared"] = (
        isinstance(optional, dict) and native_name in optional
    )
    requested_version = optional.get(native_name) if isinstance(optional, dict) else None
    if isinstance(requested_version, str):
        result["platform_package_requested_version"] = requested_version[:60]
        metadata_name = native_name
        metadata_version = requested_version
        alias = re.fullmatch(r"npm:(@[^/]+/[^@]+)@([0-9A-Za-z.+_-]{1,60})", requested_version)
        if alias:
            metadata_name, metadata_version = alias.groups()
        elif not re.fullmatch(r"[0-9A-Za-z.+_-]{1,60}", metadata_version):
            metadata_version = ""
        try:
            if not metadata_version:
                raise ValueError("unsupported npm alias form")
            metadata = subprocess.run(
                [
                    "npm", "view", f"{metadata_name}@{metadata_version}",
                    "os", "cpu", "libc", "--json",
                    "--registry=https://registry.npmjs.org",
                    "--fetch-retries=0", "--fetch-timeout=20000",
                ],
                cwd="/tmp", env=npm_env, stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                text=True, timeout=30, check=False,
            )
            result["registry_metadata_exit_code"] = metadata.returncode
            manifest = json.loads(metadata.stdout) if metadata.returncode == 0 else {}
            if isinstance(manifest, dict):
                def values(name: str) -> set[str]:
                    value = manifest.get(name)
                    if isinstance(value, str):
                        return {value.casefold()}
                    if isinstance(value, list):
                        return {item.casefold() for item in value if isinstance(item, str)}
                    return set()

                os_values = values("os")
                cpu_values = values("cpu")
                libc_values = values("libc")
                result["platform_os_constraint"] = (
                    "linux" if "linux" in os_values else "unspecified_or_other"
                )
                result["platform_cpu_constraint"] = (
                    "arm64" if "arm64" in cpu_values else "unspecified_or_other"
                )
                result["platform_libc_constraint"] = (
                    "musl_allowed" if "musl" in libc_values else
                    "glibc_only" if libc_values == {"glibc"} else
                    "unspecified_or_other"
                )
        except (OSError, ValueError, subprocess.TimeoutExpired):
            result["registry_metadata_exit_code"] = "unavailable"
    try:
        native = json.loads((native_dir / "package.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        result["platform_package_manifest_present"] = False
        return result
    result["platform_package_manifest_present"] = True
    result["platform_package_version"] = str(native.get("version", ""))[:60]
    binary = native.get("bin")
    relative_binary = binary if isinstance(binary, str) else (
        binary.get("codex") if isinstance(binary, dict) else None
    )
    if not isinstance(relative_binary, str):
        result["platform_binary_declared"] = False
        return result
    result["platform_binary_declared"] = True
    relative_path = Path(relative_binary)
    if relative_path.is_absolute() or ".." in relative_path.parts:
        result["platform_binary_path_safe"] = False
        return result
    result["platform_binary_path_safe"] = True
    executable = native_dir / relative_path
    result["platform_binary_present"] = executable.is_file()
    if executable.is_file():
        try:
            with executable.open("rb") as handle:
                header = handle.read(20)
        except OSError:
            header = b""
        machine = int.from_bytes(header[18:20], "little") if header[:4] == b"\x7fELF" and len(header) >= 20 else None
        result["platform_binary_elf_machine"] = machine
        result["platform_binary_is_aarch64"] = machine == 183
    return result


def proxy_metrics() -> dict:
    try:
        with urllib.request.urlopen(PROXY + "/metrics", timeout=2) as response:
            value = json.loads(response.read(65536))
        if not isinstance(value, dict):
            return {}
        return {
            str(key): int(count)
            for key, count in value.items()
            if isinstance(key, str)
            and (key in {"allowed", "denied", "connect_error"} or key.startswith(("allowed:", "denied:", "connect_error:")))
            and isinstance(count, int)
        }
    except Exception:
        return {}


def safe_emit(report: dict, exit_code: int) -> int:
    report["proxy_connect_counts"] = proxy_metrics()
    report["denied_connect_destinations"] = sorted(
        key.removeprefix("denied:")
        for key in report["proxy_connect_counts"]
        if key.startswith("denied:")
    )
    print(json.dumps(report, sort_keys=True, indent=2))
    return exit_code


def main() -> int:
    report: dict = {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "probe": "disposable Codex stable 0.180.0 startup and initialize protocol check",
        "target": {"os": platform.system(), "architecture": platform.machine()},
        "requested_package": "@openai/codex@0.180.0",
        "allowed_connect_destination": "registry.npmjs.org:443",
        "authenticated": False,
        "model_selected": False,
        "model_list_called": False,
        "model_turn_started": False,
        "inference": False,
        "home_assistant_access": False,
        "household_data_used": False,
        "project_pin_changed": False,
        "result": "fail",
        "checks": {},
        "metrics": {},
    }
    for path in (PREFIX, HOME, CODEX_HOME, TMP, LOGS):
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
    report["temporary_storage_capacity_bytes"] = shutil.disk_usage(PREFIX).total
    npm_env = {
        "HOME": str(HOME),
        "LANG": "C.UTF-8",
        "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        "TMPDIR": str(TMP),
        "NPM_CONFIG_CACHE": str(TMP / "npm-cache"),
        "NPM_CONFIG_REGISTRY": "https://registry.npmjs.org",
        "NPM_CONFIG_FETCH_RETRIES": "0",
        "NPM_CONFIG_FETCH_TIMEOUT": "20000",
        "HTTPS_PROXY": PROXY,
        "HTTP_PROXY": PROXY,
        "https_proxy": PROXY,
        "http_proxy": PROXY,
        "NO_PROXY": "localhost,127.0.0.1,proxy",
        "no_proxy": "localhost,127.0.0.1,proxy",
    }
    npm_version = subprocess.run(
        ["npm", "--version"], cwd="/tmp", env=npm_env,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, text=True, timeout=10, check=False,
    )
    report["npm_version"] = npm_version.stdout.strip()[:40]
    npm_started = time.perf_counter()
    stage = "package_install"
    try:
        install = subprocess.run(
            ["npm", "install", "--prefix", str(PREFIX), "--no-audit", "--no-fund", "--fetch-retries=0", "--fetch-timeout=20000", "--registry=https://registry.npmjs.org", "@openai/codex@0.180.0"],
            cwd="/tmp", env=npm_env, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            timeout=240, check=False,
        )
        report["checks"]["exact_stable_package_install"] = install.returncode == 0
        report["metrics"]["package_install_ms"] = round((time.perf_counter() - npm_started) * 1000, 3)
        report["temporary_storage_free_bytes_after_install"] = shutil.disk_usage(PREFIX).free
        install_text = f"{install.stdout}\n{install.stderr}".casefold()
        report["npm_optional_dependency_warning"] = (
            "optional" in install_text and any(
                marker in install_text for marker in ("skip", "fail", "omit", "not install")
            )
        )
        install_error = re.search(
            r"\b(?:EBADPLATFORM|E404|ECONNRESET|ENOENT|ETARGET|EAI_AGAIN|ERR_[A-Z0-9_]{1,60})\b",
            install.stdout + "\n" + install.stderr,
            re.IGNORECASE,
        )
        if install_error:
            report["npm_install_error_code"] = install_error.group(0).upper()
        if install.returncode != 0:
            report["package_install_exit_code"] = install.returncode
            report["result"] = "blocked" if any(key.startswith("denied:") for key in proxy_metrics()) else "fail"
            return safe_emit(report, 2)

        codex = PREFIX / "node_modules/.bin/codex"
        report["checks"]["codex_binary_present"] = codex.is_file()
        if not codex.is_file():
            report["error_stage"] = "binary_check"
            return safe_emit(report, 2)
        report["native_package"] = native_package_diagnostics(npm_env)
        entry_mode = codex.stat().st_mode
        report["cli_entrypoint_mode_octal"] = oct(entry_mode & 0o777)
        report["cli_entrypoint_executable"] = os.access(codex, os.X_OK)
        report["tmp_mount_noexec"] = bool(os.statvfs(PREFIX).f_flag & getattr(os, "ST_NOEXEC", 8))
        node_version = subprocess.run(
            ["node", "--version"], cwd="/tmp", env=npm_env,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, timeout=10, check=False,
        )
        report["node_version"] = node_version.stdout.strip()[:40]

        runtime_env = {
            "CODEX_HOME": str(CODEX_HOME),
            "HOME": str(HOME),
            "LANG": "C.UTF-8",
            "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
            "TMPDIR": str(TMP),
        }
        stage = "cli_version"
        version = subprocess.run(
            [str(codex), "--version"], cwd="/tmp", env=runtime_env,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, timeout=15, check=False,
        )
        version_text = version.stdout.strip()[:100]
        report["cli_version"] = version_text
        report["cli_version_exit_code"] = version.returncode
        if version.returncode != 0:
            diagnostic = classify_cli_version_failure(version.stderr)
            report["cli_version_failure_kind"] = diagnostic["kind"]
            report["cli_version_stderr_present"] = bool(version.stderr.strip())
            report["cli_version_stderr_bytes"] = len(version.stderr.encode("utf-8", errors="replace"))
            report["cli_version_stderr_summary"] = sanitize_diagnostic_line(version.stderr)
            if isinstance(diagnostic.get("code"), str):
                report["cli_version_error_code"] = diagnostic["code"]
        report["checks"]["stable_cli_version_matches"] = version.returncode == 0 and version_text.endswith(EXPECTED_VERSION)
        if not report["checks"]["stable_cli_version_matches"]:
            report["error_stage"] = "version_check"
            native_package = report.get("native_package")
            requested_alias = (
                native_package.get("platform_package_requested_version")
                if isinstance(native_package, dict) else None
            )
            package_present = (
                native_package.get("platform_package_present")
                if isinstance(native_package, dict) else None
            )
            if isinstance(requested_alias, str) and requested_alias.startswith("npm:") and not package_present:
                native_dir = PREFIX / "node_modules" / "@openai" / "codex-linux-arm64"
                report["manual_optional_package_free_bytes_before"] = shutil.disk_usage(PREFIX).free
                cache_clean = subprocess.run(
                    ["npm", "cache", "clean", "--force"],
                    cwd="/tmp", env=npm_env, stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    timeout=30, check=False,
                )
                report["manual_optional_package_cache_clean_exit_code"] = cache_clean.returncode
                report["manual_optional_package_free_bytes_after_cache_clean"] = shutil.disk_usage(PREFIX).free
                manual = subprocess.run(
                    [
                        "npm", "install", "--prefix", str(PREFIX), "--no-save",
                        "--ignore-scripts", "--no-audit", "--no-fund", "--json",
                        "--fetch-retries=0", "--fetch-timeout=20000",
                        "--registry=https://registry.npmjs.org",
                        f"{NATIVE_PACKAGE_NAME}@{requested_alias}",
                    ],
                    cwd="/tmp", env=npm_env, stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                    timeout=120, check=False,
                )
                report["manual_optional_package_install_exit_code"] = manual.returncode
                report["manual_optional_package_install_stderr_present"] = bool(manual.stderr.strip())
                report["manual_optional_package_install_stderr_bytes"] = len(
                    manual.stderr.encode("utf-8", errors="replace")
                )
                manual_code = re.search(
                    r"\b(?:EBADPLATFORM|E404|ECONNRESET|ENOENT|ETARGET|EAI_AGAIN|ERESOLVE|EUNSUPPORTEDPROTOCOL|ENOTEMPTY|EEXIST|EINVALIDPACKAGENAME|ERR_[A-Z0-9_]{1,60})\b",
                    manual.stdout + "\n" + manual.stderr,
                    re.IGNORECASE,
                )
                if manual_code:
                    report["manual_optional_package_install_error_code"] = manual_code.group(0).upper()
                report["manual_optional_package_install_stderr_summary"] = sanitize_diagnostic_line(
                    manual.stderr
                )
                report["manual_optional_package_present_after_install"] = native_dir.is_dir()
                retry = subprocess.run(
                    [str(codex), "--version"], cwd="/tmp", env=runtime_env,
                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, text=True, timeout=15, check=False,
                )
                retry_text = retry.stdout.strip()[:100]
                retry_diagnostic = classify_cli_version_failure(retry.stderr)
                report["manual_optional_package_version_exit_code"] = retry.returncode
                report["manual_optional_package_cli_version_matches"] = (
                    retry.returncode == 0 and retry_text.endswith(EXPECTED_VERSION)
                )
                report["manual_optional_package_stderr_kind"] = retry_diagnostic["kind"]
                report["manual_optional_package_stderr_bytes"] = len(
                    retry.stderr.encode("utf-8", errors="replace")
                )
            return safe_emit(report, 2)

        stage = "app_server_stdio_initialize"
        started = time.perf_counter()
        stderr_path = LOGS / "app-server-stderr.log"
        exchange: dict[str, object] | None = None
        app_server: subprocess.Popen[bytes] | None = None
        try:
            with stderr_path.open("wb") as stderr_file:
                app_server = subprocess.Popen(
                    [str(codex), "app-server", "--listen", "stdio://", "--disable", "shell_tool", "--strict-config", "--log-dir", str(LOGS)],
                    cwd="/tmp", env=runtime_env, stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE, stderr=stderr_file, bufsize=0,
                )
                report["metrics"]["app_server_startup_ms"] = round((time.perf_counter() - started) * 1000, 3)
                exchange = run_stdio_initialize_handshake(app_server)
                report["metrics"]["initialize_rpc_ms"] = exchange["initialize_rpc_ms"]
                report["app_server_stdout_bytes"] = exchange["stdout_bytes"]
                messages = exchange["messages"]
                report["app_server_stdout_nonempty_line_count"] = len(messages)
                report["stdio_json_message_count"] = len(messages)
                report["initialized_notification_sent"] = exchange["initialized_notification_sent"]
                initialize_response = exchange["initialize_response"]
                report["checks"]["initialized_notification_sent"] = (
                    exchange["initialized_notification_sent"] is True
                )
                report["checks"]["initialize_response_preceded_notification"] = (
                    isinstance(initialize_response, dict)
                    and exchange["initialized_notification_sent"] is True
                )
                if app_server.poll() is not None:
                    report["app_server_exit_code"] = app_server.returncode
                    report["checks"]["app_server_clean_shutdown"] = app_server.returncode == 0
            stderr = stderr_path.read_text(encoding="utf-8", errors="replace")
            report["app_server_stderr_bytes"] = len(stderr.encode("utf-8", errors="replace"))
            report["app_server_stderr_kind"] = (
                classify_cli_version_failure(stderr)["kind"] if stderr.strip() else "empty"
            )
            report["app_server_stderr_summary"] = sanitize_diagnostic_line(stderr)
            report["stdio_json_message_count"] = len(messages) if exchange else 0
            initialize = (
                initialize_response.get("result")
                if isinstance(initialize_response, dict)
                else None
            )
            report["initialize_response_present"] = isinstance(initialize_response, dict)
            report["initialize_response_error"] = bool(
                isinstance(initialize_response, dict)
                and isinstance(initialize_response.get("error"), dict)
            )
            if isinstance(initialize_response, dict) and isinstance(initialize_response.get("error"), dict):
                code = initialize_response["error"].get("code")
                if isinstance(code, int):
                    report["initialize_response_error_code"] = code
            if isinstance(initialize, dict):
                shape = summarize_initialize_result(initialize)
                report["initialize_response_shape"] = shape
                fields = shape.get("contract_fields_present", {})
                report["checks"]["initialize_response_contract_matches"] = (
                    isinstance(fields, dict) and all(fields.values())
                )
            else:
                report["initialize_response_shape"] = {"result_type": type(initialize).__name__}
                report["checks"]["initialize_response_contract_matches"] = False
            report["checks"]["jsonrpc_initialize_succeeded"] = isinstance(initialize, dict)
            report["checks"]["stdio_protocol_connected"] = (
                app_server is not None and app_server.stdin is not None
                and app_server.stdout is not None
            )
            if app_server is not None and app_server.poll() is not None:
                report["app_server_exit_code"] = app_server.returncode
                report["checks"]["app_server_clean_shutdown"] = app_server.returncode == 0
            report["result"] = "pass" if all(report["checks"].values()) else "fail"
        except Exception as error:
            report["error_stage"] = "app_server_stdio_initialize"
            report["error_kind"] = type(error).__name__
        finally:
            if app_server is not None and app_server.poll() is None:
                app_server.kill()
                app_server.wait(timeout=5)
                report["app_server_exit_code"] = app_server.returncode
                report["checks"]["app_server_clean_shutdown"] = False
            if report["result"] == "pass" and not report["checks"].get("app_server_clean_shutdown"):
                report["result"] = "fail"
    except subprocess.TimeoutExpired:
        report["error_stage"] = "bounded_package_install_timeout"
        report["result"] = "blocked"
        return safe_emit(report, 2)
    except Exception as error:
        report["error_stage"] = stage
        report["error_kind"] = type(error).__name__
        if isinstance(error, OSError):
            report["error_errno"] = error.errno
    return safe_emit(report, 0 if report["result"] == "pass" else 2)


if __name__ == "__main__":
    raise SystemExit(main())
