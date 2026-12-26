#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
compose_file="$script_dir/app-server-ws-isolated-worker.yaml"
probe="$script_dir/../app_server_ws_isolated_worker_probe.py"
project_name="habitat-f0-ws-worker-$$"
artifact="$script_dir/../artifacts/app-server-ws-isolated-worker-arm64.json"
worker_network="${project_name}_worker_net"
broker_network="${project_name}_broker_net"
control_network="${project_name}_control_net"
remote_mcp=false
if [ "${1:-}" = "--remote-mcp" ]; then
  remote_mcp=true
  artifact="$script_dir/../artifacts/app-server-ws-remote-mcp-worker-arm64.json"
elif [ "$#" -gt 0 ]; then
  printf 'usage: %s [--remote-mcp]\n' "$0" >&2
  exit 2
fi

cleanup() {
  HABITAT_F0_WS_TOKEN="${HABITAT_F0_WS_TOKEN:-cleanup-placeholder}" \
  HABITAT_F0_WS_TOKEN_SHA256="${HABITAT_F0_WS_TOKEN_SHA256:-0000000000000000000000000000000000000000000000000000000000000000}" \
    docker compose --project-name "$project_name" --file "$compose_file" down --volumes >/dev/null 2>&1 || true
}
trap cleanup EXIT HUP INT TERM

docker image inspect --format '{{.Os}}/{{.Architecture}}' \
  habitat-f0-codex-security:0.180.0-alpha.5.1-arm64 | grep -Fx 'linux/arm64' >/dev/null
HABITAT_F0_WS_TOKEN=$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')
HABITAT_F0_WS_TOKEN_SHA256=$(printf %s "$HABITAT_F0_WS_TOKEN" | shasum -a 256 | awk '{print $1}')
export HABITAT_F0_WS_TOKEN HABITAT_F0_WS_TOKEN_SHA256
if [ "$remote_mcp" = "true" ]; then
  HABITAT_F0_MCP_SESSION_TOKEN=$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')
  export HABITAT_F0_MCP_SESSION_TOKEN
fi

if [ "$remote_mcp" = "true" ]; then
  docker compose --project-name "$project_name" --file "$compose_file" up -d --wait broker control >/dev/null
  register_result=$(docker compose --project-name "$project_name" --file "$compose_file" run --rm --no-deps \
    bridge /workspace/app_server_ws_isolated_worker_probe.py --role register-session)
  session_registered=$(printf %s "$register_result" | python3 -c 'import json,sys; print("true" if json.load(sys.stdin).get("mcp_session_registered") is True else "false")')
  if [ "$session_registered" != "true" ]; then
    printf '{"probe":"App Server worker with remote MCP","result":"fail","functional_result":"fail","failure_type":"mcp_session_registration"}\n' > "$artifact"
    cat "$artifact"
    exit 2
  fi
  docker compose --project-name "$project_name" --file "$compose_file" up -d --wait worker >/dev/null
else
  docker compose --project-name "$project_name" --file "$compose_file" up -d --wait broker worker control >/dev/null
fi

worker_internal=$(docker network inspect --format '{{.Internal}}' "$worker_network")
broker_internal=$(docker network inspect --format '{{.Internal}}' "$broker_network")
control_internal=$(docker network inspect --format '{{.Internal}}' "$control_network")
worker_uid=$(docker compose --project-name "$project_name" --file "$compose_file" exec -T worker id -u | tr -d '\r\n')
broker_uid=$(docker compose --project-name "$project_name" --file "$compose_file" exec -T broker id -u | tr -d '\r\n')
host_ports=$(docker compose --project-name "$project_name" --file "$compose_file" config --format json \
  | python3 -c 'import json,sys; print("true" if any(service.get("ports") for service in json.load(sys.stdin)["services"].values()) else "false")')
worker_id=$(docker compose --project-name "$project_name" --file "$compose_file" ps -aq worker)
worker_pid_mode=$(docker inspect --format '{{.HostConfig.PidMode}}' "$worker_id")
worker_ipc_mode=$(docker inspect --format '{{.HostConfig.IpcMode}}' "$worker_id")
worker_readonly=$(docker inspect --format '{{.HostConfig.ReadonlyRootfs}}' "$worker_id")
worker_privileged=$(docker inspect --format '{{.HostConfig.Privileged}}' "$worker_id")
worker_security_opt=$(docker inspect --format '{{json .HostConfig.SecurityOpt}}' "$worker_id")

