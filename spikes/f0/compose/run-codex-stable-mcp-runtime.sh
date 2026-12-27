#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
compose_file="$script_dir/codex-stable-runtime.yaml"
override_file="$script_dir/codex-stable-mcp-runtime.override.yaml"
artifact="$script_dir/../artifacts/codex-stable-0.180.0-mcp-arm64.json"
project_name="habitat-f0-stable-mcp-$$"
proxy_network="${project_name}_probe_net"
egress_network="${project_name}_egress_net"

cleanup() {
  docker compose --project-name "$project_name" \
    --file "$compose_file" --file "$override_file" down --volumes >/dev/null 2>&1 || true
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
assert not any(item.get("target") == "/var/run/docker.sock" for item in service["volumes"])
assert service["tmpfs"] == ["/tmp:rw,exec,nosuid,nodev,size=1073741824,uid=1002,gid=1002,mode=0700"]
'

set +e
docker compose --project-name "$project_name" \
  --file "$compose_file" --file "$override_file" run --rm --no-deps runtime >"$artifact"
probe_status=$?
set -e

docker compose --project-name "$project_name" \
  --file "$compose_file" --file "$override_file" down --volumes >/dev/null
trap - EXIT HUP INT TERM
exit "$probe_status"
