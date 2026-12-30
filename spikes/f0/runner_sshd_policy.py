"""Sanitize sshd and non-interactive sudo diagnostics to fixed categories."""
from __future__ import annotations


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
