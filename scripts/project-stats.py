#!/usr/bin/env python3
"""
Project Statistics

Usage:
  make project-stats

Inputs:
  No arguments. Reads the src/ directory of this checkout.

Environment:
  No script-specific environment variables.

Details:
  Prints file and line counts by file extension. Symbolic links are ignored,
  and binary files have no lines. See scripts/README.md for the counting rules.

Requirements:
  Python 3 with its standard library.

Effects:
  Only reads files. Prints the table to stdout and errors to stderr.

Exit Status:
  0  The table was printed.
  1  A directory or a file could not be read.

Callers:
  scripts/project-stats.sh.
  Regression coverage: make test-project-stats and make test-scripts.
"""

import os
from pathlib import Path
import stat
import sys


def source_files(directory):
    with os.scandir(directory) as entries:
        for entry in entries:
            mode = entry.stat(follow_symlinks=False).st_mode
            if stat.S_ISDIR(mode):
                yield from source_files(entry.path)
            elif stat.S_ISREG(mode):
                yield Path(entry.path)


def text_lines(path):
    lines = 0
    with path.open("rb") as source:
        while chunk := source.read(65536):
            if b"\0" in chunk:
                return 0
            lines += chunk.count(b"\n")
    return lines


def report(directory):
    extensions = {}
    total_files = total_lines = 0
    for path in source_files(directory):
        lines = text_lines(path)
        total_files += 1
        total_lines += lines
        if "." in path.name:
            extension = "." + path.name.rsplit(".", 1)[1].lower()
            files, existing_lines = extensions.get(extension, (0, 0))
            extensions[extension] = (files + 1, existing_lines + lines)

    print(f"{'Extension':<15} {'File count':>10} {'Line count':>14}")
    print("-----------------------------------------")
    for extension, (files, lines) in sorted(extensions.items()):
        print(f"{extension:<15} {files:>10} {lines:>14}")
    print("-----------------------------------------")
    print(f"{'Total:':<15} {total_files:>10} {total_lines:>14}")


if __name__ == "__main__":
    try:
        report(Path(__file__).resolve().parents[1] / "src")
    except OSError as error:
        print(f"Project statistics failed: {error}", file=sys.stderr)
        sys.exit(1)
