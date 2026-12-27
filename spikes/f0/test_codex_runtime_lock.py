import json
import unittest
from pathlib import Path
from urllib.parse import urlparse


RUNTIME = Path(__file__).parent / "codex-runtime"
EXPECTED_VERSION = "0.180.0-alpha.5.1"
PLATFORM_PACKAGES = {
    "@openai/codex-darwin-arm64": ("darwin", "arm64"),
    "@openai/codex-darwin-x64": ("darwin", "x64"),
    "@openai/codex-linux-arm64": ("linux", "arm64"),
    "@openai/codex-linux-x64": ("linux", "x64"),
    "@openai/codex-win32-arm64": ("win32", "arm64"),
    "@openai/codex-win32-x64": ("win32", "x64"),
}


class CodexRuntimeLockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package = json.loads((RUNTIME / "package.json").read_text(encoding="utf-8"))
        cls.lock = json.loads((RUNTIME / "package-lock.json").read_text(encoding="utf-8"))
        cls.packages = cls.lock["packages"]

    def test_project_declares_only_the_existing_exact_codex_runtime(self):
        self.assertTrue(self.package["private"])
        self.assertEqual(self.package["dependencies"], {"@openai/codex": EXPECTED_VERSION})
        self.assertEqual(self.lock["lockfileVersion"], 3)
        self.assertEqual(self.lock["packages"][""]["dependencies"], self.package["dependencies"])

    def test_wrapper_has_no_unpinned_transitive_dependencies(self):
        wrapper = self.packages["node_modules/@openai/codex"]
        self.assertEqual(wrapper["version"], EXPECTED_VERSION)
        self.assertNotIn("dependencies", wrapper)
        self.assertTrue(wrapper["integrity"].startswith("sha512-"))

    def test_platform_packages_have_no_declared_js_dependencies(self):
        for package_name in PLATFORM_PACKAGES:
            record = self.packages[f"node_modules/{package_name}"]
            self.assertEqual(record.get("dependencies", {}), {})
            self.assertEqual(record.get("optionalDependencies", {}), {})

    def test_all_platform_aliases_are_exact_and_match_the_wrapper(self):
        wrapper = self.packages["node_modules/@openai/codex"]
        self.assertEqual(set(wrapper["optionalDependencies"]), set(PLATFORM_PACKAGES))
        for package_name, (operating_system, cpu) in PLATFORM_PACKAGES.items():
            record = self.packages[f"node_modules/{package_name}"]
            expected_version = f"{EXPECTED_VERSION}-{operating_system}-{cpu}"
            self.assertTrue(record["optional"])
            self.assertEqual(record["name"], "@openai/codex")
            self.assertEqual(record["version"], expected_version)
            self.assertEqual(
                wrapper["optionalDependencies"][package_name],
                f"npm:@openai/codex@{expected_version}",
            )
            self.assertEqual(record["os"], [operating_system])
            self.assertEqual(record["cpu"], [cpu])
            self.assertTrue(record["integrity"].startswith("sha512-"))

    def test_every_locked_tarball_is_on_the_exact_public_registry(self):
        resolved = [item for item in self.packages.values() if "resolved" in item]
        self.assertEqual(len(resolved), 7)
        for item in resolved:
            parsed = urlparse(item["resolved"])
            self.assertEqual(parsed.scheme, "https")
            self.assertEqual(parsed.netloc, "registry.npmjs.org")
            self.assertTrue(item["integrity"].startswith("sha512-"))
            self.assertNotIn("@", parsed.netloc)


if __name__ == "__main__":
    unittest.main()
