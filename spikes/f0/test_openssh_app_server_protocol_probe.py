import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from broker import tool_schemas
from durable_broker import DurableScopedBroker
from openssh_app_server_protocol_probe import (
    CoreTurnCallback,
    CoreDynamicToolDispatcher,
    ProbeError,
    auth_copy_state,
    authenticated_broker_result_checks,
    authenticated_broker_result_summaries,
    broker_result_payload,
    docker_failure_category,
    docker_must,
    dynamic_tool_specs,
    finalize_authenticated_turn,
    guard_policy_script,
    locked_dynamic_tool_specs,
    response_for,
    ssh_channel_evidence,
    wait_for_turn_terminal,
    worker_auth_copy_status,
)


FIXTURE = json.loads(pathlib.Path(__file__).with_name("fixture.json").read_text())
TOOLS = ["list_sources", "get_home_model", "propose_patch", "validate_model", "request_clarification"]


class AuthCopyStatusTests(unittest.TestCase):
    def test_accepts_only_private_or_absent_status_labels(self):
        self.assertEqual(auth_copy_state("private\n"), "private")
        self.assertEqual(auth_copy_state("absent\n"), "absent")
        self.assertEqual(auth_copy_state("invalid\n"), "invalid")

    def test_rejects_unknown_output_without_returning_it(self):
        self.assertEqual(auth_copy_state("auth-secret-bytes\n"), "unknown")

    def test_docker_failure_categories_are_fixed_and_sanitized(self):
        no_output = subprocess.CompletedProcess(["docker", "exec"], 1, "", "")
        missing = subprocess.CompletedProcess(["docker", "exec"], 1, "", "No such container: synthetic")
        denied = subprocess.CompletedProcess(["docker", "exec"], 1, "", "permission denied: synthetic")

        self.assertEqual(docker_failure_category(no_output), "no_output")
        self.assertEqual(docker_failure_category(missing), "container_missing")
        self.assertEqual(docker_failure_category(denied), "permission_denied")

        with patch("openssh_app_server_protocol_probe.docker", return_value=no_output):
            with self.assertRaisesRegex(ProbeError, r"^docker_failed:exec:no_output:exit_1$"):
                docker_must(["exec", "synthetic-worker"])

    def test_auth_copy_status_retries_one_empty_docker_exec_and_records_only_labels(self):
        error = ProbeError("docker_failed:exec:no_output:exit_1")
        attempts = []
        success = subprocess.CompletedProcess(
            ["docker", "exec"], 0, "private", "synthetic auth text must be ignored",
        )
        with patch(
            "openssh_app_server_protocol_probe.docker_must", side_effect=[error, success],
        ) as docker_call:
            state = worker_auth_copy_status(
                "synthetic-worker", phase="after_turn", attempts=attempts,
            )

        self.assertEqual(state, "private")
        self.assertEqual(attempts, ["docker_no_output", "private"])
        self.assertEqual(docker_call.call_count, 2)

    def test_auth_copy_status_stops_after_two_empty_docker_exec_results(self):
        error = ProbeError("docker_failed:exec:no_output:exit_1")
        attempts = []
        with patch(
            "openssh_app_server_protocol_probe.docker_must", side_effect=[error, error],
        ) as docker_call:
            with self.assertRaisesRegex(
                ProbeError,
                r"^provider_auth_copy_status_after_turn_failed:docker_no_output_after_2_reads$",
            ):
                worker_auth_copy_status(
                    "synthetic-worker", phase="after_turn", attempts=attempts,
                )

        self.assertEqual(attempts, ["docker_no_output", "docker_no_output"])
        self.assertEqual(docker_call.call_count, 2)

    def test_auth_copy_status_does_not_retry_other_docker_failures(self):
        error = ProbeError("docker_failed:exec:container_missing:exit_1")
        attempts = []
        with patch(
            "openssh_app_server_protocol_probe.docker_must", side_effect=error,
        ) as docker_call:
            with self.assertRaisesRegex(
                ProbeError,
                r"^provider_auth_copy_status_after_turn_failed:docker_container_missing$",
            ):
                worker_auth_copy_status(
                    "synthetic-worker", phase="after_turn", attempts=attempts,
                )

        self.assertEqual(attempts, ["docker_container_missing"])
        self.assertEqual(docker_call.call_count, 1)


class AuthenticatedTurnFinalizationTests(unittest.TestCase):
    def test_auth_status_failure_still_closes_ssh_and_cleans_copy(self):
        events = []
        status_error = ProbeError("provider_auth_copy_status_after_turn_failed:docker_no_output_after_2_reads")

        def inspect_after_turn():
            events.append("inspect")
            raise status_error

        def close_ssh_channel():
            events.append("close_ssh")

        def cleanup_auth_copy():
            events.append("cleanup_auth")

        with self.assertRaises(ProbeError) as raised:
            finalize_authenticated_turn(
                inspect_after_turn=inspect_after_turn,
                close_ssh_channel=close_ssh_channel,
                cleanup_auth_copy=cleanup_auth_copy,
            )

        self.assertIs(raised.exception, status_error)
        self.assertEqual(events, ["inspect", "close_ssh", "cleanup_auth"])


