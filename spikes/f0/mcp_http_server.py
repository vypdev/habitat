"""Streamable HTTP MCP adapter for a synthetic F0 broker.

This process is a transport experiment. It uses the stdio adapter's bounded
synthetic broker and short-lived fixture grant; it is not a production server.
Bind only to IPv4 loopback; this adapter is for local synthetic transport tests.
"""
from __future__ import annotations

import hmac
import json
import os
import pathlib
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlsplit

import mcp_stdio


MAX_BODY_BYTES = 1_048_576
SUPPORTED_PROTOCOLS = {"2025-11-25", "2025-06-18", "2025-03-26"}
BEARER_TOKEN = os.environ.get("HABITAT_F0_MCP_HTTP_BEARER", "")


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

    def do_GET(self) -> None:
        if urlsplit(self.path).path == "/healthz":
            self._send(200, b"ready", content_type="text/plain; charset=utf-8")
        else:
            self._send(405, b"", content_type="text/plain; charset=utf-8")

    def do_POST(self) -> None:
        if urlsplit(self.path).path != "/mcp":
            self._send(404)
            return
        if not self._authorized():
            self._send(401)
            return
        if self.headers.get_content_type() != "application/json":
            self._send(415)
            return
        raw_length = self.headers.get("Content-Length", "")
        try:
            length = int(raw_length)
        except ValueError:
            self._send(411)
            return
        if length < 1 or length > MAX_BODY_BYTES:
            self._send(413 if length > MAX_BODY_BYTES else 400)
            return
        try:
            message = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send(400)
            return
        if not isinstance(message, dict):
            self._send(400)
            return
        requested_protocol = self.headers.get("MCP-Protocol-Version")
        if requested_protocol and requested_protocol not in SUPPORTED_PROTOCOLS:
            self._send(400)
            return
        try:
            result = mcp_stdio.handle(message)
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


def main(argv: list[str] | None = None) -> int:
    if not BEARER_TOKEN:
        raise SystemExit("synthetic MCP bearer token is required")
    args = list(sys.argv[1:] if argv is None else argv)
    port_file: pathlib.Path | None = None
    while args:
        option = args.pop(0)
        if option == "--port-file" and args:
            port_file = pathlib.Path(args.pop(0))
        else:
            raise SystemExit("usage: mcp_http_server.py --port-file PATH")
    if port_file is None:
        raise SystemExit("a port file is required")
    server = Server(("127.0.0.1", 0), Handler)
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
