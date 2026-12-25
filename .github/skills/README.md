# What is this?

This directory contains task-specific AI skills adapted to this frontend.
Skills supplement [repository instructions](../../AGENTS.md); they do not
replace them or grant permission for Git operations.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Using skills](#using-skills)
  * [Available skills](#available-skills)
  * [Maintaining skills](#maintaining-skills)

## Using skills [ᐞ](#table-of-contents)

<a id="using-skills"></a>

Choose skills based on the actual task and affected boundaries. Follow the
[shared guidance](shared-guidance.md) and current repository instructions.
Client support for skill discovery and loading varies; the absence of a
matching skill does not waive repository rules or required validation.
For a contributor overview of how skills relate to the feature-agent workflow,
see [AI agents and skills](../../doc/AI_AGENTS_AND_SKILLS.md).

## Available skills [ᐞ](#table-of-contents)

<a id="available-skills"></a>

| Skill | Use when |
| --- | --- |
| [maintain-ai-guidance](maintain-ai-guidance/SKILL.md) | Changing AI instructions, agent profiles, or skill guidance. |
| [write-tests](write-tests/SKILL.md) | Adding or changing Angular, NgRx, Karma, or Jasmine tests. |
| [update-dependencies](update-dependencies/SKILL.md) | Reviewing or updating frontend Yarn dependencies. |
| [update-docker-images](update-docker-images/SKILL.md) | Reviewing or updating Docker image tags and digest pins. |
| [update-github-actions](update-github-actions/SKILL.md) | Reviewing or updating pinned GitHub Actions. |
| [update-github-workflows](update-github-workflows/SKILL.md) | Changing GitHub Actions workflow behavior or shared setup. |
| [fix-cve](fix-cve/SKILL.md) | Remediating reported dependency or image vulnerabilities. |
| [update-localization](update-localization/SKILL.md) | Changing translations, supported languages, locales, or timezones. |
| [update-application-configuration](update-application-configuration/SKILL.md) | Changing frontend runtime or build-time configuration. |
| [implement-frontend-authentication](implement-frontend-authentication/SKILL.md) | Changing frontend login, authentication, role guards, or token handling. |
| [implement-ngrx-feature](implement-ngrx-feature/SKILL.md) | Adding or changing shared NgRx state, selectors, or effects. |
| [update-docker-environment](update-docker-environment/SKILL.md) | Changing Docker development, runtime, Compose, or Dev Container behavior. |
| [maintain-repository-scripts](maintain-repository-scripts/SKILL.md) | Adding or changing repository scripts, callers, or focused script tests. |
| [plan-pull-requests](plan-pull-requests/SKILL.md) | Choosing a direct, independent, or stacked pull request structure. |
| [resolve-git-conflicts](resolve-git-conflicts/SKILL.md) | Resolving authorized merge, rebase, or cherry-pick conflicts. |
| [diagnose-frontend](diagnose-frontend/SKILL.md) | Investigating frontend failures using Angular, NgRx, and environment evidence. |
| [integrate-frontend-api](integrate-frontend-api/SKILL.md) | Adding or changing frontend HTTP requests and API contracts. |
| [implement-form-validation](implement-form-validation/SKILL.md) | Adding or changing Angular forms and user-facing validation. |
| [handle-frontend-events](handle-frontend-events/SKILL.md) | Adding or changing Angular event bindings, observable subscriptions, or event-driven behavior. |
| [document-repository-scripts](document-repository-scripts/SKILL.md) | Documenting repository scripts, their usage, or their callers. |
| [maintain-frontend-diagnostics](maintain-frontend-diagnostics/SKILL.md) | Changing frontend error reporting, diagnostic output, or logging behavior. |

## Maintaining skills [ᐞ](#table-of-contents)

<a id="maintaining-skills"></a>

* Put each skill in `<skill-name>/SKILL.md`, with matching `name` and a
  task-specific `description` in YAML front matter.
* Keep shared preparation, safety, and handoff guidance in
  [shared guidance](shared-guidance.md); keep task-specific workflows and
  validation in the skill.
* Use repository Markdown conventions and update this index when a skill is
  added, renamed, or removed. Run `make check-skills` and `make test-skills`.
  The checker validates skill YAML metadata, index entries, canonical AI
  document existence, and local inline Markdown links and anchors throughout
  the repository, excluding generated directories and symlink traversal.
  It does not validate agent front matter, external URLs, live client
  discovery, or delegation. See the [script guide](../../scripts/README.md#ai-skill-validation)
  for its exact scope.
* Verify referenced commands and paths against the implementation and CI.
  Run `make lint-md`. Its repository scope may not include new untracked files;
  do not bypass Make with a direct linter command.

---

[Back to main README.md](../../README.md)
