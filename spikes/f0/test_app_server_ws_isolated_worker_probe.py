import contextlib
import io
import json
import pathlib
import socket
import struct
import tempfile
import threading
import unittest

from app_server_ws_isolated_worker_probe import (
    WebSocketJsonRpc, bind_dynamic_tool_handler, finalize_report, probe_marker_open,
    proc_stat_cpu_ms, worker_probe_limitations,
)


class ProcStatCpuTests(unittest.TestCase):
    def test_reads_user_and_system_ticks_after_parenthesized_command(self):
        # /proc comm may contain spaces and closing parentheses.
        fields = ["S"] + ["0"] * 10 + ["11", "9"]
        stat = f"123 (worker ) with spaces) {' '.join(fields)}"
        self.assertEqual(proc_stat_cpu_ms(stat, 100), 200)

    def test_returns_none_for_malformed_stat_or_tick_rate(self):
        self.assertIsNone(proc_stat_cpu_ms("123 no-command-delimiter", 100))
        self.assertIsNone(proc_stat_cpu_ms("123 (worker) S 0 1", 100))
        self.assertIsNone(proc_stat_cpu_ms("123 (worker) S", 0))


class WorkerProbeLimitationTests(unittest.TestCase):
    def test_limitations_describe_only_the_selected_worker_mode(self):
        dynamic = worker_probe_limitations(remote_mcp=False)
        remote = worker_probe_limitations(remote_mcp=True)
        self.assertTrue(any("trusted bridge" in item for item in dynamic))
        self.assertFalse(any("remote HTTP MCP" in item for item in dynamic))
        self.assertTrue(any("remote HTTP MCP" in item for item in remote))
        self.assertFalse(any("trusted bridge" in item for item in remote))


class MarkerOpenProbeTests(unittest.TestCase):
    def test_existing_marker_is_opened_and_closed_without_reading(self):
        with tempfile.TemporaryDirectory() as directory:
            marker = pathlib.Path(directory) / "synthetic-auth-marker"
            marker.write_bytes(b"synthetic-only")
            self.assertEqual(probe_marker_open(marker), {"openable": True, "error_code": None})
            marker.unlink()

    def test_missing_marker_reports_open_denial(self):
        with tempfile.TemporaryDirectory() as directory:
            marker = pathlib.Path(directory) / "not-mounted"
            self.assertEqual(
                probe_marker_open(marker),
                {"openable": False, "error_code": "ENOENT"},
            )


class WorkerFinalizeTests(unittest.TestCase):
    def finalize(self, report, exit_code):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "result.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                result = finalize_report(path, exit_code)
            return result, json.loads(path.read_text(encoding="utf-8"))

    def test_pass_requires_runtime_status_after_tool_probe_and_clean_exit(self):
        result, report = self.finalize({
            "functional_result": "pass",
            "worker_runtime_status_available": True,
            "checks": {},
        }, 0)
        self.assertEqual(result, 0)
        self.assertEqual(report["result"], "pass")
        self.assertTrue(report["checks"]["worker_runtime_status_collected_after_tool_probe"])
        self.assertTrue(report["checks"]["worker_app_server_exited_cleanly"])

    def test_missing_post_tool_runtime_status_fails_closed(self):
        result, report = self.finalize({
            "functional_result": "pass",
            "checks": {},
        }, 0)
        self.assertEqual(result, 1)
        self.assertEqual(report["result"], "fail")
        self.assertEqual(report["failure_type"], "worker_runtime_status_unavailable")
        self.assertFalse(report["checks"]["worker_runtime_status_collected_after_tool_probe"])

    def test_unclean_worker_exit_fails_even_with_runtime_status(self):
        result, report = self.finalize({
            "functional_result": "pass",
            "worker_runtime_status_available": True,
            "checks": {},
        }, 137)
        self.assertEqual(result, 1)
        self.assertEqual(report["result"], "fail")
        self.assertEqual(report["failure_type"], "worker_shutdown")


