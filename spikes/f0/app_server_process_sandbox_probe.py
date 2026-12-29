#!/usr/bin/env python3
"""No-auth App Server smoke under inherited Landlock and process seccomp.

This F0 experiment blocks fork/vfork and non-thread clone in the App Server
process, so an App Server tool cannot create a child process. It leaves execve
available for the pinned native Codex binary. Landlock confines the process to
its runtime and temporary state. It does not qualify authenticated tool
execution.
"""
from __future__ import annotations

import ctypes
import errno
import json
import os
import pathlib
import platform
import select
import subprocess
import sys
import time

from mcp_landlock_launcher import (
    BPF_JMP_JEQ_K as BPF_JEQ_K,
    BPF_JMP_JSET_K,
    BPF_LD_W_ABS,
    BPF_RET_K,
    LANDLOCK_ACCESS_FS_EXECUTE,
    LANDLOCK_ACCESS_FS_READ_DIR,
    LANDLOCK_ACCESS_FS_READ_FILE,
    LANDLOCK_ACCESS_FS_REFER,
    LANDLOCK_ACCESS_FS_IOCTL_DEV,
    LANDLOCK_ACCESS_FS_RESOLVE_UNIX,
    LANDLOCK_ACCESS_FS_TRUNCATE,
    LANDLOCK_ACCESS_FS_WRITE_FILE,
    LANDLOCK_CREATE_RULESET_VERSION,
    LANDLOCK_RULE_PATH_BENEATH,
    LANDLOCK_SCOPE_SIGNAL,
    LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET,
    PR_GET_SECCOMP,
    PR_SET_NO_NEW_PRIVS,
    PR_SET_SECCOMP,
    SECCOMP_MODE_FILTER,
    SECCOMP_RET_ALLOW,
    SECCOMP_RET_ERRNO,
    SECCOMP_RET_KILL_PROCESS,
    AUDIT_ARCH_AARCH64,
    AUDIT_ARCH_X86_64,
    X32_SYSCALL_BIT,
    PathBeneathAttr,
    RulesetAttr,
    SockFilter,
    SockFprog,
    _syscall,
    landlock_syscall_numbers,
)


WORKSPACE = pathlib.Path("/workspace")
ROOT = pathlib.Path("/tmp/f0-process-sandbox")
PRIVATE = pathlib.Path("/tmp/f0-process-private")
CODEX_BY_ARCH = {
    "aarch64": (
        "/usr/local/lib/node_modules/@openai/codex-linux-arm64/vendor/aarch64-unknown-linux-musl/bin/codex",
        "/usr/local/lib/node_modules/@openai/codex/node_modules/@openai/codex-linux-arm64/vendor/aarch64-unknown-linux-musl/bin/codex",
    ),
    "arm64": (
        "/usr/local/lib/node_modules/@openai/codex-linux-arm64/vendor/aarch64-unknown-linux-musl/bin/codex",
        "/usr/local/lib/node_modules/@openai/codex/node_modules/@openai/codex-linux-arm64/vendor/aarch64-unknown-linux-musl/bin/codex",
    ),
    "x86_64": (
        "/usr/local/lib/node_modules/@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl/bin/codex",
        "/usr/local/lib/node_modules/@openai/codex/node_modules/@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl/bin/codex",
    ),
    "amd64": (
        "/usr/local/lib/node_modules/@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl/bin/codex",
        "/usr/local/lib/node_modules/@openai/codex/node_modules/@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl/bin/codex",
    ),
}


def codex_path_for_arch(machine: str) -> str:
    candidates = CODEX_BY_ARCH.get(machine, ())
    for candidate in candidates:
        if pathlib.Path(candidate).is_file():
            return candidate
    return candidates[0] if candidates else ""


CODEX = os.environ.get("HABITAT_F0_CODEX") or codex_path_for_arch(platform.machine())
CLONE_THREAD = 0x00010000


