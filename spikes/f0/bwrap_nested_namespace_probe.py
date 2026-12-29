"""Compare a host Bubblewrap launch with Bubblewrap nested in a test sandbox.

This diagnostic does not launch Codex or a worker. It retains only fixed
namespace error categories, errno pairs, process results, a sanitized mount
summary, capability emptiness, and a coarse AppArmor profile category. Both
launch paths are unprivileged, clear the child environment, drop capabilities,
and isolate child networking.
"""

from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


SAFE_ENVIRONMENT = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}
TIMEOUT_SECONDS = 12
OUTER_TIMEOUT_SECONDS = 120
MOUNTINFO_MAX_BYTES = 1_048_576
ERRNO_MARKERS = {
    "operation not permitted": ("EPERM", 1),
    "permission denied": ("EACCES", 13),
    "device or resource busy": ("EBUSY", 16),
    "invalid argument": ("EINVAL", 22),
    "no such file or directory": ("ENOENT", 2),
    "resource temporarily unavailable": ("EAGAIN", 11),
}
PROC_OVERMOUNT_TARGETS = {
    "cmdline": "/proc/cmdline",
    "kcore": "/proc/kcore",
    "keys": "/proc/keys",
    "kmsg": "/proc/kmsg",
    "scsi": "/proc/scsi",
    "sysrq_trigger": "/proc/sysrq-trigger",
    "timer_list": "/proc/timer_list",
}
NAMESPACE_POLICY_PATHS = {
    "apparmor_restrict_unprivileged_userns": "/proc/sys/kernel/apparmor_restrict_unprivileged_userns",
    "unprivileged_userns_clone": "/proc/sys/kernel/unprivileged_userns_clone",
    "max_user_namespaces": "/proc/sys/user/max_user_namespaces",
}
NESTED_VARIANTS = {
    "user_only_no_proc": (("--unshare-user",), False),
    "user_only_with_proc": (("--unshare-user",), True),
    "user_pid_no_proc": (("--unshare-user", "--unshare-pid"), False),
    "user_net_no_proc": (("--unshare-user", "--unshare-net"), False),
    "user_ipc_no_proc": (("--unshare-user", "--unshare-ipc"), False),
    "user_uts_no_proc": (("--unshare-user", "--unshare-uts"), False),
    "full": (
        ("--unshare-user", "--unshare-pid", "--unshare-net", "--unshare-ipc", "--unshare-uts"),
        True,
    ),
}


def read_sysctl_integer(path: str) -> int | None:
    """Return only a bounded decimal sysctl value; never retain source text."""
    try:
        candidate = Path(path).read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return None
    if not re.fullmatch(r"[0-9]{1,10}", candidate):
        return None
    value = int(candidate)
    return value if value <= 4_294_967_295 else None


def namespace_policy_snapshot() -> dict[str, int | None]:
    return {
        name: read_sysctl_integer(path)
        for name, path in NAMESPACE_POLICY_PATHS.items()
    }


def user_namespace_probe(unshare_path: str | None) -> dict[str, Any]:
    """Attempt one short-lived user namespace and keep only fixed result fields."""
    if unshare_path is None or not Path(unshare_path).is_absolute():
        return {
            "available": False,
            "exit_code": None,
            "timed_out": False,
            "stdout_bytes": 0,
            "stderr_bytes": 0,
            "stderr_category": "unshare_unavailable",
            "stderr_signature": "unshare_unavailable",
            "stderr_errno": None,
        }
    result = _run([
        unshare_path,
        "--user",
        "--map-root-user",
        "/usr/bin/true",
    ])
    result.pop("_stdout", None)
    result["available"] = True
    return result


def stderr_category(stderr: bytes) -> str:
    sample = stderr[:8192].decode("utf-8", errors="replace").casefold()
    if not sample.strip():
        return "empty"
    if "can't mount proc" in sample or "mount proc" in sample:
        return "proc_mount"
    if any(token in sample for token in ("namespace", "unshare", "uid map", "gid map")):
        return "namespace_setup"
    if any(token in sample for token in ("permission denied", "operation not permitted", "eperm")):
        return "permission_denied"
    return "other_or_unspecified"


