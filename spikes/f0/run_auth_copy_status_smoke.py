#!/usr/bin/env python3
"""Check auth-copy status labels in an offline disposable Worker container."""
from __future__ import annotations

import json
import subprocess
import uuid
from datetime import datetime, timezone

from openssh_app_server_protocol_probe import AUTH_COPY_STATUS_COMMAND, auth_copy_state


IMAGE = "habitat-f0-openssh-app-server:prototype"


def run(args: list[str], *, timeout: float = 15) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["docker", *args],
        capture_output=True,
        text=True,
        check=False,
        timeout=timeout,
    )


def require_success(result: subprocess.CompletedProcess[str], stage: str) -> None:
    if result.returncode != 0:
        raise RuntimeError(f"{stage}_failed_exit_{result.returncode}")


def main() -> int:
    report: dict[str, object] = {
        "schema_version": 1,
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "probe": "offline synthetic auth-copy status command smoke",
        "image": IMAGE,
        "network": "none",
        "provider_authentication": False,
        "model_turn": False,
        "home_assistant": False,
        "result": "fail",
    }
    image = run(["image", "inspect", "--format", "{{.Os}}/{{.Architecture}}|{{.Id}}", IMAGE])
    require_success(image, "image_inspect")
    docker_version = run(["--version"])
    require_success(docker_version, "docker_version")
    report["docker_version"] = docker_version.stdout.strip().removeprefix("Docker version ").split(",", 1)[0]
    image_platform, separator, image_id = image.stdout.strip().partition("|")
    if not separator or image_platform != "linux/arm64" or not image_id.startswith("sha256:"):
        raise RuntimeError("unexpected_worker_image_identity")
    report["image_platform"] = image_platform
    report["image_id"] = image_id

    name = f"habitat-f0-authcopy-{uuid.uuid4().hex[:12]}"
    container_created = False
    try:
        created = run([
            "run", "-d", "--name", name,
            "--network=none", "--read-only", "--cap-drop=ALL",
            "--security-opt=no-new-privileges", "--user=1001:1001",
            "--tmpfs", "/run/f0/app/codex:rw,noexec,nosuid,nodev,size=4m,uid=1001,gid=1001,mode=0700",
            "--entrypoint", "/bin/sh", IMAGE,
            "-c",
            "umask 077; printf synthetic-only > /run/f0/app/codex/auth.json; "
            "chmod 600 /run/f0/app/codex/auth.json; sleep 120",
        ])
        require_success(created, "container_start")
        container_created = True

        before = run(["exec", name, "/bin/sh", "-c", AUTH_COPY_STATUS_COMMAND])
        require_success(before, "private_status_exec")
        private_state = auth_copy_state(before.stdout)
        if private_state != "private":
            raise RuntimeError("private_status_assertion_failed")

        removed = run(["exec", name, "/bin/sh", "-c", "rm -f /run/f0/app/codex/auth.json"])
        require_success(removed, "synthetic_file_removal")
        after = run(["exec", name, "/bin/sh", "-c", AUTH_COPY_STATUS_COMMAND])
        require_success(after, "absent_status_exec")
        absent_state = auth_copy_state(after.stdout)
        if absent_state != "absent":
            raise RuntimeError("absent_status_assertion_failed")

        report["synthetic_auth_copy_state_before_cleanup"] = private_state
        report["synthetic_auth_copy_state_after_cleanup"] = absent_state
        report["checks"] = {
            "network_disabled": True,
            "rootfs_read_only": True,
            "capabilities_dropped": True,
            "private_status_observed": True,
            "absent_status_observed": True,
        }
        report["result"] = "pass"
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        report["failure_category"] = str(error)[:100]
    finally:
        if container_created:
            run(["rm", "-f", name])
        report["container_removed"] = run(["inspect", name]).returncode != 0
        if report["result"] == "pass" and report["container_removed"] is not True:
            report["result"] = "fail"
            report["failure_category"] = "container_cleanup_unverified"

    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["result"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
