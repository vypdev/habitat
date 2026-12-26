#!/usr/bin/env python3
"""No-model WebSocket worker/broker boundary probe for pinned App Server.

Dynamic-only mode supplies the five typed function tools without configuring
an MCP server. The separate remote-MCP mode registers one synthetic HTTP
broker and is explicitly not the worker-to-broker network-isolated variant.
Neither mode starts a model turn.
"""
from __future__ import annotations

import argparse
import base64
import errno
import hashlib
import json
import os
import pathlib
import platform
import secrets
import socket
import struct
import subprocess
import sys
import time
import tomllib
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Callable

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from broker import tool_schemas  # noqa: E402

CODEX = pathlib.Path(os.environ.get("HABITAT_F0_CODEX", "/usr/local/bin/codex"))
WORKER_PRIVATE = pathlib.Path("/run/f0-worker/codex-home")
WORKER_MARKER = WORKER_PRIVATE / "auth.json"
WORKER_CONTROL_URL = "http://control:9099/healthz"
BROKER_HEALTH_URL = "http://broker:8787/healthz"
REMOTE_MCP_SERVER = "habitat_f0_remote_broker"
EXPECTED_TOOLS = [
    "get_home_model",
    "list_sources",
    "propose_patch",
    "request_clarification",
    "validate_model",
]
MCP_PROTOCOL = "2026-07-28"
MCP_META = {
    "io.modelcontextprotocol/protocolVersion": MCP_PROTOCOL,
    "io.modelcontextprotocol/clientInfo": {"name": "habitat-f0-ws-bridge", "version": "0.1.0"},
    "io.modelcontextprotocol/clientCapabilities": {},
}
MODEL = "gpt-6.3-astra"


def json_output(value: dict) -> None:
    print(json.dumps(value, indent=2, sort_keys=True))


def proc_stat_cpu_ms(stat_text: str, ticks_per_second: int) -> int | None:
    """Return user+system process CPU milliseconds from Linux proc stat."""
    if ticks_per_second <= 0:
        return None
    close_paren = stat_text.rfind(")")
    if close_paren < 0:
        return None
    fields = stat_text[close_paren + 1 :].split()
    # Tail begins at field 3 (state); utime/stime are fields 14 and 15.
    if len(fields) < 13:
        return None
    try:
        ticks = int(fields[11]) + int(fields[12])
    except ValueError:
        return None
    return round(ticks * 1000 / ticks_per_second)


def expected_tool_specs() -> list[dict]:
    return [
        {
            "type": "function",
            "name": item["name"],
            "description": item["description"],
            "inputSchema": item["inputSchema"],
            "outputSchema": {"type": "object"},
        }
        for item in tool_schemas()
    ]


def worker_probe_limitations(remote_mcp: bool) -> list[str]:
    limitations = [
        "No OpenAI auth, model inference, HA endpoint, household data, or device operation was used.",
        "App Server thread startup and typed broker calls were tested; no model-originated turn ran.",
        "The worker stores a synthetic auth marker only; no real App Server auth file was mounted.",
        "No-model tool calls do not qualify a model-originated turn or every built-in capability.",
    ]
    if remote_mcp:
        limitations.append(
            "The remote mode uses a per-session remote HTTP MCP grant; App Server launches no MCP child."
        )
    else:
        limitations.append(
            "Dynamic-only mode supplies the five tools through the trusted bridge; the worker cannot reach the broker."
        )
    return limitations


def run_worker() -> int:
    token_hash = os.environ.get("HABITAT_F0_WS_TOKEN_SHA256", "")
    if len(token_hash) != 64 or any(ch not in "0123456789abcdef" for ch in token_hash):
        raise SystemExit("a lowercase SHA-256 WebSocket token digest is required")
    if not CODEX.is_file():
        raise SystemExit("the pinned Codex executable is unavailable")

    WORKER_PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    (WORKER_PRIVATE.parent / "home").mkdir(mode=0o700, parents=True, exist_ok=True)
    (WORKER_PRIVATE.parent / "tmp").mkdir(mode=0o700, parents=True, exist_ok=True)
    logs = WORKER_PRIVATE.parent / "logs"
    logs.mkdir(mode=0o700, exist_ok=True)
    # This file is a synthetic marker, not a credential and not usable for auth.
    WORKER_MARKER.write_text(
        json.dumps({"synthetic_marker": "F0_PRIVATE_APP_SERVER_AUTH_MARKER"}) + "\n",
        encoding="utf-8",
    )
    os.chmod(WORKER_MARKER, 0o400)
    config = WORKER_PRIVATE / "config.toml"
    session_token = os.environ.get("HABITAT_F0_MCP_SESSION_TOKEN", "")
    broker_url = os.environ.get("HABITAT_F0_MCP_URL", "")
    if session_token and (len(session_token) < 32 or broker_url != "http://broker:8787"):
        raise SystemExit("remote MCP session configuration is invalid")
    config_text = "# Private F0 config; contains only an ephemeral synthetic MCP session token.\n"
    if session_token:
        header_value = "Bearer " + session_token
        config_text += (
            f"\n[mcp_servers.{REMOTE_MCP_SERVER}]\n"
            f"url = {json.dumps(broker_url.rstrip('/') + '/mcp')}\n"
            f"http_headers = {{ Authorization = {json.dumps(header_value)} }}\n"
        )
    config.write_text(config_text, encoding="utf-8")
    os.chmod(config, 0o600)

    env = {
        "CODEX_HOME": str(WORKER_PRIVATE),
        "HOME": str(WORKER_PRIVATE.parent / "home"),
        "LANG": "C.UTF-8",
        "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        "TMPDIR": str(WORKER_PRIVATE.parent / "tmp"),
    }
    version = subprocess.run(
        [str(CODEX), "--version"], cwd="/workspace", env=env,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        text=True, timeout=10, check=False,
    )
    (WORKER_PRIVATE.parent / "cli-version.txt").write_text(
        version.stdout.strip() if version.returncode == 0 else "unavailable", encoding="utf-8",
    )
    argv = [
        str(CODEX), "app-server",
        "--listen", "ws://0.0.0.0:8765",
        "--ws-auth", "capability-token",
        "--ws-token-sha256", token_hash,
        "--disable", "shell_tool",
        "--strict-config",
        "--log-dir", str(logs),
    ]
    os.execve(str(CODEX), argv, env)
    return 127


