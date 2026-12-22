---
name: integrate-frontend-api
description: Add or change frontend HTTP services and typed API contracts while preserving backend, interceptor, and state behavior.
---

# What is this?

Use this skill when adding or changing frontend API requests, response models,
or HTTP integration. Follow the [shared guidance](../shared-guidance.md),
including test-first development for behavior changes. The backend contract
must be established separately; frontend types do not define server behavior.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Integration map](#integration-map)
  * [Workflow](#workflow)
  * [Validation](#validation)

## Integration map [ᐞ](#table-of-contents)

<a id="integration-map"></a>

Inspect the affected endpoint and its actual frontend consumers:

* [Runtime configuration](../../../src/app/shared/services/configuration-service.ts),
  its [interface](../../../src/app/shared/interfaces/application-configuration-interface.ts),
  and [bootstrap](../../../src/main.ts): configured API URLs and startup.
* [Authentication service](../../../src/app/auth/services/authentication.service.ts),
  [profile interface](../../../src/app/auth/interfaces/user-profile.interface.ts),
  and [version service](../../../src/app/shared/services/version.service.ts):
  existing HTTP calls and response consumers.
* [Interceptor registration](../../../src/app/shared/interceptors/index.ts),
  [error handling](../../../src/app/shared/interceptors/error.interceptor.ts),
  [language](../../../src/app/shared/interceptors/accept-language.interceptor.ts),
  [version header](../../../src/app/shared/interceptors/backend-version.interceptor.ts),
  and [JWT options](../../../src/app/auth/factories/jwt-options.factory.ts):
  cross-cutting request and response behavior.
* [Cache interceptor](../../../src/app/shared/interceptors/http-cache.interceptor.ts)
  and [cache service](../../../src/app/shared/services/http-cache.service.ts):
  opt-in caching, keys, expiry, and invalidation.
* [Version effects](../../../src/app/store/version/version.effects.ts) and
  [authentication effects](../../../src/app/store/authentication/authentication.effects.ts):
  examples of HTTP results entering shared state and user-facing flows.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Establish the endpoint, method, URL, query and body shape, authentication,
   response status and fields, headers, and error contract from authoritative
   evidence. Distinguish omitted values from `null`, empty values, `false`, and
   zero where relevant. Ask before inventing an endpoint, fallback, or
   compatibility policy.
2. Trace the existing service, interface, effect, selector, and component
   callers before editing. Reuse shared services and typed APIs where
   appropriate; keep side effects in services or effects and state reads in
   selectors. Do not copy backend DTO or serialization internals into the
   frontend merely because an endpoint changed.
3. Keep request and response types aligned with the actual wire contract.
   `HttpClient` generics and TypeScript assertions do not validate received
   JSON at runtime. If the task requires runtime validation or transformation,
   define malformed-input behavior explicitly and use the smallest suitable
   existing mechanism; do not silently substitute success-shaped data.
4. Inspect the complete interceptor chain and URL configuration before
   changing requests. JWT options restrict token destinations and exclude the
   token URL; language and error interceptors have their own URL checks.
   Preserve token boundaries and error propagation. The error interceptor
   treats a backend 401 differently from a token-endpoint failure; verify the
   actual request path and error handling rather than assuming every response
   has the same envelope.
5. Treat caching and response headers as contracts. Caching is opt-in; its
   interceptor keys entries by request URL, can return before later
   interceptors on a hit, and invalidates for opted-in non-GET requests. Check
   query, identity, locale, expiry, and invalidation requirements before using
   it. The version interceptor observes `X-API-VERSION` on relevant responses;
   verify browser-visible headers without broadening server CORS policy.
6. Preserve request ordering, cancellation, loading, failure, and retry
   semantics where affected. Choose RxJS operators deliberately for repeated
   requests. Avoid duplicate error notifications or swallowed errors; update
   relevant NgRx actions, reducers, selectors, and effects together when
   shared state changes.
7. Keep credentials, tokens, private data, and production responses out of
   logs, fixtures, and reports. Coordinate contract or authorization changes
   with the backend owner. Update relevant frontend documentation and both
   translation catalogs when user-facing text changes.

## Validation [ᐞ](#table-of-contents)

<a id="validation"></a>

* Follow [write-tests](../write-tests/SKILL.md). Use Angular HTTP test
  utilities and isolated fixtures at the relevant service or caller boundary.
  Assert method, URL, parameters, body, response shape, and error behavior;
  cover headers, cache hits and invalidation, authentication, and concurrent
  requests when affected. A mocked service alone does not verify interceptor
  wiring or backend compatibility.
* Run the smallest relevant Karma tests and TypeScript lint inside the Node
  development container. Use an authorized test backend for integration
  verification when needed, and report unavailable backend or browser checks.
  Do not treat frontend unit tests as proof of the server contract.
* For this skill's Markdown, run `yarn lint:md` and explicitly lint the new
  file with `npx markdownlint-cli2 .github/skills/integrate-frontend-api/SKILL.md`;
  the repository lint command only includes tracked Markdown files.
* Report checks and unverified behavior separately. Static documentation
  checks do not prove client skill discovery or runtime API compatibility.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
