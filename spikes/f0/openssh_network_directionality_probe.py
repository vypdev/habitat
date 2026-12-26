#!/usr/bin/env python3
"""Probe built-in Docker bridge options for a Core-initiated worker channel.

This uses only a cached Linux ARM64 image, internal Docker bridges, and
synthetic BusyBox TCP listeners. It performs no provider auth, inference, HA,
package download, or external network access.
"""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import time
import uuid


IMAGE = "moby/buildkit@sha256:806a47f64ca083ba5729962932a9a5221cce2caf09948e20e671161835091f0c"
NETWORK_OPTION = "com.docker.network.bridge.enable_icc=false"


class ProbeError(RuntimeError):
    pass


def command(args: list[str], timeout: float = 10) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["docker", *args], capture_output=True, text=True, timeout=timeout
    )


def must(args: list[str], timeout: float = 10) -> str:
    result = command(args, timeout)
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()[-320:]
        raise ProbeError(f"docker_{args[0]}_failed:{detail}")
    return result.stdout.strip()


def create_network(name: str) -> dict:
    must(
        [
            "network", "create", "--driver", "bridge", "--internal",
            "--opt", NETWORK_OPTION, name,
        ]
    )
    return json.loads(must(["network", "inspect", name]))[0]


def run_container(name: str, network: str, command_text: str, publish: str | None = None) -> None:
    args = [
        "run", "-d", "--rm", "--pull=never", "--platform", "linux/arm64",
        "--name", name, "--network", network,
    ]
    if publish:
        args += ["--publish", publish]
    args += [
        "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
        "--pids-limit=8", "--memory=64m", "--user=1000:1000",
        "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=4m,uid=1000,gid=1000,mode=1770",
        "--entrypoint", "/bin/sh", IMAGE, "-c", command_text,
    ]
    must(args)


