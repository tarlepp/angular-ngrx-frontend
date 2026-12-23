#!/usr/bin/env python3

import json
import os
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


def main():
    try:
        summary = render_summary(os.environ.get("CI_NEEDS_JSON"))
    except ValueError as error:
        print(f"CI summary: {error}", file=sys.stderr)
        return 2
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
