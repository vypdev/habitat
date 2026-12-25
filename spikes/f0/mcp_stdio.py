"""Private stdio MCP adapter for a single synthetic F0 grant."""
from __future__ import annotations

import json
import os
import pathlib
import sys

from broker import BrokerError, Grant, ScopedBroker, tool_schemas


ROOT = pathlib.Path(__file__).parent
PROTOCOL = "2026-07-28"
FIXTURE = json.loads((ROOT / "fixture.json").read_text())
BROKER = ScopedBroker(FIXTURE)
configured_sources = os.environ.get("HABITAT_F0_MCP_SOURCE_IDS", "").split(",")
grant_sources = [source for source in configured_sources if source] or [
    source["id"] for source in FIXTURE["sources"]
]
GRANT = BROKER.issue_grant(
    home_id=FIXTURE["home_id"], thread_id="thread-mcp-synthetic", turn_id="turn-mcp-synthetic",
    source_ids=grant_sources, operations=list(ScopedBroker.TOOL_NAMES), ttl_seconds=300,
)
SERVER_INFO = {"name": "habitat-f0-synthetic-broker", "version": "0.1.0"}
legacy_version: str | None = None


def server_meta() -> dict:
    return {"io.modelcontextprotocol/serverInfo": SERVER_INFO}


def response(request_id, result):
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def rpc_error(request_id, code: int, message: str, data=None):
    error = {"code": code, "message": message}
    if data is not None:
        error["data"] = data
    return {"jsonrpc": "2.0", "id": request_id, "error": error}


def require_modern_meta(params: dict) -> str | None:
    global legacy_version
    if legacy_version is not None:
        return None
    meta = params.get("_meta")
    if not isinstance(meta, dict):
        return "modern MCP request requires _meta"
    if meta.get("io.modelcontextprotocol/protocolVersion") != PROTOCOL:
        return "unsupported protocol version"
    if not isinstance(meta.get("io.modelcontextprotocol/clientInfo"), dict):
        return "modern MCP request requires clientInfo"
    if not isinstance(meta.get("io.modelcontextprotocol/clientCapabilities"), dict):
        return "modern MCP request requires clientCapabilities"
    return None


def requested_version(params: dict) -> str | None:
    meta = params.get("_meta")
    return meta.get("io.modelcontextprotocol/protocolVersion") if isinstance(meta, dict) else None


def handle(message: dict, authorization: dict | None = None, *, require_authorization: bool = False,
           broker: ScopedBroker | None = None, default_grant: Grant | None = None):
    global legacy_version
    active_broker = broker or BROKER
    fallback_grant = default_grant or GRANT
    if not isinstance(message, dict) or not isinstance(message.get("method"), str):
        return rpc_error(message.get("id") if isinstance(message, dict) else None, -32600, "invalid request")
    method = message["method"]
    request_id = message.get("id")
    params = message.get("params") or {}
    if not isinstance(params, dict):
        return rpc_error(request_id, -32602, "params must be an object")
    if method == "notifications/initialized" or method.startswith("notifications/"):
        return None
    if method == "initialize":
        requested = params.get("protocolVersion")
        if requested not in {"2025-11-25", "2025-06-18", "2025-03-26"}:
            return rpc_error(request_id, -32602, "unsupported legacy protocol version")
        legacy_version = requested
        return response(request_id, {"protocolVersion": requested, "capabilities": {"tools": {"listChanged": False}}, "serverInfo": SERVER_INFO})
    if method == "server/discover":
        error = require_modern_meta(params)
        if error:
            return rpc_error(request_id, -32602 if error != "unsupported protocol version" else -32022, error,
                             {"supported": [PROTOCOL], "requested": requested_version(params)})
        return response(request_id, {"resultType": "complete", "supportedVersions": [PROTOCOL],
            "capabilities": {"tools": {"listChanged": False}}, "instructions": "Synthetic architectural modeling tools only.",
            "ttlMs": 0, "cacheScope": "private", "_meta": server_meta()})
    if method in {"tools/list", "tools/call"}:
        error = require_modern_meta(params)
        if error:
            return rpc_error(request_id, -32602 if error != "unsupported protocol version" else -32022, error,
                             {"supported": [PROTOCOL], "requested": requested_version(params)})
    if method == "tools/list":
        return response(request_id, {"resultType": "complete", "tools": tool_schemas(),
                                     "ttlMs": 0, "cacheScope": "private", "_meta": server_meta()})
    if method == "tools/call":
        if set(params) - {"name", "arguments", "_meta"} or not isinstance(params.get("name"), str):
            return rpc_error(request_id, -32602, "invalid tools/call params")
        if require_authorization and authorization is None:
            denied = {"error": "grant_context_required", "message": "a scoped turn grant is required"}
            return response(request_id, {"resultType": "complete",
                "content": [{"type": "text", "text": json.dumps(denied)}],
                "structuredContent": denied, "isError": True, "_meta": server_meta()})
        if authorization is None:
            authorization = {
                "grant_id": fallback_grant.grant_id,
                "thread_id": fallback_grant.thread_id,
                "turn_id": fallback_grant.turn_id,
            }
        if (not isinstance(authorization, dict)
                or set(authorization) != {"grant_id", "thread_id", "turn_id"}
                or any(not isinstance(authorization[key], str) or not authorization[key]
                       for key in authorization)):
            return rpc_error(request_id, -32602, "invalid broker authorization context")
        try:
            result = active_broker.call(params["name"], params.get("arguments", {}),
                                        grant_id=authorization["grant_id"],
                                        thread_id=authorization["thread_id"], turn_id=authorization["turn_id"])
        except BrokerError as exc:
            result = {"error": exc.code, "message": str(exc)}
            return response(request_id, {"resultType": "complete", "content": [{"type": "text", "text": json.dumps(result)}],
                            "structuredContent": result, "isError": True, "_meta": server_meta()})
        return response(request_id, {"resultType": "complete", "content": [{"type": "text", "text": json.dumps(result, sort_keys=True)}],
                        "structuredContent": result, "isError": False, "_meta": server_meta()})
    return rpc_error(request_id, -32601, "method not found")


def main():
    for line in sys.stdin:
        try:
            request = json.loads(line)
            result = handle(request)
            if result is not None:
                sys.stdout.write(json.dumps(result, separators=(",", ":")) + "\n")
                sys.stdout.flush()
        except Exception:
            # Never write exception traces, grant state, or environment contents to protocol output.
            sys.stdout.write(json.dumps(rpc_error(None, -32603, "internal error")) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