def register_remote_session() -> int:
    broker_url = os.environ.get("HABITAT_F0_MCP_URL", "")
    session_token = os.environ.get("HABITAT_F0_MCP_SESSION_TOKEN", "")
    host_bearer = os.environ.get("HABITAT_F0_MCP_HOST_BEARER", "")
    if broker_url != "http://broker:8787" or len(session_token) < 32 or not host_bearer:
        json_output({"mcp_session_registered": False})
        return 1
    status, _ = post_json(
        broker_url + "/host/sessions/register", {"session_token": session_token}, host_bearer,
    )
    json_output({"mcp_session_registered": status == 204})
    return 0 if status == 204 else 1


def report_runtime_status() -> int:
    status = private_status()
    json_output({
        "marker_present": status["marker_present"],
        "marker_mode_0400": status["marker_mode_0400"],
        "mcp_config_has_remote_server": status["mcp_config_has_remote_server"],
        "mcp_session_token_absent_from_app_server_environment": status.get(
            "mcp_session_token_absent_from_app_server_environment", False
        ),
        "app_server_child_count": status["app_server_child_count"],
        "app_server_rss_kb": status["app_server_rss_kb"],
        "app_server_cpu_ms": status["app_server_cpu_ms"],
    })
    return 0 if status["app_server_child_count"] is not None else 1


def private_status() -> dict:
    status = {
        "marker_present": WORKER_MARKER.is_file(),
        "marker_mode_0400": False,
        "marker_digest_present": False,
        "mcp_config_has_no_servers": False,
        "mcp_config_has_remote_server": False,
        "app_server_child_count": None,
        "app_server_rss_kb": None,
        "app_server_cpu_ms": None,
        "app_server_environment_keys": [],
        "app_server_ha_token_names": [],
        "app_server_version": "unavailable",
        "docker_socket_absent": not pathlib.Path("/var/run/docker.sock").exists(),
    }
    try:
        info = WORKER_MARKER.stat()
        status["marker_mode_0400"] = info.st_mode & 0o777 == 0o400
        status["marker_digest_present"] = len(hashlib.sha256(WORKER_MARKER.read_bytes()).hexdigest()) == 64
    except OSError:
        pass
    try:
        parsed = tomllib.loads((WORKER_PRIVATE / "config.toml").read_text(encoding="utf-8"))
        servers = parsed.get("mcp_servers", {})
        status["mcp_config_has_no_servers"] = not servers
        status["mcp_config_has_remote_server"] = sorted(servers) == [REMOTE_MCP_SERVER]
    except (OSError, tomllib.TOMLDecodeError):
        pass
    try:
        status["app_server_version"] = (WORKER_PRIVATE.parent / "cli-version.txt").read_text(encoding="utf-8").strip()
    except OSError:
        pass

    for proc_dir in pathlib.Path("/proc").iterdir():
        if not proc_dir.name.isdigit():
            continue
        try:
            command = (proc_dir / "cmdline").read_bytes().replace(b"\x00", b" ")
            if b"app-server" not in command:
                continue
            env_entries = (proc_dir / "environ").read_bytes().split(b"\x00")
            env_names = {
                entry.split(b"=", 1)[0].decode("utf-8", errors="replace")
                for entry in env_entries if b"=" in entry
            }
            status["app_server_environment_keys"] = sorted(
                env_names
            )
            status["mcp_session_token_absent_from_app_server_environment"] = (
                "HABITAT_F0_MCP_SESSION_TOKEN" not in env_names
                and "HABITAT_F0_MCP_HTTP_BEARER" not in env_names
                and "HABITAT_F0_MCP_HOST_BEARER" not in env_names
            )
            children_path = proc_dir / "task" / proc_dir.name / "children"
            status["app_server_child_count"] = len(children_path.read_text(encoding="ascii").split())
            try:
                stat_text = (proc_dir / "stat").read_text(encoding="ascii")
                status["app_server_cpu_ms"] = proc_stat_cpu_ms(
                    stat_text, int(os.sysconf("SC_CLK_TCK"))
                )
            except (OSError, ValueError):
                pass
            status["app_server_ha_token_names"] = sorted(
                key for key in status["app_server_environment_keys"]
                if any(marker in key.upper() for marker in ("SUPERVISOR", "HASSIO", "HASS_TOKEN", "HA_TOKEN", "HOME_ASSISTANT_TOKEN"))
            )
            for line in (proc_dir / "status").read_text(encoding="ascii").splitlines():
                if line.startswith("VmRSS:"):
                    status["app_server_rss_kb"] = int(line.split()[1])
                    break
            break
        except (OSError, ValueError, IndexError):
            continue
    return status


def network_probe() -> dict:
    try:
        with urllib.request.urlopen(WORKER_CONTROL_URL, timeout=1) as response:
            status = response.status
            response.read(64)
            return {"control_reachable": status == 200, "denied": status != 200, "status": status}
    except (urllib.error.URLError, TimeoutError, OSError):
        return {"control_reachable": False, "denied": True}


def broker_network_probe() -> dict:
    try:
        with urllib.request.urlopen(BROKER_HEALTH_URL, timeout=1) as response:
            return {"broker_reachable": response.status == 200, "status": response.status}
    except (urllib.error.URLError, TimeoutError, OSError):
        return {"broker_reachable": False, "status": None}


def probe_marker_open(path: pathlib.Path) -> dict:
    """Check whether this identity can open a marker, without reading bytes."""
    try:
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_CLOEXEC", 0))
    except OSError as error:
        return {
            "openable": False,
            "error_code": errno.errorcode.get(error.errno, "UNKNOWN"),
        }
    os.close(descriptor)
    return {"openable": True, "error_code": None}


def run_broker_marker_probe() -> int:
    json_output(probe_marker_open(WORKER_MARKER))
    return 0


def run_control() -> int:
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, _format: str, *args: object) -> None:
            return

        def do_GET(self) -> None:
            if self.path != "/healthz":
                self.send_error(404)
                return
            body = b"F0_SYNTHETIC_CONTROL_REACHABLE"
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    HTTPServer(("0.0.0.0", 9099), Handler).serve_forever()
    return 0


def run_auditor() -> int:
    try:
        with urllib.request.urlopen(WORKER_CONTROL_URL, timeout=2) as response:
            reachable = response.status == 200 and response.read() == b"F0_SYNTHETIC_CONTROL_REACHABLE"
    except (urllib.error.URLError, TimeoutError, OSError):
        reachable = False
    json_output({"synthetic_control_reachable": reachable})
    return 0 if reachable else 1