worker_pid_private=$(printf %s "$worker_pid_mode" | python3 -c 'import sys; v=sys.stdin.read().strip(); print("true" if v in ("", "private") else "false")')
worker_ipc_private=$(printf %s "$worker_ipc_mode" | python3 -c 'import sys; v=sys.stdin.read().strip(); print("true" if v in ("", "private") else "false")')
worker_no_new_privileges=$(printf %s "$worker_security_opt" | python3 -c 'import json,sys; v=json.loads(sys.stdin.read()); print("true" if "no-new-privileges:true" in v else "false")')

if [ "$worker_internal" != "true" ] || [ "$broker_internal" != "true" ] \
  || [ "$control_internal" != "true" ] || [ "$worker_uid" != "1002" ] \
  || [ "$broker_uid" != "1001" ] || [ "$host_ports" != "false" ] \
  || [ "$worker_pid_private" != "true" ] || [ "$worker_ipc_private" != "true" ] \
  || [ "$worker_readonly" != "true" ] || [ "$worker_privileged" != "false" ] \
  || [ "$worker_no_new_privileges" != "true" ]; then
  printf '{"probe":"isolated App Server WebSocket worker","result":"fail","functional_result":"fail","failure_type":"container_boundary_check"}\n' > "$artifact"
  cat "$artifact"
  exit 2
fi

auditor_result=$(docker compose --project-name "$project_name" --file "$compose_file" run --rm --no-deps auditor)
control_reachable=$(printf %s "$auditor_result" | python3 -c 'import json,sys; print("true" if json.load(sys.stdin).get("synthetic_control_reachable") is True else "false")')
marker_result=$(docker compose --project-name "$project_name" --file "$compose_file" exec -T worker \
  /usr/bin/python3 /workspace/app_server_ws_isolated_worker_probe.py --role marker-status)
marker_present=$(printf %s "$marker_result" | python3 -c 'import json,sys; print("true" if json.load(sys.stdin).get("marker_present") is True else "false")')
marker_mode_0400=$(printf %s "$marker_result" | python3 -c 'import json,sys; print("true" if json.load(sys.stdin).get("marker_mode_0400") is True else "false")')
broker_marker_result=$(docker compose --project-name "$project_name" --file "$compose_file" exec -T broker \
  /usr/bin/python3 /workspace/app_server_ws_isolated_worker_probe.py --role broker-marker-probe)
broker_marker_openable=$(printf %s "$broker_marker_result" | python3 -c 'import json,sys; print("true" if json.load(sys.stdin).get("openable") is True else "false")')
broker_marker_error_code=$(printf %s "$broker_marker_result" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("error_code") or "")')
mcp_config_empty=$(printf %s "$marker_result" | python3 -c 'import json,sys; print("true" if json.load(sys.stdin).get("mcp_config_has_no_servers") is True else "false")')
mcp_config_remote=$(printf %s "$marker_result" | python3 -c 'import json,sys; print("true" if json.load(sys.stdin).get("mcp_config_has_remote_server") is True else "false")')
session_token_absent=$(printf %s "$marker_result" | python3 -c 'import json,sys; print("true" if json.load(sys.stdin).get("mcp_session_token_absent_from_app_server_environment") is True else "false")')
app_server_child_count=$(printf %s "$marker_result" | python3 -c 'import json,sys; value=json.load(sys.stdin).get("app_server_child_count"); print(value if value is not None else -1)')
worker_docker_socket_absent=$(printf %s "$marker_result" | python3 -c 'import json,sys; print("true" if json.load(sys.stdin).get("docker_socket_absent") is True else "false")')
worker_env_keys=$(printf %s "$marker_result" | python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin).get("app_server_environment_keys", []),separators=(",", ":")))')
worker_ha_tokens=$(printf %s "$marker_result" | python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin).get("app_server_ha_token_names", []),separators=(",", ":")))')
worker_version=$(printf %s "$marker_result" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("app_server_version") or "unavailable")')
worker_rss_kb=$(printf %s "$marker_result" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("app_server_rss_kb") or 0)')
worker_cpu_ms=$(printf %s "$marker_result" | python3 -c 'import json,sys; value=json.load(sys.stdin).get("app_server_cpu_ms"); print(value if value is not None else "")')
worker_control_result=$(docker compose --project-name "$project_name" --file "$compose_file" exec -T worker \
  /usr/bin/python3 /workspace/app_server_ws_isolated_worker_probe.py --role network-check)
