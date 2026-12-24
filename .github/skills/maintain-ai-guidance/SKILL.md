---
name: maintain-ai-guidance
description: Maintain frontend AI instructions, agent profiles, skill workflows, and their documentation.
---

# What is this?

Use this skill when changing repository AI instructions, custom agent profiles,
or skill guidance and indexes. Follow the [shared guidance](../shared-guidance.md).
This skill does not authorize implementation, Git operations, or changes to
agent permissions or approval boundaries.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Guidance ownership](#guidance-ownership)
  * [Workflow](#workflow)
  * [Agent and skill contracts](#agent-and-skill-contracts)
  * [Validation](#validation)

## Guidance ownership [ᐞ](#table-of-contents)

<a id="guidance-ownership"></a>

Inspect the affected owner and its consumers before editing:

* [`AGENTS.md`](../../../AGENTS.md) owns repository-wide operating rules;
  [Copilot instructions](../../copilot-instructions.md) are an entry point.
* [`CLAUDE.md`](../../../CLAUDE.md) provides project context and workflow
  guidance; [`doc/AI_RULES.md`](../../../doc/AI_RULES.md) explains guidance
  ownership and maintenance.
* The [skill index](../README.md) lists task-specific skills, and
  [shared guidance](../shared-guidance.md) holds their common workflow.
* When agent profiles or their guide exist, inspect their actual roles,
  callers, and documented routing rather than assuming a client supports them.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Establish the requested outcome, affected audience, and evidence. Check
   existing guidance and implementation before adding a rule or skill; prefer
   updating its existing owner to duplicating policy.
2. Keep repository-wide policy, project context, agent routing, and
   task-specific guidance in their respective owners. When a repository-wide
   policy changes, align its related entry points and documentation as required
   by [`AGENTS.md`](../../../AGENTS.md).
3. Update affected consumers and cross-references. A skill needs an accurate
   trigger, matching directory and front-matter name, relevant workflow and
   validation, and one entry in the [index](../README.md).
4. Preserve unrelated work and existing approval boundaries. Return unclear
   contracts, unsupported clients, or proposed changes to role authority and
   approval gates to the developer for a decision.

## Agent and skill contracts [ᐞ](#table-of-contents)

<a id="agent-and-skill-contracts"></a>

When changing an agent, inspect its front matter, instructions, intended
visibility, tool access, delegation targets, callers, and return path together.
Preserve handoff context, approval requirements, verification independence,
and repair limits unless an explicit change is approved. A tool allowlist is
not a security sandbox, and one client's fields or tool names do not prove
another client supports the same behavior.

Skills are supporting references, not approval or verification gates. A
missing skill alone does not waive repository rules or required checks. Follow
the invoking client's actual requirements rather than assuming a skill or
agent was loaded.

## Validation [ᐞ](#table-of-contents)

<a id="validation"></a>

Inspect the complete affected diff, including untracked files, for conflicting
instructions, stale paths, and agreement between producers and consumers.
Select checks using the [shared guidance](../shared-guidance.md#validation-and-handoff)
and report these [evidence types](../../../doc/AI_RULES.md#validation-evidence)
separately:

* **Static checks:** Run `make lint-md` for Markdown and `make check-skills`
  for canonical documents, skill metadata, index, or local-link impact.
  Its link checks include repository Markdown outside the skills directory;
  they do not validate agent front matter. Run `make test-skills` when
  the checker or its tests change, not merely when skill prose changes.
  Markdown lint may exclude untracked files; do not bypass Make with a direct
  linter command or describe excluded files as checked.
* **Manual contract review:** Review affected instructions, profile fields,
  callers, role boundaries, approvals, and handoffs for consistency. Compare
  client-specific metadata and tool names with current client documentation.
  This does not prove that the client enforces the contract.
* **Live-client verification:** When discovery, permissions, handoffs, or
  repair routing change, exercise the affected path in the intended client
  using an authorized, bounded scenario. Report the client and version,
  scenario, observed results, and unverified paths. If the necessary client
  or scenario is unavailable, report the behavior as unverified, not passed.

Documentation-only changes do not require application tests solely because
this skill describes them. Changes to executable checks or CI also require
their relevant focused validation.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
