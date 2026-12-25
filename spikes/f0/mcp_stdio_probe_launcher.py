#!/usr/bin/env python3
"""Synthetic MCP-child boundary check, then exec the F0 stdio broker."""
from __future__ import annotations

import json
import os
import sys


def open_state(path: str) -> str:
    try:
        fd = os.open(path, os.O_RDONLY)
    except FileNotFoundError:
        return "missing"
    except PermissionError:
        return "denied"
    except OSError:
        return "unavailable"
    else:
        os.close(fd)
        return "openable"


def main() -> None:
    auth_path = os.environ.get("HABITAT_F0_MCP_AUTH_PATH", "")
    report_path = os.environ.get("HABITAT_F0_MCP_PROBE_REPORT_PATH", "")
    report = {
        "synthetic_auth_file_state": open_state(auth_path) if auth_path else "missing",
        "codex_home_environment_name_present": "CODEX_HOME" in os.environ,
        "auth_file_contents_read": False,
    }
    if report_path:
        with open(report_path, "w", encoding="utf-8") as handle:
            json.dump(report, handle, sort_keys=True)
            handle.write("\n")
    if len(sys.argv) != 2:
        raise SystemExit(2)
    target = sys.argv[1]
    os.execve(sys.executable, [sys.executable, target], os.environ)


if __name__ == "__main__":
    main()
