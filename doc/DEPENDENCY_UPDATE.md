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
  * [CVE remediation evidence](#cve-remediation-evidence)
  * [External links and resources](#external-links-and-resources)

## Quick steps [ᐞ](#table-of-contents)

<a id="quick-steps"></a>

There are a few quick steps below on what you need to do to update the
application package dependencies.

1. Get `bash` to the container with `make bash` command
2. Use `ng update` to check Angular core package updates **and follow
   the instructions of this tool to update these packages**
3. Update rest of the packages, with one of the following commands:
   1. Use `make update` command to use interactive Yarn 4 update command to
      update all the packages.
   2. Use `ncu` to list remaining packages that can be updated. Then you can
      * Change the versions to `package.json` file and restart the application
        container - this will trigger `yarn` to install new versions of those
        packages and also updates `yarn.lock` file properly.
      * Or just use `ncu -u` to automatically update all of those packages and
        restart the application container.
   3. Run command `yarn up <package>@<version>` which will update both
      `package.json` and `yarn.lock`. After doing this for all needed
      packages, restart the application container.
4. Re-run install with lockfile validation:

   ```bash
   yarn install --immutable
   ```

5. Test that the application works.
6. Profit ¯\\\_(ツ)_/¯

### Yarn 4 notes [ᐞ](#table-of-contents)

<a id="yarn-4-notes"></a>

This repository is pinned to Yarn 4 via `packageManager` in `package.json`
and the project-managed release under `.yarn/releases/`.

When working in Docker (`make bash`) or Dev Containers, run `yarn` commands
from the project root so the pinned Yarn version is used.

## Update Yarn itself [ᐞ](#table-of-contents)

<a id="update-yarn-itself"></a>

Use these steps when you want to update Yarn to the latest stable version for
this repository.

1. Open shell inside the running container:

   ```bash
   make bash
   ```

2. Update Yarn release used by this project:

   ```bash
   yarn set version stable
   yarn --version
   ```

3. Refresh lockfile/install metadata and validate:

   ```bash
   yarn install --immutable
   ```

4. Commit changed Yarn files (typically `package.json`, `.yarnrc.yml`,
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
yarn up -i            # interactive updates
yarn up <package>     # update one package
yarn up               # update according to semver ranges
yarn install --immutable
```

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

The source validator uses Python 3 and GitHub CLI. Run its isolated, offline
regressions inside the Node development container:

```bash
python3 scripts/tests/validate-cve-source.py
```

## External links and resources [ᐞ](#table-of-contents)

<a id="external-links-and-resources"></a>

* [Angular Update Guide](https://update.angular.io)
* [ng update](https://angular.io/cli/update)
* [Yarn CLI - up](https://yarnpkg.com/cli/up)

---

[Back to resources index](README.md) - [Back to main README.md](../README.md)
