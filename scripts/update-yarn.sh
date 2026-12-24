#!/usr/bin/env bash

################################################################################
# Alternative Yarn Upgrade Entrypoint
#
# Usage:
#   make yarn-update VERSION=4.15.0
#
# Inputs:
#   VERSION  Required; use X.Y.Z or a version beginning with X.Y.Z-.
#
# Environment:
#   NO_COLOR  Any non-empty value disables colors from yarn-lib.sh.
#
# Details:
#   Validates VERSION, then delegates the upgrade to yarn-upgrade.sh. Unlike
#   yarn-upgrade, this entrypoint requires an explicit version.
#
# Requirements:
#   Bash, yarn-lib.sh, yarn-upgrade.sh, and the project Make target, which
#   routes local project commands to the development container.
#
# Effects:
#   Invalid or missing versions are rejected before changes. A valid version
#   delegates to the upgrade flow, which downloads the Yarn binary and updates
#   package.json, .yarnrc.yml, and .yarn/releases/. Partial changes may remain
#   if that flow fails.
#
# Exit Status:
#   0  The delegated upgrade completed successfully.
#   1  VERSION is missing or has an invalid format.
#   Other upgrade failures propagate their status.
#
# Callers:
#   Makefile target yarn-update.
#   Regression coverage: make test-yarn-upgrade and make test-scripts.
#
################################################################################

set -euo pipefail

source "$(dirname "$0")/yarn-lib.sh"

target_version="${1:-}"

if [ -z "$target_version" ]; then
  yarn_message "$YARN_RED" 'ERROR' 'Version not specified.' >&2
  printf 'Usage: %s <VERSION>\nExample: %s 4.15.0\n' "$0" "$0" >&2
  exit 1
fi

if ! [[ "$target_version" =~ ^[0-9]+\.[0-9]+\.[0-9]+(-.*)?$ ]]; then
  yarn_message "$YARN_RED" 'ERROR' "Invalid version format: $target_version. Expected X.Y.Z (e.g., 4.15.0)." >&2
  exit 1
fi

exec "$(dirname "$0")/yarn-upgrade.sh" "$target_version"