def stderr_errno(stderr: bytes) -> dict[str, int | str] | None:
    sample = stderr[:8192].decode("utf-8", errors="replace").casefold()
    for marker, (name, number) in ERRNO_MARKERS.items():
        if marker in sample:
            return {"name": name, "number": number}
    return None


def stderr_signature(stderr: bytes) -> str:
    """Project known Bubblewrap failures to fixed, path-free signatures."""
    sample = stderr[:8192].decode("utf-8", errors="replace").casefold()
    if not sample.strip():
        return "none"
    if (
        "no permissions to create a new namespace" in sample
        or "no permissions to create new namespace" in sample
    ):
        return "user_namespace_permission_denied"
    if "setting up uid map" in sample and "invalid argument" in sample:
        return "uid_map_invalid_argument"
    if "setting up gid map" in sample and "invalid argument" in sample:
        return "gid_map_invalid_argument"
    if "setting up uid map" in sample and (
        "operation not permitted" in sample or "permission denied" in sample
    ):
        return "uid_map_permission_denied"
    if "setting up gid map" in sample and (
        "operation not permitted" in sample or "permission denied" in sample
    ):
        return "gid_map_permission_denied"
    if "user namespaces" in sample and "does not support" in sample:
        return "user_namespace_unsupported"
    if "nesting depth" in sample or "max_user_namespaces" in sample:
        return "namespace_limit_exceeded"
    if "can't mount proc" in sample or "cannot mount proc" in sample:
        return "proc_mount_failed"
    return "other_or_unspecified"


def mountinfo_summary(raw: str | None) -> dict[str, Any]:
    unavailable = {
        "available": False,
        "entry_count": None,
        "proc_mount_count": None,
        "proc_mount_type": "unavailable",
        "proc_mount_read_only": None,
        "proc_mount_root_is_slash": None,
        "proc_submount_count": None,
        "known_proc_overmounts": {name: None for name in PROC_OVERMOUNT_TARGETS},
        "raw_mountinfo_retained": False,
    }
    if raw is None or len(raw.encode("utf-8", errors="replace")) > MOUNTINFO_MAX_BYTES:
        return unavailable

    entries: list[tuple[str, str, set[str], str]] = []
    for line in raw.splitlines():
        left, separator, right = line.partition(" - ")
        before = left.split()
        after = right.split()
        if not separator or len(before) < 6 or not after:
            continue
        mountpoint = re.sub(
            r"\\([0-7]{3})", lambda match: chr(int(match.group(1), 8)), before[4]
        )
        entries.append((mountpoint, before[3], set(before[5].split(",")), after[0]))

    proc_mounts = [entry for entry in entries if entry[0] == "/proc"]
    proc_type = "absent"
    if len(proc_mounts) > 1:
        proc_type = "multiple"
    elif proc_mounts:
        proc_type = "proc" if proc_mounts[0][3] == "proc" else "other"
    return {
        "available": True,
        "entry_count": len(entries),
        "proc_mount_count": len(proc_mounts),
        "proc_mount_type": proc_type,
        "proc_mount_read_only": any("ro" in entry[2] for entry in proc_mounts),
        "proc_mount_root_is_slash": any(entry[1] == "/" for entry in proc_mounts),
        "proc_submount_count": sum(entry[0].startswith("/proc/") for entry in entries),
        "known_proc_overmounts": {
            name: any(entry[0] == target for entry in entries)
            for name, target in PROC_OVERMOUNT_TARGETS.items()
        },
        "raw_mountinfo_retained": False,
    }


def read_mountinfo_summary() -> dict[str, Any]:
    try:
        raw = Path("/proc/self/mountinfo").read_bytes()
    except OSError:
        return mountinfo_summary(None)
    if len(raw) > MOUNTINFO_MAX_BYTES:
        return mountinfo_summary(None)
    return mountinfo_summary(raw.decode("utf-8", errors="replace"))


