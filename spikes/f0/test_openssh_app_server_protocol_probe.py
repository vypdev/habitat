import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

from durable_broker import DurableScopedBroker
from openssh_app_server_protocol_probe import (
    CoreDynamicToolDispatcher,
    dynamic_tool_specs,
    response_for,
)


FIXTURE = json.loads(pathlib.Path(__file__).with_name("fixture.json").read_text())
TOOLS = ["list_sources", "get_home_model", "propose_patch", "validate_model", "request_clarification"]


class DynamicToolContractTests(unittest.TestCase):
    def test_projects_only_the_exact_typed_broker_tools(self):
        schemas = [
            {
                "name": name,
                "description": f"Synthetic {name}",
                "inputSchema": {"type": "object", "additionalProperties": False},
            }
            for name in (
                "list_sources",
                "get_home_model",
                "propose_patch",
                "validate_model",
                "request_clarification",
            )
        ]

        projected = dynamic_tool_specs(schemas)

        self.assertEqual([item["name"] for item in projected], [item["name"] for item in schemas])
        self.assertTrue(all(item["type"] == "function" for item in projected))
        self.assertTrue(all(item["outputSchema"] == {"type": "object"} for item in projected))
        self.assertTrue(all(set(item) == {
            "type", "name", "description", "inputSchema", "outputSchema",
        } for item in projected))

    def test_does_not_invent_or_add_a_publish_tool(self):
        projected = dynamic_tool_specs([{
            "name": "list_sources",
            "description": "Synthetic source metadata only",
            "inputSchema": {"type": "object", "additionalProperties": False},
        }])

        self.assertEqual([item["name"] for item in projected], ["list_sources"])
        self.assertNotIn("publish_model", {item["name"] for item in projected})


class CoreDynamicToolDispatcherTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.now = 1000.0
        self.broker = DurableScopedBroker(
            FIXTURE,
            state_path=pathlib.Path(self.temp.name) / "broker.sqlite3",
            clock=lambda: self.now,
        )
        self.grant = self.broker.issue_grant(
            home_id=FIXTURE["home_id"],
            thread_id="thread-synth-ssh",
            turn_id="turn-synth-ssh",
            source_ids=["source-ground-plan"],
            operations=TOOLS,
            ttl_seconds=60,
        )
        self.dispatcher = CoreDynamicToolDispatcher(
            self.broker,
            grant_id=self.grant.grant_id,
            thread_id="thread-synth-ssh",
            turn_id="turn-synth-ssh",
        )

    def tearDown(self):
        self.temp.cleanup()

    def request(self, *, tool="list_sources", arguments=None, thread_id="thread-synth-ssh", turn_id="turn-synth-ssh"):
        return {
            "jsonrpc": "2.0",
            "id": "ssh-dynamic-call-1",
            "method": "item/tool/call",
            "params": {
                "callId": "dynamic-call-1",
                "tool": tool,
                "arguments": {} if arguments is None else arguments,
                "threadId": thread_id,
                "turnId": turn_id,
            },
        }

    def test_scoped_dynamic_request_calls_core_broker_and_returns_typed_result(self):
        response = self.dispatcher.handle(self.request())

        self.assertEqual(response["id"], "ssh-dynamic-call-1")
        self.assertTrue(response["result"]["success"])
        self.assertEqual(response["result"]["structuredContent"]["sources"][0]["id"], "source-ground-plan")
        self.assertEqual(self.dispatcher.call_names, ["list_sources"])

    def test_wrong_turn_and_unknown_tool_fail_before_broker_call(self):
        wrong_turn = self.dispatcher.handle(self.request(turn_id="turn-other"))
        unknown_tool = self.dispatcher.handle(self.request(tool="publish_model"))

        self.assertFalse(wrong_turn["result"]["success"])
        self.assertFalse(unknown_tool["result"]["success"])
        self.assertEqual(self.dispatcher.call_names, [])
        self.assertNotIn("publish_model", json.dumps(unknown_tool))

    def test_broker_failure_is_sanitized(self):
        def fail(*_args, **_kwargs):
            raise RuntimeError("synthetic private marker")

        self.broker.call = fail
        response = self.dispatcher.handle(self.request())

        self.assertFalse(response["result"]["success"])
        self.assertNotIn("synthetic private marker", json.dumps(response))
        self.assertEqual(response["result"]["errorMessage"], "broker denied the scoped tool call")

    def test_expired_and_revoked_grants_fail_closed_without_echoing_broker_errors(self):
        self.now = 1061.0
        expired = self.dispatcher.handle(self.request())
        self.now = 1000.0
        self.broker.revoke_grant(self.grant.grant_id)
        revoked = self.dispatcher.handle(self.request())

        self.assertFalse(expired["result"]["success"])
        self.assertFalse(revoked["result"]["success"])
        self.assertEqual(expired["result"]["errorMessage"], "broker denied the scoped tool call")
        self.assertEqual(revoked["result"]["errorMessage"], "broker denied the scoped tool call")
        self.assertEqual(self.dispatcher.call_names, [])

    def test_stdio_rpc_loop_dispatches_dynamic_request_and_correlates_response(self):
        source = r'''
import json, sys
request = {
    "jsonrpc": "2.0", "id": "server-call-1", "method": "item/tool/call",
    "params": {
        "callId": "dynamic-call-1", "tool": "list_sources", "arguments": {},
        "threadId": "thread-synth-ssh", "turnId": "turn-synth-ssh",
    },
}
print(json.dumps(request), flush=True)
response = json.loads(sys.stdin.readline())
print(json.dumps({
    "jsonrpc": "2.0", "id": 9,
    "result": {"core_callback_succeeded": response.get("result", {}).get("success") is True},
}), flush=True)
'''
        process = subprocess.Popen(
            [sys.executable, "-c", source],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
        )
        try:
            response = response_for(process, 9, 3, self.dispatcher.handle)
            self.assertTrue(response["result"]["core_callback_succeeded"])
            self.assertEqual(self.dispatcher.call_names, ["list_sources"])
        finally:
            if process.stdin is not None:
                process.stdin.close()
            process.wait(timeout=3)
            if process.stdout is not None:
                process.stdout.close()
            if process.stderr is not None:
                process.stderr.close()


if __name__ == "__main__":
    unittest.main()
