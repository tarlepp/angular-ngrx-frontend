#!/usr/bin/env bash

download_shellcheck() {
    local directory=$1 arch checksum
    local version=v0.11.0

    if [[ "$(uname -s)" != Linux ]]; then
        echo "ShellCheck requires Linux; use the node development container." >&2
        return 1
    fi

    case "$(uname -m)" in
        x86_64)
            arch=x86_64
            checksum=b7af85e41cc99489dcc21d66c6d5f3685138f06d34651e6d34b42ec6d54fe6f6
            ;;
        aarch64|arm64)
            arch=aarch64
            checksum=68a8133197a50beb8803f8d42f9908d1af1c5540d4bb05fdfca8c1fa47decefc
            ;;
        *)
            echo "Unsupported architecture for ShellCheck: $(uname -m)" >&2
            return 1
            ;;
    esac

    curl --fail --silent --show-error --location \
        --connect-timeout 10 --max-time 60 --retry 3 --retry-max-time 120 \
        "https://github.com/koalaman/shellcheck/releases/download/${version}/shellcheck-${version}.linux.${arch}.tar.gz" \
        --output "$directory/shellcheck.tar.gz" || return
    printf '%s  %s\n' "$checksum" "$directory/shellcheck.tar.gz" | sha256sum --check || return
    tar -xzf "$directory/shellcheck.tar.gz" -C "$directory" --strip-components=1 "shellcheck-${version}/shellcheck"
}
