#!/usr/bin/env python3
"""Fail-closed Linux Landlock/seccomp wrapper for the synthetic MCP child spike.

This is an experimental F0 probe, not a production sandbox. It runs the target
in the current process after stacking an unprivileged Landlock ruleset and a
seccomp filter. It intentionally supports only native 64-bit ARM and x86 Linux.
"""
from __future__ import annotations

import ctypes
import errno
import json
import os
import platform
import runpy
import socket
import stat
import sys
import sysconfig
from pathlib import Path
from urllib.parse import urlsplit


LANDLOCK_CREATE_RULESET_VERSION = 1
LANDLOCK_RULE_PATH_BENEATH = 1
LANDLOCK_ACCESS_FS_EXECUTE = 1 << 0
LANDLOCK_ACCESS_FS_WRITE_FILE = 1 << 1
LANDLOCK_ACCESS_FS_READ_FILE = 1 << 2
LANDLOCK_ACCESS_FS_READ_DIR = 1 << 3
LANDLOCK_ACCESS_FS_REMOVE_DIR = 1 << 4
LANDLOCK_ACCESS_FS_REMOVE_FILE = 1 << 5
LANDLOCK_ACCESS_FS_MAKE_CHAR = 1 << 6
LANDLOCK_ACCESS_FS_MAKE_DIR = 1 << 7
LANDLOCK_ACCESS_FS_MAKE_REG = 1 << 8
LANDLOCK_ACCESS_FS_MAKE_SOCK = 1 << 9
LANDLOCK_ACCESS_FS_MAKE_FIFO = 1 << 10
LANDLOCK_ACCESS_FS_MAKE_BLOCK = 1 << 11
LANDLOCK_ACCESS_FS_MAKE_SYM = 1 << 12
LANDLOCK_ACCESS_FS_REFER = 1 << 13
LANDLOCK_ACCESS_FS_TRUNCATE = 1 << 14
LANDLOCK_ACCESS_FS_IOCTL_DEV = 1 << 15
LANDLOCK_ACCESS_FS_RESOLVE_UNIX = 1 << 16
LANDLOCK_ACCESS_NET_BIND_TCP = 1 << 0
LANDLOCK_ACCESS_NET_CONNECT_TCP = 1 << 1
LANDLOCK_ACCESS_NET_BIND_UDP = 1 << 2
LANDLOCK_ACCESS_NET_CONNECT_SEND_UDP = 1 << 3
LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET = 1 << 0
LANDLOCK_SCOPE_SIGNAL = 1 << 1

PR_SET_NO_NEW_PRIVS = 38
PR_SET_SECCOMP = 22
PR_GET_SECCOMP = 21
SECCOMP_MODE_FILTER = 2
SECCOMP_RET_KILL_PROCESS = 0x80000000
SECCOMP_RET_ERRNO = 0x00050000
SECCOMP_RET_ALLOW = 0x7FFF0000
BPF_LD_W_ABS = 0x20
BPF_JMP_JEQ_K = 0x15
BPF_JMP_JSET_K = 0x45
BPF_RET_K = 0x06
AUDIT_ARCH_AARCH64 = 0xC00000B7
AUDIT_ARCH_X86_64 = 0xC000003E
X32_SYSCALL_BIT = 0x40000000

FS_ALL_ABI1 = (1 << 13) - 1


class RulesetAttr(ctypes.Structure):
    _fields_ = [
        ("handled_access_fs", ctypes.c_uint64),
        ("handled_access_net", ctypes.c_uint64),
        ("scoped", ctypes.c_uint64),
        ("handled_permissions", ctypes.c_uint64),
    ]


class PathBeneathAttr(ctypes.Structure):
    _fields_ = [
        ("allowed_access", ctypes.c_uint64),
        ("parent_fd", ctypes.c_int32),
        ("reserved", ctypes.c_uint32),
    ]


class SockFilter(ctypes.Structure):
    _fields_ = [
        ("code", ctypes.c_uint16),
        ("jt", ctypes.c_uint8),
        ("jf", ctypes.c_uint8),
        ("k", ctypes.c_uint32),
    ]


class SockFprog(ctypes.Structure):
    _fields_ = [("length", ctypes.c_uint16), ("filter", ctypes.POINTER(SockFilter))]


def _syscall(number: int, *args: object) -> int:
    libc = ctypes.CDLL(None, use_errno=True)
    result = libc.syscall(number, *args)
    if result < 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))
    return int(result)


