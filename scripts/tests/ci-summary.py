#!/usr/bin/env python3
"""
CI Run Summary Tests

Usage:
  make test-ci-summary

Details:
  Tests scripts/ci-summary.py with made-up job results and classification
  reports. Does not use the network.

Callers:
  Makefile targets test-ci-summary and test-scripts.
"""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "ci-summary.py"


class CiSummaryTests(unittest.TestCase):
    def run_summary(self, payload):
        env = {key: value for key, value in os.environ.items() if key != "CI_NEEDS_JSON"}
        if payload is not None:
            env["CI_NEEDS_JSON"] = payload
        return subprocess.run(
            [sys.executable, str(SCRIPT)],
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_reports_successful_jobs_without_claiming_external_checks_passed(self):
        result = self.run_summary(json.dumps({
            "lint-typescript": {"result": "success", "outputs": {}},
            "build": {"result": "success"},
        }))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("All reported jobs succeeded.", result.stdout)
        self.assertIn("| lint-typescript | success |", result.stdout)
        self.assertIn("| build | success |", result.stdout)
        self.assertIn("External checks are not included.", result.stdout)

    def test_reports_every_actual_result_without_failing_on_job_failures(self):
        result = self.run_summary(json.dumps({
            "lint": {"result": "failure"},
            "tests": {"result": "cancelled"},
            "build": {"result": "skipped"},
            "docs": {"result": "success"},
        }))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Not all reported jobs succeeded.", result.stdout)
        self.assertNotIn("All reported jobs succeeded.", result.stdout)
        for job, status in (
            ("lint", "failure"), ("tests", "cancelled"),
            ("build", "skipped"), ("docs", "success"),
        ):
            self.assertIn(f"| {job} | {status} |", result.stdout)

    def test_skipped_or_cancelled_jobs_alone_are_not_success(self):
        for status in ("skipped", "cancelled"):
            with self.subTest(status=status):
                result = self.run_summary(json.dumps({"build": {"result": status}}))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("Not all reported jobs succeeded.", result.stdout)

    def test_missing_or_malformed_input_fails_without_partial_report(self):
        for payload in (None, "", "{", "[]", "{}", "null"):
            with self.subTest(payload=payload):
                result = self.run_summary(payload)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertIn("CI summary:", result.stderr)

    def test_invalid_job_data_fails_without_partial_report(self):
        for job, details in (
            ("bad|job", {"result": "success"}),
            ("bad\njob", {"result": "success"}),
            ("build", {}),
            ("build", {"result": "unknown"}),
            ("build", {"result": None}),
            ("build", {"result": []}),
            ("build", "success"),
        ):
            with self.subTest(job=job, details=details):
                payload = {"lint": {"result": "success"}, job: details}
                result = self.run_summary(json.dumps(payload))
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertIn("CI summary:", result.stderr)


class CiClassificationSummaryTests(unittest.TestCase):
    def report(self, **changes):
        return {
            "report_only": True,
            "classification": "docs-only-candidate",
            "event": "pull_request",
            "base_sha": "1" * 40,
            "head_sha": "2" * 40,
            "merge_base_sha": "3" * 40,
            "changed_paths": ["doc/guide.md"],
            "reason": "Only allowlisted regular documentation changed.",
            **changes,
        }

    def run_report(self, payload):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "classification.json"
            if isinstance(payload, bytes):
                path.write_bytes(payload)
            elif payload is not None:
                path.write_text(payload, encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(SCRIPT), "--classification", str(path)],
                env={**os.environ, "CI_NEEDS_JSON": "{invalid"},
                text=True, capture_output=True, check=False,
            )

    def test_candidate_report_is_separate_from_actual_job_results(self):
        result = self.run_report(json.dumps(self.report()))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("## CI change classification (report only)", result.stdout)
        self.assertIn("does not authorize skipping checks", result.stdout)
        self.assertNotIn("## CI job results", result.stdout)
        self.assertNotIn("All reported jobs succeeded.", result.stdout)
        details = json.loads(textwrap.dedent(result.stdout.split("\n\n")[-1]))
        self.assertEqual(details["classification"], "docs-only-candidate")
        self.assertEqual(details["base_sha"], "1" * 40)
        self.assertEqual(details["head_sha"], "2" * 40)
        self.assertEqual(details["merge_base_sha"], "3" * 40)
        self.assertEqual(details["reported_changed_file_count"], 1)

    def test_full_report_preserves_unknown_input_and_explicit_failure_reason(self):
        report = self.report(
            classification="full", event="push", base_sha=None, head_sha="",
            merge_base_sha=None, changed_paths=[],
            reason="Git inspection failed; a reliable diff is unavailable.",
        )
        result = self.run_report(json.dumps(report))
        self.assertEqual(result.returncode, 0, result.stderr)
        details = json.loads(textwrap.dedent(result.stdout.split("\n\n")[-1]))
        for field in ("classification", "event", "reason", "base_sha",
                      "head_sha", "merge_base_sha"):
            self.assertEqual(details[field], report[field])
        self.assertEqual(details["reported_changed_file_count"], 0)
        self.assertNotIn("All reported jobs succeeded.", result.stdout)

    def test_untrusted_text_stays_inside_indented_json_not_markdown(self):
        reason = "doc/|unsafe\n## Forged success\n```\n<script>bad()</script>.md"
        report = self.report(
            classification="full", reason=reason,
            changed_paths=["doc/one.md", "doc/two.md"],
        )
        result = self.run_report(json.dumps(report))
        self.assertEqual(result.returncode, 0, result.stderr)
        block = result.stdout.split("\n\n")[-1]
        self.assertTrue(all(line.startswith("    ") for line in block.splitlines()))
        self.assertEqual(json.loads(textwrap.dedent(block))["reason"], reason)
        self.assertNotIn("\n## Forged success", result.stdout)
        self.assertNotIn("\n<script>", result.stdout)
        self.assertNotIn("\n```", result.stdout)

    def test_missing_unreadable_or_malformed_report_fails_without_partial_output(self):
        for payload in (None, b"\xff", "", "{", "[]", "null", "{}"):
            with self.subTest(payload=payload):
                result = self.run_report(payload)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn("CI summary:", result.stderr)

    def test_invalid_report_fields_fail_without_partial_output(self):
        for field, value in (
            ("report_only", False), ("report_only", 1),
            ("classification", "skip"), ("classification", None),
            ("reason", ""), ("reason", []), ("event", None),
            ("base_sha", 1), ("head_sha", []), ("merge_base_sha", False),
            ("changed_paths", "doc/guide.md"), ("changed_paths", [None]),
            ("changed_paths", [""]),
            ("event", "push"), ("base_sha", None), ("head_sha", "HEAD"),
            ("merge_base_sha", ""), ("changed_paths", []),
        ):
            with self.subTest(field=field, value=value):
                result = self.run_report(json.dumps(self.report(**{field: value})))
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn("CI summary:", result.stderr)
        for field in self.report():
            with self.subTest(missing=field):
                report = self.report()
                del report[field]
                result = self.run_report(json.dumps(report))
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn("CI summary:", result.stderr)


if __name__ == "__main__":
    unittest.main()
