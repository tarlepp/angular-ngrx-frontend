#!/usr/bin/env bash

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