worker_control_denied=$(printf %s "$worker_control_result" | python3 -c 'import json,sys; print("true" if json.load(sys.stdin).get("denied") is True else "false")')

if docker compose --project-name "$project_name" --file "$compose_file" run --rm --no-deps \
  -e HABITAT_F0_WORKER_UID="$worker_uid" \
  -e HABITAT_F0_BROKER_UID="$broker_uid" \
  -e HABITAT_F0_WORKER_NET_INTERNAL="$worker_internal" \
  -e HABITAT_F0_BROKER_NET_INTERNAL="$broker_internal" \
  -e HABITAT_F0_CONTROL_NET_INTERNAL="$control_internal" \
  -e HABITAT_F0_WORKER_CONTROL_DENIED="$worker_control_denied" \
  -e HABITAT_F0_CONTROL_REACHABLE="$control_reachable" \
  -e HABITAT_F0_WORKER_MARKER_PRESENT="$marker_present" \
  -e HABITAT_F0_WORKER_MARKER_MODE_0400="$marker_mode_0400" \
  -e HABITAT_F0_BROKER_WORKER_MARKER_OPENABLE="$broker_marker_openable" \
  -e HABITAT_F0_BROKER_WORKER_MARKER_OPEN_ERROR_CODE="$broker_marker_error_code" \
  -e HABITAT_F0_WORKER_MCP_CONFIG_EMPTY="$mcp_config_empty" \
  -e HABITAT_F0_WORKER_MCP_CONFIG_REMOTE="$mcp_config_remote" \
  -e HABITAT_F0_WORKER_SESSION_TOKEN_ABSENT="$session_token_absent" \
  -e HABITAT_F0_WORKER_APP_SERVER_CHILD_COUNT="$app_server_child_count" \
  -e HABITAT_F0_WORKER_DOCKER_SOCKET_ABSENT="$worker_docker_socket_absent" \
  -e HABITAT_F0_WORKER_APP_SERVER_ENV_KEYS="$worker_env_keys" \
  -e HABITAT_F0_WORKER_APP_SERVER_HA_TOKEN_NAMES="$worker_ha_tokens" \
  -e HABITAT_F0_WORKER_APP_SERVER_VERSION="$worker_version" \
  -e HABITAT_F0_WORKER_APP_SERVER_RSS_KB="$worker_rss_kb" \
  -e HABITAT_F0_WORKER_APP_SERVER_CPU_MS="$worker_cpu_ms" \
  -e HABITAT_F0_WORKER_PID_PRIVATE="$worker_pid_private" \
  -e HABITAT_F0_WORKER_IPC_PRIVATE="$worker_ipc_private" \
  -e HABITAT_F0_WORKER_READ_ONLY="$worker_readonly" \
  -e HABITAT_F0_WORKER_PRIVILEGED="$worker_privileged" \
  -e HABITAT_F0_WORKER_NO_NEW_PRIVILEGES="$worker_no_new_privileges" \
  -e HABITAT_F0_HOST_PORTS_PUBLISHED="$host_ports" \
  bridge > "$artifact"; then
  bridge_status=0
else
  bridge_status=$?
fi

