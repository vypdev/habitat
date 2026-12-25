#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
compose_file="$script_dir/codex-stable-runtime.yaml"
artifact="$script_dir/../artifacts/codex-stable-0.180.0-arm64.json"
project_name="habitat-f0-stable-runtime-$$"
proxy_network="${project_name}_probe_net"
egress_network="${project_name}_egress_net"

cleanup() {
  docker compose --project-name "$project_name" --file "$compose_file" down --volumes >/dev/null 2>&1 || true
}
trap cleanup EXIT HUP INT TERM

docker image inspect --format '{{.Os}}/{{.Architecture}}' \
  habitat-f0-codex-security:0.180.0-alpha.5.1-arm64 | grep -Fx 'linux/arm64' >/dev/null
docker compose --project-name "$project_name" --file "$compose_file" up -d --wait proxy >/dev/null
network_internal=$(docker network inspect --format '{{.Internal}}' "$proxy_network")
test "$network_internal" = 'true'
egress_internal=$(docker network inspect --format '{{.Internal}}' "$egress_network")
test "$egress_internal" = 'false'
host_ports=$(docker compose --project-name "$project_name" --file "$compose_file" config --format json \
  | python3 -c 'import json,sys; print("true" if any(service.get("ports") for service in json.load(sys.stdin)["services"].values()) else "false")')
test "$host_ports" = 'false'

set +e
docker compose --project-name "$project_name" --file "$compose_file" run --rm --no-deps runtime >"$artifact"
probe_status=$?
set -e

docker compose --project-name "$project_name" --file "$compose_file" down --volumes >/dev/null
trap - EXIT HUP INT TERM
exit "$probe_status"
