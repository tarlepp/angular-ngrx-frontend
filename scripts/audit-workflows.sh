#!/usr/bin/env bash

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
        target=x86_64-unknown-linux-gnu
        checksum=3e6a301c7a820a2501915f5a9de8c0486da82bdec7965f068477538a98743d43
        ;;
    aarch64|arm64)
        target=aarch64-unknown-linux-gnu
        checksum=aa487c792a7cbbe86e4f8dccd3b66de33b3b51813c090aaa0842d7ea08a3fc35
        ;;
    *)
        echo "Unsupported architecture for workflow audit: $(uname -m)" >&2
        exit 1
        ;;
esac

tmp=$(mktemp -d)
trap 'rm -f -- "$tmp/zizmor.tar.gz" "$tmp/zizmor"; rmdir -- "$tmp"' EXIT

curl --fail --silent --show-error --location \
    --connect-timeout 10 --max-time 60 --retry 3 --retry-max-time 120 \
    "https://github.com/zizmorcore/zizmor/releases/download/v1.33.1/zizmor-${target}.tar.gz" \
    --output "$tmp/zizmor.tar.gz"
printf '%s  %s\n' "$checksum" "$tmp/zizmor.tar.gz" | sha256sum --check
tar -xzf "$tmp/zizmor.tar.gz" -C "$tmp" zizmor

if (( $# == 0 )); then
    set -- .github/workflows .github/actions
fi

RUST_LOG="${RUST_LOG:-warn}" "$tmp/zizmor" \
    --offline --no-progress --min-severity "$min_severity" -- "$@"