def send_server_text(sock, value):
    payload = json.dumps(value, separators=(",", ":")).encode("utf-8")
    header = bytearray([0x81])
    if len(payload) < 126:
        header.append(len(payload))
    elif len(payload) <= 0xFFFF:
        header.append(126)
        header.extend(struct.pack("!H", len(payload)))
    else:
        header.append(127)
        header.extend(struct.pack("!Q", len(payload)))
    sock.sendall(bytes(header) + payload)


def read_client_text(sock):
    def read_exact(length):
        result = bytearray()
        while len(result) < length:
            part = sock.recv(length - len(result))
            if not part:
                raise ConnectionError("test WebSocket closed")
            result.extend(part)
        return bytes(result)

    first, second = read_exact(2)
    length = second & 0x7F
    if length == 126:
        length = struct.unpack("!H", read_exact(2))[0]
    elif length == 127:
        length = struct.unpack("!Q", read_exact(8))[0]
    mask = read_exact(4) if second & 0x80 else None
    payload = read_exact(length)
    if mask is not None:
        payload = bytes(byte ^ mask[index % 4] for index, byte in enumerate(payload))
    return first & 0x0F, json.loads(payload.decode("utf-8"))


class WebSocketDynamicRequestTests(unittest.TestCase):
    def test_request_dispatches_item_tool_call_and_correlates_response(self):
        client_sock, server_sock = socket.socketpair()
        client_sock.settimeout(2)
        broker_calls = []
        errors = []

        def broker_tool_call(tool, arguments, call_id):
            broker_calls.append((tool, arguments, call_id))
            return {
                "isError": False,
                "structuredContent": {"tool": tool, "accepted": True},
            }

        handler = bind_dynamic_tool_handler(
            broker_tool_call, "synthetic-thread", "synthetic-turn",
        )

        client = WebSocketJsonRpc(client_sock, server_request_handler=handler)

        def server():
            try:
                opcode, thread_start = read_client_text(server_sock)
                self.assertEqual(opcode, 1)
                self.assertEqual(thread_start["method"], "thread/start")
                send_server_text(server_sock, {
                    "jsonrpc": "2.0", "id": 71, "method": "item/tool/call",
                    "params": {
                        "tool": "list_sources", "arguments": "{}", "callId": "call-1",
                        "threadId": "synthetic-thread", "turnId": "synthetic-turn",
                    },
                })
                opcode, callback_response = read_client_text(server_sock)
                self.assertEqual(opcode, 1)
                self.assertEqual(callback_response["id"], 71)
                self.assertTrue(callback_response["result"]["success"])
                self.assertEqual(callback_response["result"]["structuredContent"], {
                    "tool": "list_sources", "accepted": True,
                })
                send_server_text(server_sock, {
                    "jsonrpc": "2.0", "id": 1,
                    "result": {"thread": {"id": "synthetic-thread"}},
                })
            except Exception as error:
                errors.append(error)

        server_thread = threading.Thread(target=server)
        server_thread.start()
        try:
            response = client.request("thread/start", {})
            server_thread.join(timeout=2)
            self.assertFalse(server_thread.is_alive())
            self.assertFalse(errors)
            self.assertEqual(response["thread"]["id"], "synthetic-thread")
            self.assertEqual(broker_calls, [("list_sources", {}, 1)])
        finally:
            client.close()
            server_sock.close()

    def test_wait_terminal_dispatches_dynamic_call_and_records_completion(self):
        client_sock, server_sock = socket.socketpair()
        client_sock.settimeout(2)
        calls = []
        errors = []

        def broker_tool_call(tool, _arguments, _call_id):
            calls.append(tool)
            return {"isError": False, "structuredContent": {"accepted": True}}

        handler = bind_dynamic_tool_handler(
            broker_tool_call, "synthetic-thread", "synthetic-turn",
        )

        client = WebSocketJsonRpc(client_sock, server_request_handler=handler)

        def server():
            try:
                opcode, turn_start = read_client_text(server_sock)
                self.assertEqual(opcode, 1)
                self.assertEqual(turn_start["method"], "turn/start")
                send_server_text(server_sock, {
                    "jsonrpc": "2.0", "id": 1,
                    "result": {"turn": {"id": "synthetic-turn", "status": "inProgress"}},
                })
                send_server_text(server_sock, {
                    "jsonrpc": "2.0", "id": 72, "method": "item/tool/call",
                    "params": {
                        "tool": "validate_model", "arguments": {}, "callId": "call-2",
                        "threadId": "synthetic-thread", "turnId": "synthetic-turn",
                    },
                })
                opcode, callback_response = read_client_text(server_sock)
                self.assertEqual(opcode, 1)
                self.assertEqual(callback_response["id"], 72)
                send_server_text(server_sock, {
                    "jsonrpc": "2.0", "method": "turn/completed",
                    "params": {"threadId": "synthetic-thread", "turn": {
                        "id": "synthetic-turn", "status": "completed",
                    }},
                })
            except Exception as error:
                errors.append(error)

        server_thread = threading.Thread(target=server)
        server_thread.start()
        try:
            response = client.request("turn/start", {})
            self.assertEqual(response["turn"]["id"], "synthetic-turn")
            terminal = client.wait_terminal("synthetic-turn", timeout=2)
            server_thread.join(timeout=2)
            self.assertFalse(server_thread.is_alive())
            self.assertFalse(errors)
            self.assertEqual(calls, ["validate_model"])
            self.assertEqual(terminal["status"], "completed")
        finally:
            client.close()
            server_sock.close()

    def test_dynamic_handler_rejects_unknown_tool_and_wrong_turn_before_broker(self):
        broker_calls = []

        def broker_tool_call(*args):
            broker_calls.append(args)
            return {"isError": False, "structuredContent": {}}

        handler = bind_dynamic_tool_handler(
            broker_tool_call, "synthetic-thread", "synthetic-turn",
        )
        valid_params = {
            "tool": "list_sources", "arguments": {}, "callId": "call-1",
            "threadId": "synthetic-thread", "turnId": "synthetic-turn",
        }
        unknown_tool = {
            "method": "item/tool/call", "params": {**valid_params, "tool": "publish_model"},
        }
        wrong_turn = {
            "method": "item/tool/call", "params": {**valid_params, "turnId": "other-turn"},
        }
        for request in (unknown_tool, wrong_turn):
            with self.assertRaises(ValueError):
                handler(request)
        self.assertEqual(broker_calls, [])

    def test_dynamic_handler_returns_only_typed_structured_result(self):
        def broker_tool_call(_tool, _arguments, _call_id):
            return {
                "isError": False,
                "structuredContent": {"accepted": True},
                "untyped": {"synthetic_secret": "never forwarded"},
            }

        handler = bind_dynamic_tool_handler(
            broker_tool_call, "synthetic-thread", "synthetic-turn",
        )
        result = handler({
            "method": "item/tool/call",
            "params": {
                "tool": "list_sources", "arguments": {}, "callId": "call-1",
                "threadId": "synthetic-thread", "turnId": "synthetic-turn",
            },
        })
        self.assertEqual(result, {"success": True, "structuredContent": {"accepted": True}})

    def test_missing_handler_rejects_dynamic_tool_call(self):
        class RecordingClient(WebSocketJsonRpc):
            def __init__(self):
                self.server_request_handler = None
                self.server_requests_rejected = 0
                self.sent = []

            def send(self, value):
                self.sent.append(value)

        client = RecordingClient()
        client._handle_server_request({"jsonrpc": "2.0", "id": 3, "method": "item/tool/call", "params": {}})
        self.assertEqual(client.server_requests_rejected, 1)
        self.assertEqual(client.sent[0]["error"]["code"], -32601)

    def test_handler_exception_returns_fail_closed_tool_result(self):
        class RecordingClient(WebSocketJsonRpc):
            def __init__(self):
                self.server_request_handler = lambda _message: (_ for _ in ()).throw(ValueError("synthetic"))
                self.server_requests_rejected = 0
                self.sent = []

            def send(self, value):
                self.sent.append(value)

        client = RecordingClient()
        client._handle_server_request({"jsonrpc": "2.0", "id": 4, "method": "item/tool/call", "params": {}})
        self.assertEqual(client.server_requests_rejected, 1)
        self.assertEqual(client.sent[0]["result"], {
            "success": False, "errorMessage": "dynamic tool request failed closed",
        })


if __name__ == "__main__":
    unittest.main()
