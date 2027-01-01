#!/usr/bin/env python3
"""
Local Pre-PR Check Tests

Usage:
  make test-pre-pr-checks

Details:
  Tests scripts/pre-pr-checks.sh in a temporary directory. Yarn, Git, Docker and
  workflow validation are replaced with stubs, so real checks are not run.

Callers:
  Makefile targets test-pre-pr-checks and test-scripts.
"""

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
    "test --watch=false",
]
DOC_CHECKS = ["lint:md", "lint:skills"]
BASE_SHA = "1" * 40
HEAD_SHA = "2" * 40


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
        shutil.copyfile(ROOT / "scripts/classify-ci-changes.py", self.scripts / "classify-ci-changes.py")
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
        self.write(self.bin / "git", """#!/usr/bin/env bash
while [[ "${1:-}" == --no-* ]]; do shift; done
case "${1:-}" in
    status)
        if [[ "${GIT_STATUS_FAILURE:-}" == yes ]]; then exit 1; fi
        printf '%s' "${GIT_STATUS_OUTPUT:-}"
        ;;
    ls-files)
        if [[ "${GIT_INDEX_FAILURE:-}" == yes ]]; then exit 1; fi
        printf '%s\\n' "${GIT_INDEX_OUTPUT:-H doc/guide.md}"
        ;;
    rev-parse)
        shift
        case "${1:-}" in
            --is-shallow-repository) printf '%s\\n' "${GIT_SHALLOW:-false}" ;;
            --verify)
                case "${2:-}" in
                    HEAD^{commit}) printf '%s\\n' "$HEAD_SHA" ;;
                    "$BASE_SHA^{commit}") printf '%s\\n' "$BASE_SHA" ;;
                    "$HEAD_SHA^{commit}") printf '%s\\n' "$HEAD_SHA" ;;
                    *) exit 1 ;;
                esac
                ;;
            *) exit 1 ;;
        esac
        ;;
    merge-base) printf '%s\\n' "$BASE_SHA" ;;
    diff)
        printf ':100644 100644 %s %s %s\\0%s\\0' \
            "$BASE_SHA" "$HEAD_SHA" "${GIT_DIFF_STATUS:-M}" "${GIT_DIFF_PATH:-doc/guide.md}"
        ;;
    *) exit 1 ;;
esac
""")
        self.env = {
            **os.environ,
            "PATH": f"{self.bin}:{os.environ['PATH']}",
            "CALL_LOG": str(self.log),
            "EXPECTED_ROOT": str(self.root),
            "FAIL_CHECK": "",
            "DOCKER_STATUS": "0",
            "NO_COLOR": "1",
            "BASE_SHA": BASE_SHA,
            "HEAD_SHA": HEAD_SHA,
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

    def run_make(self, *args, running="yes", docker_status="0", target="pre-pr-checks"):
        return subprocess.run(
            ["make", "--no-print-directory", "-C", str(self.root),
             "EXECUTION_ENV=development", *args, target],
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

    def test_targeted_checks_only_documentation_for_clean_allowlisted_range(self):
        self.env["PRE_PR_BASE"] = BASE_SHA
        result = self.run_checks("--targeted")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), DOC_CHECKS)
        self.assertIn("documentation-only", result.stdout)
        self.assertIn("hosted", result.stdout)

    def test_targeted_falls_back_when_worktree_is_not_clean(self):
        for status in ("M  doc/guide.md", " M doc/guide.md", "?? new.md"):
            with self.subTest(status=status):
                self.log.unlink(missing_ok=True)
                self.env.update({"PRE_PR_BASE": BASE_SHA, "GIT_STATUS_OUTPUT": status})
                result = self.run_checks("--targeted")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.calls(), CHECKS)
                self.assertIn("full", result.stdout + result.stderr)

    def test_targeted_falls_back_when_selection_is_not_proven(self):
        for settings in (
            {"PRE_PR_BASE": ""},
            {"PRE_PR_BASE": "HEAD^"},
            {"PRE_PR_BASE": BASE_SHA, "GIT_STATUS_FAILURE": "yes"},
            {"PRE_PR_BASE": BASE_SHA, "GIT_INDEX_FAILURE": "yes"},
            {"PRE_PR_BASE": BASE_SHA, "GIT_INDEX_OUTPUT": "h src/app/app.component.ts"},
            {"PRE_PR_BASE": BASE_SHA, "GIT_INDEX_OUTPUT": "S src/app/app.component.ts"},
            {"PRE_PR_BASE": BASE_SHA, "GIT_SHALLOW": "true"},
            {"PRE_PR_BASE": BASE_SHA, "GIT_DIFF_PATH": "src/app/app.component.ts"},
            {"PRE_PR_BASE": BASE_SHA, "GIT_DIFF_STATUS": "D"},
        ):
            with self.subTest(settings=settings):
                self.log.unlink(missing_ok=True)
                for key in ("PRE_PR_BASE", "GIT_STATUS_FAILURE", "GIT_INDEX_FAILURE",
                            "GIT_INDEX_OUTPUT", "GIT_SHALLOW", "GIT_DIFF_PATH",
                            "GIT_DIFF_STATUS"):
                    self.env.pop(key, None)
                self.env.update(settings)
                result = self.run_checks("--targeted")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.calls(), CHECKS)
                self.assertIn("full", result.stdout + result.stderr)

    def test_targeted_make_entrypoint_preserves_base(self):
        self.env["PRE_PR_BASE"] = BASE_SHA
        result = self.run_make("INSIDE_DOCKER=1", target="pre-pr-checks-targeted")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), DOC_CHECKS)

    def test_targeted_make_forwards_base_to_container(self):
        self.env["PRE_PR_BASE"] = BASE_SHA
        result = self.run_make("INSIDE_DOCKER=0", target="pre-pr-checks-targeted")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("-e PRE_PR_BASE", self.calls()[1])
        self.assertIn("node make --no-print-directory pre-pr-checks-targeted", self.calls()[1])

    def test_targeted_check_failure_stops_and_propagates(self):
        self.env["PRE_PR_BASE"] = BASE_SHA
        result = self.run_checks("--targeted", fail="lint:skills")
        self.assertEqual(result.returncode, 7, result.stderr)
        self.assertEqual(self.calls(), DOC_CHECKS)
        self.assertNotIn("Targeted local checks passed", result.stdout)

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
