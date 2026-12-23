---
name: maintain-frontend-diagnostics
description: Change frontend error reporting and diagnostic output while preserving error behavior and protecting sensitive data.
---

# What is this?

Use this skill when changing frontend error reporting, diagnostic output, or
logging behavior. Follow the [shared guidance](../shared-guidance.md), including
test-first development for behavior changes. This guidance does not authorize
collecting new data, adding a telemetry service, or changing retention or
access policies. It does not replace a client-required debugging workflow.

The backend's request and login audit logs are separate systems; do not assume
the frontend provides equivalent audit records or copy server-side request
capture into the browser.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Diagnostic paths](#diagnostic-paths)
  * [Workflow](#workflow)
  * [Validation](#validation)

## Diagnostic paths [ᐞ](#table-of-contents)

<a id="diagnostic-paths"></a>

Trace the affected data from source to each actual output or consumer:

* [Bootstrap](../../../src/main.ts) reports initialization failures to the
  console and configures router tracing and NgRx DevTools. Inspect the active
  environment and configuration rather than assuming diagnostic output is
  absent in production.
* [Configuration loading](../../../src/app/shared/services/configuration-service.ts)
  warns when the non-production local configuration load fails and attempts
  the default file. It has a separate bootstrap failure path.
* The [error interceptor](../../../src/app/shared/interceptors/error.interceptor.ts),
  [interceptor registration](../../../src/app/shared/interceptors/index.ts),
  and [error effect](../../../src/app/store/error/error.effects.ts) connect
  HTTP failures to navigation, logout, error propagation, or snackbar display.
* The [snackbar service](../../../src/app/shared/services/snackbar-service.ts)
  and [error component](../../../src/app/shared/components/error-message/error-message.component.ts)
  present server messages; the component's
  [template](../../../src/app/shared/components/error-message/error-message.component.html)
  limits its debug detail to non-production environments.

Console output, browser tools, NgRx state, user-visible messages, and any
external destination are separate surfaces. Inspect the affected paths rather
than assuming a single redaction rule covers them all.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Establish the diagnostic purpose, affected users and environments, source,
   destination, fields, access, and failure behavior. Ask before expanding
   collection or changing destinations, retention, consent, or access. Use
   synthetic data during investigation and testing; do not copy production
   payloads or credentials into logs, fixtures, screenshots, or reports.
2. Inspect actual producers, consumers, configuration, and tests. Determine
   whether data can reach the console, browser tools, state, user interface,
   network, or storage. Avoid assuming that development-only presentation
   hides the underlying data from other surfaces.
3. Minimize captured data. Do not emit credentials, tokens, cookies, private
   configuration, request or response bodies, or personal data merely for
   diagnostics. URLs, query strings, headers, error messages, stack traces,
   and nested objects may contain sensitive values too. Define any necessary
   sanitization at the relevant capture boundary, and verify each output
   independently; do not claim arbitrary data is safe because one field was
   redacted.
4. Preserve error propagation, navigation, logout, loading and user-facing
   messages unless the requested behavior explicitly changes them. The
   interceptor handles backend status `0` and eligible `401` responses
   differently from other errors; check the actual URL and token endpoint.
   Avoid duplicate notifications, silent failures, and success-shaped
   fallbacks. Keep observable error streams usable where required.
5. Keep browser-visible messages appropriate and translated where needed.
   Inspect production and non-production behavior, including the existing
   server-message fallback, without assuming the server always returns one
   error shape. Never weaken authorization or enable broader logging as a
   troubleshooting shortcut.
6. Preserve each diagnostic sink's behavior independently. A change to a
   snackbar or console message does not sanitize NgRx state, browser tools,
   an external sink, or historical data. Document any necessary operator or
   cleanup action separately rather than claiming existing records were fixed.

## Validation [ᐞ](#table-of-contents)

<a id="validation"></a>

Follow [write-tests](../write-tests/SKILL.md). Exercise affected producer and
consumer boundaries with synthetic values, checking relevant success and
failure behavior, status-specific handling, and environment differences.
For capture or sanitization changes, assert that representative synthetic
secrets do not reach each affected output and that intended non-sensitive
information remains useful. Cover malformed inputs and diagnostic failures
without exposing raw data in test output.

Run the smallest relevant Karma tests and TypeScript lint in the Node
development container. Report unavailable browser, backend, or external-sink
checks; passing isolated tests does not prove unrelated sinks or historical
data are safe.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
