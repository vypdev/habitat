#!/usr/bin/env python3
"""Serve one temporary, forced OpenSSH session from a native x64 runner.

Home Assistant Terminal connects with a one-use Ed25519 key and a pinned
ephemeral host key. OpenSSH forces a fixed launcher which starts stable Codex
App Server directly on stdio inside a no-network Bubblewrap namespace. The
caller sends only synthetic initialize/thread-start JSON-RPC and closes stdin.
No model, provider authentication, HA API, or household data is used.
"""
from __future__ import annotations

import errno
import ipaddress
import json
import os
import pathlib
import platform
import pwd
import re
import shutil
import signal
import shlex
import socket
import subprocess
import tempfile
import time
from contextlib import contextmanager


PORT = 2223
TARGET_HOST = "ubuntu.runner"
EXPECTED_SSHD_SETTINGS = {
    "authenticationmethods": "publickey",
    "pubkeyauthentication": "yes",
    "passwordauthentication": "no",
    "permitemptypasswords": "no",
    "kbdinteractiveauthentication": "no",
    "permitrootlogin": "no",
    "permittty": "no",
    "allowtcpforwarding": "no",
    "allowagentforwarding": "no",
    "x11forwarding": "no",
    "allowstreamlocalforwarding": "no",
    "permittunnel": "no",
    "disableforwarding": "yes",
    "permituserenvironment": "no",
    "permituserrc": "no",
    "strictmodes": "yes",
}


class ProbeError(RuntimeError):
    """Fixed-category probe failure without command output or secret material."""

    def __init__(self, category: str):
        super().__init__(category)
        self.category = category


