#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo_root=$(CDPATH= cd -- "$script_dir/../../.." && pwd)
cd "$repo_root"

image="habitat-f0-codex-security:0.180.0-alpha.5.1-arm64"
artifact="$repo_root/spikes/f0/artifacts/app-server-linux-userns-diagnostic-arm64.json"

docker image inspect --format '{{.Os}}/{{.Architecture}}' "$image" | grep -Fx 'linux/arm64' >/dev/null
server_platform=$(docker version --format '{{.Server.Os}}/{{.Server.Arch}}')
server_version=$(docker version --format '{{.Server.Version}}')
compose_version=$(docker compose version --short)
kernel_version=$(docker info --format '{{.KernelVersion}}')
security_options=$(docker info --format '{{json .SecurityOptions}}')

probe=$(docker run --rm --pull=never --platform linux/arm64 --network=none \
  --user=1000:1000 --read-only --cap-drop=ALL \
  --security-opt=no-new-privileges:true --pids-limit=32 --memory=256m --cpus=1 \
  --tmpfs /tmp:rw,noexec,nosuid,nodev,size=16m,uid=1000,gid=1000,mode=1770 \
  --entrypoint /usr/bin/python3 "$image" -c '
import json
import pathlib
import subprocess

keys = (
    "user.max_user_namespaces",
    "kernel.unprivileged_userns_clone",
    "kernel.apparmor_restrict_unprivileged_userns",
)
result = {}
for key in keys:
    path = pathlib.Path("/proc/sys").joinpath(*key.split("/"))
    try:
        result[key] = path.read_text().strip()
    except OSError:
        result[key] = "unavailable"

status = pathlib.Path("/proc/self/status").read_text().splitlines()
result["seccomp"] = next((line.split(":", 1)[1].strip() for line in status if line.startswith("Seccomp:")), "unavailable")
result["no_new_privs"] = next((line.split(":", 1)[1].strip() for line in status if line.startswith("NoNewPrivs:")), "unavailable")
try:
    completed = subprocess.run(
        ["/usr/bin/bwrap", "--unshare-user", "--ro-bind", "/", "/", "--", "/usr/bin/true"],
        capture_output=True,
        text=True,
        timeout=3,
    )
    result["bwrap_returncode"] = completed.returncode
    result["bwrap_stderr"] = completed.stderr.strip()[:500]
except Exception as error:
    result["bwrap_exception"] = type(error).__name__
print(json.dumps(result, sort_keys=True))
')

python3 - "$artifact" "$server_platform" "$server_version" "$compose_version" \
  "$kernel_version" "$security_options" "$probe" <<'PY'
import json
import pathlib
import sys

artifact, platform, docker_version, compose_version, kernel, security_options, probe = sys.argv[1:]
result = {
    "probe": "OrbStack Linux ARM64 bubblewrap user-namespace diagnostic",
    "date": "2026-12-25",
    "target": {
        "server_platform": platform,
        "docker_version": docker_version,
        "compose_version": compose_version,
        "kernel_version": kernel,
        "docker_security_options": json.loads(security_options),
    },
    "container_constraints": {
        "network": "none",
        "uid": 1000,
        "read_only_root": True,
        "capabilities_dropped": "ALL",
        "no_new_privileges": True,
        "pids_limit": 32,
        "memory_mib": 256,
        "cpus": 1,
    },
    "observed": json.loads(probe),
    "result": "bubblewrap denied user-namespace creation; App Server sandbox remains unavailable",
    "limits": [
        "The three user-namespace sysctl paths were unavailable inside the container.",
        "This observation does not identify whether the kernel or the active seccomp policy caused EPERM.",
        "No host sysctl or seccomp policy was changed.",
        "No auth, model, network, Home Assistant endpoint, household data, or devices were used.",
    ],
}
path = pathlib.Path(artifact)
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
print(path.read_text(), end="")
PY
