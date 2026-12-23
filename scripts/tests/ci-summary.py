#!/usr/bin/env python3

import json
import os
from pathlib import Path
import subprocess
import sys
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


if __name__ == "__main__":
    unittest.main()
