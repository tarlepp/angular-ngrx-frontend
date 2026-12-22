---
name: update-docker-images
description: Update frontend Docker image tags and multi-platform digest pins with scoped validation.
---

# What is this?

Use this skill when reviewing or updating Docker base or service images. Follow
the [shared guidance](../shared-guidance.md) and
[Docker multi-platform guide](../../../doc/DOCKER_MULTI_PLATFORM.md). Changes
to build behavior, application packages, or GitHub Actions are separate
scopes unless explicitly included.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Preparation](#preparation)
  * [Workflow](#workflow)
  * [Validation](#validation)

## Preparation [ᐞ](#table-of-contents)

<a id="preparation"></a>

Identify the requested images and acceptable version range. Inspect the root
[`Dockerfile`](../../../Dockerfile), Dockerfiles under `docker/`, Compose
configuration, and relevant CI or Dev Container references. Distinguish
registry images from local build stages and application image tags. Ask before
an unspecified major upgrade, distribution change, or broader update.

Review upstream release notes, supported platforms, runtime compatibility,
and security findings. Preserve image variants and keep the root Dockerfile's
Node dependency and development stages aligned. Do not silently drop a
supported platform.

## Workflow [ᐞ](#table-of-contents)

<a id="workflow"></a>

1. Run image inspection on the Docker host with Buildx and the required
   `jq`, `curl`, and registry access. Use
   `make docker-image-digest IMAGE=<image>:<tag>` to inspect each selected tag
   and obtain its multi-platform index digest. Check all required platforms;
   a single-platform child manifest is not a suitable multi-platform pin.
2. Update the version tag and index digest together for pinned references.
   Preserve stage aliases and unrelated image references. For existing
   unpinned references, do not introduce a new pinning policy without approval.
3. Use `make docker-image-verify-pins` on the host for Dockerfile base-image
   verification. The checker inspects external `FROM` references in the root
   Dockerfile and Dockerfiles under `docker/`; it does not cover every Compose
   or CI image. Unpinned references may warn without failing.
4. Independently resolve each changed tag and compare its current index digest
   with the recorded pin. Verifying a digest as multi-platform alone does not
   prove that its tag still resolves to that digest.
5. Review the scheduled updater and existing Dependabot PRs before duplicating
   work. `make docker-image-update-pins` changes files across its supported
   Dockerfiles, so use it only when that scope is approved and review the
   resulting diff. The updater handles same-major changes and digest refreshes;
   do not assume it updates every image reference or exercises application CI.

Do not push images, install privileged QEMU emulators, recreate services, remove
volumes, or dispatch workflows without explicit authorization. The manual
multi-platform push helper does not change CI publishing behavior.

## Validation [ᐞ](#table-of-contents)

<a id="validation"></a>

For Dockerfile image updates, run `make docker-image-verify-pins` and the
tag/digest checks above from the Docker host. Validate affected Compose
configuration and build the affected targets and platforms where feasible.
Run relevant application checks inside the Node container when runtime
behavior changes. Record exact commands, results, unsupported platforms, and
any missing registry or build evidence.

For helper changes, use the existing offline regression command
`bash scripts/tests/docker-images.sh` on the Docker host. Offline fixtures do
not verify live registry state. Inspect relevant CI and scanner results after
an authorized push or PR; do not report an unrun build or scan as passing.

---

[Back to previous](../README.md) - [Back to main README.md](../../../README.md)
