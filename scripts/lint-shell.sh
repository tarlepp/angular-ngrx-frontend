#!/usr/bin/env bash

################################################################################
# Standalone Shell Lint
#
# Usage:
#   make lint-shell
#
# Inputs:
#   No arguments. Discovers tracked and non-ignored untracked .sh files from
#   the repository root.
#
# Environment:
#   No script-specific environment variables.
#
# Details:
#   Skips deleted files, symlinks, and nonregular files. Runs ShellCheck with
#   external-source and script-directory lookup enabled. Requires at least one
#   discovered shell script.
#
# Requirements:
#   Bash, Git, Linux amd64 or arm64, curl, sha256sum, tar, and standard
#   temporary-file utilities. The project Make target routes local execution
#   to the development container.
#
# Effects:
#   Downloads the pinned ShellCheck archive, verifies its checksum, and
#   extracts it to a temporary directory that is removed on exit. Reads shell
#   sources and does not modify repository files.
#
# Exit Status:
#   0  All discovered shell scripts passed ShellCheck.
#   2  Arguments were supplied.
#   Nonzero for discovery, download, or ShellCheck failures.
#
# Callers:
#   Makefile target lint-shell; also invoked by the main CI workflow.
#   Regression coverage: make test-shell and make test-scripts.
#
################################################################################

set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
source scripts/shellcheck-lib.sh

if (( $# != 0 )); then
    echo "Usage: bash scripts/lint-shell.sh" >&2
    exit 2
fi

tmp=$(mktemp -d)
trap 'rm -f -- "$tmp/shellcheck.tar.gz" "$tmp/shellcheck" "$tmp/shell-scripts"; rmdir -- "$tmp"' EXIT

git ls-files --cached --others --exclude-standard -z -- '*.sh' > "$tmp/shell-scripts"
scripts=()
while IFS= read -r -d '' script; do
    if [[ -f "$script" && ! -L "$script" ]]; then
        scripts+=("$script")
    fi
done < "$tmp/shell-scripts"

if (( ${#scripts[@]} == 0 )); then
    echo "No shell scripts were found for linting." >&2
    exit 1
fi

download_shellcheck "$tmp"
"$tmp/shellcheck" --external-sources --source-path=SCRIPTDIR -- "${scripts[@]}"
