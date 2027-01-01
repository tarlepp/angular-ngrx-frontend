---
name: update-docker-environment
description: Change frontend Docker stages, Compose, development startup, and Dev Container behavior while preserving deployment boundaries.
---

# What is this?

Use this skill when changing container behavior, development startup, Compose,
Dockerfile stages, mounts, or Dev Container setup. Image tag and digest updates
are a separate task. Follow the [shared guidance](../shared-guidance.md).
Do not rebuild or recreate a shared environment without approval.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Environment map](#environment-map)
  * [Workflow](#workflow)
  * [Validation](#validation)

## Environment map [ᐞ](#table-of-contents)

<a id="environment-map"></a>

Inspect the affected variants and their consumers:

* [Dockerfile](../../../Dockerfile) and
  [.dockerignore](../../../.dockerignore): dependency, development, builder,
  and production stages, plus build-context exclusions.
* [Compose](../../../compose.yaml) and the
  [development entrypoint](../../../docker-entrypoint-dev.sh): the `node`
  service, user, bind mount, startup command, and Yarn installation.
* [Dev Container configuration](../../../.devcontainer/devcontainer.json),
  its [Compose override](../../../.devcontainer/docker-compose.devcontainer.yaml),
  and the [Dev Container guide](../../../doc/DEV_CONTAINERS.md): IDE workspace,
  user, mounts, forwarded port, idle command, and shutdown behavior.
* [Makefile](../../../Makefile), [package scripts](../../../package.json),
  [Nginx configuration](../../../docker/nginx.conf), and
  [CI workflow](../../workflows/main.yml): host/container entry points,
  development servers, production serving, and image build consumers.
* The [multi-platform Docker guide](../../../doc/DOCKER_MULTI_PLATFORM.md)
  describes host-side Buildx and image pin checks. Do not treat its manual
  push helper as CI publishing behavior.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Establish which development, local-production, IDE, or deployed-image
   behavior is changing. Ask before changing ports, users, mounts, privileges,
   startup side effects, or externally visible deployment behavior. Inspect
   existing work and shared services before running mutating commands.
2. Keep the stages distinct. The development stage contains developer tooling;
   the builder uses the dependency stage to build Angular; the final
   production stage serves built browser assets with Nginx. Preserve the final
   production stage as the default image unless explicitly agreed. Build
   arguments, stage names, and actual `--target` selection are not
   interchangeable.
3. Distinguish files copied into images from the development bind mount at
   `/app`. The mount can hide image contents, while `.dockerignore` excludes
   some repository paths from builds. Check intended-user access and
   production assets separately; a working mounted development container
   does not establish that the production image is complete. Never copy
   credentials or private keys into images or build logs.
4. Preserve Compose host UID/GID behavior and Dev Container user and workspace
   expectations. Inspect the merged Compose configuration, including its
   override, before changing a service, environment value, mount, or port.
   Avoid root, broad permissions, privileged mode, or Docker socket access as
   shortcuts for permission problems.
5. Account for startup side effects. The development entrypoint uses Make's
   install target, or its immutable variant when `APP_YARN_IMMUTABLE=1`,
   before executing the service command. It also runs before the Dev Container
   override's idle command. Installation and package lifecycle scripts may
   modify the mounted checkout; inspect them before starting containers or
   changing the entrypoint.
6. Keep local production distinct from the deployed image:
   `make start-production` runs the local-production Angular server in the
   development service, whereas the production image uses Nginx. Verify
   actual protocol, configuration, and assets for each affected mode.
7. Preserve IDE integration and private host mounts. Dev Container startup,
   rebuild, and its `stopCompose` shutdown can affect running services; obtain
   approval before invoking them. Do not inspect or print mounted SSH or Git
   configuration. Static JSON and Compose validation cannot prove an IDE
   attaches successfully.
8. For base image changes, follow the
   [multi-platform guide](../../../doc/DOCKER_MULTI_PLATFORM.md), keep related
   Node stages aligned, and verify index digest pins on the Docker host. Check
   platform and production-image effects separately from development startup.
   Do not push images or install emulators without approval.
9. Update affected setup instructions, Make targets, CI consumers, and operator
   steps together. Never remove unrelated containers, images, or volumes to
   validate a change. Do not claim a running container uses changed image
   contents until it has actually been rebuilt and recreated. When a change
   affects files listed in
   [Building containers](../../../README.md#building-containers), tell the
   developer to run `make start-build`, and include it in the local test steps.

## Validation [ᐞ](#table-of-contents)

<a id="validation"></a>

* For Compose changes, validate affected variants on the Docker host without
  dumping resolved settings:

  ```bash
  docker compose config --quiet
  docker compose -f compose.yaml -f .devcontainer/docker-compose.devcontainer.yaml config --quiet
  ```

* For Dockerfile changes, build affected stages with an authorized host-side
  workflow and test relevant intended-user, startup, asset, and HTTP behavior
  in an isolated environment. A build alone does not verify runtime or IDE
  behavior. Check entrypoint syntax and focused behavior without running
  mutating startup against a shared checkout.
* For this skill's Markdown, use `make lint-md`. Its repository scope may not
  include new untracked files; do not bypass Make with a direct linter command.
* Report static checks, builds, runtime checks, and IDE verification
  separately, including any required operator rebuild or unavailable check.
  Documentation checks do not prove client skill discovery.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
