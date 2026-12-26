import unittest
import socket
import threading
from urllib.request import urlopen

from restricted_connect_proxy import (
    ALLOWED_HOSTS,
    COUNTER_LOCK,
    COUNTERS,
    Handler,
    Server,
    SYNTHETIC_TURN_STORAGE_HOSTS,
    denied_target_label,
    parse_connect_target,
)


class RestrictedConnectProxyTests(unittest.TestCase):
    def test_exact_approved_hosts_on_tls_port_are_allowed(self):
        self.assertEqual(parse_connect_target("auth.openai.com:443"), ("auth.openai.com", 443))
        self.assertEqual(parse_connect_target("API.OPENAI.COM:443"), ("api.openai.com", 443))
        self.assertEqual(parse_connect_target("chatgpt.com:443"), ("chatgpt.com", 443))

    def test_other_hosts_and_ports_are_denied(self):
        for target in (
            "homeassistant.local:8123",
            "127.0.0.1:443",
            "api.openai.com:80",
            "api.openai.com:444",
            "api.openai.com.evil.example:443",
            "chatgpt.com:444",
            "chatgpt.com.evil.example:443",
        ):
            with self.subTest(target=target):
                self.assertIsNone(parse_connect_target(target))

    def test_synthetic_turn_storage_allowlist_is_exact_and_opt_in(self):
        extended_hosts = ALLOWED_HOSTS | SYNTHETIC_TURN_STORAGE_HOSTS
        self.assertEqual(len(SYNTHETIC_TURN_STORAGE_HOSTS), 9)
        for host in SYNTHETIC_TURN_STORAGE_HOSTS:
            with self.subTest(host=host):
                self.assertIsNone(parse_connect_target(f"{host}:443"))
                self.assertEqual(parse_connect_target(f"{host}:443", extended_hosts), (host, 443))
        self.assertIsNone(parse_connect_target("sdmntprwestus4.oaiusercontent.com:443", extended_hosts))
        self.assertIsNone(parse_connect_target("sdmntprwestus.oaiusercontent.com:8443", extended_hosts))

    def test_strict_catalog_allowlist_excludes_chatgpt(self):
        strict_hosts = frozenset({"auth.openai.com", "api.openai.com"})
        self.assertEqual(parse_connect_target("auth.openai.com:443", strict_hosts), ("auth.openai.com", 443))
        self.assertEqual(parse_connect_target("api.openai.com:443", strict_hosts), ("api.openai.com", 443))
        self.assertIsNone(parse_connect_target("chatgpt.com:443", strict_hosts))

    def test_malformed_connect_targets_are_denied(self):
        for target in ("", "api.openai.com", ":443", "[::1]:443", "api.openai.com:abc"):
            with self.subTest(target=target):
                self.assertIsNone(parse_connect_target(target))

    def test_denial_metrics_keep_only_safe_host_and_port(self):
        self.assertEqual(denied_target_label("not-approved.example:443"), "not-approved.example:443")
        for target in (
            "user:user@invalid.test:443",
            "https://not-approved.example:443/path",
            "not-approved.example:99999",
            "not-approved.example:abc",
            "[2001:db8::1]:443",
        ):
            with self.subTest(target=target):
                self.assertIsNone(denied_target_label(target))

    def test_live_proxy_denies_unapproved_connect_without_opening_upstream(self):
        with COUNTER_LOCK:
            COUNTERS.clear()
        with Server(("127.0.0.1", 0), Handler) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                with socket.create_connection(server.server_address, timeout=2) as client:
                    client.sendall(b"CONNECT not-approved.example:443 HTTP/1.1\r\nHost: not-approved.example:443\r\n\r\n")
                    response = client.recv(1024)
                self.assertIn(b"403", response)
                with urlopen(f"http://127.0.0.1:{server.server_address[1]}/metrics", timeout=2) as response:
                    metrics = response.read().decode("utf-8")
                self.assertIn('"denied":1', metrics)
                self.assertIn('"denied:not-approved.example:443":1', metrics)
                self.assertNotIn("HTTP/1.1", metrics)
            finally:
                server.shutdown()
                worker.join(timeout=2)

    def test_live_policy_reports_only_the_configured_exact_hosts(self):
        import json

        with Server(("127.0.0.1", 0), Handler) as server:
            server.allowed_hosts = ALLOWED_HOSTS | SYNTHETIC_TURN_STORAGE_HOSTS
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                with urlopen(f"http://127.0.0.1:{server.server_address[1]}/policy", timeout=2) as response:
                    policy = json.loads(response.read())
                self.assertEqual(
                    policy["allowed_connect_targets"],
                    sorted(f"{host}:443" for host in server.allowed_hosts),
                )
            finally:
                server.shutdown()
                worker.join(timeout=2)

if __name__ == "__main__":
    unittest.main()
