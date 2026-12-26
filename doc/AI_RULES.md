# What is this?

This document explains ownership and maintenance of AI guidance and how
recurring issues can be addressed through repository tooling and CI. The
repository-wide operating rules live in [`AGENTS.md`](../AGENTS.md).

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Rule hierarchy](#rule-hierarchy)
  * [Guidance ownership](#guidance-ownership)
  * [Enforcement model](#enforcement-model)
  * [Recommended maintenance workflow](#recommended-maintenance-workflow)
  * [CI strategy for recurring AI mistakes](#ci-strategy-for-recurring-ai-mistakes)
  * [Validation evidence](#validation-evidence)
  * [Good rule-writing patterns](#good-rule-writing-patterns)
  * [Related files](#related-files)

## Rule hierarchy [ᐞ](#table-of-contents)

<a id="rule-hierarchy"></a>

System and tool-level instructions take precedence. `AGENTS.md` owns the
repository-wide AI operating rules; the tool entry points and supporting
documentation should refer to it rather than define competing policies.
Existing implementation, tests, configuration, and CI are the sources of truth
for current behavior. Resolve any drift between those sources and the guidance.

## Guidance ownership [ᐞ](#table-of-contents)

<a id="guidance-ownership"></a>

* [`AGENTS.md`](../AGENTS.md) owns repository-wide AI operating rules.
* [`.github/copilot-instructions.md`](../.github/copilot-instructions.md)
  directs Copilot to those rules.
* [`CLAUDE.md`](../CLAUDE.md) directs Claude to those rules and provides
  project context, architecture, and workflow details.
* This document owns guidance maintenance and CI enforcement strategy.
* The [feature-agent workflow](FEATURE_AGENTS.md) defines task-specific agent
  roles and handoffs without replacing repository-wide rules.
* [`.github/pull_request_template.md`](../.github/pull_request_template.md)
  provides the human review checklist.

These resources apply to AI-assisted code, refactoring, documentation,
translations, tests, and dependency changes.
The [Git and reporting rules](../AGENTS.md#git-and-reporting-rules) also own
existing-checkout, branch preparation, and per-operation approval policy.
Keep skills and agent handoffs aligned with that owner rather than treating a
combined request or prior approval as permission for later Git operations.

## Enforcement model [ᐞ](#table-of-contents)

<a id="enforcement-model"></a>

Some rules, such as preferring minimal changes or existing patterns, require
judgment and review. Prefer automated checks for machine-detectable issues:
TypeScript, SCSS and Markdown linting, translation consistency, tests, and
builds. See `AGENTS.md` for the preferred validation commands and environment.
Make is the public entry point for project commands from the host and
development container. CI and image-build execution modes are guarded internal
callers used to preserve their native environments, not local routing
overrides.

Per-operation approval rules are behavioral instructions, not technical
access controls. Static documentation checks cannot prove that a client asks
for confirmations or enforces specialist role boundaries. Report unverified
client behavior as such.

The existing CI workflow in `.github/workflows/main.yml` runs linting,
translation checks, a Docker image build, and a Trivy image scan. Consult the
workflow itself for the current checks rather than assuming this list is
exhaustive.

## Recommended maintenance workflow [ᐞ](#table-of-contents)

<a id="recommended-maintenance-workflow"></a>

1. Decide whether a review issue is a one-off or a recurring pattern.
2. For a recurring issue, add or tighten a concrete rule in `AGENTS.md`.
3. If possible, back that rule with linting, tests, or CI.
4. Keep supporting entry points and context consistent with the owner.
5. Remove or simplify guidance that no longer reflects the repository.

## CI strategy for recurring AI mistakes [ᐞ](#table-of-contents)

<a id="ci-strategy-for-recurring-ai-mistakes"></a>

Prefer checks near the existing tool that owns the concern: ESLint for
TypeScript, Angular, and NgRx; Stylelint for SCSS; unit tests for behavior and
state flow; and translation tooling for i18n drift. For example, use targeted
tests when changed behavior lacks coverage and translation checks when text is
missing from a locale.

Before adding CI enforcement, ensure it addresses a recurring problem, has
understandable failure output, fits the architecture, and avoids noisy false
positives. Prefer extending existing jobs in `.github/workflows/main.yml` unless
a new check has a distinct lifecycle or runtime requirement.

## Validation evidence [ᐞ](#table-of-contents)

<a id="validation-evidence"></a>

Select the smallest relevant checks using the
[validation rules](../AGENTS.md#validation-rules). Skill validation sections
are conditional menus. Documentation-only guidance edits do not require the
application checks described in that guidance.

For AI-assisted guidance changes, report three kinds of evidence separately:

* **Static checks:** `make lint-md` checks tracked Markdown style.
  `make check-skills` checks skill metadata, index coverage, canonical AI
  document existence, and local inline Markdown links and anchors across the
  repository, including untracked files. Generated directories and symlink
  traversal are excluded; see the [script guide](../scripts/README.md#ai-skill-validation).
  It does not validate agent front matter or fetch external links.
  Run `make test-skills` when checker behavior or its regression tests change.
* **Manual contract review:** Inspect the complete diff, affected profiles,
  instructions, and callers for consistent role boundaries, approvals, and
  handoffs. Review client-specific fields and tools against current client
  documentation. Manual review does not prove client enforcement.
* **Live-client verification:** When discovery, permissions, or routing
  changes, exercise the affected path in the intended client using an
  authorized, bounded scenario. Record the client and version, scenario,
  observed result, and remaining gaps. See the
  [feature-agent guide](FEATURE_AGENTS.md#compatibility-and-limitations).

State exact commands and results, including skipped or blocked checks. If a
necessary client or authorized scenario is unavailable, label the affected
behavior unverified. A static pass does not prove discovery, approval
enforcement, delegation, or execution of the workflow being documented.

## Good rule-writing patterns [ᐞ](#table-of-contents)

<a id="good-rule-writing-patterns"></a>

Prefer concise, concrete, testable rules tied to repository paths or commands.
For example, specify where shared state belongs or which translation files must
be updated rather than asking assistants to "follow best practices".

## Related files [ᐞ](#table-of-contents)

<a id="related-files"></a>

* [`README.md`](../README.md)
* [`AGENTS.md`](../AGENTS.md)
* [`CLAUDE.md`](../CLAUDE.md)
* [`.github/copilot-instructions.md`](../.github/copilot-instructions.md)
* [AI agents and skills](AI_AGENTS_AND_SKILLS.md)
* [AI agent client setup](AI_AGENT_CLIENT_SETUP.md)
* [Task-specific skills](../.github/skills/README.md)
* [`.github/pull_request_template.md`](../.github/pull_request_template.md)
* [`.github/workflows/main.yml`](../.github/workflows/main.yml)

---

[Back to resources index](README.md) - [Back to main README.md](../README.md)