def _is_errno_projection(value: Any) -> bool:
    if value is None:
        return True
    if not isinstance(value, dict) or set(value) != {"name", "number"}:
        return False
    if not isinstance(value["name"], str) or type(value["number"]) is not int:
        return False
    return any(
        value == {"name": name, "number": number}
        for name, number in ERRNO_MARKERS.values()
    )


def _is_mountinfo_summary(value: Any) -> bool:
    if not isinstance(value, dict) or set(value) != {
        "available", "entry_count", "proc_mount_count", "proc_mount_type",
        "proc_mount_read_only", "proc_mount_root_is_slash", "proc_submount_count",
        "known_proc_overmounts", "raw_mountinfo_retained",
    }:
        return False
    if type(value["available"]) is not bool or value["raw_mountinfo_retained"] is not False:
        return False
    if not isinstance(value["proc_mount_type"], str) or value["proc_mount_type"] not in {
        "unavailable", "absent", "proc", "other", "multiple"
    }:
        return False
    numeric = (value["entry_count"], value["proc_mount_count"], value["proc_submount_count"])
    booleans = (value["proc_mount_read_only"], value["proc_mount_root_is_slash"])
    if value["available"]:
        if any(type(number) is not int or number < 0 for number in numeric):
            return False
        if any(type(flag) is not bool for flag in booleans):
            return False
    else:
        if value["proc_mount_type"] != "unavailable":
            return False
        if any(number is not None for number in numeric) or any(flag is not None for flag in booleans):
            return False
    known = value["known_proc_overmounts"]
    if not isinstance(known, dict) or set(known) != set(PROC_OVERMOUNT_TARGETS):
        return False
    if any(flag is not None and type(flag) is not bool for flag in known.values()):
        return False
    return value["available"] or all(flag is None for flag in known.values())


def _is_namespace_policy(value: Any) -> bool:
    if not isinstance(value, dict) or set(value) != set(NAMESPACE_POLICY_PATHS):
        return False
    return all(
        item is None or (type(item) is int and 0 <= item <= 4_294_967_295)
        for item in value.values()
    )


def _is_user_namespace_probe(value: Any) -> bool:
    if not isinstance(value, dict) or set(value) != {
        "available", "exit_code", "timed_out", "stdout_bytes", "stderr_bytes",
        "stderr_category", "stderr_signature", "stderr_errno",
    }:
        return False
    if type(value["available"]) is not bool or type(value["timed_out"]) is not bool:
        return False
    if not _is_errno_projection(value["stderr_errno"]):
        return False
    if any(type(value[key]) is not int or value[key] < 0 for key in ("stdout_bytes", "stderr_bytes")):
        return False
    if not value["available"]:
        return (
            value["exit_code"] is None
            and value["timed_out"] is False
            and value["stdout_bytes"] == 0
            and value["stderr_bytes"] == 0
            and value["stderr_category"] == "unshare_unavailable"
            and value["stderr_signature"] == "unshare_unavailable"
            and value["stderr_errno"] is None
        )
    if value["exit_code"] is not None and type(value["exit_code"]) is not int:
        return False
    if not isinstance(value["stderr_category"], str) or not isinstance(value["stderr_signature"], str):
        return False
    return (
        value["stderr_category"] in {
            "empty", "proc_mount", "namespace_setup", "permission_denied",
            "other_or_unspecified", "launch_filenotfounderror", "launch_permissionerror",
        }
        and value["stderr_signature"] in {
            "none", "user_namespace_permission_denied", "uid_map_invalid_argument",
            "gid_map_invalid_argument", "uid_map_permission_denied",
            "gid_map_permission_denied", "user_namespace_unsupported",
            "namespace_limit_exceeded", "proc_mount_failed", "other_or_unspecified",
            "launch_failed",
        }
    )


