---
name: update-github-workflows
description: Maintain frontend GitHub Actions workflows, CI jobs, triggers, and shared setup safely.
---

# What is this?

Use this skill when changing GitHub Actions workflow behavior or shared
composite setup. Follow the [shared guidance](../shared-guidance.md). Action
version and SHA-pin updates, Docker image updates, and application dependency
updates have their own scopes; include them only when requested.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Repository workflows](#repository-workflows)
  * [Workflow](#workflow)
  * [Validation](#validation)

## Repository workflows [ᐞ](#table-of-contents)

<a id="repository-workflows"></a>

Inspect the current definitions before editing; the following is an
orientation, not a substitute for their actual triggers and conditions:

* [`main.yml`](../../workflows/main.yml) runs frontend linting, tests,
  translation and workflow checks, image-update detection, and a gated image
  build and scan. It handles pushes to `master`, pull requests to any branch,
  including dependent PRs, and merge-group check requests.
* [`dependency-review.yml`](../../workflows/dependency-review.yml) reviews
  dependency changes on pull requests.
* [`dependabot-pr-status.yml`](../../workflows/dependabot-pr-status.yml)
  reports open Dependabot PR merge states on a schedule or manual dispatch.
* [`docker-image-updates.yml`](../../workflows/docker-image-updates.yml)
  performs scheduled or manual default-branch image maintenance and can
  create a PR using a GitHub App token.
* [`codeql-analysis.yml`](../../workflows/codeql-analysis.yml),
  [`scorecard.yml`](../../workflows/scorecard.yml), and
  [`vulnerability-scan.yml`](../../workflows/vulnerability-scan.yml) provide
  separate security workflows with their own triggers.
* [`setup-yarn/action.yml`](../../actions/setup-yarn/action.yml) owns shared
  Node, Corepack, and immutable Yarn setup.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Establish the requested outcome and inspect affected triggers, jobs,
   scripts, composite actions, and consumers. Reuse existing checks. Ask
   before changing event coverage, required check identities, permissions,
   concurrency, or failure policy.
2. Compare push, pull request, scheduled, and manual execution paths as
   applicable, including fork restrictions and PRs targeting non-default
   branches. Preserve required job dependencies and conditions; confirm
   repository rules separately rather than assuming YAML defines every
   required check.
3. Keep permissions minimal and preserve credential and trust boundaries. Do
   not execute untrusted PR content with privileged credentials or expose
   secrets in logs. Preserve the Docker updater's default-branch guard and
   bounded publication scope unless an approved change explicitly requires
   otherwise.
4. Inspect command side effects and execution environments. The translation
   checks can modify tracked catalogs; use appropriate isolation or
   authorization. Update directly related documentation when workflow
   behavior or contributor-facing commands change.
5. Report affected events and jobs, exact checks and results, changes to
   permissions or conditions, and paths that could not be exercised. A skill
   does not authorize dispatching workflows, publishing, or changing Git
   history.

## Validation [ᐞ](#table-of-contents)

<a id="validation"></a>

Run `make lint-workflows` for workflow syntax changes. It downloads and
verifies pinned tooling and requires network access. Run focused Make script
regression targets when their behavior changes, and select relevant application
checks for modified CI commands. Guidance-only Markdown changes require
Markdown validation rather than execution of every workflow described.

After an authorized push or PR, inspect the relevant GitHub Actions jobs and
event conditions. Static validation and a green unrelated job do not establish
that a scheduled, manual, fork, or otherwise skipped path works. Report
unavailable tools, untested paths, and failed checks explicitly.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
