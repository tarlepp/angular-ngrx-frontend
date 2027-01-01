---
name: maintain-repository-scripts
description: Maintain repository scripts, their callers, and focused regression tests while preserving command and environment contracts.
---

# What is this?

Use this skill when adding or changing repository scripts, sourced helpers,
entrypoints, or their tests. Follow the [shared guidance](../shared-guidance.md),
including its test-first workflow for behavior changes. Inspect the affected
callers and execution environment before running commands.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Script map](#script-map)
  * [Workflow](#workflow)
  * [Validation](#validation)

## Script map [ᐞ](#table-of-contents)

<a id="script-map"></a>

Inspect the relevant implementation and actual callers:

* [Script guide](../../../scripts/README.md) and
  [Makefile](../../../Makefile): existing commands, host/container routing,
  arguments, and documented behavior.
* [Yarn helper](../../../scripts/yarn-lib.sh) and
  [upgrade script](../../../scripts/yarn-upgrade.sh): a sourced helper and
  an example of a command that changes tracked configuration and tooling.
* [Actions checker](../../../scripts/check-action-updates.sh) and its
  [offline tests](../../../scripts/tests/check-action-updates.py):
  workflow discovery, output and exit contracts, and isolated Git stubs.
* [Docker image helper](../../../scripts/docker-images.sh) and its
  [tests](../../../scripts/tests/docker-images.sh): host-side Docker and
  registry commands, output, and fixture-based checks.
* [Workflow validator](../../../scripts/lint-workflows.sh),
  [CI](../../workflows/main.yml), and the
  [Docker update workflow](../../workflows/docker-image-updates.yml):
  direct CI callers and affected tests.
* Scripts also exist outside `scripts/`, including
  [version.js](../../../version.js) and the
  [development entrypoint](../../../docker-entrypoint-dev.sh). Inspect
  package lifecycle, Docker, and other callers when those files change.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Establish the affected command and behavior, then inspect the complete
   script, nearest tests, and direct and indirect callers. Trace Make, package
   scripts, workflows, Docker, other scripts, and documentation as applicable.
   Prefer extending existing helpers and tests over a parallel framework.
2. Preserve interpreter, executable mode, sourced-versus-executed behavior,
   working-directory assumptions, arguments, environment variables, output
   streams, exit codes, network access, and side effects unless a change is
   agreed. Ask before changing public commands, supported platforms,
   destructive actions, or failure policy.
3. Check both the script and its wrappers. For example, the Actions checker
   distinguishes findings from lookup errors, while its Make wrapper treats
   exit codes `1` and `2` as informational. CI or other direct callers can
   observe different statuses; do not silently change either contract.
4. Inspect effects before executing any command. Image update, build, push,
   emulator setup, dependency upgrade, lifecycle scripts, and container
   startup can change local or remote state. Use isolated fixtures and stubs
   for tests; do not run mutation, publishing, or cleanup commands merely to
   inspect behavior. Never print credentials or private configuration.
5. Add focused regression tests before behavior changes. Exercise meaningful
   success and failure cases, output and status, missing prerequisites, and
   subprocess failures. Stub external tools at the actual boundary; unexpected
   network, Git, Docker, or registry calls should fail in offline tests.
6. Follow the owning file's language, formatting, and test conventions.
   Preserve literal data, shell quoting, paths, and executable modes. Give
   every new script and test file the required
   [script header](../document-repository-scripts/SKILL.md#script-headers),
   and update the header when behavior changes. Otherwise add concise comments
   only for non-obvious intent or safety constraints, and verify all
   documentation against actual behavior.
7. When moving or renaming files, update direct callers, tests and fixture
   copies, CI paths, and documentation. Verify script-relative paths and
   search for stale references. Review the complete diff and leave unrelated
   generated files or existing work untouched.

## Validation [ᐞ](#table-of-contents)

<a id="validation"></a>

* Run focused script tests through Make. The Actions checker tests use
  `make test-action-updates`; the Docker image helper regression uses
  `make test-docker-images` on the Docker host. Inspect test side effects and
  prerequisites first.
* Apply suitable syntax checks to changed scripts and run affected real
  callers when safe. Run `make lint-shell` for added or changed Bash/POSIX
  `.sh` scripts, including root entrypoints, sourced helpers, and tests.
  Syntax checks and regression tests do not replace ShellCheck.
* `make lint-workflows` downloads pinned actionlint and ShellCheck releases
  and checks workflows and embedded shell. Its pyflakes integration is
  disabled. It does not replace standalone shell lint or behavior tests.
* For this skill's Markdown, use `make lint-md`. Its repository scope may not
  include new untracked files; do not bypass Make with a direct linter command.
* Report command results and any unavailable checks. Offline fixtures and
  documentation checks do not prove live service behavior or client skill
  discovery.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
