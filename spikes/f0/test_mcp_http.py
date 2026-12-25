import json
import pathlib
import secrets
import subprocess
import sys
import stat
import tempfile
import time
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from mcp_http_server import bind_address


ROOT = pathlib.Path(__file__).parent


class McpHttpTests(unittest.TestCase):
    def test_listener_defaults_to_loopback_and_requires_explicit_internal_mode(self):
        self.assertEqual(bind_address(False), "127.0.0.1")
        self.assertEqual(bind_address(True), "0.0.0.0")

    def test_bearer_auth_initialize_and_exact_tool_catalog(self):
        token = secrets.token_urlsafe(24)
        host_token = secrets.token_urlsafe(24)
        with tempfile.TemporaryDirectory(prefix="habitat-f0-mcp-http-test-") as temp_name:
            temp = pathlib.Path(temp_name)
            port_file = temp / "port"
            env = {
                "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
                "HOME": str(temp),
                "TMPDIR": str(temp),
                "LANG": "C.UTF-8",
                "PYTHONDONTWRITEBYTECODE": "1",
                "HABITAT_F0_MCP_HTTP_BEARER": token,
                "HABITAT_F0_MCP_HOST_BEARER": host_token,
                "HABITAT_F0_MCP_SOURCE_IDS": "source-ground-plan",
                "HABITAT_F0_MCP_STATE_PATH": str(temp / "synthetic-broker-state.sqlite"),
            }
            process = subprocess.Popen(
                [sys.executable, str(ROOT / "mcp_http_server.py"), "--port-file", str(port_file)],
                cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            try:
                deadline = time.monotonic() + 5
                while not port_file.exists() and process.poll() is None and time.monotonic() < deadline:
                    time.sleep(0.01)
                self.assertTrue(port_file.exists(), "synthetic HTTP server did not start")
                url = f"http://127.0.0.1:{port_file.read_text(encoding='ascii')}/mcp"
                with self.assertRaises(HTTPError) as denied:
                    urlopen(Request(url, data=b"{}", headers={"Content-Type": "application/json"}), timeout=2)
                self.assertEqual(denied.exception.code, 401)
                denied.exception.close()

                def post(message, *, headers=None, endpoint=url):
                    all_headers = {"Content-Type": "application/json", "Authorization": f"Bearer {token}"}
                    all_headers.update(headers or {})
                    request = Request(
                        endpoint,
                        data=json.dumps(message, separators=(",", ":")).encode(),
                        headers=all_headers,
                    )
                    with urlopen(request, timeout=2) as response:
                        body = response.read()
                        return response.status, json.loads(body) if body else None

                status, initialized = post({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                    "protocolVersion": "2025-11-25", "capabilities": {},
                    "clientInfo": {"name": "f0-http-test", "version": "0.1"},
                }})
                self.assertEqual(status, 200)
                self.assertEqual(initialized["result"]["protocolVersion"], "2025-11-25")
                status, notification = post({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
                self.assertEqual(status, 202)
                self.assertIsNone(notification)
                status, listed = post({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
                self.assertEqual(status, 200)
                self.assertEqual(
                    [tool["name"] for tool in listed["result"]["tools"]],
                    ["list_sources", "get_home_model", "propose_patch", "validate_model", "request_clarification"],
                )
                status, unscoped = post({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                    "params": {"name": "list_sources", "arguments": {}}})
                self.assertEqual(status, 200)
                self.assertTrue(unscoped["result"]["isError"])
                self.assertEqual(unscoped["result"]["structuredContent"]["error"], "grant_context_required")

                host_url = url.rsplit("/mcp", 1)[0] + "/host/grants"
                with self.assertRaises(HTTPError) as host_denied:
                    post({"thread_id": "thread-http", "turn_id": "turn-http",
                          "source_ids": ["source-ground-plan"], "operations": ["list_sources"],
                          "ttl_seconds": 60}, endpoint=host_url)
                self.assertEqual(host_denied.exception.code, 401)
                host_denied.exception.close()
                grant_status, grant_response = post(
                    {"thread_id": "thread-http", "turn_id": "turn-http",
                     "source_ids": ["source-ground-plan"], "operations": ["list_sources"],
                     "ttl_seconds": 60},
                    endpoint=host_url,
                    headers={"Authorization": f"Bearer {host_token}"},
                )
                self.assertEqual(grant_status, 200)
                grant_id = grant_response["grant_id"]
                context_headers = {
                    "X-Habitat-Grant-Id": grant_id,
                    "X-Habitat-Thread-Id": "thread-http",
                    "X-Habitat-Turn-Id": "turn-http",
                }
                status, scoped_list = post({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                    "params": {"name": "list_sources", "arguments": {}}}, headers=context_headers)
                self.assertEqual(status, 200)
                self.assertEqual(scoped_list["result"]["structuredContent"]["sources"][0]["id"],
                                 "source-ground-plan")
                wrong_thread_headers = dict(context_headers, **{"X-Habitat-Thread-Id": "other-thread"})
                status, wrong_thread = post({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                    "params": {"name": "list_sources", "arguments": {}}}, headers=wrong_thread_headers)
                self.assertTrue(wrong_thread["result"]["isError"])
                self.assertEqual(wrong_thread["result"]["structuredContent"]["error"], "thread_scope_denied")
                revoke_url = url.rsplit("/mcp", 1)[0] + "/host/revoke"
                revoke_status, _ = post({"grant_id": grant_id}, endpoint=revoke_url,
                    headers={"Authorization": f"Bearer {host_token}"})
                self.assertEqual(revoke_status, 204)
                status, revoked = post({"jsonrpc": "2.0", "id": 6, "method": "tools/call",
                    "params": {"name": "list_sources", "arguments": {}}}, headers=context_headers)
                self.assertTrue(revoked["result"]["isError"])
                self.assertEqual(revoked["result"]["structuredContent"]["error"], "grant_denied")

                restart_status, restart_grant = post(
                    {"thread_id": "thread-before-restart", "turn_id": "turn-before-restart",
                     "source_ids": ["source-ground-plan"], "operations": ["list_sources"],
                     "ttl_seconds": 60},
                    endpoint=host_url,
                    headers={"Authorization": f"Bearer {host_token}"},
                )
                self.assertEqual(restart_status, 200)
                restart_context = {
                    "X-Habitat-Grant-Id": restart_grant["grant_id"],
                    "X-Habitat-Thread-Id": "thread-before-restart",
                    "X-Habitat-Turn-Id": "turn-before-restart",
                }
                status, before_restart = post({"jsonrpc": "2.0", "id": 7, "method": "tools/call",
                    "params": {"name": "list_sources", "arguments": {}}}, headers=restart_context)
                self.assertFalse(before_restart["result"]["isError"])

                process.terminate()
                process.wait(timeout=3)
                port_file.unlink(missing_ok=True)
                process = subprocess.Popen(
                    [sys.executable, str(ROOT / "mcp_http_server.py"), "--port-file", str(port_file)],
                    cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                deadline = time.monotonic() + 5
                while not port_file.exists() and process.poll() is None and time.monotonic() < deadline:
                    time.sleep(0.01)
                self.assertTrue(port_file.exists(), "synthetic HTTP server did not restart")
                restarted_url = f"http://127.0.0.1:{port_file.read_text(encoding='ascii')}/mcp"
                status, after_restart = post({"jsonrpc": "2.0", "id": 8, "method": "tools/call",
                    "params": {"name": "list_sources", "arguments": {}, "_meta": {
                        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                        "io.modelcontextprotocol/clientInfo": {"name": "f0-restart-test", "version": "0.1"},
                        "io.modelcontextprotocol/clientCapabilities": {},
                    }}},
                    endpoint=restarted_url, headers=restart_context)
                self.assertFalse(after_restart["result"]["isError"])
                self.assertEqual(after_restart["result"]["structuredContent"]["sources"][0]["id"],
                                 "source-ground-plan")
                restarted_revoke_url = restarted_url.rsplit("/mcp", 1)[0] + "/host/revoke"
                revoke_status, _ = post({"grant_id": restart_grant["grant_id"]}, endpoint=restarted_revoke_url,
                    headers={"Authorization": f"Bearer {host_token}"})
                self.assertEqual(revoke_status, 204)
                status, after_restart_revoke = post({"jsonrpc": "2.0", "id": 9, "method": "tools/call",
                    "params": {"name": "list_sources", "arguments": {}, "_meta": {
                        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                        "io.modelcontextprotocol/clientInfo": {"name": "f0-revoke-test", "version": "0.1"},
                        "io.modelcontextprotocol/clientCapabilities": {},
                    }}}, endpoint=restarted_url, headers=restart_context)
                self.assertTrue(after_restart_revoke["result"]["isError"])
                self.assertEqual(after_restart_revoke["result"]["structuredContent"]["error"], "grant_denied")
                state_path = temp / "synthetic-broker-state.sqlite"
                self.assertEqual(stat.S_IMODE(state_path.stat().st_mode), 0o600)
                persisted = state_path.read_bytes()
                self.assertNotIn(token.encode(), persisted)
                self.assertNotIn(host_token.encode(), persisted)
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=2)


if __name__ == "__main__":
    unittest.main()