class SSHChannelEvidenceTests(unittest.TestCase):
    def test_round_trip_and_clean_close_are_independent_evidence(self):
        interrupted_before_close = ssh_channel_evidence(
            initialize_result_typed=True,
            clean_close_result=None,
        )
        self.assertEqual(interrupted_before_close, {
            "round_trip_passed": True,
            "clean_close_observed": False,
            "clean_close_passed": False,
        })

        unclean_close = ssh_channel_evidence(
            initialize_result_typed=True,
            clean_close_result=False,
        )
        self.assertEqual(unclean_close, {
            "round_trip_passed": True,
            "clean_close_observed": True,
            "clean_close_passed": False,
        })

        clean_close = ssh_channel_evidence(
            initialize_result_typed=True,
            clean_close_result=True,
        )
        self.assertEqual(clean_close, {
            "round_trip_passed": True,
            "clean_close_observed": True,
            "clean_close_passed": True,
        })

    def test_failed_initialize_does_not_count_as_round_trip(self):
        self.assertEqual(ssh_channel_evidence(initialize_result_typed=False), {
            "round_trip_passed": False,
            "clean_close_observed": False,
            "clean_close_passed": False,
        })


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

    def test_locked_projection_rejects_extra_tool_and_schema_drift(self):
        schemas = tool_schemas()
        locked = locked_dynamic_tool_specs(schemas)
        self.assertEqual([item["name"] for item in locked], TOOLS)
        extra_tool = schemas + [{
            "name": "publish_model",
            "description": "Forbidden publication route",
            "inputSchema": {"type": "object", "additionalProperties": False},
        }]
        changed_schema = [dict(item) for item in schemas]
        changed_schema[0]["description"] = "Changed locked schema"

        for candidate in (extra_tool, changed_schema):
            with self.subTest(candidate_names=[item.get("name") for item in candidate]):
                with self.assertRaisesRegex(
                    ProbeError,
                    r"^architectural_tool_schema_lock_mismatch$",
                ):
                    locked_dynamic_tool_specs(candidate)

    def test_worker_provider_egress_is_only_the_exact_internal_proxy_endpoint(self):
        script = guard_policy_script("10.0.0.2", "10.0.0.9")

        self.assertIn("iptables -A OUTPUT -d 10.0.0.9 -p tcp --dport 3128 -j ACCEPT", script)
        self.assertIn("iptables -P OUTPUT DROP", script)
        self.assertIn("ip6tables -P OUTPUT DROP", script)
        self.assertNotIn("--dport 443 -j ACCEPT", script)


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

    def test_authenticated_result_checks_accept_direct_core_broker_payloads(self):
        calls = [
            ("list_sources", {}),
            ("get_home_model", {}),
            ("propose_patch", {
                "expected_version": 1,
                "operation_key": "direct-result-shape-test",
                "operations": [{
                    "type": "set_wall_length", "wall_id": "wall-ground-01", "length_m": 6.8,
                }],
                "evidence_ids": ["source-ground-plan"],
            }),
            ("validate_model", {"expected_version": 2}),
            ("request_clarification", {
                "question": "Synthetic stair width?", "choices": ["0.9 m", "1.0 m"],
                "evidence_ids": ["source-ground-plan"],
            }),
        ]
        for index, (tool, arguments) in enumerate(calls, start=1):
            response = self.dispatcher.handle({
                "jsonrpc": "2.0", "id": index, "method": "item/tool/call",
                "params": {
                    "callId": f"direct-result-shape-{index}", "tool": tool,
                    "arguments": arguments, "threadId": "thread-synth-ssh",
                    "turnId": "turn-synth-ssh",
                },
            })
            self.assertTrue(response["result"]["success"])

        self.assertEqual(self.dispatcher.call_names, TOOLS)
        self.assertEqual(
            broker_result_payload(self.dispatcher.call_results["list_sources"][0])["sources"][0]["id"],
            "source-ground-plan",
        )
        self.assertTrue(all(authenticated_broker_result_checks(self.dispatcher.call_results).values()))
        summaries = authenticated_broker_result_summaries(self.dispatcher.call_results)
        self.assertEqual(summaries["propose_patch"][0]["wall_after_m"], 6.8)
        self.assertFalse(summaries["propose_patch"][0]["published"])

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
            env={
                "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8",
                **({"LD_LIBRARY_PATH": os.environ["LD_LIBRARY_PATH"]} if os.environ.get("LD_LIBRARY_PATH") else {}),
            },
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


class CoreTurnCallbackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.broker = DurableScopedBroker(
            FIXTURE,
            state_path=pathlib.Path(self.temp.name) / "broker.sqlite3",
        )
        self.callback = CoreTurnCallback(
            self.broker,
            home_id=FIXTURE["home_id"],
            thread_id="thread-synth-ssh",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_lazy_callback_issues_one_scoped_grant_and_dispatches_tool(self):
        request = {
            "jsonrpc": "2.0", "id": "server-call-1", "method": "item/tool/call",
            "params": {
                "callId": "call-1", "tool": "list_sources", "arguments": {},
                "threadId": "thread-synth-ssh", "turnId": "turn-synth-ssh",
            },
        }

        response = self.callback.handle(request)

        self.assertTrue(response["result"]["success"])
        self.assertEqual(self.callback.turn_id, "turn-synth-ssh")
        self.assertEqual(self.callback.dispatcher.call_names, ["list_sources"])

    def test_wrong_thread_is_rejected_before_a_grant_is_issued(self):
        response = self.callback.handle({
            "jsonrpc": "2.0", "id": 1, "method": "item/tool/call",
            "params": {"tool": "list_sources", "arguments": {},
                       "threadId": "thread-other", "turnId": "turn-synth-ssh"},
        })

        self.assertFalse(response["result"]["success"])
        self.assertIsNone(self.callback.dispatcher)
        self.assertEqual(self.callback.invalid_requests, 1)

    def test_terminal_reader_answers_tool_callback_over_stdio(self):
        source = r'''
import json, sys
print(json.dumps({
    "jsonrpc": "2.0", "id": "server-call-2", "method": "item/tool/call",
    "params": {
        "callId": "call-2", "tool": "list_sources", "arguments": {},
        "threadId": "thread-synth-ssh", "turnId": "turn-synth-ssh",
    },
}), flush=True)
json.loads(sys.stdin.readline())
print(json.dumps({
    "jsonrpc": "2.0", "method": "turn/completed",
    "params": {"threadId": "thread-synth-ssh", "turn": {"id": "turn-synth-ssh", "status": "completed"}},
}), flush=True)
'''
        process = subprocess.Popen(
            [sys.executable, "-c", source], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, env={
                "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8",
                **({"LD_LIBRARY_PATH": os.environ["LD_LIBRARY_PATH"]} if os.environ.get("LD_LIBRARY_PATH") else {}),
            },
        )
        try:
            terminal = wait_for_turn_terminal(
                process, thread_id="thread-synth-ssh", turn_id="turn-synth-ssh",
                timeout=3, server_request_handler=self.callback.handle,
            )
            self.assertEqual(terminal, {"id": "turn-synth-ssh", "status": "completed"})
            self.assertEqual(self.callback.dispatcher.call_names, ["list_sources"])
        finally:
            if process.stdin is not None:
                process.stdin.close()
            process.wait(timeout=3)
            if process.stdout is not None:
                process.stdout.close()
            if process.stderr is not None:
                process.stderr.close()

    def test_first_stream_delta_triggers_correlated_interrupt_and_waits_for_terminal(self):
        source = r'''
import json, sys
thread_id = "thread-synth-ssh"
turn_id = "turn-synth-ssh"
print(json.dumps({
    "jsonrpc": "2.0", "method": "turn/started",
    "params": {"threadId": thread_id, "turn": {"id": turn_id, "status": "inProgress"}},
}), flush=True)
print(json.dumps({
    "jsonrpc": "2.0", "method": "item/agentMessage/delta",
    "params": {"threadId": thread_id, "turnId": turn_id, "delta": "synthetic"},
}), flush=True)
request = json.loads(sys.stdin.readline())
valid = request == {
    "jsonrpc": "2.0", "id": "f0-interrupt-turn-synth-ssh",
    "method": "turn/interrupt",
    "params": {"threadId": thread_id, "turnId": turn_id},
}
response = {"jsonrpc": "2.0", "id": request.get("id")}
if valid:
    response["result"] = {}
else:
    response["error"] = {"code": -32602, "message": "wrong interrupt scope"}
print(json.dumps(response), flush=True)
print(json.dumps({
    "jsonrpc": "2.0", "method": "turn/completed",
    "params": {"threadId": thread_id,
                "turn": {"id": turn_id, "status": "interrupted" if valid else "completed"}},
}), flush=True)
'''
        process = subprocess.Popen(
            [sys.executable, "-c", source], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, env={
                "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8",
                **({"LD_LIBRARY_PATH": os.environ["LD_LIBRARY_PATH"]} if os.environ.get("LD_LIBRARY_PATH") else {}),
            },
        )
        evidence = {}
        try:
            terminal = wait_for_turn_terminal(
                process, thread_id="thread-synth-ssh", turn_id="turn-synth-ssh",
                timeout=3, server_request_handler=lambda _message: {},
                interrupt_after_first_delta=True, interrupt_evidence=evidence,
            )
            self.assertEqual(terminal, {"id": "turn-synth-ssh", "status": "interrupted"})
            self.assertEqual(evidence, {
                "first_delta_observed": True,
                "interrupt_sent": True,
                "interrupt_acknowledged": True,
            })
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
