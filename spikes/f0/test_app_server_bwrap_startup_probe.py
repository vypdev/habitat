import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import app_server_bwrap_startup_probe as probe
from broker import tool_schemas


class ConfiguredCodexVersionTests(unittest.TestCase):
    def test_default_runtime_version_remains_the_stable_pin(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(probe.expected_cli_version(None), "codex-cli 0.180.0")

    def test_explicit_alpha_version_is_accepted(self):
        self.assertEqual(
            probe.expected_cli_version("codex-cli 0.181.0-alpha.33"),
            "codex-cli 0.181.0-alpha.33",
        )

    def test_malformed_version_is_rejected(self):
        for value in ("", "0.181.0-alpha.33", "codex-cli 0.181.0-alpha.33\nprivate"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "^invalid_expected_codex_version$"):
                    probe.expected_cli_version(value)


class AppServerOuterBubblewrapCommandTests(unittest.TestCase):
    def test_bubblewrap_stderr_projects_only_fixed_category_and_byte_count(self):
        summary = probe.summarize_bwrap_stderr(
            b"bwrap: setting up uid map for /private/synthetic-host: Permission denied\n"
        )
        self.assertEqual(summary, {
            "category": "user_namespace_unavailable",
            "bytes": 73,
            "exception_type": None,
            "diagnostic_markers": [
                "bwrap", "namespace", "uid_map", "permission", "permission_denied",
            ],
        })
        self.assertNotIn("/private/synthetic-host", repr(summary))

    def test_bubblewrap_stderr_projects_allowlisted_namespace_failure_details(self):
        summary = probe.summarize_bwrap_stderr(
            b"bwrap: setting up uid map failed: Invalid argument; AppArmor permission denied /private/path\n"
        )
        self.assertEqual(summary["category"], "user_namespace_unavailable")
        self.assertEqual(summary["diagnostic_markers"], [
            "bwrap", "namespace", "uid_map", "permission", "permission_denied",
            "invalid_argument", "apparmor",
        ])
        self.assertNotIn("/private/path", repr(summary))

    def test_rpc_error_markers_project_namespace_errno_details(self):
        markers = probe.safe_error_markers(
            "bwrap setting up uid_map failed: EINVAL in /private/path"
        )
        self.assertEqual(markers, ["bubblewrap", "namespace", "uid_map", "invalid_argument"])
        self.assertNotIn("/private/path", repr(markers))
        self.assertEqual(
            probe.safe_error_markers("bwrap: user namespace setup: Operation not permitted"),
            ["bubblewrap", "permission", "namespace", "operation_not_permitted"],
        )

    def test_bubblewrap_stderr_classifies_missing_payload_without_retaining_text(self):
        summary = probe.summarize_bwrap_stderr(
            b"bwrap: execvp /private/f0/runtime/codex: No such file or directory\n"
        )
        self.assertEqual(summary["category"], "executable_missing")
        self.assertNotIn("/private/f0/runtime", repr(summary))

    def test_bubblewrap_source_failure_maps_only_fixed_path_role(self):
        private_path = "/private/f0/runtime/codex"
        stderr = f"bwrap: Can't find source path {private_path}: No such file or directory\n".encode()
        roles = probe.safe_bwrap_path_roles(stderr, {
            "codex_package": private_path,
            "probe_script": "/private/f0/probe.py",
            "private_path": private_path,
        })
        self.assertEqual(roles, ["codex_package"])
        self.assertNotIn(private_path, repr(roles))

    def test_bubblewrap_stderr_source_path_marker_is_allowlisted(self):
        summary = probe.summarize_bwrap_stderr(
            b"bwrap: Can't find source path /private/f0/codex: No such file or directory\n"
        )
        self.assertIn("source_path", summary["diagnostic_markers"])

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
        self.assertEqual(probe.safe_error_markers("bubblewrap failed for /private/path: permission denied"), [
            "bubblewrap", "permission", "permission_denied",
        ])
        self.assertNotIn("/private/path", repr(probe.safe_error_markers(
            "bubblewrap failed for /private/path: permission denied",
        )))
        self.assertEqual(
            probe.safe_rpc_error_category("bubblewrap could not create user namespace"),
            "namespace_setup",
        )
        self.assertEqual(
            probe.safe_rpc_error_category("MCP connection closed before initialization"),
            "process_or_transport",
        )
        self.assertEqual(
            probe.safe_rpc_error_category("MCP connection setup did not complete"),
            "process_or_transport",
        )

    def test_rpc_error_summary_keeps_only_safe_fields(self):
        summary = probe.safe_rpc_error_summary({
            "error": {"code": -32001, "message": "sandbox failed at /private/path: denied"},
        })
        self.assertEqual(summary, {
            "present": True, "code": -32001, "category": "sandbox_setup",
        })
        self.assertNotIn("/private/path", repr(summary))
        self.assertEqual(probe.safe_rpc_error_summary({"result": {}}), {
            "present": False, "code": None, "category": "message_absent_or_nonstring",
        })

    def test_mcp_status_summary_drops_error_text_and_unknown_fields(self):
        summary = probe.safe_mcp_status_summary({
            "result": {"data": [{
                "name": "habitat_f0_outer_boundary",
                "runtimeStatus": "failed",
                "toolsError": "bubblewrap failed for /private/path: permission denied",
                "tools": {"synthetic_tool": {}},
                "privateDetails": "synthetic secret text",
            }]},
        }, "habitat_f0_outer_boundary")
        self.assertEqual(summary, {
            "response_typed": True,
            "rpc_error_present": False,
            "rpc_error_code": None,
            "rpc_error_category": None,
            "server_row_present": True,
            "runtime_category": "failed",
            "server_error_present": True,
            "server_error_category": "sandbox_setup",
            "server_error_bytes": len("bubblewrap failed for /private/path: permission denied"),
            "server_error_markers": ["bubblewrap", "permission", "permission_denied"],
            "tool_count": 1,
            "connected": False,
        })
        self.assertNotIn("/private/path", repr(summary))
        self.assertNotIn("synthetic secret text", repr(summary))

    def test_probe_config_excludes_secret_named_child_environment_variables(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = probe._write_probe_config(pathlib.Path(temporary_directory))
            self.assertEqual(path.read_text(encoding="utf-8"),
                             '[shell_environment_policy]\ninherit = "all"\nignore_default_excludes = false\n')
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_child_probe_startup_does_not_require_broker_module(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            script = pathlib.Path(temporary_directory) / "probe.py"
            script.write_text(pathlib.Path(probe.__file__).read_text(encoding="utf-8"), encoding="utf-8")
            child_environment = {
                "PATH": os.environ.get("PATH", ""),
                "HOME": temporary_directory,
                "LANG": "C.UTF-8",
            }
            for name in ("LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH"):
                if name in os.environ:
                    child_environment[name] = os.environ[name]
            result = subprocess.run(
                [sys.executable, str(script), "--sandbox-child-check"],
                cwd=temporary_directory,
                env=child_environment,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=5,
                check=False,
            )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr.strip(), "unexpected arguments")

    def test_default_profile_probe_config_denies_codex_home(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            codex_home = pathlib.Path(temporary_directory)
            path = probe._write_probe_config(codex_home, default_profile=True)
            self.assertEqual(path.read_text(encoding="utf-8"),
                             'default_permissions = "f0-isolation"\n\n'
                             '[permissions.f0-isolation]\nextends = ":read-only"\n\n'
                             '[permissions.f0-isolation.filesystem]\n'
                             f'"{codex_home}" = "none"\n\n'
                             '[shell_environment_policy]\ninherit = "all"\n'
                             'ignore_default_excludes = false\n')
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

    def test_command_is_fail_closed_and_binds_only_runtime_probe_and_broker_contract(self):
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
            expected_version="codex-cli 0.181.0-alpha.33",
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
        self.assertIn("/tmp/f0/broker.py", command)
        self.assertIn("/broker.py", command)
        version_setting = command.index("HABITAT_F0_EXPECTED_CODEX_VERSION")
        self.assertEqual(command[version_setting - 1], "--setenv")
        self.assertEqual(command[version_setting + 1], "codex-cli 0.181.0-alpha.33")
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

    def test_default_profile_child_mode_runs_inside_outer_boundary(self):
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
            default_profile_child=True,
        )

        self.assertIn("--unshare-user", command)
        self.assertIn("--unshare-pid", command)
        self.assertIn("--unshare-net", command)
        self.assertIn("--unshare-ipc", command)
        self.assertIn("--unshare-uts", command)
        self.assertEqual(command[command.index("--") + 1:], [
            "/usr/bin/python3", "/probe.py", "--inside", "--default-profile-child",
        ])

    def test_dynamic_only_mode_is_explicit_and_runs_inside_outer_boundary(self):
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
            dynamic_only=True,
        )

        self.assertIn("--unshare-pid", command)
        self.assertIn("--unshare-net", command)
        self.assertEqual(command[command.index("--") + 1:], [
            "/usr/bin/python3", "/probe.py", "--inside", "--dynamic-only",
        ])

    def test_dynamic_only_probe_uses_the_exact_five_broker_tools(self):
        self.assertEqual(probe.EXPECTED_DYNAMIC_TOOL_NAMES, [
            "list_sources", "get_home_model", "propose_patch", "validate_model",
            "request_clarification",
        ])
        self.assertEqual([item["name"] for item in tool_schemas()], probe.EXPECTED_DYNAMIC_TOOL_NAMES)

    def test_nested_mcp_command_has_private_network_process_and_filesystem_boundary(self):
        child_control_args = [f"/synthetic/{index}" for index in range(13)]
        command = probe.build_nested_mcp_command(
            bwrap="/usr/bin/bwrap", child_control_args=child_control_args,
        )
        for option in ("--unshare-user", "--unshare-pid", "--unshare-net", "--unshare-ipc", "--unshare-uts"):
            self.assertIn(option, command)
        self.assertIn("--clearenv", command)
        self.assertIn("--cap-drop", command)
        self.assertIn("ALL", command)
        self.assertIn("--tmpfs", command)
        self.assertIn("/tmp", command)
        self.assertIn("--ro-bind", command)
        self.assertNotIn("--share-net", command)
        self.assertNotIn("--share-pid", command)
        self.assertNotIn("--bind", command)
        self.assertEqual(command[command.index("--") + 1:], [
            "/usr/bin/python3", "/probe.py", "--mcp-server-wrapped", *child_control_args,
        ])

    def test_nested_mcp_command_can_bind_the_copied_host_probe_script(self):
        command = probe.build_nested_mcp_command(
            bwrap="/usr/bin/bwrap",
            child_control_args=[f"/synthetic/{index}" for index in range(13)],
            script_source="/tmp/private/workspace/probe.py",
        )
        script_bind = command.index("/tmp/private/workspace/probe.py")
        self.assertEqual(command[script_bind - 1:script_bind + 2], [
            "--ro-bind", "/tmp/private/workspace/probe.py", "/probe.py",
        ])

    def test_direct_host_environment_additions_do_not_break_outer_allowlist(self):
        namespaces = {"mnt": 1, "pid": 2, "net": 3, "ipc": 4, "uts": 5, "user": 6}
        outer_environment = probe._inside_allowed_environment(
            namespaces, direct_host_child_mode=False,
        )
        direct_environment = probe._inside_allowed_environment(
            namespaces, direct_host_child_mode=True,
        )
        self.assertNotIn("HABITAT_F0_NODE", outer_environment)
        self.assertNotIn("HABITAT_F0_WORKSPACE", outer_environment)
        self.assertIn("HABITAT_F0_EXPECTED_CODEX_VERSION", outer_environment)
        self.assertIn("HABITAT_F0_NODE", direct_environment)
        self.assertIn("HABITAT_F0_WORKSPACE", direct_environment)
        self.assertEqual(
            direct_environment - outer_environment,
            {
                "HABITAT_F0_NODE", "HABITAT_F0_DIRECT_HOST_CHILD_PROBE",
                "HABITAT_F0_WORKSPACE", "HABITAT_F0_LOG_DIR",
            },
        )

    def test_direct_host_probe_uses_the_verified_system_python(self):
        self.assertEqual(
            probe.build_direct_host_inner_command(script="/tmp/private/probe.py"),
            ["/usr/bin/python3", "/tmp/private/probe.py", "--inside", "--builtin-child"],
        )

    def test_default_profile_direct_host_probe_omits_sandbox_policy_mode(self):
        self.assertEqual(
            probe.build_direct_host_inner_command(
                script="/tmp/private/probe.py", default_profile=True,
            ),
            ["/usr/bin/python3", "/tmp/private/probe.py", "--inside", "--default-profile-child"],
        )

    def test_child_report_rejects_incomplete_control_arguments(self):
        self.assertIsNone(probe._child_boundary_report("mcp-child", ["synthetic-only"]))

    def test_parent_environment_must_be_readable_and_allowlisted(self):
        safe_names = {
            "PATH", "HOME", "LANG", "TMPDIR", "CODEX_HOME", "PWD",
            "CODEX_APPLY_PATCH_PRESERVE_LINE_ENDINGS", "CODEX_MANAGED_BY_NPM",
            "CODEX_MANAGED_PACKAGE_ROOT", "CODEX_SANDBOX_NETWORK_DISABLED",
        }
        self.assertTrue(all(probe._parent_environment_checks(True, safe_names).values()))

        for unsafe_names in (
            safe_names | {"ACCESS_TOKEN"},
            safe_names | {"SUPERVISOR_TOKEN"},
            safe_names | {"UNEXPECTED_PRIVATE_SETTING"},
        ):
            self.assertFalse(all(probe._parent_environment_checks(True, unsafe_names).values()))
        self.assertFalse(all(probe._parent_environment_checks(False, safe_names).values()))

    def test_direct_host_child_checks_its_grandchild_in_the_child_boundary(self):
        values = [
            "/synthetic/auth", "/synthetic/codex-auth", "/synthetic/marker",
            "/synthetic/control.sock", "1234", "1235", "234",
            "1", "2", "3", "4", "5", "6",
        ]
        descendant_report = {
            "checks": {"synthetic_descendant_control": True},
            "environment_names_present": ["PATH"],
            "parent_process_environment_readable": False,
            "parent_process_access_token_environment_present": False,
        }
        descendant_run = subprocess.CompletedProcess(
            args=["python3"], returncode=0,
            stdout=json.dumps(descendant_report).encode("utf-8"), stderr=b"",
        )
        parent_environment_names = {
            "PATH", "HOME", "LANG", "TMPDIR", "CODEX_HOME", "PWD",
            "CODEX_APPLY_PATCH_PRESERVE_LINE_ENDINGS", "CODEX_MANAGED_BY_NPM",
            "CODEX_MANAGED_PACKAGE_ROOT", "CODEX_SANDBOX_NETWORK_DISABLED",
        }
        with patch.object(probe, "_openable", return_value=False), patch.object(
            probe, "_tcp_control", return_value=False,
        ), patch.object(probe, "_unix_control", return_value=False), patch.object(
            probe, "_process_environment_names", return_value=(True, parent_environment_names),
        ), patch.object(probe, "_namespace_id", return_value=99), patch.object(
            probe.subprocess, "run", return_value=descendant_run,
        ) as descendant_process:
            report = probe._child_boundary_report("host-child", values)

        self.assertIsNotNone(report)
        self.assertTrue(report["checks"]["runtime_namespaces_separate_from_host"])
        self.assertTrue(report["checks"]["parent_process_environment_allowlisted"])
        self.assertTrue(report["descendant_result_received"])
        self.assertIn("host-grandchild", descendant_process.call_args.args[0])

    def test_builtin_child_option_dispatches_to_host_mode(self):
        with patch.object(probe, "_host", return_value=0) as host, patch.object(
            sys, "argv", ["app_server_bwrap_startup_probe.py", "--builtin-child"],
        ):
            self.assertEqual(probe.main(), 0)
        host.assert_called_once_with()

    def test_dynamic_only_option_dispatches_to_host_mode(self):
        with patch.object(probe, "_host", return_value=0) as host, patch.object(
            sys, "argv", ["app_server_bwrap_startup_probe.py", "--dynamic-only"],
        ):
            self.assertEqual(probe.main(), 0)
        host.assert_called_once_with()

    def test_direct_host_builtin_child_option_dispatches_to_host_mode(self):
        with patch.object(probe, "_host", return_value=0) as host, patch.object(
            sys, "argv", ["app_server_bwrap_startup_probe.py", "--direct-host-builtin-child"],
        ):
            self.assertEqual(probe.main(), 0)
        host.assert_called_once_with()

    def test_direct_host_default_profile_child_option_dispatches_to_host_mode(self):
        with patch.object(probe, "_host", return_value=0) as host, patch.object(
            sys, "argv", ["app_server_bwrap_startup_probe.py", "--direct-host-default-profile-child"],
        ):
            self.assertEqual(probe.main(), 0)
        host.assert_called_once_with()

    def test_outer_default_profile_child_option_dispatches_to_host_mode(self):
        with patch.object(probe, "_host", return_value=0) as host, patch.object(
            sys, "argv", ["app_server_bwrap_startup_probe.py", "--default-profile-child"],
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
            "PWD": str(pathlib.Path.cwd()),
            "CODEX_APPLY_PATCH_PRESERVE_LINE_ENDINGS": "1",
            "CODEX_MANAGED_BY_NPM": "1",
            "CODEX_MANAGED_PACKAGE_ROOT": "/runtime/codex/node_modules/@openai/codex",
            "CODEX_SANDBOX_NETWORK_DISABLED": "1",
        }
        self.assertTrue(all(probe._child_environment_checks(safe).values()))

        unsafe = {**safe, "SUPERVISOR_TOKEN": "synthetic-only", "CODEX_MANAGED_PACKAGE_ROOT": "/tmp/private"}
        checks = probe._child_environment_checks(unsafe)
        self.assertFalse(checks["environment_allowlisted"])
        self.assertFalse(checks["ha_token_names_absent"])
        self.assertFalse(checks["codex_managed_package_root_scoped"])

        unsafe_network_marker = {**safe, "CODEX_SANDBOX_NETWORK_DISABLED": "0"}
        self.assertFalse(probe._child_environment_checks(unsafe_network_marker)["codex_network_sandbox_flag_safe"])
        unsafe_pwd = {**safe, "PWD": "/tmp/not-the-current-working-directory"}
        self.assertFalse(probe._child_environment_checks(unsafe_pwd)["working_directory_matches_pwd"])

if __name__ == "__main__":
    unittest.main()
