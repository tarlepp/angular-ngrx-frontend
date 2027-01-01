# What is this?

This guide describes how to inspect Docker base images and build this
application's image for one or more platforms, and how scheduled image scans
are reported.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Requirements](#requirements)
  * [Inspecting base images](#inspecting-base-images)
  * [Automated image updates](#automated-image-updates)
  * [Scheduled image scans](#scheduled-image-scans)
  * [Building for one platform](#building-for-one-platform)
  * [Building and pushing multiple platforms](#building-and-pushing-multiple-platforms)
  * [Maintaining multi-platform base images](#maintaining-multi-platform-base-images)

## Requirements [ᐞ](#table-of-contents)

<a id="requirements"></a>

Run these commands from the repository root on the Docker host, not inside the
development container. The helper requires Docker with the Buildx plugin.
`jq` is additionally required for digest inspection, base-image verification,
and update checks; `curl` is required for update checks.
Pushing requires authentication to the target registry.

The commands are available through `make` and the underlying
`scripts/docker-images.sh` helper:

```bash
make docker-builder-platforms
make docker-image-verify-pins
```

## Inspecting base images [ᐞ](#table-of-contents)

<a id="inspecting-base-images"></a>

Show the digest, media type, and supported platforms for an image:

```bash
make docker-image-digest IMAGE=node:26.10.0-trixie
```

`make docker-image-verify-pins` checks external `FROM` images in the root
Dockerfile and any Dockerfiles under `docker/`. It verifies that each resolves
to a multi-platform index; single-platform manifests fail verification.
Multi-platform tags that are not pinned by digest produce warnings. Use the
digest command to get a pin reference.

Check whether newer semver versions of the base images are available:

```bash
make docker-image-updates
```

The command lists each Dockerfile and external `FROM` line, then reports the
newest patch, minor, and major versions that keep the same tag suffix (for
example `-trixie-slim`). Each update includes a ready-to-use `FROM` pin
reference with its multi-platform index digest. Tags that are not semver
versions, such as `latest`, are skipped. This command requires `curl` and `jq`.

Terminal output groups readable image tags and line numbers by Dockerfile,
with `[OK]`, `[UPDATE]`, `[SKIP]`, and `[FAIL]` labels and a final count of base
image references by outcome. Current digest pins are omitted from the headings;
replacement `FROM` references still include the complete digest for copying.
Available updates finish with `[WARN]`, while lookup or pin-resolution errors
finish with `[FAIL]`. Unresolved replacement pins are counted separately.
Colors are enabled automatically for supported terminals and disabled when
piped, redirected, or `TERM=dumb`. Set `COLOR=always` to force colors or
`COLOR=never` to disable them; a non-empty `NO_COLOR` always disables colors,
including when `COLOR=always` is set.

The command exits with status `1` when any update is available or an image
cannot be checked, and with `0` when all base images are up to date. The CI
workflow runs the same check (`./scripts/docker-images.sh updates`), so a new
upstream base image release fails CI until the `FROM` lines are updated. In
GitHub Actions, the command also adds error annotations to the Dockerfile lines
and writes the pin references to the job summary.

Digests are resolved with registry `HEAD` requests, which do not consume the
Docker Hub pull quota. Registry requests use the credentials stored by
`docker login` when available, which gives a higher rate limit than anonymous
access.

When a registry rate limit is reached, the command shows a hint once, then
retries with a countdown. You can press Ctrl+C, run `docker login`, and run the
command again. If retries are exhausted, the update is still listed, but its
digest is reported as not resolved.

## Automated image updates [ᐞ](#table-of-contents)

<a id="automated-image-updates"></a>

The `docker-image-updates.yml` workflow runs daily at 04:17 UTC and can also
be started manually on the default branch. It applies patch and minor updates
within the current major version and refreshes changed digests for existing
tagged pins. Major updates remain manual. Dependabot's Docker updates remain
enabled, so review and close duplicate or stale pull requests as needed.

To run the same update locally on the Docker host:

```bash
make docker-image-update-pins
make docker-image-verify-pins
```

The helper skips unpinned, non-semver and prerelease references. It checks all
lookups before changing files, rejects updates that lose existing platforms,
and requires the root Dockerfile's Node stages to have stable, pinned tags and
remain on the same version. Registry failures stop the workflow without
opening a pull request.

Install a GitHub App on this repository with **Contents: read and write** and
**Pull requests: read and write** permissions. Set repository variable
`DOCKER_IMAGE_UPDATE_APP_CLIENT_ID` to its client ID and repository secret
`DOCKER_IMAGE_UPDATE_APP_PRIVATE_KEY` to its private key. The workflow uses
an installation token so its pull requests trigger normal CI. If updates are
available but these credentials are missing or invalid, the workflow fails
instead of falling back to `GITHUB_TOKEN`.

The automation reserves branch `automation/docker-image-updates`. When there
are no changes, it does not create or update a pull request. The existing CI
update check also reports major versions, so a newer major can still require
manual action even after the automated update.

## Scheduled image scans [ᐞ](#table-of-contents)

<a id="scheduled-image-scans"></a>

The [Vulnerability Scan workflow](../.github/workflows/vulnerability-scan.yml)
runs daily at 12:00 UTC and supports manual dispatch. Independent matrix jobs
build the Dockerfile's `development` and `production` stages with explicit
`--target` values; failure in one does not cancel the other. Images stay local
to the runner and are not published. This workflow does not change PR CI or its
required checks.

Each job first generates a SARIF report for fixable HIGH/CRITICAL OS and library
vulnerabilities, then uploads it to GitHub code scanning under a stage-specific
`trivy-development` or `trivy-production` category. The scan job has
`security-events: write` for this upload and read-only repository contents
access; checkout credentials are not persisted.

A separate table-format scan retains the existing failure policy: fixable
HIGH/CRITICAL findings fail the job. Findings do not fail SARIF generation, so
they can be uploaded before that gate runs. The gate is still attempted after
report-generation or upload failure if the image built and the job was not
cancelled; those failures also remain visible as failures.

The development scan covers the built stage's installed OS packages and tools.
It does not start the container or run its entrypoint. In particular,
`node_modules` is excluded from the build context and Yarn dependencies are
installed at development-container startup, so those later installations are
not covered by this image scan. The development stage removes npm and `npx`
after installing Corepack, because packages bundled with npm can keep the scan
failing until a new Node.js image is released. Add command-line tools to
`devDependencies` and run them through Yarn scripts instead of `npx`. The
scheduled scan is runner-platform only, not a multi-platform vulnerability
assessment, and performs no remediation.

## Building for one platform [ᐞ](#table-of-contents)

<a id="building-for-one-platform"></a>

Build and load a single-platform image into the local Docker image store:

```bash
make docker-build-platform \
  PLATFORM=linux/arm64 \
  DOCKERFILE=Dockerfile \
  TARGET=production \
  TAG=angular-ngrx-frontend:arm64
```

The helper prompts for omitted values. Its defaults use `Dockerfile`, the last
build stage, and an architecture-specific `angular-ngrx-frontend` tag.

## Building and pushing multiple platforms [ᐞ](#table-of-contents)

<a id="building-and-pushing-multiple-platforms"></a>

Build a manifest list for multiple platforms and push it to a registry:

```bash
make docker-build-multi-platform \
  PLATFORMS=linux/amd64,linux/arm64 \
  DOCKERFILE=Dockerfile \
  TARGET=production \
  TAG=ghcr.io/OWNER/angular-ngrx-frontend:latest \
  BUILDER=multi-platform
```

The helper requests confirmation before pushing. If the named Buildx builder
does not exist, it creates a `docker-container` builder. Check builder
capabilities with `make docker-builder-platforms`. Some hosts may need QEMU
emulation registered first:

```bash
make docker-setup-qemu PLATFORMS=arm64,amd64
```

QEMU setup runs a privileged container and asks for confirmation.

## Maintaining multi-platform base images [ᐞ](#table-of-contents)

<a id="maintaining-multi-platform-base-images"></a>

When changing a Dockerfile base image, verify that its selected tag or digest
resolves to an image index containing the platforms this project supports.
Prefer a digest pin from `make docker-image-digest IMAGE=...`; use the index
digest, not a platform-specific child manifest digest. After updating a
Dockerfile, run `make docker-image-verify-pins` from the Docker host.

The root Dockerfile pins the Node dependency and development images and the
nginx production image to multi-platform index digests. Keep the Node versions
aligned between those stages and retain the explicit Debian variant when
updating them. The production stage upgrades BusyBox packages from Alpine's
repositories to pick up security fixes not yet included in the nginx image.

The existing GitHub Actions workflow builds an image for its runner's platform;
the helper's multi-platform push command is a manual publishing tool and does
not change CI publishing behavior.

---

[Back to resources index](README.md) - [Back to main README.md](../README.md)