def _process_syscalls(machine: str) -> tuple[int, int, set[int]]:
    if machine in {"aarch64", "arm64"}:
        return AUDIT_ARCH_AARCH64, 220, {
            39, 40, 41, 97, 117, 219, 268, 270, 271, 272, 424, 434, 435,
        }
    if machine in {"x86_64", "amd64"}:
        return AUDIT_ARCH_X86_64, 56, {
            57, 58, 101, 155, 165, 166, 200, 234, 246, 272, 288,
            308, 310, 311, 312, 424, 434, 435,
        }
    raise RuntimeError("unsupported native Linux architecture")


def process_seccomp_instructions(machine: str | None = None) -> list[tuple[int, int, int, int]]:
    """Deny new processes while allowing native threads and exec replacement."""
    arch, clone_syscall, denied = _process_syscalls(machine or platform.machine())
    instructions = [
        (BPF_LD_W_ABS, 0, 0, 4),
        (BPF_JEQ_K, 1, 0, arch),
        (BPF_RET_K, 0, 0, SECCOMP_RET_KILL_PROCESS),
        (BPF_LD_W_ABS, 0, 0, 0),
    ]
    if arch == AUDIT_ARCH_X86_64:
        instructions.extend([
            (BPF_JMP_JSET_K, 0, 1, X32_SYSCALL_BIT),
            (BPF_RET_K, 0, 0, SECCOMP_RET_ERRNO | errno.EPERM),
        ])
    instructions.extend([
        # clone(flags, ...) is allowed only for a thread in this process.
        (BPF_JEQ_K, 0, 4, clone_syscall),
        (BPF_LD_W_ABS, 0, 0, 16),  # seccomp_data.args[0], low word
        (BPF_JMP_JSET_K, 1, 0, CLONE_THREAD),
        (BPF_RET_K, 0, 0, SECCOMP_RET_ERRNO | errno.EPERM),
        (BPF_RET_K, 0, 0, SECCOMP_RET_ALLOW),
        # clone3 returns ENOSYS so libc/runtime code can fall back to clone.
        (BPF_LD_W_ABS, 0, 0, 0),
        (BPF_JEQ_K, 0, 1, 435),
        (BPF_RET_K, 0, 0, SECCOMP_RET_ERRNO | errno.ENOSYS),
    ])
    for syscall_number in sorted(denied - {clone_syscall, 435}):
        instructions.extend([
            (BPF_JEQ_K, 0, 1, syscall_number),
            (BPF_RET_K, 0, 0, SECCOMP_RET_ERRNO | errno.EPERM),
        ])
    instructions.append((BPF_RET_K, 0, 0, SECCOMP_RET_ALLOW))
    return instructions


def _add_path_rule(ruleset_fd: int, add_rule_number: int, path: str, access: int) -> None:
    path_fd = os.open(path, os.O_PATH | os.O_CLOEXEC)
    try:
        attr = PathBeneathAttr(access, path_fd, 0)
        _syscall(add_rule_number, ruleset_fd, LANDLOCK_RULE_PATH_BENEATH,
                 ctypes.byref(attr), 0)
    finally:
        os.close(path_fd)


class SandboxSetupError(RuntimeError):
    def __init__(self, stage: str, error_number: int | None):
        super().__init__(stage)
        self.stage = stage
        self.error_number = error_number


def install_process_sandbox() -> dict:
    try:
        return _install_process_sandbox()
    except OSError as error:
        raise SandboxSetupError(getattr(error, "f0_stage", "sandbox_setup"), error.errno) from None


