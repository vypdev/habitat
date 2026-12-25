#!/bin/sh
set -eu
umask 077

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
base_file="$script_dir/app-server-broker-internal.yaml"
overlay_file="$script_dir/app-server-one-inference.overlay.yaml"
proxy_overlay_file="$script_dir/app-server-catalog-proxy.overlay.yaml"
project_name="habitat-f0-catalog-diagnostic-$$"
artifact="$script_dir/../artifacts/app-server-catalog-proxy-diagnostic-two-host-arm64.json"
client_network="${project_name}_client_net"
egress_network="${project_name}_egress_net"
compose_error="/tmp/habitat-f0-catalog-diagnostic-$$.log"
auth_root=${CODEX_HOME:-"$HOME/.codex"}
CODEX_AUTH_FILE="$auth_root/auth.json"
HOST_UID=$(id -u)
HOST_GID=$(id -g)
export CODEX_AUTH_FILE HOST_UID HOST_GID

cleanup() {
  docker compose --project-name "$project_name" \
    --file "$base_file" --file "$overlay_file" --file "$proxy_overlay_file" \
    down --volumes >/dev/null 2>"$compose_error" || true
  rm -f "$compose_error"
}
trap cleanup EXIT HUP INT TERM

if [ ! -f "$CODEX_AUTH_FILE" ] || ! python3 -c \
  'import os,stat,sys; p=sys.argv[1]; sys.exit(0 if stat.S_IMODE(os.stat(p).st_mode) & 0o077 == 0 else 1)' \
  "$CODEX_AUTH_FILE"; then
  printf '{"probe":"OrbStack ARM64 model-list diagnostic, no inference","result":"blocked","reason":"private auth file missing or broader than owner-only mode"}\n' > "$artifact"
  cat "$artifact"
  exit 2
fi

if ! docker image inspect --format '{{.Os}}/{{.Architecture}}' \
  habitat-f0-codex-security:0.180.0-alpha.5.1-arm64 2>"$compose_error" \
  | grep -Fx 'linux/arm64' >/dev/null; then
  printf '{"probe":"OrbStack ARM64 model-list diagnostic, no inference","result":"blocked","reason":"pinned ARM64 image unavailable"}\n' > "$artifact"
  cat "$artifact"
  exit 2
fi

if ! docker compose --project-name "$project_name" \
  --file "$base_file" --file "$overlay_file" --file "$proxy_overlay_file" \
  up -d --wait proxy >/dev/null 2>"$compose_error"; then
  printf '{"probe":"OrbStack ARM64 model-list diagnostic, no inference","result":"fail","reason":"restricted proxy did not start"}\n' > "$artifact"
  cat "$artifact"
  exit 2
fi

client_internal=$(docker network inspect --format '{{.Internal}}' "$client_network" 2>"$compose_error")
egress_internal=$(docker network inspect --format '{{.Internal}}' "$egress_network" 2>"$compose_error")
host_ports=$(docker compose --project-name "$project_name" \
  --file "$base_file" --file "$overlay_file" --file "$proxy_overlay_file" \
  config --format json 2>"$compose_error" | python3 -c \
  'import json,sys; print("true" if any(s.get("ports") for s in json.load(sys.stdin)["services"].values()) else "false")')
proxy_net_ok=$(docker network inspect --format '{{range $id, $c := .Containers}}{{println $c.Name}}{{end}}' \
  "$egress_network" 2>"$compose_error" | python3 -c \
  'import sys; names=sys.stdin.read().split(); print("true" if len(names)==1 and "proxy" in names[0] else "false")')

if [ "$client_internal" != "true" ] || [ "$egress_internal" != "false" ] \
  || [ "$host_ports" != "false" ] || [ "$proxy_net_ok" != "true" ]; then
  printf '{"probe":"OrbStack ARM64 model-list diagnostic, no inference","result":"fail","reason":"Compose egress or host-port boundary check failed"}\n' > "$artifact"
  cat "$artifact"
  exit 2
fi

if docker compose --project-name "$project_name" \
  --file "$base_file" --file "$overlay_file" --file "$proxy_overlay_file" \
  run --rm --no-deps one_inference /workspace/app_server_compose_catalog_diagnostic.py \
  > "$artifact" 2>"$compose_error"; then
  run_status=0
else
  run_status=$?
fi

cat "$artifact"
exit "$run_status"
