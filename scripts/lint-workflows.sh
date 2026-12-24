#!/usr/bin/env bash

################################################################################
# GitHub Actions Workflow Validation
#
# Usage:
#   make lint-workflows
#
# Inputs:
#   No arguments are currently passed by the Make target. Any direct arguments
#   are forwarded to actionlint.
#
# Environment:
#   No script-specific environment variables.
#
# Details:
#   Downloads pinned actionlint and ShellCheck releases, verifies their
#   checksums, then validates the repository's workflows and embedded shell.
#   Requires Linux amd64 or arm64.
#
# Requirements:
#   Bash, Linux, curl, sha256sum, tar, and scripts/shellcheck-lib.sh. The Make
#   target routes local execution to the development container.
#
# Effects:
#   Makes network requests for validator archives and creates a temporary
#   directory for verified tools. The directory is removed on exit. Reads
#   workflow and shell files; does not modify repository files.
#
# Exit Status:
#   0  Workflow and embedded-shell validation passed.
#   1  Unsupported operating system or architecture.
#   Other download, checksum, extraction, or validator failures are propagated.
#
# Callers:
#   Makefile target lint-workflows and the CI workflow.
#   Regression coverage: make test-workflows and make test-scripts.
#
################################################################################

set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
source scripts/shellcheck-lib.sh

if [[ "$(uname -s)" != Linux ]]; then
    echo "Workflow validation requires Linux; use the node development container." >&2
    exit 1
fi

case "$(uname -m)" in
    x86_64)
        arch=amd64
        checksum=8aca8db96f1b94770f1b0d72b6dddcb1ebb8123cb3712530b08cc387b349a3d8
        ;;
    aarch64|arm64)
        arch=arm64
        checksum=325e971b6ba9bfa504672e29be93c24981eeb1c07576d730e9f7c8805afff0c6
        ;;
    *)
        echo "Unsupported architecture for workflow validation: $(uname -m)" >&2
        exit 1
        ;;
esac

tmp=$(mktemp -d)
trap 'rm -f -- "$tmp/actionlint.tar.gz" "$tmp/actionlint" "$tmp/shellcheck.tar.gz" "$tmp/shellcheck"; rmdir -- "$tmp"' EXIT

curl --fail --silent --show-error --location \
    --connect-timeout 10 --max-time 60 --retry 3 --retry-max-time 120 \
    "https://github.com/rhysd/actionlint/releases/download/v1.7.12/actionlint_1.7.12_linux_${arch}.tar.gz" \
    --output "$tmp/actionlint.tar.gz"
printf '%s  %s\n' "$checksum" "$tmp/actionlint.tar.gz" | sha256sum --check
tar -xzf "$tmp/actionlint.tar.gz" -C "$tmp" actionlint

download_shellcheck "$tmp"

"$tmp/actionlint" -shellcheck "$tmp/shellcheck" -pyflakes= "$@"
