import unittest

from bwrap_nested_namespace_probe import (
    SAFE_ENVIRONMENT,
    _bwrap_command,
    _read_inner_report,
    capabilities_are_empty,
    mountinfo_summary,
    profile_category,
    stderr_errno,
    stderr_category,
    stderr_signature,
)


class BubblewrapDiagnosticProjectionTests(unittest.TestCase):
    def test_namespace_and_proc_failures_have_fixed_categories(self):
        self.assertEqual(
            stderr_category(b"bwrap: No permissions to create a new namespace"),
            "namespace_setup",
        )
        self.assertEqual(
            stderr_category(b"bwrap: Can't mount proc on /proc: Operation not permitted"),
            "proc_mount",
        )
        self.assertEqual(stderr_category(b"permission denied"), "permission_denied")
        self.assertEqual(stderr_category(b"private host path /tmp/private"), "other_or_unspecified")
        self.assertEqual(stderr_category(b""), "empty")

    def test_stderr_signature_projects_specific_failures_without_retaining_text(self):
        cases = (
            (
                b"bwrap: No permissions to create a new namespace, likely because the kernel "
                b"does not allow non-privileged user namespaces.",
                "user_namespace_permission_denied",
            ),
            (b"bwrap: No permissions to create new namespace.", "user_namespace_permission_denied"),
            (b"bwrap: setting up uid map: Invalid argument", "uid_map_invalid_argument"),
            (b"bwrap: setting up gid map: Invalid argument", "gid_map_invalid_argument"),
            (b"bwrap: setting up uid map: Operation not permitted", "uid_map_permission_denied"),
            (b"bwrap: setting up gid map: Permission denied", "gid_map_permission_denied"),
            (
                b"bwrap: Creating new namespace failed: nesting depth exceeded (ENOSPC)",
                "namespace_limit_exceeded",
            ),
            (
                b"bwrap: Can't mount proc on /newroot/proc: Operation not permitted",
                "proc_mount_failed",
            ),
            (b"private host path /tmp/private", "other_or_unspecified"),
            (b"", "none"),
        )
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(stderr_signature(raw), expected)

    def test_errno_projection_uses_only_fixed_errno_pairs(self):
        self.assertEqual(
            stderr_errno(b"bwrap: Can't mount proc on /proc: Operation not permitted"),
            {"name": "EPERM", "number": 1},
        )
        self.assertEqual(
            stderr_errno(b"mount: Permission denied"),
            {"name": "EACCES", "number": 13},
        )
        self.assertIsNone(stderr_errno(b"private host path /tmp/private"))

    def test_mountinfo_projection_keeps_only_fixed_proc_facts(self):
        raw = (
            "1 0 0:1 /synthetic-host-root / rw - overlay overlay "
            "rw,lowerdir=/synthetic-home/private\n"
            "2 1 0:5 / /proc rw,nosuid,nodev,noexec - proc proc rw\n"
            "3 2 0:6 /secret /proc/cmdline ro,nosuid,nodev - tmpfs /private/source ro\n"
            "4 2 0:7 / /proc/sys rw,nosuid,nodev,noexec - proc proc rw\n"
        )
        projected = mountinfo_summary(raw)
        self.assertTrue(projected["available"])
        self.assertEqual(projected["entry_count"], 4)
        self.assertEqual(projected["proc_mount_type"], "proc")
        self.assertEqual(projected["proc_submount_count"], 2)
        self.assertTrue(projected["known_proc_overmounts"]["cmdline"])
        self.assertFalse(projected["raw_mountinfo_retained"])
        serialized = str(projected)
        self.assertNotIn("/synthetic-host-root", serialized)
        self.assertNotIn("/synthetic-home/private", serialized)
        self.assertNotIn("/private/source", serialized)

    def test_unavailable_mountinfo_has_no_path_or_partial_fields(self):
        projected = mountinfo_summary(None)
        self.assertFalse(projected["available"])
        self.assertEqual(projected["proc_mount_type"], "unavailable")
        self.assertTrue(all(value is None for value in projected["known_proc_overmounts"].values()))

    def test_profile_projection_keeps_only_known_categories(self):
        self.assertEqual(profile_category("unconfined\n"), "unconfined")
        self.assertEqual(profile_category("bwrap//&unpriv_bwrap (enforce)\n"), "unpriv_bwrap")
        self.assertEqual(profile_category("private-profile /path/to/host"), "other_or_absent")
        self.assertEqual(profile_category(None), "other_or_absent")

    def test_capability_projection_reads_only_effective_capability_bitset(self):
        self.assertTrue(capabilities_are_empty("Name:\tpython\nCapEff:\t0000000000000000\n"))
        self.assertFalse(capabilities_are_empty("CapEff:\t0000000000000001\n"))
        self.assertIsNone(capabilities_are_empty("Name:\tpython\n"))
        self.assertIsNone(capabilities_are_empty(None))

    def test_command_is_unprivileged_network_isolated_and_environment_cleared(self):
        command = _bwrap_command("/usr/bin/bwrap", ["/usr/bin/true"])
        self.assertIn("--unshare-user", command)
        self.assertIn("--unshare-pid", command)
        self.assertIn("--unshare-net", command)
        self.assertIn("--unshare-ipc", command)
        self.assertIn("--unshare-uts", command)
        self.assertIn("--clearenv", command)
        self.assertIn("--cap-drop", command)
        self.assertIn("ALL", command)
        self.assertNotIn("--share-net", command)
        self.assertEqual(SAFE_ENVIRONMENT, {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"})

    def test_namespace_matrix_variants_keep_fixed_payload_and_sandbox_basics(self):
        command = _bwrap_command(
            "/usr/bin/bwrap",
            ["/usr/bin/true"],
            namespace_flags=("--unshare-user", "--unshare-pid"),
            include_proc=False,
        )
        self.assertIn("--unshare-user", command)
        self.assertIn("--unshare-pid", command)
        self.assertNotIn("--proc", command)
        self.assertIn("--clearenv", command)
        self.assertIn("--cap-drop", command)
        self.assertIn("ALL", command)
        self.assertIn("--dev", command)
        self.assertIn("--tmpfs", command)
        self.assertEqual(command[-2:], ["--", "/usr/bin/true"])

    def test_inner_report_requires_one_fixed_json_line_and_categories(self):
        valid = (
            b'{"apparmor_profile_category":"unpriv_bwrap",'
            b'"effective_capabilities_empty":true,'
            b'"mountinfo_summary":{"available":true,"entry_count":2,'
            b'"proc_mount_count":1,"proc_mount_type":"proc",'
            b'"proc_mount_read_only":false,"proc_mount_root_is_slash":true,'
            b'"proc_submount_count":0,"known_proc_overmounts":{'
            b'"cmdline":false,"kcore":false,"keys":false,"kmsg":false,'
            b'"scsi":false,"sysrq_trigger":false,"timer_list":false},'
            b'"raw_mountinfo_retained":false},'
            b'"nested_bwrap":{"exit_code":1,"timed_out":false,"stdout_bytes":0,'
            b'"stderr_bytes":44,"stderr_category":"namespace_setup",'
            b'"stderr_signature":"user_namespace_permission_denied",'
            b'"stderr_errno":{"name":"EPERM","number":1}},'
            b'"nested_variants":{'
            b'"user_only_no_proc":{"exit_code":0,"timed_out":false,"stdout_bytes":0,'
            b'"stderr_bytes":0,"stderr_category":"empty","stderr_signature":"none","stderr_errno":null},'
            b'"user_only_with_proc":{"exit_code":1,"timed_out":false,"stdout_bytes":0,'
            b'"stderr_bytes":44,"stderr_category":"proc_mount","stderr_signature":"proc_mount_failed","stderr_errno":null},'
            b'"user_pid_no_proc":{"exit_code":0,"timed_out":false,"stdout_bytes":0,'
            b'"stderr_bytes":0,"stderr_category":"empty","stderr_signature":"none","stderr_errno":null},'
            b'"user_net_no_proc":{"exit_code":0,"timed_out":false,"stdout_bytes":0,'
            b'"stderr_bytes":0,"stderr_category":"empty","stderr_signature":"none","stderr_errno":null},'
            b'"user_ipc_no_proc":{"exit_code":0,"timed_out":false,"stdout_bytes":0,'
            b'"stderr_bytes":0,"stderr_category":"empty","stderr_signature":"none","stderr_errno":null},'
            b'"user_uts_no_proc":{"exit_code":0,"timed_out":false,"stdout_bytes":0,'
            b'"stderr_bytes":0,"stderr_category":"empty","stderr_signature":"none","stderr_errno":null},'
            b'"full":{"exit_code":1,"timed_out":false,"stdout_bytes":0,'
            b'"stderr_bytes":44,"stderr_category":"namespace_setup",'
            b'"stderr_signature":"user_namespace_permission_denied",'
            b'"stderr_errno":{"name":"EPERM","number":1}}}}\n'
        )
        projected = _read_inner_report(valid)
        self.assertIsNotNone(projected)
        self.assertEqual(projected["apparmor_profile_category"], "unpriv_bwrap")
        self.assertTrue(projected["mountinfo_summary"]["available"])
        self.assertEqual(len(projected["nested_variants"]), 7)
        self.assertIsNone(_read_inner_report(b"/private/path\n"))
        self.assertIsNone(
            _read_inner_report(valid.replace(
                b'"user_namespace_permission_denied"', b'"/private/host-path"',
            ))
        )
        self.assertIsNone(_read_inner_report(valid.replace(b'"number":1', b'"number":true')))
        self.assertIsNone(_read_inner_report(valid + valid))


if __name__ == "__main__":
    unittest.main()
