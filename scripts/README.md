# What is this?

This directory contains different scripts that are used during development.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Resources](#resources)
    * [Local pre-PR checks](#local-pre-pr-checks)
    * [Regression test entrypoints](#regression-test-entrypoints)
    * [Yarn management scripts](#yarn-management-scripts)
    * [Multi-platform Docker image helper](#multi-platform-docker-image-helper)
    * [Production image header check](#production-image-header-check)
    * [Project stats script](#project-stats-script)
    * [GitHub Actions update checker](#github-actions-update-checker)
    * [GitHub Actions workflow validation](#github-actions-workflow-validation)
    * [CI run summary](#ci-run-summary)
    * [CI change classification](#ci-change-classification)
    * [Dependabot PR status](#dependabot-pr-status)
    * [Dependabot PR consolidation](#dependabot-pr-consolidation)
    * [CVE evidence helpers](#cve-evidence-helpers)
    * [AI skill validation](#ai-skill-validation)
    * [Skill PR conflict automation](#skill-pr-conflict-automation)
    * [Automatic pull request rebasing](#automatic-pull-request-rebasing)
    * [Python helper lint](#python-helper-lint)
    * [Python helper type checking](#python-helper-type-checking)
    * [Standalone shell lint](#standalone-shell-lint)

## Resources [ᐞ](#table-of-contents)

<a id="resources"></a>

Make is the public project-command interface. Local targets route through the
running Node development container; if it is stopped, start it with
`make start`, never use native-host tooling as a fallback. CI invokes Make with
`EXECUTION_ENV=ci`; image builds use `APP_IMAGE_BUILD=1 make EXECUTION_ENV=image`.
These guarded modes preserve native environments and are internal callers, not
local routing overrides. Script files, interpreters, package-manager calls, lifecycle
hooks, and bootstrap shims described below are implementation details unless
the target is explicitly documented as a host-only Docker helper.

* [Local pre-PR checks](#local-pre-pr-checks)
  * Run a bounded set of existing checks before opening a pull request
* [Regression test entrypoints](#regression-test-entrypoints)
  * Run focused script regressions through Make
* [Yarn management scripts](#yarn-management-scripts)
  * Manage the pinned Yarn version across the project
* [Multi-platform Docker image helper](#multi-platform-docker-image-helper)
  * Inspect base images and build the application image with Docker Buildx
* [Production image header check](#production-image-header-check)
  * Start the production image and check the headers that it sends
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
* [Dependabot PR status](#dependabot-pr-status)
  * Report open Dependabot pull requests and their GitHub merge states
* [Dependabot PR consolidation](#dependabot-pr-consolidation)
  * Create or update one aggregate PR from reviewed Dependabot updates
* [CVE evidence helpers](#cve-evidence-helpers)
  * Validate source metadata and collect bounded Yarn audit evidence
* [AI skill validation](#ai-skill-validation)
  * Check skill metadata, canonical AI documents, and local Markdown links
* [Skill PR conflict automation](#skill-pr-conflict-automation)
  * Resolve narrowly scoped skill-index conflicts in eligible pull requests
* [Automatic pull request rebasing](#automatic-pull-request-rebasing)
  * Rebase eligible same-repository pull requests without merging them
* [Python helper lint](#python-helper-lint)
  * Check Python helpers with the backend-compatible pinned Ruff release
* [Python helper type checking](#python-helper-type-checking)
  * Check Python helpers with the backend-compatible pinned Pyright release
* [Standalone shell lint](#standalone-shell-lint)
  * Check standalone shell scripts with the shared, pinned ShellCheck release

### Local pre-PR checks [ᐞ](#table-of-contents)

<a id="local-pre-pr-checks"></a>

Run `make pre-pr-checks`. Local Make routes it to the running Node development
container; if that container is stopped, start it with `make start`. The target
runs TypeScript, SCSS, Markdown, and skill linting, skill regression tests,
workflow validation, and headless unit tests in order, stopping at the first
failure. The package-manager and script calls in its recipe are private
implementation details, not alternate public commands.

Dependencies must already be installed. Workflow validation downloads its pinned
tooling and requires network access. The helper does not install dependencies,
auto-fix files, update branches, commit, or publish anything. Checks operate on
the current working tree, not a commit range. Markdown lint includes tracked
files only; the public target does not accept a file path for untracked files.
Normal caches, test output, and reports may be written by the underlying tools.

This is not a complete CI reproduction. Translation extraction and checking
can modify catalogs and must be run separately with those changes reviewed.
Standalone shell lint, browser E2E, Docker image update checks, image
build/scanning, hosted checks, and other maintenance-script tests also remain
separate.

For an explicitly selected base commit, an opt-in targeted mode is available:

```bash
make pre-pr-checks-targeted PRE_PR_BASE="$BASE_COMMIT_SHA"
```

Set `BASE_COMMIT_SHA` to the full immutable SHA of the intended PR base; this
command does not fetch it. For a clean working tree and a committed range
classified as documentation-only by the
[CI classifier](#ci-change-classification), it runs Markdown lint and skill
validation only. Missing or invalid bases, incomplete history, Git inspection
failures, index flags that may hide changes, other paths, or staged, unstaged,
or untracked changes cause the existing full local sequence to run instead.
Ignored files are not inspected, and individual checks retain their own file
selection rules. The targeted result is not proof of CI or live behavior.

Run the isolated orchestration regression tests with:

```bash
make test-pre-pr-checks
```

### Regression test entrypoints [ᐞ](#table-of-contents)

<a id="regression-test-entrypoints"></a>

Run script regression tests through their Make targets, not by invoking
interpreter files directly. The aggregate development-container suite is
`make test-scripts`; its focused targets are:

```bash
make test-pre-pr-checks
make test-yarn-upgrade
make test-project-stats
make test-action-updates
make test-workflows
make test-main-ci
make test-shell
make test-workflow-audit
make test-ci-summary
make test-ci-classification
make test-dependabot-pr-status
make test-dependency-pr-consolidation
make test-auto-rebase
make test-cve-source
make test-skill-prs
make test-make-entrypoints
make test-node-version-drift
make test-local-certificates
```

The Docker image helper tests are deliberately separate and run only on the
Docker host with `make test-docker-images`. They are not part of
`make test-scripts`. Main CI runs `make test-scripts`, which includes every
helper regression target registered in `TOOL_TARGETS` except the aggregate
itself and the Angular headless unit-test target. Keeping host-only tests out of
that registry leaves Docker image regressions in their separate host-side
workflow. CI and image-build callers use guarded Make execution modes to
preserve their native environments; those modes are internal and must not be
used to bypass local host-to-container routing.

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

* `scripts/output-lib.sh` - Shared terminal color initialization
* `scripts/yarn-lib.sh` - Shared Yarn helper functions
* `scripts/yarn-status.sh` - Display current versions
* `scripts/yarn-upgrade.sh` - Primary upgrade script
* `scripts/yarn-upgrade-check.sh` - Dry-run validation
* `scripts/update-yarn.sh` - Alternative upgrade with detailed output

See `doc/YARN_UPDATE.md` and `doc/YARN_UPDATE_QUICK_REF.md` for detailed documentation.

Yarn, action-update, and Docker-image reports use colors only for supported
terminals. Colors are disabled when stdout is not a terminal, `TERM=dumb`, or
`NO_COLOR` is non-empty. The Docker image helper also accepts `COLOR=always` or
`COLOR=never`; `NO_COLOR` takes precedence. The action-pins Markdown report is
never colorized. When a Yarn update is available or succeeds, the scripts print
a reminder and `git add` command for the new
`.yarn/releases/yarn-<version>.cjs` binary and both version pins. Review and
commit these files together; the scripts never stage or commit automatically.

Run the Yarn upgrade regression tests with `make test-yarn-upgrade`. They use
temporary project files and stubbed commands rather than modifying project
pins or contacting the network.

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
`make test-docker-images`. They require `jq` and use isolated
Docker/registry stubs without network requests or a running Docker daemon.
The same helper can apply same-major image updates and digest refreshes with
`make docker-image-update-pins`; see the Docker guide for automated PR setup.

### Production image header check [ᐞ](#table-of-contents)

<a id="production-image-header-check"></a>

File: `scripts/check-production-image.py`

Build the production image, and check it on the Docker host:

```bash
docker build . --target production -t angular-ngrx-frontend:production
make check-production-image IMAGE=angular-ngrx-frontend:production
```

The script starts the image in a temporary container on a free local port,
and removes the container afterwards. It checks security headers, caching,
fonts, translations of every language, missing files, HTTPS behavior behind a
proxy, and that the script policy allows every script in `index.html`. It lists
all the problems that it finds and exits with a nonzero status.

If you change these on purpose in `docker/nginx.conf`, update the expected
values in the script too. Domains in `connect-src`, `font-src`, `img-src` and
`style-src` can be changed freely, but those cannot be removed or allow
everything with `*`. The script does not use a browser, so test the
application too after changing the policy.

Run its regression tests, which do not need Docker, with
`make test-production-image`.

### Project stats script [ᐞ](#table-of-contents)

<a id="project-stats-script"></a>

File: `scripts/project-stats.sh`

Generate simple project statistics:

```bash
make project-stats
```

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

Run its isolated regression tests with:

```bash
make test-project-stats
```

### GitHub Actions update checker [ᐞ](#table-of-contents)

<a id="github-actions-update-checker"></a>

File: `scripts/check-action-updates.sh`

```bash
make check-action-updates
```

Print current pins as markdown:

```bash
make action-pins
```

Workspace-relative (`./...`) and self-repository (`$/...`) references are
excluded from external action inventories and release lookups in both modes.
They do not require a version comment; external action pin checks are unchanged.

Run its offline regression tests with `make test-action-updates`. The tests
use isolated fixtures and a Git stub instead of querying GitHub.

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

Run `make lint-workflows`. Local Make routes it to the development container;
the target validates the checked-in
[`workflow-validator-pins.json`](workflow-validator-pins.json) inventory, then
downloads and verifies pinned Linux actionlint and ShellCheck releases before
checking all workflows and their embedded shell. It requires Python 3 and
network access and supports Linux amd64 and arm64.

Run `make workflow-validator-pins` to report the versions and architecture
checksums for actionlint, ShellCheck, and zizmor. This validates the inventory
without network access. The focused inventory regression is
`make test-workflow-validator-pins`.

For a separate security audit, run `make audit-workflows`. This downloads and
checksum-verifies the inventory-pinned zizmor release for Linux amd64/arm64,
then audits `.github/workflows` and `.github/actions` with
`--offline --min-severity low`. Only tool download requires network access; the
audit does not require a GitHub token or execute workflow code.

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

The optional severity threshold can be selected with:

```bash
make audit-workflows ZIZMOR_MIN_SEVERITY=medium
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

The public Make targets audit or validate their configured whole-repository
scopes and do not forward positional path arguments. The underlying scripts
have private path-selection interfaces; use the public targets instead.

```bash
make test-workflow-audit
make test-workflows
```

The validator's Pyflakes integration remains disabled. It does not validate
shell in local composite actions or standalone scripts. The regression tests
use isolated download, checksum, extraction, audit, and Docker stubs without
contacting the network or changing repository files.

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
That status describes the private reporting implementation; the public
`make ci-summary` target surfaces its failure using Make's standard failure
status.

After this unchanged actual-results step, a separate step appends a shadow
change-classification section. Only the summary job's checkout fetches full
history, with credential persistence still disabled. The classifier receives
the event's immutable PR base/head SHAs through environment variables, so
non-default targets and fork heads are not replaced with `master` or the
synthetic merge commit. Master pushes always recommend `full`.

The public `make ci-summary CI_NEEDS_JSON="$CI_NEEDS_JSON"` target accepts the
actual job results through that environment input and writes Markdown to stdout.
The separate `make ci-classification-summary CLASSIFICATION_FILE=...` target reads
an existing classifier report and renders only the classification section; it
does not read `CI_NEEDS_JSON`. Its input file must exist inside the development
container; source-repository paths relative to `/app` are preferred. It
validates report schema and candidate provenance, displaying the reason and
commit metadata as indented JSON so filenames cannot inject Markdown. It
reports the number of paths in the input, not an exhaustive path list; a zero
count with an inspection-failure reason does not establish that no files
changed. Invalid input produces a diagnostic without a partial section.
Because CI writes actual job results first, a later classification failure
cannot erase those results. Direct interpreter/option invocations are private
implementation details.

This is reporting only: existing event coverage, required check identities,
validation and build gates, permissions, and concurrency remain unchanged.
External checks such as Snyk are not included, and the summary is not a new
required check. Workflow cancellation, runner failure, or checkout/fetch failure
can prevent publication; a missing summary is not evidence that checks passed.

Run the offline regression tests with:

```bash
make test-ci-summary
```

### CI change classification [ᐞ](#table-of-contents)

<a id="ci-change-classification"></a>

`scripts/classify-ci-changes.py` is an offline, report-only classifier. Main CI
appends its recommendation after the actual job-results summary, without
selecting or skipping CI checks. The opt-in local pre-PR helper uses the same
classification for its limited check selection. Required checks, triggers,
and build dependencies are unchanged.

Run it with Make and pass the event and immutable SHAs as named variables:

```bash
make classify-ci-changes CI_EVENT_NAME=pull_request \
    CI_BASE_SHA="$PR_BASE_SHA" CI_HEAD_SHA="$PR_HEAD_SHA"
make test-ci-classification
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

The Make target emits one JSON object on stdout. A generated report, including
a conservative `full` report for inspection failures, does not mean checks
passed or authorize skipping hosted CI. The regression tests use isolated local
Git repositories and do not contact GitHub or registries.
Main CI runs these tests in the existing workflow-validation job. Shadow
reporting does not change execution policy; actual skipping requires explicit
approval.

### Dependabot PR status [ᐞ](#table-of-contents)

<a id="dependabot-pr-status"></a>

The read-only `make dependabot-pr-status` target uses the GitHub CLI to report
open Dependabot PR numbers and GitHub merge states. Set `GH_REPO` to the
`owner/repository` and authenticate the CLI with `GH_TOKEN` or its normal
credentials. Local execution needs the CLI and credentials in the development
container. The report does not inspect alert details or change PRs. Merge states
are snapshots, not proof of CI or security status.

The helper fails instead of producing an incomplete report when the GitHub
request fails, returns invalid metadata, or reaches its 1,000-PR limit. Run
isolated regression tests with `make test-dependabot-pr-status`.
The daily and manually dispatched workflow uses the same Make target and writes
the report to its job summary.

### Dependabot PR consolidation [ᐞ](#table-of-contents)

<a id="dependabot-pr-consolidation"></a>

The daily and manually dispatched
[`dependency-pr-consolidation.yml`](../.github/workflows/dependency-pr-consolidation.yml)
workflow runs on the default branch. Its CI-only
`make prepare-dependabot-consolidation` target reviews open Dependabot PRs with
the exact `Chore(deps):` title prefix. It requires a passing `dependency-review`
check and all named check runs and status contexts to be successful, and
rechecks each source head and its reports before merging it into the aggregate
branch. It also reads open Dependabot alerts and shows matches in the workflow
summary and aggregate PR body. Alert reads use a separate token from the
existing Docker image updater GitHub App with only `vulnerability-alerts: read`;
the App installation must grant this permission.

PRs with missing or failing reports, changed heads, or merge conflicts are
excluded with a reason. The source PRs are never modified or closed. The
workflow uses the existing Docker image updater GitHub App credentials only
when there are changes, with `contents: write`, `pull-requests: write`, and
`workflows: write`. The App installation must grant workflow write permission
to publish updates to workflow files. The workflow token remains read-only for
PR and check data. The aggregate PR receives its own normal CI and security
checks, and the workflow never auto-merges it. With no eligible changes, it
does not create or update an aggregate PR.

Run isolated helper regressions with `make test-dependency-pr-consolidation`.
The tests use temporary Git repositories and do not contact GitHub.

### CVE evidence helpers [ᐞ](#table-of-contents)

<a id="cve-evidence-helpers"></a>

The workflow exposes source validation through `make validate-cve-source`.
Its isolated offline regressions run with `make test-cve-source`. These targets
do not apply remediation or replace approval and review of scanner evidence.

The `make cve-yarn-context` and `make cve-yarn-audit` targets are internal
workflow evidence producers, not general local audit entrypoints. The audit
captures its original Yarn status in the workflow artifact before reporting a
failed result through Make; consumers must evaluate the artifact's original
status and completeness rather than treating artifact upload or Make output as
a clean audit.

### AI skill validation [ᐞ](#table-of-contents)

<a id="ai-skill-validation"></a>

Run `make check-skills`. `scripts/check-skills.cjs` checks skill YAML front
matter, names, descriptions, and index coverage. It also requires these
canonical documents to be regular files inside the repository:

* `README.md`
* `AGENTS.md`
* `CLAUDE.md`
* `.github/copilot-instructions.md`
* `doc/AI_RULES.md`
* `.github/pull_request_template.md`

The checker validates local inline links throughout repository Markdown,
including untracked files and case-insensitive `.md` extensions. It accepts
file and directory targets, checks heading and explicit anchors in Markdown
files, and rejects links escaping the repository, including symlink targets.
The directory walk does not follow symlink files or directories and excludes
`.git`, `.idea`, `.yarn`, `.angular`, `.cache`, `node_modules`, `dist`,
`coverage`, and `build`.

External URLs, reference-style links, and code examples are not checked.
Agent front matter, live client discovery, permissions, and delegation are
not validated. Run `make test-skills` when changing the checker or its tests;
the regression fixtures do not contact external services.

The Make targets use the current repository as their scope. The checker
implementation's alternate-root option is private and is used by isolated
regression fixtures.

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

Run the isolated tests with:

```bash
make test-skill-prs
```

These tests use temporary Git repositories and do not verify the installed
GitHub App or hosted workflow. Confirm app authentication, PR checks, and
skipped cases in an authorized live run before relying on automation.

The public `make update-skill-prs` action still requires authorization: it
uses the configured GitHub App workflow credentials and can update eligible
PR branches. Do not invoke it without an explicitly approved live run.

### Automatic pull request rebasing [ᐞ](#table-of-contents)

<a id="automatic-pull-request-rebasing"></a>

The [`auto-rebase.yml`](../.github/workflows/auto-rebase.yml) workflow checks
for eligible pull requests after successful CI on the default branch, hourly,
and when manually dispatched from the default branch. It automatically attempts
to rebase eligible same-repository pull requests; no label is required. It
never merges PRs or approves them.

The GitHub App configured by `DOCKER_IMAGE_UPDATE_APP_CLIENT_ID` and
`DOCKER_IMAGE_UPDATE_APP_PRIVATE_KEY` needs **Contents: write**,
**Pull requests: read**, and **Workflows: write** permissions. The last
permission allows the App's branch update to trigger normal PR workflows;
the workflow itself uses a read-only `GITHUB_TOKEN` for discovery and
snapshot retrieval.

If token creation fails, a maintainer can manually dispatch
[`auto-rebase-permission-diagnostics.yml`](../.github/workflows/auto-rebase-permission-diagnostics.yml)
on the default branch. It requests each required permission in a separate
repository-scoped App token, reports each step's outcome, and fails if any
probe fails. It does not check out code or rebase branches; the token action
revokes successful tokens at the end of the job. A failed probe can also
indicate an authentication or service error, so inspect its error before
changing permissions. Workflow dispatch requires separate authorization.

The automation records verified branch boundaries for same-repository open
PRs, processes stacked PRs parent-first, and pushes only with an exact-head
force-with-lease after rechecking the PR, base, and branch protection.
Forks, protected branches, merge commits, signed commits, conflicts, ambiguous
stacks, and missing or unverifiable snapshots are not rebased. Resolve skipped
cases manually; the workflow reports per-PR results in its run summary.
Signed histories, missing or unverifiable snapshots, and descendants waiting on
those skipped PRs produce warnings without failing the run. A snapshot becomes
unverifiable when the PR branch is rewritten outside this automation, for
example when Dependabot recreates it. These PRs still need manual action and can
remain behind their bases. Other reconciliation errors, including conflicts and
protected branches, continue to fail the run, and the job log names each failed
PR and the reason.
Each rebase uses a detached checkout in a temporary repository. If that
checkout cannot be prepared safely, the PR is skipped without a push.

The first run snapshots branches that are already based on their current base.
If a PR is already behind when the automation first observes it, its old
boundary cannot be proven and it is skipped; rebase it manually once. Later
runs retain snapshots as workflow artifacts for up to 90 days. Run isolated
regression tests with `make test-auto-rebase`. The `make auto-rebase` target is
reserved for guarded GitHub Actions execution.

### Python helper lint [ᐞ](#table-of-contents)

<a id="python-helper-lint"></a>

Run `make lint-python` to lint Python helper files under `scripts/` with Ruff.
Ruff's exact version is pinned in `requirements-python-lint.txt` to match the
backend baseline, and `ruff.toml` keeps the same rule selection. The target
remains separate from `make lint` and
`make pre-pr-checks`; main CI runs it in the existing workflow-validation job.

The development image installs the pinned requirement. After changing the
requirement, use `make start-build` to rebuild the image before running this
target locally; that command also starts the Node service and its normal Yarn
installation. CI installs the same requirement into a temporary virtual
environment.

### Python helper type checking [ᐞ](#table-of-contents)

<a id="python-helper-type-checking"></a>

Run `make typecheck-python` to type-check Python files under `scripts/` with
Pyright. `pyrightconfig.json` matches the backend baseline: Python 3.11 and
basic checking mode. The exact Pyright release is pinned in
`requirements-python-typecheck.txt`.

The development image installs the pinned requirement. Rebuild the image with
`make start-build` after changing it; this also starts the Node service and its
normal Yarn installation. CI installs Pyright into the temporary Python
quality environment used by the lint check.

### Standalone shell lint [ᐞ](#table-of-contents)

<a id="standalone-shell-lint"></a>

Run `make lint-shell`. This command remains separate from `make lint` and inline
workflow validation. Existing findings remain visible; no fixes or
suppressions are applied.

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

Run the isolated shell-lint and shared-downloader regressions with:

```bash
make test-shell
make test-workflows
```

They use temporary Git repositories and tool/Docker stubs without contacting
the network or modifying repository scripts.

---

[Back to main README.md](../README.md)