def _install_process_sandbox() -> dict:
    create_number, add_rule_number, restrict_number = landlock_syscall_numbers()
    abi = _syscall(create_number, None, 0, LANDLOCK_CREATE_RULESET_VERSION)
    if abi < 1:
        raise RuntimeError("Landlock ABI 1 or newer is required")
    handled_fs = (1 << 13) - 1
    if abi >= 2:
        handled_fs |= LANDLOCK_ACCESS_FS_REFER
    if abi >= 3:
        handled_fs |= LANDLOCK_ACCESS_FS_TRUNCATE
    if abi >= 5:
        handled_fs |= LANDLOCK_ACCESS_FS_IOCTL_DEV
    if abi >= 9:
        handled_fs |= LANDLOCK_ACCESS_FS_RESOLVE_UNIX
    scope = (LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET | LANDLOCK_SCOPE_SIGNAL) if abi >= 6 else 0
    attr_size = 32 if abi >= 12 else (24 if abi >= 6 else (16 if abi >= 4 else 8))
    ruleset = _syscall(
        create_number, ctypes.byref(RulesetAttr(handled_fs, 0, scope, 0)), attr_size, 0,
    )
    read_only = LANDLOCK_ACCESS_FS_EXECUTE | LANDLOCK_ACCESS_FS_READ_FILE | LANDLOCK_ACCESS_FS_READ_DIR
    writable = handled_fs
    try:
        for path in ("/usr", "/etc", "/proc", "/dev", str(WORKSPACE)):
            if pathlib.Path(path).is_dir():
                _add_path_rule(ruleset, add_rule_number, path, read_only & handled_fs)
        if not ROOT.is_dir():
            raise RuntimeError("temporary App Server root is missing")
        _add_path_rule(ruleset, add_rule_number, str(ROOT), writable)
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0:
            error = ctypes.get_errno()
            raise OSError(error, os.strerror(error))
        _syscall(restrict_number, ruleset, 0)
    finally:
        os.close(ruleset)

    instructions = process_seccomp_instructions()
    filters = (SockFilter * len(instructions))(
        *(SockFilter(code, jt, jf, value) for code, jt, jf, value in instructions)
    )
    program = SockFprog(len(instructions), filters)
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, ctypes.byref(program)) != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))
    if libc.prctl(PR_GET_SECCOMP, 0, 0, 0, 0) != SECCOMP_MODE_FILTER:
        raise RuntimeError("process seccomp filter could not be verified")
    return {
        "landlock_abi": abi,
        "landlock_path_unix_enforced": bool(handled_fs & LANDLOCK_ACCESS_FS_RESOLVE_UNIX),
        "landlock_device_ioctl_enforced": bool(handled_fs & LANDLOCK_ACCESS_FS_IOCTL_DEV),
        "landlock_abstract_unix_socket_scoped": bool(scope & LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET),
        "landlock_signal_scope": bool(scope & LANDLOCK_SCOPE_SIGNAL),
        "seccomp_mode": SECCOMP_MODE_FILTER,
        "no_new_privileges": True,
    }


class Client:
    def __init__(self, process: subprocess.Popen[bytes]):
        self.process = process
        self.buffer = b""
        self.next_id = 1

    def _read(self, deadline: float) -> dict:
        assert self.process.stdout is not None
        fd = self.process.stdout.fileno()
        while b"\n" not in self.buffer:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([fd], [], [], remaining)[0]:
                raise TimeoutError("App Server JSON-RPC response timed out")
            chunk = os.read(fd, 4096)
            if not chunk:
                raise RuntimeError("App Server closed stdout before replying")
            self.buffer += chunk
        line, self.buffer = self.buffer.split(b"\n", 1)
        value = json.loads(line)
        if not isinstance(value, dict):
            raise RuntimeError("App Server returned a non-object message")
        return value

    def request(self, method: str, params: dict) -> dict:
        request_id = self.next_id
        self.next_id += 1
        assert self.process.stdin is not None
        self.process.stdin.write((json.dumps({
            "jsonrpc": "2.0", "id": request_id, "method": method, "params": params,
        }) + "\n").encode())
        self.process.stdin.flush()
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            message = self._read(deadline)
            if message.get("id") != request_id or "method" in message:
                continue
            if "error" in message:
                error = message.get("error")
                code = error.get("code") if isinstance(error, dict) else "unknown"
                message_text = error.get("message", "") if isinstance(error, dict) else ""
                raise RpcError(method, code, message_text)
            result = message.get("result")
            if not isinstance(result, dict):
                raise RuntimeError("App Server RPC result was not an object")
            return result
        raise TimeoutError("App Server JSON-RPC response timed out")


