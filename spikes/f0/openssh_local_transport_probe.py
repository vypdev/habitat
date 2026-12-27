#!/usr/bin/env python3
"""Probe a disposable, loopback-only non-root OpenSSH forced-command server.

This checks OpenSSH transport controls on native Linux x64 without Docker,
provider credentials, model requests, Home Assistant, package installation, or
external network access. The temporary server and all generated keys are
removed before a sanitized JSON report is written.
"""
from __future__ import annotations

import json
import os
import pathlib
import platform
import pwd
import shutil
import signal
import socket
import subprocess
import tempfile
import threading
import time
from datetime import datetime, timezone


FORCED_MARKER = b"F0_SYNTHETIC_FORCE_COMMAND_OK"
CONTROL_MARKER = b"F0_SYNTHETIC_FORWARD_CONTROL_OK"
FORCED_COMMAND = "/usr/bin/printf F0_SYNTHETIC_FORCE_COMMAND_OK"
EXPECTED_EFFECTIVE_SETTINGS = {
    "authenticationmethods": "publickey",
    "passwordauthentication": "no",
    "kbdinteractiveauthentication": "no",
    "permitrootlogin": "no",
    "permittty": "no",
    "allowtcpforwarding": "no",
    "allowagentforwarding": "no",
    "x11forwarding": "no",
    "allowstreamlocalforwarding": "no",
    "permittunnel": "no",
    "disableforwarding": "yes",
    "forcecommand": FORCED_COMMAND,
}


def effective_settings(output: str) -> dict[str, str]:
    settings: dict[str, str] = {}
    for line in output.splitlines():
        key, separator, value = line.partition(" ")
        if separator:
            settings[key.casefold()] = value.strip()
    return settings


def settings_match(output: str) -> dict[str, bool]:
    settings = effective_settings(output)
    return {
        f"effective_{key}": settings.get(key) == value
        for key, value in EXPECTED_EFFECTIVE_SETTINGS.items()
    }


def _client_env(temp: pathlib.Path) -> dict[str, str]:
    home = temp / "home"
    tmp = temp / "tmp"
    home.mkdir(exist_ok=True)
    tmp.mkdir(exist_ok=True)
    env = {
        "HOME": str(home),
        "LANG": "C.UTF-8",
        "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        "TMPDIR": str(tmp),
    }
    return env