runtime_status_available=true
if runtime_status=$(docker compose --project-name "$project_name" --file "$compose_file" exec -T worker \
  /usr/bin/python3 /workspace/app_server_ws_isolated_worker_probe.py --role runtime-status); then
  runtime_child_count=$(printf %s "$runtime_status" | python3 -c 'import json,sys; value=json.load(sys.stdin).get("app_server_child_count"); print(value if value is not None else -1)')
  runtime_cpu_ms=$(printf %s "$runtime_status" | python3 -c 'import json,sys; value=json.load(sys.stdin).get("app_server_cpu_ms"); print(value if value is not None else "")')
  runtime_rss_kb=$(printf %s "$runtime_status" | python3 -c 'import json,sys; value=json.load(sys.stdin).get("app_server_rss_kb"); print(value if value is not None else "")')
else
  runtime_status_available=false
  runtime_child_count=-1
  runtime_cpu_ms=
  runtime_rss_kb=
fi
python3 - "$artifact" "$runtime_child_count" "$runtime_cpu_ms" "$runtime_rss_kb" "$runtime_status_available" <<'PY'
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
report = json.loads(path.read_text(encoding="utf-8"))
try:
    child_count = int(sys.argv[2])
except ValueError:
    child_count = -1
def optional_int(value):
    try:
        return int(value)
    except ValueError:
        return None

report["worker_app_server_child_count_after_tool_probe"] = child_count
report["worker_runtime_status_available"] = sys.argv[5] == "true"
report["worker_app_server_cpu_ms_after_tool_probe"] = optional_int(sys.argv[3])
report["worker_app_server_rss_kb_after_tool_probe"] = optional_int(sys.argv[4])
cpu_before = report.get("worker_app_server_cpu_ms_before_tool_probe")
cpu_after = report.get("worker_app_server_cpu_ms_after_tool_probe")
report.setdefault("metrics", {})["app_server_cpu_ms_during_synthetic_tool_probe"] = (
    max(0, cpu_after - cpu_before)
    if isinstance(cpu_before, int) and isinstance(cpu_after, int) else None
)
report.setdefault("checks", {})["no_app_server_mcp_child_process"] = child_count == 0
report.setdefault("checks", {})["worker_runtime_status_collected_after_tool_probe"] = (
    report["worker_runtime_status_available"]
)
if not report["worker_runtime_status_available"]:
    report["functional_result"] = "fail"
    report["failure_type"] = "worker_runtime_status_unavailable"
if report.get("functional_result") == "pass" and child_count != 0:
    report["functional_result"] = "fail"
    report["result"] = "fail"
path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY

docker compose --project-name "$project_name" --file "$compose_file" stop --timeout 10 worker >/dev/null 2>&1 || true
worker_exit_code=$(docker inspect --format '{{.State.ExitCode}}' "$worker_id" 2>/dev/null || true)
if [ -n "$worker_exit_code" ]; then
  if python3 "$probe" --role finalize --report "$artifact" --worker-exit-code "$worker_exit_code"; then
    final_status=0
  else
    final_status=$?
  fi
else
  if python3 "$probe" --role finalize --report "$artifact"; then
    final_status=0
  else
    final_status=$?
  fi
fi

unset HABITAT_F0_WS_TOKEN HABITAT_F0_WS_TOKEN_SHA256 HABITAT_F0_MCP_SESSION_TOKEN
cleanup
leftover_containers=$(docker ps -a --filter "name=$project_name" --format '{{.ID}}' | wc -l | tr -d ' ')
leftover_networks=$(docker network ls --filter "name=$project_name" --format '{{.ID}}' | wc -l | tr -d ' ')
python3 - "$artifact" "$leftover_containers" "$leftover_networks" <<'PY'
import json
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
report = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
containers = int(sys.argv[2])
networks = int(sys.argv[3])
report["cleanup"] = {"leftover_containers": containers, "leftover_networks": networks}
checks = report.setdefault("checks", {})
checks["container_cleanup_verified"] = containers == 0
checks["temporary_networks_removed"] = networks == 0
if report.get("result") == "pass" and (containers != 0 or networks != 0):
    report["result"] = "fail"
    report["failure_type"] = "temporary_resource_cleanup"
path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
if [ "$bridge_status" -ne 0 ] && [ "$final_status" -eq 0 ]; then
  final_status="$bridge_status"
fi
if [ "$leftover_containers" -ne 0 ] || [ "$leftover_networks" -ne 0 ]; then
  final_status=1
fi
exit "$final_status"
