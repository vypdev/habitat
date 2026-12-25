#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
project_name="habitat-f0-app-server-broker-$$"
compose_file="$script_dir/app-server-broker-internal.yaml"
artifact="$script_dir/../artifacts/app-server-broker-host-bridge-compose-arm64.json"
broker_network="${project_name}_broker_net"
client_network="${project_name}_client_net"
egress_network="${project_name}_egress_net"

cleanup() {
  docker compose --project-name "$project_name" --file "$compose_file" down --volumes >/dev/null 2>&1 || true
}
trap cleanup EXIT HUP INT TERM

docker image inspect --format '{{.Os}}/{{.Architecture}}' \
  habitat-f0-codex-security:0.180.0-alpha.5.1-arm64 | grep -Fx 'linux/arm64' >/dev/null
docker compose --project-name "$project_name" --file "$compose_file" up -d --wait broker proxy >/dev/null

broker_internal=$(docker network inspect --format '{{.Internal}}' "$broker_network")
client_internal=$(docker network inspect --format '{{.Internal}}' "$client_network")
egress_internal=$(docker network inspect --format '{{.Internal}}' "$egress_network")
broker_uid=$(docker compose --project-name "$project_name" --file "$compose_file" exec -T broker id -u | tr -d '\r\n')
host_ports=$(docker compose --project-name "$project_name" --file "$compose_file" config --format json \
  | python3 -c 'import json,sys; print("true" if any(s.get("ports") for s in json.load(sys.stdin)["services"].values()) else "false")')
proxy_net_ok=$(docker network inspect --format '{{range $id, $c := .Containers}}{{println $c.Name}}{{end}}' \
  "$egress_network" | python3 -c \
  'import sys; names=sys.stdin.read().split(); print("true" if len(names)==1 and "proxy" in names[0] else "false")')

if [ "$broker_internal" != "true" ] || [ "$client_internal" != "true" ] \
  || [ "$egress_internal" != "false" ] || [ "$host_ports" != "false" ] \
  || [ "$proxy_net_ok" != "true" ] \
  || [ "$broker_uid" != "1001" ]; then
  printf '{"probe":"App Server host bridge to separate internal HTTP MCP broker","result":"fail","reason":"network, port publication, or broker UID check failed"}\n' > "$artifact"
  cat "$artifact"
  exit 2
fi

if docker compose --project-name "$project_name" --file "$compose_file" run --rm --no-deps \
  -e HABITAT_F0_COMPOSE_NETWORK_INTERNAL="$broker_internal" \
  -e HABITAT_F0_CLIENT_NETWORK_INTERNAL="$client_internal" \
  -e HABITAT_F0_PROXY_EGRESS_ONLY="$proxy_net_ok" \
  -e HABITAT_F0_BROKER_UID="$broker_uid" \
  -e HABITAT_F0_BROKER_HOST_PORTS_PUBLISHED="$host_ports" \
  bridge > "$artifact"; then
  run_status=0
else
  run_status=$?
fi

cat "$artifact"
exit "$run_status"
