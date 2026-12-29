#!/bin/sh
set -eu

repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
image_lock="$repo_root/spikes/f0/codex-runtime/stable-candidate/image-lock-arm64.json"
expected_digest=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["local_image_config_digest"])' "$image_lock")
suffix=$$
image_a="habitat-f0-codex-stable:0.180.0-arm64-build-a-$suffix"
image_b="habitat-f0-codex-stable:0.180.0-arm64-build-b-$suffix"

cleanup() {
  docker image rm "$image_a" "$image_b" >/dev/null 2>&1 || true
}
trap cleanup EXIT HUP INT TERM

docker build --no-cache -f "$repo_root/spikes/f0/compose/Dockerfile.stable" \
  -t "$image_a" "$repo_root/spikes/f0"
docker build --no-cache -f "$repo_root/spikes/f0/compose/Dockerfile.stable" \
  -t "$image_b" "$repo_root/spikes/f0"

digest_a=$(docker image inspect --format '{{.Id}}' "$image_a")
digest_b=$(docker image inspect --format '{{.Id}}' "$image_b")
if [ "$digest_a" != "$digest_b" ] || [ "$digest_a" != "$expected_digest" ]; then
  printf '%s\n' '{"result":"fail","reason":"stable_image_digest_mismatch"}'
  exit 1
fi

docker tag "$image_a" habitat-f0-codex-stable:0.180.0-arm64
printf '{"result":"pass","platform":"linux/arm64","image_config_digest":"%s","clean_builds":2}\n' "$digest_a"
