#!/bin/bash

################################################################################
# Docker Image Helper Tests
#
# Usage:
#   make test-docker-images
#
# Inputs:
#   No arguments.
#
# Details:
#   Tests the updates and update-pins commands of scripts/docker-images.sh in a
#   temporary directory. Docker and curl are replaced with stubs, so neither a
#   Docker daemon nor the network is used. Stops at the first failure.
#
# Requirements:
#   Bash, jq, and standard command-line utilities. The Make target runs on the
#   Docker host, not in the development container.
#
# Callers:
#   Makefile target test-docker-images, used by
#   .github/workflows/docker-image-updates.yml. Not part of make test-scripts.
#
################################################################################

set -euo pipefail

shopt -s extglob

SCRIPT="$(cd "$(dirname "$0")/.." && pwd)/docker-images.sh"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

mkdir -p "$WORK/bin" "$WORK/project"

cat > "$WORK/bin/docker" << 'EOF'
#!/bin/bash
case "$*" in
    'buildx version') exit 0 ;;
    'buildx imagetools inspect --raw '*)
        if [ "$SCENARIO" = platform-loss ] && [[ "$*" == *':1.3.0-slim@'* ]]; then
            printf '{"mediaType":"application/vnd.oci.image.index.v1+json","manifests":[{"platform":{"os":"linux","architecture":"amd64"}}]}'
        else
            printf '{"mediaType":"application/vnd.oci.image.index.v1+json","manifests":[{"platform":{"os":"linux","architecture":"amd64"}},{"platform":{"os":"linux","architecture":"arm64"}}]}'
        fi
        ;;
    *) exit 1 ;;
esac
EOF

cat > "$WORK/bin/curl" << 'EOF'
#!/bin/bash
request="$*"
headers="" body=""
while [ "$#" -gt 0 ]; do
    case "$1" in
        -D) headers="$2"; shift ;;
        -o) body="$2"; shift ;;
    esac
    shift
done

if [ "$body" = /dev/null ]; then
    printf 'HTTP/1.1 200 OK\r\n'
elif [ -n "$body" ]; then
    if [ "$SCENARIO" = tags-fail ] || { [ "$SCENARIO" = second-fail ] && [[ "$request" == *'/library/broken/'* ]]; }; then
        printf 'HTTP/1.1 403 Forbidden\r\n' > "$headers"
        printf 403
    else
        printf 'HTTP/1.1 200 OK\r\n' > "$headers"
        case "$SCENARIO" in
            current) printf '{"tags":["1.2.3-slim","9.0.0-other"]}' > "$body" ;;
            major-only) printf '{"tags":["1.2.3-slim","2.0.0-slim"]}' > "$body" ;;
            invalid-tags) printf '{"errors":[]}' > "$body" ;;
            *) printf '{"tags":["1.2.3-slim","1.2.4-slim","1.3.0-slim","2.0.0-slim","1.2.4-trixie","9.0.0-other"]}' > "$body" ;;
        esac
        printf 200
    fi
elif [ "$SCENARIO" = pin-fail ]; then
    printf 'HTTP/1.1 403 Forbidden\r\n'
elif [ "$SCENARIO" = single-platform ]; then
    printf 'HTTP/1.1 200 OK\r\nContent-Type: application/vnd.oci.image.manifest.v1+json\r\n'
    printf 'Docker-Content-Digest: sha256:%064d\r\n' 1
else
    printf 'HTTP/1.1 200 OK\r\nContent-Type: application/vnd.oci.image.index.v1+json\r\n'
    printf 'Docker-Content-Digest: sha256:%064d\r\n' 1
fi
EOF

chmod +x "$WORK/bin/docker" "$WORK/bin/curl"
export PATH="$WORK/bin:$PATH"
export DOCKER_CONFIG="$WORK/no-credentials"
export COLOR=never
unset NO_COLOR
cd "$WORK/project"

assert_contains() {
    if ! grep -Fq -- "$1" <<< "${output//$'\033['*([0-9;])m/}"; then
        printf 'Missing output: %s\n%s\n' "$1" "$output" >&2
        exit 1
    fi
}

run_check() {
    local expected="$2" status=0
    export SCENARIO="$1"
    output="$(bash "$SCRIPT" updates 2>&1)" || status=$?
    if [ "$status" -ne "$expected" ]; then
        printf 'Scenario %s: expected exit %s, got %s\n%s\n' "$SCENARIO" "$expected" "$status" "$output" >&2
        exit 1
    fi
    assert_contains '[RUN] Docker base image version checks'
    assert_contains Summary
}

printf 'FROM example:1.2.3-slim@sha256:%064d AS base\nFROM base AS final\n' 0 > Dockerfile

run_check current 0
assert_contains 'example:1.2.3-slim (line 1)'
assert_contains '[OK] Up to date'
assert_contains 'Base image references: 1'
if [[ "$output" == *$'\033'* || "$output" == *'@sha256:'* ]]; then
    printf 'Current output contains color escapes or a redundant digest\n' >&2
    exit 1
