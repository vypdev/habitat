import contextlib
import io
import json
import pathlib
import tempfile
import unittest

from app_server_ws_isolated_worker_probe import finalize_report, probe_marker_open, proc_stat_cpu_ms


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


if __name__ == "__main__":
    unittest.main()
