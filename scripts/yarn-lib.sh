#!/usr/bin/env bash

################################################################################
# Shared Yarn Version Helpers
#
# Usage:
#   Sourced by the Yarn scripts; use their public Make entrypoints:
#   make yarn-status
#   make yarn-upgrade-check
#   make yarn-upgrade
#   make yarn-upgrade VERSION=X.Y.Z
#   make yarn-update VERSION=X.Y.Z
#
# Inputs:
#   Function arguments provide labels, messages, versions, and color values.
#
# Environment:
#   NO_COLOR  Any non-empty value clears the YARN_* color variables.
#   Colors are also disabled for non-terminal stdout and TERM=dumb.
#
# Details:
#   Defines YARN_* color variables and formatting helpers for headings,
#   messages, version summaries, and VCS reminders. Also provides
#   get_latest_stable_yarn_version and is_unknown_version.
#
# Requirements:
#   Bash. curl, Python 3, and sed are needed when the latest-version lookup
#   helper is called.
#
# Effects:
#   Sourcing defines variables and functions in the caller's shell. Formatting
#   helpers print to stdout; the latest-version helper makes a read-only
#   request to the Yarn GitHub API. VCS reminders print instructions only.
#
# Exit Status:
#   This is a sourced library, not a standalone command. Function statuses
#   follow their shell operations; is_unknown_version returns 0 for an empty
#   or "unknown" version and 1 otherwise. Release lookup prints "unknown" when
#   it cannot retrieve or parse the latest release.
#
# Callers:
#   yarn-status.sh, yarn-upgrade-check.sh, yarn-upgrade.sh, update-yarn.sh.
#
################################################################################

source "$(dirname "${BASH_SOURCE[0]}")/output-lib.sh"
output_init_colors auto

# These variables are consumed by the scripts sourcing this helper.
# shellcheck disable=SC2034
YARN_BOLD="$OUTPUT_BOLD" YARN_BLUE="$OUTPUT_BRIGHT_BLUE" \
  YARN_GREEN="$OUTPUT_BRIGHT_GREEN" YARN_YELLOW="$OUTPUT_BRIGHT_YELLOW" \
  YARN_RED="$OUTPUT_BRIGHT_RED" YARN_RESET="$OUTPUT_RESET"

yarn_heading() {
  printf '\n%s=== %s ===%s\n\n' "$YARN_BLUE" "$1" "$YARN_RESET"
}

yarn_message() {
  local color="$1" label="$2" message="$3"
  printf '%s[%s]%s %s\n' "$color" "$label" "$YARN_RESET" "$message"
}

yarn_versions() {
  printf '  %-23s %s%s%s\n' \
    'Configured version:' "$YARN_BOLD" "$1" "$YARN_RESET" \
    'Active version:' "$YARN_BOLD" "$2" "$YARN_RESET" \
    'Latest stable version:' "$YARN_BOLD" "$3" "$YARN_RESET"
  printf '\n'
}

yarn_vcs_reminder() {
  local version="$1"
  yarn_heading 'Required VCS step'
  yarn_message "$YARN_YELLOW" 'ACTION REQUIRED' 'Add the new Yarn binary to version control along with both version pins.'
  printf '  Do not commit only package.json and .yarnrc.yml; the release binary must be tracked too.\n\n'
  printf '  %sgit add package.json .yarnrc.yml .yarn/releases/yarn-%s.cjs%s\n' "$YARN_BOLD" "$version" "$YARN_RESET"
  printf '  Review and commit these files together (including any removed old release).\n\n'
}

get_latest_stable_yarn_version() {
  local latest_tag
  latest_tag="$(curl -fsSL https://api.github.com/repos/yarnpkg/berry/releases/latest 2>/dev/null | python3 -c "import json,sys;print(json.load(sys.stdin).get('tag_name','unknown'))" 2>/dev/null || echo "unknown")"

  printf '%s' "$latest_tag" | sed 's|^@yarnpkg/cli/||'
}

is_unknown_version() {
  local version="$1"

  if [ -z "$version" ] || [ "$version" = "unknown" ]; then
    return 0
  fi

  return 1
}
