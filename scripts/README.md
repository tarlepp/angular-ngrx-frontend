# What is this?

This directory contains different scripts that are used during development.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Resources](#resources)
    * [Local pre-PR checks](#local-pre-pr-checks)
    * [Yarn management scripts](#yarn-management-scripts)
    * [Multi-platform Docker image helper](#multi-platform-docker-image-helper)
    * [Project stats script](#project-stats-script)
    * [GitHub Actions update checker](#github-actions-update-checker)
    * [GitHub Actions workflow validation](#github-actions-workflow-validation)
    * [CI run summary](#ci-run-summary)
    * [CI change classification](#ci-change-classification)
    * [AI skill validation](#ai-skill-validation)
    * [Skill PR conflict automation](#skill-pr-conflict-automation)
    * [Standalone shell lint](#standalone-shell-lint)

## Resources [ᐞ](#table-of-contents)

<a id="resources"></a>

* [Local pre-PR checks](#local-pre-pr-checks)
  * Run a bounded set of existing checks before opening a pull request
* [Yarn management scripts](#yarn-management-scripts)
  * Manage the pinned Yarn version across the project
* [Multi-platform Docker image helper](#multi-platform-docker-image-helper)
  * Inspect base images and build the application image with Docker Buildx
* [Project stats script](#project-stats-script)
  * Generate simple project statistics
* [GitHub Actions update checker](#github-actions-update-checker)
  * Check for updates to pinned GitHub Actions
* [GitHub Actions workflow validation](#github-actions-workflow-validation)
  * Validate workflows and embedded shell using checksum-pinned tools
* [CI run summary](#ci-run-summary)
  * Report actual main-workflow job results without replacing required checks
* [CI change classification](#ci-change-classification)
  * Classify committed PR changes locally without selecting or skipping checks
* [AI skill validation](#ai-skill-validation)
  * Check skill metadata, index entries, and local links
* [Skill PR conflict automation](#skill-pr-conflict-automation)
  * Resolve narrowly scoped skill-index conflicts in eligible pull requests
* [Standalone shell lint](#standalone-shell-lint)
  * Check standalone shell scripts with the shared, pinned ShellCheck release

### Local pre-PR checks [ᐞ](#table-of-contents)

<a id="local-pre-pr-checks"></a>

Run `make pre-pr-checks` from the host with the Node development container
running, or `bash scripts/pre-pr-checks.sh` inside the container. It runs these
existing commands in order and stops at the first failure:

```bash
yarn lint:ts
yarn lint:scss
yarn lint:md
yarn lint:skills
yarn test:skills
bash scripts/lint-workflows.sh
yarn test --watch=false --browsers=ChromeHeadless
```

Dependencies must already be installed, and Chrome/Chromium must be available
for Karma (`CHROME_BIN` can select its executable). Workflow validation downloads
its pinned tooling and requires network access. The helper does not install
dependencies, auto-fix files, update branches, commit, or publish anything.
Checks operate on the current working tree, not a commit range; Markdown lint
includes tracked files only, so lint any new untracked Markdown explicitly.
Normal caches, test output, and reports may be written by the underlying tools.

This is not a complete CI reproduction. Translation extraction and checking
can modify catalogs and must be run separately with those changes reviewed.
Standalone shell lint, Docker image update checks, image build/scanning,
hosted checks, and other maintenance-script tests also remain separate. No
change-based selection or `--all` mode is provided in this first increment.

Run the isolated orchestration regression tests inside the container:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/tests/pre-pr-checks.py
```

### Yarn management scripts [ᐞ](#table-of-contents)

<a id="yarn-management-scripts"></a>

The project pins Yarn in-repo for consistent development, CI, and Docker environments.
Use these scripts via their Makefile entrypoints:

**Check current state:**

```bash
make yarn-status
```

* Shows configured Yarn version, active version, latest stable, and update availability

**Dry-run check (no file changes):**

```bash
make yarn-upgrade-check
```

* Performs all upgrade validations without modifying files

**Upgrade to latest stable:**

```bash
make yarn-upgrade
```

* Automatically detects and upgrades to the latest stable Yarn version

**Upgrade to explicit version:**

```bash
make yarn-upgrade VERSION=4.17.0
```

* Compatible alias: `make yarn upgrade VERSION=4.17.0`
* Updates `package.json`, `.yarnrc.yml`, and `.yarn/releases/`

**Alternative upgrade approach:**

```bash
make yarn-update VERSION=4.17.0
```

* Uses `scripts/update-yarn.sh` with detailed step-by-step output
* Requires explicit VERSION parameter
* Uses the same upgrade flow as `yarn-upgrade`, including downloading the
  release binary

**Convenience workflow (check, validate, then upgrade):**

```bash
make yarn-check-and-upgrade
```

* Runs: `yarn-status` → `yarn-upgrade-check` → `yarn-upgrade` sequentially

Scripts referenced:

* `scripts/yarn-lib.sh` - Shared helper functions
* `scripts/yarn-status.sh` - Display current versions
* `scripts/yarn-upgrade.sh` - Primary upgrade script
* `scripts/yarn-upgrade-check.sh` - Dry-run validation
* `scripts/update-yarn.sh` - Alternative upgrade with detailed output

See `doc/YARN_UPDATE.md` and `doc/YARN_UPDATE_QUICK_REF.md` for detailed documentation.

Yarn scripts use colored headings and labeled results (`NO_COLOR=1` disables
script colors). When an update is available or an upgrade succeeds, they print
a reminder and `git add` command for the new `.yarn/releases/yarn-<version>.cjs`
binary and both version pins. You must review and commit these files together;
the scripts never stage or commit automatically.

Run the Yarn upgrade regression tests inside the development container with
`python3 scripts/tests/yarn-upgrade.py`. They use temporary project files and
stubbed commands rather than modifying project pins or contacting the network.

### Multi-platform Docker image helper [ᐞ](#table-of-contents)

<a id="multi-platform-docker-image-helper"></a>

File: `scripts/docker-images.sh`

Use the Makefile entrypoints on the Docker host to inspect multi-platform base
image manifests, verify Dockerfile base images, and build or push images for
one or more platforms. The helper requires Docker Buildx; `jq` is required for
manifest inspection and verification.

```bash
make docker-image-digest IMAGE=node:26.10.0-trixie
make docker-image-verify-pins
make docker-image-updates
make docker-builder-platforms
make docker-setup-qemu PLATFORMS=arm64,amd64
make docker-build-platform PLATFORM=linux/arm64
make docker-build-multi-platform PLATFORMS=linux/amd64,linux/arm64 TAG=ghcr.io/OWNER/angular-ngrx-frontend:latest
```

See `doc/DOCKER_MULTI_PLATFORM.md` for command parameters, registry publishing,
and base-image pinning guidance.

Run the output regression checks on the Docker host with
`bash scripts/tests/docker-images.sh`. They require `jq` and use isolated
Docker/registry stubs without network requests or a running Docker daemon.
The same helper can apply same-major image updates and digest refreshes with
`make docker-image-update-pins`; see the Docker guide for automated PR setup.

### Project stats script [ᐞ](#table-of-contents)

<a id="project-stats-script"></a>

File: `scripts/project-stats.sh`

Generate simple project statistics:

```bash
make project-stats
```

If you are already inside the container, you can still run
`bash scripts/project-stats.sh` directly.

The shell entrypoint delegates to `scripts/project-stats.py` using Python 3's
standard library. It reads this checkout's `src/` directory regardless of the
current working directory and prints the existing extension/file/line table.
Extensions are grouped case-insensitively. Symlink files and directories and
other non-regular files are ignored. Extensionless files contribute to the
total row only.

All regular files, including binary files, count toward file totals. Line
counts are newline characters (`wc -l` semantics), not logical lines; files
containing any NUL byte contribute zero lines. This is a binary-detection
heuristic, not file-format detection. Missing directories or scan/read errors
produce a diagnostic on stderr and a nonzero exit without a partial table.
The report does not modify files or contact external services.

Run its isolated regression tests inside the Node development container:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/tests/project-stats.py
```

### GitHub Actions update checker [ᐞ](#table-of-contents)

<a id="github-actions-update-checker"></a>

File: `scripts/check-action-updates.sh`

```bash
make check-action-updates
```

If you are already inside the container, you can still run
`bash scripts/check-action-updates.sh` directly.

Print current pins as markdown:

```bash
bash scripts/check-action-updates.sh --current-pins-md
```

Workspace-relative (`./...`) and self-repository (`$/...`) references are
excluded from external action inventories and release lookups in both modes.
They do not require a version comment; external action pin checks are unchanged.

Run its offline regression tests inside the development container with
`python3 scripts/tests/check-action-updates.py`. The tests use isolated
fixtures and a Git stub instead of querying GitHub.

Exit codes:

* `0` = no discovery issues and no updates found
* `1` = updates available
* `2` = discovery issues found (for example unpinned refs or conflicting versions)
* `3` = release tag or commit SHA lookup failed or returned no usable result;
  takes precedence over updates and discovery issues

The Make target displays codes `1` and `2` as informational findings, but fails
on lookup errors.

### GitHub Actions workflow validation [ᐞ](#table-of-contents)

<a id="github-actions-workflow-validation"></a>

Run `make lint-workflows` from the host with the development container running,
or `bash scripts/lint-workflows.sh` inside the container. The script downloads
and verifies pinned Linux actionlint and ShellCheck releases before checking
all workflows and their embedded shell. It requires network access and
supports Linux amd64 and arm64.

For a separate security audit, run `make audit-workflows` from the host with
the Node development container running, or `bash scripts/audit-workflows.sh`
inside the container. This downloads and checksum-verifies zizmor v1.33.1 for
Linux amd64/arm64, then audits `.github/workflows` and `.github/actions` with
`--offline --min-severity low`. Only tool download requires network access;
the audit does not require a GitHub token or execute workflow code.

The audit remains separate from `make lint` and `make lint-workflows`.
It preserves zizmor's nonzero finding/error statuses; Make also fails rather
than treating them as informational. The default local threshold stays `low`,
so low-severity recommendations remain visible. No fixes or new suppressions
are applied.

Main CI runs the audit and its regression tests in the existing
`Validate GitHub Actions workflows` job. Only the audit step sets
`ZIZMOR_MIN_SEVERITY=medium`: medium/high findings and tool errors fail that
job and block the dependent image build. Job names, events, permissions, and
dependencies are unchanged. The local pre-PR helper does not run this audit.

Inside the development container, a different threshold can be selected with:

```bash
ZIZMOR_MIN_SEVERITY=medium bash scripts/audit-workflows.sh
```

`ZIZMOR_MIN_SEVERITY` accepts exactly `low`, `medium`, or `high`. An unset value
defaults to `low`; empty or invalid values fail with exit code `2` before
downloading tools.

Offline mode omits API-dependent checks, and zizmor warns that YAML anchors
can limit source locations and fixes. A clean offline audit is not proof that
a workflow is secure.

The main CI workflow's shared checkout and separate summary checkout use
`persist-credentials: false`. These jobs do not need authenticated Git
operations after checkout. Token permissions, events, and required check names
are unchanged.

Optional paths are resolved from the checkout root and passed literally rather
than interpreted as additional audit options:

```bash
bash scripts/audit-workflows.sh .github/workflows/main.yml .github/actions
python3 scripts/tests/audit-workflows.py
```

The regression tests use isolated download, checksum, extraction, audit, and
Docker stubs without contacting the network or changing repository files.

Optional workflow paths may also be passed to `scripts/lint-workflows.sh`.
Its Pyflakes integration remains disabled. It does not validate shell in local
composite actions or standalone scripts. Run its offline regression tests
inside the development container with `python3 scripts/tests/lint-workflows.py`.

### CI run summary [ᐞ](#table-of-contents)

<a id="ci-run-summary"></a>

The main workflow's `Report CI job results` job runs after all nine validation
and build jobs, including when a dependency fails or is skipped. It passes
GitHub's `needs` context to `scripts/ci-summary.py` through `CI_NEEDS_JSON` and
appends the generated Markdown to the GitHub Actions step summary.

The report distinguishes `success`, `failure`, `cancelled`, and `skipped`.
Reporting a failed job does not itself fail the summary job or hide that job's
failure. Invalid or missing input exits with code `2`, writes a diagnostic to
stderr, and produces no partial report. Python 3's standard library is sufficient;
the reporter makes no network requests and does not print dependency outputs.

After this unchanged actual-results step, a separate step appends a shadow
change-classification section. Only the summary job's checkout fetches full
history, with credential persistence still disabled. The classifier receives
the event's immutable PR base/head SHAs through environment variables, so
non-default targets and fork heads are not replaced with `master` or the
synthetic merge commit. Master pushes always recommend `full`.

The optional `python3 scripts/ci-summary.py --classification FILE` mode reads
existing classifier JSON and renders only this separate section; it does not
read `CI_NEEDS_JSON`. It validates the report-only schema and candidate
provenance, displaying the reason and commit metadata as indented JSON so
filenames cannot inject Markdown. It reports the number of paths in the input,
not an exhaustive path list; a zero count with an inspection-failure reason
does not establish that no files changed. Unreadable or invalid reports exit
`2` with a diagnostic and no partial section. Because CI writes actual job
results first, a later classification failure cannot erase those results.

This is reporting only: existing event coverage, required check identities,
validation and build gates, permissions, and concurrency remain unchanged.
External checks such as Snyk are not included, and the summary is not a new
required check. Workflow cancellation, runner failure, or checkout/fetch failure
can prevent publication; a missing summary is not evidence that checks passed.

Run the offline regression tests inside the Node development container:

```bash
python3 scripts/tests/ci-summary.py
```

### CI change classification [ᐞ](#table-of-contents)

<a id="ci-change-classification"></a>

`scripts/classify-ci-changes.py` is an offline, report-only classifier. Main CI
appends its recommendation after the actual job-results summary, without
selecting or skipping checks. Required checks, triggers, and build dependencies
are unchanged. The pre-PR helper does not call it.

Run it from the repository root inside the Node development container with
Python 3 and Git available:

```bash
python3 scripts/classify-ci-changes.py --event pull_request \
    --base "$PR_BASE_SHA" --head "$PR_HEAD_SHA"
python3 scripts/tests/classify-ci-changes.py
```

The caller supplies full immutable target-base and PR-head commit SHAs from the
same PR event snapshot, not a synthetic merge commit or an assumed `master`
target. Non-default targets and fork heads use the same local-object comparison.
The checkout must already contain both commits and complete history. The script
does not fetch, switch branches, execute changed files, or modify the checkout.
Uncommitted and untracked changes are outside this commit-range report.

The command prints one JSON object with `report_only: true`, `classification`,
`reason`, `event`, `base_sha`, `head_sha`, `merge_base_sha`, and `changed_paths`.
For PRs it compares the unique merge base to the head, using NUL-delimited raw
Git records with file modes. `docs-only-candidate` requires a nonempty diff
containing only regular-file additions or same-mode modifications to:

* `README.md`
* `CLAUDE.md`
* `.md` files anywhere under `doc/`

These paths are already excluded from the Docker context. Other Markdown,
including `src/assets/**/*.md`, is not automatically documentation-only.
Mixed or unknown paths, deletions, renames, mode changes, symlinks, submodules,
empty or malformed diffs, missing/noncommit SHAs, incomplete history, ambiguous
merge bases, and Git inspection failures produce `full` with an explicit reason.
Pushes and all other non-PR events always produce `full`.

Exit `0` means a report was produced, including conservative `full` reports for
inspection failures; it does not mean checks passed or authorize skipping them.
Invalid CLI usage exits `2` with a diagnostic and no partial JSON. The regression
tests use isolated local Git repositories and do not contact GitHub or registries.
Main CI runs these tests in the existing workflow-validation job. Shadow
reporting does not change execution policy; actual skipping requires explicit
approval.

### AI skill validation [ᐞ](#table-of-contents)

<a id="ai-skill-validation"></a>

Run `make check-skills` and `make test-skills` from the host with the Node
development container running, or run `yarn lint:skills` and `yarn test:skills`
inside the container. `scripts/check-skills.cjs` checks YAML front matter,
skill names and descriptions, index coverage, and local inline links and
Markdown anchors in `.github/skills/`. It ignores external links and code
examples; it does not verify client discovery or delegation. The regression
tests use temporary fixtures and do not contact external services.

The checker defaults to the repository root and accepts `--root DIRECTORY` for
an alternate checkout or fixture. It exits with `0` on success, `1` for
validation failures, and `2` for invalid command-line arguments.

### Skill PR conflict automation [ᐞ](#table-of-contents)

<a id="skill-pr-conflict-automation"></a>

The `skill-pr-conflicts.yml` workflow checks open PRs after pushes to `master`
and can also be run manually from the default branch. It does not merge PRs.
PRs that change the automation run its isolated tests without receiving the
app token.

The workflow uses the existing Docker image updater GitHub App credentials:
repository variable `DOCKER_IMAGE_UPDATE_APP_CLIENT_ID` and repository secret
`DOCKER_IMAGE_UPDATE_APP_PRIVATE_KEY`. The app must be installed on this
repository with **Contents: read and write** and at least **Pull requests:
read** permissions. The generated token is restricted to this repository and
those permissions. Both workflows share the app identity and private key, so
changes to either credential affect both. App-authenticated pushes can trigger
normal PR checks.

Only same-repository PRs adding skill files and their matching index rows are
eligible. The automation never checks out or executes PR code. It preserves
the current PR head as the first parent and the current base as the second,
combines verified index additions, and publishes only a fast-forward guarded by
an exact-head lease. It skips clean merges, forks, extra PR changes, other
conflicts, modified index content, and PRs whose workflow files differ from
the base. Stale heads, base changes, and unsupported cases are reported for
review; failures are not silently treated as success. The lease protects branch
updates, but PR or base state can still change between the final check and push.
Adding this workflow itself changes the base's workflow files: existing skill
PRs behind that change will be skipped until they are updated manually. Later
workflow changes can cause the same limitation.

Run the isolated tests inside the Node development container:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/tests/update-skill-prs.py
```

These tests use temporary Git repositories and do not verify the installed
GitHub App or hosted workflow. Confirm app authentication, PR checks, and
skipped cases in an authorized live run before relying on automation.

### Standalone shell lint [ᐞ](#table-of-contents)

<a id="standalone-shell-lint"></a>

Run `make lint-shell` from the host with the Node development container running,
or run `bash scripts/lint-shell.sh` inside the container. This command remains
separate from `make lint` and inline workflow validation. Existing findings
remain visible; no fixes or suppressions are applied.

Main CI runs this command and its regression tests in the existing
`Validate GitHub Actions workflows` job on master pushes and pull requests to
any branch. Findings, download/checksum errors, and regression failures fail
that job and block the dependent Docker image build. The job name, permissions,
events, and dependency graph are unchanged.

Git discovers tracked and non-ignored untracked `.sh` files from the checkout
root. Deleted files, symlinks, and nonregular files are skipped. NUL-delimited
paths preserve spaces and newlines. The command accepts no arguments and fails
explicitly if Git discovery fails or no scripts are found.

ShellCheck follows local sourced libraries using `--external-sources` and
`--source-path=SCRIPTDIR`; it does not execute them. The initial file inventory
does not include ignored/untracked dependency trees, inline workflow shell,
composite action shell, extensionless scripts, or other extensions. Referenced
source files can still be inspected when following a library.

Both `scripts/lint-shell.sh` and `scripts/lint-workflows.sh` use
`scripts/shellcheck-lib.sh` as the single owner of the existing ShellCheck
version, Linux amd64/arm64 checksums, and verified download/extraction. Updating
that pin requires reviewing both callers. Downloads require network access;
linting itself is local and preserves ShellCheck's failure status. Make also
fails rather than treating findings as informational.

Run the isolated shell-lint and shared-downloader regressions inside the
development container:

```bash
python3 scripts/tests/lint-shell.py
python3 scripts/tests/lint-workflows.py
```

They use temporary Git repositories and tool/Docker stubs without contacting
the network or modifying repository scripts.

---

[Back to main README.md](../README.md)