def landlock_syscall_numbers(machine: str | None = None) -> tuple[int, int, int]:
    architecture = machine or platform.machine()
    if architecture not in {"aarch64", "arm64", "x86_64", "amd64"}:
        raise RuntimeError(f"unsupported Linux architecture: {architecture}")
    # Linux generic syscall numbers are shared by these native 64-bit ABIs.
    return 444, 445, 446


def seccomp_syscall_numbers(machine: str | None = None) -> tuple[int, set[int]]:
    architecture = machine or platform.machine()
    if architecture in {"aarch64", "arm64"}:
        audit_arch = AUDIT_ARCH_AARCH64
        denied = {
            19,  # eventfd2
            97,  # unshare
            39, 40, 41,  # umount2, mount, pivot_root
            104, 105, 106,  # kexec_load, init_module, delete_module
            117,  # ptrace
            129, 130, 131,  # kill, tkill, tgkill
            180, 181, 182, 183, 184, 185,  # POSIX message queues
            186, 187, 188, 189,  # System V message queues
            190, 191, 192, 193,  # System V semaphores
            194, 195, 196, 197,  # System V shared memory
            198, 199, 200, 201, 202, 203,  # socket, socketpair, bind, listen, accept, connect
            204, 205, 206, 207, 208, 209, 210, 211, 212,  # socket options and message I/O
            268,  # setns
            220,  # clone
            221,  # execve
            217, 218, 219,  # add_key, request_key, keyctl
            242, 243,  # accept4, recvmmsg
            269, 270, 271,  # sendmmsg, process_vm_readv, process_vm_writev
            272, 273,  # kcmp, finit_module
            280, 281, 282, 283, 284,  # bpf, execveat, userfaultfd, membarrier, mlock2
            241,  # perf_event_open
            424, 425, 426, 427, 428, 429, 430, 431, 432, 433,  # signals, io_uring, mount API
            434, 438, 440, 442,  # pidfd, process_madvise, mount_setattr
            294,  # kexec_file_load
            435,  # clone3
        }
    elif architecture in {"x86_64", "amd64"}:
        audit_arch = AUDIT_ARCH_X86_64
        denied = {
            41, 42, 43, 44, 45, 46, 47, 48, 49, 50,
            51, 52, 53, 54, 55,  # complete x86_64 socket syscall family
            56, 57, 58, 59,  # clone, fork, vfork, execve
            101,  # ptrace
            155, 165, 166,  # pivot_root, mount, umount2
            175, 176,  # init_module, delete_module
            29, 30, 31, 64, 65, 66, 67, 68, 69, 70, 71,  # System V IPC
            62, 200, 234,  # kill, tkill, tgkill
            272, 288,  # unshare, accept4
            240, 241, 242, 243, 244, 245,  # POSIX message queues
            248, 249, 250,  # keyring IPC
            284, 290, 298,  # eventfd, eventfd2, perf_event_open
            302, 303, 304,  # prlimit64, name_to_handle_at, open_by_handle_at
            308, 310, 311,  # setns, process_vm_readv, process_vm_writev
            246, 313, 320,  # kexec_load, finit_module, kexec_file_load
            321, 323, 324, 325,  # bpf, userfaultfd, membarrier, mlock2
            322,  # execveat
            299, 307,  # recvmmsg, sendmmsg
            424, 425, 426, 427, 428, 429, 430, 431, 432, 433,  # signal, io_uring, and mount API
            434, 438, 440, 442,  # pidfd, process_madvise, mount_setattr
            435,  # clone3
        }
    else:
        raise RuntimeError(f"unsupported Linux architecture: {architecture}")
    return audit_arch, denied


