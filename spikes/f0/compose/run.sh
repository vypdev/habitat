#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$script_dir"
project_name="habitat-f0-compose-arm64-$$"
compose_file="$script_dir/compose.yaml"
artifact="$script_dir/../artifacts/security-compose-arm64.json"

cleanup() {
  docker compose --project-name "$project_name" --file "$compose_file" down --volumes >/dev/null 2>&1 || true
}
trap cleanup EXIT HUP INT TERM

mkdir -p "$(dirname -- "$artifact")"
docker compose --project-name "$project_name" --file "$compose_file" build --pull f0-security

if docker compose --project-name "$project_name" --file "$compose_file" run --rm --no-TTY f0-security > "$artifact"; then
  run_status=0
else
  run_status=$?
fi

cat "$artifact"
exit "$run_status"
