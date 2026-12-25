#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
project_name="habitat-f0-identity-$$"
compose_file="$script_dir/identity-isolation.yaml"
artifact="$script_dir/../artifacts/compose-identity-isolation-arm64.json"

cleanup() {
  docker compose --project-name "$project_name" --file "$compose_file" down --volumes >/dev/null 2>&1 || true
}
trap cleanup EXIT HUP INT TERM

docker image inspect --format '{{.Os}}/{{.Architecture}}' \
  habitat-f0-codex-security:0.180.0-alpha.5.1-arm64 | grep -Fx 'linux/arm64' >/dev/null
docker compose --project-name "$project_name" --file "$compose_file" run --rm --no-deps auth-seed >/dev/null
docker compose --project-name "$project_name" --file "$compose_file" up -d broker control bridge >/dev/null

if docker compose --project-name "$project_name" --file "$compose_file" run --rm --no-deps worker > "$artifact"; then
  run_status=0
else
  run_status=$?
fi

docker compose --project-name "$project_name" --file "$compose_file" down --volumes >/dev/null
trap - EXIT HUP INT TERM
cat "$artifact"
exit "$run_status"
