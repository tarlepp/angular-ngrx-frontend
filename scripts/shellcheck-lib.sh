#!/usr/bin/env bash

################################################################################
# Shared ShellCheck Downloader
#
# Usage:
#   Sourced by scripts/lint-shell.sh and scripts/lint-workflows.sh.
#   Use the public Make entrypoints: make lint-shell or make lint-workflows.
#
# Inputs:
#   download_shellcheck DIRECTORY  Required temporary directory for the
#                                 verified archive and extracted binary.
#
# Environment:
#   No script-specific environment variables.
#
# Details:
#   Selects the ShellCheck archive and checksum from the strictly validated
#   scripts/workflow-validator-pins.json inventory, downloads it, verifies it,
#   and extracts the binary.
#
# Requirements:
#   Bash, Python 3, Linux, uname, curl, sha256sum, and tar. Callers provide
#   DIRECTORY.
#
# Effects:
#   Writes shellcheck.tar.gz and shellcheck into DIRECTORY. It does not create
#   or remove that directory; callers own its lifecycle.
#
# Exit Status:
#   0  The verified ShellCheck binary was extracted successfully.
#   1  The operating system or architecture is unsupported.
#   Other download, checksum, or extraction failures are returned to the caller.
#
# Callers:
#   scripts/lint-shell.sh and scripts/lint-workflows.sh.
#
################################################################################

download_shellcheck() {
    local directory=$1 arch pin_info url checksum archive_member

    if [[ "$(uname -s)" != Linux ]]; then
        echo "ShellCheck requires Linux; use the node development container." >&2
        return 1
    fi

    case "$(uname -m)" in
        x86_64)
            arch=amd64
            ;;
        aarch64|arm64)
            arch=arm64
            ;;
        *)
            echo "Unsupported architecture for ShellCheck: $(uname -m)" >&2
            return 1
            ;;
    esac

    pin_info="$(python3 scripts/workflow-validator-pins.py --get shellcheck "$arch")"
    IFS=$'\t' read -r url checksum archive_member <<< "$pin_info"

    curl --fail --silent --show-error --location \
        --connect-timeout 10 --max-time 60 --retry 3 --retry-max-time 120 \
            "$url" \
        --output "$directory/shellcheck.tar.gz" || return
    printf '%s  %s\n' "$checksum" "$directory/shellcheck.tar.gz" | sha256sum --check || return
    tar -xzf "$directory/shellcheck.tar.gz" -C "$directory" --strip-components=1 "$archive_member"
}
