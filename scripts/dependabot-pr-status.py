#!/usr/bin/env python3
"""
Dependabot Pull Request Status

Usage:
  make dependabot-pr-status GH_REPO=<owner/name>

Inputs:
  No arguments.

Environment:
  GH_REPO   Repository as owner/name. Required.
  GH_TOKEN  Used by GitHub CLI, unless it is already authenticated.

Details:
  Lists open Dependabot pull requests and their merge states as Markdown. The
  states are a snapshot from GitHub, not proof of CI or security status. Fails
  instead of printing an incomplete report.

Requirements:
  GitHub CLI and Python 3 with its standard library.

Effects:
  Makes a read-only request to GitHub. Prints the report to stdout and errors
  to stderr. Does not change files or pull requests.

Exit Status:
  0  The report was printed.
  2  GH_REPO is invalid, or GitHub returned an error or invalid data.

Callers:
  Makefile target dependabot-pr-status, used by
  .github/workflows/dependabot-pr-status.yml.
  Regression coverage: make test-dependabot-pr-status and make test-scripts.
"""

import json
import os
import re
import subprocess
import sys


LIMIT = 1000
REPOSITORY = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")
STATE = re.compile(r"[A-Z_]{1,32}\Z")


def report(repository):
    if not REPOSITORY.fullmatch(repository) or any(
        part in (".", "..") for part in repository.split("/")
    ):
        raise ValueError("GH_REPO must identify an owner/repository")

    try:
        result = subprocess.run(
            [
                "gh", "pr", "list", "--repo", repository, "--state", "open",
                "--author", "app/dependabot", "--limit", str(LIMIT),
                "--json", "number,author,mergeStateStatus,url",
            ],
            text=True, capture_output=True, check=False, timeout=120,
        )
    except (OSError, UnicodeDecodeError, subprocess.TimeoutExpired) as error:
        raise ValueError(f"GitHub CLI request failed: {error}") from error
    if result.returncode:
        raise ValueError(f"GitHub CLI request failed (exit {result.returncode})")
    try:
        pulls = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise ValueError("GitHub CLI returned invalid JSON") from error
    if not isinstance(pulls, list):
        raise ValueError("GitHub CLI returned an invalid pull request list")
    if len(pulls) >= LIMIT:
        raise ValueError("GitHub CLI result reached the limit; report may be incomplete")

    rows = []
    seen = set()
    for pull in pulls:
        if not isinstance(pull, dict):
            raise ValueError("GitHub CLI returned an invalid pull request")
        number = pull.get("number")
        author = pull.get("author")
        state = pull.get("mergeStateStatus")
        url = pull.get("url")
        if (
            type(number) is not int or number <= 0 or number in seen
            or not isinstance(author, dict)
            or author.get("login") != "app/dependabot"
            or author.get("is_bot") is not True
            or not isinstance(state, str) or not STATE.fullmatch(state)
            or not isinstance(url, str)
            or url.lower() != f"https://github.com/{repository}/pull/{number}".lower()
        ):
            raise ValueError("GitHub CLI returned invalid pull request metadata")
        seen.add(number)
        rows.append((number, state, url))

    lines = [
        "## Dependabot pull request status", "",
        f"**{len(rows)} open Dependabot pull requests**", "",
        "Merge states are a GitHub snapshot, not proof of CI or security status.", "",
    ]
    if rows:
        lines.extend(["| Pull request | Merge state |", "| --- | --- |"])
        lines.extend(
            f"| [#{number}]({url}) | {state} |"
            for number, state, url in sorted(rows, reverse=True)
        )
    return "\n".join(lines)


def main():
    try:
        output = report(os.environ.get("GH_REPO", ""))
    except ValueError as error:
        print(f"Dependabot PR status: {error}", file=sys.stderr)
        return 2
    print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
