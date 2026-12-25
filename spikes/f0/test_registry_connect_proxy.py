from __future__ import annotations

import unittest

from registry_connect_proxy import ALLOWED_HOSTS
from restricted_connect_proxy import parse_connect_target


class RegistryConnectProxyTests(unittest.TestCase):
    def test_only_npm_registry_on_tls_port_is_allowed(self) -> None:
        self.assertEqual(ALLOWED_HOSTS, frozenset({"registry.npmjs.org"}))
        self.assertEqual(
            parse_connect_target("registry.npmjs.org:443", ALLOWED_HOSTS),
            ("registry.npmjs.org", 443),
        )
        self.assertEqual(
            parse_connect_target("REGISTRY.NPMJS.ORG.:443", ALLOWED_HOSTS),
            ("registry.npmjs.org", 443),
        )
        for target in (
            "registry.npmjs.org:80",
            "registry.npmjs.org.evil.example:443",
            "npmjs.org:443",
            "auth.openai.com:443",
        ):
            with self.subTest(target=target):
                self.assertIsNone(parse_connect_target(target, ALLOWED_HOSTS))


if __name__ == "__main__":
    unittest.main()
