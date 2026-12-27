#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
compose_file="$script_dir/codex-stable-runtime.yaml"
override_file="$script_dir/codex-stable-mcp-runtime.override.yaml"
artifact="$script_dir/../artifacts/codex-stable-0.180.0-mcp-lock-arm64.json"
project_name="habitat-f0-stable-mcp-$$"
container_name="${project_name}-runtime"
stats_file="${artifact}.stats-$$"
proxy_network="${project_name}_probe_net"
egress_network="${project_name}_egress_net"

cleanup() {
  docker compose --project-name "$project_name" \
    --file "$compose_file" --file "$override_file" down --volumes >/dev/null 2>&1 || true
  rm -f "$stats_file"
}
trap cleanup EXIT HUP INT TERM

docker image inspect --format '{{.Os}}/{{.Architecture}}' \
  habitat-f0-codex-security:0.180.0-alpha.5.1-arm64 | grep -Fx 'linux/arm64' >/dev/null
docker compose --project-name "$project_name" \
  --file "$compose_file" --file "$override_file" up -d --wait proxy >/dev/null
test "$(docker network inspect --format '{{.Internal}}' "$proxy_network")" = 'true'
test "$(docker network inspect --format '{{.Internal}}' "$egress_network")" = 'false'
runtime_config=$(docker compose --project-name "$project_name" \
  --file "$compose_file" --file "$override_file" config --format json)
printf '%s' "$runtime_config" | python3 -c '
import json,sys
service=json.load(sys.stdin)["services"]["runtime"]
assert service["read_only"] is True
assert service.get("privileged", False) is False
assert "ALL" in service["cap_drop"]
assert service["pids_limit"] == 64
assert int(service["mem_limit"]) == 805306368
assert service["cpus"] == 2
assert not any(item.get("target") == "/var/run/docker.sock" for item in service["volumes"])
assert service["tmpfs"] == ["/tmp:rw,exec,nosuid,nodev,size=1073741824,uid=1002,gid=1002,mode=0700"]
'

docker compose --project-name "$project_name" \
  --file "$compose_file" --file "$override_file" run --rm --name "$container_name" \
  --no-deps runtime >"$artifact" &
runtime_pid=$!
: >"$stats_file"
while :; do
  container_state=$(docker inspect --format '{{.State.Status}}' "$container_name" 2>/dev/null || true)
  if [ "$container_state" = 'running' ]; then
    break
  fi
  if ! kill -0 "$runtime_pid" 2>/dev/null; then
    break
  fi
  sleep 0.1
done
while [ "$(docker inspect --format '{{.State.Status}}' "$container_name" 2>/dev/null || true)" = 'running' ]; do
  stat_line=$(docker stats --no-stream --format '{{.CPUPerc}}|{{.MemUsage}}' "$container_name" 2>/dev/null || true)
  if [ -n "$stat_line" ]; then
    printf '%s\n' "$stat_line" >>"$stats_file"
  fi
  sleep 0.25
done
set +e
wait "$runtime_pid"
probe_status=$?
set -e

cleanup_status=0
docker compose --project-name "$project_name" \
  --file "$compose_file" --file "$override_file" down --volumes >/dev/null 2>&1 || cleanup_status=$?
remaining_containers=$(docker ps -aq --filter "label=com.docker.compose.project=$project_name" | wc -l | tr -d '[:space:]')
remaining_networks=$(docker network ls -q --filter "label=com.docker.compose.project=$project_name" | wc -l | tr -d '[:space:]')
docker_server_version=$(docker version --format '{{.Server.Version}}')
compose_version=$(docker compose version --short)
container_host=$(docker info --format '{{.OperatingSystem}}/{{.Architecture}}')
PYTHONPATH="$script_dir/.." python3 - "$artifact" "$cleanup_status" "$remaining_containers" "$remaining_networks" \
  "$docker_server_version" "$compose_version" "$container_host" "$stats_file" <<'PY'
import json
import sys
from pathlib import Path
from docker_stats_summary import summarize_docker_stats

path = Path(sys.argv[1])
cleanup_status, containers, networks = map(int, sys.argv[2:5])
docker_server_version, compose_version, container_host, stats_path = sys.argv[5:]
report = json.loads(path.read_text(encoding="utf-8"))
report["container_host"] = {
    "docker_server_version": docker_server_version,
    "compose_version": compose_version,
    "operating_system_architecture": container_host,
}
report["cleanup_verification"] = {
    "compose_down_exit_code": cleanup_status,
    "remaining_project_containers": containers,
    "remaining_project_networks": networks,
}
if cleanup_status != 0 or containers != 0 or networks != 0:
    report["result"] = "fail"
    report["cleanup_verification"]["passed"] = False
else:
    report["cleanup_verification"]["passed"] = True
stats = summarize_docker_stats(Path(stats_path).read_text(encoding="utf-8").splitlines())
report["resource_measurement"] = {
    **stats,
    "sample_interval_seconds": 0.25,
    "configured_cpu_limit_cores": 2,
    "configured_memory_limit_bytes": 805306368,
    "configured_pid_limit": 64,
    "source": "docker stats --no-stream",
    "passed": stats["sample_count"] > 0 and stats["peak_memory_bytes"] > 0,
}
if not report["resource_measurement"]["passed"]:
    report["result"] = "fail"
path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
rm -f "$stats_file"
trap - EXIT HUP INT TERM
if [ "$cleanup_status" -ne 0 ] || [ "$remaining_containers" -ne 0 ] \
  || [ "$remaining_networks" -ne 0 ] || [ "$probe_status" -ne 0 ]; then
  exit 2
fi
exit "$probe_status"
