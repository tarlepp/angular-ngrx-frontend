#!/usr/bin/env python3

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
CHECKS = [
    "lint:ts",
    "lint:scss",
    "lint:md",
    "lint:skills",
    "test:skills",
    "workflow validation",
    "test --watch=false --browsers=ChromeHeadless",
]


class PrePrChecksTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="pre-pr checks ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.scripts = self.root / "scripts"
        self.scripts.mkdir()
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.log = self.root / "calls"
        shutil.copyfile(ROOT / "scripts/pre-pr-checks.sh", self.scripts / "pre-pr-checks.sh")
        shutil.copyfile(ROOT / "Makefile", self.root / "Makefile")
        self.write(self.bin / "yarn", """#!/usr/bin/env bash
if [[ "$PWD" != "$EXPECTED_ROOT" ]]; then exit 8; fi
printf '%s\\n' "$*" >> "$CALL_LOG"
if [[ "$*" == "${FAIL_CHECK:-}" ]]; then exit 7; fi
""")
        self.write(self.scripts / "lint-workflows.sh", """#!/usr/bin/env bash
if [[ "$PWD" != "$EXPECTED_ROOT" ]]; then exit 8; fi
printf '%s\\n' 'workflow validation' >> "$CALL_LOG"
if [[ "${FAIL_CHECK:-}" == 'workflow validation' ]]; then exit 7; fi
exit 0
""")
        self.write(self.bin / "docker", """#!/usr/bin/env bash
printf 'docker %s\\n' "$*" >> "$CALL_LOG"
if [[ "$*" == 'compose ps --status running --services' ]]; then
    if [[ "${DOCKER_RUNNING:-}" == yes ]]; then printf 'node\\n'; fi
    exit 0
fi
exit "${DOCKER_STATUS:-0}"
""")
        self.env = {
            **os.environ,
            "PATH": f"{self.bin}:{os.environ['PATH']}",
            "CALL_LOG": str(self.log),
            "EXPECTED_ROOT": str(self.root),
            "FAIL_CHECK": "",
            "DOCKER_STATUS": "0",
            "NO_COLOR": "1",
        }

    def write(self, path, text):
        path.write_text(text, encoding="utf-8")
        path.chmod(0o755)

    def calls(self):
        return self.log.read_text(encoding="utf-8").splitlines() if self.log.exists() else []

    def run_checks(self, *args, fail=""):
        return subprocess.run(
            ["bash", str(self.scripts / "pre-pr-checks.sh"), *args],
            cwd=self.bin, env={**self.env, "FAIL_CHECK": fail},
            text=True, capture_output=True, check=False,
        )

    def run_make(self, *args, running="yes", docker_status="0"):
        return subprocess.run(
            ["make", "--no-print-directory", "-C", str(self.root),
             "EXECUTION_ENV=development", *args, "pre-pr-checks"],
            env={**self.env, "DOCKER_STATUS": docker_status, "DOCKER_RUNNING": running},
            text=True, capture_output=True, check=False,
        )

    def test_runs_checks_from_repository_root_in_order(self):
        result = self.run_checks()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), CHECKS)
        self.assertIn("Local pre-PR checks passed.", result.stdout)
        self.assertIn("Translation", result.stdout)

    def test_stops_at_each_failure_and_preserves_exit_code(self):
        for index, check in enumerate(CHECKS):
            with self.subTest(check=check):
                self.log.unlink(missing_ok=True)
                result = self.run_checks(fail=check)
                self.assertEqual(result.returncode, 7, result.stderr)
                self.assertEqual(self.calls(), CHECKS[:index + 1])
                self.assertIn("failed (exit 7)", result.stderr)
                self.assertNotIn("Local pre-PR checks passed.", result.stdout)

    def test_rejects_arguments_without_running_checks(self):
        result = self.run_checks("--all")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Usage:", result.stderr)
        self.assertEqual(self.calls(), [])

    def test_make_runs_inside_container_and_dry_run_does_not_execute(self):
        result = self.run_make("INSIDE_DOCKER=1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), CHECKS)
        self.log.unlink()
        result = self.run_make("-n", "INSIDE_DOCKER=1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [])

    def test_make_does_not_hide_a_failed_container_check(self):
        self.env["FAIL_CHECK"] = "lint:scss"
        result = self.run_make("INSIDE_DOCKER=1")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.calls(), CHECKS[:2])
        self.assertNotIn("Local pre-PR checks passed.", result.stdout)

    def test_make_delegates_to_running_container_and_propagates_failure(self):
        result = self.run_make("INSIDE_DOCKER=0", docker_status="9")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(self.calls()), 2)
        self.assertEqual(self.calls()[0], "docker compose ps --status running --services")
        self.assertIn("node make --no-print-directory pre-pr-checks", self.calls()[1])

    def test_make_fails_when_container_is_stopped(self):
        result = self.run_make("INSIDE_DOCKER=0", running="")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("make start", result.stderr)
        self.assertEqual(self.calls(), ["docker compose ps --status running --services"])


if __name__ == "__main__":
    unittest.main()
