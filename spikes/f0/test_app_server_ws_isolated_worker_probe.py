import unittest

from app_server_ws_isolated_worker_probe import proc_stat_cpu_ms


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


if __name__ == "__main__":
    unittest.main()
