from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from runner_sshd_policy import (  # noqa: E402
    classify_sshd_error,
    ed25519_fingerprint_matches,
    parse_unique_ed25519_fingerprint,
    valid_ed25519_fingerprint,
)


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


class Ed25519FingerprintTests(unittest.TestCase):
    fingerprint = "SHA256:" + "A" * 43

    def test_valid_fingerprint_and_exact_match(self) -> None:
        self.assertTrue(valid_ed25519_fingerprint(self.fingerprint))
        self.assertTrue(ed25519_fingerprint_matches(self.fingerprint, self.fingerprint))

    def test_rejects_malformed_and_mismatched_fingerprints(self) -> None:
        self.assertFalse(valid_ed25519_fingerprint("SHA256:short"))
        self.assertFalse(ed25519_fingerprint_matches("", self.fingerprint))
        self.assertFalse(ed25519_fingerprint_matches(self.fingerprint, "SHA256:other"))

    def test_parses_one_unique_fingerprint_without_returning_other_fields(self) -> None:
        output = f"256 {self.fingerprint} ubuntu.runner (ED25519)\n"
        self.assertEqual(parse_unique_ed25519_fingerprint(output), self.fingerprint)

    def test_refuses_ambiguous_or_empty_key_scan_output(self) -> None:
        first = self.fingerprint
        second = "SHA256:" + "B" * 43
        self.assertIsNone(parse_unique_ed25519_fingerprint(""))
        self.assertIsNone(parse_unique_ed25519_fingerprint(
            f"256 {first} host-a (ED25519)\n256 {second} host-b (ED25519)\n"
        ))


if __name__ == "__main__":
    unittest.main()
