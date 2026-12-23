# What is this?

This document explains how to maintain SHA-pinned GitHub Actions in this
project.

All actions are pinned to commit SHAs (not version tags) to reduce
supply-chain risk.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Overview](#overview)
  * [Update ownership](#update-ownership)
  * [Current Action Pins](#current-action-pins)
  * [How to Update Actions](#how-to-update-actions)
  * [Checking for Updates](#checking-for-updates)
  * [Testing Updates](#testing-updates)
  * [Understanding SHA Pins](#understanding-sha-pins)
  * [Best Practices](#best-practices)
  * [Troubleshooting](#troubleshooting)
  * [Useful Resources](#useful-resources)

---

## Overview [ᐞ](#table-of-contents)

<a id="overview"></a>

This project uses SHA-pinned GitHub Actions instead of floating version tags.
That gives:

* **Security**: Prevents compromised tags from silently changing CI behavior.
* **Reproducibility**: The same action code runs every time.
* **Auditability**: It is easy to track exactly which code is running.
* **Maintenance cost**: Proposed updates still require verification and review.

### Workflows with pinned actions [ᐞ](#table-of-contents)

<a id="workflows-with-pinned-actions"></a>

* `.github/workflows/main.yml` for linting, tests, and builds.
* `.github/workflows/dependency-review.yml` for pull request dependency review.
* `.github/workflows/codeql-analysis.yml` for CodeQL scanning.
* `.github/workflows/scorecard.yml` for supply-chain scoring.
* `.github/workflows/vulnerability-scan.yml` for vulnerability scanning.
* `.github/workflows/docker-image-updates.yml` for Docker image maintenance.
* `.github/workflows/skill-pr-conflicts.yml` for bounded skill-index updates.
* `.github/actions/setup-yarn/action.yml` for shared dependency setup.

---

## Update ownership [ᐞ](#table-of-contents)

<a id="update-ownership"></a>

The `github-actions` entry in [Dependabot configuration](../.github/dependabot.yml)
is the sole automated writer of Action-update PRs. It checks daily and groups
updates into `action-dependencies`. Keep this existing owner rather than adding
a second scheduled PR writer for the same pins. Maintainers can still make
reviewed manual updates.

The [local checker](../scripts/check-action-updates.sh) is read-only. It helps
inventory references, find candidates, and identify discovery or lookup
problems; it does not apply updates or create PRs. Neither a Dependabot
proposal nor a checker finding proves compatibility or authorizes a merge.
review upstream releases, verify the release tag's commit, and inspect relevant
CI and post-merge workflow behavior before considering an update verified.

Downloaded workflow tools are a separate maintenance scope. Actionlint and
ShellCheck versions and archive checksums live in
[`scripts/lint-workflows.sh`](../scripts/lint-workflows.sh), not `uses:` entries.
They are not covered by the Action checker or this Dependabot ecosystem.
Update them manually in a focused change, verify archive checksums for every
supported architecture, and run workflow validation and its offline regression
tests through Make:

```bash
make lint-workflows
make test-workflows
```

Treat a moved-tag finding (the same version resolving to a different SHA) as
a reason to investigate, not an instruction to refresh automatically. Confirm
upstream provenance and the reason for the move before proposing a pin change.
This policy adds no workflow, schedule, token permission, or automatic merge.

---

## Current Action Pins [ᐞ](#table-of-contents)

<a id="current-action-pins"></a>

The current pin list is generated from top-level `.yml`/`.yaml` workflows and
one-level local composite action metadata so it does not become stale.

Run the public Make target to print current pins as Markdown:

```bash
make action-pins
```

From the host, Make routes local work through the running Node development
container. If it is stopped, start it with `make start`; do not run the script
directly on the host.

---

## How to Update Actions [ᐞ](#table-of-contents)

<a id="how-to-update-actions"></a>

### Step 1: Identify the action to update [ᐞ](#table-of-contents)

<a id="step-1-identify-the-action-to-update"></a>

Check which version is currently pinned in workflow files. Example:

```yaml
uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6.0.2
```

The comment is the version tag. The SHA appears before the comment.

### Step 2: Get the new commit SHA [ᐞ](#table-of-contents)

<a id="step-2-get-the-new-commit-sha"></a>

Use one of these methods to find the SHA for a new version.

#### Method A: `git ls-remote` (recommended) [ᐞ](#table-of-contents)

<a id="method-a-git-ls-remote-recommended"></a>

```bash
# Get SHA for a specific version tag.
git ls-remote --tags https://github.com/actions/checkout.git \
  'refs/tags/v6.0.3' 'refs/tags/v6.0.3^{}'
```

For an annotated tag, use the peeled `^{}` commit rather than the tag object.
For a lightweight tag, use the direct ref.

#### Method B: GitHub CLI [ᐞ](#table-of-contents)

<a id="method-b-github-cli"></a>

```bash
# If GitHub CLI is installed.
gh api repos/actions/checkout/git/refs/tags/v6.0.3 --jq '.object | {type, sha, url}'
```

Check the returned object type and dereference an annotated tag before using
its commit SHA.

#### Method C: `curl` + `jq` [ᐞ](#table-of-contents)

<a id="method-c-curl-jq"></a>

```bash
# Get the latest release tag, then verify its commit with Method A.
curl -s https://api.github.com/repos/actions/checkout/releases/latest \
  | jq -r '.tag_name'
```

The release's `target_commitish` may be a branch and is not proof of the
commit identified by the release tag.

### Step 3: Update workflow files [ᐞ](#table-of-contents)

<a id="step-3-update-workflow-files"></a>

Update every occurrence of that action across workflows.
Example: update `actions/checkout` from `v6.0.2` to `v6.0.3`.

Before:

```yaml
uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6.0.2
```

After:

```yaml
uses: actions/checkout@ABC123DEF456... # v6.0.3
```

Make sure to:

* Update all occurrences of that action.
* Keep the version tag in the comment.
* Use the full 40-character SHA.

### Step 4: Verify the update [ᐞ](#table-of-contents)

<a id="step-4-verify-the-update"></a>

Ensure all references were replaced:

```bash
# Search for old version.
grep -r "v6.0.2" .github/workflows/

# Verify new version.
grep -r "v6.0.3" .github/workflows/
```

### Step 5: Create a pull request [ᐞ](#table-of-contents)

<a id="step-5-create-a-pull-request"></a>

1. Create a branch: `git checkout -b chore/update-github-actions`
2. Commit updates with a clear message.
3. Push and open a PR.
4. Verify CI passes with new action versions.
5. Merge after approval.

---

## Checking for Updates [ᐞ](#table-of-contents)

<a id="checking-for-updates"></a>

### Method 1: Dependabot notifications [ᐞ](#table-of-contents)

<a id="method-1-dependabot-notifications"></a>

Dependabot opens grouped Action-update PRs and can update full commit SHA pins
and their version comments together. This repository's existing Action-update
PRs demonstrate that behavior; manual SHA replacement is not inherently needed.
Independently verify proposed pins and review release compatibility.

Typical flow:

1. Review the Dependabot PR and upstream release notes.
2. Verify each proposed version and SHA against its upstream release tag.
3. Check all affected workflow and composite-action references, then inspect
   the applicable validation results before merging.

### Method 2: Automated check script (recommended) [ᐞ](#table-of-contents)

<a id="method-2-automated-check-script-recommended"></a>

This repository includes an update-check script:

* Location: `scripts/check-action-updates.sh`

Run it with:

```bash
make check-action-updates
```

What it does:

* Discovers action references in top-level `.yml`/`.yaml` workflow files and
  one-level local composite action metadata.
* Compares each pin against the checker's latest version-like tag candidate.
* Resolves the full commit SHA for discovered updates.
* Shows summary output and source lines for each finding.
* Reports discovery warnings such as unpinned refs.
* Reports failed or incomplete release tag and commit SHA lookups.
* Detects "same version, new SHA" refreshes when a tag is repointed or an
  annotated tag resolves to a new commit.

Example output:

```text
================================================================================
                  GitHub Actions Update Checker
================================================================================

Checking 7 GitHub Actions for updates...

UPDATE AVAILABLE: actions/setup-node
   v6.3.0 -> v6.3.1
   SHA:   53b83947abc123def456...
   Short: 53b83947

================================================================================
                           Summary
================================================================================
Total actions checked:   7
Discovery warnings:      0
Lookup failures:         0
Up-to-date:              5
Updates available:       2
```

Exit codes:

* `0`: no discovery warnings and no updates.
* `1`: updates are available.
* `2`: discovery warnings found.
* `3`: a release tag or commit SHA lookup failed or returned no usable result.
  This takes precedence over updates and discovery warnings.

The public `make check-action-updates` target displays checker codes `1` and
`2` as informational findings, but fails when a lookup returns code `3`.
CI calls the same Make target in its guarded `EXECUTION_ENV=ci` mode while
retaining the hosted runner; this internal mode is not a local routing
override. The checker's private script exit codes and CI job result remain
distinct from the public Make target's informational mapping.

Illustrative read-only CI use (not an installed workflow or part of the current
update policy):

```yaml
# .github/workflows/check-updates.yml
name: Check Action Updates

on:
  schedule:
    - cron: '0 9 * * 1'

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6.0.2
      - run: make EXECUTION_ENV=ci check-action-updates
```

Requirements:

* `git`
* `timeout`
* `bash`

Important behavior:

* Its tag pattern can select a different major version or a prerelease-like
  tag. Review release compatibility and the requested version scope manually.
* A finding can show `vX.Y.Z -> vX.Y.Z (pin SHA refresh)` when the version
  stays the same but the tag's commit SHA has changed.
* The script continues checks even when discovery warnings are present.
* Move to a new major version manually after reviewing release notes.

Note: the script reports updates but does not apply them.

### Method 3: GitHub security alerts [ᐞ](#table-of-contents)

<a id="method-3-github-security-alerts"></a>

GitHub can notify you about:

* Dependabot action update alerts.
* Security vulnerabilities in actions.
* Breaking changes in action releases.

Check: Repository Settings -> Code security and analysis -> Dependabot alerts.

---

## Testing Updates [ᐞ](#table-of-contents)

<a id="testing-updates"></a>

### 1. Test in a feature branch [ᐞ](#table-of-contents)

<a id="1-test-in-a-feature-branch"></a>

Always test action updates before merging:

```bash
git checkout -b test/action-update
# Make action updates.
git push origin test/action-update
# Create a PR and verify CI passes.
```

### 2. Verify action behavior [ᐞ](#table-of-contents)

<a id="2-verify-action-behavior"></a>

Review release notes for behavioral changes:

```text
Example: https://github.com/actions/checkout/releases/tag/v6.0.3
```

### 3. Monitor first run after merge [ᐞ](#table-of-contents)

<a id="3-monitor-first-run-after-merge"></a>

After merge:

* Watch the next CI run carefully.
* Check logs for new warnings or errors.
* Verify behavior still matches expectations.

---

## Understanding SHA Pins [ᐞ](#table-of-contents)

<a id="understanding-sha-pins"></a>

### What is a SHA pin? [ᐞ](#table-of-contents)

<a id="what-is-a-sha-pin"></a>

A SHA is a cryptographic fingerprint of a specific commit.

* Version tag (mutable): `actions/checkout@v6.0.2`
* Commit SHA (immutable):
  `actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd`

### Why use SHA pins? [ᐞ](#table-of-contents)

<a id="why-use-sha-pins"></a>

Tags can be moved. SHAs cannot be changed once published. Pinning SHAs keeps
workflow behavior stable and auditable.

### How GitHub Actions resolves references [ᐞ](#table-of-contents)

<a id="how-github-actions-resolves-references"></a>

GitHub supports both forms:

* Tag: `uses: actions/checkout@v6.0.2`
* Full SHA: `uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd`
* Short SHA: `uses: actions/checkout@de0fac2e`

---

## Best Practices [ᐞ](#table-of-contents)

<a id="best-practices"></a>

Do:

* Keep the version tag in comments for readability.
* Update all instances of the same action together.
* Test updates in a feature branch before merging.
* Review changelogs before updating.
* Prefer full 40-character SHAs.

Do not:

* Mix tags and SHAs for the same action.
* Update only some instances of an action.
* Merge updates without testing.
* Use SHAs from unverified sources.
* Ignore breaking changes.

---

## Troubleshooting [ᐞ](#table-of-contents)

<a id="troubleshooting"></a>

### "Action not found" error [ᐞ](#table-of-contents)

<a id="action-not-found-error"></a>

If this appears after updating:

```text
Error: Can't find 'node_modules/...' from action
```

The SHA may be incorrect. Verify it:

```bash
git ls-remote --tags https://github.com/actions/setup-node.git \
  refs/tags/v6.3.0 | awk '{print $1}'
```

### Workflows fail with a new action [ᐞ](#table-of-contents)

<a id="workflows-fail-with-a-new-action"></a>

Diagnose:

1. Check the action changelog for breaking changes.
2. Read workflow logs for precise errors.
3. Reproduce locally if possible.
4. Check the GitHub Actions status page.

Then:

* Revert to the previous pin while investigating.
* Open an issue in the action repository if needed.
* Contact maintainers when appropriate.

### SHA not found in repository [ᐞ](#table-of-contents)

<a id="sha-not-found-in-repository"></a>

Problem: fetched SHA does not exist.

Verify:

```bash
# Confirm repository and tag.
git ls-remote https://github.com/OWNER/REPO.git refs/tags/TAG_NAME

# Confirm tag exists.
git ls-remote https://github.com/OWNER/REPO.git | grep TAG_NAME
```

---

## Useful Resources [ᐞ](#table-of-contents)

<a id="useful-resources"></a>

* [GitHub Actions Security Hardening](https://docs.github.com/en/actions/security-guides)
* [Dependabot Documentation](https://docs.github.com/en/code-security/dependabot)
* [SLSA Framework](https://slsa.dev/)
* [GitHub Action Marketplace](https://github.com/marketplace?type=actions)

---

## FAQ [ᐞ](#table-of-contents)

<a id="faq"></a>

Q: Why not use version tags directly?
A: Tags can be retagged or deleted. SHAs are immutable.

Q: Can SHAs be updated automatically?
A: You can automate detection, but verification should stay manual.

Q: What if a security patch is released?
A: Update the pin quickly after reviewing changelog and CI impact.

Q: How often should actions be updated?
A: Apply security fixes quickly and review regular updates monthly.

Q: Can I use short SHAs?
A: GitHub supports short SHAs, but full SHAs are recommended.

---

## Last Updated [ᐞ](#table-of-contents)

<a id="last-updated"></a>

* **Date**: 2026-04-09
* **Updated By**: GitHub Copilot
* **Next Review**: 2026-05-09

See also: `doc/README.md` and `.github/workflows/`.

---

[Back to resources index](README.md) - [Back to main README.md](../README.md)
