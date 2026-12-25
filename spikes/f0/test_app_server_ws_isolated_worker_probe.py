import pathlib
import tempfile
import unittest

from app_server_ws_isolated_worker_probe import probe_marker_open, proc_stat_cpu_ms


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


if __name__ == "__main__":
    unittest.main()
