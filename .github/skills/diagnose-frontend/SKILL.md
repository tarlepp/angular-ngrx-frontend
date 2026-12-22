---
name: diagnose-frontend
description: Investigate frontend errors, unexpected behavior, and failing tests using Angular, NgRx, browser, and environment evidence.
---

# What is this?

Use this skill when investigating frontend failures or unexpected behavior. It
adds repository-specific context to the active client's debugging workflow; it
does not replace that workflow or grant permission to edit, run, or inspect a
paused program. Follow the [shared guidance](../shared-guidance.md).

If the client requires its IDE debugger or limits a debugging session to
diagnosis, follow those requirements. Do not bypass an unavailable required
debugger or implement a fix during a diagnosis-only session.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Investigation map](#investigation-map)
  * [Workflow](#workflow)
  * [Validation and handoff](#validation-and-handoff)

## Investigation map [ᐞ](#table-of-contents)

<a id="investigation-map"></a>

Start at the affected boundary rather than assuming a cause:

* [Angular workspace](../../../angular.json), [Karma configuration](../../../karma.conf.js),
  and [CI](../../workflows/main.yml): build modes, source maps, runner, and
  test command. Default build options enable source maps; production and
  local-production configurations disable them.
* [Bootstrap](../../../src/main.ts),
  [configuration loading](../../../src/app/shared/services/configuration-service.ts),
  and [routes](../../../src/app/app.routes.ts): startup, runtime configuration,
  and navigation.
* [NgRx state](../../../src/app/store/app.state.ts),
  [reducers](../../../src/app/store/app.reducers.ts),
  [effects](../../../src/app/store/app.effects.ts), and
  [session storage](../../../src/app/store/meta-reducers/local-storage-sync.reducer.ts):
  state transitions, effects, and rehydration. Inspect the affected feature and
  its selectors and consumers.
* [HTTP interceptors](../../../src/app/shared/interceptors/index.ts), including
  the [cache interceptor](../../../src/app/shared/interceptors/http-cache.interceptor.ts):
  request and response behavior. A cache hit for an opted-in request can return
  before later interceptors run.
* [Development instructions](../../../README.md#running-the-application) and
  [Dev Container guide](../../../doc/DEV_CONTAINERS.md): local service and IDE
  context. A backend or browser may be a separate prerequisite.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Establish the symptom, expected result, reproduction steps, affected
   environment, and observed error. Ask for missing information rather than
   guessing. Distinguish application, test, browser, backend, and container
   failures.
2. Use the narrowest authorized reproducer and trace the actual entry point,
   affected code, callers, configuration, and nearby tests. Inspect source and
   runtime evidence together; a stack trace or comment alone may not establish
   the cause.
3. Form a specific hypothesis and gather evidence that can confirm or reject
   it. When relevant, inspect action, reducer, selector, and effect flow;
   distinguish stored state from service or browser state. Check request
   routing, interceptor order, and cache behavior before attributing an HTTP
   result to the backend.
4. Use the available debugger only under its client-specific permission and
   session rules. Record observed values and locations, limit breakpoints to
   relevant application code, and clean up breakpoints or sessions created
   for the investigation. Do not claim debugger evidence that was not observed.
5. Avoid exposing credentials, tokens, private configuration, or user data in
   logs, screenshots, fixtures, and reports. Do not clear storage, change live
   data, restart shared services, or weaken error handling as a shortcut.
   Starting the development container can install dependencies and modify the
   mounted checkout; inspect side effects and obtain required approval first.
6. If implementation is authorized and the active debugging workflow permits
   it, follow [write-tests](../write-tests/SKILL.md) and shared red-green-
   refactor guidance. Reproduce the intended failure before fixing it; do not
   weaken assertions or add success-shaped fallbacks.

## Validation and handoff [ᐞ](#table-of-contents)

<a id="validation-and-handoff"></a>

Run the smallest relevant reproducer inside the Node development container and
rerun it after an authorized fix. CI uses
`yarn test --watch=false --browsers=ChromeHeadless`; a compatible Chrome or
Chromium binary is required and the development image does not install one.
Report missing prerequisites and checks not run. Documentation-only skill
changes do not require application tests.

Separate confirmed observations from hypotheses and state the affected
environment, reproduction, results, remaining uncertainty, and any unverified
fix. Static documentation checks do not prove debugger availability, client
skill discovery, or runtime behavior.

For this skill's Markdown, run `yarn lint:md` and explicitly lint the new file
with `npx markdownlint-cli2 .github/skills/diagnose-frontend/SKILL.md` in the
Node development container; the repository lint command only includes tracked
Markdown files.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
