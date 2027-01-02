# What is this?

> **Project**: Angular NgRx Frontend Template
> **Author**: Tarmo Leppänen
> **License**: MIT
> **Last Updated**: June 2026

This `CLAUDE.md` file is the long-form AI and contributor context guide for
this repository. It explains architecture, workflow, and project conventions so
changes stay aligned with existing Angular, NgRx, and CI expectations.

Read and follow [`AGENTS.md`](AGENTS.md) for repository-wide AI operating
rules. Use this document for deeper project context.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [AI documentation map](#ai-documentation-map)
  * [Key characteristics](#key-characteristics)
  * [Version sources of truth](#version-sources-of-truth)
  * [Project structure](#project-structure)
  * [Technology stack](#technology-stack)
  * [Architecture patterns](#architecture-patterns)
  * [Development workflow](#development-workflow)
    * [Multi-platform Docker image workflow](#multi-platform-docker-image-workflow)
  * [Common tasks](#common-tasks)
  * [CI and validation](#ci-and-validation)
  * [Configuration](#configuration)
  * [Key conventions](#key-conventions)
    * [Documentation formatting conventions](#documentation-formatting-conventions)
  * [Backend integration](#backend-integration)
  * [Testing strategy](#testing-strategy)
  * [Common issues and notes](#common-issues-and-notes)
  * [Practical guidance for AI assistants](#practical-guidance-for-ai-assistants)

## AI documentation map [ᐞ](#table-of-contents)

<a id="ai-documentation-map"></a>

Use the repository AI guidance in this order:

1. `AGENTS.md` - authoritative repository-wide AI operating rules
2. `.github/copilot-instructions.md` - Copilot entry point to those rules
3. `doc/AI_AGENTS_AND_SKILLS.md` - contributor overview of agent roles and
   task-specific skills
4. `doc/AI_AGENT_CLIENT_SETUP.md` - client setup and agent/skill discovery
5. `CLAUDE.md` - project context, architecture, and workflow notes
6. `doc/AI_RULES.md` - AI policy maintenance and CI strategy guidance
7. `.github/skills/README.md` - task-specific skill index
8. `doc/FEATURE_AGENTS.md` - feature-agent roles, handoffs, and compatibility
9. `.github/pull_request_template.md` - human review checklist for pull requests

If one of these documents drifts from the implementation, prefer the actual
repository code, scripts, and CI configuration as the source of truth.

## Key characteristics [ᐞ](#table-of-contents)

<a id="key-characteristics"></a>

* **Framework**: Angular with standalone components
* **State management**: NgRx
* **Language**: TypeScript with strict compiler settings
* **UI**: Angular Material with SCSS styling
* **Layout**: `@ngbracket/ngx-layout`
* **i18n**: Transloco via `@jsverse/transloco`
* **Authentication**: JWT-based authentication with `@auth0/angular-jwt`
* **Testing**: Vitest for unit tests, Playwright for browser tests
* **Package manager**: Yarn via Corepack
* **Container runtime**: pinned Node versions in Docker and CI

## Version sources of truth [ᐞ](#table-of-contents)

<a id="version-sources-of-truth"></a>

To avoid documentation drift, this file intentionally avoids mirroring most
exact dependency and tooling versions.

For current versions, use these files as the source of truth:

* `package.json` for Angular, NgRx, TypeScript, Yarn package manager, and most
  frontend dependencies
* `Dockerfile` for container Node.js versions
* `.github/actions/setup-yarn/action.yml` for the CI Node.js version and Yarn
  installation behavior
* `angular.json` for Angular workspace targets and build/test/lint setup

If a version matters for implementation, read it from those files instead of
copying it into long-form documentation.

## Project structure [ᐞ](#table-of-contents)

<a id="project-structure"></a>

```text
angular-ngrx-frontend/
├── src/
│   ├── app/
│   │   ├── app.component.ts
│   │   ├── app.routes.ts
│   │   ├── auth/
│   │   ├── landing/
│   │   ├── profile/
│   │   ├── shared/
│   │   └── store/
│   ├── assets/
│   │   ├── config/
│   │   ├── i18n/
│   │   └── version.json
│   ├── environments/
│   └── styles/
├── .github/
│   ├── actions/
│   └── workflows/
├── .devcontainer/
├── docker/
├── doc/
├── e2e/
└── scripts/
```

## Technology stack [ᐞ](#table-of-contents)

<a id="technology-stack"></a>

### Core dependencies [ᐞ](#table-of-contents)

<a id="core-dependencies"></a>

* Angular
* Angular Material
* NgRx
  * `@ngrx/store`
  * `@ngrx/effects`
  * `@ngrx/entity`
  * `@ngrx/operators`
  * `@ngrx/router-store`
  * `@ngrx/store-devtools`
* RxJS
* `@jsverse/transloco`
* `@jsverse/transloco-keys-manager`
* `@ngbracket/ngx-layout`
* `@auth0/angular-jwt`
* Luxon and `luxon-angular`
* `ngx-webstorage`
* `ngrx-store-localstorage`

### Development tooling [ᐞ](#table-of-contents)

<a id="development-tooling"></a>

* TypeScript
* ESLint
* `@angular-eslint`
* `@ngrx/eslint-plugin`
* `@typescript-eslint`
* Stylelint
* Angular CLI
* Vitest
* Playwright
* Docker + Docker Compose
* Dev Container support via `.devcontainer/devcontainer.json`

## Architecture patterns [ᐞ](#table-of-contents)

<a id="architecture-patterns"></a>

### 1. Angular application structure [ᐞ](#table-of-contents)

<a id="1-angular-application-structure"></a>

* Use standalone components; do not introduce NgModules.
* Keep code within the existing feature-based structure under `src/app/`.
* Prefer existing shared building blocks under `src/app/shared/` before adding
  new abstractions.
* Keep presentation components focused on inputs, outputs, and view state.
* Move business logic into services, facades, or NgRx effects when appropriate.

### 2. NgRx state management [ᐞ](#table-of-contents)

<a id="2-ngrx-state-management"></a>

The root application state currently contains:

```typescript
interface AppState {
  router: RouterReducerState<BaseRouterStoreState>;
  authentication: AuthenticationState;
  error: ErrorState;
  layout: LayoutState;
  version: VersionState;
}
```

Key files:

* `src/app/store/app.state.ts`
* `src/app/store/app.reducers.ts`
* `src/app/store/app.effects.ts`
* `src/app/store/store.states.ts`
* `src/app/store/store.reducers.ts`
* `src/app/store/store.selectors.ts`
* `src/app/store/*/`

Best practices:

* Use selectors for store reads instead of reaching into state shape directly.
* Keep side effects in effects or services.
* When shared state changes, review actions, reducers, selectors, and effects
  together.
* Prefer extending an existing feature slice before creating a parallel store
  pattern or second state container.

### 3. Authentication flow [ᐞ](#table-of-contents)

<a id="3-authentication-flow"></a>

Authentication is JWT-based and includes:

* token handling via `@auth0/angular-jwt`
* route guards under `src/app/auth/guards/`
* auth routes under `src/app/auth/auth.routes.ts`
* authentication services under `src/app/auth/services/`
* NgRx authentication state under `src/app/store/authentication/`

### 4. Routing [ᐞ](#table-of-contents)

<a id="4-routing"></a>

The application uses standalone Angular routing and lazy route loading.
Feature routes live next to their features, for example:

* `src/app/app.routes.ts`
* `src/app/auth/auth.routes.ts`
* `src/app/auth/login/login.routes.ts`

### 5. HTTP interceptors [ᐞ](#table-of-contents)

<a id="5-http-interceptors"></a>

Cross-cutting HTTP behavior lives under `src/app/shared/interceptors/`, such as:

* accept-language handling
* backend version checks
* error handling
* HTTP caching

### 6. Internationalization [ᐞ](#table-of-contents)

<a id="6-internationalization"></a>

The project uses Transloco with translation files in `src/assets/i18n/`.
Current configured languages in `transloco.config.ts` are:

* `fi`
* `en`

Rules of thumb:

* new user-facing text should be translated
* keep `en.json` and `fi.json` in sync
* use the repository translation commands instead of editing drift manually

### 7. Theming and layout state [ᐞ](#table-of-contents)

<a id="7-theming-and-layout-state"></a>

The layout store tracks UI-related state such as:

* theme
* language and locale
* timezone
* viewport and device information
* responsive flags such as desktop, tablet, and mobile
* anchor scroll target

## Development workflow [ᐞ](#table-of-contents)

<a id="development-workflow"></a>

### Docker-first workflow [ᐞ](#table-of-contents)

<a id="docker-first-workflow"></a>

The primary local development workflow uses Docker Compose. Make is the
mandatory public entry point for project commands from either the host or the
development container:

```bash
make start
make start-immutable
make start-build
make start-production
make bash
make stop
```

Notes:

* `make start` starts the development container and Angular dev server, but
  does not rebuild an existing image; see
  [Building containers](README.md#building-containers) for the changes that
  need `make start-build`
* `make start-immutable` enforces immutable dependency installation on startup
* `make start-production` uses the local production Angular configuration
* `make bash` opens a shell inside the `node` container
* local Make targets route project work through the running `node` container
* if it is stopped, run `make start`; never fall back to host-installed Yarn,
  Angular CLI, or other project tooling
* use the same Make targets from a Dev Container or IDE terminal
* direct script and package-manager invocations remain private implementation
  details used by Make, lifecycle hooks, shims, or third-party setup
* CI may use the guarded `EXECUTION_ENV=ci` mode with `GITHUB_ACTIONS=true`,
  while image build targets may use `EXECUTION_ENV=image` with
  `APP_IMAGE_BUILD=1`; these internal modes must not be used to bypass local
  routing

### Multi-platform Docker image workflow [ᐞ](#table-of-contents)

<a id="multi-platform-docker-image-workflow"></a>

The `scripts/docker-images.sh` helper and its Makefile targets manage
multi-platform base-image checks and Buildx builds. Run these commands from the
repository root on the Docker host, outside the development container:

```bash
make docker-image-digest IMAGE=node:26.10.0-trixie
make docker-image-verify-pins
make docker-image-updates
make docker-build-platform PLATFORM=linux/arm64
make docker-build-multi-platform PLATFORMS=linux/amd64,linux/arm64 TAG=ghcr.io/OWNER/angular-ngrx-frontend:latest
```

When changing Dockerfile base images, verify that the reference resolves to a
multi-platform index and use the index digest rather than a platform-specific
manifest digest. Multi-platform publishing is a manual helper workflow; it
does not change the existing CI image build. See
[`doc/DOCKER_MULTI_PLATFORM.md`](doc/DOCKER_MULTI_PLATFORM.md) for complete
requirements and commands.

### Dev Container workflow [ᐞ](#table-of-contents)

<a id="dev-container-workflow"></a>

The repository also supports Dev Containers through `.devcontainer/`.
Current configuration includes:

* forwarded port `4200`
* VS Code tasks for starting dev and local production modes
* the `node` service as the workspace container
* mounted host SSH and Git config for developer workflows

### Local project command routing [ᐞ](#table-of-contents)

<a id="local-project-command-routing"></a>

Project commands still go through Make even when using a Dev Container. If the
development container is stopped, start it with `make start`; do not run
project tooling directly on the host as a fallback.

```bash
make install
make start
make start-production
```

### AI change reporting and commit policy [ᐞ](#table-of-contents)

<a id="ai-change-reporting-and-commit-policy"></a>

See the [Git and reporting rules](AGENTS.md#git-and-reporting-rules) for
existing-checkout and branch preparation, separate confirmation before each
state-changing Git or GitHub operation, change summaries, and title
suggestions. An implementation request or combined publication request does
not replace those individual confirmations.

### AI clarification and assumptions policy [ᐞ](#table-of-contents)

<a id="ai-clarification-and-assumptions-policy"></a>

See the [clarification and assumptions rules](AGENTS.md#clarification-and-assumptions-rules)
before implementing unclear requirements.

### AI documentation update policy [ᐞ](#table-of-contents)

<a id="ai-documentation-update-policy"></a>

See the [documentation maintenance rules](AGENTS.md#documentation-maintenance-rules)
when changes affect documented behavior or repository AI policies.

## Common tasks [ᐞ](#table-of-contents)

<a id="common-tasks"></a>

```bash
# Linting
make lint-ts
make lint-scss
make lint-md
make lint
make lint-workflows

# Auto-fixing
make fix-ts
make fix-scss
make fix-md
make fix

# Testing
make test
make test-headless
make e2e

# Building
make build
make build-prod

# Translations
make extract-translations
make check-translations
make check-translation-drift
make i18n-extract
make i18n-find
```

## CI and validation [ᐞ](#table-of-contents)

<a id="ci-and-validation"></a>

### Current CI workflow [ᐞ](#table-of-contents)

<a id="current-ci-workflow"></a>

The main workflow in `.github/workflows/main.yml` runs frontend linting,
documentation and script checks, workflow and helper validation, headless unit
and Playwright browser tests, translation checks, Docker base-image checks,
and a gated image build with Trivy scanning. Its final job summarizes actual
results and appends the report-only change classification. See
[GitHub Actions workflows](doc/GITHUB_WORKFLOWS.md)
for triggers and job dependencies, and [Required checks](doc/REQUIRED_CHECKS.md)
for the observed `master` branch-protection contexts.

The separate dependency review workflow checks pull requests for newly
introduced vulnerabilities in dependencies classified as runtime by GitHub.
It fails the check at low severity or higher. GitHub may classify some
development dependencies as runtime; review its reported scope and findings.
Making the check mandatory for merging requires branch protection configuration.

The `auto-rebase.yml` workflow automatically attempts to rebase eligible
same-repository pull requests. It does not approve or merge PRs; see the
[script guide](scripts/README.md#automatic-pull-request-rebasing) for its
snapshot, branch-safety, and GitHub App requirements.

The reusable Yarn setup action pins a Node.js version. CI uses the guarded
`EXECUTION_ENV=ci` Make mode to preserve the GitHub-hosted runner environment;
the image build has its own guarded `EXECUTION_ENV=image` mode.
The workflow runs on pushes to `master`, pull requests to any branch, including
stacked pull requests, and merge-group check requests. The live GitHub
branch-protection settings, not the workflow summary or classifier, determine
which contexts are required for merging.

The summary job fetches full history for the pull request's immutable base/head
comparison; pushes recommend full CI. The classifier does not select or skip
hosted checks. See the [workflow guide](doc/GITHUB_WORKFLOWS.md#report-only-ci-classification)
for details.

### Preferred validation commands for AI-assisted changes [ᐞ](#table-of-contents)

<a id="preferred-validation-commands-for-ai-assisted-changes"></a>

Use the [validation rules](AGENTS.md#validation-rules) to select checks from
the complete task diff. This is a menu, not a required sequence; unrelated
application checks are not needed for documentation-only changes:

```bash
make lint-ts
make lint-scss
make lint-md
make test
make extract-translations
make check-translations
```

From the host, Make routes local work to the running `node` container; inside
the container or a Dev Container, use the same targets. Do not substitute
native-host package-manager or interpreter commands when the container is
unavailable.

Report exact commands, observed results, and skipped or blocked checks.
For AI guidance, distinguish
[static, manual, and live-client evidence](doc/AI_RULES.md#validation-evidence).

## Configuration [ᐞ](#table-of-contents)

<a id="configuration"></a>

### Angular build targets [ᐞ](#table-of-contents)

<a id="angular-build-targets"></a>

The Angular workspace currently defines:

* default build target
* `production` build configuration
* `localProduction` build configuration
* Vitest unit test target
* ESLint lint target

### TypeScript configuration [ᐞ](#table-of-contents)

<a id="typescript-configuration"></a>

Strict TypeScript settings are enabled, including:

```json
{
  "strict": true,
  "strictTemplates": true,
  "strictInjectionParameters": true,
  "strictInputAccessModifiers": true
}
```

### Runtime configuration [ᐞ](#table-of-contents)

<a id="runtime-configuration"></a>

Runtime and environment-related files include:

* `src/environments/environment.ts`
* `src/environments/environment.local-prod.ts`
* `src/environments/environment.prod.ts`
* `src/assets/config/config.dev.json`
* `src/assets/config/config.prod.json`

## Key conventions [ᐞ](#table-of-contents)

<a id="key-conventions"></a>

### Naming and organization [ᐞ](#table-of-contents)

<a id="naming-and-organization"></a>

* use feature-based folders under `src/app/`
* keep barrel exports where the repository already uses them
* follow existing file naming such as `*.component.ts`, `*.service.ts`,
  `*.guard.ts`, and `*.state.ts`

### Angular and RxJS style [ᐞ](#table-of-contents)

<a id="angular-and-rxjs-style"></a>

* prefer reactive patterns over imperative component logic
* keep side effects out of presentation components
* reuse Angular Material and existing shared components first
* preserve current import ordering and linting conventions

### State management style [ᐞ](#table-of-contents)

<a id="state-management-style"></a>

* preserve immutability in reducers
* use selectors for memoized state access
* keep effects focused on side effects
* update related store layers together when shared behavior changes

### Styling and UI [ᐞ](#table-of-contents)

<a id="styling-and-ui"></a>

* use SCSS and existing repository conventions
* prefer Angular Material before new UI libraries
* avoid hardcoded user-facing text when it should be translated

### Documentation formatting conventions [ᐞ](#table-of-contents)

<a id="documentation-formatting-conventions"></a>

Repository markdown files should follow the shared structure used in this
project so navigation and maintenance stay consistent.

* use `# What is this?` as the standard documentation title unless the file has
  a justified exception
* include a `## Table of Contents` section that matches current headings
* include section backlinks (`[ᐞ](#table-of-contents)`) and anchor tags
  (`<a id="..."></a>`) for heading navigation
* use asterisk (`*`) list markers for unordered lists
* include the standard footer back links for documentation pages where
  applicable
* keep markdown files within the same directory aligned to one shared structure
  (heading style, TOC depth, backlink/anchor usage, list markers, and footer
  link pattern)
* run `make lint-md` after documentation edits

## Backend integration [ᐞ](#table-of-contents)

<a id="backend-integration"></a>

The default local backend assumption remains:

* frontend at `https://localhost:4200`
* backend at `https://localhost:8000`

The frontend expects a backend that provides compatible REST endpoints,
authentication, and version-related behavior.

## Testing strategy [ᐞ](#table-of-contents)

<a id="testing-strategy"></a>

### Unit tests [ᐞ](#table-of-contents)

<a id="unit-tests"></a>

* test runner and framework: Vitest
* environment: Node.js with jsdom, no browser needed
* test files: `*.spec.ts` in a `__tests__` folder next to the tested file

For a single run, use `make test-headless`; `make test` also watches for changes.
Add `SPEC=<path or glob>` to run only matching spec files.

### E2E tests [ᐞ](#table-of-contents)

<a id="e2e-tests"></a>

Playwright configuration lives in `playwright.config.ts`, with tests in `e2e/`.
Run `make e2e-install-deps` to install system libraries with elevated privileges,
then `make e2e-install` to download Chromium and `make e2e` to run the tests.
The isolated server uses port `4300`; the tests mock backend responses with the
helpers in `e2e/backend.ts` rather than testing a live backend. The existing CI
unit-test job also runs these browser tests.

## Common issues and notes [ᐞ](#table-of-contents)

<a id="common-issues-and-notes"></a>

### SSL certificates [ᐞ](#table-of-contents)

<a id="ssl-certificates"></a>

`make start` creates a certificate authority (CA) and a `localhost` certificate
for each computer in the git-ignored `docker/ssl/local/` directory, and renews
the certificate when needed. `make trust-ssl-cert` on the host makes browsers
trust the CA; see [`docker/ssl/README.md`](docker/ssl/README.md). Never commit
private keys.

### Package manager expectations [ᐞ](#table-of-contents)

<a id="package-manager-expectations"></a>

The repository pins its package manager via the `packageManager` field in
`package.json`. Use Make targets for package-manager operations so the pinned
toolchain runs in its intended environment. The development image does not
include npm or `npx`; add command-line tools to `devDependencies` and run them
through package scripts and Make targets.

### Documentation drift [ᐞ](#table-of-contents)

<a id="documentation-drift"></a>

This file is long-form context, not the only rules source. Keep it aligned with:

* `AGENTS.md`
* `.github/copilot-instructions.md`
* `doc/AI_RULES.md`
* `.github/pull_request_template.md`
* actual repository scripts and CI workflows

## Practical guidance for AI assistants [ᐞ](#table-of-contents)

<a id="practical-guidance-for-ai-assistants"></a>

Follow [`AGENTS.md`](AGENTS.md) when making changes, and use the architecture
and workflow sections above for project-specific context.

---

*This document is maintained for AI assistants and contributors who need a
high-level map of the project's architecture, workflow, and repository
conventions.*

[Back to resources index](doc/README.md) - [Back to main README.md](README.md)
