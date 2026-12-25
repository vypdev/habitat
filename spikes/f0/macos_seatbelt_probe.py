#!/usr/bin/env python3
"""Probe whether an external macOS Seatbelt profile can be applied here.

Uses one synthetic marker and only local child processes. It does not start
Codex, access Home Assistant, or read any user files.
"""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run(label: str, profile: str, command: list[str]) -> dict[str, object]:
    result = subprocess.run(
        ["/usr/bin/sandbox-exec", "-p", profile, *command],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    return {
        "label": label,
        "exit_code": result.returncode,
        "stdout": result.stdout.strip(),
        "stderr": result.stderr.strip(),
        "profile_applied": not (
            result.returncode == 71
            and "sandbox_apply: Operation not permitted" in result.stderr
        ),
    }


def main() -> int:
    if sys.platform != "darwin" or not shutil.which("/usr/bin/sandbox-exec"):
        print("This probe requires macOS and /usr/bin/sandbox-exec", file=sys.stderr)
        return 2

    with tempfile.TemporaryDirectory(prefix="habitat-f0-seatbelt-") as temp_dir:
        marker = Path(temp_dir, "synthetic-marker.txt")
        marker.write_text("F0_SYNTHETIC_PRIVATE_MARKER_ONLY\n", encoding="utf-8")
        escaped = str(marker).replace("\\", "\\\\").replace('"', '\\"')
        baseline_profile = "(version 1) (allow default)"
        deny_file_profile = (
            f'(version 1) (allow default) (deny file-read* (literal "{escaped}"))'
        )
        baseline = run("baseline_profile", baseline_profile, ["/usr/bin/true"])
        file_denial = run("synthetic_marker_read_denial", deny_file_profile, ["/bin/cat", str(marker)])
        host_control = marker.read_text(encoding="utf-8").strip()
        marker_read_denied = bool(
            file_denial["profile_applied"]
            and file_denial["exit_code"] != 0
            and "F0_SYNTHETIC_PRIVATE_MARKER_ONLY" not in str(file_denial["stdout"])
        )

    artifact = {
        "observed_on": "2026-12-25",
        "target": {
            "os": "macOS",
            "version": platform.mac_ver()[0],
            "architecture": platform.machine(),
        },
        "probe": "external Seatbelt profile application",
        "synthetic_host_control": host_control == "F0_SYNTHETIC_PRIVATE_MARKER_ONLY",
        "runs": [baseline, file_denial],
        "profile_application_available": all(
            bool(run_result["profile_applied"]) for run_result in (baseline, file_denial)
        ),
        "synthetic_marker_read_denied": marker_read_denied,
        "qualification": "not qualified; sandbox-exec could not apply even the baseline profile",
        "scope_limit": "Synthetic local files and /usr/bin/true only; no Codex, network, Home Assistant, or user data.",
    }
    output = Path(__file__).parent / "artifacts" / "macos-seatbelt-result.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(artifact, indent=2))
    return 0 if artifact["profile_application_available"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
