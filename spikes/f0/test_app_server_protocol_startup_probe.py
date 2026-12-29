from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from app_server_protocol_startup_probe import expected_codex_cli_version


class ExpectedCodexCliVersionTests(unittest.TestCase):
    def test_defaults_to_the_legacy_alpha_profile(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(
                expected_codex_cli_version(), "codex-cli 0.180.0-alpha.5.1"
            )

    def test_can_select_only_the_stable_profile(self) -> None:
        with patch.dict(os.environ, {"HABITAT_F0_CODEX_PROFILE": "stable_0_180_0"}, clear=True):
            self.assertEqual(expected_codex_cli_version(), "codex-cli 0.180.0")

    def test_rejects_an_unknown_runtime_profile(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "unsupported_codex_version_profile"):
            expected_codex_cli_version("unrecognized")


if __name__ == "__main__":
    unittest.main()
