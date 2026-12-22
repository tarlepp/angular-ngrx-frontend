---
name: implement-frontend-authentication
description: Change frontend login, authentication state, route guards, and token handling while preserving backend authorization boundaries.
---

# What is this?

Use this skill when changing frontend login, logout, token handling,
authentication state, role-based UI, or route guards. Follow the
[shared guidance](../shared-guidance.md), including test-first development
for behavior changes. Frontend guards and decoded token data support UI
behavior; the backend remains responsible for authorization.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Authentication map](#authentication-map)
  * [Workflow](#workflow)
  * [Validation](#validation)

## Authentication map [ᐞ](#table-of-contents)

<a id="authentication-map"></a>

Inspect the affected implementation and consumers:

* [Login component](../../../src/app/auth/login/login.component.ts),
  [login route](../../../src/app/auth/login/login.routes.ts), and
  [application routes](../../../src/app/app.routes.ts): form behavior and
  route wiring.
* [Authentication service](../../../src/app/auth/services/authentication.service.ts),
  [JWT options](../../../src/app/auth/factories/jwt-options.factory.ts),
  [configuration service](../../../src/app/shared/services/configuration-service.ts),
  and [bootstrap](../../../src/main.ts): login request, token storage, token
  retrieval, and configured API destinations.
* Authentication [actions](../../../src/app/store/authentication/authentication.actions.ts),
  [reducer](../../../src/app/store/authentication/authentication.reducer.ts),
  [selectors](../../../src/app/store/authentication/authentication.selectors.ts),
  and [effects](../../../src/app/store/authentication/authentication.effects.ts):
  state transitions, profile loading, redirects, and localization updates.
* [Authentication guard](../../../src/app/auth/guards/authentication.guard.ts),
  [anonymous guard](../../../src/app/auth/guards/anonymous.guard.ts),
  [base auth](../../../src/app/auth/guards/base-auth.ts),
  [base role](../../../src/app/auth/guards/base-role.ts), and
  [roles](../../../src/app/auth/enums/role.enum.ts): navigation and role
  decisions. Inspect actual route registration rather than assuming every
  available guard is used.
* [Application initialization](../../../src/app/app.component.ts) and the
  [error interceptor](../../../src/app/shared/interceptors/error.interceptor.ts):
  restored sessions, expiration checks, and backend error handling.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Establish the affected login, session, role, route, and API contract.
   Ask before changing token storage or lifetime, redirects, accepted
   credentials, role policy, or public versus protected access.
2. Trace the full flow before editing: the login form dispatches an action;
   the service posts credentials and stores the returned token; successful
   authentication updates state, localization, and profile loading. Logout
   clears the service token and resets authentication state through the
   existing action and effect. Preserve error and loading behavior as well as
   successful navigation.
3. Distinguish frontend checks from backend authority. The service checks token
   expiration and decodes claims for frontend state; this is not server-side
   signature verification or authorization. Role selectors use roles from
   user data, and guards control navigation, not API access. Never rely on
   hidden UI or a guard to protect an endpoint.
4. Review the authentication and anonymous guards, role selectors, and route
   metadata together. Cover authenticated, anonymous, missing-role, and
   allowed-role outcomes, including configured redirects or boolean denials.
   Preserve existing guard behavior unless a change is agreed.
5. Trace token destinations and failures through the JWT options and
   interceptors. The JWT options use the configured API host and exclude the
   token URL; the error interceptor handles backend 401 responses separately
   from the token endpoint. Avoid widening token destinations or suppressing
   failures to make a route or test work.
6. Account for startup and expiration: the application restores user data
   from the stored token and periodically checks authentication state. Check
   reload, expiration, logout, profile failure, and subsequent navigation
   where affected. Do not assume changing a profile or role immediately
   updates claims in an existing token.
7. Treat passwords, tokens, and user data as sensitive. Do not put real
   credentials or tokens in fixtures, logs, screenshots, or documentation.
   Use isolated synthetic test data and avoid exposing sensitive authentication
   details in errors. Keep backend contract changes explicit rather than
   inventing server endpoints or authorization guarantees.

## Validation [ᐞ](#table-of-contents)

<a id="validation"></a>

* Follow [write-tests](../write-tests/SKILL.md). Start with the affected
  service, guard, effect, selector, interceptor, or route boundary; the existing
  [reducer tests](../../../src/app/store/authentication/authentication.reducer.spec.ts)
  cover only part of the flow. Test meaningful success and failure cases with
  isolated HTTP and storage fixtures, including token destination and redirect
  behavior where relevant.
* Run the smallest relevant tests and TypeScript lint in the Node development
  container. When integration with a backend is required, use an authorized
  test environment and report unavailable paths instead of inferring server
  authorization from frontend tests.
* For this skill's Markdown, run `yarn lint:md` and explicitly lint this new
  file with `npx markdownlint-cli2 .github/skills/implement-frontend-authentication/SKILL.md`;
  the repository lint command only includes tracked Markdown files.
* Report validation and unverified runtime behavior. Static documentation
  checks do not prove that a client discovers or loads the skill.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
