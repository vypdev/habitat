#!/usr/bin/env python3
"""Disposable, unauthenticated Codex 0.180.0 App Server startup check."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import platform
import secrets
import socket
import struct
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

EXPECTED_VERSION = "0.180.0"
PREFIX = Path("/tmp/codex-stable")
HOME = Path("/tmp/f0-home")
CODEX_HOME = Path("/tmp/f0-codex-home")
TMP = Path("/tmp/f0-tmp")
LOGS = Path("/tmp/f0-logs")
PROXY = "http://proxy:3128"


def read_exact(sock: socket.socket, length: int) -> bytes:
    chunks = bytearray()
    while len(chunks) < length:
        part = sock.recv(length - len(chunks))
        if not part:
            raise ConnectionError("App Server closed the WebSocket")
        chunks.extend(part)
    return bytes(chunks)


def send_frame(sock: socket.socket, opcode: int, payload: bytes) -> None:
    mask = secrets.token_bytes(4)
    size = len(payload)
    header = bytearray([0x80 | opcode])
    if size < 126:
        header.append(0x80 | size)
    elif size <= 0xFFFF:
        header.append(0x80 | 126)
        header.extend(struct.pack("!H", size))
    else:
        header.append(0x80 | 127)
        header.extend(struct.pack("!Q", size))
    masked = bytes(value ^ mask[index % 4] for index, value in enumerate(payload))
    sock.sendall(bytes(header) + mask + masked)


def websocket_connect(host: str, port: int) -> socket.socket:
    sock = socket.create_connection((host, port), timeout=3)
    key = base64.b64encode(secrets.token_bytes(16)).decode("ascii")
    request = "\r\n".join([
        "GET / HTTP/1.1", f"Host: {host}:{port}", "Upgrade: websocket",
        "Connection: Upgrade", f"Sec-WebSocket-Key: {key}",
        "Sec-WebSocket-Version: 13", "", "",
    ])
    sock.sendall(request.encode("ascii"))
    response = bytearray()
    while b"\r\n\r\n" not in response and len(response) <= 16_384:
        block = sock.recv(1)
        if not block:
            break
        response.extend(block)
    lines = bytes(response).decode("latin-1", errors="replace").split("\r\n")
    if not lines or not lines[0].startswith("HTTP/1.1 101"):
        sock.close()
        raise ConnectionError("App Server WebSocket handshake failed")
    headers = {}
    for line in lines[1:]:
        if ":" in line:
            name, value = line.split(":", 1)
            headers[name.lower().strip()] = value.strip()
    expected = base64.b64encode(
        hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
    ).decode("ascii")
    if headers.get("sec-websocket-accept") != expected:
        sock.close()
        raise ConnectionError("App Server WebSocket accept header failed validation")
    return sock


class WebSocketJsonRpc:
    def __init__(self, sock: socket.socket):
        self.sock = sock
        self.pending: list[dict] = []
        self.next_id = 1

    def send(self, value: dict) -> None:
        send_frame(self.sock, 1, json.dumps(value, separators=(",", ":")).encode("utf-8"))

    def receive(self) -> dict:
        while True:
            first, second = read_exact(self.sock, 2)
            opcode, size = first & 0x0F, second & 0x7F
            if size == 126:
                size = struct.unpack("!H", read_exact(self.sock, 2))[0]
            elif size == 127:
                size = struct.unpack("!Q", read_exact(self.sock, 8))[0]
            mask = read_exact(self.sock, 4) if second & 0x80 else None
            payload = read_exact(self.sock, size)
            if mask is not None:
                payload = bytes(value ^ mask[index % 4] for index, value in enumerate(payload))
            if opcode == 8:
                raise ConnectionError("App Server closed the WebSocket")
            if opcode == 9:
                send_frame(self.sock, 10, payload)
                continue
            if opcode != 1:
                continue
            value = json.loads(payload.decode("utf-8"))
            if isinstance(value, dict):
                return value

    def request(self, method: str, params: dict) -> dict:
        request_id = self.next_id
        self.next_id += 1
        self.send({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params})
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            message = self.receive()
            if message.get("id") == request_id:
                if isinstance(message.get("error"), dict):
                    raise RuntimeError(f"App Server rejected {method}")
                result = message.get("result")
                if not isinstance(result, dict):
                    raise RuntimeError("App Server returned no JSON-RPC result")
                return result
            if isinstance(message.get("method"), str) and "id" in message:
                self.send({"jsonrpc": "2.0", "id": message["id"], "error": {"code": -32601, "message": "no-model startup probe"}})
        raise TimeoutError("App Server initialize timed out")

    def notify(self, method: str, params: dict) -> None:
        self.send({"jsonrpc": "2.0", "method": method, "params": params})

    def close(self) -> None:
        try:
            send_frame(self.sock, 8, struct.pack("!H", 1000))
        except OSError:
            pass
        self.sock.close()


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
    npm_started = time.perf_counter()
    stage = "package_install"
    try:
        install = subprocess.run(
            ["npm", "install", "--prefix", str(PREFIX), "--no-audit", "--no-fund", "--fetch-retries=0", "--fetch-timeout=20000", "--registry=https://registry.npmjs.org", "@openai/codex@0.180.0"],
            cwd="/tmp", env=npm_env, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=240, check=False,
        )
        report["checks"]["exact_stable_package_install"] = install.returncode == 0
        report["metrics"]["package_install_ms"] = round((time.perf_counter() - npm_started) * 1000, 3)
        if install.returncode != 0:
            report["package_install_exit_code"] = install.returncode
            report["result"] = "blocked" if any(key.startswith("denied:") for key in proxy_metrics()) else "fail"
            return safe_emit(report, 2)

        codex = PREFIX / "node_modules/.bin/codex"
        report["checks"]["codex_binary_present"] = codex.is_file()
        if not codex.is_file():
            report["error_stage"] = "binary_check"
            return safe_emit(report, 2)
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
            diagnostic = version.stderr.lower()
            if "error loading shared library" in diagnostic or "cannot open shared object file" in diagnostic:
                report["cli_version_failure_kind"] = "missing_native_runtime_library"
            elif "permission denied" in diagnostic:
                report["cli_version_failure_kind"] = "native_execution_denied"
            elif "unsupported platform" in diagnostic:
                report["cli_version_failure_kind"] = "platform_not_supported"
            else:
                report["cli_version_failure_kind"] = "unclassified_nonzero_exit"
        report["checks"]["stable_cli_version_matches"] = version.returncode == 0 and version_text.endswith(EXPECTED_VERSION)
        if not report["checks"]["stable_cli_version_matches"]:
            report["error_stage"] = "version_check"
            return safe_emit(report, 2)

        stage = "app_server_start"
        started = time.perf_counter()
        app_server = subprocess.Popen(
            [str(codex), "app-server", "--listen", "ws://127.0.0.1:8765", "--disable", "shell_tool", "--strict-config", "--log-dir", str(LOGS)],
            cwd="/tmp", env=runtime_env, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        rpc = None
        try:
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                if app_server.poll() is not None:
                    report["error_stage"] = "app_server_start"
                    report["app_server_exit_code"] = app_server.returncode
                    return safe_emit(report, 2)
                try:
                    sock = websocket_connect("127.0.0.1", 8765)
                    rpc = WebSocketJsonRpc(sock)
                    report["checks"]["websocket_protocol_connected"] = True
                    break
                except (OSError, TimeoutError, ConnectionError):
                    time.sleep(0.1)
            if rpc is None:
                report["error_stage"] = "websocket_startup_timeout"
                return safe_emit(report, 2)
            report["metrics"]["app_server_startup_ms"] = round((time.perf_counter() - started) * 1000, 3)
            initialized_at = time.perf_counter()
            stage = "initialize_rpc"
            initialize = rpc.request("initialize", {
                "clientInfo": {"name": "habitat-f0-stable-runtime-probe", "version": "0.1.0"},
                "capabilities": {"experimentalApi": True},
            })
            rpc.notify("initialized", {})
            report["metrics"]["initialize_rpc_ms"] = round((time.perf_counter() - initialized_at) * 1000, 3)
            server_info = initialize.get("serverInfo") if isinstance(initialize.get("serverInfo"), dict) else {}
            report["app_server_server_info_version"] = server_info.get("version")
            report["checks"]["jsonrpc_initialize_succeeded"] = bool(server_info)
            report["checks"]["server_version_matches_stable"] = str(server_info.get("version", "")).endswith(EXPECTED_VERSION)
            report["result"] = "pass" if all(report["checks"].values()) else "fail"
        except Exception as error:
            report["error_stage"] = "initialize_rpc"
            report["error_kind"] = type(error).__name__
        finally:
            if rpc is not None:
                rpc.close()
            try:
                app_server.terminate()
                app_server.wait(timeout=5)
                report["app_server_exit_code"] = app_server.returncode
                report["checks"]["app_server_clean_shutdown"] = app_server.returncode == 0
            except subprocess.TimeoutExpired:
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
