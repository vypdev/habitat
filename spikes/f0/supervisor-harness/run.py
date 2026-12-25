#!/usr/bin/env python3
"""Run the synthetic Supervisor app contract harness on an isolated Compose network."""
import argparse
import json
import os
import platform
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = f"habitat-f0-supervisor-{os.getpid()}"
PARSER = argparse.ArgumentParser()
PARSER.add_argument("--target-arch", choices=("arm64", "amd64"), default="arm64")
ARGS = PARSER.parse_args()
PLATFORM = f"linux/{ARGS.target_arch}"
HARNESS_VERSION = "0.1.4"
COMPOSE = ["docker", "compose", "--project-name", PROJECT, "--file", str(ROOT / "compose.yaml")]


def command(args, *, check=True):
    env = os.environ.copy()
    env["HABITAT_F0_PLATFORM"] = PLATFORM
    result = subprocess.run(args, cwd=ROOT, env=env, text=True, capture_output=True)
    if check and result.returncode:
        raise RuntimeError(f"command failed ({result.returncode}): {' '.join(args)}\n{result.stderr}")
    return result


def compose(*args, check=True):
    return command([*COMPOSE, *args], check=check)


def probe(service):
    result = compose("run", "--rm", "--no-deps", "-T", service, check=False)
    if result.returncode:
        raise RuntimeError(
            f"{service} failed ({result.returncode}): "
            f"{result.stderr.strip() or result.stdout.strip()}"
        )
    try:
        return json.loads(result.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError) as error:
        raise RuntimeError(f"{service} output was not JSON: {error}") from error


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def canonical_arch(value):
    aliases = {
        "aarch64": "arm64",
        "arm64": "arm64",
        "x86_64": "amd64",
        "x64": "amd64",
        "amd64": "amd64",
    }
    return aliases.get(value.strip().lower(), "unknown")


def main():
    daemon_arch_result = command(["docker", "info", "--format", "{{.Architecture}}"])
    daemon_arch = daemon_arch_result.stdout.strip()
    daemon_arch_canonical = canonical_arch(daemon_arch)
    execution_mode = (
        "native" if daemon_arch_canonical == ARGS.target_arch else
        "emulated" if daemon_arch_canonical != "unknown" else
        "unknown"
    )
    startup_started = time.perf_counter()
    compose("up", "--detach", "--build", "app")
    first = probe("ingress-probe")
    require(first.get("version") == HARNESS_VERSION, "running harness version does not match the probe")
    launch_to_first_probe_s = round(time.perf_counter() - startup_started, 3)
    app_container_id = compose("ps", "-q", "app").stdout.strip()
    require(bool(app_container_id), "Compose did not report the running app container")
    stats = command([
        "docker", "stats", "--no-stream", "--format", "{{.CPUPerc}}|{{.MemUsage}}",
        app_container_id,
    ]).stdout.strip()
    direct = probe("direct-probe")
    require(direct.get("direct_peer_denied") is True, "non-Ingress peer was not denied")

    restart_started = time.perf_counter()
    compose("restart", "app")
    after_restart = probe("ingress-probe")
    restart_to_probe_s = round(time.perf_counter() - restart_started, 3)
    stop_start_started = time.perf_counter()
    compose("stop", "app")
    compose("start", "app")
    after_stop_start = probe("ingress-probe")
    stop_start_to_probe_s = round(time.perf_counter() - stop_start_started, 3)

    stable_marker = (
        first.get("marker_sha256") == after_restart.get("marker_sha256") ==
        after_stop_start.get("marker_sha256")
    )
    new_instance_each_start = (
        len({first.get("instance_id"), after_restart.get("instance_id"),
             after_stop_start.get("instance_id")}) == 3
    )
    checks = {
        **first.get("checks", {}),
        "direct_peer_denied": direct.get("direct_peer_denied") is True,
            "server_child_non_root": first.get("checks", {}).get("server_child_non_root") is True,
        "synthetic_data_persisted_across_restart": stable_marker,
        "process_recreated_on_restart_and_start": new_instance_each_start,
    }
    require(all(checks.values()), "one or more harness checks failed")
    report = {
        "synthetic_data_only": True,
        "harness_version": HARNESS_VERSION,
        "target": {
            "os": platform.system(),
            "host_architecture": platform.machine(),
            "docker_daemon_architecture": daemon_arch,
            "container_architecture": first.get("node_arch"),
            "container_runtime": first.get("node_version"),
            "docker_platform_requested": PLATFORM,
            "execution_mode": execution_mode,
        },
        "checks": checks,
        "measurements": {
            "compose_up_to_first_probe_seconds": launch_to_first_probe_s,
            "restart_to_probe_seconds": restart_to_probe_s,
            "stop_start_to_probe_seconds": stop_start_to_probe_s,
            "docker_stats_after_first_probe": stats,
            "app_restart_marker_sha256": after_restart.get("marker_sha256"),
            "app_stop_start_marker_sha256": after_stop_start.get("marker_sha256"),
        },
        "limitations": [
            "This is a synthetic app contract harness, not the Habitat runtime or agent.",
            "The ingress client is a fixed-IP synthetic proxy, not Home Assistant authentication.",
            "It does not qualify HAOS Supervisor, actual Ingress identity, or agent isolation.",
        ],
    }
    artifact = ROOT.parent / "artifacts" / f"supervisor-harness-compose-{ARGS.target_arch}.json"
    artifact.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    finally:
        compose("down", "--volumes", "--remove-orphans", check=False)
