import unittest

from docker_stats_summary import parse_docker_stats_sample, parse_size_bytes, summarize_docker_stats


class DockerStatsSummaryTests(unittest.TestCase):
    def test_parses_common_docker_memory_units(self):
        self.assertEqual(parse_size_bytes("512MiB"), 512 * 1024 * 1024)
        self.assertEqual(parse_size_bytes("1.5GiB"), int(1.5 * 1024**3))
        self.assertEqual(parse_size_bytes("100kB"), 100_000)
        self.assertIsNone(parse_size_bytes("private-host-path"))

    def test_extracts_only_cpu_and_current_memory(self):
        self.assertEqual(
            parse_docker_stats_sample("125.50%|512MiB / 768MiB"),
            (125.5, 512 * 1024 * 1024),
        )
        self.assertIsNone(parse_docker_stats_sample("malformed"))
        self.assertIsNone(parse_docker_stats_sample("-1%|1MiB / 768MiB"))

    def test_summary_keeps_only_peak_numbers(self):
        summary = summarize_docker_stats([
            "1.25%|32MiB / 768MiB",
            "86.50%|96.5MiB / 768MiB",
            "unclassified",
        ])
        self.assertEqual(summary, {
            "sample_count": 2,
            "peak_cpu_percent": 86.5,
            "peak_memory_bytes": int(96.5 * 1024**2),
        })


if __name__ == "__main__":
    unittest.main()
