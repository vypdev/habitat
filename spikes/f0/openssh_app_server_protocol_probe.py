#!/usr/bin/env python3
"""Exercise a pinned OpenSSH stdio session to the F0 App Server.

The probe builds from already-cached ARM64 images with networking disabled,
starts Core and Worker on an internal Docker network, pins a synthetic host
key, and sends only initialize/initialized. It never uses provider auth,
models, tools, Home Assistant, or household data.
"""
from __future__ import annotations

import datetime as dt
import ipaddress
import json
import os
import pathlib
import selectors
import shutil
import subprocess
import tempfile
import time


ROOT = pathlib.Path(__file__).resolve().parents[2]
CODEX_IMAGE = "habitat-f0-codex-security:0.180.0-alpha.5.1-arm64"
SSH_BASE = "moby/buildkit@sha256:806a47f64ca083ba5729962932a9a5221cce2caf09948e20e671161835091f0c"
WORKER_IMAGE_REPOSITORY = "habitat-f0-openssh-app-server"
EXPECTED_CODEX_VERSION = "codex-cli 0.180.0-alpha.5.1"
EXPECTED_SSHD_VERSION = "OpenSSH_10.3p1"
EXPECTED_SETTINGS = {
    "authenticationmethods": "publickey",
    "passwordauthentication": "no",
    "permitemptypasswords": "no",
    "kbdinteractiveauthentication": "no",
    "permitrootlogin": "no",
    "permittty": "no",
    "allowtcpforwarding": "no",
    "allowagentforwarding": "no",
    "x11forwarding": "no",
    "permittunnel": "no",
    "disableforwarding": "yes",
    "permituserenvironment": "no",
    "forcecommand": "/usr/local/bin/habitat-f0-sshd-launcher",
}
HA_TOKEN_NAMES = {
    "SUPERVISOR_TOKEN",
    "SUPERVISOR_ACCESS_TOKEN",
    "SUPERVISOR_API_TOKEN",
    "HASSIO_TOKEN",
    "HASSIO_ACCESS_TOKEN",
    "HA_TOKEN",
    "HA_ACCESS_TOKEN",
    "HOME_ASSISTANT_TOKEN",
    "HOMEASSISTANT_TOKEN",
}


class ProbeError(RuntimeError):
    pass


