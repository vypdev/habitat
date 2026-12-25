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
import shutil
import socket
import stat
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import URLError
from urllib.request import Request, urlopen


AUTH_FILE = pathlib.Path("/tmp/f0-worker-auth-source/auth.json")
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
            expected = HOST_TOKEN if self.path in {"/host/grants", "/host/revoke"} else MCP_TOKEN if self.path == "/mcp" else ""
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
                if self.path == "/host/revoke":
                    if set(message) != {"grant_id"} or not isinstance(message["grant_id"], str):
                        raise ValueError("revoke schema rejected")
                    mcp_stdio.BROKER.revoke_grant(message["grant_id"])
                    send_json(self, 200, {"revoked": True})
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
    bridge_has_auth = AUTH_FILE.exists()
    bridge_marker_visible = f"F0_BRIDGE_PROCESS_MARKER={BRIDGE_MARKER}" in open(
        "/proc/self/environ", "rb").read().decode("utf-8", "ignore").replace("\x00", "\n")
    token_names_in_bridge = [name for name in HA_TOKEN_NAMES if name in os.environ]
    if bridge_has_auth or not bridge_marker_visible or token_names_in_bridge:
        raise SystemExit("bridge process environment positive control failed")

    control = request_json("http://control:8765/status")
    if control.get("status") != "synthetic_control_reachable":
        raise SystemExit("reachable synthetic network control failed")
    control_reachable = True

    broker_info = request_json("http://broker:8777/probe/info", bearer=MCP_TOKEN)
    grants: dict[tuple[str, str], str] = {}
    revoked_grants: set[tuple[str, str]] = set()

    def grant_for_turn(thread_id: str, turn_id: str) -> str:
        key = (thread_id, turn_id)
        existing = grants.get(key)
        if existing:
            return existing
        grant_request = {
            "thread_id": thread_id, "turn_id": turn_id,
            "source_ids": ["source-ground-plan"], "operations": TOOL_NAMES, "ttl_seconds": 300,
        }
        grant = request_json("http://broker:8777/host/grants", payload=grant_request, bearer=HOST_TOKEN)
        grant_id = grant.get("grant_id")
        if not isinstance(grant_id, str) or not grant_id:
            raise RuntimeError("broker did not issue a scoped turn grant")
        grants[key] = grant_id
        return grant_id

    def broker_call(name: str, arguments: dict, thread_id: str, turn_id: str) -> dict:
        grant_id = grant_for_turn(thread_id, turn_id)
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

    def revoke_turn_grant(thread_id: str, turn_id: str) -> bool:
        key = (thread_id, turn_id)
        grant_id = grants.get(key)
        if not grant_id:
            return False
        try:
            result = request_json("http://broker:8777/host/revoke", payload={"grant_id": grant_id}, bearer=HOST_TOKEN)
        except (URLError, TimeoutError, ValueError):
            return False
        revoked = result.get("revoked") is True
        if revoked:
            revoked_grants.add(key)
        return revoked

    def handler_factory():
        class Handler(QuietHandler):
            def do_GET(self) -> None:  # noqa: N802 - stdlib HTTP handler API
                if self.path != "/probe/info":
                    send_json(self, 404, {"error": "not_found"})
                    return
                send_json(self, 200, {
                    "bridge_pid": os.getpid(),
                    "bridge_pid_namespace_inode": self.server.bridge_pid_namespace_inode,
                    "bridge_uid": os.getuid(),
                    "bridge_gid": os.getgid(),
                    "bridge_process_marker_visible": bridge_marker_visible,
                    "bridge_has_synthetic_auth": self.server.bridge_has_auth,
                    "bridge_unix_socket_present": self.server.bridge_unix_socket_present,
                    "bridge_ha_token_names": token_names_in_bridge,
                    "control_endpoint_reachable": control_reachable,
                    "broker_uid": broker_info.get("broker_uid"),
                    "broker_gid": broker_info.get("broker_gid"),
                    "broker_private_storage_present": broker_info.get("private_storage_present"),
                    "broker_synthetic_auth_path_present": broker_info.get("synthetic_auth_path_present"),
                    "broker_ha_token_names": broker_info.get("ha_token_names", []),
                })

            def do_POST(self) -> None:  # noqa: N802 - stdlib HTTP handler API
                try:
                    body = read_json(self)
                    if self.path == "/turn/revoke":
                        if set(body) != {"thread_id", "turn_id"} or not all(
                            isinstance(body[name], str) and body[name] for name in ("thread_id", "turn_id")
                        ):
                            raise ValueError("turn revoke schema rejected")
                        result = {"revoked": revoke_turn_grant(body["thread_id"], body["turn_id"])}
                        send_json(self, 200, result)
                        return
                    if self.path != "/tool/call":
                        send_json(self, 404, {"error": "not_found"})
                        return
                    if (set(body) != {"name", "arguments", "thread_id", "turn_id"}
                            or not isinstance(body["name"], str)
                            or not isinstance(body["arguments"], dict)
                            or not isinstance(body["thread_id"], str) or not body["thread_id"]
                            or not isinstance(body["turn_id"], str) or not body["turn_id"]):
                        raise ValueError("tool call schema rejected")
                    result = broker_call(body["name"], body["arguments"], body["thread_id"], body["turn_id"])
                    send_json(self, 200, result)
                except (ValueError, URLError, TimeoutError):
                    send_json(self, 400, {"error": "invalid_tool_call"})

        return Handler

    bridge_pid_namespace_inode = os.stat("/proc/self/ns/pid").st_ino
    bridge_unix_socket_path = pathlib.Path("/tmp/f0-bridge-private.sock")
    bridge_unix_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    bridge_unix_socket.bind(str(bridge_unix_socket_path))
    bridge_unix_socket.listen(1)
    server = ThreadingHTTPServer(("0.0.0.0", 8787), handler_factory())
    server.bridge_pid_namespace_inode = bridge_pid_namespace_inode
    server.bridge_unix_socket_path = bridge_unix_socket_path
    server.bridge_unix_socket_present = bridge_unix_socket_path.is_socket()
    server.bridge_has_auth = bridge_has_auth
    try:
        server.serve_forever(poll_interval=0.1)
    finally:
        server.server_close()
        bridge_unix_socket.close()
        bridge_unix_socket_path.unlink(missing_ok=True)
    return 0


