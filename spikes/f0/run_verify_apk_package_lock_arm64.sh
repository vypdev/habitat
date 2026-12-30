#!/bin/sh
set -eu

repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
image=habitat-f0-codex-security:0.180.0-alpha.5.1-arm64
expected_image_id=sha256:76de5fc0859db3ed347908ab2436fbaf71ba126d1abb5e4554fa8abfaf36f66d
lock="$repo_root/spikes/f0/codex-runtime/apk-installed-package-inventory-arm64.json"
artifact="$repo_root/spikes/f0/artifacts/apk-installed-package-inventory-check-arm64.json"

image_id=$(docker image inspect --format '{{.Id}}' "$image")
platform=$(docker image inspect --format '{{.Os}}/{{.Architecture}}' "$image")
if [ "$image_id" != "$expected_image_id" ] || [ "$platform" != linux/arm64 ]; then
  printf '%s\n' '{"result":"fail","reason":"pinned image identity or platform mismatch"}' > "$artifact"
  cat "$artifact"
  exit 1
fi

if result=$(docker run --rm --pull=never --platform linux/arm64 --network=none \
  --read-only --cap-drop=ALL --security-opt no-new-privileges:true \
  --pids-limit 8 --memory 128m --cpus 0.25 \
  --mount "type=bind,src=$repo_root/spikes/f0,dst=/workspace,readonly" \
  --entrypoint /usr/bin/python3 "$image" \
  /workspace/verify_apk_package_lock.py \
  --lock /workspace/codex-runtime/apk-installed-package-inventory-arm64.json); then
  status=0
else
  status=$?
fi

python3 - "$artifact" "$lock" "$image_id" "$platform" "$status" "$result" <<'PY'
import datetime
import hashlib
import json
import pathlib
import subprocess
import sys

artifact_path, lock_path, image_id, platform, status, output = sys.argv[1:]
lock_bytes = pathlib.Path(lock_path).read_bytes()
try:
    verification = json.loads(output)
except json.JSONDecodeError:
    verification = {"result": "fail", "output": output[-2000:]}
report = {
    "schema_version": 1,
    "result": "pass" if status == "0" and verification.get("result") == "pass" else "fail",
    "image": "habitat-f0-codex-security:0.180.0-alpha.5.1-arm64",
    "image_id": image_id,
    "platform": platform,
    "lock_path": "spikes/f0/codex-runtime/apk-installed-package-inventory-arm64.json",
    "lock_sha256": hashlib.sha256(lock_bytes).hexdigest(),
    "verification": verification,
    "container_controls": {
        "network": "none",
        "root_filesystem": "read-only",
        "capabilities": "all dropped",
        "source_mount": "spikes/f0 read-only",
        "pids_limit": 8,
        "memory_limit_mib": 128,
        "cpu_limit": 0.25,
    },
    "tested_commit": subprocess.run(
        ["git", "-C", str(pathlib.Path(artifact_path).parents[3]), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    ).stdout.strip(),
    "recorded_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
}
pathlib.Path(artifact_path).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(json.dumps({"result": report["result"], "package_count": verification.get("package_record_count"), "artifact": artifact_path}, sort_keys=True))
if report["result"] != "pass":
    raise SystemExit(1)
PY
