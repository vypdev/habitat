#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
base_file="$script_dir/app-server-broker-internal.yaml"
project_name="habitat-f0-remote-mcp-$$"
artifact="$script_dir/../artifacts/app-server-remote-mcp-compose-arm64.json"
compose_error="/tmp/habitat-f0-remote-mcp-compose-$$.log"
broker_network="${project_name}_broker_net"
client_network="${project_name}_client_net"

cleanup() {
  docker compose --project-name "$project_name" --file "$base_file" down --volumes >/dev/null 2>"$compose_error" || true
  rm -f "$compose_error"
}
trap cleanup EXIT HUP INT TERM

docker image inspect --format '{{.Os}}/{{.Architecture}}' \
  habitat-f0-codex-security:0.180.0-alpha.5.1-arm64 | grep -Fx 'linux/arm64' >/dev/null
docker compose --project-name "$project_name" --file "$base_file" up -d --wait broker >/dev/null
docker compose --project-name "$project_name" --file "$base_file" create bridge >/dev/null

broker_internal=$(docker network inspect --format '{{.Internal}}' "$broker_network")
client_internal=$(docker network inspect --format '{{.Internal}}' "$client_network")
broker_uid=$(docker compose --project-name "$project_name" --file "$base_file" exec -T broker id -u | tr -d '\r\n')
host_ports=$(docker compose --project-name "$project_name" --file "$base_file" config --format json \
  | python3 -c 'import json,sys; print("true" if any(s.get("ports") for s in json.load(sys.stdin)["services"].values()) else "false")')

if [ "$broker_internal" != "true" ] || [ "$client_internal" != "true" ] \
  || [ "$broker_uid" != "1001" ] || [ "$host_ports" != "false" ]; then
  printf '{"probe":"OrbStack ARM64 no-model App Server HTTP MCP broker path","result":"fail","reason":"internal network, broker UID, or host-port boundary check failed"}\n' > "$artifact"
  cat "$artifact"
  exit 2
fi

if docker compose --project-name "$project_name" --file "$base_file" run --rm --no-deps \
  -e HABITAT_F0_COMPOSE_NETWORK_INTERNAL="$broker_internal" \
  -e HABITAT_F0_CLIENT_NETWORK_INTERNAL="$client_internal" \
  -e HABITAT_F0_BROKER_UID="$broker_uid" \
  -e HABITAT_F0_BROKER_HOST_PORTS_PUBLISHED="$host_ports" \
  bridge /workspace/app_server_compose_remote_mcp_probe.py > "$artifact" 2>"$compose_error"; then
  run_status=0
else
  run_status=$?
fi

cat "$artifact"
exit "$run_status"