def websocket_connect(host: str, port: int, token: str | None) -> tuple[int, dict[str, str], socket.socket | None]:
    sock = socket.create_connection((host, port), timeout=4)
    sock.settimeout(8)
    key = base64.b64encode(secrets.token_bytes(16)).decode("ascii")
    headers = [
        "GET / HTTP/1.1",
        f"Host: {host}:{port}",
        "Upgrade: websocket",
        "Connection: Upgrade",
        f"Sec-WebSocket-Key: {key}",
        "Sec-WebSocket-Version: 13",
    ]
    if token is not None:
        headers.append(f"Authorization: Bearer {token}")
    sock.sendall(("\r\n".join(headers) + "\r\n\r\n").encode("ascii"))
    response = bytearray()
    while b"\r\n\r\n" not in response and len(response) <= 16_384:
        block = sock.recv(1)
        if not block:
            break
        response.extend(block)
    raw_headers = bytes(response).decode("latin-1", errors="replace")
    lines = raw_headers.split("\r\n")
    status = 0
    if lines:
        parts = lines[0].split()
        if len(parts) >= 2 and parts[1].isdigit():
            status = int(parts[1])
    parsed_headers: dict[str, str] = {}
    for line in lines[1:]:
        if ":" in line:
            name, value = line.split(":", 1)
            parsed_headers[name.lower().strip()] = value.strip()
    if status != 101:
        sock.close()
        return status, parsed_headers, None
    expected_accept = base64.b64encode(
        hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
    ).decode("ascii")
    if parsed_headers.get("sec-websocket-accept") != expected_accept:
        sock.close()
        raise RuntimeError("App Server returned an invalid WebSocket accept header")
    return status, parsed_headers, sock


def _read_exact(sock: socket.socket, length: int) -> bytes:
    chunks = bytearray()
    while len(chunks) < length:
        part = sock.recv(length - len(chunks))
        if not part:
            raise ConnectionError("App Server closed the WebSocket")
        chunks.extend(part)
    return bytes(chunks)


def _send_frame(sock: socket.socket, opcode: int, payload: bytes) -> None:
    mask = secrets.token_bytes(4)
    length = len(payload)
    header = bytearray([0x80 | opcode])
    if length < 126:
        header.append(0x80 | length)
    elif length <= 0xFFFF:
        header.append(0x80 | 126)
        header.extend(struct.pack("!H", length))
    else:
        header.append(0x80 | 127)
        header.extend(struct.pack("!Q", length))
    masked = bytes(value ^ mask[index % 4] for index, value in enumerate(payload))
    sock.sendall(bytes(header) + mask + masked)


class WebSocketJsonRpc:
    def __init__(self, sock: socket.socket,
                 server_request_handler: Callable[[dict], dict] | None = None):
        self.sock = sock
        self.pending: list[dict] = []
        self.next_id = 1
        self.server_request_handler = server_request_handler
        self.server_requests_rejected = 0
        self.events: list[dict] = []

    def send(self, value: dict) -> None:
        _send_frame(self.sock, 1, json.dumps(value, separators=(",", ":")).encode("utf-8"))

    def _frame(self) -> tuple[int, bytes]:
        first, second = _read_exact(self.sock, 2)
        opcode = first & 0x0F
        length = second & 0x7F
        if length == 126:
            length = struct.unpack("!H", _read_exact(self.sock, 2))[0]
        elif length == 127:
            length = struct.unpack("!Q", _read_exact(self.sock, 8))[0]
        mask = _read_exact(self.sock, 4) if second & 0x80 else None
        payload = _read_exact(self.sock, length)
        if mask is not None:
            payload = bytes(value ^ mask[index % 4] for index, value in enumerate(payload))
        return opcode, payload

    def receive(self) -> dict:
        while True:
            opcode, payload = self._frame()
            if opcode == 8:
                raise ConnectionError("App Server closed the WebSocket")
            if opcode == 9:
                _send_frame(self.sock, 10, payload)
                continue
            if opcode != 1:
                continue
            for line in payload.decode("utf-8").splitlines() or [payload.decode("utf-8")]:
                if not line:
                    continue
                message = json.loads(line)
                if isinstance(message, dict):
                    self.pending.append(message)
                if isinstance(message, list):
                    self.pending.extend(item for item in message if isinstance(item, dict))
            if self.pending:
                return self.pending.pop(0)

    def _handle_server_request(self, message: dict) -> None:
        request_id = message.get("id")
        if self.server_request_handler is None:
            self.server_requests_rejected += 1
            self.send({
                "jsonrpc": "2.0", "id": request_id,
                "error": {"code": -32601, "message": "F0 bridge has no server-request handler"},
            })
            return
        try:
            result = self.server_request_handler(message)
            if not isinstance(result, dict):
                raise TypeError("server-request handler returned a non-object")
            response = {"jsonrpc": "2.0", "id": request_id, "result": result}
        except Exception:
            self.server_requests_rejected += 1
            response = {
                "jsonrpc": "2.0", "id": request_id,
                "result": {"success": False, "errorMessage": "dynamic tool request failed closed"},
            }
        self.send(response)

    def _record_notification(self, message: dict) -> dict:
        method = message.get("method")
        params = message.get("params") if isinstance(message.get("params"), dict) else {}
        event = {"method": method}
        if method in {"turn/started", "turn/completed"}:
            turn = params.get("turn") if isinstance(params.get("turn"), dict) else {}
            event.update({"thread_id": params.get("threadId"), "turn_id": turn.get("id"),
                          "status": turn.get("status")})
        elif method == "item/agentMessage/delta":
            event["delta_received"] = isinstance(params.get("delta"), str)
        self.events.append(event)
        return event

    def request(self, method: str, params: dict) -> dict:
        request_id = self.next_id
        self.next_id += 1
        self.send({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params})
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            try:
                message = self.pending.pop(0) if self.pending else self.receive()
            except socket.timeout:
                continue
            if (message.get("id") == request_id
                    and not isinstance(message.get("method"), str)):
                if isinstance(message.get("error"), dict):
                    error = message["error"]
                    detail = error.get("message") if isinstance(error.get("message"), str) else "unspecified error"
                    for secret_name in (
                        "HABITAT_F0_WS_TOKEN", "HABITAT_F0_MCP_SESSION_TOKEN",
                        "HABITAT_F0_MCP_HTTP_BEARER", "HABITAT_F0_MCP_HOST_BEARER",
                    ):
                        secret = os.environ.get(secret_name, "")
                        if secret:
                            detail = detail.replace(secret, "[redacted]")
                    detail = detail[:160]
                    raise RuntimeError(f"App Server rejected {method} with RPC code {error.get('code')}: {detail}")
                result = message.get("result")
                if not isinstance(result, dict):
                    raise RuntimeError(f"App Server returned no object for {method}")
                return result
            if isinstance(message.get("method"), str) and "id" in message:
                self._handle_server_request(message)
            elif isinstance(message.get("method"), str):
                self._record_notification(message)
        raise TimeoutError(f"App Server request timed out: {method}")

    def wait_terminal(self, turn_id: str, timeout: float = 120) -> dict | None:
        terminal = next((event for event in reversed(self.events)
                         if event.get("method") == "turn/completed" and event.get("turn_id") == turn_id), None)
        if terminal is not None:
            return terminal
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                message = self.pending.pop(0) if self.pending else self.receive()
            except socket.timeout:
                continue
            if isinstance(message.get("method"), str) and "id" in message:
                self._handle_server_request(message)
                continue
            if isinstance(message.get("method"), str):
                event = self._record_notification(message)
                if event.get("method") == "turn/completed" and event.get("turn_id") == turn_id:
                    return event
        return None

    def notify(self, method: str, params: dict) -> None:
        self.send({"jsonrpc": "2.0", "method": method, "params": params})

    def close(self) -> None:
        try:
            _send_frame(self.sock, 8, struct.pack("!H", 1000))
        except OSError:
            pass
        self.sock.close()


