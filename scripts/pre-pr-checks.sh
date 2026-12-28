#!/usr/bin/env bash

################################################################################
# Local pre-PR check orchestration
#
# Usage:
#   Run through Make in the Node development container:
#   make pre-pr-checks
#   make pre-pr-checks-targeted PRE_PR_BASE=<full-commit-sha>
#   See scripts/README.md for prerequisites and checks not included.
#
# Inputs:
#   Targeted mode takes an explicit full base commit SHA through PRE_PR_BASE.
#   It selects documentation checks only for a clean, allowlisted committed
#   range; otherwise it runs the existing full local sequence. Git-ignored
#   files are not included in the cleanliness check. Checks operate on the
#   current working tree and retain each tool's file-selection rules.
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
#   Translation checks, browser E2E, Docker build/scanning, and hosted checks
#   are excluded.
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

mode=full
if [[ "$#" -eq 1 && "$1" == "--targeted" ]]; then
    mode=targeted
elif [[ "$#" -ne 0 ]]; then
    printf 'Usage: make pre-pr-checks or make pre-pr-checks-targeted PRE_PR_BASE=<full-commit-sha>\n' >&2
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

if [[ "$mode" == targeted ]]; then
    if [[ ! "${PRE_PR_BASE:-}" =~ ^([0-9a-f]{40}|[0-9a-f]{64})$ ]]; then
        printf 'A full base commit SHA is required; running the full local sequence.\n'
    elif ! status=$(git --no-optional-locks status --porcelain=v1 --untracked-files=all --ignore-submodules=none); then
        printf 'Cannot inspect the working tree; running the full local sequence.\n' >&2
    elif [[ -n "$status" ]]; then
        printf 'The working tree is not clean; running the full local sequence.\n'
    elif ! index=$(git --no-optional-locks ls-files -v); then
        printf 'Cannot inspect the Git index; running the full local sequence.\n' >&2
    elif [[ $'\n'"$index" == *$'\n'[a-zS]\ * ]]; then
        printf 'Git index flags may hide tracked changes; running the full local sequence.\n'
    elif ! head=$(git --no-replace-objects rev-parse --verify 'HEAD^{commit}'); then
        printf 'Cannot resolve HEAD; running the full local sequence.\n' >&2
    elif ! classification=$(
        python3 scripts/classify-ci-changes.py --event pull_request --base "$PRE_PR_BASE" --head "$head" |
            python3 -c 'import json, sys; print(json.load(sys.stdin)["classification"])'
    ); then
        printf 'Cannot classify the range; running the full local sequence.\n' >&2
    elif [[ "$classification" == docs-only-candidate ]]; then
        printf 'Verified documentation-only range; running targeted local checks.\n'
        run_check yarn lint:md
        run_check yarn lint:skills
        printf '\nTargeted local checks passed; other local and hosted checks are not included.\n'
        exit 0
    else
        printf 'The range is not proven documentation-only; running the full local sequence.\n'
    fi
fi

run_check yarn lint:ts
run_check yarn lint:scss
run_check yarn lint:md
run_check yarn lint:skills
run_check yarn test:skills
run_check bash scripts/lint-workflows.sh
run_check yarn test --watch=false --browsers=ChromeHeadless

printf '\nLocal pre-PR checks passed.\n'
printf 'Translation checks, Docker build/scanning, and hosted checks are not included.\n'
