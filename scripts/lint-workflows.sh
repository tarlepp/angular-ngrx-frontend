#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

if [[ "$(uname -s)" != Linux ]]; then
    echo "Workflow validation requires Linux; use the node development container." >&2
    exit 1
fi

case "$(uname -m)" in
    x86_64)
        arch=amd64
        checksum=8aca8db96f1b94770f1b0d72b6dddcb1ebb8123cb3712530b08cc387b349a3d8
        shellcheck_arch=x86_64
        shellcheck_checksum=b7af85e41cc99489dcc21d66c6d5f3685138f06d34651e6d34b42ec6d54fe6f6
        ;;
    aarch64|arm64)
        arch=arm64
        checksum=325e971b6ba9bfa504672e29be93c24981eeb1c07576d730e9f7c8805afff0c6
        shellcheck_arch=aarch64
        shellcheck_checksum=68a8133197a50beb8803f8d42f9908d1af1c5540d4bb05fdfca8c1fa47decefc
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

curl --fail --silent --show-error --location \
    --connect-timeout 10 --max-time 60 --retry 3 --retry-max-time 120 \
    "https://github.com/koalaman/shellcheck/releases/download/v0.11.0/shellcheck-v0.11.0.linux.${shellcheck_arch}.tar.gz" \
    --output "$tmp/shellcheck.tar.gz"
printf '%s  %s\n' "$shellcheck_checksum" "$tmp/shellcheck.tar.gz" | sha256sum --check
tar -xzf "$tmp/shellcheck.tar.gz" -C "$tmp" --strip-components=1 shellcheck-v0.11.0/shellcheck

"$tmp/actionlint" -shellcheck "$tmp/shellcheck" -pyflakes= "$@"