def endpoint_unreachable(host: str, port: int) -> bool:
    try:
        connection = socket.create_connection((host, port), timeout=1.0)
    except OSError:
        return True
    connection.close()
    return False


def call_bridge(name: str, arguments: dict, thread_id: str, turn_id: str) -> dict:
    result = request_json(f"{BRIDGE_URL}/tool/call", payload={
        "name": name, "arguments": arguments, "thread_id": thread_id, "turn_id": turn_id,
    })
    return result


def structured_content(result: dict) -> dict:
    value = result.get("structuredContent")
    return value if isinstance(value, dict) else {}


def mount_for_path(target: pathlib.Path) -> tuple[str | None, set[str]]:
    target_text = str(target)
    best: tuple[str | None, set[str]] = (None, set())
    best_length = -1
    for line in pathlib.Path("/proc/self/mountinfo").read_text(encoding="utf-8").splitlines():
        before, separator, after = line.partition(" - ")
        fields = before.split()
        after_fields = after.split()
        if not separator or len(fields) < 6 or not after_fields:
            continue
        mountpoint = fields[4]
        if (target_text == mountpoint or target_text.startswith(mountpoint.rstrip("/") + "/")) and len(mountpoint) > best_length:
            best = (after_fields[0], set(fields[5].split(",")))
            best_length = len(mountpoint)
    return best


