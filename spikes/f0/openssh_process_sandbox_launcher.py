#!/usr/bin/python3
"""Install the F0 process sandbox before execing App Server under forced SSH."""
from __future__ import annotations

import errno
import json
import os
import pathlib
import sys


ROOT = pathlib.Path("/run/f0/app")
PRIVATE = pathlib.Path("/run/f0/private")
REPORT = ROOT / "sandbox-report.json"
AUTH_MARKER = PRIVATE / "synthetic-auth.json"


def main() -> int:
    for path in (ROOT, ROOT / "home", ROOT / "codex", ROOT / "tmp", ROOT / "logs", PRIVATE):
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
    AUTH_MARKER.write_text('{"synthetic_marker":"F0_PRIVATE_AUTH_MARKER"}\n', encoding="utf-8")
    AUTH_MARKER.chmod(0o600)

    sys.path.insert(0, "/usr/local/lib/habitat-f0")
    import app_server_process_sandbox_probe as sandbox

    sandbox.ROOT = ROOT
    installed = sandbox.install_process_sandbox()
    try:
        descriptor = os.open(AUTH_MARKER, os.O_RDONLY | os.O_CLOEXEC)
    except OSError as error:
        auth_marker_denied = error.errno in {errno.EACCES, errno.EPERM}
    else:
        os.close(descriptor)
        auth_marker_denied = False

    try:
        child = os.fork()
    except OSError as error:
        child_process_denied = error.errno in {errno.EACCES, errno.EPERM}
    else:
        if child == 0:
            os._exit(99)
        os.waitpid(child, 0)
        child_process_denied = False

    report = {
        "result": "pass" if auth_marker_denied and child_process_denied else "fail",
        "landlock_abi": installed["landlock_abi"],
        "seccomp_mode": installed["seccomp_mode"],
        "no_new_privileges": installed["no_new_privileges"],
        "landlock_path_unix_enforced": installed["landlock_path_unix_enforced"],
        "landlock_abstract_unix_socket_scoped": installed["landlock_abstract_unix_socket_scoped"],
        "synthetic_auth_marker_denied": auth_marker_denied,
        "child_process_creation_denied": child_process_denied,
        "app_server_pid": os.getpid(),
    }
    REPORT.write_text(json.dumps(report, sort_keys=True) + "\n", encoding="utf-8")
    os.write(2, b"F0_SANDBOX_REPORT=" + json.dumps(report, sort_keys=True).encode("utf-8") + b"\n")
    if report["result"] != "pass":
        return 125

    codex = sandbox.CODEX
    if not codex or not os.access(codex, os.X_OK):
        return 126
    os.execve(
        codex,
        [codex, "app-server", "--stdio", "--log-dir", str(ROOT / "logs")],
        os.environ.copy(),
    )
    return 127


if __name__ == "__main__":
    raise SystemExit(main())
