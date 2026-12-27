import unittest

import mcp_bwrap_launcher as launcher


class McpBubblewrapCommandTests(unittest.TestCase):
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