def profile_category(raw: str | None) -> str:
    value = (raw or "").casefold()
    if not value:
        return "other_or_absent"
    if "unpriv_bwrap" in value:
        return "unpriv_bwrap"
    if "unconfined" in value:
        return "unconfined"
    return "other_or_absent"


def capabilities_are_empty(status_text: str | None) -> bool | None:
    if status_text is None:
        return None
    match = re.search(r"^CapEff:\s*([0-9a-fA-F]+)\s*$", status_text, re.MULTILINE)
    return int(match.group(1), 16) == 0 if match else None


def _bwrap_command(
    bwrap: str,
    payload: list[str],
    *,
    namespace_flags: tuple[str, ...] = (
        "--unshare-user", "--unshare-pid", "--unshare-net", "--unshare-ipc", "--unshare-uts"
    ),
    include_proc: bool = True,
) -> list[str]:
    command = [
        bwrap,
        "--die-with-parent",
        "--new-session",
        *namespace_flags,
        "--clearenv",
        "--cap-drop",
        "ALL",
        "--ro-bind",
        "/usr",
        "/usr",
    ]
    for path in ("/lib", "/lib64"):
        if Path(path).exists():
            command.extend(("--ro-bind", path, path))
    if include_proc:
        command.extend(("--proc", "/proc"))
    command.extend(("--dev", "/dev", "--tmpfs", "/tmp"))
    command.extend(("--setenv", "PATH", SAFE_ENVIRONMENT["PATH"]))
    command.extend(("--setenv", "LANG", SAFE_ENVIRONMENT["LANG"]))
    command.extend(("--", *payload))
    return command