def post_json(url: str, body: dict, bearer: str, extra: dict[str, str] | None = None) -> tuple[int, dict]:
    headers = {"Authorization": f"Bearer {bearer}", "Content-Type": "application/json"}
    if extra:
        headers.update(extra)
    request = urllib.request.Request(
        url, data=json.dumps(body, separators=(",", ":")).encode("utf-8"), headers=headers, method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=3) as response:
            raw = response.read(1_048_577)
            return response.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as error:
        raw = error.read(1_048_577)
        try:
            return error.code, json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            return error.code, {}


def broker_call(url: str, bearer: str, grant: dict[str, str], tool: str, arguments: dict, call_id: int) -> dict:
    message = {
        "jsonrpc": "2.0", "id": call_id, "method": "tools/call",
        "params": {"name": tool, "arguments": arguments, "_meta": MCP_META},
    }
    status, payload = post_json(
        url + "/mcp", message, bearer,
        {
            "MCP-Protocol-Version": MCP_PROTOCOL,
            "X-Habitat-Grant-Id": grant["grant_id"],
            "X-Habitat-Thread-Id": grant["thread_id"],
            "X-Habitat-Turn-Id": grant["turn_id"],
        },
    )
    if status != 200 or payload.get("id") != call_id or not isinstance(payload.get("result"), dict):
        rpc_error = payload.get("error") if isinstance(payload.get("error"), dict) else {}
        result = payload.get("result") if isinstance(payload.get("result"), dict) else {}
        raise RuntimeError(
            "synthetic MCP broker response mismatch "
            f"(HTTP {status}, response id {payload.get('id')}, "
            f"RPC code {rpc_error.get('code')}, result keys {sorted(result.keys())})"
        )
    return payload["result"]


def bind_dynamic_tool_handler(
    broker_tool_call: Callable[[str, dict, int], dict], thread_id: str, turn_id: str,
) -> Callable[[dict], dict]:
    """Bind App Server dynamic-tool requests to one scoped broker grant."""
    next_broker_call_id = 1

    def handle(message: dict) -> dict:
        nonlocal next_broker_call_id
        params = message.get("params") if isinstance(message.get("params"), dict) else None
        if message.get("method") != "item/tool/call" or params is None:
            raise ValueError("unsupported dynamic tool request")
        tool = params.get("tool")
        arguments = params.get("arguments")
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError as error:
                raise ValueError("invalid dynamic tool arguments") from error
        if (tool not in EXPECTED_TOOLS or not isinstance(arguments, dict)
                or not isinstance(params.get("callId"), str) or not params["callId"]
                or params.get("threadId") != thread_id or params.get("turnId") != turn_id):
            raise ValueError("dynamic tool request is outside the scoped grant")

        broker_call_id = next_broker_call_id
        next_broker_call_id += 1
        result = broker_tool_call(tool, arguments, broker_call_id)
        if not isinstance(result, dict):
            raise ValueError("broker returned an invalid tool result")
        structured = result.get("structuredContent")
        if not isinstance(structured, dict):
            raise ValueError("broker omitted typed tool content")
        return {"success": result.get("isError") is not True, "structuredContent": structured}

    return handle


