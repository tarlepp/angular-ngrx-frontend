#!/usr/bin/env python3
"""
CI Run Summary

Usage:
  make ci-summary
  make ci-classification-summary CLASSIFICATION_FILE=<file>

Inputs:
  --classification FILE  Render the JSON report of classify-ci-changes.py
                         instead of the job results.

Environment:
  CI_NEEDS_JSON  GitHub Actions `needs` context as JSON. Required without
                 --classification.

Details:
  Renders Markdown for the GitHub Actions job summary. Input is validated
  before anything is printed, so a partial report is never written. Failed
  jobs are reported, but those do not change the exit status.

Requirements:
  Python 3 with its standard library.

Effects:
  Prints Markdown to stdout and errors to stderr. Does not change files.

Exit Status:
  0  The report was rendered.
  2  Input is missing, unreadable or invalid, or arguments are invalid.

Callers:
  Makefile targets ci-summary and ci-classification-summary, used by the
  summary job in .github/workflows/main.yml.
  Regression coverage: make test-ci-summary and make test-scripts.
"""

import argparse
import json
import os
from pathlib import Path
import re
import sys


def render_summary(payload):
    if not payload:
        raise ValueError("CI_NEEDS_JSON is required")
    jobs = json.loads(payload)
    if not isinstance(jobs, dict) or not jobs:
        raise ValueError("expected a nonempty needs object")

    rows = []
    results = []
    for job, details in jobs.items():
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]*", job):
            raise ValueError("invalid job identifier")
        if not isinstance(details, dict):
            raise ValueError("expected a job result object")
        result = details.get("result")
        if result not in ("success", "failure", "cancelled", "skipped"):
            raise ValueError("invalid or missing job result")
        rows.append(f"| {job} | {result} |")
        results.append(result)

    overview = (
        "All reported jobs succeeded."
        if all(result == "success" for result in results)
        else "Not all reported jobs succeeded."
    )
    return "\n".join([
        "## CI job results", "", overview, "",
        "| Job | Result |", "| --- | --- |", *rows, "",
        "This report does not replace required checks. External checks are not included.",
    ])


def render_classification(payload):
    report = json.loads(payload)
    commit_fields = ("base_sha", "head_sha", "merge_base_sha")
    required = {
        "report_only", "classification", "event", "reason", "changed_paths",
        *commit_fields,
    }
    if not isinstance(report, dict) or not required.issubset(report):
        raise ValueError("classification report is missing required fields")
    if report["report_only"] is not True or report["classification"] not in (
        "full", "docs-only-candidate",
    ):
        raise ValueError("expected a report-only classification")
    if not isinstance(report["reason"], str) or not report["reason"].strip():
        raise ValueError("classification reason must be nonempty text")
    if not isinstance(report["event"], str):
        raise ValueError("classification event must be text")
    if any(
        report[field] is not None and not isinstance(report[field], str)
        for field in commit_fields
    ):
        raise ValueError("classification commit fields must be text or null")
    paths = report["changed_paths"]
    if not isinstance(paths, list) or any(
        not isinstance(path, str) or not path for path in paths
    ):
        raise ValueError("classification changed_paths must be an array of paths")
    if report["classification"] == "docs-only-candidate" and (
        report["event"] != "pull_request" or not paths
        or not all(
            re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", report[field] or "")
            for field in commit_fields
        )
    ):
        raise ValueError("documentation candidates require PR commit provenance and paths")

    details = {
        field: report[field]
        for field in ("classification", "reason", "event", *commit_fields)
    }
    details["reported_changed_file_count"] = len(paths)
    # Indented JSON keeps filenames and diagnostics out of Markdown syntax.
    block = ["    " + line for line in json.dumps(details, indent=2).splitlines()]
    return "\n".join([
        "", "## CI change classification (report only)", "",
        "This report does not authorize skipping checks. Existing checks remain "
        "enabled; actual job outcomes are reported separately.", "",
        *block,
    ])


def main():
    parser = argparse.ArgumentParser(description="Render CI reporting Markdown.")
    parser.add_argument(
        "--classification", type=Path, metavar="FILE",
        help="render a separate report-only section from classifier JSON",
    )
    arguments = parser.parse_args()
    try:
        if arguments.classification is not None:
            summary = render_classification(
                arguments.classification.read_text(encoding="utf-8"),
            )
        else:
            summary = render_summary(os.environ.get("CI_NEEDS_JSON"))
    except (OSError, ValueError) as error:
        print(f"CI summary: {error}", file=sys.stderr)
        return 2
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
