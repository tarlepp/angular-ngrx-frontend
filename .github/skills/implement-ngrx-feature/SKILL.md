---
name: implement-ngrx-feature
description: Add or change shared NgRx state, actions, reducers, selectors, and effects using the existing frontend store structure.
---

# What is this?

Use this skill when adding or changing shared NgRx state, actions, reducers,
selectors, effects, or store registration. Follow the
[shared guidance](../shared-guidance.md), including test-first development
for behavior changes. Prefer extending an existing feature over introducing a
parallel state container.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Store map](#store-map)
  * [Workflow](#workflow)
  * [Validation](#validation)

## Store map [ᐞ](#table-of-contents)

<a id="store-map"></a>

Inspect the feature, callers, and tests before choosing a change:

* [Root state](../../../src/app/store/app.state.ts),
  [reducer registration](../../../src/app/store/app.reducers.ts),
  [effect registration](../../../src/app/store/app.effects.ts), and
  [bootstrap](../../../src/main.ts): state keys, wiring, and runtime checks.
* [Store exports](../../../src/app/store/index.ts) and the action, state,
  selector, reducer, and type barrels alongside it: public imports and
  registration. The reducer barrel is consumed by root registration.
* [Version actions](../../../src/app/store/version/version.actions.ts),
  [types](../../../src/app/store/version/version.type.ts),
  [state](../../../src/app/store/version/version.state.ts),
  [reducer](../../../src/app/store/version/version.reducer.ts),
  [selectors](../../../src/app/store/version/version.selectors.ts), and
  [effects](../../../src/app/store/version/version.effects.ts): one existing
  request, success, and failure pattern.
* [Authentication reducer tests](../../../src/app/store/authentication/authentication.reducer.spec.ts):
  nearby examples of state-transition assertions.
* [Session storage meta-reducer](../../../src/app/store/meta-reducers/local-storage-sync.reducer.ts):
  currently rehydrates the `layout` slice. Other slices must not be assumed
  to persist across reloads.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Define the shared state and observable behavior with its consumers. Decide
   the initial, loading, success, failure, reset, and concurrency semantics
   when relevant. Ask before changing user-visible behavior, persistence,
   public action contracts, or unspecified failure handling.
2. Start with a failing behavior test following shared guidance. Inspect
   existing selectors and state slices first; keep local presentation-only
   state local. Use typed actions and payloads, and keep the affected state,
   action types, and exports consistent with the existing feature.
3. Keep reducers pure and immutable. Model transitions explicitly, including
   loading and error cleanup where needed. Keep actions and state compatible
   with the serializability and immutability runtime checks configured at
   bootstrap; do not disable checks to accommodate an implementation.
4. Read shared state through selectors. Compose selectors for derived values
   and update dependent consumers when contracts change. Do not copy derived
   state into another store slice merely to avoid selecting it.
5. Keep I/O and other side effects in services or effects. Choose RxJS
   flattening behavior deliberately for repeated actions: cancellation,
   queuing, parallel work, and ignoring duplicates are different contracts.
   Handle failures without terminating future effect processing or silently
   reporting success. Mark effects that do not emit actions as
   `dispatch: false`.
6. If a new slice is actually needed, align its key across root state,
   reducer registration, and feature selectors; register effects and update
   existing barrels as applicable. Existing slices need no duplicate
   registration. Keep router integration and unrelated features unchanged.
7. Inspect rehydration and privacy before changing persisted state. The
   current meta-reducer stores `layout` in session storage; changing its
   shape or persisted keys may affect existing sessions. Agree on migration,
   defaults, and sensitive data handling before changing persistence.
8. Trace effects and selectors through their actual callers, including
   component subscriptions, routing, and cleanup where applicable. Keep
   presentation components focused on dispatching and view state rather
   than moving service calls or business effects into them.

## Validation [ᐞ](#table-of-contents)

<a id="validation"></a>

* Follow [write-tests](../write-tests/SKILL.md). Cover meaningful reducer
  transitions and immutability, selector outputs, effect success and failure,
  and relevant repeated-action or rehydration behavior. Use real cooperating
  application code at the appropriate boundary and isolate unrelated I/O.
* Run the smallest relevant Karma tests and `yarn lint:ts` inside the Node
  development container. Check the actual test runner and browser prerequisites;
  report missing prerequisites rather than claiming checks passed.
* For this skill's Markdown, run `yarn lint:md` and explicitly lint this new
  file with `npx markdownlint-cli2 .github/skills/implement-ngrx-feature/SKILL.md`;
  the repository lint command only includes tracked Markdown files.
* Report validation and unverified behavior. Static documentation checks do
  not prove client skill discovery or runtime store behavior.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