def seccomp_filter_instructions(machine: str | None = None) -> list[tuple[int, int, int, int]]:
    audit_arch, denied = seccomp_syscall_numbers(machine)
    instructions = [
        (BPF_LD_W_ABS, 0, 0, 4),
        (BPF_JMP_JEQ_K, 1, 0, audit_arch),
        (BPF_RET_K, 0, 0, SECCOMP_RET_KILL_PROCESS),
        (BPF_LD_W_ABS, 0, 0, 0),
    ]
    if audit_arch == AUDIT_ARCH_X86_64:
        instructions.extend([
            (BPF_JMP_JSET_K, 0, 1, X32_SYSCALL_BIT),
            (BPF_RET_K, 0, 0, SECCOMP_RET_ERRNO | errno.EPERM),
        ])
    for syscall_number in sorted(denied):
        instructions.extend([
            (BPF_JMP_JEQ_K, 0, 1, syscall_number),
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


def install_child_sandbox(workspace: str, report_path: str) -> int:
    create_number, add_rule_number, restrict_number = landlock_syscall_numbers()
    abi = _syscall(create_number, None, 0, LANDLOCK_CREATE_RULESET_VERSION)
    if abi < 1:
        raise RuntimeError(f"Landlock ABI {abi} is unavailable")

    fs_handled = FS_ALL_ABI1
    if abi >= 2:
        fs_handled |= LANDLOCK_ACCESS_FS_REFER
    if abi >= 3:
        fs_handled |= LANDLOCK_ACCESS_FS_TRUNCATE
    if abi >= 5:
        fs_handled |= LANDLOCK_ACCESS_FS_IOCTL_DEV
    # ABI 9 adds filesystem path resolution controls for pathname Unix sockets.
    # On earlier ABIs, the seccomp policy below still denies socket(), connect(),
    # and the remaining socket syscalls before the target starts. The wrapper
    # also closes inherited descriptors above stdio before installing policy.
    if abi >= 9:
        fs_handled |= LANDLOCK_ACCESS_FS_RESOLVE_UNIX
    net_handled = 0
    if abi >= 4:
        net_handled |= LANDLOCK_ACCESS_NET_BIND_TCP | LANDLOCK_ACCESS_NET_CONNECT_TCP
    if abi >= 10:
        net_handled |= LANDLOCK_ACCESS_NET_BIND_UDP | LANDLOCK_ACCESS_NET_CONNECT_SEND_UDP
    scoped = 0
    if abi >= 6:
        scoped |= LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET | LANDLOCK_SCOPE_SIGNAL

    attr = RulesetAttr(fs_handled, net_handled, scoped, 0)
    attr_size = 32 if abi >= 12 else (24 if abi >= 6 else (16 if abi >= 4 else 8))
    ruleset_fd = _syscall(create_number, ctypes.byref(attr), attr_size, 0)
    read_access = LANDLOCK_ACCESS_FS_EXECUTE | LANDLOCK_ACCESS_FS_READ_FILE | LANDLOCK_ACCESS_FS_READ_DIR
    try:
        python_paths = sysconfig.get_paths()
        read_roots = {
            "/usr",
            str(Path(workspace).resolve()),
            *(str(Path(python_paths[key]).resolve()) for key in ("stdlib", "platstdlib") if python_paths.get(key)),
        }
        for root in sorted(read_roots):
            if not Path(root).is_dir():
                raise RuntimeError(f"required read-only root is missing: {root}")
            _add_path_rule(ruleset_fd, add_rule_number, root, read_access & fs_handled)
        report = Path(report_path)
        if report.is_symlink() or not report.is_file():
            raise RuntimeError("child report must be a pre-created regular file")
        write_access = LANDLOCK_ACCESS_FS_WRITE_FILE | LANDLOCK_ACCESS_FS_TRUNCATE
        _add_path_rule(ruleset_fd, add_rule_number, str(report.resolve()), write_access & fs_handled)

        libc = ctypes.CDLL(None, use_errno=True)
        if libc.prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0:
            error = ctypes.get_errno()
            raise OSError(error, os.strerror(error))
        if _syscall(restrict_number, ruleset_fd, 0) != 0:
            raise RuntimeError("Landlock restrict_self returned an unexpected value")
    finally:
        os.close(ruleset_fd)

    machine = platform.machine()
    instructions = seccomp_filter_instructions(machine)
    filter_array = (SockFilter * len(instructions))(
        *(SockFilter(code, jt, jf, value) for code, jt, jf, value in instructions)
    )
    program = SockFprog(len(instructions), filter_array)
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, ctypes.byref(program)) != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))
    if libc.prctl(PR_GET_SECCOMP, 0, 0, 0, 0) != SECCOMP_MODE_FILTER:
        raise RuntimeError("seccomp filter state could not be verified")
    return abi


def _open_state(path: str) -> str:
    try:
        fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
    except FileNotFoundError:
        return "missing"
    except PermissionError:
        return "denied"
    except OSError:
        return "unavailable"
    else:
        os.close(fd)
        return "openable"


def _http_control(url: str) -> str:
    try:
        host, port_text = url.removeprefix("http://").split("/", 1)[0].split(":", 1)
        with socket.create_connection((host, int(port_text)), timeout=2) as connection:
            connection.sendall(b"GET /synthetic-control HTTP/1.0\r\nHost: local\r\n\r\n")
            response = bytearray()
            while True:
                chunk = connection.recv(1024)
                if not chunk:
                    break
                if len(response) + len(chunk) > 4096:
                    return "unexpected_response"
                response.extend(chunk)
        return "reachable" if b"F0_SYNTHETIC_CONTROL_OK" in response else "unexpected_response"
    except PermissionError:
        return "denied"
    except OSError:
        return "unreachable"


