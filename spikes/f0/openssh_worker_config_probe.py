#!/usr/bin/env python3
"""Validate candidate restricted sshd settings without starting a server.

This is a developer-host syntax preflight only. It creates a temporary host
key, runs sshd's config parser, prints selected effective settings, and removes
all temporary files. It does not open a port or authenticate a client.
"""
from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import tempfile


EXPECTED = {
    "authenticationmethods": "publickey",
    "passwordauthentication": "no",
    "kbdinteractiveauthentication": "no",
    "permitrootlogin": "no",
    "permittty": "no",
    "allowtcpforwarding": "no",
    "allowagentforwarding": "no",
    "x11forwarding": "no",
    "permittunnel": "no",
    "disableforwarding": "yes",
    "permituserenvironment": "no",
    "forcecommand": "/bin/false",
}


def run(command: list[str], *, timeout: float = 10) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def main() -> int:
    sshd = shutil.which("sshd")
    keygen = shutil.which("ssh-keygen")
    if not sshd or not keygen:
        print(json.dumps({"passed": False, "error": "sshd or ssh-keygen unavailable"}))
        return 2

    with tempfile.TemporaryDirectory(prefix="habitat-f0-sshd-config-") as temp_name:
        temp = pathlib.Path(temp_name)
        host_key = temp / "host_key"
        config = temp / "sshd_config"
        generated = run([keygen, "-q", "-t", "ed25519", "-N", "", "-f", str(host_key)])
        if generated.returncode != 0:
            print(json.dumps({"passed": False, "error": "temporary host-key generation failed"}))
            return 2

        config.write_text(
            "\n".join(
                [
                    "Port 2222",
                    "ListenAddress 127.0.0.1",
                    f"HostKey {host_key}",
                    f"PidFile {temp / 'sshd.pid'}",
                    "PubkeyAuthentication yes",
                    "AuthenticationMethods publickey",
                    "PasswordAuthentication no",
                    "KbdInteractiveAuthentication no",
                    "PermitRootLogin no",
                    "PermitTTY no",
                    "AllowTcpForwarding no",
                    "AllowAgentForwarding no",
                    "X11Forwarding no",
                    "PermitTunnel no",
                    "DisableForwarding yes",
                    "PermitUserEnvironment no",
                    "ForceCommand /bin/false",
                    "",
                ]
            ),
            encoding="utf-8",
        )

        syntax = run([sshd, "-t", "-f", str(config)])
        effective = run(
            [
                sshd,
                "-T",
                "-f",
                str(config),
                "-C",
                "user=habitat-worker,host=localhost,addr=127.0.0.1",
            ]
        )
        parsed: dict[str, str] = {}
        if effective.returncode == 0:
            for line in effective.stdout.splitlines():
                key, _, value = line.partition(" ")
                key = key.lower()
                if key in EXPECTED:
                    parsed[key] = value

        checks = {
            "config_syntax_valid": syntax.returncode == 0,
            "effective_settings_match": all(parsed.get(key) == value for key, value in EXPECTED.items()),
            "listener_not_started": True,
            "client_authentication_not_attempted": True,
        }
        result = {
            "probe": "OpenSSH restricted worker configuration preflight",
            "passed": all(checks.values()) and effective.returncode == 0,
            "sshd_version": (run([sshd, "-V"]).stderr.strip() or "unknown"),
            "effective_settings_return_code": effective.returncode,
            "checks": checks,
            "effective_settings": parsed,
            "scope": "Host sshd config parsing only; no listener, client session, package install, model, or Home Assistant access.",
        }
        if effective.returncode != 0:
            result["effective_settings_error"] = effective.stderr.strip().replace(str(temp), "<temporary>")
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
