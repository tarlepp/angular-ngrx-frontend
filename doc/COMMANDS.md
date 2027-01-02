# What is this?

This document describes the most useful development commands for this project.

Make is the public entry point for project commands from both the host and the
development container. From the host, Make routes local work to the running
`node` container; inside a Dev Container or IDE terminal, use the same targets.
If the container is stopped, run `make start`; do not fall back to host
package-manager or interpreter commands.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Recommended workflow](#recommended-workflow)
  * [Make commands](#make-commands)
    * [Container lifecycle](#container-lifecycle)
    * [Shell access](#shell-access)
    * [Local pre-PR checks](#local-pre-pr-checks)
    * [Linting and fixing](#linting-and-fixing)
    * [Translations](#translations)
    * [Maintenance utilities](#maintenance-utilities)
      * [Multi-platform Docker images](#multi-platform-docker-images)
      * [Yarn version management](#yarn-version-management)
  * [Project commands](#project-commands)
  * [Examples](#examples)

## Recommended workflow [ᐞ](#table-of-contents)

<a id="recommended-workflow"></a>

For most users, these are the commands you will use most often:

```bash
make start
make bash
make lint
make fix
make stop
```

If you are using a Dev Container, use the same Make targets there.

## Make commands [ᐞ](#table-of-contents)

<a id="make-commands"></a>

Run `make` without arguments to see the current help output.

### Container lifecycle [ᐞ](#table-of-contents)

<a id="container-lifecycle"></a>

```bash
make start               # Start application in development mode
make start-immutable     # Start development mode with `yarn install --immutable` in container entrypoint
make start-build         # Start application in development mode and rebuild container
make start-production    # Start application with the local production Angular configuration
make start-yarn          # Internal Make recipe used by the dev lifecycle
make start-yarn-prod     # Internal Make recipe used by the dev lifecycle
make stop                # Stop application containers
```

`make start` does not rebuild the image. See
[Building containers](../README.md#building-containers) for the changes that
need `make start-build`.

### Shell access [ᐞ](#table-of-contents)

<a id="shell-access"></a>

```bash
make bash               # Open a bash shell inside the node container
make fish               # Open a fish shell inside the node container
```

### Local pre-PR checks [ᐞ](#table-of-contents)

<a id="local-pre-pr-checks"></a>

Run `make pre-pr-checks`. This runs TypeScript, SCSS, Markdown, and skill
linting, skill regression tests, workflow validation, and headless unit tests,
stopping on the first failure.

It requires installed dependencies and network access for workflow tooling. It
does not auto-fix files or publish anything, but underlying tools can write
caches and reports. Markdown lint checks tracked files only.

Translation checks, standalone shell lint, Docker update/build/scanning checks,
browser E2E, hosted checks, and other script regression tests remain separate;
this command is not a guarantee that CI will pass. See the
[script guide](../scripts/README.md#local-pre-pr-checks) for exact commands, side
effects, and regression tests.

For an opt-in documentation-only selection, pass the intended PR base's full
commit SHA as `PRE_PR_BASE` to `make pre-pr-checks-targeted`. It falls back to
the default sequence unless the working tree is clean and the
[CI change classifier](../scripts/README.md#ci-change-classification) verifies
an allowlisted committed range. Git-ignored files are not inspected. Neither
local mode selects or skips hosted CI jobs.

### Linting and fixing [ᐞ](#table-of-contents)

<a id="linting-and-fixing"></a>

```bash
make lint               # Run TypeScript, SCSS, and Markdown linting
make lint-ts            # Lint the application and browser tests
make lint-scss          # Run SCSS linting with stylelint
make lint-shell         # Lint standalone shell scripts with ShellCheck
make lint-md            # Run markdownlint for all tracked Markdown files
make lint-workflows     # Validate workflows with actionlint and ShellCheck
make audit-workflows    # Audit workflows and local actions with zizmor
make fix                # Run TypeScript, SCSS, and Markdown auto-fixes
make fix-ts             # Run Angular/TypeScript lint fixes
make fix-scss           # Run SCSS auto-fixes with stylelint
make fix-md             # Run markdownlint auto fixes for tracked Markdown files
```

`make lint-shell` separately checks tracked and non-ignored untracked `.sh`
files, following sourced libraries without executing scripts. It shares the
workflow validator's ShellCheck version and verified download through
`scripts/shellcheck-lib.sh`. Run it inside the development container or let
Make delegate there from the host. Existing findings cause failure; this
command adds no suppressions and is not included in `make lint`. Main CI runs
the same shell lint and its regression tests in the existing workflow-validation
job; failures block its dependent Docker image build.
See the [script guide](../scripts/README.md#standalone-shell-lint) for details.

Workflow validation downloads checksum-pinned Linux actionlint and ShellCheck
releases and requires network access. Run it inside the development container;
from the host, `make lint-workflows` delegates to the running `node` container.

`make audit-workflows` uses the same container routing but remains separate from
`make lint` and `make lint-workflows`. It downloads checksum-pinned zizmor for
Linux amd64/arm64, then audits workflows and local actions offline, without a
GitHub token. The download still requires network access. The default local
threshold is `low`; findings and errors preserve zizmor's nonzero exit status.
No new suppressions or fixes are applied.

Main CI runs the audit and its regressions in the existing workflow-validation
job, using `ZIZMOR_MIN_SEVERITY=medium` only for the audit step. Medium/high
findings or tool errors block the dependent image build. For a different local
threshold, use `make audit-workflows ZIZMOR_MIN_SEVERITY=medium`. Valid values
are `low`, `medium`, and `high`; empty/invalid values fail before downloads.
The local pre-PR helper is unchanged and does not run this audit.
See the [script guide](../scripts/README.md#github-actions-workflow-validation)
for scope and coverage limits.

### Translations [ᐞ](#table-of-contents)

<a id="translations"></a>

```bash
make extract-translations   # Extract translation keys from TS and HTML templates
make check-translations     # Check for missing or out-of-sync translations
make check-translation-drift # Run extraction and verify no catalog diff
make i18n-extract           # Extract Transloco keys
make i18n-find              # Find translation key usage
```

### Maintenance utilities [ᐞ](#table-of-contents)

<a id="maintenance-utilities"></a>

```bash
make update                    # Upgrade dependencies interactively with yarn
make generate-ssl-cert         # Create or renew the HTTPS certificates for local development
make trust-ssl-cert            # Trust those certificates in your browsers, run once on the host
make check-action-updates      # Check pinned GitHub Actions and available updates
make action-pins               # Print current GitHub Action pins as Markdown
make project-stats             # Generate simple project statistics
make update-skill-prs          # Run the authorized skill-PR updater
make validate-cve-source       # Validate CVE evidence source metadata
make protect-dependencies      # Run dependency protection checks
make version
make docker-kill-containers    # Kill all running Docker containers on the host
make docker-remove-containers  # Remove all Docker containers on the host
make docker-remove-images      # Remove all Docker images on the host
```

Starting the application also creates and renews the HTTPS certificates. See
[when certificates are created](../docker/ssl/README.md#when-certificates-are-created).

#### Multi-platform Docker images [ᐞ](#table-of-contents)

<a id="multi-platform-docker-images"></a>

These commands use Docker Buildx on the host. Run them from the repository
root, outside the development container:

```bash
make docker-image-digest IMAGE=node:26.10.0-trixie
make docker-image-verify-pins
make docker-image-updates
make docker-builder-platforms
make docker-setup-qemu PLATFORMS=arm64,amd64
make docker-build-platform PLATFORM=linux/arm64
make docker-build-multi-platform PLATFORMS=linux/amd64,linux/arm64 TAG=ghcr.io/OWNER/angular-ngrx-frontend:latest
```

The single-platform command loads the image locally; the multi-platform
command pushes the image to the specified registry. See
[`DOCKER_MULTI_PLATFORM.md`](DOCKER_MULTI_PLATFORM.md) for requirements,
parameters, and base-image pinning guidance.

#### Yarn version management [ᐞ](#table-of-contents)

<a id="yarn-version-management"></a>

The project pins Yarn in-repo for consistent development, CI, and Docker environments.
Manage the pinned Yarn version with these commands:

```bash
make yarn-status               # Show configured, active, and latest stable Yarn versions
make yarn-upgrade-check        # Dry-run check for Yarn upgrade (no file changes)
make yarn-upgrade              # Upgrade Yarn to latest stable version
make yarn-upgrade VERSION=4.17.0  # Upgrade Yarn to a specific version
make yarn-update VERSION=4.17.0   # Alternative upgrade approach (requires VERSION parameter)
make yarn-check-and-upgrade    # Convenience workflow: check status, validate, then upgrade
make yarn upgrade VERSION=4.17.0  # Compatible alias for yarn-upgrade
```

For detailed documentation, see `doc/YARN_UPDATE.md` and `doc/YARN_UPDATE_QUICK_REF.md`.

## Project commands [ᐞ](#table-of-contents)

<a id="project-commands"></a>

Use these public targets rather than invoking Yarn, Angular CLI, or scripts
directly. Make uses the repository-pinned toolchain in the intended
environment:

Commonly used targets:

```bash
make install            # Install project dependencies
make install-immutable  # Install exactly as declared in yarn.lock
make setup-corepack
make bootstrap-corepack
make prepare-yarn
make start              # Start Angular development server
make start-production   # Start local production configuration
make build              # Create a development build
make build-prod         # Create a production build
make test               # Run unit tests and watch for changes
make test-headless      # Run unit tests once
make e2e-install-deps   # Install Chromium system libraries (requires root)
make e2e-install        # Download Playwright Chromium
make e2e                # Run the browser tests
make lint               # Run the aggregate lint suite
make fix                # Run supported auto-fixes
make extract-translations
make check-translations
make check-translation-drift
make i18n-extract
make i18n-find
make update             # Interactive dependency update
make protect-dependencies
make version
```

The browser tests cover navigation, login and logout, the profile page, and
changing the language. They start a separate server on port `4300` and mock all
backend responses, so they do not test a live backend. Install the system
libraries and browser in the development container before running them; system
package installation requires elevated privileges and may prompt for
authentication. Container recreation may require installing them again.

`make ng` is a help-only target, not a generic Angular CLI argument-forwarder.

Unit tests run with Vitest in Node.js with jsdom, so they do not need a browser.
The output groups tests by file and by each nested `describe` block. Use `SPEC`
to run only the matching spec files:

```bash
make test-headless SPEC=src/app/store/authentication/__tests__/authentication.reducer.spec.ts
make test-headless SPEC='src/app/store/**/*.spec.ts'
```

## Examples [ᐞ](#table-of-contents)

<a id="examples"></a>

Open a shell in the running container:

```bash
make bash
```

Run SCSS linting:

```bash
make lint-scss
```

Run the full lint suite from the host using the running container:

```bash
make lint
```

Check pinned GitHub Actions and available updates:

```bash
make check-action-updates
```

Print current GitHub Action pins as markdown:

```bash
make action-pins
```

Rebuild and restart the development container:

```bash
make start-build
```

Start development mode with immutable dependency install:

```bash
make start-immutable
```

Check current Yarn version and status:

```bash
make yarn-status
```

Upgrade Yarn to the latest stable version:

```bash
make yarn-upgrade
```

Upgrade Yarn to a specific version with dry-run check first:

```bash
make yarn-upgrade-check        # Validate without making changes
make yarn-upgrade VERSION=4.17.0  # Perform the upgrade
```

Run comprehensive Yarn validation and upgrade workflow:

```bash
make yarn-check-and-upgrade
```

---

[Back to resources index](README.md) - [Back to main README.md](../README.md)
