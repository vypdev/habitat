from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import runtime_license_snapshot as snapshot


class RuntimeLicenseSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "install"
        self.root.mkdir()
        (self.root / "package.json").write_text(json.dumps({
            "name": "habitat-f0-codex-stable-candidate",
            "version": "0.0.0",
            "private": True,
            "dependencies": {"@openai/codex": "0.180.0"},
        }), encoding="utf-8")
        self.wrapper = self.root / "node_modules/@openai/codex"
        self.platform = self.root / "node_modules/@openai/codex-linux-x64"
        self.wrapper.mkdir(parents=True)
        self.platform.mkdir(parents=True)
        (self.wrapper / "package.json").write_text(json.dumps({
            "name": "@openai/codex", "version": "0.180.0", "license": "Apache-2.0",
        }), encoding="utf-8")
        (self.wrapper / "LICENSE").write_text("wrapper notice\n", encoding="utf-8")
        (self.platform / "package.json").write_text(json.dumps({
            "name": "@openai/codex", "version": "0.180.0-linux-x64", "license": "Apache-2.0",
        }), encoding="utf-8")
        vendor_target = self.platform / "vendor/x86_64-unknown-linux-musl"
        binary = vendor_target / "bin/codex"
        binary.parent.mkdir(parents=True)
        binary.write_bytes(b"synthetic codex binary")
        voice = vendor_target / "codex-resources/voice"
        (voice / "licenses").mkdir(parents=True)
        (voice / "licenses/THIRD-PARTY.txt").write_text("synthetic voice license\n", encoding="utf-8")
        (voice / "NOTICE.md").write_text("synthetic notice\n", encoding="utf-8")
        self.manifest = voice / "manifest.json"
        self.manifest.write_text(json.dumps({
            "appVersion": "0.180.0",
            "appTarget": "x86_64-unknown-linux-musl",
            "sha256": {"bin/codex": hashlib.sha256(binary.read_bytes()).hexdigest()},
        }), encoding="utf-8")
        self.lock_path = self.root / "package-lock.json"
        self.lock_path.write_text(json.dumps({
            "lockfileVersion": 3,
            "packages": {
                "": {"dependencies": {"@openai/codex": "0.180.0"}},
                "node_modules/@openai/codex": {
                    "version": "0.180.0", "resolved": "https://registry.npmjs.org/codex.tgz",
                    "integrity": "sha512-synthetic", "license": "Apache-2.0",
                },
                "node_modules/@openai/codex-linux-x64": {
                    "version": "0.180.0-linux-x64", "resolved": "https://registry.npmjs.org/codex-x64.tgz",
                    "integrity": "sha512-synthetic", "license": "Apache-2.0", "optional": True,
                },
            },
        }), encoding="utf-8")

    def test_inventory_matches_installed_packages_bundle_and_notice_hashes(self):
        report = snapshot.build_inventory(
            self.root, self.lock_path, node_version="v24.20.0", npm_version="11.19.0",
        )
        self.assertEqual(report["runtime_version"], "0.180.0")
        self.assertEqual(report["toolchain"], {"node": "v24.20.0", "npm": "11.19.0"})
        self.assertEqual(report["installed_package_count"], 2)
        self.assertEqual(report["codex_bundle"]["source_manifest_hashes_verified"], 1)
        self.assertEqual(report["codex_bundle"]["voice_notice"]["path"], "NOTICE.md")
        self.assertEqual(report["codex_bundle"]["voice_license_files"][0]["path"], "licenses/THIRD-PARTY.txt")

    def test_bundle_integrity_mismatch_fails_closed(self):
        target = self.platform / "vendor/x86_64-unknown-linux-musl/bin/codex"
        target.write_bytes(b"changed binary")
        with self.assertRaisesRegex(ValueError, "codex_bundle_file_hash_mismatch"):
            snapshot.build_inventory(self.root, self.lock_path)

    def test_inventory_accepts_an_explicit_alpha_pin(self):
        alpha_version = "0.181.0-alpha.33"
        package_path = self.root / "package.json"
        package = json.loads(package_path.read_text(encoding="utf-8"))
        package["dependencies"]["@openai/codex"] = alpha_version
        package_path.write_text(json.dumps(package), encoding="utf-8")
        wrapper_manifest = self.wrapper / "package.json"
        wrapper = json.loads(wrapper_manifest.read_text(encoding="utf-8"))
        wrapper["version"] = alpha_version
        wrapper_manifest.write_text(json.dumps(wrapper), encoding="utf-8")
        platform_manifest = self.platform / "package.json"
        platform = json.loads(platform_manifest.read_text(encoding="utf-8"))
        platform["version"] = f"{alpha_version}-linux-x64"
        platform_manifest.write_text(json.dumps(platform), encoding="utf-8")
        manifest = json.loads(self.manifest.read_text(encoding="utf-8"))
        manifest["appVersion"] = alpha_version
        self.manifest.write_text(json.dumps(manifest), encoding="utf-8")
        lock = json.loads(self.lock_path.read_text(encoding="utf-8"))
        lock["packages"][""]["dependencies"]["@openai/codex"] = alpha_version
        lock["packages"]["node_modules/@openai/codex"]["version"] = alpha_version
        lock["packages"]["node_modules/@openai/codex-linux-x64"]["version"] = f"{alpha_version}-linux-x64"
        self.lock_path.write_text(json.dumps(lock), encoding="utf-8")

        report = snapshot.build_inventory(
            self.root, self.lock_path, expected_version=alpha_version,
        )

        self.assertEqual(report["runtime_version"], alpha_version)

    def test_unexpected_installed_package_fails_closed(self):
        extra = self.root / "node_modules/unexpected"
        extra.mkdir(parents=True)
        (extra / "package.json").write_text(json.dumps({"name": "unexpected", "version": "1.0.0"}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unexpected_installed_package"):
            snapshot.build_inventory(self.root, self.lock_path)


if __name__ == "__main__":
    unittest.main()