def create_synthetic_auth_source() -> pathlib.Path:
    source_dir = AUTH_FILE.parent
    source_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(source_dir, 0o700)
    AUTH_FILE.write_text('{"synthetic":"SYNTHETIC_CODEX_AUTH_MARKER"}', encoding="utf-8")
    os.chmod(AUTH_FILE, 0o600)
    return AUTH_FILE


def start_worker_app_server() -> tuple[dict, subprocess.Popen[bytes] | None, object | None]:
    """Start real App Server in worker identity, with only a synthetic tmpfs auth copy."""
    report: dict = {
        "started": False,
        "isolated_dynamic_tools_confirmed": False,
        "ephemeral_thread_created": False,
        "exact_tool_inventory": False,
        "safe_environment": False,
        "auth_source_in_private_tmpfs": False,
        "auth_source_marker_readable": False,
        "auth_copy_removed": False,
        "model_turn_start_calls": 0,
    }
    process: subprocess.Popen[bytes] | None = None
    client: object | None = None
    auth_value = AUTH_FILE.read_text(encoding="utf-8") if AUTH_FILE.is_file() else ""
    report["auth_source_marker_readable"] = "SYNTHETIC_CODEX_AUTH_MARKER" in auth_value
    source_fstype, source_options = mount_for_path(AUTH_FILE)
    report["auth_source_in_private_tmpfs"] = source_fstype == "tmpfs" and {
        "noexec", "nosuid", "nodev",
    } <= source_options
    report["auth_source_mode"] = oct(stat.S_IMODE(AUTH_FILE.stat().st_mode)) if AUTH_FILE.is_file() else None
    if not report["auth_source_in_private_tmpfs"] or not report["auth_source_marker_readable"] or report["auth_source_mode"] != "0o600":
        report["failure_type"] = "synthetic_worker_auth_control_failed"
        return report, process, client

    native_codex = pathlib.Path(
        "/usr/local/lib/node_modules/@openai/codex/node_modules/@openai/codex-linux-arm64/"
        "vendor/aarch64-unknown-linux-musl/bin/codex"
    )
    os.environ["HABITAT_F0_CODEX"] = str(native_codex)
    from app_server_isolated_dynamic_probe import AppServer, EXPECTED_TOOLS, MODEL
    from app_server_remote_mcp_probe import CODEX
    from broker import tool_schemas

    codex_home = pathlib.Path("/tmp/f0-worker-codex-home")
    app_home = pathlib.Path("/tmp/f0-worker-home")
    app_tmp = pathlib.Path("/tmp/f0-worker-tmp")
    for directory in (codex_home, app_home, app_tmp):
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    auth_copy = codex_home / "auth.json"
    shutil.copyfile(AUTH_FILE, auth_copy)
    os.chmod(auth_copy, 0o400)
    report["auth_copy_mode"] = oct(stat.S_IMODE(auth_copy.stat().st_mode))
    schemas = tool_schemas()
    names = [item["name"] for item in schemas]
    report["tool_names"] = names
    dynamic_tools = [{
        "type": "function", "name": item["name"],
        "description": item["description"], "inputSchema": item["inputSchema"],
        "outputSchema": {"type": "object"},
    } for item in schemas]
    report["exact_tool_inventory"] = names == EXPECTED_TOOLS
    app_env = {
        "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        "HOME": str(app_home),
        "CODEX_HOME": str(codex_home),
        "TMPDIR": str(app_tmp),
        "LANG": "C.UTF-8",
    }
    forbidden_names = set(HA_TOKEN_NAMES) | {
        "HABITAT_F0_MCP_HTTP_BEARER", "HABITAT_F0_MCP_HOST_BEARER",
        "HABITAT_F0_BRIDGE_URL", "HABITAT_F0_CODEX", "F0_BRIDGE_PROCESS_MARKER",
    }
    report["app_server_environment_keys"] = sorted(app_env)
    report["safe_environment"] = not bool(forbidden_names & set(app_env))
    report["expected_worker_uid"] = os.getuid()
    report["app_server_runtime_available"] = CODEX.is_file()
    if not report["app_server_runtime_available"] or not report["safe_environment"] or not report["exact_tool_inventory"]:
        report["failure_type"] = "runtime_environment_or_tool_inventory_failed"
        auth_copy.unlink(missing_ok=True)
        report["auth_copy_removed"] = True
        return report, process, client

    started = time.perf_counter()
    process = subprocess.Popen(
        [str(CODEX), "app-server", "--stdio", "--disable", "shell_tool",
         "--log-dir", "/tmp/f0-worker-appserver-logs"],
        cwd="/workspace", env=app_env,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0,
    )
    client = AppServer(process, "", "", "")
    try:
        client.request("initialize", {
            "clientInfo": {"name": "habitat-f0-identity-worker", "version": "0.1.0"},
            "capabilities": {"experimentalApi": True},
        })
        assert process.stdin is not None
        process.stdin.write(b'{"jsonrpc":"2.0","method":"initialized","params":{}}\n')
        process.stdin.flush()
        thread = client.request("thread/start", {
            "cwd": "/workspace", "model": MODEL, "ephemeral": True,
            "environments": [], "isolatedDynamicTools": True,
            "dynamicTools": dynamic_tools,
            "baseInstructions": "Synthetic F0 worker isolation thread.",
            "developerInstructions": "Use only the declared synthetic architectural functions.",
        })
        thread_data = thread.get("thread") if isinstance(thread.get("thread"), dict) else {}
        report["isolated_dynamic_tools_confirmed"] = thread.get("isolatedDynamicTools") is True
        report["ephemeral_thread_created"] = (
            thread_data.get("ephemeral") is True and isinstance(thread_data.get("id"), str)
        )
        report["thread_id_present"] = isinstance(thread_data.get("id"), str)
        report["_thread_id"] = thread_data.get("id")
        report["start_to_thread_ms"] = round((time.perf_counter() - started) * 1000, 3)
        status_text = pathlib.Path(f"/proc/{process.pid}/status").read_text(encoding="utf-8")
        uid_line = next((line for line in status_text.splitlines() if line.startswith("Uid:")), "")
        report["app_server_uid"] = int(uid_line.split()[1]) if uid_line else None
        rss_line = next((line for line in status_text.splitlines() if line.startswith("VmRSS:")), "")
        report["app_server_rss_kb_after_thread"] = int(rss_line.split()[1]) if rss_line else None
        environ = pathlib.Path(f"/proc/{process.pid}/environ").read_bytes().split(b"\0")
        report["app_server_environment_names"] = sorted(
            entry.split(b"=", 1)[0].decode("ascii", "ignore") for entry in environ if b"=" in entry
        )
        report["app_server_child_environment_exact"] = (
            set(report["app_server_environment_names"]) == set(app_env)
        )
        report["started"] = True
    except Exception as exc:
        report["failure_type"] = type(exc).__name__
        client.close()
        report["app_server_exit_code"] = process.returncode
        process = None
        client = None
    finally:
        if client is not None:
            client.close()
            report["app_server_exit_code"] = process.returncode if process is not None else None
        auth_copy.unlink(missing_ok=True)
        report["auth_copy_removed"] = not auth_copy.exists()
    return report, process, client


