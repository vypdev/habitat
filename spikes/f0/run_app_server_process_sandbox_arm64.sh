#!/bin/sh
set -eu

repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
image=habitat-f0-codex-security:0.180.0-alpha.5.1-arm64
expected_image_id=sha256:76de5fc0859db3ed347908ab2436fbaf71ba126d1abb5e4554fa8abfaf36f66d
artifact="$repo_root/spikes/f0/artifacts/app-server-process-sandbox-arm64.json"
output=$(mktemp)
trap 'rm -f "$output"' EXIT HUP INT TERM

image_id=$(docker image inspect --format '{{.Id}}' "$image")
image_platform=$(docker image inspect --format '{{.Os}}/{{.Architecture}}' "$image")
if [ "$image_id" != "$expected_image_id" ] || [ "$image_platform" != linux/arm64 ]; then
  printf '%s\n' '{"probe":"App Server process-tree Landlock/seccomp smoke","result":"fail","failure_type":"cached_image_identity_mismatch"}' > "$artifact"
  cat "$artifact"
  exit 1
fi

set +e
docker run --rm --pull=never --platform linux/arm64 --network=none \
  --read-only --cap-drop=ALL --security-opt no-new-privileges:true \
  --pids-limit 96 --memory 768m --cpus 2.0 \
  --tmpfs /tmp:rw,noexec,nosuid,nodev,size=64m,uid=1000,gid=1000,mode=1770 \
  --mount "type=bind,src=$repo_root,dst=/workspace,readonly" \
  --workdir /workspace --env PYTHONDONTWRITEBYTECODE=1 --user 1000:1000 \
  --entrypoint /usr/bin/python3 \
  "$image" /workspace/spikes/f0/app_server_process_sandbox_probe.py > "$output"
run_status=$?
set -e

if ! python3 -m json.tool "$output" >/dev/null 2>&1; then
  printf '%s\n' '{"probe":"App Server process-tree Landlock/seccomp smoke","result":"fail","failure_type":"probe_output_invalid_json"}' > "$artifact"
  cat "$artifact"
  exit 1
fi

python3 - "$output" "$artifact" "$image_id" <<'PY'
import datetime
import json
import pathlib
import subprocess
import sys

source_path, artifact_path, image_id = sys.argv[1:]
record = json.loads(pathlib.Path(source_path).read_text(encoding="utf-8"))
record["observed_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
record["tested_commit"] = subprocess.run(
    ["git", "-C", str(pathlib.Path(artifact_path).parents[3]), "rev-parse", "HEAD"],
    capture_output=True, text=True, check=True,
).stdout.strip()
record["runner"] = {
    "image": "habitat-f0-codex-security:0.180.0-alpha.5.1-arm64",
    "image_id": image_id,
    "platform": "linux/arm64",
    "network": "none",
    "root_filesystem": "read-only",
    "source_mount": "repository read-only",
    "capabilities": "all dropped",
    "no_new_privileges": True,
    "user": "1000:1000",
    "pids_limit": 96,
    "memory_limit_mib": 768,
    "cpu_limit": 2.0,
}
pathlib.Path(artifact_path).write_text(
    json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8"
)
PY

cat "$artifact"
exit "$run_status"