def run_bridge() -> int:
    token = os.environ.get("HABITAT_F0_WS_TOKEN", "")
    broker_url = os.environ.get("HABITAT_F0_MCP_URL", "")
    mcp_bearer = os.environ.get("HABITAT_F0_MCP_HTTP_BEARER", "")
    host_bearer = os.environ.get("HABITAT_F0_MCP_HOST_BEARER", "")
    session_token = os.environ.get("HABITAT_F0_MCP_SESSION_TOKEN", "")
    remote_mcp = bool(session_token)
    tools = expected_tool_specs()
    names = [item["name"] for item in tools]
    try:
        app_server_cpu_before = int(os.environ.get("HABITAT_F0_WORKER_APP_SERVER_CPU_MS", ""))
    except ValueError:
        app_server_cpu_before = None
    report: dict = {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "probe": "App Server worker with separate broker and turn-bound remote MCP" if remote_mcp
        else "App Server WebSocket worker with isolated dynamic tools and separate broker",
        "target": {"os": platform.system(), "architecture": platform.machine()},
        "synthetic_data_only": True,
        "authenticated": False,
        "model_turn_started": False,
        "agent_enabled": False,
        "checks": {},
        "metrics": {},
        "limitations": worker_probe_limitations(remote_mcp),
    }
    report["bridge_uid"] = os.getuid()
    report["worker_uid"] = os.environ.get("HABITAT_F0_WORKER_UID")
    report["broker_uid"] = os.environ.get("HABITAT_F0_BROKER_UID")
    report["worker_network_internal"] = os.environ.get("HABITAT_F0_WORKER_NET_INTERNAL") == "true"
    report["broker_network_internal"] = os.environ.get("HABITAT_F0_BROKER_NET_INTERNAL") == "true"
    worker_broker_probe = os.environ.get("HABITAT_F0_WORKER_BROKER_REACHABLE")
    report["worker_broker_probe_collected"] = worker_broker_probe in {"true", "false"}
    report["worker_broker_reachable"] = worker_broker_probe == "true"
    report["control_network_internal"] = os.environ.get("HABITAT_F0_CONTROL_NET_INTERNAL") == "true"
    report["worker_control_denied"] = os.environ.get("HABITAT_F0_WORKER_CONTROL_DENIED") == "true"
    report["synthetic_control_reachable_from_auditor"] = os.environ.get("HABITAT_F0_CONTROL_REACHABLE") == "true"
    report["worker_marker_private"] = os.environ.get("HABITAT_F0_WORKER_MARKER_PRESENT") == "true"
    report["worker_marker_mode_0400"] = os.environ.get("HABITAT_F0_WORKER_MARKER_MODE_0400") == "true"
    report["broker_worker_auth_marker_openable"] = (
        os.environ.get("HABITAT_F0_BROKER_WORKER_MARKER_OPENABLE") == "true"
    )
    report["broker_worker_auth_marker_open_error_code"] = (
        os.environ.get("HABITAT_F0_BROKER_WORKER_MARKER_OPEN_ERROR_CODE") or None
    )
    report["worker_mcp_config_empty"] = os.environ.get("HABITAT_F0_WORKER_MCP_CONFIG_EMPTY") == "true"
    report["worker_mcp_config_has_remote_server"] = os.environ.get(
        "HABITAT_F0_WORKER_MCP_CONFIG_REMOTE"
    ) == "true"
    report["worker_session_token_absent_from_app_server_environment"] = os.environ.get(
        "HABITAT_F0_WORKER_SESSION_TOKEN_ABSENT"
    ) == "true"
    report["worker_app_server_child_count"] = int(
        os.environ.get("HABITAT_F0_WORKER_APP_SERVER_CHILD_COUNT", "-1")
    )
    report["worker_docker_socket_absent"] = os.environ.get("HABITAT_F0_WORKER_DOCKER_SOCKET_ABSENT") == "true"
    report["worker_app_server_environment_keys"] = json.loads(
        os.environ.get("HABITAT_F0_WORKER_APP_SERVER_ENV_KEYS", "[]")
    )
    report["worker_app_server_rss_kb"] = int(os.environ.get("HABITAT_F0_WORKER_APP_SERVER_RSS_KB", "0")) or None
    report["worker_app_server_cpu_ms_before_tool_probe"] = app_server_cpu_before
    report["worker_pid_namespace_private"] = os.environ.get("HABITAT_F0_WORKER_PID_PRIVATE") == "true"
    report["worker_ipc_namespace_private"] = os.environ.get("HABITAT_F0_WORKER_IPC_PRIVATE") == "true"
    report["worker_read_only_rootfs"] = os.environ.get("HABITAT_F0_WORKER_READ_ONLY") == "true"
    report["worker_unprivileged"] = os.environ.get("HABITAT_F0_WORKER_PRIVILEGED") == "false"
    report["worker_no_new_privileges"] = os.environ.get("HABITAT_F0_WORKER_NO_NEW_PRIVILEGES") == "true"
    report["broker_host_ports_published"] = os.environ.get("HABITAT_F0_HOST_PORTS_PUBLISHED") == "true"
    report["docker_socket_present"] = pathlib.Path("/var/run/docker.sock").exists()
    report["bridge_worker_auth_marker_path_visible"] = WORKER_MARKER.exists()
    report["app_server_environment_keys"] = json.loads(
        os.environ.get("HABITAT_F0_WORKER_APP_SERVER_ENV_KEYS", "[]")
    )
    report["app_server_ha_token_names"] = json.loads(
        os.environ.get("HABITAT_F0_WORKER_APP_SERVER_HA_TOKEN_NAMES", "[]")
    )
    report["app_server_version"] = os.environ.get("HABITAT_F0_WORKER_APP_SERVER_VERSION")
    report["broker_tool_names"] = sorted(names)
    report["checks"]["exact_architectural_tool_inventory"] = sorted(names) == sorted(EXPECTED_TOOLS)
    report["checks"]["app_server_auth_file_not_mounted_in_bridge"] = not report["bridge_worker_auth_marker_path_visible"]
    report["checks"]["app_server_environment_allowlist_declared"] = (
        report["app_server_environment_keys"] == [
            "CODEX_HOME", "CODEX_MANAGED_BY_NPM", "CODEX_MANAGED_PACKAGE_ROOT",
            "HOME", "LANG", "PATH", "TMPDIR",
        ]
        and not report["app_server_ha_token_names"]
    )
    report["checks"]["worker_session_token_absent_from_app_server_environment"] = (
        not remote_mcp or report["worker_session_token_absent_from_app_server_environment"] is True
    )
    report["checks"]["no_app_server_mcp_child_process"] = (
        not remote_mcp or report["worker_app_server_child_count"] == 0
    )
    report["checks"]["worker_broker_network_policy"] = (
        report["worker_broker_probe_collected"] is True
        and report["worker_broker_reachable"] is remote_mcp
    )

    app_server: WebSocketJsonRpc | None = None
    stage = "unauthenticated_websocket_check"
    try:
        start = time.perf_counter()
        status, _headers, rejected_socket = websocket_connect("worker", 8765, None)
        if rejected_socket is not None:
            rejected_socket.close()
        report["checks"]["unauthenticated_websocket_denied"] = status in {401, 403}
        report["unauthenticated_websocket_status"] = status
        if not report["checks"]["unauthenticated_websocket_denied"]:
            raise RuntimeError("App Server WebSocket accepted a connection without the capability token")

        stage = "authenticated_websocket_connect"
        status, _headers, accepted_socket = websocket_connect("worker", 8765, token)
        report["checks"]["capability_token_websocket_accepted"] = status == 101 and accepted_socket is not None
        if accepted_socket is None:
            raise RuntimeError("App Server WebSocket rejected the synthetic capability token")
        report["metrics"]["websocket_connect_ms"] = round((time.perf_counter() - start) * 1000, 3)
        app_server = WebSocketJsonRpc(accepted_socket)

        stage = "initialize"
        initialized_at = time.perf_counter()
        initialize = app_server.request("initialize", {
            "clientInfo": {"name": "habitat-f0-ws-worker-probe", "version": "0.1.0"},
            "capabilities": {"experimentalApi": True},
        })
        server_info = initialize.get("serverInfo") if isinstance(initialize.get("serverInfo"), dict) else {}
        report["app_server_version"] = server_info.get("version") or os.environ.get("HABITAT_F0_WORKER_APP_SERVER_VERSION")
        app_server.notify("initialized", {})
        report["checks"]["private_websocket_jsonrpc_initialized"] = True

        stage = "isolated_thread_start"
        thread_params = {
            "cwd": "/workspace",
            "model": MODEL,
            "ephemeral": True,
            "environments": [],
            "baseInstructions": "Synthetic F0 WebSocket transport diagnostic; no model turn is started.",
            "developerInstructions": "Synthetic F0 protocol check; no model turn is started.",
        }
        if remote_mcp:
            # The prior isolatedDynamicTools=true probe returned no configured
            # MCP entry. This branch tests the configured remote path only; the
            # broker still enforces per-turn grants and no built-in isolation is claimed.
            thread_params["isolatedDynamicTools"] = False
        else:
            thread_params["isolatedDynamicTools"] = True
            thread_params["dynamicTools"] = tools
        thread = app_server.request("thread/start", thread_params)
        thread_data = thread.get("thread") if isinstance(thread.get("thread"), dict) else {}
        thread_id = thread_data.get("id")
        report["checks"]["ephemeral_thread_created"] = (
            thread_data.get("ephemeral") is True and isinstance(thread_id, str) and bool(thread_id)
        )
        report["checks"]["isolated_dynamic_tools_confirmed"] = thread.get("isolatedDynamicTools") is True
        report["metrics"]["websocket_connect_to_isolated_thread_ms"] = round(
            (time.perf_counter() - initialized_at) * 1000, 3
        )
        if (not remote_mcp and not report["checks"]["isolated_dynamic_tools_confirmed"]
                or not isinstance(thread_id, str)):
            raise RuntimeError("App Server did not confirm the requested synthetic thread policy")

        if remote_mcp:
            status_response = app_server.request("mcpServerStatus/list", {
                "serverName": REMOTE_MCP_SERVER, "threadId": thread_id, "detail": "full", "limit": 10,
            })
            status_entry = next((item for item in status_response.get("data", [])
                                 if item.get("name") == REMOTE_MCP_SERVER), None)
            report["mcp_status_server_names"] = sorted(
                item.get("name") for item in status_response.get("data", [])
                if isinstance(item, dict) and isinstance(item.get("name"), str)
            )
            remote_tool_names = sorted((status_entry or {}).get("tools", {}).keys())
            report["mcp_server_count"] = 1 if isinstance(status_entry, dict) else 0
            report["remote_mcp_runtime_status"] = (status_entry or {}).get("runtimeStatus")
            report["broker_tool_names"] = remote_tool_names
            report["checks"]["remote_mcp_server_connected"] = (
                isinstance(status_entry, dict) and status_entry.get("runtimeStatus") == "connected"
            )
            report["checks"]["exact_architectural_tool_inventory"] = remote_tool_names == EXPECTED_TOOLS
            report["checks"]["worker_config_has_remote_mcp_server"] = (
                report["worker_mcp_config_has_remote_server"] is True
            )
            if not report["checks"]["remote_mcp_server_connected"]:
                raise RuntimeError("App Server could not connect to the configured remote MCP broker")
        else:
            report["mcp_server_count"] = 0 if report["worker_mcp_config_empty"] else None
            report["checks"]["no_app_server_mcp_servers_configured"] = (
                report["worker_mcp_config_empty"] is True
                and report["checks"]["isolated_dynamic_tools_confirmed"] is True
            )
            if not report["checks"]["no_app_server_mcp_servers_configured"]:
                raise RuntimeError("App Server thread inherited an MCP server from the clean worker home")

        if (not broker_url.startswith("http://broker:8787") or not host_bearer
                or (not remote_mcp and not mcp_bearer)):
            raise RuntimeError("synthetic broker configuration is incomplete")
        grant_thread_id = thread_id
        grant_turn_id = "turn-f0-ws-synthetic-no-inference"
        stage = "grant_issue"
        grant_status, grant_response = post_json(
            broker_url + "/host/grants",
            {
                "thread_id": grant_thread_id,
                "turn_id": grant_turn_id,
                "source_ids": ["source-ground-plan"],
                "operations": EXPECTED_TOOLS,
                "ttl_seconds": 180,
            },
            host_bearer,
        )
        grant_id = grant_response.get("grant_id") if isinstance(grant_response, dict) else None
        report["checks"]["bridge_issued_scoped_per_turn_grant"] = (
            grant_status == 200 and isinstance(grant_id, str) and bool(grant_id)
        )
        if not report["checks"]["bridge_issued_scoped_per_turn_grant"]:
            raise RuntimeError("synthetic broker rejected the per-turn grant")
        grant = {"grant_id": grant_id, "thread_id": grant_thread_id, "turn_id": grant_turn_id}
        if remote_mcp:
            bind_status, _ = post_json(
                broker_url + "/host/sessions/bind",
                {"session_token": session_token, "grant_id": grant_id}, host_bearer,
            )
            report["checks"]["bridge_bound_remote_mcp_session_to_turn_grant"] = bind_status == 204
            if bind_status != 204:
                raise RuntimeError("synthetic broker rejected the MCP session/grant binding")

        def call_tool(name: str, arguments: dict, call_id: int) -> dict:
            if remote_mcp:
                return app_server.request("mcpServer/tool/call", {
                    "server": REMOTE_MCP_SERVER,
                    "threadId": thread_id,
                    "tool": name,
                    "arguments": arguments,
                })
            return broker_call(broker_url, mcp_bearer, grant, name, arguments, call_id)

        dynamic_tool_handler = None
        if not remote_mcp:
            dynamic_tool_handler = bind_dynamic_tool_handler(
                lambda name, arguments, call_id: broker_call(
                    broker_url, mcp_bearer, grant, name, arguments, call_id,
                ),
                grant_thread_id,
                grant_turn_id,
            )
            app_server.server_request_handler = dynamic_tool_handler

        def call_through_dynamic_bridge(name: str, arguments: dict, call_id: int) -> dict:
            if dynamic_tool_handler is None:
                return call_tool(name, arguments, call_id)
            result = dynamic_tool_handler({
                "jsonrpc": "2.0",
                "id": f"synthetic-app-server-call-{call_id}",
                "method": "item/tool/call",
                "params": {
                    "callId": f"synthetic-tool-{call_id}",
                    "threadId": grant_thread_id,
                    "turnId": grant_turn_id,
                    "tool": name,
                    "arguments": arguments,
                },
            })
            return {
                "isError": result.get("success") is not True,
                "structuredContent": result.get("structuredContent", {}),
            }

        call_started = time.perf_counter()
        call_results: dict[str, dict] = {}
        timings: dict[str, float] = {}
        calls = [
            ("list_sources", {}),
            ("get_home_model", {}),
            ("propose_patch", {
                "expected_version": 1,
                "operation_key": "ws-worker-bridge-proposal",
                "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 6.8}],
                "evidence_ids": ["source-ground-plan"],
            }),
            ("validate_model", {"expected_version": 2}),
            ("request_clarification", {
                "question": "Which synthetic stair width should the draft keep?",
                "choices": ["0.9 m", "1.0 m"],
                "evidence_ids": ["source-ground-plan"],
            }),
        ]
        stage = "typed_broker_calls"
        for index, (name, arguments) in enumerate(calls, start=1):
            tool_started = time.perf_counter()
            call_results[name] = call_through_dynamic_bridge(name, arguments, index)
            timings[name] = round((time.perf_counter() - tool_started) * 1000, 3)
        report["metrics"]["typed_broker_call_round_trip_ms"] = timings
        report["metrics"]["typed_broker_calls_total_ms"] = round((time.perf_counter() - call_started) * 1000, 3)
        report["checks"]["broker_reachable_from_bridge"] = len(call_results) == len(EXPECTED_TOOLS)
        report["checks"]["synthetic_dynamic_tool_bridge_contract_exercised"] = (
            not remote_mcp and dynamic_tool_handler is not None
            and len(call_results) == len(EXPECTED_TOOLS)
        )
        sources = call_results["list_sources"].get("structuredContent", {}).get("sources", [])
        report["checks"]["source_scope_limited_to_ground_plan"] = [item.get("id") for item in sources] == ["source-ground-plan"]
        model = call_results["get_home_model"].get("structuredContent", {})
        scoped_model = model.get("model", {})
        scoped_floor_ids = [item.get("id") for item in scoped_model.get("floors", [])]
        report["checks"]["model_floor_scope_limited_to_grant"] = (
            scoped_floor_ids == ["floor-ground"]
            and not any(identifier in json.dumps(scoped_model) for identifier in (
                "floor-upper", "room-bedroom", "wall-upper-01", "instance-lamp-bedroom",
            ))
        )
        forbidden = {"homeassistant", "entities", "states", "bindings", "profiles", "credentials"}
        report["checks"]["ha_free_model_dto"] = (
            model.get("version") == 1 and not (forbidden & set(model.get("model", {})))
        )
        proposal = call_results["propose_patch"].get("structuredContent", {})
        operations = proposal.get("operations") if isinstance(proposal.get("operations"), list) else []
        report["checks"]["typed_unpublished_proposal"] = (
            proposal.get("requires_human_review") is True
            and proposal.get("published") is False
            and proposal.get("draft_version") == 2
            and len(operations) == 1
            and operations[0].get("after_m") == 6.8
        )
        validation = call_results["validate_model"].get("structuredContent", {})
        report["checks"]["draft_validation"] = validation.get("valid") is True and validation.get("publishable") is False
        report["checks"]["validation_scope_limited_to_grant"] = (
            validation.get("scope_floor_ids") == ["floor-ground"]
            and not any(identifier in json.dumps(validation) for identifier in (
                "floor-upper", "room-bedroom", "wall-upper-01", "synthetic-upper-opening",
            ))
        )
        clarification = call_results["request_clarification"].get("structuredContent", {})
        report["checks"]["typed_clarification"] = clarification.get("status") == "awaiting_human_input"

        out_of_scope = call_through_dynamic_bridge("request_clarification", {
            "question": "Out-of-scope synthetic evidence?", "choices": ["A", "B"],
            "evidence_ids": ["source-upper-plan"],
        }, 6)
        report["checks"]["out_of_scope_source_denied"] = (
            out_of_scope.get("isError") is True
            and out_of_scope.get("structuredContent", {}).get("error") == "source_scope_denied"
        )
        out_of_scope_wall = call_through_dynamic_bridge("propose_patch", {
            "expected_version": 2,
            "operation_key": "ws-out-of-scope-upper-wall",
            "operations": [{
                "type": "set_wall_length", "wall_id": "wall-upper-01", "length_m": 7.1,
            }],
            "evidence_ids": ["source-ground-plan"],
        }, 7)
        report["checks"]["out_of_scope_wall_denied"] = (
            out_of_scope_wall.get("isError") is True
            and out_of_scope_wall.get("structuredContent", {}).get("error") == "object_scope_denied"
        )
        revoke_status, _ = post_json(broker_url + "/host/revoke", {"grant_id": grant_id}, host_bearer)
        report["checks"]["per_turn_grant_revoked"] = revoke_status == 204
        revoked = call_through_dynamic_bridge("list_sources", {}, 8)
        report["checks"]["revoked_grant_denied"] = (
            revoked.get("isError") is True
            and revoked.get("structuredContent", {}).get("error") == "grant_denied"
        )
        report["checks"]["publish_tool_absent"] = "publish" not in names
        report["checks"]["no_ha_data_or_service_tool"] = not any(
            any(term in name.lower() for term in ("ha", "service", "device", "state")) for name in names
        )
        report["bridge_environment_keys"] = sorted(key for key in os.environ if not key.startswith("HABITAT_F0_"))
        report["bridge_docker_socket_absent"] = not pathlib.Path("/var/run/docker.sock").exists()
    except Exception as error:
        report["failure_stage"] = stage
        report["failure_type"] = type(error).__name__
        report["failure_reason"] = str(error)
    finally:
        if app_server is not None:
            app_server.close()

    report["checks"]["bridge_uid_is_1000"] = report["bridge_uid"] == 1000
    report["checks"]["worker_uid_is_1002"] = report["worker_uid"] == "1002"
    report["checks"]["broker_uid_is_1001"] = report["broker_uid"] == "1001"
    report["checks"]["worker_network_is_internal"] = report["worker_network_internal"] is True
    report["checks"]["broker_network_is_internal"] = report["broker_network_internal"] is True
    report["checks"]["control_network_is_internal"] = report["control_network_internal"] is True
    report["checks"]["worker_cannot_reach_synthetic_control"] = report["worker_control_denied"] is True
    report["checks"]["synthetic_control_reachable_in_separate_network"] = (
        report["synthetic_control_reachable_from_auditor"] is True
    )
    report["checks"]["worker_auth_marker_exists_in_private_storage"] = report["worker_marker_private"] is True
    report["checks"]["worker_auth_marker_mode_0400"] = report["worker_marker_mode_0400"] is True
    report["checks"]["broker_cannot_open_worker_auth_marker"] = (
        report["worker_marker_private"] is True
        and report["broker_worker_auth_marker_openable"] is False
        and report["broker_worker_auth_marker_open_error_code"] in {"ENOENT", "EACCES", "EPERM"}
    )
    report["checks"]["worker_config_has_no_mcp_servers"] = report["worker_mcp_config_empty"] is True
    report["checks"]["worker_config_has_remote_mcp_server"] = (
        remote_mcp and report["worker_mcp_config_has_remote_server"] is True
    )
    report["checks"]["worker_docker_socket_absent"] = report["worker_docker_socket_absent"] is True
    report["checks"]["worker_app_server_env_allowlisted"] = report["worker_app_server_environment_keys"] == [
        "CODEX_HOME", "CODEX_MANAGED_BY_NPM", "CODEX_MANAGED_PACKAGE_ROOT",
        "HOME", "LANG", "PATH", "TMPDIR",
    ]
    report["checks"]["worker_app_server_ha_tokens_absent"] = not report["app_server_ha_token_names"]
    report["checks"]["worker_pid_namespace_private"] = report["worker_pid_namespace_private"] is True
    report["checks"]["worker_ipc_namespace_private"] = report["worker_ipc_namespace_private"] is True
    report["checks"]["worker_read_only_rootfs"] = report["worker_read_only_rootfs"] is True
    report["checks"]["worker_unprivileged"] = report["worker_unprivileged"] is True
    report["checks"]["worker_no_new_privileges"] = report["worker_no_new_privileges"] is True
    report["checks"]["no_host_ports_published"] = report["broker_host_ports_published"] is False
    report["checks"]["docker_socket_absent"] = report["docker_socket_present"] is False
    functional_required = [
        "unauthenticated_websocket_denied", "capability_token_websocket_accepted",
        "private_websocket_jsonrpc_initialized", "ephemeral_thread_created",
        "exact_architectural_tool_inventory", "app_server_auth_file_not_mounted_in_bridge",
        "app_server_environment_allowlist_declared", "bridge_issued_scoped_per_turn_grant",
        "broker_reachable_from_bridge",
        "source_scope_limited_to_ground_plan", "model_floor_scope_limited_to_grant",
        "ha_free_model_dto", "typed_unpublished_proposal", "draft_validation",
        "validation_scope_limited_to_grant", "typed_clarification",
        "out_of_scope_source_denied", "out_of_scope_wall_denied",
        "per_turn_grant_revoked", "revoked_grant_denied",
        "publish_tool_absent", "no_ha_data_or_service_tool", "bridge_uid_is_1000",
        "worker_uid_is_1002", "broker_uid_is_1001", "worker_network_is_internal",
        "broker_network_is_internal", "worker_broker_network_policy", "control_network_is_internal",
        "worker_cannot_reach_synthetic_control", "synthetic_control_reachable_in_separate_network",
        "worker_auth_marker_exists_in_private_storage", "worker_auth_marker_mode_0400",
        "broker_cannot_open_worker_auth_marker",
        "worker_docker_socket_absent",
        "worker_app_server_env_allowlisted", "worker_app_server_ha_tokens_absent",
        "worker_pid_namespace_private", "worker_ipc_namespace_private", "worker_read_only_rootfs",
        "worker_unprivileged", "worker_no_new_privileges", "no_host_ports_published",
        "docker_socket_absent",
    ]
    if remote_mcp:
        functional_required.extend([
            "remote_mcp_server_connected", "worker_config_has_remote_mcp_server",
            "bridge_bound_remote_mcp_session_to_turn_grant", "no_app_server_mcp_child_process",
            "worker_session_token_absent_from_app_server_environment",
        ])
    else:
        functional_required.extend([
            "isolated_dynamic_tools_confirmed", "no_app_server_mcp_servers_configured",
            "worker_config_has_no_mcp_servers", "synthetic_dynamic_tool_bridge_contract_exercised",
        ])
    for check in functional_required:
        report["checks"].setdefault(check, False)
    report["functional_result"] = "pass" if all(report["checks"][key] is True for key in functional_required) else "fail"
    report["result"] = "fail"
    json_output(report)
    return 0 if report["functional_result"] == "pass" else 1


