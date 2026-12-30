#!/usr/bin/env python3
"""Inventory the exact installed F0 Codex npm graph and bundled notices."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("json_object_required")
    return value


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
    except (OSError, ValueError):
        return False
    return True


def _license_files(package_root: Path) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    for current, directories, filenames in os.walk(package_root, followlinks=False):
        directories[:] = sorted(
            name for name in directories
            if not (Path(current) / name).is_symlink()
        )
        for filename in sorted(filenames):
            path = Path(current) / filename
            under_license_dir = any(
                part.lower() == "licenses"
                for part in path.relative_to(package_root).parts[:-1]
            )
            if not under_license_dir and not filename.lower().startswith(("license", "notice", "copying")):
                continue
            if not path.is_file() or path.is_symlink() or not _is_within(path, package_root):
                continue
            found.append({
                "path": path.relative_to(package_root).as_posix(),
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            })
    return sorted(found, key=lambda row: row["path"])


def _package_inventory(install_root: Path, lock: dict[str, Any]) -> list[dict[str, Any]]:
    entries = lock.get("packages")
    if not isinstance(entries, dict):
        raise ValueError("lock_packages_missing")
    node_modules = install_root / "node_modules"
    locked_paths = {
        path for path in entries
        if isinstance(path, str) and path.startswith("node_modules/")
    }
    installed_paths: set[str] = set()
    for manifest_path in node_modules.rglob("package.json"):
        if manifest_path.is_symlink() or not _is_within(manifest_path, install_root):
            continue
        installed_paths.add(manifest_path.parent.relative_to(install_root).as_posix())
    if installed_paths - locked_paths:
        raise ValueError("unexpected_installed_package")
    output: list[dict[str, Any]] = []
    for lock_path, record in sorted(entries.items()):
        if not lock_path.startswith("node_modules/"):
            continue
        if not isinstance(record, dict):
            raise ValueError("lock_package_record_invalid")
        package_root = install_root / lock_path
        manifest_path = package_root / "package.json"
        installed = manifest_path.is_file() and _is_within(manifest_path, install_root)
        actual: dict[str, Any] | None = None
        if installed:
            manifest = _read_json(manifest_path)
            if manifest.get("version") != record.get("version"):
                raise ValueError("installed_package_version_mismatch")
            if record.get("name") and manifest.get("name") != record.get("name"):
                raise ValueError("installed_package_name_mismatch")
            actual = {
                "name": manifest.get("name"),
                "version": manifest.get("version"),
                "license": manifest.get("license"),
                "legacy_licenses": manifest.get("licenses"),
                "manifest_sha256": sha256_file(manifest_path),
                "license_files": _license_files(package_root),
            }
        output.append({
            "lock_path": lock_path,
            "version": record.get("version"),
            "resolved": record.get("resolved"),
            "integrity": record.get("integrity"),
            "declared_license": record.get("license"),
            "optional": bool(record.get("optional", False)),
            "installed": installed,
            "installed_metadata": actual,
        })
    return output


def _codex_bundle(install_root: Path, expected_version: str) -> dict[str, Any]:
    node_modules = install_root / "node_modules"
    manifests = sorted(
        node_modules.glob("@openai/codex-*/vendor/*/codex-resources/voice/manifest.json")
    )
    if not manifests:
        manifests = sorted(
            node_modules.glob(
                "@openai/codex/node_modules/@openai/codex-*/vendor/*/codex-resources/voice/manifest.json"
            )
        )
    if len(manifests) != 1:
        raise ValueError("codex_voice_manifest_count_invalid")
    voice = manifests[0].parent
    manifest_path = manifests[0]
    manifest = _read_json(manifest_path)
    app_version = manifest.get("appVersion")
    if app_version != expected_version:
        raise ValueError("codex_bundle_version_mismatch")
    app_target = manifest.get("appTarget")
    hashes = manifest.get("sha256")
    if not isinstance(app_target, str) or not isinstance(hashes, dict) or not hashes:
        raise ValueError("codex_bundle_manifest_invalid")
    vendor_root = voice.parents[2]
    target_root = (vendor_root / app_target).resolve()
    if not _is_within(target_root, vendor_root):
        raise ValueError("codex_bundle_target_out_of_scope")
    verified = 0
    mismatched: list[str] = []
    for relative, expected in sorted(hashes.items()):
        if not isinstance(relative, str) or not isinstance(expected, str):
            raise ValueError("codex_bundle_hash_record_invalid")
        path = (target_root / relative).resolve()
        if not _is_within(path, target_root) or not path.is_file():
            mismatched.append(relative)
            continue
        if sha256_file(path) == expected:
            verified += 1
        else:
            mismatched.append(relative)
    if mismatched or verified != len(hashes):
        raise ValueError("codex_bundle_file_hash_mismatch")
    binary_relative = "bin/codex"
    if binary_relative not in hashes:
        raise ValueError("codex_binary_hash_missing")
    license_root = voice / "licenses"
    if not license_root.is_dir() or license_root.is_symlink():
        raise ValueError("codex_voice_licenses_missing")
    voice_licenses = _license_files(voice)
    notice = next((item for item in voice_licenses if item["path"] == "NOTICE.md"), None)
    licenses = [item for item in voice_licenses if item["path"].startswith("licenses/")]
    if notice is None or not licenses:
        raise ValueError("codex_voice_notice_or_licenses_missing")
    return {
        "app_version": app_version,
        "app_target": app_target,
        "manifest_sha256": sha256_file(manifest_path),
        "source_manifest_hash_entries": len(hashes),
        "source_manifest_hashes_verified": verified,
        "codex_binary_sha256": hashes[binary_relative],
        "voice_notice": notice,
        "voice_license_files": licenses,
    }


def build_inventory(
    install_root: Path,
    lock_path: Path,
    *,
    expected_version: str = "0.180.0",
    node_version: str = "unspecified",
    npm_version: str = "unspecified",
) -> dict[str, Any]:
    if install_root.is_symlink():
        raise ValueError("install_root_invalid")
    install_root = install_root.resolve()
    lock_path = lock_path.resolve()
    if not install_root.is_dir() or not lock_path.is_file():
        raise ValueError("install_root_invalid")
    lock = _read_json(lock_path)
    if lock.get("lockfileVersion") != 3:
        raise ValueError("lockfile_version_unsupported")
    root_package = _read_json(install_root / "package.json")
    if root_package.get("dependencies") != {"@openai/codex": expected_version}:
        raise ValueError("runtime_dependency_pin_mismatch")
    packages = _package_inventory(install_root, lock)
    installed = [package for package in packages if package["installed"]]
    required = {
        "node_modules/@openai/codex": expected_version,
        "node_modules/@openai/codex-linux-x64": f"{expected_version}-linux-x64",
    }
    for required_path, version in required.items():
        record = next((package for package in packages if package["lock_path"] == required_path), None)
        if record is None or record["version"] != version or not record["installed"]:
            raise ValueError("required_codex_package_missing_or_mismatched")
    return {
        "schema_version": 1,
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "runtime_version": expected_version,
        "target": "linux-x64-native",
        "toolchain": {"node": node_version, "npm": npm_version},
        "install_method": "npm ci --ignore-scripts",
        "registry": "https://registry.npmjs.org",
        "package_lock_sha256": sha256_file(lock_path),
        "lock_package_count": len(packages),
        "installed_package_count": len(installed),
        "packages": packages,
        "codex_bundle": _codex_bundle(install_root, expected_version),
        "assessment": (
            "Exact pinned npm graph and bundled notice metadata snapshot. "
            "This is not a legal review or redistribution approval."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--install-root", type=Path, required=True)
    parser.add_argument("--lock", type=Path, required=True)
    parser.add_argument("--expected-version", default="0.180.0")
    parser.add_argument("--node-version", required=True)
    parser.add_argument("--npm-version", required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = build_inventory(
        args.install_root,
        args.lock,
        expected_version=args.expected_version,
        node_version=args.node_version,
        npm_version=args.npm_version,
    )
    serialized = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output is not None:
        args.output.write_text(serialized, encoding="utf-8")
    print(serialized, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
