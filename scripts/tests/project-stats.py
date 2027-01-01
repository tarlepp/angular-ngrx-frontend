#!/usr/bin/env python3
"""
Project Statistics Tests

Usage:
  make test-project-stats

Details:
  Tests scripts/project-stats.sh and scripts/project-stats.py with copies in a
  temporary directory.

Callers:
  Makefile targets test-project-stats and test-scripts.
"""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


class ProjectStatsTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="project stats ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.src = self.root / "src"
        self.src.mkdir()
        self.scripts = self.root / "scripts"
        self.scripts.mkdir()
        shutil.copyfile(ROOT / "scripts/project-stats.sh", self.scripts / "project-stats.sh")
        implementation = ROOT / "scripts/project-stats.py"
        if implementation.exists():
            shutil.copyfile(implementation, self.scripts / implementation.name)

    def write(self, name, data):
        path = self.src / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def report(self, cwd=None):
        return subprocess.run(
            ["bash", str(self.scripts / "project-stats.sh")],
            cwd=cwd or self.root, stdin=subprocess.DEVNULL,
            capture_output=True, text=True, timeout=10, check=False,
        )

    def rows(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        return {
            values[0]: (int(values[1]), int(values[2]))
            for line in result.stdout.splitlines()[2:]
            if len(values := line.split()) == 3
        }

    def test_combines_mixed_case_extension_line_counts(self):
        self.write("lower.ts", b"one\ntwo\n")
        self.write("nested/upper.TS", b"three\nfour\nfive\n")
        self.assertEqual(self.rows(self.report()), {".ts": (2, 5), "Total:": (2, 5)})

    def test_binary_files_count_as_files_but_not_lines(self):
        self.write("text.txt", b"one\nunterminated")
        self.write("binary.bin", b"\n" * 70000 + b"\0\n")
        self.assertEqual(
            self.rows(self.report()),
            {".bin": (1, 0), ".txt": (1, 1), "Total:": (2, 1)},
        )

    def test_handles_unusual_filenames_and_extensionless_totals(self):
        self.write("with spaces.ts", b"one\n")
        self.write("with\nnewline.ts", b"two\nthree\n")
        self.write("LICENSE", b"four\n")
        self.assertEqual(self.rows(self.report()), {".ts": (2, 3), "Total:": (3, 4)})

    def test_missing_source_fails_without_a_report(self):
        self.src.rmdir()
        result = self.report()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("Project statistics failed:", result.stderr)

    def test_empty_source_reports_zero_totals(self):
        self.assertEqual(self.rows(self.report()), {"Total:": (0, 0)})

    def test_ignores_symlink_files_and_directories(self):
        self.write("real.ts", b"one\n")
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "other.ts").write_bytes(b"two\nthree\n")
        (self.src / "linked.ts").symlink_to(outside / "other.ts")
        (self.src / "linked-dir").symlink_to(outside, target_is_directory=True)
        self.assertEqual(self.rows(self.report()), {".ts": (1, 1), "Total:": (1, 1)})

    def test_reports_own_repository_when_called_elsewhere(self):
        self.write("real.ts", b"one\n")
        self.assertEqual(
            self.rows(self.report(cwd=self.scripts)),
            {".ts": (1, 1), "Total:": (1, 1)},
        )

    @unittest.skipIf(os.geteuid() == 0, "Permission checks require an unprivileged user")
    def test_unreadable_file_fails_without_partial_totals(self):
        self.write("readable.ts", b"one\n")
        unreadable = self.write("unreadable.ts", b"two\n")
        unreadable.chmod(0)
        self.addCleanup(unreadable.chmod, 0o600)
        result = self.report()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("Project statistics failed:", result.stderr)


if __name__ == "__main__":
    unittest.main()
