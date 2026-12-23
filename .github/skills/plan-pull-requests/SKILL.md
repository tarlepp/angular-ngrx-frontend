---
name: plan-pull-requests
description: Plan direct, independent, or stacked pull requests from verified dependencies, review boundaries, and repository constraints.
---

# What is this?

Use this skill when deciding how to organize a change into pull requests and
selecting their bases. Follow the [shared guidance](../shared-guidance.md).
Planning does not authorize staging, committing, pushing, rewriting history,
or opening pull requests.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Planning workflow](#planning-workflow)
  * [Choosing boundaries](#choosing-boundaries)
  * [Recommendation and validation](#recommendation-and-validation)

## Planning workflow [ᐞ](#table-of-contents)

<a id="planning-workflow"></a>

1. Establish the requested outcome, acceptance criteria, delivery constraints,
   intended base, and user preferences. Ask before assuming an ambiguous base,
   merge order, or behavior. Respect an explicitly chosen target.
2. Inspect relevant implementation, tests, documentation, and
   [CI](../../workflows/main.yml) for actual dependencies. When branch context
   matters, inspect the worktree, staged and unstaged changes, untracked
   files, commits, relevant bases, and PR state without modifying them.
   Distinguish current branch content from the full diff against its target;
   verify reference freshness when necessary and report unavailable evidence.
   Fetching refs is state-changing and requires its own confirmation. Follow
   the repository rules for an existing task branch or a new task starting on
   a non-base branch; do not silently reuse it or create another checkout.
3. Group code, focused tests, documentation, and configuration that must land
   together. Identify which changes can be reviewed and validated separately,
   and whether every intermediate state is safe to merge or deploy.
4. Present the proposed scope, base, dependencies, and validation before
   execution. Preserve existing work and follow
   [repository Git rules](../../../AGENTS.md#git-and-reporting-rules);
   obtain a fresh confirmation for each later Git or GitHub operation, even
   when the original request or approved plan names the operation.

## Choosing boundaries [ᐞ](#table-of-contents)

<a id="choosing-boundaries"></a>

* Use one direct PR for a cohesive change whose implementation, tests, and
  documentation need to land together. Multiple commits or implementation
  increments do not automatically require multiple PRs.
* Use independent PRs when each change can be reviewed, tested, and merged
  without the others. A shared file or theme alone does not establish a
  dependency, although conflicts may need coordination.
* Use a stack when a child needs a specific unmerged parent change and each
  intermediate PR is a meaningful, safe review and merge boundary. Identify
  the parent and why the target base is insufficient; weigh earlier review
  against coordination, retargeting, and possible restacking.
* Keep changes together if splitting would produce an unsafe intermediate
  state. Do not invent a stack solely because the task is large or the current
  branch is not the intended base. Confirm the parent and merge order rather
  than silently overriding a user preference.

## Recommendation and validation [ᐞ](#table-of-contents)

<a id="recommendation-and-validation"></a>

For each proposed PR, state its purpose, intended base, prerequisites,
review and validation boundary, and safe merge order. For a stack, identify
which branches and PRs already exist, which are proposed, and any required
retargeting after a parent merges. Explain uncertainties and a reasonable
alternative when the structure is not obvious.

Inspect the [PR template](../../pull_request_template.md) and current CI
before drafting a PR. This repository's main workflow runs on pull requests
to any branch, including stack layers; that does not establish branch
protection or prove a particular PR passed. Include exact commands and
observed results when reporting validation, and distinguish unrun checks
from successful ones.

When suggesting titles, inspect the complete branch diff against the target,
not only the most recent commit. A plan or static skill check does not prove
the implementation, client discovery, merge readiness, or deployment behavior.

For this skill's Markdown, use `make lint-md`. Its repository scope may not
include new untracked files; do not bypass Make with a direct linter command.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
