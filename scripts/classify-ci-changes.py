#!/usr/bin/env python3
"""
CI Change Classification

Usage:
  make classify-ci-changes CI_EVENT_NAME=pull_request \\
    CI_BASE_SHA=<full-commit-sha> CI_HEAD_SHA=<full-commit-sha>

Inputs:
  --event  GitHub event name. Required.
  --base   Full commit SHA of the pull request target.
  --head   Full commit SHA of the pull request head.

Environment:
  The Make target reads CI_EVENT_NAME, CI_BASE_SHA and CI_HEAD_SHA, and
  passes those as the arguments above.

Details:
  Reports if committed changes contain only allowlisted documentation. The
  result is "full" whenever anything is unclear, eg. missing history or an
  unsupported file mode. This is only a report: it never skips checks.

Requirements:
  Git, full history of both commits, and Python 3 with its standard library.

Effects:
  Prints one JSON object to stdout. Only reads the local repository, and does
  not use the network.

Exit Status:
  0  A report was printed, also when it recommends full CI.
  2  Arguments are missing or invalid.

Callers:
  Makefile target classify-ci-changes, used by .github/workflows/main.yml, and
  scripts/pre-pr-checks.sh.
  Regression coverage: make test-ci-classification and make test-scripts.
"""

import argparse
import json
import os
import re
import subprocess
import sys


OID = r"(?:[0-9a-f]{40}|[0-9a-f]{64})"
RAW_HEADER = re.compile(
    rf":([0-7]{{6}}) ([0-7]{{6}}) {OID} {OID} ([A-Z][0-9]*)".encode("ascii")
)


class GitInspectionError(Exception):
    pass


def git_output(*arguments):
    try:
        return subprocess.run(
            ["git", "--no-pager", "--no-replace-objects", *arguments],
            env={**os.environ, "GIT_NO_LAZY_FETCH": "1"},
            capture_output=True, check=True,
        ).stdout
    except (FileNotFoundError, PermissionError) as error:
        raise GitInspectionError("Git executable is unavailable.") from error
    except subprocess.CalledProcessError as error:
        raise GitInspectionError(
            f"Git {arguments[0]} failed with exit {error.returncode}; "
            "a reliable diff is unavailable."
        ) from error


def parse_changes(raw):
    if not raw:
        return []
    fields = raw.split(b"\0")
    if fields.pop() != b"" or len(fields) % 2:
        raise ValueError("Incomplete NUL-delimited diff.")
    changes = []
    for index in range(0, len(fields), 2):
        header = RAW_HEADER.fullmatch(fields[index])
        if header is None or not fields[index + 1]:
            raise ValueError("Invalid raw diff record.")
        try:
            path = fields[index + 1].decode("utf-8")
        except UnicodeDecodeError as error:
            raise ValueError("Changed-file paths must be valid UTF-8.") from error
        old_mode, new_mode, status = (
            field.decode("ascii") for field in header.groups()
        )
        changes.append((path, old_mode, new_mode, status))
    return changes


def classify(event, base, head):
    report = {
        "report_only": True,
        "classification": "full",
        "event": event,
        "base_sha": base,
        "head_sha": head,
        "merge_base_sha": None,
        "changed_paths": [],
    }

    def require_full(reason):
        report["reason"] = reason
        return report

    if event != "pull_request":
        return require_full("Only pull_request events are eligible for recommendations.")
    if not all(re.fullmatch(OID, sha or "") for sha in (base, head)):
        return require_full("Full immutable base and head commit SHAs are required.")

    try:
        if git_output("rev-parse", "--is-shallow-repository").strip() != b"false":
            return require_full("Repository history is shallow or unavailable.")
        for sha in (base, head):
            if git_output(
                "rev-parse", "--verify", f"{sha}^{{commit}}",
            ).strip() != sha.encode("ascii"):
                return require_full("Both SHAs must identify full commit objects.")
        merge_bases = git_output("merge-base", "--all", base, head).splitlines()
        if len(merge_bases) != 1 or not re.fullmatch(
            OID.encode("ascii"), merge_bases[0],
        ):
            return require_full("A unique, valid merge base is unavailable.")
        report["merge_base_sha"] = merge_bases[0].decode("ascii")
        # Compare PR changes, not unrelated changes made on an advancing target.
        raw = git_output(
            "diff", "--raw", "-z", "--no-abbrev", "--no-renames",
            "--no-ext-diff", "--no-textconv", "--no-color", "--no-relative",
            "--ignore-submodules=none", report["merge_base_sha"], head, "--",
        )
    except GitInspectionError as error:
        return require_full(str(error))

    try:
        changes = parse_changes(raw)
    except ValueError as error:
        return require_full(f"Unreadable or incomplete diff: {error}")
    report["changed_paths"] = [path for path, _, _, _ in changes]
    if not changes:
        return require_full("The changed-file diff is empty.")
    for path, old_mode, new_mode, status in changes:
        if status not in ("A", "M"):
            return require_full(f"Unsupported change status {status}: {path}")
        if new_mode not in ("100644", "100755") or (
            status == "M" and old_mode != new_mode
        ) or (status == "A" and old_mode != "000000"):
            return require_full(f"Unsupported file mode or mode change: {path}")
        if not (
            path in ("README.md", "CLAUDE.md")
            or (
                path.startswith("doc/") and path.endswith(".md")
                and all(part not in ("", ".", "..") for part in path.split("/"))
            )
        ):
            return require_full(f"Path is outside the documentation allowlist: {path}")
    report["classification"] = "docs-only-candidate"
    report["reason"] = (
        "Only allowlisted regular documentation changed. "
        "This recommendation does not authorize skipping checks."
    )
    return report


def main():
    parser = argparse.ArgumentParser(
        description="Report conservative CI change classification; never skip checks.",
    )
    parser.add_argument("--event", required=True, help="GitHub event name")
    parser.add_argument("--base", help="Immutable PR target commit SHA")
    parser.add_argument("--head", help="Immutable PR head commit SHA")
    arguments = parser.parse_args()
    print(json.dumps(classify(arguments.event, arguments.base, arguments.head)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
