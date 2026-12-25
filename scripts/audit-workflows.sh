#!/usr/bin/env bash

################################################################################
# GitHub Actions Workflow Security Audit
#
# Usage:
#   make audit-workflows
#   make audit-workflows ZIZMOR_MIN_SEVERITY=medium
#
# Inputs:
#   Optional audit paths are forwarded to zizmor. With no paths, audits
#   .github/workflows and .github/actions.
#
# Environment:
#   ZIZMOR_MIN_SEVERITY  low (default), medium, or high.
#   RUST_LOG             Passed to zizmor; defaults to warn.
#
# Details:
#   Reads the zizmor release URL and checksum from the strictly validated
#   scripts/workflow-validator-pins.json inventory, verifies the download,
#   then audits workflow and local-action files offline. It does not execute
#   workflow code.
#
# Requirements:
#   Bash, Python 3, Linux amd64 or arm64, curl, sha256sum, tar, and Make for
#   local container routing.
#
# Effects:
#   The tool download requires network access. The audit runs with zizmor's
#   --offline option and needs no GitHub token. A temporary tool directory is
#   removed on exit. Repository files are read but not modified.
#
# Exit Status:
#   0  Audit completed without findings at or above the selected threshold.
#   1  Unsupported operating system or architecture.
#   2  ZIZMOR_MIN_SEVERITY is invalid.
#   Other download, checksum, extraction, or zizmor failures are propagated.
#
# Callers:
#   Makefile target audit-workflows and the CI workflow.
#   Regression coverage: make test-workflow-audit and make test-scripts.
#
################################################################################

set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

min_severity="${ZIZMOR_MIN_SEVERITY-low}"
case "$min_severity" in
    low|medium|high) ;;
    *)
        echo "ZIZMOR_MIN_SEVERITY must be low, medium, or high." >&2
        exit 2
        ;;
esac

if [[ "$(uname -s)" != Linux ]]; then
    echo "Workflow audit requires Linux; use the node development container." >&2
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
        echo "Unsupported architecture for workflow audit: $(uname -m)" >&2
        exit 1
        ;;
esac

pin_info="$(python3 scripts/workflow-validator-pins.py --get zizmor "$arch")"
IFS=$'\t' read -r zizmor_url checksum zizmor_member <<< "$pin_info"

tmp=$(mktemp -d)
trap 'rm -f -- "$tmp/zizmor.tar.gz" "$tmp/zizmor"; rmdir -- "$tmp"' EXIT

curl --fail --silent --show-error --location \
    --connect-timeout 10 --max-time 60 --retry 3 --retry-max-time 120 \
    "$zizmor_url" \
    --output "$tmp/zizmor.tar.gz"
printf '%s  %s\n' "$checksum" "$tmp/zizmor.tar.gz" | sha256sum --check
tar -xzf "$tmp/zizmor.tar.gz" -C "$tmp" "$zizmor_member"

if (( $# == 0 )); then
    set -- .github/workflows .github/actions
fi

RUST_LOG="${RUST_LOG:-warn}" "$tmp/zizmor" \
    --offline --no-progress --min-severity "$min_severity" -- "$@"
