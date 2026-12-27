import json
import tempfile
import unittest
from pathlib import Path

import mcp_bwrap_launcher as launcher


class McpBubblewrapCommandTests(unittest.TestCase):
    def test_early_failure_report_contains_only_fixed_category_in_scoped_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            report_path = workspace / "mcp-child-boundary.json"
            report_path.touch()

            launcher._write_early_failure_report({
                "HABITAT_F0_MCP_WORKSPACE": str(workspace),
                "HABITAT_F0_MCP_PROBE_REPORT_PATH": str(report_path),
            }, "bubblewrap_version_unexpected")

            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["phase"], "input_validation")
            self.assertEqual(report["failure_category"], "bubblewrap_version_unexpected")
            self.assertNotIn(temp_dir, repr(report))
            self.assertEqual(set(report), {
                "schema_version", "phase", "bubblewrap_active", "result", "failure_category", "checks",
            })

    def test_early_failure_report_refuses_path_outside_workspace(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            outside_report = Path(temp_dir) / "mcp-child-boundary.json"
            original = "synthetic original contents\n"
            outside_report.write_text(original, encoding="utf-8")

            launcher._write_early_failure_report({
                "HABITAT_F0_MCP_WORKSPACE": str(workspace),
                "HABITAT_F0_MCP_PROBE_REPORT_PATH": str(outside_report),
            }, "bubblewrap_version_unexpected")

            self.assertEqual(outside_report.read_text(encoding="utf-8"), original)

    def test_command_is_fail_closed_and_uses_only_narrow_mounts(self):
        command = launcher.build_command(
            bwrap_path="/usr/bin/bwrap",
            python_executable="/opt/python/bin/python3",
            python_prefix="/nonexistent/python-prefix",
            workspace="/tmp/fixture/workspace",
            report_path="/tmp/fixture/workspace/mcp-child-boundary.json",
            auth_path="/tmp/fixture/private/auth.json",
            http_url="http://127.0.0.1:12345/synthetic",
            unix_path="/tmp/f0-control.sock",
            parent_pid=234,
            parent_ns={"mnt": 1, "pid": 2, "net": 3, "ipc": 4},
            source_ids="source-ground-plan",
            bwrap_version="bubblewrap 0.11.1",
            parent_controls={
                "auth": True,
                "environment": True,
                "process": True,
                "http": True,
                "unix": True,
            },
        )

        self.assertIn("--unshare-user", command)
        self.assertIn("--unshare-pid", command)
        self.assertIn("--unshare-net", command)
        self.assertIn("--unshare-ipc", command)
        self.assertIn("--clearenv", command)
        self.assertEqual(command[command.index("--cap-drop") + 1], "ALL")
        self.assertIn("--die-with-parent", command)
        self.assertIn("--new-session", command)
        self.assertIn("--ro-bind", command)
        self.assertIn("/tmp/fixture/workspace", command)
        self.assertIn("/workspace", command)
        self.assertIn("--tmpfs", command)
        self.assertIn("/tmp", command)
        self.assertNotIn("--share-net", command)
        self.assertNotIn("--bind", command[:command.index("--ro-bind")])
        self.assertNotIn("/", command[command.index("--ro-bind") + 1:command.index("--")])
        self.assertEqual(command[command.index("--") + 1:], [
            "/opt/python/bin/python3",
            "/workspace/mcp_bwrap_child_probe.py",
            "/workspace/mcp_stdio.py",
        ])


if __name__ == "__main__":
    unittest.main()
