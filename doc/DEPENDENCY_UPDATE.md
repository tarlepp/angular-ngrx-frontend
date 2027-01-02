# What is this?

This documentation contains information on how to update package dependencies
within this application. The documentation relies on that you are using
[Docker Engine](https://docs.docker.com/engine/install/) to run this
application.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Quick steps](#quick-steps)
  * [Update Yarn itself](#update-yarn-itself)
  * [Major version update](#major-version-update)
  * [Other updates](#other-updates)
    * [Automated Dependabot consolidation](#automated-dependabot-consolidation)
    * [Version overrides](#version-overrides)
  * [CVE remediation evidence](#cve-remediation-evidence)
  * [External links and resources](#external-links-and-resources)

## Quick steps [ᐞ](#table-of-contents)

<a id="quick-steps"></a>

There are a few quick steps below on what you need to do to update the
application package dependencies.

1. Use the supported Make dependency workflow to review and update packages.
   `make update` opens the interactive update flow; do not invoke Yarn, Angular
   CLI, or update utilities directly. The `make ng` target only displays
   supported Angular CLI help and does not forward generic arguments such as
   `ng update`.
2. Review and update dependency manifests within the approved scope.
3. Re-run installation with lockfile validation:

   ```bash
   make install-immutable
   ```

4. Test that the application works with the relevant Make targets.
5. Profit ¯\\\_(ツ)_/¯

### Yarn 4 notes [ᐞ](#table-of-contents)

<a id="yarn-4-notes"></a>

This repository is pinned to Yarn 4 via `packageManager` in `package.json`
and the project-managed release under `.yarn/releases/`.

Use Make targets for package-manager operations from either the host or a Dev
Container. Local Make targets route to the running development container.

## Update Yarn itself [ᐞ](#table-of-contents)

<a id="update-yarn-itself"></a>

Use these steps when you want to update Yarn to the latest stable version for
this repository.

1. Update Yarn release used by this project:

   ```bash
   make yarn-upgrade
   ```

2. Refresh lockfile/install metadata and validate:

   ```bash
   make install-immutable
   ```

3. Review the changed Yarn files (typically `package.json`, `.yarnrc.yml`,
   `.yarn/releases/*`, and sometimes `yarn.lock`).

## Major version update [ᐞ](#table-of-contents)

<a id="major-version-update"></a>

When there is a `Major` version update (eg. 12.x.y to 13.0.0) within Angular we
need to check proper instructions from official [Angular Update Guide](https://update.angular.io).

## Other updates [ᐞ](#table-of-contents)

<a id="other-updates"></a>

From time to time it's a good idea to update library dependencies as well.

Use one of the following commands depending on your goal:

```bash
make update             # Interactive dependency updates
make install-immutable  # Validate the resulting lockfile
```

The daily `Report Dependabot pull request status` workflow provides a read-only
summary of open Dependabot PRs and their GitHub merge states. It can also be
manually dispatched on the default branch. The report does not inspect alert
details, change PRs, or prove that checks have passed; see the
[script guide](../scripts/README.md#dependabot-pr-status).

### Automated Dependabot consolidation [ᐞ](#table-of-contents)

<a id="automated-dependabot-consolidation"></a>

The `Consolidate Dependabot pull requests` workflow runs daily or by manual
dispatch on the default branch. It reviews open Dependabot PRs titled
`Chore(deps):`, requires a successful `dependency-review` result and successful
named check/status contexts, reads matching open Dependabot alerts, and
combines eligible PR heads into one aggregate PR. The aggregate PR runs its
own CI and security checks; source PRs remain open and unchanged, and the
workflow never merges them.

The workflow uses the existing Docker image updater GitHub App credentials in
`DOCKER_IMAGE_UPDATE_APP_CLIENT_ID` and `DOCKER_IMAGE_UPDATE_APP_PRIVATE_KEY`.
A separate token with `vulnerability-alerts: read` reads Dependabot alerts; the
App installation must grant that permission. A second token is limited to
repository contents, pull-request, and workflow writes and is created only
when the aggregate has changes. The App installation must also grant workflow
write permission to publish updates to workflow files. The workflow's
`GITHUB_TOKEN` is read-only for source PR and check data. Merge conflicts and
missing or failing reports are listed as exclusions in the job summary. See the
[script guide](../scripts/README.md#dependabot-pr-consolidation) for the
eligibility and update behavior.

### Version overrides [ᐞ](#table-of-contents)

<a id="version-overrides"></a>

The `resolutions` field in `package.json` makes a dependency use a newer
version of a package than it asks for. Use it only for a security fix that no
normal update provides, and test the dependency that uses the package.

The `glob`, `css-what`, and `parse5` overrides are for
`@jsverse/transloco-keys-manager`, directly or through `cheerio`. When either
of them is updated, remove the overrides that are no longer needed, and run
`make install` and `make extract-translations`.

Do not override `domutils` to version 4 while `cheerio` uses version 3. The
translation tool then fails on templates that have
[Transloco comment markers](https://github.com/jsverse/transloco/tree/master/libs/transloco-keys-manager)
inside a `transloco` container.

## CVE remediation evidence [ᐞ](#table-of-contents)

<a id="cve-remediation-evidence"></a>

The manual `Collect CVE remediation evidence` workflow gathers information for
review before any package or image remediation. It does not edit dependency
inputs, create branches or PRs, publish images, or change existing security
gates. Dependabot and the Docker image updater retain their existing roles.
For undisclosed vulnerabilities, follow [the security policy](../SECURITY.md)
before putting details in workflow inputs or other repository-visible output.

After `.github/workflows/cve-evidence.yml` is available on the default branch:

1. Select a completed `CI` or `Vulnerability Scan` run from this repository at
   the default branch's current commit. Push, scheduled, and manual source runs
   are supported; PR, fork, unrelated, incomplete, and stale runs are rejected.
   The source run is context, not proof that a CVE exists.
2. In **Actions**, select **Collect CVE remediation evidence**, choose the
   default branch, and enter the source run's numeric ID or canonical run URL.
   Alternatively, replace `RUN_ID` in this host-side command:

   ```bash
   gh workflow run cve-evidence.yml --ref master -f source-run=RUN_ID
   ```

3. Inspect the independent Yarn and development/production image jobs.
   Download their artifacts and `cve-source` from the same workflow run within
   seven days. The source artifact records the validated commit, source run
   attempt, event, workflow, and conclusion without downloading source artifacts
   or executing code from the supplied run.
4. Review the findings and approve a bounded fix separately. No automatic
   remediation or publication is authorized by collecting evidence.

The workflow checks out the selected default-branch commit with persisted Git
credentials disabled. It has `contents: read`; only source validation adds
`actions: read` to inspect the source run. It uses no GitHub App credentials,
write token, `workflow_run` trigger, or automatic recovery loop. Normal immutable
Yarn setup can execute that trusted commit's dependency lifecycle scripts.

Yarn evidence includes Node/Yarn versions, the source SHA, raw NDJSON from
`yarn npm audit --all --recursive --json --no-deprecations`, and its exit code.
This is the private audit command used by the workflow's
`make cve-yarn-context` and `make cve-yarn-audit` evidence targets, not a local
project-command entrypoint. Those Make targets preserve the native workflow
environment; the audit records the original Yarn status in the artifact before
Make returns the failure result.
This covers direct and transitive application and development npm dependencies
using the configured advisory registry. Deprecation-only warnings are excluded.
The audit's original exit code is preserved: advisories or audit errors fail
the Yarn job, while the upload is still attempted. An incomplete report or
failed command is not a clean audit.

Both image targets are built with `--pull --no-cache`, without pushing. Their
artifacts record the source SHA, target, local image ID and platform, Trivy JSON,
and available scanner/database version information. Trivy uses a fresh cache
directory without restoring the action cache and retains the fixable
HIGH/CRITICAL OS/library failure settings. Evidence upload is attempted after
scan failure when the build succeeded. Build, scanner, upload, or cancellation
failures can leave missing or partial evidence; inspect each step's result.

Coverage is limited to the configured registry and runner platform. Digest-pinned
base images do not change merely because a build uses `--pull`. Development
images do not contain the dependencies installed at container startup, and
production images contain compiled frontend assets rather than the builder's
dependency tree; the separate Yarn audit complements, not duplicates, those
image scans. No findings does not prove that the application is vulnerability-free
or that a proposed fix works. Rescan the final affected artifacts after an
approved remediation.

The source validator uses GitHub CLI. Validate metadata and run isolated
offline regressions through Make:

```bash
make validate-cve-source
make test-cve-source
```

## External links and resources [ᐞ](#table-of-contents)

<a id="external-links-and-resources"></a>

* [Angular Update Guide](https://update.angular.io)
* [ng update](https://angular.io/cli/update)
* [Yarn CLI - up](https://yarnpkg.com/cli/up)

---

[Back to resources index](README.md) - [Back to main README.md](../README.md)
