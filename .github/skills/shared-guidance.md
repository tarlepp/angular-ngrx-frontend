# What is this?

This document provides common guidance for the repository's
[task-specific skills](README.md). [`AGENTS.md`](../../AGENTS.md) remains the
authority for repository-wide operating rules.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Preparation](#preparation)
  * [Test-first changes](#test-first-changes)
  * [Validation and handoff](#validation-and-handoff)

## Preparation [ᐞ](#table-of-contents)

<a id="preparation"></a>

Inspect the affected implementation, callers, tests, and current configuration
before choosing a change. Clarify missing behavior or decisions with the
developer. Preserve existing work and do not treat a skill as authorization
to stage, commit, publish, or rewrite Git history.
Follow the [Git and reporting rules](../../AGENTS.md#git-and-reporting-rules)
for existing-checkout and branch preparation. Ask for a separate confirmation
before each state-changing Git or GitHub operation, including fetching refs;
neither a combined request nor earlier approval authorizes the next operation.
Agents that cannot ask directly return the pending operation through their
caller. Do not create a worktree or clone as a workaround for existing work.

Use Make as the public entry point for project commands from either the host or
development container. Do not recommend direct package-manager or interpreter
invocations as alternatives; follow `AGENTS.md` for local routing and guarded
CI/image-build exceptions.

## Test-first changes [ᐞ](#table-of-contents)

<a id="test-first-changes"></a>

For a feature or bug fix, first write or extend an executable test, or use an
existing test that exposes the issue. Choose the highest feasible meaningful
behavior boundary. Run the test before changing implementation and record the
command and failure; confirm it fails for the intended behavior rather than
an environment or setup problem. If valid red evidence is unavailable, stop
and report the blocker.

For a bug regression, temporarily mark the test description `WIP` without
disabling it. Make the smallest fix, run the test until green, and refactor
without changing behavior. Remove the marker and rerun affected tests on the
final contents, confirming that the intended tests ran. Do not leave
task-introduced focused or disabled tests. Documentation-only changes do not
require application tests solely for this workflow.

## Validation and handoff [ᐞ](#table-of-contents)

<a id="validation-and-handoff"></a>

Choose checks from the complete task diff, including staged, unstaged, and new
task files, while excluding unrelated work. Follow the
[validation rules](../../AGENTS.md#validation-rules): skill validation sections
are conditional menus, not mandatory command lists. Documentation-only edits
need documentation checks, not the application checks described in that text.

Run project commands through Make in the Node development container. Inspect
command side effects first: translation extraction and checking can modify
tracked catalogs. Run ShellCheck through `make lint-shell` for changed Bash or
POSIX `.sh` scripts; syntax checks and regression tests are not substitutes.
Verify wiring through its actual configured caller where appropriate.

Run checks on final affected contents. Reuse successful results only while
their inputs remain unchanged; later edits or a new base can invalidate them.
Independent verification still performs its own scoped checks. Local focused
checks do not select or skip CI jobs.

Report changed paths, exact commands and observed results, relevant red and
green evidence, and any skipped or blocked checks and unverified behavior.
Distinguish [static, manual, and live-client evidence](../../doc/AI_RULES.md#validation-evidence)
for AI guidance. Do not treat an unavailable check as passing or claim that
documenting a workflow proves its runtime behavior.

Before a completed-step or final handoff, inspect Git state and the complete
task changes. Follow the
[commit-proposal rule](../../AGENTS.md#git-and-reporting-rules) only when
uncommitted task changes remain; omit proposals when all task work is committed.
Keep the handoff scoped to the change rather than imposing a fixed report
template on every skill.

---

[Back to previous](README.md) - [Back to main README.md](../../README.md)
