---
name: implement-form-validation
description: Add or change Angular forms and validation while preserving user experience, translations, and backend contracts.
---

# What is this?

Use this skill when adding or changing Angular forms, validators, or
user-facing validation messages. Follow the
[shared guidance](../shared-guidance.md), including test-first development
for behavior changes. Client validation improves feedback; it does not replace
backend validation or authorization.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Form and error map](#form-and-error-map)
  * [Workflow](#workflow)
  * [Validation](#validation)

## Form and error map [ᐞ](#table-of-contents)

<a id="form-and-error-map"></a>

Inspect the affected form, consumers, and tests:

* [Login component](../../../src/app/auth/login/login.component.ts),
  [template](../../../src/app/auth/login/login.component.html), and
  [credentials interface](../../../src/app/auth/interfaces/credentials-request.interface.ts):
  an existing reactive form, Material errors, and submission payload.
* [Authentication effects](../../../src/app/store/authentication/authentication.effects.ts)
  and [reducer](../../../src/app/store/authentication/authentication.reducer.ts):
  login loading, failure, and reset behavior used by that form.
* [Snackbar service](../../../src/app/shared/services/snackbar-service.ts),
  [server error interface](../../../src/app/shared/interfaces/error-message-server.interface.ts),
  and [error message component](../../../src/app/shared/components/error-message/error-message.component.ts):
  current server-error display and translation behavior. Do not assume server
  errors are automatically attached to individual form controls.
* [English](../../../src/assets/i18n/en.json) and
  [Finnish](../../../src/assets/i18n/fi.json) catalogs, plus
  [translation configuration](../../../transloco.config.ts): user-facing text
  and extraction.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Define the affected inputs, rules, timing, messages, and submission
   behavior. Clarify requiredness, empty and whitespace handling, accepted
   values, defaults, and backend constraints before changing them. Do not
   invent server rules or silently normalize values.
2. Inspect existing form controls, template, API payload, state, and error
   paths before editing. Reuse Angular reactive forms, Material components,
   and existing shared behavior where appropriate. Preserve typing and avoid
   unrelated conversion of existing forms.
3. Use built-in validators where they express the agreed rule; implement a
   focused custom validator only when needed. Define cross-field, optional,
   disabled, and asynchronous behavior deliberately. For async checks,
   account for pending state, stale results, cancellation, and service failure
   without treating a failed request as successful validation.
4. Preserve meaningful submission, loading, reset, focus, and navigation
   behavior. In the existing login form, the template disables submission for
   invalid or loading state, and authentication errors reset the form; inspect
   the actual affected form rather than assuming every form behaves the same.
5. Keep labels and validation feedback accessible and translated. Use
   existing Material and Transloco patterns, include needed text in both
   catalogs, and preserve placeholders. Verify when errors appear and how
   keyboard and assistive-technology users can identify and correct them.
6. Trace backend failures through the interceptor and snackbar before changing
   presentation. The current snackbar may parse an error message into server
   messages for the shared component or display a plain message. Preserve
   explicit failure handling and avoid exposing passwords, tokens, or private
   response data. Coordinate any API error-contract changes with the backend.
7. Inspect translation command effects before running them:
   `yarn extract-translations` can add or remove keys, and
   `yarn check-translations` modifies catalogs and compares them with Git.
   Preserve existing work and review resulting diffs.

## Validation [ᐞ](#table-of-contents)

<a id="validation"></a>

* Follow [write-tests](../write-tests/SKILL.md). Cover relevant valid and
  invalid values, boundary and empty cases, error visibility, submission
  gating, and loading or reset behavior. Test async and cross-field behavior
  where introduced, including failure and stale responses. Exercise the
  rendered form and actual callers when their interaction is the contract.
* Run the smallest relevant Karma tests, TypeScript lint, and translation
  checks inside the Node development container. Inspect command side effects
  first and report unavailable browser or backend checks. Frontend tests do
  not prove backend validation.
* Report checks and unverified behavior separately. Static documentation
  checks do not prove client skill discovery or runtime form behavior.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
