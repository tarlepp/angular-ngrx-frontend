# What is this?

[![MIT licensed][badge-mit]][license-url]
![CI][badge-ci]
[![OpenSSF Scorecard][badge-openssf]][openssf-url]

Angular NgRx powered frontend template project for
[Symfony Flex Backend](https://github.com/tarlepp/symfony-flex-backend)
or any other backend that is providing similar API.

This application is meant to be used as a standalone SPA frontend that consumes
REST APIs. The default target backend for local development is
[`symfony-flex-backend`](https://github.com/tarlepp/symfony-flex-backend), but
you can use any backend that provides a compatible API.

## Quick Start [ᐞ](#table-of-contents)

<a id="quick-start"></a>

```bash
git clone https://github.com/tarlepp/angular-ngrx-frontend.git
cd angular-ngrx-frontend
make start
```

Then open `https://localhost:4200` in your browser. For more details, see
[Installation](#installation).

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Requirements](#requirements)
    * [Recommendations](#recommendations)
  * [Installation](#installation)
    * [1. Clone repository](#1-clone-repository)
    * [2. Start containers](#2-start-containers)
  * [Running the application](#running-the-application)
    * [Using application](#using-application)
    * [Getting shell to container](#getting-shell-to-container)
    * [Building containers](#building-containers)
    * [Health check](#health-check)
  * [Dev Containers](#dev-containers)
  * [AI-assisted development](#ai-assisted-development)
  * [Backend?](#backend)
* [Resources](#resources)
  * [External links / resources](#external-links-resources)
  * [Authors](#authors)
  * [License](#license)

## Requirements [ᐞ](#table-of-contents)

<a id="requirements"></a>

* [Docker Engine](https://docs.docker.com/engine/install/)
* [Docker Compose v2](https://docs.docker.com/compose/install/)
  (included with Docker Desktop)

### Recommendations [ᐞ](#table-of-contents)

<a id="recommendations"></a>

* `*nix platform` - most likely you're going to host your application on *nix
  platform - so I would recommend to do development also on that platform.
* `WSL2 on Windows` - if you develop on Windows, use WSL2 to get a Linux-like
  development environment for Docker and tooling.
* `Dev Container capable IDE` - recommended for the quickest setup (e.g. VS Code
  or JetBrains IDEs with Dev Container support).
* `make` - required public entry point for project commands and Docker
  lifecycle helpers.

### Package manager [ᐞ](#table-of-contents)

<a id="package-manager"></a>

This repository is pinned to Yarn 4 via the `packageManager` field in
`package.json` and a checked-in release file under `.yarn/releases/`. Use the
documented Make targets for project commands; Make routes local development
work through the `node` development container, including from a Dev Container
terminal.

## Installation [ᐞ](#table-of-contents)

<a id="installation"></a>

This installation guide expects that you're using Docker Engine.

### 1. Clone repository [ᐞ](#table-of-contents)

<a id="1-clone-repository"></a>

Use your favorite IDE and check out the repository from GitHub, or use the
following command:

```bash
git clone https://github.com/tarlepp/angular-ngrx-frontend.git
```

### 2. Start containers [ᐞ](#table-of-contents)

<a id="2-start-containers"></a>

You can run this project either with Dev Containers (for example in VS Code or
JetBrains IDEs) or with Make commands.

For Dev Containers, open this repository in your IDE and use its Dev Container
workflow to reopen/start the project in a container (see
[Dev Containers](#dev-containers) section for details).

Start the application through the public Make entry point:

```bash
make start            # Standard start with dependency installation
make start-immutable  # Start with immutable dependency installation
```

Both commands create one (1) Docker container where your application is running
on development stage. Use `make start-immutable` when you want to enforce
lockfile-consistent dependency installation.

For next steps (application URL, shell access, rebuilding containers, and a
quick health check), see [Running the application](#running-the-application).

## Running the application [ᐞ](#table-of-contents)

<a id="running-the-application"></a>

These instructions use Make as the project-command entry point for both
host-based and Dev Container-based workflows.

### Using application [ᐞ](#table-of-contents)

<a id="using-application"></a>

By default `make start` starts the Angular development server inside the Docker
container and exposes the following port on `localhost` on your host machine
(note that the application is using HTTPS):

* angular-ngrx-frontend - [https://localhost:4200](https://localhost:4200)
  (Angular Live Development Server)

And this application is usable in your browser at `https://localhost:4200`.
When you open that site for the first time, you will see a "Your connection is
not private" warning. Run `make trust-ssl-cert` once on your computer and restart
your browser to resolve that - see [this](./docker/ssl/README.md) for details.
If you use a virtual machine and your browser is outside of it, see
[these steps](./docker/ssl/README.md#browser-on-another-computer).

Note that this frontend application assumes that your backend is running on
`https://localhost:8000` address. Also note that _"default"_
[backend](https://github.com/tarlepp/symfony-flex-backend)
is running on that address by default.

### Getting shell to container [ᐞ](#table-of-contents)

<a id="getting-shell-to-container"></a>

After you've started the container (`make start` or via Dev Containers), you
can list all running containers with `docker ps`.

To get shell access inside the container, run the following command:

```bash
make bash
```

If you are using Dev Containers, you can also use the IDE terminal that is
already attached to the `node` container.

### Building containers [ᐞ](#table-of-contents)

<a id="building-containers"></a>

`make start` reuses the development image you already have. Rebuild it with
`make start-build` after you edit, pull, or switch to a branch with changes in:

* `Dockerfile`
* `docker/bash/` or `docker/fish/`
* `requirements-python-lint.txt` or `requirements-python-typecheck.txt`

Other changes do not need a rebuild:

* `package.json` or `yarn.lock`: restart with `make start`, which installs the
  dependencies
* application code, scripts, `Makefile`, or documentation: these are used
  directly from your checkout

Stop the running application first, then rebuild and start the development
container with:

```bash
make start-build
```

If you are unsure, or the container does not start correctly, run
`make start-build`. Docker reuses the build steps that have not changed.

If you want to start the application locally with the production-like Angular
configuration, use:

```bash
make start-production
```

If you use Dev Containers, use your IDE's Dev Container rebuild action (for
example, "Rebuild Container" / "Rebuild and Reopen in Container").

### Health check [ᐞ](#table-of-contents)

<a id="health-check"></a>

To verify your setup is working correctly, you can check:

```bash
# Check container status
docker compose ps

# Test HTTPS endpoint (ignore SSL warning)
curl -k -I https://localhost:4200
```

## Dev Containers [ᐞ](#table-of-contents)

<a id="dev-containers"></a>

This project also supports opening the repository directly in a Dev Container
for IDE workflows.

* VS Code: use `Dev Containers: Reopen in Container`.
* JetBrains IDEs: open the project using Dev Container support if available in
  your IDE version.

When using a Dev Container, use Make to start the Angular development server
and use the IDE forwarded port for `https://localhost:4200`.

Quick start inside the Dev Container:

```bash
make start
```

To install dependencies with lockfile validation:

```bash
make install-immutable
```

In VS Code, you can run the same command via `Tasks: Run Task` using
`Dev Container: Start Angular (dev)`.

For local production mode inside the Dev Container, use:

```bash
make start-production
```

Task definitions are maintained in `.devcontainer/devcontainer.json`.

Those task definitions are VS Code-specific (`customizations.vscode.tasks`).
In JetBrains IDEs, run `make start` / `make start-production` from the
integrated terminal.

This support is additive; the existing `make start`, `make start-build`, and
`make bash` workflow remains unchanged.

See [Dev Containers](doc/DEV_CONTAINERS.md) for detailed steps.

## AI-assisted development [ᐞ](#table-of-contents)

<a id="ai-assisted-development"></a>

If you use AI assistance in this repository, keep it aligned with the project
conventions already documented in this order:

* `AGENTS.md` for authoritative repository-wide AI operating rules,
* `.github/copilot-instructions.md` as the Copilot entry point,
* `doc/AI_AGENTS_AND_SKILLS.md` for choosing between agent roles and
  task-specific skills,
* `doc/AI_AGENT_CLIENT_SETUP.md` for client support and discovery diagnostics,
* `CLAUDE.md` for broader architecture and workflow context,
* `doc/AI_RULES.md` for how AI guidance is maintained over time,
* `.github/skills/README.md` for the available task-specific workflows, and
* `.github/pull_request_template.md` for the human review checklist used in
  pull requests.

See [Feature agents](doc/FEATURE_AGENTS.md) for role details and handoffs.
Client discovery and nested delegation remain unverified until tested in that
client.

As a simple rule of thumb, update the AI guidance when the same review comment,
architectural correction, or project convention appears repeatedly and should
become a repository default.

When possible, validate AI-assisted changes with the smallest relevant Make
targets from the project root:

```bash
make lint-ts
make lint-scss
make lint-md
make test
make extract-translations
make check-translations
```

From the host, Make routes these tasks to the running `node` development
container; inside a Dev Container, use the same Make targets. If the local
container is stopped, start it with `make start` rather than using host tools.

The [skill index](.github/skills/README.md) provides task-specific guidance
that supplements the repository-wide AI instructions.

## Backend? [ᐞ](#table-of-contents)

<a id="backend"></a>

This frontend template is designed to work especially well with the
[`symfony-flex-backend`](https://github.com/tarlepp/symfony-flex-backend)
project, but it can be used with any backend that exposes a compatible REST
API.

If you want a ready-made backend pair for this frontend, start with the Symfony
Flex Backend project. It includes the API, authentication flow, and Docker-based
development environment that this frontend expects by default.

## Resources [ᐞ](#table-of-contents)

<a id="resources"></a>

* [Resource index](doc/README.md)
* [Security policy](SECURITY.md)
* [AI-assisted change policy](doc/AI_RULES.md)
* [Custom commands](doc/COMMANDS.md)
* [GitHub Actions update guide](doc/ACTIONS_UPDATE.md)
* [Concepts and features](doc/CONCEPTS_AND_FEATURES.md)
* [Dependency update](doc/DEPENDENCY_UPDATE.md)
* [Dev Containers](doc/DEV_CONTAINERS.md)
* [Fonts](doc/FONTS.md)
* [Speed problems with application?](doc/SPEED_UP_DOCKER_COMPOSE.md)
* [Tools](doc/TOOLS.md)
* [Translations](doc/TRANSLATIONS.md)
* [Usage checklist](doc/USAGE_CHECKLIST.md)
* [Yarn version management](doc/YARN_UPDATE.md)
* [Yarn update quick reference](doc/YARN_UPDATE_QUICK_REF.md)
* [Scripts](scripts/README.md)

## External links / resources [ᐞ](#table-of-contents)

<a id="external-links-resources"></a>

* [Angular](https://angular.io/)
* [Angular Material](https://material.angular.io/)
* [Material Icons](https://material.io/resources/icons/)
* [Angular Flex-Layout](https://github.com/angular/flex-layout)
* [The RxJS Library](https://angular.io/guide/rx-library)
* [NgRx Reactive State for Angular](https://ngrx.io/)
* [Redux DevTools][redux-devtools-url]

[badge-mit]: https://img.shields.io/badge/license-MIT-blue.svg
[license-url]: LICENSE
[badge-ci]:
https://github.com/tarlepp/angular-ngrx-frontend/workflows/CI/badge.svg
[badge-openssf]:
https://api.securityscorecards.dev/projects/github.com/tarlepp/angular-ngrx-frontend/badge
[openssf-url]:
https://securityscorecards.dev/viewer/?platform=github.com&org=tarlepp&repo=angular-ngrx-frontend
[redux-devtools-url]:
https://chrome.google.com/webstore/detail/redux-devtools/lmhkpmbekcpmknklioeibfkpmmfibljd

## Authors [ᐞ](#table-of-contents)

<a id="authors"></a>

* [Tarmo Leppänen](https://github.com/tarlepp)

## License [ᐞ](#table-of-contents)

<a id="license"></a>

[The MIT License (MIT)](LICENSE)

Copyright © 2024 Tarmo Leppänen

---

[Back to resources index](doc/README.md) - [Back to main README.md](README.md)
