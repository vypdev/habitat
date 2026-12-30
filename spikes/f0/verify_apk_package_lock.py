#!/usr/bin/env python3
"""Verify an installed Alpine package database against a captured inventory."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


FIELDS = ("name", "version", "architecture", "checksum", "build_commit", "origin", "license")
REQUIRED_FIELDS = ("name", "version", "architecture", "checksum")


def parse_installed_database(text: str) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for block in text.split("\n\n"):
        raw: dict[str, list[str]] = {}
        for line in block.splitlines():
            if len(line) > 2 and line[1] == ":":
                raw.setdefault(line[0], []).append(line[2:])
        if "P" not in raw:
            continue
        record = {
            "name": raw["P"][0],
            "version": raw.get("V", [None])[0],
            "architecture": raw.get("A", [None])[0],
            "checksum": raw.get("C", [None])[0],
            "build_commit": raw.get("c", [None])[0],
            "origin": raw.get("o", [None])[0],
            "license": raw.get("L", [None])[0],
        }
        missing = [field for field in REQUIRED_FIELDS if not record[field]]
        if missing:
            raise ValueError(f"APK record {record['name']} is missing: {', '.join(missing)}")
        records.append(record)
    records.sort(key=lambda item: (item["name"], item["version"]))
    names = [item["name"] for item in records]
    if len(names) != len(set(names)):
        raise ValueError("APK database contains duplicate package names")
    return records


def project_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{field: record.get(field) for field in FIELDS} for record in records]


def verify_records(lock: dict[str, Any], records: list[dict[str, Any]]) -> None:
    expected = lock.get("packages")
    if not isinstance(expected, list):
        raise ValueError("APK inventory has no package list")
    projected = project_records(records)
    if lock.get("package_record_count") != len(expected):
        raise ValueError("APK inventory count does not match its package list")
    if projected != expected:
        expected_by_name = {item.get("name"): item for item in expected}
        actual_by_name = {item.get("name"): item for item in projected}
        differences = []
        for name in sorted(set(expected_by_name) | set(actual_by_name)):
            if expected_by_name.get(name) != actual_by_name.get(name):
                differences.append(name)
        raise ValueError("installed APK inventory differs: " + ", ".join(differences[:20]))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lock", required=True, type=Path)
    parser.add_argument("--installed-db", type=Path, default=Path("/lib/apk/db/installed"))
    args = parser.parse_args()
    lock = json.loads(args.lock.read_text(encoding="utf-8"))
    records = parse_installed_database(args.installed_db.read_text(encoding="utf-8"))
    verify_records(lock, records)
    print(json.dumps({
        "result": "pass",
        "platform": lock.get("platform"),
        "package_record_count": len(records),
        "image": lock.get("image"),
        "image_id": lock.get("image_id"),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
