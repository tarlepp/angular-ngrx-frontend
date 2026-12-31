# What is this?

This page records the GitHub merge checks observed for the default `master`
branch and how to verify them. Branch protection and repository rules are
configured on GitHub, not in this checkout; recheck the live settings before
relying on this snapshot.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Observed master requirements](#observed-master-requirements)
  * [Verify current settings](#verify-current-settings)
  * [Workflow checks and merge gates](#workflow-checks-and-merge-gates)

## Observed master requirements [ᐞ](#table-of-contents)

<a id="observed-master-requirements"></a>

Read-only GitHub branch-protection inspection on 2026-12-31 reported strict
required status checks for `master`. The listed contexts were:

* `Lint application code`
* `Lint documentation files`
* `Lint application SCSS files`
* `Build application Docker image`
* `security/snyk (tarlepp)`
* `Check that there are no untranslated text tags`
* `Check that translations are up-to-date`
* `Run unit tests`

Strict checks mean the pull request branch must be up to date with its base
before merging. The Snyk context is not defined in the checked-in
`.github/workflows/` files; treat it as an external integration check unless
the repository configuration identifies a different owner.

`Run unit tests` covers both the Vitest unit tests and the Playwright browser
smoke test. It is required separately because the Docker image build is skipped
when tests fail, and GitHub treats a skipped required job as successful.

These are the contexts returned for `master`, not a promise that the same
requirements apply to other target branches. A workflow running on a pull
request does not automatically make its check a required merge gate.

## Verify current settings [ᐞ](#table-of-contents)

<a id="verify-current-settings"></a>

Use the read-only GitHub CLI endpoints below to refresh the snapshot:

```bash
gh api repos/tarlepp/angular-ngrx-frontend/branches/master/protection/required_status_checks
gh api repos/tarlepp/angular-ngrx-frontend/rulesets --paginate
```

The branch-protection response includes the required contexts and the
`strict` setting. The rulesets endpoint helps identify additional rules that
may apply. Both are live administrative settings; this document and workflow
YAML do not replace them.

## Workflow checks and merge gates [ᐞ](#table-of-contents)

<a id="workflow-checks-and-merge-gates"></a>

[`GITHUB_WORKFLOWS.md`](GITHUB_WORKFLOWS.md) documents the workflow triggers
and job dependencies. In particular, `main.yml` also runs workflow validation,
a Docker base-image check, and an always-run summary. These jobs are not listed
as separate required contexts in the `master` branch-protection snapshot above.
The `Dependency Review` workflow runs on pull requests, but its context is not
in that required list either. Do not infer merge requirements from a job name,
a `needs` dependency, or a successful unrelated workflow; check the current
GitHub settings.

The CI change classifier is report-only and does not choose or skip required
checks. Its summary is not a substitute for branch protection. See the
[workflow guide](GITHUB_WORKFLOWS.md#report-only-ci-classification).

---

[Back to resources index](README.md) - [Back to main README.md](../README.md)
