#!/usr/bin/env python3
"""Summarize license metadata from the pinned F0 ARM64 container image."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


IMAGE = "habitat-f0-codex-security:0.180.0-alpha.5.1-arm64"
BASE_IMAGE = "node:24.20.0-alpine@sha256:e67514e5d0f6c46656005e1b693b2ec9d52e80b641307de684d4a015ba7a4eaf"

PROBE = r'''
import collections, hashlib, json, os

apk = []
for block in open("/lib/apk/db/installed", errors="replace").read().split("\n\n"):
    record = {}
    for line in block.splitlines():
        if len(line) > 2 and line[1] == ":":
            record.setdefault(line[0], []).append(line[2:])
    if "P" in record:
        apk.append({
            "name": record["P"][0],
            "version": record.get("V", [None])[0],
            "architecture": record.get("A", [None])[0],
            "apk_checksum": record.get("C", [None])[0],
            "build_commit": record.get("c", [None])[0],
            "origin": record.get("o", [None])[0],
            "url": record.get("U", [None])[0],
            "license": record.get("L", [None])[0],
            "dependencies": sorted(record.get("D", [])),
        })
apk.sort(key=lambda item: (item["name"], item["version"] or ""))

def file_metadata(path, display_name):
    digest = hashlib.sha256()
    size = 0
    with open(path, "rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            size += len(block)
            digest.update(block)
    return {"name": display_name, "bytes": size, "sha256": digest.hexdigest()}

root = "/usr/local/lib/node_modules"
npm = []
for base, dirs, files in os.walk(root):
    dirs.sort()
    files.sort()
    dirs[:] = [name for name in dirs if name != ".bin"]
    if "package.json" not in files:
        continue
    try:
        manifest_path = os.path.join(base, "package.json")
        manifest_bytes = open(manifest_path, "rb").read()
        package = json.loads(manifest_bytes.decode("utf-8"))
    except Exception:
        continue
    if not package.get("name") or not package.get("version"):
        continue
    license_files = []
    for name in files:
        if not name.lower().startswith(("license", "notice", "copying")):
            continue
        license_files.append(file_metadata(os.path.join(base, name), name))
    npm.append({
        "name": package["name"],
        "version": package["version"],
        "license": package.get("license"),
        "legacy_licenses": package.get("licenses"),
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "dependencies": dict(sorted((package.get("dependencies") or {}).items())),
        "optional_dependencies": dict(sorted((package.get("optionalDependencies") or {}).items())),
        "peer_dependencies": dict(sorted((package.get("peerDependencies") or {}).items())),
        "bundled_dependencies": package.get("bundledDependencies", package.get("bundleDependencies", [])),
        "license_files": license_files,
    })
npm.sort(key=lambda item: (item["name"], item["version"]))

codex_packages = [
    package for package in npm if package["name"] == "@openai/codex"
]
voice = "/usr/local/lib/node_modules/@openai/codex/node_modules/@openai/codex-linux-arm64/vendor/aarch64-unknown-linux-musl/codex-resources/voice"
voice_manifest = json.load(open(os.path.join(voice, "manifest.json")))
voice_license_dir = os.path.join(voice, "licenses")
voice_licenses = sorted(os.listdir(voice_license_dir))
notice_path = os.path.join(voice, "NOTICE.md")
voice_license_hashes = [
    file_metadata(os.path.join(voice_license_dir, name), name)
    for name in voice_licenses
    if os.path.isfile(os.path.join(voice_license_dir, name))
]
voice_notice = file_metadata(notice_path, "NOTICE.md") if os.path.isfile(notice_path) else None
vendor_root = os.path.dirname(os.path.dirname(os.path.dirname(voice)))
target_root = os.path.join(vendor_root, voice_manifest["appTarget"])
verified_hashes = 0
mismatched_hashes = []
for relative, expected in voice_manifest["sha256"].items():
    path = os.path.join(target_root, relative)
    actual = None
    if os.path.isfile(path):
        digest = hashlib.sha256()
        with open(path, "rb") as source:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(block)
        actual = digest.hexdigest()
    if actual == expected:
        verified_hashes += 1
    else:
        mismatched_hashes.append({"path": relative, "expected": expected, "actual": actual})

def counts(items):
    return dict(sorted(collections.Counter(str(item) for item in items).items()))

print(json.dumps({
    "apk": {
        "package_record_count": len(apk),
        "license_expression_counts": counts(item["license"] for item in apk),
        "gpl_or_lgpl_records": [item for item in apk if item["license"] and ("GPL" in item["license"] or "LGPL" in item["license"])],
        "packages": apk,
    },
    "npm": {
        "identified_package_count": len(npm),
        "license_expression_counts": counts(item["license"] for item in npm),
        "missing_license_declarations": [item for item in npm if not item["license"]],
        "codex_packages": codex_packages,
        "packages": npm,
    },
    "codex_arm64_bundle": {
        "app_version": voice_manifest["appVersion"],
        "app_target": voice_manifest["appTarget"],
        "voice_target": voice_manifest["voiceTarget"],
        "codex_binary_sha256": voice_manifest["sha256"]["bin/codex"],
        "source_manifest_hashes": {
            "entries": len(voice_manifest["sha256"]),
            "verified": verified_hashes,
            "mismatched": mismatched_hashes,
        },
        "voice_notice_present": os.path.isfile(notice_path),
        "voice_license_files": voice_licenses,
        "voice_license_file_hashes": voice_license_hashes,
        "voice_notice_file": voice_notice,
    },
}, indent=2, sort_keys=True))
'''


def main() -> int:
    result = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--pids-limit",
            "16",
            "--memory",
            "256m",
            "--cpus",
            "0.5",
            "--entrypoint",
            "/usr/bin/python3",
            IMAGE,
            "-c",
            PROBE,
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    image_id = subprocess.run(
        ["docker", "image", "inspect", "--format", "{{.Id}}", IMAGE],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    image_platform = subprocess.run(
        ["docker", "image", "inspect", "--format", "{{.Os}}/{{.Architecture}}", IMAGE],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    report = {
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "image": IMAGE,
        "image_id": image_id,
        "image_platform": image_platform,
        "base_image": BASE_IMAGE,
        "inspection": {
            "network": "none",
            "root_filesystem": "read-only",
            "capabilities": "dropped-all",
            "mounts": "none",
            "docker_socket_inside_container": False,
        },
        "inventory": json.loads(result.stdout),
        "assessment": (
            "Package metadata inventory only. It is not a legal review or "
            "redistribution approval; reconcile all notices and licenses "
            "before shipping an image."
        ),
    }
    serialized = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(serialized, encoding="utf-8")
    sys.stdout.write(serialized)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