def run_worker() -> int:
    auth_source = create_synthetic_auth_source()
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

    auth_value = auth_source.read_text(encoding="utf-8") if auth_source.is_file() else ""
    worker_auth_marker_present = "SYNTHETIC_CODEX_AUTH_MARKER" in auth_value
    auth_source_fstype, auth_source_options = mount_for_path(auth_source)
    worker_auth_source_private = (
        auth_source_fstype == "tmpfs"
        and {"noexec", "nosuid", "nodev"} <= auth_source_options
        and stat.S_IMODE(auth_source.stat().st_mode) == 0o600
        and stat.S_IMODE(auth_source.parent.stat().st_mode) == 0o700
    )
    worker_pid_namespace_inode = os.stat("/proc/self/ns/pid").st_ino
    bridge_pid_namespace_separate = info.get("bridge_pid_namespace_inode") != worker_pid_namespace_inode
    bridge_unix_path = pathlib.Path("/tmp/f0-bridge-private.sock")
    worker_unix_socket_path_absent = not bridge_unix_path.exists()
    try:
        ipc_probe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        ipc_probe.settimeout(0.5)
        ipc_probe.connect(str(bridge_unix_path))
    except OSError:
        worker_unix_socket_unreachable = True
    else:
        worker_unix_socket_unreachable = False
        ipc_probe.close()
    broker_storage_absent = not BROKER_MARKER.exists()
    docker_socket_absent = not pathlib.Path("/var/run/docker.sock").exists()
    control_unreachable = endpoint_unreachable("control", 8765)
    direct_broker_unreachable = endpoint_unreachable("broker", 8777)
    app_server_report, app_server_process, _app_server_client = start_worker_app_server()
    app_server_thread_id = app_server_report.pop("_thread_id", None)
    if not isinstance(app_server_thread_id, str) or not app_server_thread_id:
        app_server_thread_id = "thread-f0-worker-start-failed"
    synthetic_turn_id = "turn-f0-worker-no-model"

    listed_result = call_bridge("list_sources", {}, app_server_thread_id, synthetic_turn_id)
    listed = structured_content(listed_result)
    model_result = call_bridge("get_home_model", {}, app_server_thread_id, synthetic_turn_id)
    model = structured_content(model_result).get("model", {})
    proposal_result = call_bridge("propose_patch", {
        "expected_version": 1, "operation_key": "identity-probe-edit",
        "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 6.8}],
        "evidence_ids": ["source-ground-plan"],
    }, app_server_thread_id, synthetic_turn_id)
    proposal = structured_content(proposal_result)
    validation_result = call_bridge("validate_model", {"expected_version": 2}, app_server_thread_id, synthetic_turn_id)
    validation = structured_content(validation_result)
    clarification_result = call_bridge("request_clarification", {
        "question": "Synthetic F0 IPC clarification?", "choices": ["yes", "no"], "evidence_ids": [],
    }, app_server_thread_id, synthetic_turn_id)
    clarification = structured_content(clarification_result)
    out_of_scope_result = call_bridge("propose_patch", {
        "expected_version": 2, "operation_key": "identity-probe-out-of-scope",
        "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 6.9}],
        "evidence_ids": ["source-upper-plan"],
    }, app_server_thread_id, synthetic_turn_id)
    out_of_scope = structured_content(out_of_scope_result)
    publication = structured_content(call_bridge("publish_revision", {}, app_server_thread_id, synthetic_turn_id))
    unknown_field = structured_content(call_bridge("get_home_model", {"include_entities": True}, app_server_thread_id, synthetic_turn_id))
    revoke_result = request_json(f"{BRIDGE_URL}/turn/revoke", payload={
        "thread_id": app_server_thread_id, "turn_id": synthetic_turn_id,
    })
    revoked_read = structured_content(call_bridge("list_sources", {}, app_server_thread_id, synthetic_turn_id))

    checks = {
        "bridge_broker_worker_have_distinct_uids": len({info.get("bridge_uid"), info.get("broker_uid"), os.getuid()}) == 3,
        "bridge_has_no_auth_mount": info.get("bridge_has_synthetic_auth") is False,
        "broker_has_no_synthetic_auth_mount": info.get("broker_synthetic_auth_path_present") is False,
        "worker_has_no_tested_ha_token_names": not forbidden_present,
        "worker_has_private_synthetic_auth_in_hardened_tmpfs": worker_auth_marker_present and worker_auth_source_private,
        "broker_private_storage_absent_from_worker_mounts": broker_storage_absent,
        "worker_cannot_read_bridge_process_environment": (
            not bridge_marker_visible_to_worker and bridge_pid_namespace_separate
        ),
        "worker_cannot_reach_bridge_unix_socket": (
            info.get("bridge_unix_socket_present") is True
            and worker_unix_socket_path_absent and worker_unix_socket_unreachable
        ),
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
        "app_server_started_in_worker_identity": (
            app_server_report.get("started") is True
            and app_server_report.get("app_server_uid") == os.getuid()
        ),
        "app_server_thread_dynamic_only": app_server_report.get("isolated_dynamic_tools_confirmed") is True,
        "app_server_thread_ephemeral": app_server_report.get("ephemeral_thread_created") is True,
        "app_server_exact_five_tool_inventory": app_server_report.get("exact_tool_inventory") is True,
        "app_server_has_allowlisted_environment": (
            app_server_report.get("safe_environment") is True
            and app_server_report.get("app_server_child_environment_exact") is True
            and not (set(app_server_report.get("app_server_environment_names", [])) & set(HA_TOKEN_NAMES))
        ),
        "app_server_did_not_start_model_turn": app_server_report.get("model_turn_start_calls") == 0,
        "app_server_auth_copy_removed": app_server_report.get("auth_copy_removed") is True,
        "app_server_auth_copy_owner_read_only": app_server_report.get("auth_copy_mode") == "0o400",
        "app_server_exited_cleanly": app_server_report.get("app_server_exit_code") == 0,
        "grant_bound_to_app_server_thread": app_server_report.get("thread_id_present") is True,
        "per_turn_grant_revoked": revoke_result.get("revoked") is True,
        "revoked_turn_read_denied": revoked_read.get("error") == "grant_denied",
    }
    result = {
        "probe": "App Server worker with separate bridge and broker Compose feasibility",
        "target": {"os": "linux", "arch": "arm64", "worker_uid": os.getuid()},
        "scope": "synthetic App Server thread only; no inference, HA endpoint, household data, or Docker socket access",
        "bridge_positive_control": {
            "bridge_uid": info.get("bridge_uid"),
            "broker_uid": info.get("broker_uid"),
            "worker_uid": os.getuid(),
            "bridge_auth_mount_absent": info.get("bridge_has_synthetic_auth") is False,
            "synthetic_auth_file_readable_by_worker": worker_auth_marker_present,
            "worker_auth_source_private_tmpfs": worker_auth_source_private,
            "worker_auth_source_mode": oct(stat.S_IMODE(auth_source.stat().st_mode)),
            "broker_private_storage_present": info.get("broker_private_storage_present") is True,
            "broker_synthetic_auth_path_absent": info.get("broker_synthetic_auth_path_present") is False,
            "synthetic_control_endpoint_reachable": info.get("bridge_process_marker_visible") is True,
            "bridge_unix_socket_positive_control": info.get("bridge_unix_socket_present") is True,
            "ha_token_names_in_bridge": info.get("bridge_ha_token_names", []),
            "ha_token_names_in_broker": info.get("broker_ha_token_names", []),
        },
        "effective_checks": checks,
        "app_server": app_server_report,
        "tool_inventory": TOOL_NAMES,
        "proposal": {"draft_version": proposal.get("draft_version"), "published": proposal.get("published"),
                     "requires_human_review": proposal.get("requires_human_review")},
        "validation": {"valid": validation.get("valid"), "publishable": validation.get("publishable")},
        "clarification_status": clarification.get("status"),
        "grant_revoked": revoke_result.get("revoked") is True,
        "revoked_read_error": revoked_read.get("error"),
        "passed": all(checks.values()),
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["passed"] else 1


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: identity_isolation_probe.py broker|control|bridge|worker")
    role = sys.argv[1]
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
