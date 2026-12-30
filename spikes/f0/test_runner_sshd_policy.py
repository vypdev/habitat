from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from runner_sshd_policy import classify_sshd_error  # noqa: E402


class SshdErrorCategoryTests(unittest.TestCase):
    def test_known_sshd_and_sudo_failures_use_fixed_categories(self) -> None:
        cases = (
            ("sudo: a password is required", "sudo_authentication_required"),
            ("sudo: a terminal is required to read the password", "sudo_authentication_required"),
            ("user is not allowed to execute this command", "sudo_command_denied"),
            ("Permission denied: /etc/ssh/ssh_host_ed25519_key", "permission_denied"),
            ("Unable to load host key: /etc/ssh/ssh_host_ed25519_key", "host_key_read_unavailable"),
            ("Bad configuration option: synthetic", "configuration_error"),
            ("sshd must be run as root", "requires_root"),
            ("unrecognized diagnostic with private sentinel", "other"),
        )
        for stderr, expected in cases:
            with self.subTest(expected=expected):
                result = classify_sshd_error(stderr)
                self.assertEqual(result, expected)
                self.assertNotIn("private sentinel", result)
                self.assertNotIn("/etc/ssh", result)


if __name__ == "__main__":
    unittest.main()
