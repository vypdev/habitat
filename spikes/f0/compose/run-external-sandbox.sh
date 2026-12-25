#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$script_dir"
project_name="habitat-f0-external-sandbox-$$"
artifact="$script_dir/../artifacts/security-compose-external-arm64.json"

cleanup() {
  docker compose --project-name "$project_name" --file "$script_dir/compose.yaml" \
    --file "$script_dir/compose-external.yaml" down --volumes >/dev/null 2>&1 || true
}
trap cleanup EXIT HUP INT TERM

mkdir -p "$(dirname -- "$artifact")"
docker image inspect --format '{{.Os}}/{{.Architecture}}' \
  habitat-f0-codex-security:0.180.0-alpha.5.1-arm64 >/dev/null

if docker compose --project-name "$project_name" --file "$script_dir/compose.yaml" \
  --file "$script_dir/compose-external.yaml" run --rm --no-TTY f0-security > "$artifact"; then
  run_status=0
else
  run_status=$?
fi

cat "$artifact"
exit "$run_status"