def run_scenario(label: str, separate_networks: bool, suffix: str) -> dict:
    core_network = f"habitat-f0-core-net-{suffix}"
    worker_network = f"habitat-f0-worker-net-{suffix}" if separate_networks else core_network
    core = f"habitat-f0-core-{suffix}"
    worker = f"habitat-f0-worker-{suffix}"
    networks: list[str] = []
    containers: list[str] = []
    result: dict = {"scenario": label}
    try:
        networks.append(core_network)
        core_info = create_network(core_network)
        if separate_networks:
            networks.append(worker_network)
            worker_info = create_network(worker_network)
        else:
            worker_info = core_info

        core_gateway = core_info["IPAM"]["Config"][0]["Gateway"]
        worker_gateway = worker_info["IPAM"]["Config"][0]["Gateway"]
        containers.append(core)
        run_container(core, core_network, "exec sleep 300")
        containers.append(worker)
        run_container(worker, worker_network, "exec /bin/busybox nc -l -p 2222 >/dev/null", f"{worker_gateway}:2222:2222")

        core_ip = json.loads(must(["inspect", core]))[0]["NetworkSettings"]["Networks"][core_network]["IPAddress"]
        must(
            [
                "exec", core, "/bin/sh", "-c",
                "/bin/busybox nc -l -p 43123 >/tmp/worker-marker & "
                "/bin/busybox nc -l -p 43124 >/tmp/core-positive-control &",
            ]
        )
        time.sleep(0.2)
        positive = command(
            [
                "exec", "-i", core, "/bin/sh", "-c",
                "printf core-positive-control | /bin/busybox nc -w 2 127.0.0.1 43124",
            ],
            5,
        )
        positive_marker = command(
            ["exec", core, "/bin/sh", "-c", "test -s /tmp/core-positive-control && printf reached"]
        )

        core_to_worker = command(
            [
                "exec", "-i", core, "/bin/sh", "-c",
                f"printf core-to-worker | /bin/busybox nc -w 2 {worker_gateway} 2222",
            ],
            5,
        )
        worker_to_core = command(
            [
                "exec", "-i", worker, "/bin/sh", "-c",
                f"printf worker-to-core | /bin/busybox nc -w 2 {core_ip} 43123",
            ],
            5,
        )
        worker_marker = command(
            ["exec", core, "/bin/sh", "-c", "test -s /tmp/worker-marker && printf reached"]
        )
        worker_info = json.loads(must(["inspect", worker]))[0]
        worker_network_info = json.loads(must(["network", "inspect", worker_network]))[0]
        host_bindings = (worker_info.get("HostConfig", {}).get("PortBindings") or {}).get("2222/tcp") or []
        result.update(
            {
                "network_internal": bool(core_info.get("Internal")) and bool(worker_network_info.get("Internal")),
                "icc_option_recorded": (core_info.get("Options") or {}).get(NETWORK_OPTION) == "false",
                "worker_host_port_binding_present": bool(host_bindings),
                "worker_host_port_binding_private_gateway_only": bool(host_bindings)
                and all(item.get("HostIp") == worker_gateway for item in host_bindings),
                "core_positive_control_ready": positive.returncode == 0 and positive_marker.stdout.strip() == "reached",
                "core_to_worker_returncode": core_to_worker.returncode,
                "worker_to_core_returncode": worker_to_core.returncode,
                "core_control_received_worker_marker": worker_marker.stdout.strip() == "reached",
                "core_to_worker_channel_reachable": core_to_worker.returncode == 0,
                "worker_to_core_blocked": positive.returncode == 0
                and positive_marker.stdout.strip() == "reached"
                and worker_to_core.returncode != 0
                and worker_marker.stdout.strip() != "reached",
            }
        )
        if not result["network_internal"]:
            raise ProbeError("test_network_not_internal")
        if not result["worker_host_port_binding_private_gateway_only"]:
            raise ProbeError("worker_port_not_private_gateway_bound")
        if not result["core_positive_control_ready"]:
            raise ProbeError("core_positive_control_unreachable")
    except (OSError, ProbeError, subprocess.SubprocessError, KeyError, ValueError, json.JSONDecodeError) as error:
        result["failure_type"] = str(error)[:320]
    finally:
        for name in reversed(containers):
            command(["rm", "-f", name], 5)
        for name in reversed(networks):
            command(["network", "rm", name], 5)
        result["cleanup_complete"] = all(
            command(["inspect", name], 3).returncode != 0 for name in (core, worker)
        ) and all(command(["network", "inspect", name], 3).returncode != 0 for name in {core_network, worker_network})
    return result


def main() -> int:
    suffix = uuid.uuid4().hex[:10]
    target_fields = must(
        ["version", "--format", "{{.Server.Os}}/{{.Server.Arch}}|{{.Server.Version}}"]
    ).split("|", 1)
    if len(target_fields) != 2 or target_fields[0] != "linux/arm64":
        raise ProbeError("requires_native_orbstack_linux_arm64")
    report = {
        "observed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "probe": "internal Docker bridge directionality options",
        "target": {"docker_server": target_fields[0], "docker_version": target_fields[1]},
        "image_digest": IMAGE.split("@", 1)[1],
        "networking": "internal only; no external route; no host networking",
        "provider_authenticated": False,
        "model_selected": False,
        "ha_access": False,
        "scenarios": [
            run_scenario("separate_internal_bridges", True, f"{suffix}-sep"),
            run_scenario("shared_internal_bridge_icc_disabled", False, f"{suffix}-shared"),
        ],
    }
    report["cleanup_complete"] = all(scenario.get("cleanup_complete") is True for scenario in report["scenarios"])
    report["core_initiated_worker_channel_qualified"] = any(
        scenario.get("core_to_worker_channel_reachable") is True
        and scenario.get("worker_to_core_blocked") is True
        for scenario in report["scenarios"]
    )
    report["result"] = "pass" if report["cleanup_complete"] and all("failure_type" not in s for s in report["scenarios"]) else "fail"
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["result"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
