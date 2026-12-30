"""Sanitize sshd and non-interactive sudo diagnostics to fixed categories."""
from __future__ import annotations

import re

_ED25519_FINGERPRINT = re.compile(r"SHA256:[A-Za-z0-9+/]{43}")


def parse_unique_ed25519_fingerprint(output: str) -> str | None:
    """Return one ssh-keygen fingerprint from local output, or no result."""
    fingerprints = set()
    for line in output.splitlines():
        fields = line.split()
        if len(fields) >= 2 and _ED25519_FINGERPRINT.fullmatch(fields[1]):
            fingerprints.add(fields[1])
    if len(fingerprints) == 1:
        return next(iter(fingerprints))
    return None


def valid_ed25519_fingerprint(value: object) -> bool:
    return isinstance(value, str) and _ED25519_FINGERPRINT.fullmatch(value) is not None


def ed25519_fingerprint_matches(expected: object, observed: object) -> bool:
    return valid_ed25519_fingerprint(expected) and expected == observed


def classify_sshd_error(error_text: str) -> str:
    """Return a fixed diagnostic category without retaining command output."""
    text = " ".join(error_text.lower().split())
    if "a terminal is required to read the password" in text or "a password is required" in text:
        return "sudo_authentication_required"
    if "not allowed to execute" in text or "not in the sudoers" in text:
        return "sudo_command_denied"
    if "permission denied" in text:
        return "permission_denied"
    if "no hostkeys available" in text or "unable to load host key" in text:
        return "host_key_read_unavailable"
    if "bad configuration" in text or "unsupported option" in text:
        return "configuration_error"
    if "must be run as root" in text or "must be run as the superuser" in text:
        return "requires_root"
    return "other"
