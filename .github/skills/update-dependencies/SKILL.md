---
name: update-dependencies
description: Update frontend Yarn dependencies and lockfiles with scoped compatibility and validation checks.
---

# What is this?

Use this skill when reviewing or updating frontend application or development
dependencies. Follow the [shared guidance](../shared-guidance.md) and the
[dependency update guide](../../../doc/DEPENDENCY_UPDATE.md). Docker image
pins, GitHub Action pins, and Yarn itself have separate workflows; include
them only when the approved scope requires them.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Preparation](#preparation)
  * [Workflow](#workflow)
  * [Validation](#validation)

## Preparation [ᐞ](#table-of-contents)

<a id="preparation"></a>

Inspect [`package.json`](../../../package.json), `yarn.lock`,
[`.yarnrc.yml`](../../../.yarnrc.yml), and the affected callers. Check the
requested packages, current constraints, lockfile resolutions, and the
acceptable version range. Review existing Dependabot PRs before duplicating
their scope. Ask before a broad upgrade or an unspecified major version.

Use the Make dependency targets, which run the project's pinned Yarn in the
Node development container. The package manager
configuration enables lifecycle scripts, and `package.json` defines
`postinstall` and `prepare` hooks. Inspect their effects and review the
resulting changes; do not assume a targeted package command only touches one
file or silently disable scripts or security checks.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Review upstream release notes, peer dependencies, supported Node and
   TypeScript versions, and compatibility with the current Angular and NgRx
   packages. Coordinate related framework packages when required; do not
   widen unrelated constraints or change the runtime baseline without
   approval.
2. For Angular updates, review applicable migration guidance before applying
   changes. `make ng` displays supported CLI help but does not forward generic
   arguments, including `ng update`. Use the repository's `make update`
   workflow for dependency changes; avoid broad interactive updates unless
   requested.
3. Generate `yarn.lock` through the Make dependency targets rather than
   editing it by hand. Inspect manifest, lockfile, migration, and hook changes
   together; preserve existing work and return unexpected scope changes for a
   decision.
4. For a reported vulnerability, retain the affected artifact, dependency
   path, advisory or scanner evidence, and approved remediation scope. Do not
   suppress findings or perform unrelated upgrades merely to obtain a pass.
5. Report package names and old and new versions, compatibility or migration
   changes, exact checks and results, and unresolved findings.

## Validation [ᐞ](#table-of-contents)

<a id="validation"></a>

Run relevant Make targets, starting with `make install-immutable` to check
manifest and lockfile consistency. It still runs configured lifecycle
scripts; review their effects. Select focused tests, linting, and builds
according to the packages and code affected.

Inspect the repository's current CI and dependency review results after an
authorized push or PR. For vulnerability fixes, rerun the relevant original
scanner against the affected artifact when available; distinguish missing
scanner evidence from a clean result. A successful install or unrelated CI
job does not prove a vulnerability is fixed.

Documentation-only changes do not require dependency installation solely
because this skill describes it.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
