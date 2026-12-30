#!/usr/bin/env python3
"""Small F0 CONNECT proxy with a fixed OpenAI host allowlist."""
from __future__ import annotations

import argparse
import json
import re
import select
import socket
import socketserver
import threading
from collections import Counter
from http.server import BaseHTTPRequestHandler


ALLOWED_HOSTS = frozenset({"auth.openai.com", "api.openai.com", "chatgpt.com"})
SYNTHETIC_TURN_STORAGE_HOSTS = frozenset({
    "sdmntprcentralus.oaiusercontent.com",
    "sdmntprdenmarkeast.oaiusercontent.com",
    "sdmntpreastus3.oaiusercontent.com",
    "sdmntpritalynorth.oaiusercontent.com",
    "sdmntprnorthcentralus.oaiusercontent.com",
    "sdmntprnortheu.oaiusercontent.com",
    "sdmntprsouthcentralus.oaiusercontent.com",
    "sdmntprwestus.oaiusercontent.com",
    "sdmntprwestus3.oaiusercontent.com",
})
COUNTERS = Counter()
COUNTER_LOCK = threading.Lock()
MAX_CONNECT_IDLE_SECONDS = 180
SAFE_HOST_LABEL = re.compile(r"[A-Za-z0-9.-]{1,253}\Z")


def parse_connect_target(
    target: str,
    allowed_hosts: frozenset[str] = ALLOWED_HOSTS,
) -> tuple[str, int] | None:
    host, separator, raw_port = target.rpartition(":")
    if not separator or not host or not raw_port.isdigit():
        return None
    port = int(raw_port)
    normalized_host = host.lower().rstrip(".")
    if normalized_host not in allowed_hosts or port != 443:
        return None
    return normalized_host, port


def denied_target_label(target: str) -> str | None:
    """Return only a syntactically safe host and port for aggregate denial metrics."""
    host, separator, raw_port = target.rpartition(":")
    if not separator or not SAFE_HOST_LABEL.fullmatch(host) or not raw_port.isdigit() or len(raw_port) > 5:
        return None
    port = int(raw_port)
    if not 1 <= port <= 65535:
        return None
    return f"{host.lower().rstrip('.')}:{port}"


def _record(kind: str, host: str | None = None) -> None:
    with COUNTER_LOCK:
        COUNTERS[kind] += 1
        if host is not None:
            COUNTERS[f"{kind}:{host}"] += 1


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, _format: str, *_args: object) -> None:
        return

    def do_GET(self) -> None:
        if self.path == "/healthz":
            payload = b"ready"
            self.send_response(200)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        if self.path == "/policy":
            allowed_hosts = getattr(self.server, "allowed_hosts", ALLOWED_HOSTS)
            payload = json.dumps(
                {"allowed_connect_targets": [f"{host}:443" for host in sorted(allowed_hosts)]},
                separators=(",", ":"),
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        if self.path == "/metrics":
            with COUNTER_LOCK:
                payload = json.dumps(dict(sorted(COUNTERS.items())), separators=(",", ":")).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        self.send_error(404)

    def do_CONNECT(self) -> None:
        allowed_hosts = getattr(self.server, "allowed_hosts", ALLOWED_HOSTS)
        parsed = parse_connect_target(self.path, allowed_hosts)
        if parsed is None:
            label = denied_target_label(self.path)
            _record("denied", label)
            self.send_error(403)
            return
        host, port = parsed
        try:
            upstream = socket.create_connection((host, port), timeout=10)
        except OSError:
            _record("connect_error", host)
            self.send_error(502)
            return
        _record("allowed", host)
        self.send_response_only(200, "Connection Established")
        self.end_headers()
        self.wfile.flush()
        try:
            while True:
                readable, _, exceptional = select.select(
                    [self.connection, upstream], [], [self.connection, upstream], MAX_CONNECT_IDLE_SECONDS,
                )
                if exceptional or not readable:
                    return
                for source in readable:
                    data = source.recv(65536)
                    if not data:
                        return
                    destination = upstream if source is self.connection else self.connection
                    destination.sendall(data)
        except OSError:
            return
        finally:
            upstream.close()


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--allow-auth-and-api-only", action="store_true",
        help="restrict CONNECT destinations to auth.openai.com:443 and api.openai.com:443",
    )
    parser.add_argument(
        "--allow-synthetic-turn-storage-hosts", action="store_true",
        help="add only the nine exact OpenAI content hosts recorded for the synthetic F0 turn",
    )
    args = parser.parse_args()
    allowed_hosts = (
        frozenset({"auth.openai.com", "api.openai.com"})
        if args.allow_auth_and_api_only else ALLOWED_HOSTS
    )
    if args.allow_synthetic_turn_storage_hosts:
        allowed_hosts = allowed_hosts | SYNTHETIC_TURN_STORAGE_HOSTS
    with Server(("0.0.0.0", 3128), Handler) as server:
        server.allowed_hosts = allowed_hosts
        server.serve_forever(poll_interval=0.25)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
