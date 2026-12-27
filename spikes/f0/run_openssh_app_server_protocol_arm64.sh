#!/bin/sh
set -eu

repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
artifact="$repo_root/spikes/f0/artifacts/openssh-app-server-transport-arm64.json"

set +e
python3 "$repo_root/spikes/f0/openssh_app_server_protocol_probe.py" > "$artifact"
run_status=$?
set -e

if ! python3 -m json.tool "$artifact" >/dev/null 2>&1; then
  cat > "$artifact" <<'JSON'
{
  "probe": "OpenSSH host-pinned stdio App Server protocol prototype",
  "result": "fail",
  "failure_type": "probe_output_invalid_json"
}
JSON
fi

python3 - "$artifact" "$repo_root" <<'PY'
import json
import pathlib
import subprocess
import sys

artifact_path = pathlib.Path(sys.argv[1])
repo_root = pathlib.Path(sys.argv[2])
record = json.loads(artifact_path.read_text(encoding="utf-8"))
record["tested_commit"] = subprocess.run(
    ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
    capture_output=True, text=True, check=True,
).stdout.strip()
changed = subprocess.run(
    ["git", "-C", str(repo_root), "status", "--porcelain"],
    capture_output=True, text=True, check=True,
).stdout.splitlines()
record["non_artifact_source_tree_clean_before_artifact_write"] = all(
    line[3:].startswith("spikes/f0/artifacts/") for line in changed
)
artifact_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY

cat "$artifact"
exit "$run_status"
