#!/usr/bin/env bash

################################################################################
# Yarn Upgrade
#
# Usage:
#   make yarn-upgrade
#   make yarn-upgrade VERSION=4.17.0
#
# Inputs:
#   VERSION  Optional Yarn version; if omitted, selects the latest stable.
#
# Environment:
#   NO_COLOR  Any non-empty value disables colors from yarn-lib.sh.
#
# Details:
#   Updates the package.json pin, installs the repository Yarn release, prepares
#   it with Corepack, and verifies the active version. When VERSION is omitted,
#   the latest stable release is resolved through the Yarn GitHub API.
#
# Requirements:
#   Bash, Node.js/npm, Yarn, Corepack, curl, Python 3, and sed. Run through Make,
#   which routes local project commands to the development container.
#
# Effects:
#   When VERSION is omitted, looks up the latest release through the Yarn
#   GitHub API. Downloads the binary and modifies package.json, .yarnrc.yml,
#   and .yarn/releases/. A later failure may leave partial changes.
#   Prints status and VCS guidance; never stages or commits files.
#
# Exit Status:
#   0  Upgrade completed and the active Yarn version matches the target.
#   1  Latest-version lookup failed when VERSION was omitted, or activation
#      completed with a version mismatch.
#   Other command failures exit with the failing command's status.
#
# Callers:
#   Makefile targets yarn-upgrade and yarn-check-and-upgrade.
#   Regression coverage: make test-yarn-upgrade and make test-scripts.
#
################################################################################

set -euo pipefail

source "$(dirname "$0")/yarn-lib.sh"

target_version="${1:-}"

yarn_heading 'Yarn upgrade'

if [ -z "$target_version" ]; then
  target_version="$(get_latest_stable_yarn_version)"

  if is_unknown_version "$target_version"; then
    yarn_message "$YARN_RED" 'ERROR' 'VERSION not specified and latest stable could not be determined.' >&2
    exit 1
  fi

  yarn_message "$YARN_BLUE" 'INFO' "VERSION not specified; using latest stable: $target_version"
fi

yarn_message "$YARN_BLUE" 'TARGET' "Yarn $target_version"

yarn_message "$YARN_BLUE" '1/3' 'Updating package.json version pin...'
npm pkg set packageManager="yarn@$target_version"
yarn_message "$YARN_BLUE" '2/3' 'Updating yarnPath and downloading the repository Yarn binary...'
yarn set version "$target_version"
yarn_message "$YARN_BLUE" '3/3' 'Preparing and activating Yarn with Corepack...'
corepack prepare "yarn@$target_version" --activate

active="$(yarn --version)"
if [ "$active" != "$target_version" ]; then
  yarn_message "$YARN_RED" 'ERROR' "Expected active Yarn $target_version, got $active." >&2
  exit 1
fi

yarn_message "$YARN_GREEN" 'OK' "Yarn $active is configured and active."
yarn_vcs_reminder "$target_version"
