---
name: update-github-actions
description: Review and update SHA-pinned GitHub Actions in frontend workflows and composite actions.
---

# What is this?

Use this skill to inspect or update external GitHub Action pins in workflows
and local composite actions. Follow the [shared guidance](../shared-guidance.md)
and the [Actions update guide](../../../doc/ACTIONS_UPDATE.md). Workflow
redesign and unrelated dependency updates are separate changes.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Discovery](#discovery)
  * [Workflow](#workflow)
  * [Validation](#validation)

## Discovery [ᐞ](#table-of-contents)

<a id="discovery"></a>

Inside the Node development container, use the existing checker:

```bash
bash scripts/check-action-updates.sh --current-pins-md
bash scripts/check-action-updates.sh
```

Inventory mode does not query upstream. Check mode needs network access and
reports candidates; it does not edit pins. Its line-based discovery covers
top-level `.yml` and `.yaml` workflows and one-level local composite action
metadata, not every possible YAML form. Inspect other relevant references
manually.

Candidates can include a different major version or a prerelease-like tag;
they are not compatibility or upgrade approval. The checker's exit codes
distinguish updates (`1`), discovery warnings (`2`), and lookup failures
(`3`). The Make wrapper treats `1` and `2` as informational, so read the
diagnostics rather than treating its success as a clean check.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Establish the approved actions and version scope. Inspect all affected
   workflows and composite actions, including intentionally different version
   lines. Review upstream release notes, inputs, outputs, runtime, and runner
   requirements. Ask before an unspecified major upgrade or permission change.
2. Verify the exact upstream release tag and commit independently of the
   checker or version comment. For a subpath action, resolve the tag in its
   owner/repository while preserving the subpath. Query both the tag and its
   peeled ref; for annotated tags, use the peeled commit. A release
   `target_commitish` or tag-object SHA alone is not proof of the commit.
3. Update the full commit SHA and version comment together in each in-scope
   occurrence. Preserve workflow conditions, inputs, permissions, and
   intentional version differences. Do not replace pins with floating tags
   or broaden token access to make an update pass.
4. Report affected paths, old and new pins, compatibility decisions, remaining
   warnings, and checks. A skill does not authorize staging, publishing, or
   dispatching workflows.

## Validation [ᐞ](#table-of-contents)

<a id="validation"></a>

Rerun the checker and inspect warnings and in-scope references; unrelated or
unapproved candidates can remain. Run `bash scripts/lint-workflows.sh` inside
the Node container for workflow validation. It validates workflow syntax, not
the runtime behavior of an action or every local composite action.

Review the relevant CI results after an authorized push or PR. State which
workflows were not exercised and whether upstream lookups were incomplete;
do not equate static checks with successful runtime execution. For changes to
the checker itself, also run `python3 scripts/tests/check-action-updates.py`
inside the container.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
