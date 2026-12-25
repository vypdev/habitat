import json
import pathlib
import secrets
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen


ROOT = pathlib.Path(__file__).parent


class McpHttpTests(unittest.TestCase):
    def test_bearer_auth_initialize_and_exact_tool_catalog(self):
        token = secrets.token_urlsafe(24)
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
                "HABITAT_F0_MCP_SOURCE_IDS": "source-ground-plan",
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

                def post(message):
                    request = Request(
                        url,
                        data=json.dumps(message, separators=(",", ":")).encode(),
                        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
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
