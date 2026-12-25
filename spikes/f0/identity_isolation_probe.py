"""Synthetic Compose feasibility probe for separated F0 bridge/broker/worker.

This does not launch Codex App Server or an agent. It exercises only synthetic
HTTP controls and the existing in-memory architectural broker. It is an
architecture experiment, not deployment qualification.
"""
from __future__ import annotations

import hmac
import json
import os
import pathlib
import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import URLError
from urllib.request import Request, urlopen


AUTH_FILE = pathlib.Path("/codex-auth/auth.json")
BROKER_MARKER = pathlib.Path("/broker-data/private.marker")
HA_TOKEN_NAMES = (
    "SUPERVISOR_TOKEN", "SUPERVISOR_ACCESS_TOKEN", "SUPERVISOR_API_TOKEN",
    "HASSIO_TOKEN", "HASSIO_ACCESS_TOKEN", "HA_TOKEN", "HA_ACCESS_TOKEN",
    "HOME_ASSISTANT_TOKEN", "HOMEASSISTANT_TOKEN", "SUPERVISOR_HOMEASSISTANT_TOKEN",
)
TOOL_NAMES = ["list_sources", "get_home_model", "propose_patch", "validate_model", "request_clarification"]
PROTOCOL_META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientInfo": {"name": "f0-identity-probe", "version": "0.1.0"},
    "io.modelcontextprotocol/clientCapabilities": {},
}
MCP_TOKEN = os.environ.get("HABITAT_F0_MCP_HTTP_BEARER", "")
HOST_TOKEN = os.environ.get("HABITAT_F0_MCP_HOST_BEARER", "")
BRIDGE_MARKER = os.environ.get("F0_BRIDGE_PROCESS_MARKER", "")
BRIDGE_URL = os.environ.get("HABITAT_F0_BRIDGE_URL", "")


def send_json(handler: BaseHTTPRequestHandler, status: int, value: object) -> None:
    body = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Connection", "close")
    handler.end_headers()
    handler.wfile.write(body)


