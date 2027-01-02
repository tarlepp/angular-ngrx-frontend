---
name: write-tests
description: Add or update Angular and NgRx tests using the repository's Vitest setup.
---

# What is this?

Use this skill when adding or changing frontend tests or choosing a test
boundary for Angular or NgRx behavior. Follow the
[shared guidance](../shared-guidance.md), including its test-first workflow.
For repository scripts, inspect their existing tests rather than assuming
Vitest runs them.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Test boundaries](#test-boundaries)
  * [Workflow](#workflow)
  * [Validation](#validation)

## Test boundaries [ᐞ](#table-of-contents)

<a id="test-boundaries"></a>

Select the highest feasible boundary that demonstrates the affected behavior,
without requiring unrelated infrastructure. Test pure reducer transitions
directly; use Angular testing utilities and real cooperating application
components when their interaction is the contract. Stub unrelated dependencies
only as needed, and assert meaningful observable outcomes rather than
incidental internal calls.

Application specs live in a `__tests__` folder next to the code they test, for
example
[`authentication.reducer.spec.ts`](../../../src/app/store/authentication/__tests__/authentication.reducer.spec.ts).
Playwright browser tests live in [`e2e/`](../../../e2e/). They
mock the backend with the shared helpers in
[`backend.ts`](../../../e2e/backend.ts) and do not verify a live backend
contract. Use the keyboard for submenus, because a submenu closes if the mouse
passes over another menu item.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Inspect the affected callers, nearby specs, and test configuration. Cover
   changed behavior and meaningful failure or edge cases, not implementation
   details or framework behavior.
2. For features and bug fixes, follow the shared red–green–refactor workflow.
   Record the intended failing result before editing implementation and rerun
   affected tests after the fix and any refactoring.
3. Keep test data isolated and use the smallest necessary doubles. For NgRx,
   check relevant action outcomes, state transitions, and error paths; verify
   immutability when it is part of the affected contract.
4. Do not leave temporary `WIP` descriptions, focused specs such as `it.only`
   or `describe.only`, or disabled specs such as `it.skip` or `describe.skip`
   introduced by the task.

## Validation [ᐞ](#table-of-contents)

<a id="validation"></a>

Run relevant tests with the Make targets. CI runs its headless unit-test
target in the guarded native-runner mode:

```bash
make test-headless
```

For browser journeys, install the documented Chromium prerequisites and run
`make e2e`; see [project commands](../../../doc/COMMANDS.md#project-commands).

Use the smallest relevant test selection supported by the installed Angular
runner's Make interface, then broaden checks when affected behavior warrants
it. Use `make test-headless SPEC=<path or glob>` to run only matching specs.
Vitest runs them in Node.js with jsdom, which has no layout or rendering; cover
behavior that needs a real browser with Playwright. If a prerequisite is
missing, report the check as blocked rather than claiming success.

Check the `test` target in [`angular.json`](../../../angular.json) and
[CI](../../workflows/main.yml) for current runner behavior. Changes only to
documentation or skill text do not by themselves require application tests.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
