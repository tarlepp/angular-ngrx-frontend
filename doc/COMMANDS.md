# What is this?

This document describes the most useful development commands for this project.

The primary workflow is Docker-based and exposed through `make` targets.
If you are working inside a Dev Container, you can run the equivalent `yarn`
commands directly from the IDE terminal.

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
  * [Yarn commands](#yarn-commands)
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

If you are using a Dev Container, open the project in the container and run the
same underlying tasks with `yarn` where appropriate.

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
make start-yarn          # Run `yarn start` inside the running container
make start-yarn-prod     # Run `yarn start-prod` inside the running container
make stop                # Stop application containers
```

### Shell access [ᐞ](#table-of-contents)

<a id="shell-access"></a>

```bash
make bash               # Open a bash shell inside the node container
make fish               # Open a fish shell inside the node container
```

### Local pre-PR checks [ᐞ](#table-of-contents)

<a id="local-pre-pr-checks"></a>

Run `make pre-pr-checks` from the host with the `node` container running, or
`bash scripts/pre-pr-checks.sh` inside it. This runs TypeScript, SCSS, Markdown,
and skill linting, skill regression tests, workflow validation, and headless
unit tests, stopping on the first failure.

It requires installed dependencies, Chrome/Chromium (set `CHROME_BIN` if needed),
and network access for workflow tooling. It does not auto-fix files or publish
anything, but underlying tools can write caches and reports. Markdown lint
checks tracked files only.

Translation checks, standalone shell lint, Docker update/build/scanning checks,
hosted checks, and other script regression tests remain separate; this command
is not a guarantee that CI will pass. See the
[script guide](../scripts/README.md#local-pre-pr-checks) for exact commands, side
effects, and regression tests.

For a separate offline, report-only classification of committed PR changes, see
the [CI change classifier](../scripts/README.md#ci-change-classification).
It does not select or skip commands in this helper or in CI.

### Linting and fixing [ᐞ](#table-of-contents)

<a id="linting-and-fixing"></a>

```bash
make lint               # Run TypeScript, SCSS, and Markdown linting
make lint-ts            # Run Angular/TypeScript linting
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
threshold, run `ZIZMOR_MIN_SEVERITY=medium bash scripts/audit-workflows.sh` inside
the development container. Valid values are `low`, `medium`, and `high`;
empty/invalid values fail before downloads. The local pre-PR helper is unchanged
and does not run this audit.
See the [script guide](../scripts/README.md#github-actions-workflow-validation)
for selected-path usage and coverage limits.

### Translations [ᐞ](#table-of-contents)

<a id="translations"></a>

```bash
make extract-translations   # Extract translation keys from TS and HTML templates
make check-translations     # Check for missing or out-of-sync translations
```

### Maintenance utilities [ᐞ](#table-of-contents)

<a id="maintenance-utilities"></a>

```bash
make update                    # Upgrade dependencies interactively with yarn
make generate-ssl-cert         # Generate self-signed SSL certificates for local development
make check-action-updates      # Check pinned GitHub Actions and available updates
make project-stats             # Generate simple project statistics
make docker-kill-containers    # Kill all running Docker containers on the host
make docker-remove-containers  # Remove all Docker containers on the host
make docker-remove-images      # Remove all Docker images on the host
```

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

## Yarn commands [ᐞ](#table-of-contents)

<a id="yarn-commands"></a>

The project defines scripts in [`package.json`](../package.json). These are
especially useful when you are already inside the container via `make bash`, or
when working in a Dev Container terminal.

This repository is pinned to Yarn 4. The project-managed release file is stored
under `.yarn/releases/`, so running `yarn` in the project root automatically
uses the pinned version.

Recommended verification after container startup:

```bash
yarn --version
yarn install --immutable
```

Commonly used scripts:

```bash
yarn install --immutable    # Install dependencies exactly as declared in yarn.lock
yarn start                # Start Angular development server with local SSL certificates
yarn start-prod           # Start Angular using the local production configuration
yarn build                # Create a development build
yarn build-prod           # Create a production build
yarn test                 # Run unit tests
yarn lint:ts              # Run Angular/TypeScript linting
yarn lint:scss            # Run stylelint for SCSS files
yarn lint:md              # Run markdownlint for all tracked Markdown files
yarn fix:ts               # Auto-fix Angular/TypeScript lint issues
yarn fix:scss             # Auto-fix SCSS lint issues
yarn fix:md               # Auto-fix markdownlint issues in tracked Markdown files
yarn extract-translations # Extract translation keys
yarn check-translations   # Validate translation files
yarn i18n:extract         # Run Transloco key extraction
yarn i18n:find            # Find translation key usage
yarn e2e                  # Run end-to-end tests
yarn up -i                # Interactively update dependency versions (Yarn 4)
```

For a single headless unit-test run inside the development environment, use
`yarn test --watch=false --browsers=ChromeHeadless`. Karma needs a Chrome or
Chromium binary in that environment; the development image does not currently
install one. Set `CHROME_BIN` when the launcher cannot find the browser.
CI runs the same command using Chrome on the GitHub-hosted Ubuntu runner.

## Examples [ᐞ](#table-of-contents)

<a id="examples"></a>

Open a shell in the running container:

```bash
make bash
```

Run SCSS linting inside the container:

```bash
make bash
yarn lint:scss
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
make bash
bash scripts/check-action-updates.sh --current-pins-md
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
