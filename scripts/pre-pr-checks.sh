#!/usr/bin/env bash

set -euo pipefail

if [[ "$#" -ne 0 ]]; then
    printf 'Usage: bash scripts/pre-pr-checks.sh\n' >&2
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