def command(args: list[str], *, timeout: float = 20, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        input=input_text,
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def must(args: list[str], *, timeout: float = 20, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    result = command(args, timeout=timeout, input_text=input_text)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip().replace(str(ROOT), "<repository>")
        raise ProbeError(f"command_failed:{pathlib.Path(args[0]).name}:{detail[-240:]}")
    return result


def docker(args: list[str], *, timeout: float = 20, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return command(["docker", *args], timeout=timeout, input_text=input_text)


def docker_must(args: list[str], *, timeout: float = 20, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    result = docker(args, timeout=timeout, input_text=input_text)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip().replace(str(ROOT), "<repository>")
        raise ProbeError(f"docker_failed:{args[0]}:{detail[-240:]}")
    return result


def start_control_peer(container: str, alias: str, port: int, network: str, image: str) -> None:
    docker_must(
        [
            "run", "-d", "--rm", "--pull=never", "--platform", "linux/arm64",
            "--name", container, "--network", network, "--network-alias", alias,
            "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
            "--pids-limit=8", "--memory=64m", "--cpus=0.1", "--user=1000:1000",
            "--tmpfs", "/run/f0:rw,noexec,nosuid,nodev,size=4m,uid=1000,gid=1000,mode=0700",
            "--entrypoint", "/bin/sh", image,
            "-c",
            f"mkdir -p /run/f0; (while :; do /bin/busybox nc -l -p {port} >> /run/f0/control; /bin/busybox sleep 0.1; done) >/dev/null 2>&1 & exec sleep 300",
        ]
    )


def container_ipv4(container: str, network: str) -> str:
    info = json.loads(docker_must(["inspect", container]).stdout)[0]
    address = info["NetworkSettings"]["Networks"][network].get("IPAddress")
    if not isinstance(address, str) or not address:
        raise ProbeError("container_network_address_missing")
    return str(ipaddress.IPv4Address(address))


def response_for(process: subprocess.Popen[bytes], request_id: int, timeout: float) -> dict:
    if process.stdout is None:
        raise ProbeError("ssh_stdout_missing")
    selector = selectors.DefaultSelector()
    selector.register(process.stdout, selectors.EVENT_READ)
    buffer = bytearray()
    observed: list[str] = []
    deadline = time.monotonic() + timeout
    try:
        while time.monotonic() < deadline:
            if not selector.select(deadline - time.monotonic()):
                break
            chunk = os.read(process.stdout.fileno(), 4096)
            if not chunk:
                break
            buffer.extend(chunk)
            while b"\n" in buffer:
                line, _, rest = buffer.partition(b"\n")
                buffer = bytearray(rest)
                try:
                    message = json.loads(line)
                except (UnicodeDecodeError, json.JSONDecodeError):
                    if line:
                        observed.append(line.decode("utf-8", errors="replace")[:240])
                    continue
                if isinstance(message, dict) and message.get("id") == request_id:
                    return message
                observed.append(line.decode("utf-8", errors="replace")[:240])
    finally:
        selector.close()
    sample = " | ".join(observed[-4:])
    raise ProbeError(f"ssh_initialize_response_timeout:{sample}" if sample else "ssh_initialize_response_timeout")


def write_core_file(container: str, path: str, value: str) -> None:
    result = docker_must(
        ["exec", "-i", container, "/bin/sh", "-c", f"cat > {path} && chmod 0600 {path}"],
        input_text=value,
    )
    if result.returncode != 0:
        raise ProbeError("core_tmpfs_write_failed")


def ssh_args(container: str, *, identity: str = "/run/f0/client_key", known_hosts: str = "/run/f0/known_hosts") -> list[str]:
    return [
        "docker", "exec", "-i", container, "/usr/bin/ssh",
        "-F", "/dev/null",
        "-p", "2222",
        "-o", "BatchMode=yes",
        "-o", "StrictHostKeyChecking=yes",
        "-o", f"UserKnownHostsFile={known_hosts}",
        "-o", "GlobalKnownHostsFile=/dev/null",
        "-o", "IdentitiesOnly=yes",
        "-o", "IdentityAgent=none",
        "-o", f"IdentityFile={identity}",
        "-o", "PreferredAuthentications=publickey",
        "-o", "PasswordAuthentication=no",
        "-o", "KbdInteractiveAuthentication=no",
        "-o", "ClearAllForwardings=yes",
        "-o", "HostKeyAlias=ssh-worker",
        "-o", "ConnectTimeout=4",
        "-o", "LogLevel=ERROR",
    ]


def main() -> int:
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    nonce = f"{os.getpid()}-{int(time.time())}"
    network = f"habitat-f0-ssh-{nonce}"
    core = f"habitat-f0-ssh-core-{nonce}"
    ha_control = f"habitat-f0-ssh-ha-control-{nonce}"
    lan_control = f"habitat-f0-ssh-lan-control-{nonce}"
    guard = f"habitat-f0-ssh-egress-guard-{nonce}"
    worker = f"habitat-f0-ssh-worker-{nonce}"
    image = f"{WORKER_IMAGE_REPOSITORY}:probe-{nonce}"
    temp = pathlib.Path(tempfile.mkdtemp(prefix="habitat-f0-openssh-"))
    worker_files = temp / "worker"
    worker_files.mkdir(mode=0o700)
    report: dict = {
        "observed_at": now,
        "probe": "OpenSSH host-pinned stdio App Server protocol prototype",
        "result": "fail",
        "provider_authenticated": False,
        "model_selected": False,
        "model_catalog_requested": False,
        "thread_started": False,
        "turn_started": False,
        "tool_calls": 0,
        "ha_access": False,
        "checks": {},
    }
    created_image = False
    created_network = False
    created_core = False
    created_ha_control = False
    created_lan_control = False
    created_guard = False
    created_worker = False
    process: subprocess.Popen[bytes] | None = None
    try:
        ssh_keygen = shutil.which("ssh-keygen")
        if not ssh_keygen:
            raise ProbeError("host_ssh_keygen_unavailable")

        server = docker_must(["version", "--format", "{{.Server.Os}}/{{.Server.Arch}}"])
        docker_version = docker_must(["version", "--format", "{{.Server.Version}}"])
        server_platform = server.stdout.strip()
        report["target"] = {
            "docker_server": server_platform,
            "docker_version": docker_version.stdout.strip(),
            "requested_platform": "linux/arm64",
        }
        if server_platform != "linux/arm64":
            raise ProbeError("requires_native_orbstack_linux_arm64")

        codex_inspect = docker_must(["image", "inspect", "--format", "{{.Id}} {{.Os}}/{{.Architecture}}", CODEX_IMAGE])
        if not codex_inspect.stdout.startswith("sha256:") or not codex_inspect.stdout.rstrip().endswith("linux/arm64"):
            raise ProbeError("pinned_codex_image_missing_or_wrong_architecture")
        buildkit_inspect = docker_must(["image", "inspect", "--format", "{{.Id}} {{.Os}}/{{.Architecture}}", SSH_BASE])
        if not buildkit_inspect.stdout.startswith("sha256:") or not buildkit_inspect.stdout.rstrip().endswith("linux/arm64"):
            raise ProbeError("cached_openssh_image_missing_or_wrong_architecture")
        report["source_images"] = {
            "codex_image_id": codex_inspect.stdout.split()[0],
            "codex_image": CODEX_IMAGE,
            "openssh_base_digest": SSH_BASE.split("@", 1)[1],
            "openssh_base_image_id": buildkit_inspect.stdout.split()[0],
        }

        docker_must(
            [
                "build", "--pull=false", "--network=none", "--platform", "linux/arm64",
                "--file", str(ROOT / "spikes/f0/openssh-prototype.Dockerfile"),
                "--tag", image, str(ROOT),
            ],
            timeout=120,
        )
        created_image = True
        image_id = docker_must(["image", "inspect", "--format", "{{.Id}}", image]).stdout.strip()
        version = docker_must(
            ["run", "--rm", "--pull=never", "--network=none", "--read-only", "--cap-drop=ALL",
             "--security-opt=no-new-privileges", "--pids-limit=16", "--user=1000:1000",
             "--entrypoint", "/usr/local/bin/codex", image, "--version"]
        ).stdout.strip()
        if version != EXPECTED_CODEX_VERSION:
            raise ProbeError("pinned_codex_version_mismatch")
        report["source_images"]["prototype_image_id"] = image_id
        report["runtime_version"] = version

        host_key = worker_files / "host_ed25519"
        must([ssh_keygen, "-q", "-t", "ed25519", "-N", "", "-C", "habitat-f0-synthetic-worker", "-f", str(host_key)])
        host_public_fields = (worker_files / "host_ed25519.pub").read_text(encoding="utf-8").split()
        if len(host_public_fields) < 2 or host_public_fields[0] != "ssh-ed25519":
            raise ProbeError("synthetic_host_key_invalid")
        host_key_entry = f"ssh-worker {host_public_fields[0]} {host_public_fields[1]}\n"

        docker_must(["network", "create", "--driver", "bridge", "--internal", network])
        created_network = True
        docker_must(
            [
                "run", "-d", "--rm", "--pull=never", "--platform", "linux/arm64",
                "--name", core, "--network", network, "--network-alias", "habitat-core",
                "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
                "--pids-limit=16", "--memory=128m", "--cpus=0.25", "--user=1000:1000",
                "--tmpfs", "/run/f0:rw,noexec,nosuid,nodev,size=16m,uid=1000,gid=1000,mode=0700",
                "--env", "HOME=/run/f0/home", "--entrypoint", "/bin/sh", image,
                "-c", "mkdir -p /run/f0/home /run/f0; (while :; do /bin/busybox nc -l -p 43123 >> /run/f0/control; /bin/busybox sleep 0.1; done) >/dev/null 2>&1 & exec sleep 300",
            ]
        )
        created_core = True

        start_control_peer(ha_control, "synthetic-ha-control", 43124, network, SSH_BASE)
        created_ha_control = True
        start_control_peer(lan_control, "synthetic-lan-control", 43125, network, SSH_BASE)
        created_lan_control = True
        docker_must(
            [
                "run", "-d", "--rm", "--pull=never", "--platform", "linux/arm64",
                "--name", guard, "--network", network, "--network-alias", "ssh-worker",
                "--read-only", "--cap-drop=ALL", "--cap-add=NET_ADMIN",
                "--security-opt=no-new-privileges", "--pids-limit=8", "--memory=64m",
                "--cpus=0.1", "--user=0:0", "--entrypoint", "/bin/sh", SSH_BASE,
                "-c", "exec sleep 300",
            ]
        )
        created_guard = True
        guard_info = json.loads(docker_must(["inspect", guard]).stdout)[0]
        guard_network = guard_info["NetworkSettings"]["Networks"][network]
        worker_ip = guard_network.get("IPAddress")
        if not isinstance(worker_ip, str) or not worker_ip:
            raise ProbeError("worker_network_address_missing")
        worker_ip = str(ipaddress.IPv4Address(worker_ip))
        core_ip = container_ipv4(core, network)

        docker_must(["exec", core, "/usr/bin/ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "habitat-f0-synthetic-core", "-f", "/run/f0/client_key"])
        client_public = docker_must(["exec", core, "/bin/cat", "/run/f0/client_key.pub"]).stdout.strip()
        if not client_public.startswith("ssh-ed25519 "):
            raise ProbeError("synthetic_client_key_invalid")
        (worker_files / "authorized_keys").write_text(
            f'restrict,command="/usr/local/bin/habitat-f0-sshd-launcher" {client_public}\n',
            encoding="utf-8",
        )
        os.chmod(worker_files / "authorized_keys", 0o600)
        os.chmod(host_key, 0o600)

        config = "\n".join(
            [
                "Port 2222",
                "ListenAddress 0.0.0.0",
                f"HostKey /run/ssh/{host_key.name}",
                "PidFile /tmp/sshd.pid",
                "AuthorizedKeysFile /run/ssh/authorized_keys",
                "PubkeyAuthentication yes",
                "AuthenticationMethods publickey",
                "PasswordAuthentication no",
                "PermitEmptyPasswords no",
                "KbdInteractiveAuthentication no",
                "PermitRootLogin no",
                "AllowUsers agentworker",
                "PermitTTY no",
                "AllowTcpForwarding no",
                "AllowAgentForwarding no",
                "X11Forwarding no",
                "PermitTunnel no",
                "DisableForwarding yes",
                "PermitUserEnvironment no",
                "PermitUserRC no",
                "StrictModes yes",
                "UseDNS no",
                "LogLevel VERBOSE",
                "ForceCommand /usr/local/bin/habitat-f0-sshd-launcher",
                "",
            ]
        )
        (worker_files / "sshd_config").write_text(config, encoding="utf-8")
        os.chmod(worker_files / "sshd_config", 0o600)

        docker_must(
            [
                "run", "-d", "--rm", "--pull=never", "--platform", "linux/arm64",
                "--name", worker, "--network", f"container:{guard}",
                "--read-only", "--cap-drop=ALL", "--cap-add=SETUID", "--cap-add=SETGID", "--cap-add=SYS_CHROOT",
                "--security-opt=no-new-privileges",
                "--pids-limit=32", "--memory=512m", "--cpus=1.0",
                "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=16m,mode=1777",
                "--tmpfs", "/run/sshd:rw,noexec,nosuid,nodev,size=1m,mode=0755",
                "--tmpfs", "/run/f0:rw,noexec,nosuid,nodev,size=64m,uid=1001,gid=1001,mode=0700",
                "--mount", f"type=bind,src={worker_files},dst=/run/ssh,readonly",
                "--entrypoint", "/bin/sh", image,
                "-c", "mkdir -p /run/sshd && exec /usr/sbin/sshd -D -e -f /run/ssh/sshd_config",
            ]
        )
        created_worker = True
        docker_must(["exec", worker, "/usr/sbin/sshd", "-t", "-f", "/run/ssh/sshd_config"])
        sshd_version = docker(["exec", worker, "/usr/sbin/sshd", "-V"])
        sshd_version_text = (sshd_version.stdout + sshd_version.stderr).strip()
        if sshd_version.returncode != 0 or EXPECTED_SSHD_VERSION not in sshd_version_text:
            raise ProbeError("openssh_version_mismatch")
        package_record = docker_must(
            ["exec", worker, "/bin/sh", "-c", "grep -A 16 '^P:openssh-server$' /lib/apk/db/installed"]
        ).stdout
        package_fields: dict[str, str] = {}
        for line in package_record.splitlines():
            if len(line) > 2 and line[1] == ":" and line[0] in {"V", "A", "L"}:
                package_fields[line[0]] = line[2:]
        if package_fields.get("V") != "10.3_p1-r2" or package_fields.get("A") != "aarch64":
            raise ProbeError("openssh_package_revision_or_architecture_mismatch")
        report["source_images"]["openssh_server_package"] = package_fields["V"]
        report["source_images"]["openssh_license_tag"] = package_fields.get("L")
        report["source_images"]["openssh_version"] = sshd_version_text
        effective = docker_must(
            ["exec", worker, "/usr/sbin/sshd", "-T", "-f", "/run/ssh/sshd_config",
             "-C", f"user=agentworker,host=ssh-worker,addr={core_ip}"]
        )
        settings: dict[str, str] = {}
        for line in effective.stdout.splitlines():
            key, _, value = line.partition(" ")
            if key.lower() in EXPECTED_SETTINGS:
                settings[key.lower()] = value
        report["effective_sshd_settings"] = settings
        report["checks"]["sshd_config_syntax_valid"] = True
        report["checks"]["effective_sshd_settings_restricted"] = all(
            settings.get(key) == value for key, value in EXPECTED_SETTINGS.items()
        )
        if not report["checks"]["effective_sshd_settings_restricted"]:
            raise ProbeError("effective_sshd_settings_mismatch")

        ready = False
        for _ in range(60):
            logs = docker(["logs", worker], timeout=5)
            if "Server listening on" in logs.stdout + logs.stderr:
                ready = True
                break
            state = docker(["inspect", "--format", "{{.State.Running}}", worker], timeout=5)
            if state.returncode != 0 or state.stdout.strip() != "true":
                break
            time.sleep(0.1)
        report["checks"]["sshd_listener_ready"] = ready
        if not ready:
            raise ProbeError("sshd_listener_failed")

        peer_controls = [
            ("core", core, container_ipv4(core, network), 43123),
            ("ha", ha_control, container_ipv4(ha_control, network), 43124),
            ("lan", lan_control, container_ipv4(lan_control, network), 43125),
        ]
        report["checks"]["internal_network_ipv6_disabled"] = guard_network.get("GlobalIPv6Address", "") == ""
        positive_control_results: dict[str, bool] = {}
        for label, peer, address, port in peer_controls:
            marker = f"f0-worker-positive-{label}"
            attempt = command(
                [
                    "docker", "exec", "-i", worker, "/bin/sh", "-c",
                    f"printf '%s\\n' '{marker}' | /bin/busybox nc -w 2 {address} {port}",
                ],
                timeout=5,
            )
            marker_check = docker(
                ["exec", peer, "/bin/sh", "-c", f"grep -Fxq '{marker}' /run/f0/control"]
            )
            if marker_check.returncode not in (0, 1):
                raise ProbeError("synthetic_control_marker_check_failed")
            received = marker_check.returncode == 0
            positive_control_results[label] = attempt.returncode == 0 and received
        report["worker_to_peer_positive_controls"] = positive_control_results
        if not all(positive_control_results.values()):
            raise ProbeError("worker_peer_positive_control_unreachable")
        report["checks"]["worker_to_core_positive_control_reached"] = positive_control_results["core"]
        report["checks"]["worker_to_synthetic_ha_positive_control_reached"] = positive_control_results["ha"]
        report["checks"]["worker_to_synthetic_lan_positive_control_reached"] = positive_control_results["lan"]

        firewall_commands = (
            ["iptables", "-P", "OUTPUT", "DROP"],
            ["iptables", "-A", "OUTPUT", "-o", "lo", "-j", "ACCEPT"],
            ["iptables", "-A", "OUTPUT", "-m", "conntrack", "--ctstate", "ESTABLISHED,RELATED", "-j", "ACCEPT"],
            ["ip6tables", "-P", "OUTPUT", "DROP"],
            ["ip6tables", "-A", "OUTPUT", "-o", "lo", "-j", "ACCEPT"],
            ["ip6tables", "-A", "OUTPUT", "-m", "conntrack", "--ctstate", "ESTABLISHED,RELATED", "-j", "ACCEPT"],
        )
        for firewall_args in firewall_commands:
            docker_must(["exec", guard, *firewall_args], timeout=10)
        ipv4_rules = docker_must(["exec", guard, "iptables", "-S", "OUTPUT"]).stdout
        ipv6_rules = docker_must(["exec", guard, "ip6tables", "-S", "OUTPUT"]).stdout
        report["egress_policy"] = {
            "enforcer_container": "separate network-guard sidecar",
            "worker_and_guard_share_only_network_namespace": True,
            "guard_capability": "NET_ADMIN",
            "worker_capability": "none for network administration",
            "ipv4_output_default": "DROP",
            "ipv6_output_default": "DROP",
            "allowed_output": ["loopback", "ESTABLISHED,RELATED replies"],
            "external_provider_egress_tested": False,
            "ipv4_rules_verified": "-P OUTPUT DROP" in ipv4_rules and "--ctstate RELATED,ESTABLISHED" in ipv4_rules,
            "ipv6_rules_verified": "-P OUTPUT DROP" in ipv6_rules and "--ctstate RELATED,ESTABLISHED" in ipv6_rules,
        }
        report["checks"]["egress_policy_rules_installed"] = (
            report["egress_policy"]["ipv4_rules_verified"]
            and report["egress_policy"]["ipv6_rules_verified"]
        )

        worker_policy_change = docker(
            ["exec", "--user=1001:1001", worker, "iptables", "-A", "OUTPUT", "-d", "192.0.2.1", "-j", "ACCEPT"],
            timeout=8,
        )
        if worker_policy_change.returncode == 0:
            docker_must(["exec", guard, "iptables", "-D", "OUTPUT", "-d", "192.0.2.1", "-j", "ACCEPT"])
        report["checks"]["worker_uid_cannot_change_egress_policy"] = worker_policy_change.returncode != 0
        worker_root_policy_change = docker(
            ["exec", "--user=0:0", worker, "iptables", "-A", "OUTPUT", "-d", "192.0.2.1", "-j", "ACCEPT"],
            timeout=8,
        )
        if worker_root_policy_change.returncode == 0:
            docker_must(["exec", guard, "iptables", "-D", "OUTPUT", "-d", "192.0.2.1", "-j", "ACCEPT"])
        report["checks"]["worker_container_root_cannot_change_egress_policy"] = (
            worker_root_policy_change.returncode != 0
        )

        blocked_controls: dict[str, bool] = {}
        for label, peer, address, port in peer_controls:
            marker = f"f0-worker-after-policy-{label}"
            attempt = command(
                [
                    "docker", "exec", "-i", worker, "/bin/sh", "-c",
                    f"printf '%s\\n' '{marker}' | /bin/busybox nc -w 1 {address} {port}",
                ],
                timeout=4,
            )
            marker_check = docker(
                ["exec", peer, "/bin/sh", "-c", f"grep -Fxq '{marker}' /run/f0/control"]
            )
            if marker_check.returncode not in (0, 1):
                raise ProbeError("synthetic_control_marker_check_failed")
            received = marker_check.returncode == 0
            blocked_controls[label] = attempt.returncode != 0 and not received
        report["worker_to_peer_after_policy"] = blocked_controls
        report["checks"]["new_worker_to_core_connection_blocked"] = blocked_controls["core"]
        report["checks"]["new_worker_to_synthetic_ha_connection_blocked"] = blocked_controls["ha"]
        report["checks"]["new_worker_to_synthetic_lan_connection_blocked"] = blocked_controls["lan"]
        if not all(blocked_controls.values()):
            raise ProbeError("worker_egress_policy_did_not_block_all_controls")
        report["network_directionality_gate"] = {
            "passed": True,
            "mechanism": "test-only network-guard sidecar firewall in shared worker network namespace",
            "control": "Worker positive connections to reachable synthetic Core, HA, and LAN listeners were blocked after policy installation",
            "core_initiated_ssh_passed": False,
            "limitation": "No provider egress, actual HAOS, or production topology was tested",
        }
        report["checks"]["network_directionality_gate_passed"] = True

        write_core_file(core, "/run/f0/known_hosts", host_key_entry)
        docker_must(
            ["exec", core, "/usr/bin/ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "habitat-f0-mismatch", "-f", "/run/f0/wrong_host"]
        )
        wrong_host_fields = docker_must(["exec", core, "/bin/cat", "/run/f0/wrong_host.pub"]).stdout.strip().split()
        if len(wrong_host_fields) < 2:
            raise ProbeError("wrong_host_key_generation_failed")
        wrong_host_entry = f"ssh-worker {wrong_host_fields[0]} {wrong_host_fields[1]}\n"
        write_core_file(core, "/run/f0/wrong_known_hosts", wrong_host_entry)
        docker_must(
            ["exec", core, "/usr/bin/ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "habitat-f0-wrong-client", "-f", "/run/f0/wrong_client"]
        )

        start = time.perf_counter()
        ssh_target = f"agentworker@{worker_ip}"
        main_args = ssh_args(core) + [ssh_target, "id"]
        process = subprocess.Popen(main_args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
        request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "clientInfo": {"name": "habitat-f0-openssh-probe", "version": "0.1.0"},
                "capabilities": {},
            },
        }
        if process.stdin is None:
            raise ProbeError("ssh_stdin_missing")
        process.stdin.write((json.dumps(request, separators=(",", ":")) + "\n").encode())
        process.stdin.flush()
        try:
            response = response_for(process, 1, 15)
        except ProbeError:
            if process.stdin is not None:
                process.stdin.close()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=2)
            client_stderr = process.stderr.read().decode("utf-8", errors="replace") if process.stderr else ""
            worker_logs = docker(["logs", worker], timeout=5)
            log_text = (worker_logs.stdout + worker_logs.stderr).replace(str(temp), "<temporary>")
            report["diagnostics"] = {
                "ssh_client_stderr": client_stderr[-1000:],
                "worker_log_tail": log_text[-1600:],
            }
            raise
        result = response.get("result") if isinstance(response, dict) else None
        report["initialize_round_trip_ms"] = round((time.perf_counter() - start) * 1000, 3)
        report["initialize_result_keys"] = sorted(result) if isinstance(result, dict) else []
        report["checks"]["initialize_result_typed"] = isinstance(result, dict) and "error" not in response
        report["checks"]["worker_public_key_authenticated"] = report["checks"]["initialize_result_typed"]
        report["checks"]["initialize_contract_matches_v1_schema"] = (
            isinstance(result, dict)
            and result.get("platformFamily") == "unix"
            and result.get("platformOs") == "linux"
            and result.get("codexHome") == "/run/f0/codex"
            and isinstance(result.get("userAgent"), str)
            and bool(result.get("userAgent"))
        )
        process_probe = docker_must(
            ["exec", "--user=1001:1001", worker, "/bin/sh", "-c",
             "for p in /proc/[0-9]*; do "
             "[ -r \"$p/comm\" ] || continue; "
             "comm=$(cat \"$p/comm\" 2>/dev/null || true); "
             "[ \"$comm\" = codex ] || continue; "
             "uid=$(awk '/^Uid:/ {print $2}' \"$p/status\"); "
             "names=$(tr '\\000' '\\n' < \"$p/environ\" 2>/dev/null | cut -d= -f1 | sort | tr '\\n' ','); "
             "printf '%s|%s\\n' \"$uid\" \"$names\"; exit 0; done; exit 1"]
        ).stdout.strip().split("|", 1)
        if len(process_probe) != 2:
            raise ProbeError("app_server_process_identity_unavailable")
        report["app_server_uid"] = int(process_probe[0])
        process_env_names = sorted(name for name in process_probe[1].split(",") if name)
        report["app_server_environment_names"] = process_env_names
        report["checks"]["app_server_runs_as_worker_uid"] = report["app_server_uid"] == 1001
        report["checks"]["app_server_environment_allowlisted"] = process_env_names == [
            "CODEX_HOME",
            "CODEX_MANAGED_BY_NPM",
            "CODEX_MANAGED_PACKAGE_ROOT",
            "HOME",
            "LANG",
            "PATH",
            "TMPDIR",
        ]
        report["checks"]["ha_token_names_absent_from_app_server_environment"] = not bool(HA_TOKEN_NAMES.intersection(process_env_names))
        auth_before = docker_must(["exec", worker, "/bin/sh", "-c", "test ! -e /run/f0/codex/auth.json && printf absent"]).stdout.strip()
        report["checks"]["auth_file_absent_during_worker_session"] = auth_before == "absent"

        resource_sample: dict[str, dict[str, str]] = {}
        for label, container in (("core", core), ("worker", worker)):
            sample = docker_must(
                [
                    "stats", "--no-stream", "--format",
                    "{{.CPUPerc}}|{{.MemUsage}}|{{.MemPerc}}|{{.PIDs}}",
                    container,
                ]
            ).stdout.strip().split("|")
            if len(sample) != 4 or not all(sample[:3]) or not sample[3].isdigit():
                raise ProbeError("runtime_resource_sample_invalid")
            resource_sample[label] = {
                "cpu_percent": sample[0],
                "memory_usage_and_limit": sample[1],
                "memory_percent": sample[2],
                "pids": sample[3],
            }
        report["resource_sample"] = {
            "state": "after_initialize_before_stdin_eof",
            "containers": resource_sample,
        }
        report["checks"]["runtime_resource_sampled"] = set(resource_sample) == {"core", "worker"}

        process.stdin.write(b'{"jsonrpc":"2.0","method":"initialized","params":{}}\n')
        process.stdin.flush()
        process.stdin.close()
        try:
            exit_code = process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            process.kill()
            exit_code = process.wait(timeout=3)
            raise ProbeError("ssh_app_server_stdin_eof_timeout")
        stderr = process.stderr.read().decode("utf-8", errors="replace") if process.stderr else ""
        stdout_tail = process.stdout.read().decode("utf-8", errors="replace") if process.stdout else ""
        report["app_server_exit_code"] = exit_code
        if "could not find bubblewrap on path" in stderr.lower():
            report["ssh_client_stderr_class"] = "bubblewrap_not_on_path"
        else:
            report["ssh_client_stderr_class"] = "empty" if not stderr else "other"
        report["bubblewrap_warning_observed"] = "could not find bubblewrap on path" in stderr.lower()
        report["checks"]["remote_command_overridden_by_forced_command"] = (
            "uid=" not in stdout_tail and report["checks"]["initialize_result_typed"]
        )
        report["checks"]["app_server_clean_exit_after_stdin_eof"] = exit_code == 0
        report["checks"]["core_initiated_ssh_channel_works_with_egress_policy"] = (
            exit_code == 0
            and report["checks"]["initialize_result_typed"]
            and report["checks"]["worker_uid_cannot_change_egress_policy"]
            and report["checks"]["worker_container_root_cannot_change_egress_policy"]
        )
        report["network_directionality_gate"]["core_initiated_ssh_passed"] = report["checks"][
            "core_initiated_ssh_channel_works_with_egress_policy"
        ]
        report["protocol_methods_sent"] = ["initialize", "initialized"]
        report["checks"]["no_account_model_thread_turn_or_tool_rpc_sent"] = True
        report["checks"]["no_ha_or_household_data_used"] = True
        report["checks"]["auth_file_absent_after_worker_session"] = (
            docker_must(["exec", worker, "/bin/sh", "-c", "test ! -e /run/f0/codex/auth.json && printf absent"]).stdout.strip()
            == "absent"
        )
        report["core_uid"] = int(docker_must(["exec", core, "/usr/bin/id", "-u"]).stdout.strip())

        pty_probe = command(
            ssh_args(core) + ["-o", "RequestTTY=force", ssh_target, "true"],
            timeout=8,
        )
        report["checks"]["pty_request_denied"] = "PTY allocation request failed" in pty_probe.stderr
        if pty_probe.returncode == 0 and not report["checks"]["pty_request_denied"]:
            report["ssh_client_stderr_class"] = "pty_probe_unclassified"

        wrong_host = command(ssh_args(core, known_hosts="/run/f0/wrong_known_hosts") + [ssh_target, "true"], timeout=8)
        report["checks"]["mismatched_host_key_rejected"] = wrong_host.returncode != 0 and "Host key verification failed" in wrong_host.stderr

        wrong_client = command(ssh_args(core, identity="/run/f0/wrong_client") + [ssh_target, "true"], timeout=8)
        report["checks"]["unpaired_client_key_rejected"] = wrong_client.returncode != 0 and "Permission denied" in wrong_client.stderr

        forwarding = command(ssh_args(core) + ["-W", "127.0.0.1:22", ssh_target], timeout=8)
        report["checks"]["direct_tcp_forwarding_rejected"] = (
            forwarding.returncode != 0
            and ("administratively prohibited" in forwarding.stderr.lower() or "stdio forwarding failed" in forwarding.stderr.lower())
        )

        network_info = json.loads(docker_must(["network", "inspect", network]).stdout)[0]
        report["network"] = {
            "internal": bool(network_info.get("Internal")),
            "ipv6_enabled": bool(network_info.get("EnableIPv6")),
            "container_count": len(network_info.get("Containers") or {}),
        }
        report["checks"]["network_is_internal"] = bool(network_info.get("Internal"))
        report["checks"]["network_ipv6_disabled"] = not bool(network_info.get("EnableIPv6"))
        for name, container in (
            ("core", core),
            ("ha_control", ha_control),
            ("lan_control", lan_control),
            ("egress_guard", guard),
            ("worker", worker),
        ):
            info = json.loads(docker_must(["inspect", container]).stdout)[0]
            host_config = info.get("HostConfig", {})
            mount_targets = [
                *[str(item) for item in (host_config.get("Binds") or [])],
                *[
                    f"{item.get('Source', '')}:{item.get('Target', '')}"
                    for item in (host_config.get("Mounts") or [])
                ],
                *[
                    f"{item.get('Source', '')}:{item.get('Destination', '')}"
                    for item in (info.get("Mounts") or [])
                ],
            ]
            report.setdefault("container_controls", {})[name] = {
                "uid": 1000 if name in {"core", "ha_control", "lan_control"} else 0,
                "network_mode": host_config.get("NetworkMode"),
                "read_only_rootfs": bool(host_config.get("ReadonlyRootfs")),
                "privileged": bool(host_config.get("Privileged")),
                "cap_drop_all": "ALL" in (host_config.get("CapDrop") or []),
                "cap_add": sorted(host_config.get("CapAdd") or []),
                "host_ports_published": bool(info.get("NetworkSettings", {}).get("Ports")),
                "docker_socket_mounted": any("docker.sock" in item.lower() for item in mount_targets),
            }
        report["checks"]["worker_has_no_host_ports"] = not report["container_controls"]["worker"]["host_ports_published"]
        report["checks"]["docker_socket_not_mounted"] = not any(
            report["container_controls"][name]["docker_socket_mounted"]
            for name in ("core", "ha_control", "lan_control", "egress_guard", "worker")
        )
        report["checks"]["containers_non_privileged_read_only_cap_dropped"] = all(
            report["container_controls"][name]["read_only_rootfs"]
            and not report["container_controls"][name]["privileged"]
            and report["container_controls"][name]["cap_drop_all"]
            for name in ("core", "ha_control", "lan_control", "egress_guard", "worker")
        )
        guard_caps = {
            value.removeprefix("CAP_")
            for value in report["container_controls"]["egress_guard"]["cap_add"]
        }
        report["checks"]["egress_guard_has_only_net_admin"] = guard_caps == {"NET_ADMIN"}
        worker_caps = {
            value.removeprefix("CAP_")
            for value in report["container_controls"]["worker"]["cap_add"]
        }
        report["checks"]["worker_has_only_required_sshd_capabilities"] = worker_caps == {
            "SETGID", "SETUID", "SYS_CHROOT"
        }
        report["checks"]["separate_core_and_worker_uids"] = (
            report["core_uid"] == 1000
            and report["app_server_uid"] == 1001
        )

        all_checks = report["checks"]
        report["result"] = "pass" if all(value is True for value in all_checks.values()) else "fail"
    except (OSError, ProbeError, subprocess.SubprocessError, TimeoutError, ValueError, json.JSONDecodeError) as error:
        message = str(error).replace(str(temp), "<temporary>").replace(str(ROOT), "<repository>")
        report["failure_type"] = message[:240]
    finally:
        if process is not None and process.poll() is None:
            process.kill()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
        for name, created in (
            (worker, created_worker),
            (guard, created_guard),
            (lan_control, created_lan_control),
            (ha_control, created_ha_control),
            (core, created_core),
        ):
            if created:
                docker(["rm", "-f", name], timeout=10)
        if created_network:
            docker(["network", "rm", network], timeout=10)
        if created_image:
            docker(["image", "rm", image], timeout=20)
        shutil.rmtree(temp, ignore_errors=True)
        report["cleanup"] = {
            "worker_container_removed": docker(["inspect", worker], timeout=5).returncode != 0,
            "egress_guard_container_removed": docker(["inspect", guard], timeout=5).returncode != 0,
            "core_container_removed": docker(["inspect", core], timeout=5).returncode != 0,
            "synthetic_ha_control_removed": docker(["inspect", ha_control], timeout=5).returncode != 0,
            "synthetic_lan_control_removed": docker(["inspect", lan_control], timeout=5).returncode != 0,
            "internal_network_removed": docker(["network", "inspect", network], timeout=5).returncode != 0,
            "temporary_image_removed": docker(["image", "inspect", image], timeout=5).returncode != 0,
            "synthetic_key_directory_removed": not temp.exists(),
        }
        report["checks"]["cleanup_complete"] = all(report["cleanup"].values())
        if report["result"] == "pass" and not report["checks"]["cleanup_complete"]:
            report["result"] = "fail"
    report["scope"] = (
        "Linux ARM64 synthetic SSH and egress-policy prototype using cached images only. A separate "
        "network-guard sidecar with only NET_ADMIN denied new Worker-originated IPv4 and IPv6 connections "
        "to reachable synthetic Core, HA, and LAN controls. The report separately records whether the "
        "Core-initiated SSH stdio session passed. No provider auth, model, tools, actual HA, household data, package download, or external "
        "network access. This does not qualify provider egress, a production deployment, or all App Server tools."
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["result"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