fi

export GITHUB_ACTIONS=true GITHUB_STEP_SUMMARY="$WORK/summary.md"
run_check updates 1
assert_contains '[UPDATE] patch 1.2.3 -> 1.2.4'
assert_contains '[UPDATE] minor 1.2.3 -> 1.3.0'
assert_contains '[UPDATE] major 1.2.3 -> 2.0.0'
assert_contains 'FROM example:2.0.0-slim@sha256:'
assert_contains '[WARN] 1 base image(s) have newer versions'
assert_contains '::error file=Dockerfile,line=1,title=Base image update available::'
grep -Fq 'FROM example:2.0.0-slim@sha256:' "$GITHUB_STEP_SUMMARY"
unset GITHUB_ACTIONS GITHUB_STEP_SUMMARY

run_check tags-fail 1
assert_contains '[FAIL] Could not list tags'
assert_contains 'Failed checks:         1'

export GITHUB_STEP_SUMMARY="$WORK/failed-summary.md"
run_check pin-fail 1
assert_contains 'could not resolve digest'
assert_contains '3 update pin(s) unresolved'
grep -Fq 'Could not resolve 3 update pin(s).' "$GITHUB_STEP_SUMMARY"
unset GITHUB_STEP_SUMMARY

run_check single-platform 1
assert_contains 'single platform image, no index digest'

printf 'FROM example:latest\n' > Dockerfile
export GITHUB_STEP_SUMMARY="$WORK/skipped-summary.md"
run_check current 0
assert_contains '[SKIP] Tag "latest"'
assert_contains '[SKIP] 1 base image(s) skipped'
grep -Fq '1 base image(s) skipped; no updates found among completed checks.' "$GITHUB_STEP_SUMMARY"
unset GITHUB_STEP_SUMMARY

printf 'FROM example:1.2.3-slim\n' > Dockerfile
COLOR=always run_check current 0
[[ "$output" == *$'\033'* ]]
COLOR=always NO_COLOR=1 run_check current 0
[[ "$output" != *$'\033'* ]]
unset COLOR
run_check current 0
[[ "$output" != *$'\033'* ]]

printf 'FROM --platform=linux/amd64 example:1.2.3-slim@sha256:%064d AS base\nFROM base AS final\n' 0 > Dockerfile
SCENARIO=updates bash "$SCRIPT" update-pins
grep -Fq "FROM --platform=linux/amd64 example:1.3.0-slim@sha256:$(printf '%064d' 1) AS base" Dockerfile
grep -Fxq 'FROM base AS final' Dockerfile

printf 'FROM example:1.2.3-slim@sha256:%064d\n' 0 > Dockerfile
SCENARIO=major-only bash "$SCRIPT" update-pins
grep -Fxq "FROM example:1.2.3-slim@sha256:$(printf '%064d' 1)" Dockerfile
cp Dockerfile "$WORK/current"
SCENARIO=current bash "$SCRIPT" update-pins
cmp Dockerfile "$WORK/current"

printf 'FROM example:1.2.3-slim@sha256:%064d\n' 0 > Dockerfile
cp Dockerfile "$WORK/before"
for scenario in pin-fail platform-loss invalid-tags; do
    if SCENARIO="$scenario" bash "$SCRIPT" update-pins; then
        printf 'Expected update-pins to fail for %s\n' "$scenario" >&2
        exit 1
    fi
    cmp Dockerfile "$WORK/before"
done

printf 'FROM node:1.2.3-trixie@sha256:%064d AS base\nFROM node:1.2.3-slim@sha256:%064d\n' 0 0 > Dockerfile
cp Dockerfile "$WORK/before"
if SCENARIO=updates bash "$SCRIPT" update-pins; then
    printf 'Expected mismatched Node versions to fail\n' >&2
    exit 1
fi
cmp Dockerfile "$WORK/before"

printf 'FROM node:1.2.3-trixie@sha256:%064d AS base\nFROM node:1.2.3-slim\n' 0 > Dockerfile
cp Dockerfile "$WORK/before"
if SCENARIO=updates bash "$SCRIPT" update-pins; then
    printf 'Expected unpinned Node version to fail\n' >&2
    exit 1
fi
cmp Dockerfile "$WORK/before"

mkdir -p docker/other
printf 'FROM example:1.2.3-slim@sha256:%064d\n' 0 > Dockerfile
printf 'FROM broken:1.2.3-slim@sha256:%064d\n' 0 > docker/other/Dockerfile
cp Dockerfile "$WORK/before"
cp docker/other/Dockerfile "$WORK/before-other"
if SCENARIO=second-fail bash "$SCRIPT" update-pins; then
    printf 'Expected second Dockerfile lookup to fail\n' >&2
    exit 1
fi
cmp Dockerfile "$WORK/before"
cmp docker/other/Dockerfile "$WORK/before-other"

printf 'Docker image output checks passed\n'
