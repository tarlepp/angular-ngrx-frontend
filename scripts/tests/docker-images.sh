#!/bin/bash

set -euo pipefail

SCRIPT="$(cd "$(dirname "$0")/.." && pwd)/docker-images.sh"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

mkdir -p "$WORK/bin" "$WORK/project"

cat > "$WORK/bin/docker" << 'EOF'
#!/bin/bash
[ "$*" = "buildx version" ]
EOF

cat > "$WORK/bin/curl" << 'EOF'
#!/bin/bash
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
    if [ "$SCENARIO" = tags-fail ]; then
        printf 'HTTP/1.1 403 Forbidden\r\n' > "$headers"
        printf 403
    else
        printf 'HTTP/1.1 200 OK\r\n' > "$headers"
        if [ "$SCENARIO" = current ]; then
            printf '{"tags":["1.2.3-slim","9.0.0-other"]}' > "$body"
        else
            printf '{"tags":["1.2.3-slim","1.2.4-slim","1.3.0-slim","2.0.0-slim","9.0.0-other"]}' > "$body"
        fi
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
    if ! sed $'s/\033\\[[0-9;]*m//g' <<< "$output" | grep -Fq -- "$1"; then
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

printf 'Docker image output checks passed\n'