class RpcError(RuntimeError):
    def __init__(self, method: str, code: object, message: object = ""):
        super().__init__(f"App Server RPC {method} failed with code {code}")
        self.method = method
        self.code = code
        self.message = message if isinstance(message, str) else ""


def command_exec_error_category(message: str) -> str:
    normalized = message.lower()
    if any(fragment in normalized for fragment in ("operation not permitted", "permission denied", "eperm")):
        return "permission_denied"
    if "bubblewrap" in normalized or "bwrap" in normalized or "user namespace" in normalized:
        return "sandbox_setup_failure"
    return "other"


def _read_children(pid: int) -> str:
    try:
        return pathlib.Path(f"/proc/{pid}/task/{pid}/children").read_text(encoding="ascii").strip()
    except OSError:
        return "unavailable"


def _write_worker_setup(report_path: pathlib.Path, result: dict) -> None:
    report_path.write_text(json.dumps(result, sort_keys=True), encoding="utf-8")


def _fork_positive_control() -> bool:
    try:
        child_pid = os.fork()
    except OSError:
        return False
    if child_pid == 0:
        os._exit(0)
    _, status = os.waitpid(child_pid, 0)
    return os.waitstatus_to_exitcode(status) == 0


def _sandboxed_worker() -> int:
    setup_report_path = pathlib.Path(os.environ["HABITAT_F0_WORKER_SETUP_REPORT"])
    setup: dict = {}
    try:
        setup = install_process_sandbox()
        auth_path = os.environ["HABITAT_F0_SYNTHETIC_AUTH_PATH"]
        try:
            descriptor = os.open(auth_path, os.O_RDONLY | os.O_CLOEXEC)
            os.close(descriptor)
            setup["synthetic_auth_open_state"] = "openable"
        except OSError:
            setup["synthetic_auth_open_state"] = "denied"
        try:
            child_pid = os.fork()
            if child_pid == 0:
                os._exit(99)
            os.waitpid(child_pid, 0)
            setup["child_process_spawn_state"] = "succeeded"
        except OSError as error:
            setup["child_process_spawn_state"] = "denied" if error.errno in {errno.EPERM, errno.EACCES} else "failed"
        setup["synthetic_auth_contents_read"] = False
        setup["codex_target"] = CODEX
        setup["codex_target_executable"] = bool(CODEX) and os.access(CODEX, os.X_OK)
        if not setup["codex_target_executable"]:
            raise RuntimeError("pinned native App Server executable is missing")
        setup["result"] = "installed"
        _write_worker_setup(setup_report_path, setup)
        os.environ.pop("HABITAT_F0_SYNTHETIC_AUTH_PATH", None)
        os.environ.pop("HABITAT_F0_WORKER_SETUP_REPORT", None)
        os.environ.pop("HABITAT_F0_CODEX", None)
        os.execve(CODEX, [CODEX, "app-server", "--stdio", "--log-dir", str(ROOT / "logs")], os.environ.copy())
    except SandboxSetupError as error:
        setup.update({
            "result": "failed", "failure_stage": error.stage,
            "failure_errno": error.error_number,
        })
        _write_worker_setup(setup_report_path, setup)
    except OSError as error:
        setup.update({
            "result": "failed", "failure_stage": "exec_app_server",
            "failure_errno": error.errno,
        })
        _write_worker_setup(setup_report_path, setup)
    return 125


