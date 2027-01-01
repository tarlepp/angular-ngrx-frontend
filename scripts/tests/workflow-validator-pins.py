#!/usr/bin/env python3
"""
Workflow Validator Pin Tests

Usage:
  make test-workflow-validator-pins

Details:
  Tests scripts/workflow-validator-pins.py with the real inventory and with
  invalid temporary ones. Does not use the network.

Callers:
  Makefile targets test-workflow-validator-pins and test-scripts.
"""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/workflow-validator-pins.py"
INVENTORY = ROOT / "scripts/workflow-validator-pins.json"


class WorkflowValidatorPinsTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="validator-pins-")
        self.addCleanup(self.temporary.cleanup)
        self.inventory = Path(self.temporary.name) / "pins.json"
        self.valid = json.loads(INVENTORY.read_text(encoding="utf-8"))

    def run_report(self, inventory=None):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--report", "--inventory",
             str(inventory or self.inventory)],
            text=True,
            capture_output=True,
            check=False,
        )

    def write_json(self, value):
        self.inventory.write_text(json.dumps(value), encoding="utf-8")

    def test_reports_versions_and_architecture_checksums_without_network(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--report", "--inventory", str(INVENTORY)],
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertIn("| actionlint | 1.7.12 | amd64 | `8aca8db9", result.stdout)
        self.assertIn("| shellcheck | v0.11.0 | arm64 | `68a81331", result.stdout)
        self.assertIn("| zizmor | v1.33.1 | amd64 | `3e6a301c", result.stdout)

    def test_returns_selected_download_url_and_checksum(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--get", "shellcheck", "arm64",
             "--inventory", str(INVENTORY)],
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip().split("\t"), [
            "https://github.com/koalaman/shellcheck/releases/download/v0.11.0/"
            "shellcheck-v0.11.0.linux.aarch64.tar.gz",
            "68a8133197a50beb8803f8d42f9908d1af1c5540d4bb05fdfca8c1fa47decefc",
            "shellcheck-v0.11.0/shellcheck",
        ])

    def test_rejects_unknown_fields(self):
        self.valid["unexpected"] = True
        self.write_json(self.valid)

        result = self.run_report()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unknown field", result.stderr)

    def test_rejects_missing_architecture(self):
        del self.valid["validators"]["zizmor"]["assets"]["arm64"]
        self.write_json(self.valid)

        result = self.run_report()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("arm64", result.stderr)

    def test_rejects_invalid_checksum(self):
        self.valid["validators"]["actionlint"]["assets"]["amd64"]["sha256"] = "not-a-checksum"
        self.write_json(self.valid)

        result = self.run_report()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("sha256", result.stderr)

    def test_rejects_unexpected_release_url(self):
        self.valid["validators"]["shellcheck"]["assets"]["arm64"]["url"] = \
            "https://example.com/shellcheck.tar.gz"
        self.write_json(self.valid)

        result = self.run_report()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(".url", result.stderr)

    def test_rejects_unexpected_archive_member(self):
        self.valid["validators"]["shellcheck"]["assets"]["amd64"]["archive_member"] = "shellcheck"
        self.write_json(self.valid)

        result = self.run_report()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("archive_member", result.stderr)

    def test_rejects_duplicate_json_keys(self):
        self.inventory.write_text(
            '{"schema_version": 1, "schema_version": 1, "validators": {}}',
            encoding="utf-8",
        )

        result = self.run_report()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("duplicate JSON key", result.stderr)


if __name__ == "__main__":
    unittest.main()
