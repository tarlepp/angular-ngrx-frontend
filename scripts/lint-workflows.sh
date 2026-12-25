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
#   Reads actionlint and ShellCheck release URLs and checksums from the strictly
#   validated scripts/workflow-validator-pins.json inventory, verifies the
#   downloads, then validates workflows and embedded shell. Requires Linux
#   amd64 or arm64.
#
# Requirements:
#   Bash, Python 3, Linux, curl, sha256sum, tar, and scripts/shellcheck-lib.sh.
#   The Make target routes local execution to the development container.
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
        ;;
    aarch64|arm64)
        arch=arm64
        ;;
    *)
        echo "Unsupported architecture for workflow validation: $(uname -m)" >&2
        exit 1
        ;;
esac

pin_info="$(python3 scripts/workflow-validator-pins.py --get actionlint "$arch")"
IFS=$'\t' read -r actionlint_url actionlint_checksum actionlint_member <<< "$pin_info"

tmp=$(mktemp -d)
trap 'rm -f -- "$tmp/actionlint.tar.gz" "$tmp/actionlint" "$tmp/shellcheck.tar.gz" "$tmp/shellcheck"; rmdir -- "$tmp"' EXIT

curl --fail --silent --show-error --location \
    --connect-timeout 10 --max-time 60 --retry 3 --retry-max-time 120 \
"$actionlint_url" \
    --output "$tmp/actionlint.tar.gz"
printf '%s  %s\n' "$actionlint_checksum" "$tmp/actionlint.tar.gz" | sha256sum --check
tar -xzf "$tmp/actionlint.tar.gz" -C "$tmp" "$actionlint_member"

download_shellcheck "$tmp"

"$tmp/actionlint" -shellcheck "$tmp/shellcheck" -pyflakes= "$@"