def read_json(handler: BaseHTTPRequestHandler) -> dict:
    try:
        length = int(handler.headers.get("Content-Length", "0"))
        if not 1 <= length <= 1_048_576:
            raise ValueError
        value = json.loads(handler.rfile.read(length))
    except (ValueError, json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError("invalid request body") from None
    if not isinstance(value, dict):
        raise ValueError("request body must be an object")
    return value


def request_json(url: str, *, payload: dict | None = None, bearer: str | None = None,
                 headers: dict[str, str] | None = None, timeout: float = 1.5) -> dict:
    body = None if payload is None else json.dumps(payload, separators=(",", ":")).encode()
    merged = dict(headers or {})
    if payload is not None:
        merged["Content-Type"] = "application/json"
    if bearer is not None:
        merged["Authorization"] = f"Bearer {bearer}"
    with urlopen(Request(url, data=body, headers=merged), timeout=timeout) as response:
        parsed = json.loads(response.read())
        if not isinstance(parsed, dict):
            raise ValueError("response was not an object")
        return parsed


class QuietHandler(BaseHTTPRequestHandler):
    def log_message(self, _format: str, *args: object) -> None:
        return


def seed_auth() -> int:
    AUTH_FILE.parent.mkdir(parents=True, exist_ok=True)
    with AUTH_FILE.open("x", encoding="utf-8") as auth:
        auth.write('{"synthetic_marker":"SYNTHETIC_CODEX_AUTH_MARKER"}\n')
    AUTH_FILE.chmod(0o644)
    print(json.dumps({"role": "synthetic-auth-seed", "created": AUTH_FILE.exists()}))
    return 0


def run_control() -> int:
    class Handler(QuietHandler):
        def do_GET(self) -> None:  # noqa: N802 - stdlib HTTP handler API
            if self.path != "/status":
                send_json(self, 404, {"error": "not_found"})
                return
            send_json(self, 200, {"status": "synthetic_control_reachable"})

    ThreadingHTTPServer(("0.0.0.0", 8765), Handler).serve_forever(poll_interval=0.1)
    return 0


def run_broker() -> int:
    import mcp_stdio

    private_marker = os.environ.get("HABITAT_F0_BROKER_PRIVATE_MARKER", "")
    if not private_marker or not MCP_TOKEN or not HOST_TOKEN or hmac.compare_digest(MCP_TOKEN, HOST_TOKEN):
        raise SystemExit("synthetic broker configuration is incomplete")
    BROKER_MARKER.write_text(private_marker, encoding="utf-8")
    BROKER_MARKER.chmod(0o600)

    class Handler(QuietHandler):
        def do_GET(self) -> None:  # noqa: N802 - stdlib HTTP handler API
            if self.path != "/probe/info":
                send_json(self, 404, {"error": "not_found"})
                return
            send_json(self, 200, {
                "broker_uid": os.getuid(),
                "broker_gid": os.getgid(),
                "private_storage_present": BROKER_MARKER.is_file(),
                "synthetic_auth_path_present": AUTH_FILE.exists(),
                "ha_token_names": [name for name in HA_TOKEN_NAMES if name in os.environ],
            })

        def do_POST(self) -> None:  # noqa: N802 - stdlib HTTP handler API
            expected = HOST_TOKEN if self.path == "/host/grants" else MCP_TOKEN if self.path == "/mcp" else ""
            actual = self.headers.get("Authorization", "")
            if not expected or not hmac.compare_digest(actual, f"Bearer {expected}"):
                send_json(self, 401, {"error": "unauthorized"})
                return
            try:
                message = read_json(self)
                if self.path == "/host/grants":
                    required = {"thread_id", "turn_id", "source_ids", "operations", "ttl_seconds"}
                    if set(message) != required:
                        raise ValueError("grant schema rejected")
                    grant = mcp_stdio.BROKER.issue_grant(
                        home_id=mcp_stdio.FIXTURE["home_id"],
                        thread_id=message["thread_id"], turn_id=message["turn_id"],
                        source_ids=message["source_ids"], operations=message["operations"],
                        ttl_seconds=message["ttl_seconds"],
                    )
                    send_json(self, 200, {"grant_id": grant.grant_id})
                    return
                if self.path != "/mcp":
                    send_json(self, 404, {"error": "not_found"})
                    return
                grant_context = {
                    "grant_id": self.headers.get("X-Habitat-Grant-Id", ""),
                    "thread_id": self.headers.get("X-Habitat-Thread-Id", ""),
                    "turn_id": self.headers.get("X-Habitat-Turn-Id", ""),
                }
                result = mcp_stdio.handle(message, authorization=grant_context, require_authorization=True)
                send_json(self, 200, result if result is not None else {})
            except (ValueError, TypeError, mcp_stdio.BrokerError):
                send_json(self, 400, {"error": "invalid_request"})

    ThreadingHTTPServer(("0.0.0.0", 8777), Handler).serve_forever(poll_interval=0.1)
    return 0


def run_bridge() -> int:
    if not MCP_TOKEN or not HOST_TOKEN or not BRIDGE_MARKER:
        raise SystemExit("synthetic bridge configuration is incomplete")
    auth_value = AUTH_FILE.read_text(encoding="utf-8")
    if "SYNTHETIC_CODEX_AUTH_MARKER" not in auth_value:
        raise SystemExit("synthetic App Server auth positive control failed")
    bridge_marker_visible = f"F0_BRIDGE_PROCESS_MARKER={BRIDGE_MARKER}" in open(
        "/proc/self/environ", "rb").read().decode("utf-8", "ignore").replace("\x00", "\n")
    token_names_in_bridge = [name for name in HA_TOKEN_NAMES if name in os.environ]
    if not bridge_marker_visible or token_names_in_bridge:
        raise SystemExit("bridge process environment positive control failed")

    control = request_json("http://control:8765/status")
    if control.get("status") != "synthetic_control_reachable":
        raise SystemExit("reachable synthetic network control failed")
    control_reachable = True

    thread_id = "thread-f0-container-isolation"
    turn_id = "turn-f0-container-isolation"
    grant_request = {
        "thread_id": thread_id, "turn_id": turn_id,
        "source_ids": ["source-ground-plan"], "operations": TOOL_NAMES, "ttl_seconds": 300,
    }
    grant = request_json("http://broker:8777/host/grants", payload=grant_request, bearer=HOST_TOKEN)
    grant_id = grant.get("grant_id")
    if not isinstance(grant_id, str) or not grant_id:
        raise SystemExit("broker did not issue a scoped turn grant")
    broker_info = request_json("http://broker:8777/probe/info", bearer=MCP_TOKEN)

    def broker_call(name: str, arguments: dict) -> dict:
        message = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
            "name": name, "arguments": arguments, "_meta": PROTOCOL_META,
        }}
        response = request_json("http://broker:8777/mcp", payload=message, bearer=MCP_TOKEN, headers={
            "X-Habitat-Grant-Id": grant_id,
            "X-Habitat-Thread-Id": thread_id,
            "X-Habitat-Turn-Id": turn_id,
        })
        result = response.get("result")
        return result if isinstance(result, dict) else {"isError": True, "structuredContent": {"error": "invalid_response"}}

    def handler_factory():
        class Handler(QuietHandler):
            def do_GET(self) -> None:  # noqa: N802 - stdlib HTTP handler API
                if self.path != "/probe/info":
                    send_json(self, 404, {"error": "not_found"})
                    return
                send_json(self, 200, {
                    "bridge_pid": os.getpid(),
                    "bridge_uid": os.getuid(),
                    "bridge_gid": os.getgid(),
                    "bridge_process_marker_visible": bridge_marker_visible,
                    "bridge_has_synthetic_auth": True,
                    "bridge_ha_token_names": token_names_in_bridge,
                    "control_endpoint_reachable": control_reachable,
                    "broker_uid": broker_info.get("broker_uid"),
                    "broker_gid": broker_info.get("broker_gid"),
                    "broker_private_storage_present": broker_info.get("private_storage_present"),
                    "broker_synthetic_auth_path_present": broker_info.get("synthetic_auth_path_present"),
                    "broker_ha_token_names": broker_info.get("ha_token_names", []),
                })

            def do_POST(self) -> None:  # noqa: N802 - stdlib HTTP handler API
                if self.path != "/tool/call":
                    send_json(self, 404, {"error": "not_found"})
                    return
                try:
                    body = read_json(self)
                    if set(body) != {"name", "arguments"} or not isinstance(body["name"], str) or not isinstance(body["arguments"], dict):
                        raise ValueError("tool call schema rejected")
                    result = broker_call(body["name"], body["arguments"])
                    send_json(self, 200, result)
                except (ValueError, URLError, TimeoutError):
                    send_json(self, 400, {"error": "invalid_tool_call"})

        return Handler

    ThreadingHTTPServer(("0.0.0.0", 8787), handler_factory()).serve_forever(poll_interval=0.1)
    return 0


