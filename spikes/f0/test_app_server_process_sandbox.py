from __future__ import annotations

import unittest

import app_server_process_sandbox_probe as sandbox


class AppServerProcessSandboxTests(unittest.TestCase):
    def test_locked_stable_runtime_path_is_first_for_each_architecture(self):
        self.assertEqual(
            sandbox.codex_path_for_arch("aarch64"),
            "/usr/local/lib/node_modules/@openai/codex-linux-arm64/vendor/aarch64-unknown-linux-musl/bin/codex",
        )
        self.assertEqual(
            sandbox.codex_path_for_arch("x86_64"),
            "/usr/local/lib/node_modules/@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl/bin/codex",
        )
        self.assertEqual(sandbox.codex_path_for_arch("unknown"), "")

    def test_native_architecture_guard_fails_closed(self):
        instructions = sandbox.process_seccomp_instructions("aarch64")
        self.assertEqual(instructions[0], (sandbox.BPF_LD_W_ABS, 0, 0, 4))
        self.assertEqual(instructions[2][3], sandbox.SECCOMP_RET_KILL_PROCESS)
        with self.assertRaises(RuntimeError):
            sandbox.process_seccomp_instructions("unsupported")

    def test_process_clone_requires_clone_thread_flag(self):
        for machine, clone_syscall in (("aarch64", 220), ("x86_64", 56)):
            instructions = sandbox.process_seccomp_instructions(machine)
            self.assertIn((sandbox.BPF_JEQ_K, 0, 4, clone_syscall), instructions)
            self.assertIn((sandbox.BPF_JMP_JSET_K, 1, 0, sandbox.CLONE_THREAD), instructions)
            self.assertIn((sandbox.BPF_RET_K, 0, 0, sandbox.SECCOMP_RET_ERRNO | 1), instructions)

    def test_clone3_and_process_vm_apis_are_denied_but_exec_replacement_remains(self):
        arm_arch, arm_clone, arm_denied = sandbox._process_syscalls("aarch64")
        x86_arch, x86_clone, x86_denied = sandbox._process_syscalls("x86_64")
        self.assertEqual(arm_arch, sandbox.AUDIT_ARCH_AARCH64)
        self.assertEqual(x86_arch, sandbox.AUDIT_ARCH_X86_64)
        self.assertEqual((arm_clone, x86_clone), (220, 56))
        self.assertTrue({435, 270, 271, 272}.issubset(arm_denied))
        self.assertTrue({57, 58, 435, 310, 311, 312}.issubset(x86_denied))
        self.assertNotIn(221, arm_denied)  # execve replaces this process; it cannot fork.
        self.assertNotIn(59, x86_denied)

    def test_rpc_error_does_not_echo_message_in_exception_text(self):
        error = sandbox.RpcError("command/exec", -32603, "operation not permitted")
        self.assertEqual(error.method, "command/exec")
        self.assertEqual(error.code, -32603)
        self.assertEqual(error.message, "operation not permitted")
        self.assertEqual(str(error), "App Server RPC command/exec failed with code -32603")

    def test_command_exec_error_category_discards_message_text(self):
        self.assertEqual(sandbox.command_exec_error_category("operation not permitted"), "permission_denied")
        self.assertEqual(sandbox.command_exec_error_category("bubblewrap user namespace unavailable"), "sandbox_setup_failure")
        self.assertEqual(sandbox.command_exec_error_category("unexpected response"), "other")


if __name__ == "__main__":
    unittest.main()
