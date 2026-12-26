# What is this?

This guide helps contributors choose between the frontend's role-based agents
and task-specific skills. It is an orientation map, not a replacement for
[`AGENTS.md`](../AGENTS.md), the [feature-agent workflow](FEATURE_AGENTS.md),
or the [skill index](../.github/skills/README.md).

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Agents and skills](#agents-and-skills)
  * [Choose a starting point](#choose-a-starting-point)
  * [A typical workflow](#a-typical-workflow)
  * [Where guidance lives](#where-guidance-lives)

## Agents and skills [ᐞ](#table-of-contents)

<a id="agents-and-skills"></a>

Agents describe **who coordinates the work**; skills describe **what
task-specific guidance applies**. Use both when they fit the task, but neither
changes repository rules or grants permission for Git operations.

| Resource | Purpose |
| --- | --- |
| [Feature-agent workflow](FEATURE_AGENTS.md) | Describes the feature lead, architect, implementer, verifier, specialist roles, approvals, and handoffs. |
| [Skills index](../.github/skills/README.md) | Lists task-specific workflows and explains how to select and maintain skills. |
| [Shared skill guidance](../.github/skills/shared-guidance.md) | Holds common preparation, test-first, validation, and handoff guidance for skills. |

The feature-agent delivery chain is intended for multi-step features and bug
fixes. For a smaller task, follow repository instructions and the relevant
skill without invoking every agent role.

## Choose a starting point [ᐞ](#table-of-contents)

<a id="choose-a-starting-point"></a>

| Task | Start with |
| --- | --- |
| A multi-step feature or bug fix | The `feature-lead` workflow in [Feature agents](FEATURE_AGENTS.md), then the skill or skills for the affected behavior. |
| Reproducing an unexpected frontend issue | [Diagnose frontend](../.github/skills/diagnose-frontend/SKILL.md); use the feature-agent workflow if implementation and independent verification are also needed. |
| Changing Angular behavior or tests | [Write tests](../.github/skills/write-tests/SKILL.md) and the matching feature skill, such as [NgRx](../.github/skills/implement-ngrx-feature/SKILL.md), [API integration](../.github/skills/integrate-frontend-api/SKILL.md), or [form validation](../.github/skills/implement-form-validation/SKILL.md). |
| Changing scripts, AI guidance, or documentation | [Maintain repository scripts](../.github/skills/maintain-repository-scripts/SKILL.md), [maintain AI guidance](../.github/skills/maintain-ai-guidance/SKILL.md), or [document repository scripts](../.github/skills/document-repository-scripts/SKILL.md), as applicable. |
| Changing dependencies, Docker, localization, or GitHub Actions | Choose the corresponding workflow from the [skills index](../.github/skills/README.md). |

These are starting points, not an exhaustive map. Select skills from the
actual behavior and boundaries being changed; consult more than one when a
task spans concerns.

## A typical workflow [ᐞ](#table-of-contents)

<a id="a-typical-workflow"></a>

1. Read the [repository instructions](../AGENTS.md) and inspect the affected
   code, callers, tests, and current configuration.
2. Select relevant skills from the [index](../.github/skills/README.md). For
   multi-step feature or bug work, use the feature lead to clarify scope and
   coordinate the approved plan, implementation, and independent verification.
3. Follow the selected workflow and the repository's [validation rules](../AGENTS.md#validation-rules).
   Skill command lists are conditional guidance, not a requirement to run
   unrelated checks.
4. Obtain separate confirmation before each state-changing Git or GitHub
   operation, as required by the [Git rules](../AGENTS.md#git-and-reporting-rules).

Static documentation checks do not prove that a client discovers an agent,
loads a skill, supports nested delegation, or enforces approvals. See the
[feature-agent compatibility notes](FEATURE_AGENTS.md#compatibility-and-limitations)
for live-client verification expectations.

## Where guidance lives [ᐞ](#table-of-contents)

<a id="where-guidance-lives"></a>

* [`AGENTS.md`](../AGENTS.md) owns repository-wide operating rules.
* [Copilot instructions](../.github/copilot-instructions.md) are the Copilot
  entry point to those rules.
* [`CLAUDE.md`](../CLAUDE.md) provides project context and workflow notes.
* [AI rules](AI_RULES.md) describe guidance ownership, maintenance, and
  validation evidence.
* [Copilot client setup](AI_AGENT_CLIENT_SETUP.md) covers client support,
  customization discovery, tool access, and troubleshooting.
* [Feature agents](FEATURE_AGENTS.md) document agent roles and handoffs.
* The [skills index](../.github/skills/README.md) and its
  [shared guidance](../.github/skills/shared-guidance.md) document
  task-specific workflows.
* The [pull request template](../.github/pull_request_template.md) provides
  the human review checklist.

---

[Back to resources index](README.md) - [Back to main README.md](../README.md)
