#!/bin/sh
set -eu

repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
artifact_dir=$(CDPATH= cd -- "$repo_root/spikes/f0/artifacts" && pwd)
result_name=${HABITAT_F0_RESULT_NAME:-openssh-app-server-authenticated-turn-arm64.json}

case "$result_name" in
  ''|*[!A-Za-z0-9._-]*)
    echo "Result name must be a plain .json filename." >&2
    exit 2
    ;;
esac
case "$result_name" in
  *.json) ;;
  *) echo "Result name must end in .json." >&2; exit 2 ;;
esac
artifact="$artifact_dir/$result_name"

if [ -z "${HABITAT_F0_AUTH_SOURCE:-}" ] || [ ! -f "$HABITAT_F0_AUTH_SOURCE" ]; then
  echo "Set HABITAT_F0_AUTH_SOURCE to an owner-only OpenAI Codex auth.json file." >&2
  exit 2
fi
if [ -e "$artifact" ]; then
  echo "A result already exists for the one approved turn; refusing to run it again." >&2
  exit 2
fi

umask 077
set +e
python3 "$repo_root/spikes/f0/openssh_app_server_protocol_probe.py" --authenticated-one-turn > "$artifact"
run_status=$?
set -e

if ! python3 -m json.tool "$artifact" >/dev/null 2>&1; then
  cat > "$artifact" <<'JSON'
{
  "probe": "one synthetic authenticated App Server turn with Core broker callbacks over OpenSSH stdio",
  "result": "fail",
  "failure_type": "probe_output_invalid_json",
  "model_turn_start_calls": 0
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
print(json.dumps({
    "result": record.get("result"),
    "tested_commit": record.get("tested_commit"),
    "model_turn_start_calls": record.get("model_turn_start_calls"),
    "tool_call_sequence": record.get("authenticated_turn", {}).get("tool_call_sequence", []),
    "turn_status": record.get("turn_status"),
    "failure_type": record.get("failure_type") or record.get("turn_failure_type"),
}, sort_keys=True))
PY

exit "$run_status"
