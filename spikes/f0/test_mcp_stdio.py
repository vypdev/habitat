import json
import os
import pathlib
import subprocess
import sys
import unittest

from broker import ScopedBroker
from mcp_stdio import PROTOCOL, handle, legacy_version
import mcp_stdio


META = {"_meta": {"io.modelcontextprotocol/protocolVersion": PROTOCOL,
                   "io.modelcontextprotocol/clientInfo": {"name": "f0-test", "version": "0.1"},
                   "io.modelcontextprotocol/clientCapabilities": {}}}


class McpStdioTests(unittest.TestCase):
    def setUp(self):
        mcp_stdio.legacy_version = None

    def test_modern_discovery_and_tool_list(self):
        found = handle({"jsonrpc": "2.0", "id": 1, "method": "server/discover", "params": META})
        self.assertEqual(found["result"]["supportedVersions"], [PROTOCOL])
        listed = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": META})
        self.assertEqual([x["name"] for x in listed["result"]["tools"]],
                         ["list_sources", "get_home_model", "propose_patch", "validate_model", "request_clarification"])

    def test_wrong_version_and_missing_metadata_fail_closed(self):
        wrong = {"_meta": {**META["_meta"], "io.modelcontextprotocol/protocolVersion": "1900-01-01"}}
        self.assertEqual(handle({"id": 1, "method": "tools/list", "params": wrong})["error"]["code"], -32022)
        self.assertEqual(handle({"id": 2, "method": "tools/list", "params": {}})["error"]["code"], -32602)

    def test_tool_call_returns_structured_draft_proposal(self):
        args = {"expected_version": 1, "operation_key": "mcp-edit-1",
                "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 7.1}],
                "evidence_ids": ["source-ground-plan"]}
        result = handle({"id": 3, "method": "tools/call", "params": {**META, "name": "propose_patch", "arguments": args}})
        value = result["result"]["structuredContent"]
        self.assertTrue(value["requires_human_review"])
        self.assertFalse(value["published"])

    def test_tool_call_returns_typed_clarification(self):
        result = handle({"id": 4, "method": "tools/call", "params": {**META, "name": "request_clarification",
            "arguments": {"question": "Confirm stair width?", "choices": ["0.9 m", "1.0 m"], "evidence_ids": []}}})
        self.assertEqual(result["result"]["structuredContent"]["status"], "awaiting_human_input")

    def test_mcp_wire_projection_omits_top_level_home_assistant_data(self):
        fixture = json.loads((pathlib.Path(__file__).parent / "fixture.json").read_text())
        fixture.update({
            "homeassistant": {"token": "SYNTHETIC_HA_TOKEN_MARKER"},
            "entities": [{"entity_id": "light.synthetic", "state": "on"}],
            "credentials": {"password": "SYNTHETIC_PASSWORD_MARKER"},
        })
        broker = ScopedBroker(fixture)
        grant = broker.issue_grant(home_id=fixture["home_id"], thread_id="thread-wire",
            turn_id="turn-wire", source_ids=["source-ground-plan"],
            operations=list(ScopedBroker.TOOL_NAMES), ttl_seconds=60)
        result = handle({"id": 21, "method": "tools/call", "params": {
            **META, "name": "get_home_model", "arguments": {}}},
            broker=broker, default_grant=grant)

        wire = json.dumps(result, sort_keys=True)
        self.assertFalse(result["result"]["isError"])
        for marker in ("SYNTHETIC_HA_TOKEN_MARKER", "SYNTHETIC_PASSWORD_MARKER",
                       "homeassistant", "entities", "credentials", "entity_id"):
            self.assertNotIn(marker, wire)

    def test_mcp_wire_error_for_nested_credentials_is_sanitized(self):
        fixture = json.loads((pathlib.Path(__file__).parent / "fixture.json").read_text())
        fixture["rooms"][0]["credentials"] = {"password": "SYNTHETIC_NESTED_PASSWORD_MARKER"}
        broker = ScopedBroker(fixture)
        grant = broker.issue_grant(home_id=fixture["home_id"], thread_id="thread-wire",
            turn_id="turn-wire", source_ids=["source-ground-plan"],
            operations=list(ScopedBroker.TOOL_NAMES), ttl_seconds=60)
        result = handle({"id": 22, "method": "tools/call", "params": {
            **META, "name": "get_home_model", "arguments": {}}},
            broker=broker, default_grant=grant)

        wire = json.dumps(result, sort_keys=True)
        self.assertTrue(result["result"]["isError"])
        self.assertEqual(result["result"]["structuredContent"]["error"], "invalid_dto")
        self.assertNotIn("SYNTHETIC_NESTED_PASSWORD_MARKER", wire)
        self.assertNotIn("credentials", wire)

    def test_scoped_mcp_call_without_authorization_fails_closed(self):
        fixture = json.loads((pathlib.Path(__file__).parent / "fixture.json").read_text())
        broker = ScopedBroker(fixture)
        grant = broker.issue_grant(home_id=fixture["home_id"], thread_id="thread-wire",
            turn_id="turn-wire", source_ids=["source-ground-plan"],
            operations=list(ScopedBroker.TOOL_NAMES), ttl_seconds=60)
        result = handle({"id": 23, "method": "tools/call", "params": {
            **META, "name": "list_sources", "arguments": {}}},
            broker=broker, default_grant=grant, require_authorization=True)
        self.assertTrue(result["result"]["isError"])
        self.assertEqual(result["result"]["structuredContent"]["error"], "grant_context_required")

    def test_malformed_mcp_authorization_is_rejected_without_echo(self):
        fixture = json.loads((pathlib.Path(__file__).parent / "fixture.json").read_text())
        broker = ScopedBroker(fixture)
        grant = broker.issue_grant(home_id=fixture["home_id"], thread_id="thread-wire",
            turn_id="turn-wire", source_ids=["source-ground-plan"],
            operations=list(ScopedBroker.TOOL_NAMES), ttl_seconds=60)
        result = handle({"id": 24, "method": "tools/call", "params": {
            **META, "name": "list_sources", "arguments": {}}},
            authorization={"grant_id": grant.grant_id, "thread_id": "thread-wire",
                "turn_id": "turn-wire", "secret": "SYNTHETIC_AUTH_CONTEXT_MARKER"},
            broker=broker, default_grant=grant, require_authorization=True)
        wire = json.dumps(result, sort_keys=True)
        self.assertEqual(result["error"]["code"], -32602)
        self.assertNotIn("SYNTHETIC_AUTH_CONTEXT_MARKER", wire)

    def test_malformed_proposal_returns_typed_wire_error(self):
        fixture = json.loads((pathlib.Path(__file__).parent / "fixture.json").read_text())
        broker = ScopedBroker(fixture)
        grant = broker.issue_grant(home_id=fixture["home_id"], thread_id="thread-wire",
            turn_id="turn-wire", source_ids=["source-ground-plan"],
            operations=list(ScopedBroker.TOOL_NAMES), ttl_seconds=60)
        result = handle({"id": 25, "method": "tools/call", "params": {
            **META, "name": "propose_patch", "arguments": {
                "expected_version": True, "operation_key": "bad-version",
                "operations": [], "evidence_ids": []}}},
            broker=broker, default_grant=grant)
        self.assertTrue(result["result"]["isError"])
        self.assertEqual(result["result"]["structuredContent"]["error"], "invalid_schema")

    def test_out_of_grant_evidence_is_denied_without_echoing_source_content(self):
        fixture = json.loads((pathlib.Path(__file__).parent / "fixture.json").read_text())
        broker = ScopedBroker(fixture)
        grant = broker.issue_grant(home_id=fixture["home_id"], thread_id="thread-wire",
            turn_id="turn-wire", source_ids=["source-ground-plan"],
            operations=list(ScopedBroker.TOOL_NAMES), ttl_seconds=60)
        result = handle({"id": 26, "method": "tools/call", "params": {
            **META, "name": "propose_patch", "arguments": {
                "expected_version": 1, "operation_key": "out-of-grant",
                "operations": [{"type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 7.1}],
                "evidence_ids": ["source-upper-plan"]}}},
            broker=broker, default_grant=grant)
        wire = json.dumps(result, sort_keys=True)
        self.assertTrue(result["result"]["isError"])
        self.assertEqual(result["result"]["structuredContent"]["error"], "source_scope_denied")
        self.assertNotIn("source-upper-plan", wire)

    def test_legacy_handshake_is_supported_for_clients_that_need_it(self):
        r = handle({"id": 10, "method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                "clientInfo": {"name": "legacy-client", "version": "0.1"}}})
        self.assertEqual(r["result"]["protocolVersion"], "2025-11-25")
        self.assertIsNone(handle({"method": "notifications/initialized", "params": {}}))
        listed = handle({"id": 11, "method": "tools/list", "params": {}})
        self.assertEqual(len(listed["result"]["tools"]), 5)

    def test_actual_stdio_round_trip(self):
        root = pathlib.Path(__file__).parent
        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "server/discover", "params": META},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": META},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {**META, "name": "list_sources", "arguments": {}}},
        ]
        env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "PYTHONDONTWRITEBYTECODE": "1"}
        if os.environ.get("LD_LIBRARY_PATH"):
            env["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH"]
        p = subprocess.run([sys.executable, str(root / "mcp_stdio.py")], input="\n".join(map(json.dumps, messages)) + "\n",
                           text=True, capture_output=True, env=env, cwd=root, timeout=5, check=True)
        results = [json.loads(line) for line in p.stdout.splitlines()]
        self.assertEqual(len(results), 3)
        self.assertEqual(results[0]["result"]["resultType"], "complete")
        self.assertEqual(len(results[1]["result"]["tools"]), 5)
        self.assertEqual(len(results[2]["result"]["structuredContent"]["sources"]), 2)
        self.assertEqual(p.stderr, "")


if __name__ == "__main__":
    unittest.main()
