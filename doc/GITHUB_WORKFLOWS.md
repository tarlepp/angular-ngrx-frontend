# What is this?

This guide maps the repository's GitHub Actions triggers and job dependencies.
The workflow files are authoritative; use this page as a navigation aid and
recheck them when CI changes.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Main CI](#main-ci)
  * [Other workflows](#other-workflows)
  * [Report-only CI classification](#report-only-ci-classification)
  * [Local checks](#local-checks)

## Main CI [ᐞ](#table-of-contents)

<a id="main-ci"></a>

[`main.yml`](../.github/workflows/main.yml) runs on pushes to `master`, pull
requests targeting any branch, including stacked pull requests, and
`merge_group` check requests. Its jobs are:

* **`Lint application code`** - Runs `make lint-ts`.
* **`Lint application SCSS files`** - Runs `make lint-scss`.
* **`Lint documentation files`** - Runs `make lint-md`,
  `make check-skills`, and `make test-scripts`.
* **`Validate GitHub Actions workflows`** - Runs workflow lint, ShellCheck,
  Python lint and type checks, and the workflow security audit.
* **`Run unit tests`** - Runs headless Angular unit tests and the Playwright
  browser smoke test, installing Chromium and its system dependencies first.
* **`Check that translations are up-to-date`** - Runs the translation
  extraction drift check.
* **`Check that there are no untranslated text tags`** - Runs the
  untranslated-text check.
* **`Check that Docker base images are up-to-date`** - Checks Docker base
  image updates.
* **`Build application Docker image`** - Depends on the preceding lint, test,
  translation, and image-update jobs; builds the production image, checks
  the headers that it sends, and fails for qualifying Trivy findings.
* **`Report CI job results`** - Runs with `always()` and writes the actual
  job results and report-only change classification to the workflow summary.

CI uses the guarded `EXECUTION_ENV=ci` Make mode so project commands run in the
GitHub-hosted runner environment. The main workflow's `build` job dependency
graph is not, by itself, the source of branch merge requirements; see
[Required checks](REQUIRED_CHECKS.md).

Merge-group support does not enable a merge queue or configure required checks.
Before enabling one, verify that every required external check, including the
observed Snyk context, reports on merge-group commits. See GitHub's
[merge queue CI guidance](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue#configuring-continuous-integration-ci-workflows-for-merge-queues).

## Other workflows [ᐞ](#table-of-contents)

<a id="other-workflows"></a>

| Workflow | Trigger | Purpose |
| --- | --- | --- |
| [`dependency-review.yml`](../.github/workflows/dependency-review.yml) | Pull requests | Reviews dependency changes and fails for runtime-scope findings at low severity or higher. |
| [`dependabot-pr-status.yml`](../.github/workflows/dependabot-pr-status.yml) | Daily schedule and manual dispatch | Reports open Dependabot PRs and GitHub merge states without changing PRs or reading alert details. |
| [`dependency-pr-consolidation.yml`](../.github/workflows/dependency-pr-consolidation.yml) | Daily schedule and manual dispatch | Checks Dependabot PR security and quality reports, then creates or updates one aggregate PR without modifying source PRs. |
| [`codeql-analysis.yml`](../.github/workflows/codeql-analysis.yml) | Pushes, pull requests, and a weekly schedule | Runs CodeQL analysis and uploads code-scanning results. |
| [`scorecard.yml`](../.github/workflows/scorecard.yml) | Push to `master`, a weekly schedule, manual dispatch, and branch-protection changes | Runs OpenSSF Scorecard analysis. |
| [`vulnerability-scan.yml`](../.github/workflows/vulnerability-scan.yml) | Daily schedule and manual dispatch | Builds development and production images, scans them with Trivy, and uploads SARIF results. |
| [`docker-image-updates.yml`](../.github/workflows/docker-image-updates.yml) | Daily schedule and manual dispatch | On the default branch, updates Docker image pins and opens or updates a pull request when changes are found. |
| [`auto-rebase.yml`](../.github/workflows/auto-rebase.yml) | Hourly schedule, manual dispatch, and successful default-branch push CI | Attempts to rebase eligible same-repository pull requests without requiring a label. |
| [`auto-rebase-permission-diagnostics.yml`](../.github/workflows/auto-rebase-permission-diagnostics.yml) | Manual dispatch | On the default branch, probes the GitHub App permissions used by auto-rebase without updating branches. |
| [`skill-pr-conflicts.yml`](../.github/workflows/skill-pr-conflicts.yml) | Push to `master`, manual dispatch, and pull requests touching its listed paths | Tests the conflict helper on pull requests; performs updates only for non-PR runs on the default branch. |
| [`cve-evidence.yml`](../.github/workflows/cve-evidence.yml) | Manual dispatch | On the default branch, validates a source run and collects dependency and image evidence. |

Each workflow owns its own permissions, conditions, and failure behavior.
Inspect its definition before relying on behavior not summarized here.
For auto-rebase safeguards and first-run limitations, see the
[script guide](../scripts/README.md#automatic-pull-request-rebasing).

## Report-only CI classification [ᐞ](#table-of-contents)

<a id="report-only-ci-classification"></a>

The final `Report CI job results` job appends a shadow classification to the
workflow summary after the actual jobs. The classifier reports a recommendation
from the committed change range; it does not select, skip, or weaken CI jobs.
Pushes and merge groups recommend full CI. See the [script guide](../scripts/README.md#ci-change-classification)
for classifier inputs and limitations.

## Local checks [ᐞ](#table-of-contents)

<a id="local-checks"></a>

`make pre-pr-checks` runs a fixed sequence of local checks on the current
working tree, not a committed range; individual tools retain their own file
selection rules. It is a developer convenience, not a way to select or skip
hosted CI jobs or to prove that a GitHub-hosted workflow ran. See
[Custom commands](COMMANDS.md#local-pre-pr-checks) and
[Required checks](REQUIRED_CHECKS.md) for the corresponding merge policy.
The opt-in `make pre-pr-checks-targeted` uses a supplied base SHA to select
documentation checks only when the committed range and working tree qualify;
otherwise it runs the default local sequence.

---

[Back to resources index](README.md) - [Back to main README.md](../README.md)