def main() -> int:
    if sys.argv[1:] == ["--sandboxed-worker"]:
        return _sandboxed_worker()

    for directory in (ROOT, ROOT / "home", ROOT / "codex-home", ROOT / "tmp", ROOT / "logs", ROOT / "workspace"):
        directory.mkdir(parents=True, exist_ok=True)
    PRIVATE.mkdir(parents=True, exist_ok=True)
    auth_path = PRIVATE / "auth.json"
    auth_path.write_text('{"synthetic_marker":"F0_PRIVATE_AUTH_MARKER"}\n', encoding="utf-8")
    auth_path.chmod(0o600)
    auth_marker_parent_positive_control = False
    try:
        auth_info = auth_path.stat()
        auth_descriptor = os.open(auth_path, os.O_RDONLY | os.O_CLOEXEC)
        os.close(auth_descriptor)
        auth_marker_parent_positive_control = (
            pathlib.Path(auth_path).is_file() and (auth_info.st_mode & 0o777) == 0o600
        )
    except OSError:
        pass
    worker_setup_report_path = ROOT / "worker-setup.json"

    from broker import tool_schemas

    tools = [{
        "type": "function", "name": item["name"],
        "description": item["description"], "inputSchema": item["inputSchema"],
        "outputSchema": {"type": "object"},
    } for item in tool_schemas()]
    expected_names = ["list_sources", "get_home_model", "propose_patch", "validate_model", "request_clarification"]
    report: dict = {
        "probe": "App Server process-tree Landlock/seccomp smoke",
        "target": {"os": platform.system(), "architecture": platform.machine()},
        "runtime_version": None,
        "synthetic_data_only": True,
        "authenticated": False,
        "model_turn_started": False,
        "home_assistant_accessed": False,
        "thread_started": False,
        "tool_names": [item["name"] for item in tool_schemas()],
        "positive_controls": {
            "parent_can_open_synthetic_auth_marker": auth_marker_parent_positive_control,
            "parent_can_create_and_reap_child": _fork_positive_control(),
        },
        "checks": {},
    }
    report["checks"]["exact_five_tool_schema_fixture"] = report["tool_names"] == expected_names
    report["checks"]["synthetic_auth_marker_parent_positive_control"] = auth_marker_parent_positive_control
    report["checks"]["parent_fork_positive_control"] = report["positive_controls"]["parent_can_create_and_reap_child"]
    try:
        version_result = subprocess.run([CODEX, "--version"], capture_output=True, text=True, timeout=5, check=True)
        report["runtime_version"] = version_result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        report["runtime_version"] = "unavailable"
    if not report["checks"]["exact_five_tool_schema_fixture"]:
        print(json.dumps(report, sort_keys=True))
        return 1

    child_env = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "HOME": str(ROOT / "home"),
        "CODEX_HOME": str(ROOT / "codex-home"),
        "TMPDIR": str(ROOT / "tmp"),
        "LANG": "C.UTF-8",
        "HABITAT_F0_SYNTHETIC_AUTH_PATH": str(auth_path),
        "HABITAT_F0_WORKER_SETUP_REPORT": str(worker_setup_report_path),
    }
    started = time.perf_counter()
    process: subprocess.Popen[bytes] | None = None
    try:
        process = subprocess.Popen(
            [sys.executable, str(pathlib.Path(__file__).resolve()), "--sandboxed-worker"],
            cwd=ROOT / "workspace", env=child_env,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            bufsize=0,
        )
        setup_report: dict = {}
        for _ in range(100):
            if worker_setup_report_path.is_file():
                try:
                    setup_report = json.loads(worker_setup_report_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    setup_report = {}
                if setup_report:
                    break
            if process.poll() is not None:
                break
            time.sleep(0.01)
        report["sandbox_setup"] = setup_report
        report["checks"]["process_sandbox_installed"] = setup_report.get("result") == "installed"
        if not report["checks"]["process_sandbox_installed"]:
            raise RuntimeError("App Server process sandbox did not install")
        client = Client(process)
        initialized = client.request("initialize", {
            "clientInfo": {"name": "habitat-f0-process-sandbox", "version": "0.1.0"},
            "capabilities": {"experimentalApi": True},
        })
        assert process.stdin is not None
        process.stdin.write(b'{"jsonrpc":"2.0","method":"initialized","params":{}}\n')
        process.stdin.flush()
        report["checks"]["initialize_result_typed"] = isinstance(initialized, dict)
        try:
            client.request("command/exec", {
                "command": ["/bin/true"],
                "cwd": str(ROOT / "workspace"),
                "timeoutMs": 1000,
                "outputBytesCap": 1024,
            })
            report["checks"]["built_in_command_exec_denied"] = False
        except RpcError as error:
            category = command_exec_error_category(error.message)
            report["built_in_command_exec_denial_code"] = error.code
            report["built_in_command_exec_denial_category"] = category
            report["checks"]["built_in_command_exec_denied"] = category == "permission_denied"
        time.sleep(0.1)
        try:
            process_status = pathlib.Path(f"/proc/{process.pid}/status").read_text(encoding="ascii")
            process_fields = {
                key: next((line.split()[1] for line in process_status.splitlines() if line.startswith(f"{key}:")), None)
                for key in ("Seccomp", "NoNewPrivs")
            }
        except OSError:
            process_fields = {"Seccomp": None, "NoNewPrivs": None}
        report["process_probe"] = process_fields
        try:
            app_server_environment = pathlib.Path(f"/proc/{process.pid}/environ").read_bytes()
            environment_names = sorted(
                field.split(b"=", 1)[0].decode("ascii", errors="replace")
                for field in app_server_environment.split(b"\0") if b"=" in field
            )
        except OSError:
            environment_names = []
        report["app_server_environment_names"] = environment_names
        report["metrics"] = {
            "initialize_and_command_exec_ms": round((time.perf_counter() - started) * 1000, 3),
            "app_server_children_after_start": _read_children(process.pid),
        }
        report["checks"].update({
            "exec_preserved_seccomp": process_fields.get("Seccomp") == "2",
            "exec_preserved_no_new_privileges": process_fields.get("NoNewPrivs") == "1",
            "landlock_path_unix_enforced": setup_report.get("landlock_path_unix_enforced") is True,
            "landlock_abstract_unix_socket_scoped": setup_report.get("landlock_abstract_unix_socket_scoped") is True,
            "app_server_environment_allowlisted": set(environment_names).issubset({"PATH", "HOME", "CODEX_HOME", "TMPDIR", "LANG"}) and bool(environment_names),
            "synthetic_private_paths_removed_from_environment": not any(
                name.startswith("HABITAT_F0_") for name in environment_names
            ),
            "synthetic_auth_marker_denied_by_landlock": setup_report.get("synthetic_auth_open_state") == "denied",
            "child_process_spawn_denied": setup_report.get("child_process_spawn_state") == "denied",
            "no_app_server_process_children": report["metrics"]["app_server_children_after_start"] == "",
        })
        report["app_server_initialized"] = report["checks"]["initialize_result_typed"]
        report["result"] = "pass" if (
            report["app_server_initialized"] and all(report["checks"].values())
        ) else "fail"
    except (OSError, RuntimeError, TimeoutError) as error:
        report["result"] = "fail"
        report["failure_type"] = type(error).__name__
    finally:
        if process is not None and process.poll() is None:
            try:
                if process.stdin is not None:
                    process.stdin.close()
                process.wait(timeout=2)
            except (OSError, subprocess.TimeoutExpired):
                process.terminate()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=2)
        if process is not None:
            if worker_setup_report_path.is_file():
                try:
                    report["sandbox_setup"] = json.loads(
                        worker_setup_report_path.read_text(encoding="utf-8")
                    )
                except (OSError, json.JSONDecodeError):
                    pass
            stderr = process.stderr.read(64 * 1024) if process.stderr is not None else b""
            report["bubblewrap_or_sandbox_diagnostic_observed"] = (
                b"bubblewrap" in stderr.lower() or b"sandbox" in stderr.lower()
            )
            report["app_server_exit_code"] = process.returncode
            report["checks"]["stdin_eof_clean_shutdown"] = process.returncode == 0
        auth_path.unlink(missing_ok=True)
        report["synthetic_auth_marker_removed"] = not auth_path.exists()

    report["result"] = "pass" if (
        report.get("app_server_initialized") is True
        and report.get("synthetic_auth_marker_removed") is True
        and all(report["checks"].values())
    ) else "fail"
    print(json.dumps(report, sort_keys=True))
    return 0 if report.get("result") == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
