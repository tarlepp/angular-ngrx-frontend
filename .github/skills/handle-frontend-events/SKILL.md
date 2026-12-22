---
name: handle-frontend-events
description: Add or change Angular event bindings, observable subscriptions, and event-driven behavior while preserving lifecycle and NgRx contracts.
---

# What is this?

Use this skill when adding or changing frontend event bindings, observable
subscriptions, or the behavior triggered by them. Follow the
[shared guidance](../shared-guidance.md). Angular bindings, RxJS streams, and
NgRx actions are different mechanisms; do not copy Symfony listener or
subscriber registration into the frontend.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Event boundaries](#event-boundaries)
  * [Workflow](#workflow)
  * [Validation](#validation)

## Event boundaries [ᐞ](#table-of-contents)

<a id="event-boundaries"></a>

Inspect the actual producer and consumer before choosing an approach:

* The [header template](../../../src/app/shared/components/header/header.component.html)
  binds user interactions to the
  [component](../../../src/app/shared/components/header/header.component.ts),
  which dispatches actions and cleans up its subscriptions.
* The [root component](../../../src/app/app.component.ts) observes viewport
  and authentication changes. The
  [role directive](../../../src/app/shared/directives/has-role.directive.ts)
  shows a directive-owned subscription and cleanup.
* [Layout effects](../../../src/app/store/layout/layout.effects.ts) and
  [authentication effects](../../../src/app/store/authentication/authentication.effects.ts)
  react to NgRx actions. Root effects are collected in
  [app.effects.ts](../../../src/app/store/app.effects.ts) and registered in
  [main.ts](../../../src/main.ts).

These are examples, not mandatory designs for every event. An observable
subscription is not automatically a DOM listener or an NgRx effect.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Establish the producer, event or action type, payload, consumer, lifetime,
   and expected observable outcome. Clarify timing, repeated events, ordering,
   failures, and accessibility requirements when they are not specified.
   Inspect actual bindings and registration rather than inferring them from a
   class name.
2. Keep local UI interactions in the affected component or directive. Prefer
   existing Angular and Material bindings and typed component APIs; use
   services or NgRx effects for appropriate shared behavior and side effects.
   Read shared state through selectors. Avoid adding a separate event bus for
   an interaction already handled by these patterns.
3. Preserve payload types, event propagation, default browser behavior,
   keyboard access, focus, and existing translated feedback unless the task
   explicitly changes them. Do not prevent propagation or default behavior
   without a reason. Do not trust client events as authorization or expose
   sensitive payloads in logs.
4. Choose stream concurrency according to the agreed behavior: cancellation,
   ignoring repeated events, queuing, and parallel processing have different
   consequences. Preserve existing ordering and error handling unless changing
   them is intentional. Surface failures through the existing error path;
   avoid a catch that silently ends or masks a long-lived event stream.
5. Match each subscription, listener, timer, or other resource to its owner's
   lifetime. Prefer the async pipe for suitable view-only observables; when
   subscribing manually, ensure teardown on destruction or other appropriate
   completion. Remove manually registered listeners with the same callback and
   options. Do not assume every stream completes on its own or refactor
   unrelated subscriptions.
6. For action-driven behavior, trace dispatch through the registered effect,
   related reducers, and selectors. Avoid duplicate registrations or
   unintended duplicate side effects. Keep effects alive after recoverable
   failures, and preserve the existing action and error contracts.
7. Update relevant documentation if event behavior or a contributor-facing
   convention changes. Add new user-facing messages to both translation
   catalogs using the established workflow.

## Validation [ᐞ](#table-of-contents)

<a id="validation"></a>

Follow [write-tests](../write-tests/SKILL.md) and test the actual event
boundary: trigger the rendered binding, dispatch through the relevant store
and registered effect, or emit from the real cooperating source where
feasible. A direct handler call alone does not establish that a binding or
registration works. Cover relevant payloads, duplicate or rapid events,
ordering, errors, and cleanup; check keyboard and focus behavior when changed.
Choose the smallest meaningful tests and run relevant project checks in the
Node development container. Report blocked checks and unverified behavior.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
