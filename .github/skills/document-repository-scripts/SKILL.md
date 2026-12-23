---
name: document-repository-scripts
description: Document repository scripts and their callers accurately while preserving executable behavior and environment contracts.
---

# What is this?

Use this skill when documenting scripts, script comments, usage, or callers.
Follow the [shared guidance](../shared-guidance.md). Documentation work does
not authorize changes to script behavior, execution modes, or public command
contracts.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Repository examples](#repository-examples)
  * [Workflow](#workflow)
  * [Language safeguards](#language-safeguards)
  * [Validation](#validation)

## Repository examples [ᐞ](#table-of-contents)

<a id="repository-examples"></a>

Inspect the affected implementation and its actual callers:

* The [script guide](../../../scripts/README.md) and
  [Makefile](../../../Makefile) document command entrypoints and host/container
  routing. Direct scripts and wrappers can have different exit contracts.
* The [Actions checker](../../../scripts/check-action-updates.sh) has a shell
  header and [Python tests](../../../scripts/tests/check-action-updates.py);
  the [Yarn helper](../../../scripts/yarn-lib.sh) is sourced by other scripts.
* The [Docker image helper](../../../scripts/docker-images.sh) documents
  host-only operations, arguments, and side effects. Other scripts include the
  [development entrypoint](../../../docker-entrypoint-dev.sh) and
  [version generator](../../../version.js), which run outside `scripts/`.

These are examples, not a required header template or a complete caller list.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Establish which scripts and documentation are in scope. Read each
   implementation and inspect callers, tests, Make targets, package scripts,
   workflows, Docker configuration, and existing documentation as relevant.
   Search beyond `scripts/` when the request covers repository-wide scripts.
2. Describe the verified purpose, invocation and working directory,
   interpreter, arguments, environment, prerequisites, output and exit
   behavior, and meaningful side effects as appropriate. Distinguish a
   sourced helper from an executable command and a direct script from its
   wrapper. State host versus container context and interactive or network
   requirements when they matter; do not invent unsupported options or
   exhaustive caller lists.
3. Keep examples consistent with the implementation and existing contributor
   docs. Explicitly identify commands that modify files, install tooling,
   access a network, build or push images, or remove resources. Never include
   credentials or run a command solely to document it without first checking
   its effects.
4. Follow the file's existing style and use concise comments for non-obvious
   intent, constraints, or failure behavior. Preserve shebangs, executable
   modes, tool directives, literal data, and existing runtime-visible help.
   Do not impose another repository's headers or reformat unrelated code.
5. Update affected script headers, help references, and contributor docs only
   as needed. If behavior must change to satisfy the request, separate that
   decision from documentation-only work and follow the shared test-first
   workflow with focused tests and the relevant script-maintenance guidance.

## Language safeguards [ᐞ](#table-of-contents)

<a id="language-safeguards"></a>

* For shell, preserve interpreter assumptions, sourcing behavior, quoting,
  expansions, continuations, pipelines, traps, and heredoc content. Shell
  comments must not alter commands or accidentally terminate quoted data.
* For Python, preserve shebangs, encoding declarations, future imports, and
  import order. Docstrings can be observable through `__doc__` or help output;
  preserve their behavior when required. Do not import a module merely to
  inspect documentation, since imports can have effects.
* For JavaScript or other scripts, preserve interpreter directives and
  runtime-visible strings, including generated output and help text. Inspect
  lifecycle hooks and callers before describing execution context.

## Validation [ᐞ](#table-of-contents)

<a id="validation"></a>

Review the complete diff, including file modes and any untracked files, for
unintended executable or literal-data changes. Compare documentation against
the implementation and affected callers; a static check does not prove runtime
claims. Do not execute a script merely to validate comments or a header.

Run `yarn lint:md` inside the Node development container for Markdown changes;
explicitly lint new untracked Markdown because that command uses `git ls-files`.
For executable changes, use safe, relevant syntax checks and focused tests in
the documented environment after inspecting their side effects. Report
unverified behavior and unavailable checks.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