def _run_client(command: list[str], env: dict[str, str], timeout: float = 6) -> subprocess.CompletedProcess[bytes] | None:
    try:
        return subprocess.run(
            command,
            cwd=env["HOME"],
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None


class _LoopbackControl:
    """Reachable synthetic TCP control used to prove forwarding denial."""

    def __init__(self):
        self.listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.listener.bind(("127.0.0.1", 0))
        self.listener.listen(4)
        self.listener.settimeout(0.1)
        self.port = int(self.listener.getsockname()[1])
        self.count = 0
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self.thread.start()

    def _serve(self) -> None:
        while not self.stop_event.is_set():
            try:
                client, _ = self.listener.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            with client:
                self.count += 1
                try:
                    client.recv(128)
                    client.sendall(CONTROL_MARKER)
                except OSError:
                    pass

    def positive_control(self) -> bool:
        try:
            with socket.create_connection(("127.0.0.1", self.port), timeout=1) as client:
                client.sendall(b"synthetic-positive-control")
                return client.recv(128) == CONTROL_MARKER
        except OSError:
            return False

    def close(self) -> None:
        self.stop_event.set()
        self.listener.close()
        self.thread.join(timeout=1)


def _terminate_server(process: subprocess.Popen[bytes] | None) -> bool:
    if process is None:
        return True
    if process.poll() is not None:
        return True
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except OSError:
        try:
            process.terminate()
        except OSError:
            pass
    try:
        process.wait(timeout=2)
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


def _base_report() -> dict:
    return {
        "schema_version": 1,
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "probe": "temporary loopback-only OpenSSH forced-command transport",
        "target": {
            "os": platform.system(),
            "architecture": platform.machine(),
            "execution_mode": "native" if platform.machine() == "x86_64" else "not_qualified",
        },
        "provider_authenticated": False,
        "model_catalog_requested": False,
        "inference": False,
        "home_assistant_access": False,
        "external_network": False,
        "result": "fail",
        "checks": {},
    }


def _tool_version(executable: str) -> str | None:
    try:
        version = subprocess.run(
            [executable, "-V"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    output = (version.stdout or version.stderr).strip().splitlines()
    return output[0][:120] if version.returncode == 0 and output else None


class _ProbeAbort(Exception):
    """Stop checks while still recording temporary-resource cleanup results."""


def run_probe() -> dict:
    report = _base_report()
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        report["result"] = "blocked"
        report["failure_category"] = "target_not_native_linux_x64"
        return report
    if os.geteuid() == 0:
        report["result"] = "blocked"
        report["failure_category"] = "runner_must_not_run_probe_as_root"
        return report

    sshd = shutil.which("sshd")
    ssh = shutil.which("ssh")
    keygen = shutil.which("ssh-keygen")
    if not all((sshd, ssh, keygen)):
        report["result"] = "blocked"
        report["failure_category"] = "openssh_tools_unavailable"
        report["checks"]["openssh_tools_present"] = False
        return report

    report["checks"]["openssh_tools_present"] = True
    report["openssh_versions"] = {
        "sshd": _tool_version(sshd),
        "ssh": _tool_version(ssh),
    }
    report["checks"]["server_process_non_root"] = True
    process: subprocess.Popen[bytes] | None = None
    control: _LoopbackControl | None = None
    cleanup_ok = True
    temp_path: pathlib.Path | None = None
    try:
        with tempfile.TemporaryDirectory(prefix="habitat-f0-sshd-") as temp_name:
            temp = pathlib.Path(temp_name)
            temp_path = temp
            env = _client_env(temp)
            host_key = temp / "host_key"
            client_key = temp / "client_key"
            wrong_client_key = temp / "wrong_client_key"
            wrong_host_key = temp / "wrong_host_key"
            authorized_keys = temp / "authorized_keys"
            known_hosts = temp / "known_hosts"
            wrong_known_hosts = temp / "wrong_known_hosts"
            config = temp / "sshd_config"
            pid_file = temp / "sshd.pid"
            server_stderr = temp / "sshd-stderr.log"

            for key in (host_key, client_key, wrong_client_key, wrong_host_key):
                generated = subprocess.run(
                    [keygen, "-q", "-t", "ed25519", "-N", "", "-f", str(key)],
                    cwd=temp,
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=8,
                    check=False,
                )
                if generated.returncode != 0:
                    report["failure_category"] = "synthetic_key_generation_failed"
                    raise _ProbeAbort

            authorized_keys.write_text(client_key.with_suffix(".pub").read_text(encoding="ascii"), encoding="ascii")
            authorized_keys.chmod(0o600)
            account = pwd.getpwuid(os.geteuid()).pw_name
            user_scope = account if account and all(char.isalnum() or char in "._-" for char in account) else None
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as port_socket:
                port_socket.bind(("127.0.0.1", 0))
                ssh_port = int(port_socket.getsockname()[1])

            directives = [
                f"Port {ssh_port}",
                "ListenAddress 127.0.0.1",
                f"HostKey {host_key}",
                f"PidFile {pid_file}",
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
                f"ForceCommand {FORCED_COMMAND}",
                "UsePAM no",
                "StrictModes no",
                "LogLevel ERROR",
            ]
            if user_scope is not None:
                directives.append(f"AllowUsers {user_scope}")
            config.write_text("\n".join(directives) + "\n", encoding="utf-8")
            config.chmod(0o600)

            syntax = subprocess.run(
                [sshd, "-t", "-f", str(config)],
                cwd=temp,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                check=False,
            )
            report["checks"]["sshd_config_syntax_valid"] = syntax.returncode == 0
            if syntax.returncode != 0:
                report["failure_category"] = "sshd_config_rejected"
                raise _ProbeAbort

            effective = subprocess.run(
                [sshd, "-T", "-f", str(config)],
                cwd=temp,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=5,
                check=False,
            )
            setting_checks = settings_match(effective.stdout) if effective.returncode == 0 else {}
            report["checks"].update(setting_checks)
            report["checks"]["sshd_effective_config_complete"] = len(setting_checks) == len(EXPECTED_EFFECTIVE_SETTINGS)
            if not report["checks"]["sshd_effective_config_complete"] or not all(setting_checks.values()):
                report["failure_category"] = "sshd_effective_config_mismatch"
                raise _ProbeAbort

            control = _LoopbackControl()
            report["checks"]["synthetic_forward_control_reachable"] = control.positive_control()
            report["checks"]["control_count_before_ssh"] = control.count == 1
            if not all(report["checks"][key] for key in ("synthetic_forward_control_reachable", "control_count_before_ssh")):
                report["failure_category"] = "synthetic_forward_positive_control_failed"
                raise _ProbeAbort

            with server_stderr.open("wb") as stderr_file:
                process = subprocess.Popen(
                    [sshd, "-D", "-e", "-f", str(config)],
                    cwd=temp,
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=stderr_file,
                    start_new_session=True,
                )
            ready = False
            deadline = time.monotonic() + 3
            while time.monotonic() < deadline and process.poll() is None:
                try:
                    with socket.create_connection(("127.0.0.1", ssh_port), timeout=0.2):
                        ready = True
                    break
                except OSError:
                    time.sleep(0.05)
            report["checks"]["sshd_listener_loopback_ready"] = ready
            if not ready:
                report["failure_category"] = "sshd_listener_unavailable"
                raise _ProbeAbort

            host_pub = subprocess.run(
                [keygen, "-y", "-f", str(host_key)],
                cwd=temp,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=5,
                check=False,
            )
            wrong_host_pub = subprocess.run(
                [keygen, "-y", "-f", str(wrong_host_key)],
                cwd=temp,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=5,
                check=False,
            )
            if host_pub.returncode != 0 or wrong_host_pub.returncode != 0:
                report["failure_category"] = "host_key_projection_failed"
                raise _ProbeAbort
            host_fields = host_pub.stdout.split()
            wrong_host_fields = wrong_host_pub.stdout.split()
            if len(host_fields) < 2 or len(wrong_host_fields) < 2:
                report["failure_category"] = "host_key_projection_invalid"
                raise _ProbeAbort
            known_hosts.write_text(
                f"[127.0.0.1]:{ssh_port} {host_fields[0]} {host_fields[1]}\n",
                encoding="ascii",
            )
            wrong_known_hosts.write_text(
                f"[127.0.0.1]:{ssh_port} {wrong_host_fields[0]} {wrong_host_fields[1]}\n",
                encoding="ascii",
            )
            for known in (known_hosts, wrong_known_hosts):
                known.chmod(0o600)

            common = [
                ssh,
                "-F", "/dev/null",
                "-p", str(ssh_port),
                "-l", account,
                "-o", "BatchMode=yes",
                "-o", "IdentitiesOnly=yes",
                "-o", "IdentityAgent=none",
                "-o", "PreferredAuthentications=publickey",
                "-o", "StrictHostKeyChecking=yes",
                "-o", "GlobalKnownHostsFile=/dev/null",
                "-o", "UpdateHostKeys=no",
                "-o", "ControlMaster=no",
                "-o", "ControlPath=none",
                "-o", "ConnectTimeout=2",
            ]
            correct = _run_client(
                common + ["-i", str(client_key), "-o", f"UserKnownHostsFile={known_hosts}", "127.0.0.1", "id"],
                env,
            )
            report["checks"]["pinned_host_key_and_public_key_accepted"] = (
                correct is not None and correct.returncode == 0 and correct.stdout == FORCED_MARKER
            )
            report["checks"]["arbitrary_remote_command_replaced_by_forcecommand"] = (
                correct is not None and correct.returncode == 0 and correct.stdout == FORCED_MARKER
            )

            shell = _run_client(
                common + ["-i", str(client_key), "-o", f"UserKnownHostsFile={known_hosts}", "127.0.0.1"],
                env,
            )
            report["checks"]["interactive_shell_request_replaced_by_forcecommand"] = (
                shell is not None and shell.returncode == 0 and shell.stdout == FORCED_MARKER
            )

            wrong_key = _run_client(
                common + ["-i", str(wrong_client_key), "-o", f"UserKnownHostsFile={known_hosts}", "127.0.0.1", "id"],
                env,
            )
            report["checks"]["incorrect_client_key_rejected"] = wrong_key is not None and wrong_key.returncode != 0

            wrong_pin = _run_client(
                common + ["-i", str(client_key), "-o", f"UserKnownHostsFile={wrong_known_hosts}", "127.0.0.1", "id"],
                env,
            )
            report["checks"]["incorrect_host_key_rejected"] = wrong_pin is not None and wrong_pin.returncode != 0

            pty = _run_client(
                common + ["-tt", "-i", str(client_key), "-o", f"UserKnownHostsFile={known_hosts}", "127.0.0.1", "id"],
                env,
            )
            pty_stderr = pty.stderr.lower() if pty is not None else b""
            pty_stdout = pty.stdout.replace(b"\r\n", b"\n") if pty is not None else b""
            report["checks"]["pty_client_completed"] = pty is not None
            report["checks"]["pty_forced_command_exit_zero"] = pty is not None and pty.returncode == 0
            report["checks"]["pty_forced_command_marker_observed"] = FORCED_MARKER in pty_stdout
            report["checks"]["pty_request_denial_reported"] = b"pty allocation request failed" in pty_stderr

            forwarding = _run_client(
                common + ["-W", f"127.0.0.1:{control.port}", "-i", str(client_key), "-o", f"UserKnownHostsFile={known_hosts}", "127.0.0.1"],
                env,
            )
            time.sleep(0.1)
            report["checks"]["direct_tcp_forwarding_denied"] = (
                forwarding is not None and forwarding.returncode != 0 and control.count == 1
            )
            report["checks"]["sshd_remained_live_during_checks"] = process.poll() is None
            required = [key for key in report["checks"] if key != "sshd_remained_live_during_checks"]
            report["result"] = "pass" if all(report["checks"][key] is True for key in required) else "fail"
            if report["result"] != "pass":
                report["failure_category"] = "one_or_more_transport_checks_failed"
    except _ProbeAbort:
        pass
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        report["failure_category"] = type(error).__name__
    finally:
        cleanup_ok = _terminate_server(process)
        if control is not None:
            control.close()

    report["checks"]["server_process_stopped"] = cleanup_ok
    report["checks"]["temporary_storage_removed"] = temp_path is None or not temp_path.exists()
    if report["result"] == "pass" and not (cleanup_ok and report["checks"]["temporary_storage_removed"]):
        report["result"] = "fail"
        report["failure_category"] = "cleanup_incomplete"
    return report


def main() -> int:
    report = run_probe()
    print(json.dumps(report, sort_keys=True, indent=2))
    return 0 if report["result"] in {"pass", "blocked"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
