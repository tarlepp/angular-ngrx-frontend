---
name: update-application-configuration
description: Change frontend runtime settings and build environments while preserving bootstrap, deployment, and API behavior.
---

# What is this?

Use this skill when changing frontend runtime configuration, build-time
environment selection, or related bootstrap and deployment wiring. Follow the
[shared guidance](../shared-guidance.md), including test-first development
for behavior changes. Dependency and Docker image updates are separate tasks.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Configuration map](#configuration-map)
  * [Workflow](#workflow)
  * [Validation](#validation)

## Configuration map [ᐞ](#table-of-contents)

<a id="configuration-map"></a>

Trace settings from their source through loading to their consumers:

* [Angular build configuration](../../../angular.json), the
  [default](../../../src/environments/environment.ts),
  [local-production](../../../src/environments/environment.local-prod.ts),
  and [production](../../../src/environments/environment.prod.ts)
  environments: file replacement, `name`, and `production` selection.
* [ConfigurationService](../../../src/app/shared/services/configuration-service.ts),
  its [interface](../../../src/app/shared/interfaces/application-configuration-interface.ts),
  [bootstrap](../../../src/main.ts), and the
  [development](../../../src/assets/config/config.dev.json) and
  [production](../../../src/assets/config/config.prod.json) JSON assets:
  configuration loading and available settings.
* The [JWT options factory](../../../src/app/auth/factories/jwt-options.factory.ts),
  [authentication service](../../../src/app/auth/services/authentication.service.ts),
  [error](../../../src/app/shared/interceptors/error.interceptor.ts),
  [language](../../../src/app/shared/interceptors/accept-language.interceptor.ts),
  and [backend-version](../../../src/app/shared/interceptors/backend-version.interceptor.ts)
  interceptors: URL consumers and request behavior.
* [Dockerfile](../../../Dockerfile), [Compose](../../../compose.yaml), and
  [Nginx configuration](../../../docker/nginx.conf): built assets, development
  mounts, and production serving. Inspect deployment-specific configuration
  separately; do not assume a host path is present inside a container.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Define the setting's type, requiredness, defaults, environments,
   consumers, and failure behavior. Ask before changing unspecified defaults,
   URLs, authentication boundaries, deployment behavior, or fallback policy.
   Distinguish missing, empty, malformed, and valid values.
2. Keep build-time environment selection distinct from the JSON asset loaded
   at startup. The default development environment uses name `dev` and
   `production: false`; `localProduction` also uses `dev` but sets
   `production: true`, while production uses `prod` and `production: true`.
   Check actual `angular.json` replacements rather than inferring the asset
   from the command name.
3. Preserve bootstrap ordering unless a change is agreed:
   `ConfigurationService.init()` resolves before Angular bootstraps.
   Non-production first tries `config.<name>.local.json` and falls back to
   `config.<name>.json` on load or parse failure; production loads only the
   non-local file. Initialization errors are logged and prevent bootstrap.
   Do not assume a local override is used by `localProduction`.
4. The current loader parses JSON but does not check `response.ok` or validate
   fields at runtime; its TypeScript interface alone does not enforce the
   shape of fetched data. When changing this contract, explicitly decide and
   test HTTP, malformed JSON, missing field, invalid type, and fallback
   behavior. Do not silently replace required values or claim that a
   successful JSON parse proves configuration validity.
5. Update the interface, appropriate tracked defaults, consumers, and
   deployment instructions together when a setting changes. Inspect existing
   local overrides before editing or running commands that could overwrite
   them; a `.local.json` filename is not itself a guarantee that Git ignores
   it. Keep private values out of the repository and command output.
6. Runtime JSON assets are delivered to browsers: never put credentials or
   other secrets in them or in compiled environment files. Trace changes to
   `apiUrl` and `tokenUrl` through authentication, JWT allowed domains and
   excluded routes, interceptors, and API calls. Do not broaden where tokens
   are sent or weaken error handling to make a configuration work.
7. Check the actual deployment path and cache behavior when changing asset
   names or delivery. The production image copies built browser assets into
   Nginx; document any operator-supplied runtime asset and deployment steps.
   Do not restart services, alter production configuration, or overwrite
   local files without approval.

## Validation [ᐞ](#table-of-contents)

<a id="validation"></a>

* Use [write-tests](../write-tests/SKILL.md) for behavior changes. Exercise the
  real loader and affected consumers with isolated fetch responses, including
  selected environment, local override, fallback, malformed data, and
  bootstrap failure as applicable. Verify authentication and HTTP routing
  behavior when URLs change; do not test only an unused configuration object.
* Run the smallest relevant TypeScript lint, tests, and build inside the Node
  development container. JSON syntax checks alone do not prove the shape,
  fallback, served asset, or consumer behavior. For Compose changes, validate
  affected files with `docker compose config --quiet` on the host without
  recreating services or printing resolved secrets.
* For this skill's Markdown, run `yarn lint:md` and explicitly lint this new
  file with `npx markdownlint-cli2 .github/skills/update-application-configuration/SKILL.md`;
  the repository lint command only includes tracked Markdown files.
* Report checks, deployment actions, and unverified behavior separately.
  Static documentation checks do not prove client skill discovery.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