def _run(
    command: list[str], *, capture_stdout: bool = False, timeout: int = TIMEOUT_SECONDS
) -> dict[str, Any]:
    try:
        completed = subprocess.run(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=SAFE_ENVIRONMENT,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        stderr = error.stderr if isinstance(error.stderr, bytes) else b""
        return {
            "exit_code": None,
            "timed_out": True,
            "stdout_bytes": len(error.stdout) if isinstance(error.stdout, bytes) else 0,
            "stderr_bytes": len(stderr),
            "stderr_category": stderr_category(stderr),
            "stderr_signature": stderr_signature(stderr),
            "stderr_errno": stderr_errno(stderr),
            "_stdout": b"",
        }
    except OSError as error:
        return {
            "exit_code": None,
            "timed_out": False,
            "stdout_bytes": 0,
            "stderr_bytes": 0,
            "stderr_category": "launch_" + type(error).__name__.casefold(),
            "stderr_signature": "launch_failed",
            "stderr_errno": None,
            "_stdout": b"",
        }
    return {
        "exit_code": completed.returncode,
        "timed_out": False,
        "stdout_bytes": len(completed.stdout),
        "stderr_bytes": len(completed.stderr),
        "stderr_category": stderr_category(completed.stderr),
        "stderr_signature": stderr_signature(completed.stderr),
        "stderr_errno": stderr_errno(completed.stderr),
        "_stdout": completed.stdout if capture_stdout else b"",
    }


def _inner_report(bwrap: str) -> dict[str, Any]:
    try:
        profile_text: str | None = Path("/proc/self/attr/current").read_text(encoding="utf-8")
    except OSError:
        profile_text = None
    try:
        status_text: str | None = Path("/proc/self/status").read_text(encoding="utf-8")
    except OSError:
        status_text = None
    nested = _run(_bwrap_command(bwrap, ["/usr/bin/true"]))
    nested.pop("_stdout", None)
    nested_variants: dict[str, dict[str, Any]] = {}
    for name, (namespace_flags, include_proc) in NESTED_VARIANTS.items():
        result = _run(_bwrap_command(
            bwrap,
            ["/usr/bin/true"],
            namespace_flags=namespace_flags,
            include_proc=include_proc,
        ))
        result.pop("_stdout", None)
        nested_variants[name] = result
    return {
        "apparmor_profile_category": profile_category(profile_text),
        "effective_capabilities_empty": capabilities_are_empty(status_text),
        "mountinfo_summary": read_mountinfo_summary(),
        "namespace_policy": namespace_policy_snapshot(),
        "user_namespace_probe": user_namespace_probe(
            shutil.which("unshare", path=SAFE_ENVIRONMENT["PATH"])
        ),
        "nested_bwrap": nested,
        "nested_variants": nested_variants,
    }


def _outer_command(bwrap: str, script: Path) -> list[str]:
    command = _bwrap_command(
        bwrap,
        ["/usr/bin/python3", "/probe.py", "--inside", bwrap],
    )
    insertion = command.index("--")
    command[insertion:insertion] = ["--ro-bind", str(script), "/probe.py"]
    return command


def _read_inner_report(stdout: bytes) -> dict[str, Any] | None:
    if len(stdout) > 4096:
        return None
    lines = stdout.splitlines()
    if len(lines) != 1:
        return None
    try:
        decoded = json.loads(lines[0])
    except json.JSONDecodeError:
        return None
    expected = {
        "apparmor_profile_category", "effective_capabilities_empty",
        "mountinfo_summary", "namespace_policy", "user_namespace_probe",
        "nested_bwrap", "nested_variants",
    }
    if not isinstance(decoded, dict) or set(decoded) != expected:
        return None
    if not isinstance(decoded["apparmor_profile_category"], str) or decoded["apparmor_profile_category"] not in {
        "unconfined", "unpriv_bwrap", "other_or_absent"
    }:
        return None
    cap_empty = decoded["effective_capabilities_empty"]
    if cap_empty is not None and type(cap_empty) is not bool:
        return None
    if not _is_mountinfo_summary(decoded["mountinfo_summary"]):
        return None
    if not _is_namespace_policy(decoded["namespace_policy"]):
        return None
    if not _is_user_namespace_probe(decoded["user_namespace_probe"]):
        return None
    result_keys = {
        "exit_code", "timed_out", "stdout_bytes", "stderr_bytes", "stderr_category",
        "stderr_signature", "stderr_errno",
    }
    allowed_categories = {
        "empty", "proc_mount", "namespace_setup", "permission_denied",
        "other_or_unspecified", "launch_filenotfounderror",
        "launch_permissionerror", "probe_error",
    }
    results = [decoded["nested_bwrap"]]
    variants = decoded["nested_variants"]
    if not isinstance(variants, dict) or set(variants) != set(NESTED_VARIANTS):
        return None
    results.extend(variants.values())
    for result in results:
        if not isinstance(result, dict) or set(result) != result_keys:
            return None
        if not _is_errno_projection(result["stderr_errno"]):
            return None
        if not isinstance(result["stderr_category"], str) or result["stderr_category"] not in allowed_categories:
            return None
        if not isinstance(result["stderr_signature"], str) or result["stderr_signature"] not in {
            "none", "user_namespace_permission_denied", "uid_map_invalid_argument",
            "gid_map_invalid_argument", "uid_map_permission_denied",
            "gid_map_permission_denied", "user_namespace_unsupported",
            "namespace_limit_exceeded", "proc_mount_failed", "other_or_unspecified",
            "launch_failed",
        }:
            return None
        if result["exit_code"] is not None and type(result["exit_code"]) is not int:
            return None
        if type(result["timed_out"]) is not bool:
            return None
        if any(type(result[key]) is not int or result[key] < 0 for key in ("stdout_bytes", "stderr_bytes")):
            return None
    return decoded


def run_probe() -> dict[str, Any]:
    if os.geteuid() == 0:
        raise RuntimeError("diagnostic requires a non-root runner account")
    bwrap = shutil.which("bwrap")
    if bwrap is None or not Path(bwrap).is_absolute():
        raise RuntimeError("system Bubblewrap is unavailable")
    version = subprocess.run(
        [bwrap, "--version"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        env=SAFE_ENVIRONMENT,
        timeout=5,
        check=False,
    )
    version_match = re.fullmatch(
        rb"bubblewrap\s+([0-9]+(?:\.[0-9]+){1,2})\s*", version.stdout.strip()
    ) if version.returncode == 0 else None
    if version_match is None:
        raise RuntimeError("system Bubblewrap version did not match the fixed format")
    script = Path(__file__).resolve()
    direct = _run(_bwrap_command(bwrap, ["/usr/bin/true"]))
    direct.pop("_stdout", None)
    outer_command = _outer_command(bwrap, script)
    outer = _run(
        outer_command,
        capture_stdout=True,
        timeout=OUTER_TIMEOUT_SECONDS,
    )
    outer_stdout = outer.pop("_stdout", b"")
    inner = (
        _read_inner_report(outer_stdout)
        if outer["exit_code"] == 0 and not outer["timed_out"]
        else None
    )
    return {
        "schema_version": 3,
        "probe": "direct versus nested unprivileged Bubblewrap namespace setup",
        "target": {"os": platform.system(), "architecture": platform.machine()},
        "bubblewrap_version": version_match.group(1).decode("ascii"),
        "host_euid_is_root": os.geteuid() == 0,
        "host_namespace_policy": namespace_policy_snapshot(),
        "host_user_namespace_probe": user_namespace_probe(
            shutil.which("unshare", path=SAFE_ENVIRONMENT["PATH"])
        ),
        "direct_bwrap": direct,
        "outer_bwrap": {
            "exit_code": outer["exit_code"],
            "timed_out": outer["timed_out"],
            "stderr_bytes": outer["stderr_bytes"],
            "stderr_category": outer["stderr_category"],
            "stderr_errno": outer["stderr_errno"],
        },
        "inside_outer": inner,
        "scope": {
            "codex_started": False,
            "provider_authenticated": False,
            "model_catalog_requested": False,
            "inference_started": False,
            "home_assistant_accessed": False,
            "external_network_requested": False,
            "host_policy_changed": False,
            "raw_stdout_retained": False,
            "raw_stderr_retained": False,
            "runner_process_egress_isolated": False,
        },
    }


def main() -> int:
    if len(sys.argv) > 1:
        if len(sys.argv) != 3 or sys.argv[1] != "--inside":
            return 2
        try:
            report = _inner_report(sys.argv[2])
        except (OSError, RuntimeError, subprocess.SubprocessError):
            report = {
                "apparmor_profile_category": "other_or_absent",
                "effective_capabilities_empty": None,
                "mountinfo_summary": mountinfo_summary(None),
                "namespace_policy": namespace_policy_snapshot(),
                "user_namespace_probe": user_namespace_probe(
                    shutil.which("unshare", path=SAFE_ENVIRONMENT["PATH"])
                ),
                "nested_bwrap": {
                    "exit_code": None,
                    "timed_out": False,
                    "stdout_bytes": 0,
                    "stderr_bytes": 0,
                    "stderr_category": "probe_error",
                    "stderr_signature": "launch_failed",
                    "stderr_errno": None,
                },
                "nested_variants": {
                    name: {
                        "exit_code": None,
                        "timed_out": False,
                        "stdout_bytes": 0,
                        "stderr_bytes": 0,
                        "stderr_category": "probe_error",
                        "stderr_signature": "launch_failed",
                        "stderr_errno": None,
                    }
                    for name in NESTED_VARIANTS
                },
            }
        print(json.dumps(report, sort_keys=True, separators=(",", ":")))
        return 0
    try:
        report = run_probe()
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(json.dumps({
            "schema_version": 3,
            "probe": "direct versus nested unprivileged Bubblewrap namespace setup",
            "result": "diagnostic_unavailable",
            "failure_type": type(error).__name__,
            "raw_stdout_retained": False,
            "raw_stderr_retained": False,
        }, sort_keys=True, separators=(",", ":")))
        return 0
    report["result"] = (
        "completed"
        if report["inside_outer"] is not None
        else "outer_unavailable"
    )
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
