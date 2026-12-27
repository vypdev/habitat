#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
compose_file="$script_dir/app-server-linux-smoke.yaml"
project_name="habitat-f0-durable-broker-$$"
artifact="$script_dir/../artifacts/durable-broker-arm64.json"
tmp_output=$(mktemp "${TMPDIR:-/tmp}/habitat-f0-durable-broker.XXXXXX")
docker_context=$(docker context show)
daemon_platform=$(docker info --format '{{.OSType}}/{{.Architecture}}')

cleanup() {
  docker compose --project-name "$project_name" --file "$compose_file" down --volumes >/dev/null 2>&1 || true
  rm -f "$tmp_output"
}
trap cleanup EXIT HUP INT TERM

docker image inspect --format '{{.Os}}/{{.Architecture}}' \
  habitat-f0-codex-security:0.180.0-alpha.5.1-arm64 | grep -Fx 'linux/arm64' >/dev/null
image_digest=$(docker image inspect --format '{{.Id}}' \
  habitat-f0-codex-security:0.180.0-alpha.5.1-arm64)

if docker compose --project-name "$project_name" --file "$compose_file" \
  run --rm --no-TTY --pull never --entrypoint /usr/bin/python3 appserver-smoke \
  -m unittest -v test_broker.py test_mcp_http.py test_job_lifecycle.py > "$tmp_output" 2>&1; then
  run_status=0
else
  run_status=$?
fi

cat "$tmp_output"
docker compose --project-name "$project_name" --file "$compose_file" down --volumes >/dev/null 2>&1 || true
leftover_containers=$(docker ps -a --filter "name=$project_name" --format '{{.ID}}' | wc -l | tr -d ' ')
leftover_networks=$(docker network ls --filter "name=$project_name" --format '{{.ID}}' | wc -l | tr -d ' ')
python3 - "$tmp_output" "$artifact" "$run_status" "$docker_context" "$daemon_platform" \
  "$image_digest" \
  "$leftover_containers" "$leftover_networks" <<'PY'
import json
import pathlib
import re
import sys
from datetime import datetime, timezone

(
    output_path, artifact_path, status_text, docker_context, daemon_platform,
    image_digest, containers_text, networks_text,
) = sys.argv[1:]
raw = pathlib.Path(output_path).read_text(errors="replace")
test_re = re.compile(r"^(test_[A-Za-z0-9_]+) \([^)]*\) \.\.\. (ok|FAIL|ERROR)$", re.M)
tests = [{"name": name, "result": result.lower()} for name, result in test_re.findall(raw)]
summary = re.search(r"^Ran (\d+) tests? in ([0-9.]+)s$", raw, re.M)
run_status = int(status_text)
leftover_containers = int(containers_text)
leftover_networks = int(networks_text)
expected_tests = 42
tests_passed = (run_status == 0 and summary is not None and int(summary.group(1)) == expected_tests
                and len(tests) == expected_tests and all(item["result"] == "ok" for item in tests))
cleanup_passed = leftover_containers == 0 and leftover_networks == 0
passed = tests_passed and cleanup_passed
result = {
    "probe": "synthetic F0 durable broker, HTTP transport, and job recovery suite",
    "result": "pass" if passed else "fail",
    "target": {
        "docker_context": docker_context,
        "daemon_platform": daemon_platform,
        "container_platform": "linux/arm64",
    },
    "image": "habitat-f0-codex-security:0.180.0-alpha.5.1-arm64",
    "image_digest": image_digest,
    "container_controls": {
        "network": "none",
        "root_filesystem_read_only": True,
        "workspace_mount_read_only": True,
        "capabilities": "dropped-all",
        "no_new_privileges": True,
        "user": "1000:1000",
        "pids_limit": 32,
        "memory_limit_mib": 768,
        "cpus": 2.0,
        "docker_socket_mounted": False,
    },
    "checks": {
        "authenticated": False,
        "model_turn_started": False,
        "inference": False,
        "home_assistant_access": False,
        "household_data_used": False,
        "test_count": len(tests),
        "all_tests_passed": tests_passed,
        "container_cleanup_verified": leftover_containers == 0,
        "temporary_networks_removed": leftover_networks == 0,
    },
    "cleanup": {
        "leftover_containers": leftover_containers,
        "leftover_networks": leftover_networks,
    },
    "metrics": {"test_duration_seconds": float(summary.group(2)) if summary else None},
    "tests": tests,
    "limitations": [
        "The SQLite-backed broker is an F0 synthetic spike, not the production broker or App Server composition root.",
        "The test exercises HTTP grant creation, restart persistence, and durable revocation without a model turn.",
        "This does not qualify App Server child isolation or a Habitat deployment.",
    ],
    "observed_at": datetime.now(timezone.utc).isoformat(),
}
path = pathlib.Path(artifact_path)
path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
print(path.read_text(), end="")
if not passed:
    raise SystemExit(1)
PY
