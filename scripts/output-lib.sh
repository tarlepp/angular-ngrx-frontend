#!/usr/bin/env bash

################################################################################
# Shared terminal output helpers
#
# Usage:
#   Source from a Bash script, then call output_init_colors [auto|always|never].
#
# Inputs:
#   Mode defaults to auto. "always" forces ANSI colors; "never" disables them.
#
# Environment:
#   NO_COLOR  Any non-empty value disables colors, including in always mode.
#   TERM      Color is disabled when set to dumb in auto mode.
#
# Details:
#   Sets OUTPUT_RED, OUTPUT_GREEN, OUTPUT_YELLOW, OUTPUT_BLUE, their
#   OUTPUT_BRIGHT_* variants, OUTPUT_BOLD, and OUTPUT_RESET for the caller.
#   Auto mode enables colors only when stdout is a terminal and TERM is not
#   dumb.
#
# Requirements:
#   Bash.
#
# Effects:
#   Sourcing defines output_init_colors. Calling it inspects stdout's terminal
#   status and sets color variables; it prints nothing.
#
# Exit Status:
#   output_init_colors returns zero.
#
# Callers:
#   docker-images.sh, check-action-updates.sh, and yarn-lib.sh.
#
################################################################################

output_init_colors() {
    local mode="${1:-auto}"
    local enabled=1

    if [ -n "${NO_COLOR:-}" ] || [ "$mode" = never ] || {
        [ "$mode" != always ] && { [ ! -t 1 ] || [ "${TERM:-}" = dumb ]; }
    }; then
        enabled=0
    fi

    if [ "$enabled" -eq 0 ]; then
        # These values are consumed by the scripts sourcing this library.
        # shellcheck disable=SC2034
        OUTPUT_RED='' OUTPUT_GREEN='' OUTPUT_YELLOW='' OUTPUT_BLUE='' \
            OUTPUT_BRIGHT_RED='' OUTPUT_BRIGHT_GREEN='' \
            OUTPUT_BRIGHT_YELLOW='' OUTPUT_BRIGHT_BLUE='' \
            OUTPUT_BOLD='' OUTPUT_RESET=''
    else
        # shellcheck disable=SC2034
        OUTPUT_RED=$'\033[0;31m' OUTPUT_GREEN=$'\033[0;32m' \
            OUTPUT_YELLOW=$'\033[1;33m' OUTPUT_BLUE=$'\033[0;34m' \
            OUTPUT_BRIGHT_RED=$'\033[1;31m' OUTPUT_BRIGHT_GREEN=$'\033[1;32m' \
            OUTPUT_BRIGHT_YELLOW=$'\033[1;33m' OUTPUT_BRIGHT_BLUE=$'\033[1;34m' \
            OUTPUT_BOLD=$'\033[1m' OUTPUT_RESET=$'\033[0m'
    fi
}
