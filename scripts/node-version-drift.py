#!/usr/bin/env python3
"""
Node.js Version Pin Check

Usage:
  make test-node-version-drift

Inputs:
  --root DIRECTORY  Repository to check, used by the regression tests.
                    Defaults to this checkout.

Environment:
  No script-specific environment variables.

Details:
  Checks that the dependencies and development stages in Dockerfile, and the
  version and the displayed label in .github/actions/setup-yarn/action.yml,
  have the same Node.js version.

Requirements:
  Python 3 with its standard library.

Effects:
  Only reads files. Prints the version to stdout and errors to stderr.

Exit Status:
  0  All the versions are the same.
  1  Versions differ, or a file or a version is missing or malformed.
  2  Arguments are invalid.

Callers:
  Makefile target test-node-version-drift, which also runs the regression
  tests, and make test-scripts.
"""

import argparse
from pathlib import Path
import re
import sys


VERSION_PATTERN = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")


def docker_stage_version(contents, stage):
    matches = re.findall(
        rf"^FROM\s+node:([^@\s]+)(?:@[^\s]+)?\s+AS\s+{re.escape(stage)}\s*$",
        contents,
        re.MULTILINE,
    )
    if not matches:
        raise ValueError(f"Dockerfile {stage} stage is missing")

    pin = matches[0]
    match = re.fullmatch(r"([0-9]+\.[0-9]+\.[0-9]+)-trixie(?:-slim)?", pin)
    if not match:
        raise ValueError(
            f"Dockerfile {stage} stage has malformed Node version: {pin}"
        )
    return match.group(1)


def action_pin(contents):
    matches = re.findall(r"node-version:\s*(\S+)", contents)
    if not matches:
        raise ValueError("node-version is missing")

    pin = matches[0]
    if not VERSION_PATTERN.fullmatch(pin):
        raise ValueError(f"node-version has malformed Node version: {pin}")
    return pin


def action_label(contents):
    matches = re.findall(r"- name:\s*Use Node\.js\s+(\S+)", contents)
    if not matches:
        raise ValueError("displayed Node.js label is missing")
    return matches[0]


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Check Docker and GitHub Actions Node.js pins.",
    )
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)

    try:
        dockerfile = (args.root / "Dockerfile").read_text(encoding="utf-8")
        action = (
            args.root / ".github" / "actions" / "setup-yarn" / "action.yml"
        ).read_text(encoding="utf-8")

        dependencies = docker_stage_version(dockerfile, "dependencies")
        development = docker_stage_version(dockerfile, "development")
        if dependencies != development:
            raise ValueError(
                f"Dockerfile dependencies stage and Dockerfile development "
                f"stage diverge ({dependencies} != {development})"
            )

        pin = action_pin(action)
        label = action_label(action)
        if pin != dependencies:
            raise ValueError(
                f"node-version diverges from Dockerfile "
                f"({pin} != {dependencies})"
            )
        if label != pin:
            raise ValueError(
                f"displayed Node.js label diverges from node-version "
                f"({label} != {pin})"
            )
    except (OSError, ValueError) as error:
        print(f"Node version pin check: {error}", file=sys.stderr)
        return 1

    print(f"Node version pins are aligned: {dependencies}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