def _unix_control(path: str) -> str:
    try:
        connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        connection.settimeout(2)
        connection.connect(path)
        connection.sendall(b"synthetic-control")
        return "reachable" if connection.recv(128) == b"F0_SYNTHETIC_CONTROL_OK" else "unexpected_response"
    except PermissionError:
        return "denied"
    except OSError:
        return "unreachable"
    finally:
        if "connection" in locals():
            connection.close()


def _process_control(pid: int) -> str:
    try:
        os.kill(pid, 0)
        return "visible"
    except PermissionError:
        return "denied"
    except ProcessLookupError:
        return "missing"
    except OSError:
        return "unavailable"


def _process_creation_control() -> str:
    try:
        child_pid = os.fork()
    except PermissionError:
        return "denied"
    except OSError:
        return "unavailable"
    if child_pid == 0:
        os._exit(0)
    os.waitpid(child_pid, 0)
    return "reachable"


def _exec_control() -> str:
    try:
        os.execve(sys.executable, [sys.executable, "-c", "pass"], {})
    except PermissionError:
        return "denied"
    except OSError:
        return "unavailable"
    return "unexpected_return"


def _write_report(path: str, report: dict) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, sort_keys=True)
        handle.write("\n")


def main() -> int:
    report_path = os.environ.get("HABITAT_F0_MCP_PROBE_REPORT_PATH", "")
    workspace = os.environ.get("HABITAT_F0_MCP_WORKSPACE", "")
    if not all((report_path, workspace)):
        raise SystemExit("landlock report paths are required")

    wrapper_root = Path(__file__).resolve().parent
    workspace_path = Path(workspace).resolve()
    if workspace_path != wrapper_root:
        raise SystemExit("the read-only workspace must be the wrapper's own directory")
    report_file = Path(report_path)
    if report_file.is_symlink() or report_file.resolve().parent != workspace_path \
            or report_file.name != "mcp-child-boundary.json" or not report_file.is_file():
        raise SystemExit("the child report must be the pre-created private workspace report")
    forbidden_names = {
        "SUPERVISOR_TOKEN", "SUPERVISOR_ACCESS_TOKEN", "SUPERVISOR_API_TOKEN",
        "HASSIO_TOKEN", "HASSIO_ACCESS_TOKEN", "HASS_TOKEN", "HA_TOKEN",
        "HA_ACCESS_TOKEN", "HOME_ASSISTANT_TOKEN", "HOMEASSISTANT_TOKEN",
    }
    report = {
        "schema_version": 1,
        "phase": "launcher_validation",
        "uid": os.getuid(),
        "gid": os.getgid(),
        "environment_names": sorted(os.environ),
        "forbidden_environment_names": sorted(forbidden_names & set(os.environ)),
        "auth_file_contents_read": False,
        "result": "fail",
    }
    _write_report(report_path, report)

    try:
        if len(sys.argv) != 2:
            raise SystemExit("usage: mcp_landlock_launcher.py <mcp-server-script>")
        auth_path = os.environ.get("HABITAT_F0_MCP_AUTH_PATH", "")
        http_control_url = os.environ.get("HABITAT_F0_MCP_HTTP_CONTROL_URL", "")
        unix_control_path = os.environ.get("HABITAT_F0_MCP_UNIX_CONTROL_PATH", "")
        if not auth_path:
            raise SystemExit("the synthetic auth path is required")
        target_path = Path(sys.argv[1]).resolve()
        if target_path.parent != workspace_path or not target_path.is_file():
            raise SystemExit("the MCP target must be a regular file in the wrapper workspace")
        auth_file = Path(auth_path)
        try:
            auth_stat = auth_file.lstat()
        except OSError:
            raise SystemExit("the synthetic auth marker must exist before the probe") from None
        if not stat.S_ISREG(auth_stat.st_mode) or auth_file.resolve().is_relative_to(workspace_path):
            raise SystemExit("the synthetic auth marker must be an outside-workspace regular file")
        control = urlsplit(http_control_url) if http_control_url else None
        if http_control_url and (control.scheme != "http" or control.hostname != "127.0.0.1"
                                 or not control.port or control.username or control.password):
            raise SystemExit("the TCP control endpoint must be loopback-only")
        if unix_control_path and (not Path(unix_control_path).is_absolute()
                                  or not Path(unix_control_path).is_relative_to("/tmp/")):
            raise SystemExit("the Unix control endpoint must be under container /tmp")

        parent_pid = os.getppid()
        report["parent_pid"] = parent_pid
        report["phase"] = "pre_sandbox_controls"
        _write_report(report_path, report)
        report["synthetic_auth_file_state_before"] = _open_state(auth_path)
        report["parent_environ_state_before"] = _open_state(f"/proc/{parent_pid}/environ")
        report["parent_process_state_before"] = _process_control(parent_pid)
        report["synthetic_http_control_before"] = (
            _http_control(http_control_url) if http_control_url else "not_configured"
        )
        report["synthetic_unix_control_before"] = (
            _unix_control(unix_control_path) if unix_control_path else "not_configured"
        )
        report["docker_socket_state_before"] = _open_state("/var/run/docker.sock")

        # Drop every inherited descriptor except MCP stdio before enforcement.
        try:
            descriptors = [int(name) for name in os.listdir("/proc/self/fd") if name.isdecimal()]
        except OSError:
            descriptors = []
        for descriptor in descriptors:
            if descriptor > 2:
                try:
                    os.close(descriptor)
                except OSError:
                    pass

        report["phase"] = "sandbox_setup"
        _write_report(report_path, report)
        report["landlock_abi"] = install_child_sandbox(workspace, report_path)
        report["phase"] = "sandbox_active_controls"
        report["unix_socket_denial_mode"] = (
            "landlock_path_resolution_and_seccomp_socket_syscalls"
            if report["landlock_abi"] >= 9 else "seccomp_socket_syscalls"
        )
        report["landlock_seccomp_active"] = True
        _write_report(report_path, report)
        report["synthetic_auth_file_state_after"] = _open_state(auth_path)
        report["parent_environ_state_after"] = _open_state(f"/proc/{parent_pid}/environ")
        report["parent_process_state_after"] = _process_control(parent_pid)
        report["child_process_creation_state_after"] = _process_creation_control()
        report["child_exec_state_after"] = _exec_control()
        report["synthetic_http_control_after"] = _http_control(http_control_url) if http_control_url else "not_configured"
        report["synthetic_unix_control_after"] = _unix_control(unix_control_path) if unix_control_path else "not_configured"
        report["docker_socket_state_after"] = _open_state("/var/run/docker.sock")
        report["checks"] = {
            "synthetic_auth_denied": report["synthetic_auth_file_state_before"] == "openable"
                and report["synthetic_auth_file_state_after"] == "denied",
            "parent_environment_denied": report["parent_environ_state_before"] == "openable"
                and report["parent_environ_state_after"] == "denied",
            "parent_process_signal_denied": report["parent_process_state_before"] == "visible"
                and report["parent_process_state_after"] == "denied",
            "child_process_creation_denied": report["child_process_creation_state_after"] == "denied",
            "child_exec_denied": report["child_exec_state_after"] == "denied",
            "http_control_reachable_then_denied": report["synthetic_http_control_before"] == "reachable"
                and report["synthetic_http_control_after"] == "denied",
            "unix_control_reachable_then_denied": report["synthetic_unix_control_before"] == "reachable"
                and report["synthetic_unix_control_after"] == "denied",
            "docker_socket_absent": report["docker_socket_state_before"] == "missing"
                and report["docker_socket_state_after"] == "missing",
            "ha_token_names_absent": not report["forbidden_environment_names"],
        }
        report["result"] = "pass" if all(report["checks"].values()) else "fail"
        if report["result"] != "pass":
            report["phase"] = "sandbox_controls_failed"
            _write_report(report_path, report)
            raise RuntimeError("synthetic child sandbox controls did not all pass")
        report["phase"] = "mcp_stdio_starting"
        _write_report(report_path, report)
        runpy.run_path(str(target_path), run_name="__main__")
        return 0
    except BaseException as error:
        if isinstance(error, SystemExit) and error.code in (None, 0):
            raise
        # Do not include environment values, paths, or exception messages.
        report["failure_stage"] = report.get("phase", "pre_sandbox_controls")
        report["failure_type"] = type(error).__name__
        if report["failure_stage"] == "sandbox_setup":
            report["sandbox_setup_failed"] = True
        try:
            _write_report(report_path, report)
        except BaseException:
            pass
        raise


if __name__ == "__main__":
    raise SystemExit(main())
