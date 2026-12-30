import unittest

from verify_apk_package_lock import parse_installed_database, verify_records


APK_DATABASE = """P:alpine-baselayout
V:3.7.2-r1
A:aarch64
C:Q17hOhjufinXWHIBdAPVnASE2s2WM=
c:60a7585bbab2fa0f762504eb617dbca90216e31f
o:alpine-baselayout
L:GPL-2.0-only

P:ca-certificates-bundle
V:20250619-r0
A:aarch64
C:Q1LrKp2examplechecksum==
c:7cd85c0f8654df6b51fd59404dd48b16abf2e371
o:ca-certificates
L:MPL-2.0
"""


def sample_lock(records):
    projected = [
        {key: record[key] for key in (
            "name", "version", "architecture", "checksum", "build_commit", "origin", "license"
        )}
        for record in records
    ]
    return {"package_record_count": len(projected), "packages": projected}


class ApkPackageLockTests(unittest.TestCase):
    def test_parses_all_record_fields_and_sorts_packages(self):
        records = parse_installed_database(APK_DATABASE)
        self.assertEqual([record["name"] for record in records], [
            "alpine-baselayout", "ca-certificates-bundle"
        ])
        self.assertEqual(records[0]["checksum"], "Q17hOhjufinXWHIBdAPVnASE2s2WM=")
        self.assertEqual(records[1]["architecture"], "aarch64")

    def test_exact_inventory_passes(self):
        records = parse_installed_database(APK_DATABASE)
        verify_records(sample_lock(records), records)

    def test_checksum_change_fails(self):
        records = parse_installed_database(APK_DATABASE)
        lock = sample_lock(records)
        lock["packages"][0]["checksum"] = "different"
        with self.assertRaisesRegex(ValueError, "alpine-baselayout"):
            verify_records(lock, records)

    def test_extra_or_missing_package_fails(self):
        records = parse_installed_database(APK_DATABASE)
        lock = sample_lock(records[:-1])
        with self.assertRaisesRegex(ValueError, "ca-certificates-bundle"):
            verify_records(lock, records)

    def test_missing_required_apk_field_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "missing: checksum"):
            parse_installed_database("P:broken\nV:1-r0\nA:aarch64\n")


if __name__ == "__main__":
    unittest.main()
