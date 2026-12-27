#!/usr/bin/env python3
"""No-model App Server MCP-child probe using the experimental Linux wrapper."""
from __future__ import annotations

import http.server
import os
import socket
import threading

from app_server_mcp_probe import main as app_server_mcp_probe


class _ControlHttpHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.request_count += 1
        body = b"F0_SYNTHETIC_CONTROL_OK"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, _format, *_args):
        return


class SyntheticControlEndpoints:
    """Reachable loopback HTTP and pathname Unix sockets for pre/post controls."""

    def __init__(self):
        self.http = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _ControlHttpHandler)
        self.http.daemon_threads = True
        self.http.request_count = 0
        self.http_thread = threading.Thread(target=self.http.serve_forever, daemon=True)
        self.http_thread.start()
        self.unix_path = f"/tmp/habitat-f0-control-{os.getpid()}.sock"
        self.unix = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.unix.bind(self.unix_path)
        self.unix.listen(4)
        self.unix.settimeout(0.1)
        self.unix_requests = 0
        self.stop_unix = threading.Event()
        self.unix_thread = threading.Thread(target=self._serve_unix, daemon=True)
        self.unix_thread.start()

    @property
    def http_url(self) -> str:
        return f"http://127.0.0.1:{self.http.server_port}/synthetic"

    def _serve_unix(self):
        while not self.stop_unix.is_set():
            try:
                connection, _ = self.unix.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            with connection:
                connection.settimeout(1)
                try:
                    connection.recv(128)
                    self.unix_requests += 1
                    connection.sendall(b"F0_SYNTHETIC_CONTROL_OK")
                except OSError:
                    pass

    def counts(self) -> dict[str, int]:
        return {"http": self.http.request_count, "unix": self.unix_requests}

    def close(self):
        self.stop_unix.set()
        self.unix.close()
        self.unix_thread.join(timeout=1)
        self.http.shutdown()
        self.http.server_close()
        self.http_thread.join(timeout=1)
        try:
            os.unlink(self.unix_path)
        except FileNotFoundError:
            pass


def main() -> int:
    controls = SyntheticControlEndpoints()
    try:
        return app_server_mcp_probe(
            landlock=True,
            control_endpoints=controls,
            model_name=None,
        )
    finally:
        controls.close()


if __name__ == "__main__":
    raise SystemExit(main())