def _run(args: list[str], *, timeout: float = 10, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, timeout=timeout, check=False, env=env,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise ProbeError("required_command_failed") from error


def _parse_public_key(value: str) -> tuple[str, str]:
    lines = value.splitlines()
    if len(lines) != 1 or len(value) > 1024:
        raise ProbeError("client_key_shape_invalid")
    parts = lines[0].strip().split()
    if len(parts) < 2 or parts[0] != "ssh-ed25519":
        raise ProbeError("client_key_must_be_ed25519")
    key_type, key_blob = parts[0], parts[1]
    if not re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", key_blob):
        raise ProbeError("client_key_blob_invalid")
    return key_type, key_blob


def _one_shot_claim_statement(claim_file: pathlib.Path) -> str:
    if not claim_file.is_absolute() or any(ch in str(claim_file) for ch in "\r\n\x00"):
        raise ProbeError("claim_path_invalid")
    quoted = shlex.quote(str(claim_file))
    return f"if ! ( set -C; : > {quoted} ) 2>/dev/null; then exit 73; fi"


def _effective_settings(output: str) -> dict[str, str]:
    settings: dict[str, str] = {}
    for line in output.splitlines():
        key, separator, value = line.partition(" ")
        if separator:
            settings[key.casefold()] = value.strip()
    return settings


def _port_bind_failure_category(error: OSError) -> str:
    """Return a fixed diagnostic category without retaining OS error text."""
    if error.errno == errno.EADDRINUSE:
        return "temporary_ssh_port_in_use"
    if error.errno == errno.EADDRNOTAVAIL:
        return "temporary_ssh_address_unavailable"
    if error.errno in (errno.EACCES, errno.EPERM):
        return "temporary_ssh_port_permission_denied"
    return "temporary_ssh_port_bind_error"


def _matched_runner_address() -> str:
    ip_command = shutil.which("ip")
    if not ip_command:
        raise ProbeError("interface_inventory_unavailable")
    resolved = {
        str(ipaddress.IPv4Address(item[4][0]))
        for item in socket.getaddrinfo(TARGET_HOST, PORT, socket.AF_INET, socket.SOCK_STREAM)
    }
    if len(resolved) != 1:
        raise ProbeError("target_dns_not_single_ipv4")
    result = _run([ip_command, "-j", "-4", "address", "show"])
    if result.returncode != 0:
        raise ProbeError("interface_inventory_unavailable")
    local: set[str] = set()
    try:
        rows = json.loads(result.stdout)
        for interface in rows:
            for entry in interface.get("addr_info", []):
                if entry.get("family") == "inet" and entry.get("local"):
                    local.add(str(ipaddress.IPv4Address(entry["local"])))
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
        raise ProbeError("interface_inventory_unavailable") from error
    matched = resolved.intersection(local)
    if len(matched) != 1:
        raise ProbeError("target_does_not_match_one_runner_interface")
    return next(iter(matched))


def _write_launcher(
    path: pathlib.Path,
    *,
    package_dir: pathlib.Path,
    node_path: pathlib.Path,
    completion_file: pathlib.Path,
) -> None:
    claim_file = completion_file.with_name(completion_file.name + ".claimed")
    for item in (package_dir, node_path, completion_file, claim_file):
        if not item.is_absolute() or any(ch in str(item) for ch in "\r\n\x00"):
            raise ProbeError("launcher_path_invalid")
    node_dir = node_path.parent
    node_name = node_path.name
    if not re.fullmatch(r"[A-Za-z0-9._+-]+", node_name):
        raise ProbeError("node_executable_name_invalid")
    bind_lib64 = f"  --ro-bind /lib64 /lib64 {chr(92)}\n" if pathlib.Path("/lib64").exists() else ""
    claim = _one_shot_claim_statement(claim_file)
    script = f'''#!/bin/sh
set +e
{claim}
/usr/bin/bwrap \\
  --die-with-parent --new-session \\
  --unshare-user --unshare-pid --unshare-net --unshare-ipc --unshare-uts \\
  --clearenv --cap-drop ALL \\
  --ro-bind /usr /usr \\
  --ro-bind /lib /lib \\
{bind_lib64}\
  --proc /proc --dev /dev --tmpfs /tmp \\
  --dir /runtime \\
  --ro-bind {shlex.quote(str(node_dir))} /runtime/node \\
  --ro-bind {shlex.quote(str(package_dir))} /runtime/codex \\
  --dir /tmp/home --dir /tmp/codex-home --dir /tmp/workspace --dir /tmp/logs \\
  --chdir /tmp/workspace \\
  --setenv PATH /runtime/node:/usr/bin:/bin \\
  --setenv HOME /tmp/home \\
  --setenv CODEX_HOME /tmp/codex-home \\
  --setenv TMPDIR /tmp \\
  --setenv LANG C.UTF-8 \\
  --setenv PWD /tmp/workspace \\
  -- \\
  /runtime/node/{node_name} \\
  /runtime/codex/node_modules/@openai/codex/bin/codex.js \\
  app-server --disable shell_tool --stdio --log-dir /tmp/logs
worker_exit=$?
umask 077
printf '%s\\n' "$worker_exit" > {shlex.quote(str(completion_file))}
exit "$worker_exit"
'''
    path.write_text(script, encoding="ascii")
    path.chmod(0o700)


@contextmanager
def _cleanup_on_termination():
    previous: dict[int, signal.Handlers] = {}

    def interrupt(signum: int, _frame: object) -> None:
        raise ProbeError("probe_interrupted")

    for signum in (signal.SIGTERM, signal.SIGINT):
        previous[signum] = signal.getsignal(signum)
        signal.signal(signum, interrupt)
    try:
        yield
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)


