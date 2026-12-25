#!/usr/bin/env bash

################################################################################
# Local pre-PR check orchestration
#
# Usage:
#   Run through Make in the Node development container:
#   make pre-pr-checks
#   See scripts/README.md for prerequisites and checks not included.
#
# Inputs:
#   No arguments are supported. Checks operate on the current working tree,
#   not a commit range; each underlying tool retains its own file-selection
#   rules (for example, Markdown lint checks tracked files only).
#
# Environment:
#   CHROME_BIN may select the Chrome/Chromium executable used by Karma.
#   Other environment variables are passed to the underlying checks unchanged.
#
# Details:
#   Changes to the repository root, then runs TypeScript lint, SCSS lint,
#   Markdown lint, skill lint, skill tests, workflow validation, and headless
#   unit tests in order. Stops at the first failure and reports its command.
#
# Requirements:
#   - Dependencies must already be installed.
#   - Chrome or Chromium must be available for headless unit tests.
#   - Workflow validation downloads pinned tools and requires network access.
#
# Effects:
#   Does not install dependencies, auto-fix files, update branches, commit, or
#   publish. Underlying tools may write normal caches, test output, and reports.
#   Translation checks, Docker build/scanning, and hosted checks are excluded.
#
# Exit Status:
#   Zero means every check passed. A failed check's exit status is propagated;
#   unsupported arguments print usage and exit with status 2.
#
# Callers:
#   Makefile target pre-pr-checks invokes this helper in the development
#   container. scripts/tests/pre-pr-checks.py exercises it with isolated stubs.
#
################################################################################

set -euo pipefail

if [[ "$#" -ne 0 ]]; then
    printf 'Usage: make pre-pr-checks\n' >&2
    exit 2
fi

cd "$(dirname "${BASH_SOURCE[0]}")/.."

run_check() {
    printf '\nRunning: %s\n' "$*"
    local status=0
    "$@" || status=$?
    if [[ "$status" -ne 0 ]]; then
        printf 'Pre-PR check failed (exit %s): %s\n' "$status" "$*" >&2
        exit "$status"
    fi
}

run_check yarn lint:ts
run_check yarn lint:scss
run_check yarn lint:md
run_check yarn lint:skills
run_check yarn test:skills
run_check bash scripts/lint-workflows.sh
run_check yarn test --watch=false --browsers=ChromeHeadless

printf '\nLocal pre-PR checks passed.\n'
printf 'Translation checks, Docker build/scanning, and hosted checks are not included.\n'
