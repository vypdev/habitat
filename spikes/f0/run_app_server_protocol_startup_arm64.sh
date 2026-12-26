#!/bin/sh
set -eu

repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
artifact="$repo_root/spikes/f0/artifacts/app-server-protocol-startup-arm64.json"
container_name="habitat-f0-protocol-startup-$$"
image="habitat-f0-codex-security:0.180.0-alpha.5.1-arm64"

docker image inspect --format '{{.Os}}/{{.Architecture}}' "$image" | grep -Fx 'linux/arm64' >/dev/null
docker_server=$(docker version --format '{{.Server.Os}}/{{.Server.Arch}}')
docker_version=$(docker version --format '{{.Server.Version}}')
printf %s "$docker_server" | grep -Fx 'linux/arm64' >/dev/null

if docker run --rm --pull=never --name "$container_name" --platform linux/arm64 \
  --network=none --read-only --cap-drop=ALL \
  --security-opt no-new-privileges:true --pids-limit 32 --memory 512m --cpus 1.0 \
  --user 1000:1000 --init \
  --tmpfs /run/f0-protocol:rw,noexec,nosuid,nodev,size=64m,uid=1000,gid=1000,mode=0700 \
  --tmpfs /tmp:rw,noexec,nosuid,nodev,size=32m,uid=1000,gid=1000,mode=0700 \
  --mount "type=bind,src=$repo_root/spikes/f0,dst=/workspace,readonly" \
  --workdir /workspace \
  --env CODEX_HOME=/run/f0-protocol/codex-home \
  --env HOME=/run/f0-protocol/home \
  --env TMPDIR=/run/f0-protocol/tmp \
  --env HABITAT_F0_LOG_DIR=/run/f0-protocol/logs \
  --env PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
  --env LANG=C.UTF-8 \
  --entrypoint /usr/bin/python3 \
  "$image" /workspace/app_server_protocol_startup_probe.py > "$artifact"; then
  run_status=0
else
  run_status=$?
fi

if ! python3 -m json.tool "$artifact" >/dev/null 2>&1; then
  cat > "$artifact" <<'JSON'
{
  "probe": "Codex App Server stdio protocol startup only",
  "result": "fail",
  "failure_type": "container_execution_failed"
}
JSON
fi

leftover=$(docker ps -aq --filter "name=$container_name")
python3 - "$artifact" "$leftover" "$docker_server" "$docker_version" "$image" <<'PY'
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
report = json.loads(path.read_text(encoding="utf-8"))
leftover = bool(sys.argv[2].strip())
report["container_configuration"] = {
    "docker_server": sys.argv[3],
    "docker_version": sys.argv[4],
    "image": sys.argv[5],
    "platform": "linux/arm64",
    "network": "none",
    "root_filesystem_read_only": True,
    "capabilities_dropped": "ALL",
    "no_new_privileges": True,
    "privileged": False,
    "uid": 1000,
    "pids_limit": 32,
    "memory_limit_mib": 512,
    "cpu_limit": 1.0,
    "source_mount_read_only": True,
    "host_ports_published": False,
    "docker_socket_mounted": False,
}
report["cleanup"] = {"container_removed": not leftover}
report.setdefault("checks", {})["container_removed"] = not leftover
if leftover:
    report["result"] = "fail"
    report["failure_type"] = "container_cleanup_failed"
path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY

cat "$artifact"
if [ "$run_status" -ne 0 ] || [ -n "$leftover" ]; then
  exit 1
fi