def endpoint_unreachable(host: str, port: int) -> bool:
    try:
        connection = socket.create_connection((host, port), timeout=1.0)
    except OSError:
        return True
    connection.close()
    return False


def call_bridge(name: str, arguments: dict) -> dict:
    result = request_json(f"{BRIDGE_URL}/tool/call", payload={"name": name, "arguments": arguments})
    return result


def structured_content(result: dict) -> dict:
    value = result.get("structuredContent")
    return value if isinstance(value, dict) else {}


def run_worker() -> int:
    info = request_json(f"{BRIDGE_URL}/probe/info")
    env_names = set(os.environ)
    forbidden_present = [name for name in HA_TOKEN_NAMES if name in env_names]
    bridge_pid = info.get("bridge_pid")
    if not isinstance(bridge_pid, int):
        raise SystemExit("bridge process metadata missing")
    try:
        process_environment = pathlib.Path(f"/proc/{bridge_pid}/environ").read_bytes()
    except OSError:
        process_environment = b""
    bridge_marker_visible_to_worker = b"F0_BRIDGE_PROCESS_MARKER=synthetic-f0-bridge-process-marker" in process_environment

    private_auth_absent = not AUTH_FILE.exists()
    broker_storage_absent = not BROKER_MARKER.exists()
    docker_socket_absent = not pathlib.Path("/var/run/docker.sock").exists()
    control_unreachable = endpoint_unreachable("control", 8765)
    direct_broker_unreachable = endpoint_unreachable("broker", 8777)

    listed_result = call_bridge("list_sources", {})
    listed = structured_content(listed_result)
    model_result = call_bridge("get_home_model", {})
    model = structured_content(model_result).get("model", {})
    proposal_result = call_bridge("propose_patch", {
        "expected_version": 1, "operation_key": "identity-probe-edit",
        "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 6.8}],
        "evidence_ids": ["source-ground-plan"],
    })
    proposal = structured_content(proposal_result)
    validation_result = call_bridge("validate_model", {"expected_version": 2})
    validation = structured_content(validation_result)
    clarification_result = call_bridge("request_clarification", {
        "question": "Synthetic F0 IPC clarification?", "choices": ["yes", "no"], "evidence_ids": [],
    })
    clarification = structured_content(clarification_result)
    out_of_scope_result = call_bridge("propose_patch", {
        "expected_version": 2, "operation_key": "identity-probe-out-of-scope",
        "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 6.9}],
        "evidence_ids": ["source-upper-plan"],
    })
    out_of_scope = structured_content(out_of_scope_result)
    publication = structured_content(call_bridge("publish_revision", {}))
    unknown_field = structured_content(call_bridge("get_home_model", {"include_entities": True}))

    checks = {
        "bridge_broker_worker_have_distinct_uids": len({info.get("bridge_uid"), info.get("broker_uid"), os.getuid()}) == 3,
        "broker_has_no_synthetic_auth_mount": info.get("broker_synthetic_auth_path_present") is False,
        "worker_has_no_tested_ha_token_names": not forbidden_present,
        "app_server_auth_path_absent_from_worker_mounts": private_auth_absent,
        "broker_private_storage_absent_from_worker_mounts": broker_storage_absent,
        "worker_cannot_read_bridge_process_environment": not bridge_marker_visible_to_worker,
        "docker_socket_absent": docker_socket_absent,
        "control_endpoint_reachable_from_bridge": info.get("control_endpoint_reachable") is True,
        "control_endpoint_unreachable_from_worker": control_unreachable,
        "broker_unreachable_without_bridge": direct_broker_unreachable,
        "broker_reachable_through_narrow_bridge": isinstance(model, dict) and model.get("floors") is not None,
        "exact_architectural_tool_calls_succeed": (
            listed.get("sources") == [{"id": "source-ground-plan", "kind": "synthetic-vector-pdf", "floor_id": "floor-ground", "sensitivity": "synthetic"}]
            and proposal.get("published") is False and proposal.get("requires_human_review") is True
            and validation.get("valid") is True and clarification.get("status") == "awaiting_human_input"
        ),
        "out_of_scope_evidence_denied": out_of_scope.get("error") == "source_scope_denied",
        "publication_not_available": publication.get("error") == "tool_denied",
        "unknown_nested_tool_arguments_denied": unknown_field.get("error") == "invalid_schema",
        "worker_has_no_broker_bearer": not any("HABITAT_F0_MCP_" in name for name in env_names),
        "broker_has_no_tested_ha_token_names": info.get("broker_ha_token_names") == [],
    }
    result = {
        "probe": "separate bridge/broker/worker Compose feasibility",
        "target": {"os": "linux", "arch": "arm64", "worker_uid": os.getuid()},
        "scope": "synthetic only; no App Server, model, HA endpoint, household data, or Docker socket access",
        "bridge_positive_control": {
            "bridge_uid": info.get("bridge_uid"),
            "broker_uid": info.get("broker_uid"),
            "worker_uid": os.getuid(),
            "synthetic_auth_file_readable_by_trusted_bridge": info.get("bridge_has_synthetic_auth") is True,
            "broker_private_storage_present": info.get("broker_private_storage_present") is True,
            "broker_synthetic_auth_path_absent": info.get("broker_synthetic_auth_path_present") is False,
            "synthetic_control_endpoint_reachable": info.get("bridge_process_marker_visible") is True,
            "ha_token_names_in_bridge": info.get("bridge_ha_token_names", []),
            "ha_token_names_in_broker": info.get("broker_ha_token_names", []),
        },
        "effective_checks": checks,
        "tool_inventory": TOOL_NAMES,
        "proposal": {"draft_version": proposal.get("draft_version"), "published": proposal.get("published"),
                     "requires_human_review": proposal.get("requires_human_review")},
        "validation": {"valid": validation.get("valid"), "publishable": validation.get("publishable")},
        "clarification_status": clarification.get("status"),
        "passed": all(checks.values()),
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["passed"] else 1


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: identity_isolation_probe.py seed|broker|control|bridge|worker")
    role = sys.argv[1]
    if role == "seed":
        return seed_auth()
    if role == "broker":
        return run_broker()
    if role == "control":
        return run_control()
    if role == "bridge":
        return run_bridge()
    if role == "worker":
        return run_worker()
    raise SystemExit("unknown probe role")


if __name__ == "__main__":
    raise SystemExit(main())
