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

cat "$artifact"
exit "$run_status"
