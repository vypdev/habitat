import io
import json
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch

import app_server_bwrap_startup_probe as probe


class AppServerOuterBubblewrapCommandTests(unittest.TestCase):
    def test_bubblewrap_stderr_projects_only_fixed_category_and_byte_count(self):
        summary = probe.summarize_bwrap_stderr(
            b"bwrap: setting up uid map for /private/synthetic-host: Permission denied\n"
        )
        self.assertEqual(summary, {
            "category": "user_namespace_unavailable",
            "bytes": 73,
            "exception_type": None,
            "diagnostic_markers": ["bwrap", "namespace", "permission"],
        })
        self.assertNotIn("/private/synthetic-host", repr(summary))

    def test_bubblewrap_stderr_classifies_missing_payload_without_retaining_text(self):
        summary = probe.summarize_bwrap_stderr(
            b"bwrap: execvp /private/f0/runtime/codex: No such file or directory\n"
        )
        self.assertEqual(summary["category"], "executable_missing")
        self.assertNotIn("/private/f0/runtime", repr(summary))

    def test_bubblewrap_stderr_extracts_only_allowlisted_python_exception_type(self):
        summary = probe.summarize_bwrap_stderr(
            b"Traceback (most recent call last):\n  File '/private/path/probe.py'\nRuntimeError: private detail\n"
        )
        self.assertEqual(summary["category"], "python_exception")
        self.assertEqual(summary["exception_type"], "RuntimeError")
        self.assertNotIn("/private/path", repr(summary))
        self.assertNotIn("private detail", repr(summary))

    def test_empty_bubblewrap_stderr_has_fixed_empty_category(self):
        self.assertEqual(probe.summarize_bwrap_stderr(b""), {
            "category": "empty",
            "bytes": 0,
            "exception_type": None,
            "diagnostic_markers": [],
        })

    def test_exception_projection_keeps_only_safe_type_name(self):
        self.assertEqual(probe.safe_exception_name(NameError("private path")), "NameError")
        self.assertEqual(probe.safe_exception_name(KeyboardInterrupt("private path")), "KeyboardInterrupt")

    def test_rpc_error_projection_keeps_only_a_fixed_category(self):
        summary = probe.safe_rpc_error_category("bubblewrap failed for /private/path: permission denied")
        self.assertEqual(summary, "sandbox_setup")
        self.assertNotIn("/private/path", summary)
        self.assertEqual(probe.safe_rpc_error_category(None), "message_absent_or_nonstring")

    def test_probe_config_excludes_secret_named_child_environment_variables(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = probe._write_probe_config(pathlib.Path(temporary_directory))
            self.assertEqual(path.read_text(encoding="utf-8"),
                             '[shell_environment_policy]\ninherit = "all"\nignore_default_excludes = false\n')
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_process_environment_probe_emits_names_without_values(self):
        with patch.object(probe.os, "getppid", return_value=123) as get_parent, patch.object(
            probe.pathlib.Path, "read_bytes", return_value=b"PATH=/bin\0ACCESS_TOKEN=synthetic-secret\0",
        ):
            readable, names = probe._process_environment_names(get_parent.return_value)
        self.assertTrue(readable)
        self.assertEqual(names, {"PATH", "ACCESS_TOKEN"})
        self.assertNotIn("synthetic-secret", repr(names))

    def test_process_environment_probe_fails_closed_when_proc_is_unreadable(self):
        with patch.object(probe.pathlib.Path, "read_bytes", side_effect=PermissionError):
            readable, names = probe._process_environment_names(123)
        self.assertFalse(readable)
        self.assertEqual(names, set())

    def test_nondumpable_exec_sets_prctl_before_replacing_process(self):
        with patch.object(sys, "argv", ["/probe.py", "--exec-nondumpable", "/runtime/node", "/runtime/codex.js", "app-server"]), patch(
            "ctypes.CDLL"
        ) as load_libc, patch.object(probe.os, "execve", side_effect=RuntimeError("exec marker")) as execve:
            load_libc.return_value.prctl.return_value = 0
            with self.assertRaisesRegex(RuntimeError, "exec marker"):
                probe._exec_nondumpable()
        load_libc.assert_called_once_with(None, use_errno=True)
        load_libc.return_value.prctl.assert_called_once_with(4, 0, 0, 0, 0)
        self.assertEqual(
            execve.call_args.args,
            ("/runtime/node", ["/runtime/node", "/runtime/codex.js", "app-server"], dict(probe.os.environ)),
        )

    def test_nondumpable_exec_rejects_nonabsolute_executable(self):
        with patch.object(sys, "argv", ["/probe.py", "--exec-nondumpable", "node", "app-server"]):
            self.assertEqual(probe._exec_nondumpable(), 64)

    def test_inside_exception_emits_no_exception_text(self):
        output = io.StringIO()
        with patch.object(probe, "_inside", side_effect=NameError("private path")), patch.object(
            sys, "stdout", output,
        ):
            self.assertEqual(probe._run_inside_guarded(), 2)
        report = json.loads(output.getvalue())
        self.assertEqual(report, {
            "result": "fail",
            "failure_category": "probe_exception",
            "failure_exception_type": "NameError",
        })
        self.assertNotIn("private path", output.getvalue())

    def test_command_is_fail_closed_and_binds_only_runtime_and_probe(self):
        command = probe.build_command(
            bwrap="/usr/bin/bwrap",
            script="/tmp/f0/app_server_bwrap_startup_probe.py",
            package_dir="/tmp/f0/codex",
            node_dir="/opt/node/bin",
            parent_pid=234,
            parent_namespaces={"mnt": 1, "pid": 2, "net": 3, "ipc": 4, "uts": 5, "user": 6},
            auth_path="/tmp/f0/private/auth.json",
            marker_path="/tmp/f0/private/marker.txt",
            unix_path="/tmp/f0/control.sock",
            ipv4_port=1234,
            ipv6_port=1235,
        )

        self.assertIn("--clearenv", command)
        self.assertIn("--unshare-user", command)
        self.assertIn("--unshare-pid", command)
        self.assertIn("--unshare-net", command)
        self.assertIn("--unshare-ipc", command)
        self.assertIn("--unshare-uts", command)
        self.assertIn("--die-with-parent", command)
        self.assertIn("--new-session", command)
        self.assertEqual(command[command.index("--cap-drop") + 1], "ALL")
        self.assertIn("--tmpfs", command)
        self.assertIn("/tmp", command)
        self.assertIn("/tmp/f0/codex", command)
        self.assertIn("/opt/node/bin", command)
        self.assertIn("/tmp/f0/app_server_bwrap_startup_probe.py", command)
        self.assertNotIn("--share-net", command)
        self.assertNotIn("--share-pid", command)
        self.assertNotIn("--dev-bind", command)
        self.assertNotIn("--bind", command)
        self.assertEqual(command[command.index("--") + 1:], [
            "/usr/bin/python3", "/probe.py", "--inside",
        ])

    def test_builtin_child_mode_is_opt_in(self):
        self.assertEqual(probe.BUILTIN_CHILD_SANDBOX_POLICY, "readOnly")
        command = probe.build_command(
            bwrap="/usr/bin/bwrap",
            script="/tmp/f0/app_server_bwrap_startup_probe.py",
            package_dir="/tmp/f0/codex",
            node_dir="/opt/node/bin",
            parent_pid=234,
            parent_namespaces={"mnt": 1, "pid": 2, "net": 3, "ipc": 4, "uts": 5, "user": 6},
            auth_path="/tmp/f0/private/auth.json",
            marker_path="/tmp/f0/private/marker.txt",
            unix_path="/tmp/f0/control.sock",
            ipv4_port=1234,
            ipv6_port=1235,
            builtin_child=True,
        )

        self.assertEqual(command[command.index("--") + 1:], [
            "/usr/bin/python3", "/probe.py", "--inside", "--builtin-child",
        ])

    def test_child_report_rejects_incomplete_control_arguments(self):
        self.assertIsNone(probe._child_boundary_report("mcp-child", ["synthetic-only"]))

    def test_builtin_child_option_dispatches_to_host_mode(self):
        with patch.object(probe, "_host", return_value=0) as host, patch.object(
            sys, "argv", ["app_server_bwrap_startup_probe.py", "--builtin-child"],
        ):
            self.assertEqual(probe.main(), 0)
        host.assert_called_once_with()

    def test_codex_child_environment_metadata_is_narrow_and_scoped(self):
        safe = {
            "PATH": "/runtime/node:/usr/bin",
            "HOME": "/tmp/home",
            "TMPDIR": "/tmp",
            "CODEX_HOME": "/tmp/codex-home",
            "LANG": "C.UTF-8",
            "CODEX_APPLY_PATCH_PRESERVE_LINE_ENDINGS": "1",
            "CODEX_MANAGED_BY_NPM": "1",
            "CODEX_MANAGED_PACKAGE_ROOT": "/runtime/codex/node_modules/@openai/codex",
        }
        self.assertTrue(all(probe._child_environment_checks(safe).values()))

        unsafe = {**safe, "SUPERVISOR_TOKEN": "synthetic-only", "CODEX_MANAGED_PACKAGE_ROOT": "/tmp/private"}
        checks = probe._child_environment_checks(unsafe)
        self.assertFalse(checks["environment_allowlisted"])
        self.assertFalse(checks["ha_token_names_absent"])
        self.assertFalse(checks["codex_managed_package_root_scoped"])

if __name__ == "__main__":
    unittest.main()
