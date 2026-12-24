#!/bin/bash

################################################################################
# Project Statistics
#
# Usage:
#   make project-stats
#
# Inputs:
#   No arguments. Reports statistics for this checkout's src/ directory.
#
# Environment:
#   No script-specific environment variables.
#
# Details:
#   Delegates to the sibling project-stats.py using Python 3. Resolves the
#   implementation relative to this script, independent of the current
#   working directory.
#
# Requirements:
#   Bash and Python 3 with its standard library. Run through the project Make
#   target, which routes local project commands to the development container.
#
# Effects:
#   Reads source files and prints the statistics table to stdout. Scan/read
#   errors are reported to stderr. Does not modify files or use the network.
#
# Exit Status:
#   0  Statistics were generated.
#   1  The Python implementation could not scan or read the source tree.
#   Other interpreter or implementation statuses are propagated.
#
# Callers:
#   Makefile target project-stats.
#   Regression coverage: make test-project-stats and make test-scripts.
#
################################################################################

set -euo pipefail

exec python3 "$(dirname "${BASH_SOURCE[0]}")/project-stats.py"
