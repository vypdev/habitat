"""Streamable HTTP MCP adapter for a synthetic F0 broker.

This process is a transport experiment. It uses the stdio adapter's bounded
synthetic broker and short-lived fixture grant; it is not a production server.
Loopback is the default. The explicit internal-network option is only for the
private Compose F0 sidecar probe and must never be published to a host port.
"""
from __future__ import annotations

import argparse
import hmac
import json
import os
import pathlib
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from socketserver import TCPServer
from typing import Any
from urllib.parse import urlsplit

import mcp_stdio
from broker import ScopedBroker
from durable_broker import DurableScopedBroker


MAX_BODY_BYTES = 1_048_576
SUPPORTED_PROTOCOLS = {"2026-07-28", "2025-11-25", "2025-06-18", "2025-03-26"}
BEARER_TOKEN = os.environ.get("HABITAT_F0_MCP_HTTP_BEARER", "")
HOST_BEARER_TOKEN = os.environ.get("HABITAT_F0_MCP_HOST_BEARER", "")
REQUIRE_GRANT_CONTEXT = os.environ.get("HABITAT_F0_MCP_REQUIRE_GRANT_CONTEXT", "1") == "1"
STATE_PATH = os.environ.get("HABITAT_F0_MCP_STATE_PATH", "")
BROKER: ScopedBroker = DurableScopedBroker(mcp_stdio.FIXTURE, state_path=STATE_PATH) if STATE_PATH else mcp_stdio.BROKER
DEFAULT_GRANT = mcp_stdio.GRANT
if STATE_PATH and not REQUIRE_GRANT_CONTEXT:
    configured_sources = os.environ.get("HABITAT_F0_MCP_SOURCE_IDS", "").split(",")
    grant_sources = [source for source in configured_sources if source] or [
        source["id"] for source in mcp_stdio.FIXTURE["sources"]
    ]
    DEFAULT_GRANT = BROKER.issue_grant(
        home_id=mcp_stdio.FIXTURE["home_id"], thread_id="thread-mcp-synthetic", turn_id="turn-mcp-synthetic",
        source_ids=grant_sources, operations=list(ScopedBroker.TOOL_NAMES), ttl_seconds=300,
    )


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, _format: str, *args: Any) -> None:
        # Request paths and headers stay out of logs; the fixture has no logging.
        return

    def _send(self, status: int, body: bytes = b"", *, content_type: str | None = None,
              protocol: str | None = None) -> None:
        self.send_response(status)
        if content_type:
            self.send_header("Content-Type", content_type)
        if protocol:
            self.send_header("MCP-Protocol-Version", protocol)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _authorized(self) -> bool:
        value = self.headers.get("Authorization", "")
        expected = f"Bearer {BEARER_TOKEN}"
        return bool(BEARER_TOKEN) and hmac.compare_digest(value, expected)

    def _authorized_host(self) -> bool:
        value = self.headers.get("Authorization", "")
        expected = f"Bearer {HOST_BEARER_TOKEN}"
        return bool(HOST_BEARER_TOKEN) and hmac.compare_digest(value, expected)

    def _read_json(self) -> dict[str, Any] | None:
        if self.headers.get_content_type() != "application/json":
            self._send(415)
            return None
        raw_length = self.headers.get("Content-Length", "")
        try:
            length = int(raw_length)
        except ValueError:
            self._send(411)
            return None
        if length < 1 or length > MAX_BODY_BYTES:
            self._send(413 if length > MAX_BODY_BYTES else 400)
            return None
        try:
            message = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send(400)
            return None
        if not isinstance(message, dict):
            self._send(400)
            return None
        return message

    def _host_grant(self) -> None:
        if not self._authorized_host():
            self._send(401)
            return
        message = self._read_json()
        if message is None:
            return
        if set(message) != {"thread_id", "turn_id", "source_ids", "operations", "ttl_seconds"}:
            self._send(400)
            return
        if (not isinstance(message["thread_id"], str) or not message["thread_id"]
                or not isinstance(message["turn_id"], str) or not message["turn_id"]
                or not isinstance(message["source_ids"], list)
                or not isinstance(message["operations"], list)
                or isinstance(message["ttl_seconds"], bool)
                or not isinstance(message["ttl_seconds"], (int, float))):
            self._send(400)
            return
        try:
            grant = BROKER.issue_grant(
                home_id=mcp_stdio.FIXTURE["home_id"],
                thread_id=message["thread_id"],
                turn_id=message["turn_id"],
                source_ids=message["source_ids"],
                operations=message["operations"],
                ttl_seconds=message["ttl_seconds"],
            )
        except (mcp_stdio.BrokerError, TypeError):
            self._send(403)
            return
        body = json.dumps({"grant_id": grant.grant_id}, separators=(",", ":")).encode()
        self._send(200, body, content_type="application/json; charset=utf-8")

    def _host_revoke(self) -> None:
        if not self._authorized_host():
            self._send(401)
            return
        message = self._read_json()
        if message is None:
            return
        if set(message) != {"grant_id"} or not isinstance(message["grant_id"], str):
            self._send(400)
            return
        try:
            BROKER.revoke_grant(message["grant_id"])
        except mcp_stdio.BrokerError:
            self._send(404)
            return
        self._send(204)

    def _host_session(self, *, bind: bool) -> None:
        if not self._authorized_host():
            self._send(401)
            return
        if not isinstance(BROKER, DurableScopedBroker):
            self._send(404)
            return
        message = self._read_json()
        if message is None:
            return
        expected = {"session_token", "grant_id"} if bind else {"session_token"}
        if (set(message) != expected or not isinstance(message.get("session_token"), str)
                or (bind and (not isinstance(message.get("grant_id"), str) or not message["grant_id"]))):
            self._send(400)
            return
        try:
            if bind:
                BROKER.bind_mcp_session(message["session_token"], message["grant_id"])
            else:
                BROKER.register_mcp_session(message["session_token"])
        except mcp_stdio.BrokerError:
            self._send(403)
            return
        self._send(204)

    def do_GET(self) -> None:
        if urlsplit(self.path).path == "/healthz":
            self._send(200, b"ready", content_type="text/plain; charset=utf-8")
        else:
            self._send(405, b"", content_type="text/plain; charset=utf-8")

    def do_POST(self) -> None:
        path = urlsplit(self.path).path
        if path == "/host/grants":
            self._host_grant()
            return
        if path == "/host/revoke":
            self._host_revoke()
            return
        if path == "/host/sessions/register":
            self._host_session(bind=False)
            return
        if path == "/host/sessions/bind":
            self._host_session(bind=True)
            return
        if path != "/mcp":
            self._send(404)
            return
        session_mode = False
        session_authorization = None
        if not self._authorized():
            authorization = self.headers.get("Authorization", "")
            if not STATE_PATH or not authorization.startswith("Bearer "):
                self._send(401)
                return
            session_token = authorization.removeprefix("Bearer ")
            try:
                known_session, session_authorization = BROKER.mcp_session_authorization(session_token)
            except mcp_stdio.BrokerError as error:
                self._send(401 if error.code == "session_token_invalid" else 503)
                return
            if not known_session:
                self._send(401)
                return
            session_mode = True
        message = self._read_json()
        if message is None:
            return
        requested_protocol = self.headers.get("MCP-Protocol-Version")
        if requested_protocol and requested_protocol not in SUPPORTED_PROTOCOLS:
            self._send(400)
            return
        grant_headers = {
            "grant_id": self.headers.get("X-Habitat-Grant-Id"),
            "thread_id": self.headers.get("X-Habitat-Thread-Id"),
            "turn_id": self.headers.get("X-Habitat-Turn-Id"),
        }
        present_headers = [value is not None for value in grant_headers.values()]
        if session_mode and any(present_headers):
            self._send(400)
            return
        if any(present_headers) and not all(
            isinstance(value, str) and bool(value) for value in grant_headers.values()
        ):
            self._send(400)
            return
        has_grant_context = all(present_headers)
        if has_grant_context and message.get("method") != "tools/call":
            self._send(400)
            return
        try:
            result = mcp_stdio.handle(
                message,
                session_authorization if session_mode else (grant_headers if has_grant_context else None),
                require_authorization=REQUIRE_GRANT_CONTEXT or session_mode,
                broker=BROKER,
                default_grant=DEFAULT_GRANT,
            )
        except Exception:
            request_id = message.get("id")
            result = mcp_stdio.rpc_error(request_id, -32603, "internal error")
        if result is None:
            self._send(202, protocol=requested_protocol or mcp_stdio.PROTOCOL)
            return
        body = json.dumps(result, sort_keys=True, separators=(",", ":")).encode("utf-8")
        response_protocol = requested_protocol
        if message.get("method") == "initialize":
            response_protocol = result.get("result", {}).get("protocolVersion")
        self._send(200, body, content_type="application/json", protocol=response_protocol)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def server_bind(self) -> None:
        # HTTPServer.server_bind calls socket.getfqdn() after binding. On the
        # restricted Darwin child path that reverse lookup can outlast startup;
        # this synthetic adapter only needs the literal bound address.
        TCPServer.server_bind(self)
        self.server_name = str(self.server_address[0])
        self.server_port = int(self.server_address[1])


def bind_address(internal_network: bool) -> str:
    return "0.0.0.0" if internal_network else "127.0.0.1"


def main(argv: list[str] | None = None) -> int:
    if not BEARER_TOKEN or not HOST_BEARER_TOKEN or hmac.compare_digest(BEARER_TOKEN, HOST_BEARER_TOKEN):
        raise SystemExit("distinct synthetic MCP and host bearer tokens are required")
    parser = argparse.ArgumentParser()
    parser.add_argument("--port-file", type=pathlib.Path, required=True)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--internal-network", action="store_true")
    options = parser.parse_args(sys.argv[1:] if argv is None else argv)
    port_file = options.port_file
    if not 0 <= options.port <= 65535:
        raise SystemExit("port must be between 0 and 65535")
    if options.internal_network and options.port == 0:
        raise SystemExit("--internal-network requires an explicit fixed --port")
    server = Server((bind_address(options.internal_network), options.port), Handler)
    port_file.write_text(str(server.server_address[1]), encoding="ascii")
    try:
        server.serve_forever(poll_interval=0.1)
    finally:
        server.server_close()
        try:
            port_file.unlink()
        except FileNotFoundError:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