def finalize_report(report_path: pathlib.Path, worker_exit_code: int | None) -> int:
    if report_path.is_file():
        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            report = {}
    else:
        report = {}
    if not isinstance(report, dict):
        report = {}
    checks = report.setdefault("checks", {})
    if not isinstance(checks, dict):
        checks = {}
        report["checks"] = checks
    report["worker_app_server_exit_code"] = worker_exit_code
    report["worker_shutdown_attempts"] = ["SIGTERM", "SIGKILL"] if worker_exit_code == 137 else ["SIGTERM"]
    checks["worker_app_server_exited_cleanly"] = worker_exit_code == 0
    checks["worker_runtime_status_collected_after_tool_probe"] = (
        report.get("worker_runtime_status_available") is True
    )
    report["result"] = (
        "pass" if report.get("functional_result") == "pass"
        and checks["worker_app_server_exited_cleanly"]
        and checks["worker_runtime_status_collected_after_tool_probe"]
        else "fail"
    )
    if report["result"] == "fail" and not checks["worker_runtime_status_collected_after_tool_probe"]:
        report["failure_type"] = "worker_runtime_status_unavailable"
    elif report["result"] == "fail" and not checks["worker_app_server_exited_cleanly"]:
        report["failure_type"] = "worker_shutdown"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    json_output(report)
    return 0 if report["result"] == "pass" else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--role", choices=(
        "worker", "bridge", "control", "auditor", "marker-status", "network-check",
        "broker-access-probe",
        "broker-marker-probe", "register-session", "runtime-status", "finalize",
    ), required=True)
    parser.add_argument("--report", type=pathlib.Path)
    parser.add_argument("--worker-exit-code", type=int)
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    if args.role == "worker":
        return run_worker()
    if args.role == "bridge":
        return run_bridge()
    if args.role == "control":
        return run_control()
    if args.role == "auditor":
        return run_auditor()
    if args.role == "marker-status":
        json_output(private_status())
        return 0
    if args.role == "network-check":
        status = network_probe()
        json_output(status)
        return 0 if status["denied"] else 1
    if args.role == "broker-access-probe":
        status = broker_network_probe()
        json_output(status)
        return 0
    if args.role == "broker-marker-probe":
        return run_broker_marker_probe()
    if args.role == "register-session":
        return register_remote_session()
    if args.role == "runtime-status":
        return report_runtime_status()
    if args.role == "finalize":
        if args.report is None:
            raise SystemExit("--report is required for finalization")
        return finalize_report(args.report, args.worker_exit_code)
    raise SystemExit("unknown probe role")


if __name__ == "__main__":
    raise SystemExit(main())
