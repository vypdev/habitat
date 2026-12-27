from __future__ import annotations

import unittest

from openssh_local_transport_probe import (
    EXPECTED_EFFECTIVE_SETTINGS,
    FORCED_COMMAND,
    effective_settings,
    settings_match,
)


class OpenSSHLocalTransportProbeTests(unittest.TestCase):
    def test_effective_settings_parse_canonical_sshd_output(self):
        output = "\n".join(f"{key} {value}" for key, value in EXPECTED_EFFECTIVE_SETTINGS.items())
        self.assertEqual(effective_settings(output), EXPECTED_EFFECTIVE_SETTINGS)
        self.assertTrue(all(settings_match(output).values()))

    def test_effective_settings_reject_forwarding_or_root_regressions(self):
        settings = dict(EXPECTED_EFFECTIVE_SETTINGS)
        settings["allowtcpforwarding"] = "yes"
        settings["permitrootlogin"] = "yes"
        settings["forcecommand"] = "/bin/sh"
        output = "\n".join(f"{key} {value}" for key, value in settings.items())
        checks = settings_match(output)
        self.assertFalse(checks["effective_allowtcpforwarding"])
        self.assertFalse(checks["effective_permitrootlogin"])
        self.assertFalse(checks["effective_forcecommand"])
        self.assertEqual(FORCED_COMMAND, EXPECTED_EFFECTIVE_SETTINGS["forcecommand"])

    def test_malformed_or_missing_sshd_settings_fail_closed(self):
        checks = settings_match("passwordauthentication no\npermittty no\n")
        self.assertEqual(len(checks), len(EXPECTED_EFFECTIVE_SETTINGS))
        self.assertFalse(all(checks.values()))


if __name__ == "__main__":
    unittest.main()