def run_probe() -> int:
    if platform.system() != "Linux" or platform.machine() != "x86_64" or os.geteuid() == 0:
        raise ProbeError("target_not_native_linux_x64_non_root")

    sshd = "/usr/sbin/sshd"
    keygen = shutil.which("ssh-keygen")
    bwrap = "/usr/bin/bwrap"
    node_raw = os.environ.get("HABITAT_F0_HA_SSH_NODE", "")
    package_raw = os.environ.get("HABITAT_F0_HA_SSH_CODEX_PACKAGE_DIR", "")
    client_key = os.environ.get("HABITAT_F0_HA_SSH_CLIENT_PUBLIC_KEY", "")
    runner_temp = os.environ.get("RUNNER_TEMP", "")
    if not all((pathlib.Path(sshd).is_file(), pathlib.Path(bwrap).is_file(), keygen)):
        raise ProbeError("openssh_or_bwrap_missing")
    node_path = pathlib.Path(node_raw).resolve()
    package_dir = pathlib.Path(package_raw).resolve()
    if not node_path.is_file() or not (package_dir / "node_modules/@openai/codex/bin/codex.js").is_file():
        raise ProbeError("pinned_runtime_missing")
    key_type, key_blob = _parse_public_key(client_key)
    bind_address = _matched_runner_address()
    account = pwd.getpwuid(os.geteuid()).pw_name
    if not re.fullmatch(r"[A-Za-z0-9._-]+", account):
        raise ProbeError("runner_username_invalid")
    temp_root = pathlib.Path(runner_temp).resolve()
    if not temp_root.is_dir():
        raise ProbeError("runner_temp_missing")

    process: subprocess.Popen[bytes] | None = None
    with tempfile.TemporaryDirectory(prefix="habitat-f0-ha-ssh-", dir=temp_root) as temp_name:
        temp = pathlib.Path(temp_name)
        temp.chmod(0o700)
        home = temp / "home"
        home.mkdir(mode=0o700)
        host_key = temp / "host_ed25519"
        host_pub = temp / "host_ed25519.pub"
        authorized_keys = temp / "authorized_keys"
        config = temp / "sshd_config"
        completion_file = temp / "worker_exit_status"
        launcher = temp / "worker-launcher"
        server_log = temp / "sshd.log"
        generated = _run([keygen, "-q", "-t", "ed25519", "-N", "", "-f", str(host_key)], timeout=8)
        if generated.returncode != 0:
            raise ProbeError("host_key_generation_failed")
        host_key.chmod(0o600)
        host_pub.chmod(0o600)
        fingerprint_result = _run([keygen, "-lf", str(host_pub)], timeout=5)
        if fingerprint_result.returncode != 0:
            raise ProbeError("host_key_fingerprint_failed")
        fingerprint_match = re.search(r"\bSHA256:[A-Za-z0-9+/]{43}\b", fingerprint_result.stdout)
        if not fingerprint_match:
            raise ProbeError("host_key_fingerprint_invalid")
        host_fingerprint = fingerprint_match.group(0)

        _write_launcher(
            launcher, package_dir=package_dir,
            node_path=node_path, completion_file=completion_file,
        )
        forced = str(launcher)
        escaped_forced = forced.replace("\\", "\\\\").replace('"', '\\"')
        authorized_keys.write_text(
            f'restrict,command="{escaped_forced}" {key_type} {key_blob}\n', encoding="ascii",
        )
        authorized_keys.chmod(0o600)

        directives = [
            f"Port {PORT}",
            f"ListenAddress {bind_address}",
            f"HostKey {host_key}",
            f"PidFile {temp / 'sshd.pid'}",
            f"AuthorizedKeysFile {authorized_keys}",
            "AuthenticationMethods publickey",
            "PubkeyAuthentication yes",
            "PasswordAuthentication no",
            "KbdInteractiveAuthentication no",
            "PermitRootLogin no",
            "PermitTTY no",
            "AllowTcpForwarding no",
            "AllowAgentForwarding no",
            "X11Forwarding no",
            "AllowStreamLocalForwarding no",
            "PermitTunnel no",
            "DisableForwarding yes",
            "PermitUserEnvironment no",
            "PermitUserRC no",
            "UsePAM no",
            "StrictModes yes",
            "MaxSessions 1",
            f"AllowUsers {account}",
            f"ForceCommand {forced}",
            "LogLevel QUIET",
        ]
        config.write_text("\n".join(directives) + "\n", encoding="ascii")
        config.chmod(0o600)
        syntax = _run([sshd, "-t", "-f", str(config)], timeout=5)
        if syntax.returncode != 0:
            raise ProbeError("sshd_config_rejected")
        effective = _run([
            sshd, "-T", "-f", str(config),
            "-C", f"user={account},host={TARGET_HOST},addr={bind_address}",
        ], timeout=5)
        if effective.returncode != 0:
            raise ProbeError("sshd_effective_config_unavailable")
        parsed = _effective_settings(effective.stdout)
        if any(parsed.get(key) != value for key, value in EXPECTED_SSHD_SETTINGS.items()):
            raise ProbeError("sshd_effective_security_policy_mismatch")
        if parsed.get("forcecommand") != forced:
            raise ProbeError("sshd_forced_command_mismatch")

        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as port_check:
                port_check.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                port_check.bind((bind_address, PORT))
        except OSError as error:
            raise ProbeError(_port_bind_failure_category(error)) from error

        safe_env = {"PATH": "/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(temp), "LANG": "C.UTF-8"}
        with server_log.open("wb") as log_file:
            try:
                process = subprocess.Popen(
                    [sshd, "-D", "-e", "-f", str(config)],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=log_file,
                    env=safe_env, start_new_session=True,
                )
                deadline = time.monotonic() + 4
                ready = False
                while time.monotonic() < deadline and process.poll() is None:
                    try:
                        with socket.create_connection((bind_address, PORT), timeout=0.15):
                            ready = True
                            break
                    except OSError:
                        time.sleep(0.05)
                if not ready:
                    raise ProbeError("temporary_sshd_failed_to_start")

                print(json.dumps({
                    "status": "ready_for_one_HA_Terminal_session",
                    "ssh_target": TARGET_HOST,
                    "ssh_port": PORT,
                    "ssh_user": account,
                    "ed25519_host_key_fingerprint": host_fingerprint,
                    "runner_address_logged": False,
                    "client_private_key_requested": False,
                    "authentication": "one-use Ed25519 public key only",
                    "forced_command": "isolated stable Codex App Server --stdio",
                    "pty": False,
                    "forwarding": False,
                    "session_deadline_seconds": 360,
                }, separators=(",", ":")), flush=True)

                deadline = time.monotonic() + 360
                while time.monotonic() < deadline and process.poll() is None:
                    if completion_file.is_file():
                        break
                    time.sleep(0.2)
                completed = completion_file.is_file()
                status = None
                if completed:
                    try:
                        status_text = completion_file.read_text(encoding="ascii").strip()
                        status = int(status_text)
                    except (OSError, ValueError) as error:
                        raise ProbeError("worker_exit_status_invalid") from error
            finally:
                stopped = _stop_server(process)
                process = None
            result = {
                "status": "worker_command_completed" if completed else "session_deadline_expired",
                "worker_exit_code": status,
                "server_stopped": stopped,
                "temporary_keys_removed": True,
                "provider_authenticated": False,
                "model_catalog_requested": False,
                "inference": False,
                "home_assistant_api_accessed": False,
            }
            print(json.dumps(result, separators=(",", ":")), flush=True)
            return 0 if completed and status == 0 and stopped else 1
    return 1


def _stop_server(process: subprocess.Popen[bytes] | None) -> bool:
    if process is None or process.poll() is not None:
        return True
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except OSError:
        try:
            process.terminate()
        except OSError:
            pass
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            try:
                process.kill()
            except OSError:
                pass
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            return False
    return process.poll() is not None


def main() -> int:
    try:
        with _cleanup_on_termination():
            return run_probe()
    except ProbeError as error:
        print(json.dumps({
            "status": "fail_closed",
            "failure_category": error.category,
            "provider_authenticated": False,
            "model_catalog_requested": False,
            "inference": False,
            "home_assistant_api_accessed": False,
        }, separators=(",", ":")), flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
