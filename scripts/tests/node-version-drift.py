#!/usr/bin/env python3
"""
Node.js Version Pin Check Tests

Usage:
  make test-node-version-drift

Details:
  Tests scripts/node-version-drift.py with temporary Dockerfile and action
  files. The Make target also checks the real files first.

Callers:
  Makefile targets test-node-version-drift and test-scripts.
"""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/node-version-drift.py"


class NodeVersionDriftTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="node-version-drift-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / ".github/actions/setup-yarn").mkdir(parents=True)
        self.dockerfile = self.root / "Dockerfile"
        self.action = self.root / ".github/actions/setup-yarn/action.yml"
        self.write_sources()

    def write_sources(self, dependencies="26.15.1", development="26.15.1",
                      node_version="26.15.1", label="26.15.1"):
        self.dockerfile.write_text(
            f"FROM node:{dependencies}-trixie AS dependencies\n"
            f"FROM node:{development}-trixie-slim AS development\n",
            encoding="utf-8",
        )
        self.action.write_text(
            "runs:\n  using: composite\n  steps:\n"
            f"    - name: Use Node.js {label}\n"
            "      uses: actions/setup-node@0000000000000000000000000000000000000000\n"
            f"      with:\n        node-version: {node_version}\n",
            encoding="utf-8",
        )

    def check(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.root)],
            text=True,
            capture_output=True,
            check=False,
        )

    def assert_rejected(self, message):
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn(message, result.stderr)

    def test_accepts_aligned_docker_stages_and_setup_action(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertIn("Node version pins are aligned: 26.15.1", result.stdout)

    def test_rejects_divergent_docker_stages(self):
        self.write_sources(development="26.15.0")
        self.assert_rejected("Dockerfile development stage")

    def test_rejects_divergent_dependencies_stage(self):
        self.write_sources(dependencies="26.15.0")
        self.assert_rejected("Dockerfile dependencies stage")

    def test_rejects_divergent_action_pin(self):
        self.write_sources(node_version="26.15.0")
        self.assert_rejected("node-version")

    def test_rejects_divergent_action_label(self):
        self.write_sources(label="26.15.0")
        self.assert_rejected("displayed Node.js label")

    def test_rejects_missing_docker_stage(self):
        self.dockerfile.write_text("FROM node:26.15.1-trixie AS dependencies\n", encoding="utf-8")
        self.assert_rejected("Dockerfile development stage is missing")

    def test_rejects_missing_action_node_pin(self):
        self.action.write_text("runs:\n  using: composite\n  steps: []\n", encoding="utf-8")
        self.assert_rejected("node-version is missing")

    def test_rejects_missing_action_label(self):
        self.action.write_text(
            "runs:\n  using: composite\n  steps:\n"
            "    - uses: actions/setup-node@0000000000000000000000000000000000000000\n"
            "      with:\n        node-version: 26.15.1\n",
            encoding="utf-8",
        )
        self.assert_rejected("displayed Node.js label is missing")

    def test_rejects_malformed_docker_pin(self):
        self.write_sources(dependencies="latest")
        self.assert_rejected("Dockerfile dependencies stage has malformed Node version")

    def test_rejects_malformed_development_docker_pin(self):
        self.write_sources(development="v26.15")
        self.assert_rejected("Dockerfile development stage has malformed Node version")

    def test_rejects_malformed_action_pin(self):
        self.write_sources(node_version="v26.15")
        self.assert_rejected("node-version has malformed Node version")


if __name__ == "__main__":
    unittest.main()
