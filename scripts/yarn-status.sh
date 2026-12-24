#!/usr/bin/env bash

################################################################################
# Yarn Status
#
# Usage:
#   make yarn-status
#
# Inputs:
#   No arguments. Reads the configured version and local Yarn release pins.
#
# Environment:
#   NO_COLOR  Any non-empty value disables colors from yarn-lib.sh.
#
# Details:
#   Displays the configured, active, and latest stable Yarn versions, project
#   pin, and locally installed releases. The latest stable release is queried
#   from the Yarn GitHub API; lookup failure is reported as unknown.
#
# Requirements:
#   Bash, Node.js, Yarn, curl, Python 3, grep, ls, sed, and sort.
#   Run through Make, which routes local project commands to the development
#   container.
#
# Effects:
#   Reads package.json, .yarnrc.yml, and .yarn/releases/. Prints status and
#   upgrade guidance to stdout; makes a read-only network request to GitHub.
#   Does not change files or execute the displayed VCS instructions.
#
# Exit Status:
#   0  Status was displayed, including when latest-release lookup is unknown.
#   Nonzero if reading the configured or active Yarn version fails.
#
# Callers:
#   Makefile targets yarn-status and yarn-check-and-upgrade.
#
################################################################################

set -euo pipefail

source "$(dirname "$0")/yarn-lib.sh"

configured="$(node -p "require('./package.json').packageManager")"
active="$(yarn --version)"
latest_stable="$(get_latest_stable_yarn_version)"

yarn_heading 'Yarn version information'
yarn_versions "$configured" "$active" "$latest_stable"

if is_unknown_version "$latest_stable"; then
  yarn_message "$YARN_YELLOW" 'WARN' 'Update availability unknown: could not determine latest stable.'
elif [ "$active" = "$latest_stable" ]; then
  yarn_message "$YARN_GREEN" 'OK' 'Active Yarn is up to date.'
else
  yarn_message "$YARN_YELLOW" 'UPDATE' 'A different stable Yarn version is available.'
  printf '  Run: %smake yarn-upgrade VERSION=%s%s\n' "$YARN_BOLD" "$latest_stable" "$YARN_RESET"
  yarn_vcs_reminder "$latest_stable"
fi

yarn_heading 'Project Yarn pin (.yarnrc.yml)'
grep "yarnPath:" .yarnrc.yml || echo "Not set"

yarn_heading 'Local Yarn releases (.yarn/releases/)'
# This sorted listing is for display, not for processing file paths.
# shellcheck disable=SC2012
ls -1 .yarn/releases/ 2>/dev/null | sort || echo "No releases found"
