INSIDE_DOCKER := $(if $(wildcard /.dockerenv),1,0)
HOST_UID := $(shell id -u)
HOST_GID := $(shell id -g)
EXECUTION_ENV ?= development

# Freeze caller data before export; it is not Make syntax or shell source.
override EXECUTION_ENV := $(value EXECUTION_ENV)
override VERSION := $(value VERSION)
override IMAGE := $(value IMAGE)
override PLATFORM := $(value PLATFORM)
override PLATFORMS := $(value PLATFORMS)
override DOCKERFILE := $(value DOCKERFILE)
override TARGET := $(value TARGET)
override TAG := $(value TAG)
override BUILDER := $(value BUILDER)
override CI_EVENT_NAME := $(value CI_EVENT_NAME)
override CI_BASE_SHA := $(value CI_BASE_SHA)
override CI_HEAD_SHA := $(value CI_HEAD_SHA)
override CI_NEEDS_JSON := $(value CI_NEEDS_JSON)
override CLASSIFICATION_FILE := $(value CLASSIFICATION_FILE)
override SOURCE_RUN := $(value SOURCE_RUN)
override GH_REPO := $(value GH_REPO)
override BASE_BRANCH := $(value BASE_BRANCH)
override SOURCE_SHA := $(value SOURCE_SHA)
override DEFAULT_BRANCH := $(value DEFAULT_BRANCH)
override PRE_PR_BASE := $(value PRE_PR_BASE)
override SPEC := $(value SPEC)

export HOST_UID HOST_GID EXECUTION_ENV
export VERSION IMAGE PLATFORM PLATFORMS DOCKERFILE TARGET TAG BUILDER
export CI_EVENT_NAME CI_BASE_SHA CI_HEAD_SHA CI_NEEDS_JSON CLASSIFICATION_FILE
export SOURCE_RUN GH_REPO BASE_BRANCH SOURCE_SHA DEFAULT_BRANCH
export PRE_PR_BASE SPEC
export PYTHONDONTWRITEBYTECODE = 1

FORWARDED_VARIABLES = VERSION CI_EVENT_NAME CI_BASE_SHA CI_HEAD_SHA CI_NEEDS_JSON CLASSIFICATION_FILE SOURCE_RUN GH_REPO BASE_BRANCH SOURCE_SHA DEFAULT_BRANCH PRE_PR_BASE SPEC GH_TOKEN NO_COLOR
ifneq ($(origin ZIZMOR_MIN_SEVERITY),undefined)
override ZIZMOR_MIN_SEVERITY := $(value ZIZMOR_MIN_SEVERITY)
export ZIZMOR_MIN_SEVERITY
FORWARDED_VARIABLES += ZIZMOR_MIN_SEVERITY
endif
FORWARD_ENV = $(foreach variable,$(FORWARDED_VARIABLES),$(if $(filter-out undefined,$(origin $(variable))),-e $(variable)))

ifndef VERBOSE
MAKEFLAGS += --no-print-directory
endif

# Public tooling is container-bound locally; native modes are explicit bootstrap contexts.
define RUN_TOOL
	@set -e; \
	case "$$EXECUTION_ENV" in \
		development) \
			if [ "$(INSIDE_DOCKER)" = 1 ]; then \
				$(1); \
			else \
				if ! command -v docker >/dev/null 2>&1; then \
					printf '%s\n' 'Docker is required. Install Docker and run make start.' >&2; exit 1; \
				fi; \
				if ! docker compose ps --status running --services | grep -Fxq node; then \
					printf '%s\n' 'The node development container is not running. Run make start first.' >&2; exit 1; \
				fi; \
				printf '%s\n' 'Running in the node development container.' >&2; \
				if [ -t 0 ] && [ -t 1 ]; then tty_flag=; else tty_flag=-T; fi; \
				docker compose exec $$tty_flag $(FORWARD_ENV) node make --no-print-directory "$@"; \
			fi ;; \
		ci) \
			if [ "$$GITHUB_ACTIONS" != true ]; then \
				printf '%s\n' 'EXECUTION_ENV=ci requires GITHUB_ACTIONS=true; do not use it to bypass local container routing.' >&2; exit 2; \
			fi; \
			$(1) ;; \
		image) \
			if [ "$$APP_IMAGE_BUILD" != 1 ]; then \
				printf '%s\n' 'EXECUTION_ENV=image requires APP_IMAGE_BUILD=1 in an image build.' >&2; exit 2; \
			fi; \
			$(1) ;; \
		*) printf '%s\n' 'Invalid EXECUTION_ENV: expected development, ci, or image.' >&2; exit 2 ;; \
	esac
endef

define RUN_HOST
	@if [ "$(INSIDE_DOCKER)" = 1 ] || [ "$$EXECUTION_ENV" = image ]; then \
		printf '%s\n' 'This command must run on the Docker host, outside the development container.' >&2; exit 1; \
	fi
	@$(1)
endef

.DEFAULT_GOAL := help
.PHONY: help
help: ## Show public Make commands
	@grep -E '^[a-zA-Z-]+:.*?## .*$$' Makefile | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[32m%-30s\033[0m %s\n", $$1, $$2}'

TOOL_TARGETS = lint lint-ts lint-scss lint-md fix fix-ts fix-scss fix-md \
	check-skills test-skills lint-workflows lint-shell audit-workflows pre-pr-checks pre-pr-checks-targeted \
	workflow-validator-pins lint-python typecheck-python \
	test test-headless e2e e2e-install e2e-install-deps start-e2e ng i18n-extract i18n-find build build-prod install install-immutable \
	setup-corepack bootstrap-corepack prepare-yarn version protect-dependencies \
	start-yarn start-yarn-prod generate-ssl-cert extract-translations check-translations check-translation-drift \
	update check-action-updates action-pins project-stats \
	yarn-status yarn-upgrade-check yarn-upgrade yarn-update yarn-check-and-upgrade \
	auto-rebase \
	ci-summary classify-ci-changes ci-classification-summary dependabot-pr-status prepare-dependabot-consolidation validate-cve-source update-skill-prs \
	cve-yarn-context cve-yarn-audit test-scripts \
	test-pre-pr-checks test-yarn-upgrade test-project-stats test-action-updates \
	test-workflows test-main-ci test-shell test-workflow-audit test-workflow-validator-pins test-ci-summary test-ci-classification test-dependabot-pr-status test-dependency-pr-consolidation test-auto-rebase \
	test-cve-source test-skill-prs test-make-entrypoints test-node-version-drift test-local-certificates test-production-image

SCRIPT_REGRESSION_TESTS = $(filter-out test-scripts test-headless,$(filter test-%,$(TOOL_TARGETS)))

.PHONY: $(TOOL_TARGETS)
$(TOOL_TARGETS):
	$(call RUN_TOOL,$(COMMAND_$@))

lint: ## Lint TypeScript, SCSS, Markdown, and skill documentation
lint-ts: ## Lint TypeScript files
lint-scss: ## Lint SCSS files
lint-md: ## Lint tracked Markdown files
fix: ## Fix TypeScript, SCSS, and Markdown files
fix-ts: ## Fix TypeScript files
fix-scss: ## Fix SCSS files
fix-md: ## Fix Markdown files
check-skills: ## Check AI documents, skill metadata, and local Markdown links
test-skills: ## Run skill validation regression tests
lint-workflows: ## Validate GitHub Actions workflows
lint-python: ## Lint Python helper scripts with Ruff
typecheck-python: ## Check Python helper types with Pyright
lint-shell: ## Lint standalone shell scripts with ShellCheck
audit-workflows: ## Audit workflows and local actions with zizmor
workflow-validator-pins: ## Report pinned workflow validator versions and checksums
pre-pr-checks: ## Run bounded local lint, skill, workflow, and headless unit checks
pre-pr-checks-targeted: ## Run conservative targeted local checks (PRE_PR_BASE=full SHA)
test: ## Run Angular unit tests and watch for changes (SPEC=path limits files)
test-headless: ## Run Angular unit tests once (SPEC=path limits files)
e2e: ## Run Playwright browser tests
e2e-install: ## Download the Playwright Chromium headless browser
e2e-install-deps: ## Install Chromium system dependencies (requires root)
start-e2e: ## Start the isolated browser-test server
ng: ## Show Angular CLI help
i18n-extract: ## Run the underlying translation extraction tool
i18n-find: ## Find translation keys with the underlying tool
build: ## Build the application
build-prod: ## Build the production application
install: ## Install dependencies
install-immutable: ## Install dependencies without changing the lockfile
setup-corepack: ## Enable preinstalled Corepack
bootstrap-corepack: ## Install and enable Corepack during image bootstrap
prepare-yarn: ## Activate the package manager pinned in package.json
version: ## Generate runtime version metadata
protect-dependencies: ## Apply existing Snyk dependency patches
start-yarn: ## Run the development Angular server
start-yarn-prod: ## Run the local-production Angular server
generate-ssl-cert: ## Create or renew the local HTTPS certificates
extract-translations: ## Extract translation keys (may modify catalogs)
check-translations: ## Check missing translations (may modify catalogs)
check-translation-drift: ## Extract translations and fail on tracked changes
update: ## Upgrade dependencies interactively
check-action-updates: ## Check action updates with informational findings
action-pins: ## Print current action pins as Markdown
project-stats: ## Generate project statistics
yarn-status: ## Display configured, active, and latest Yarn versions
yarn-upgrade-check: ## Check a Yarn upgrade without changing files
yarn-upgrade: ## Upgrade Yarn (optional VERSION=...)
yarn-update: ## Upgrade Yarn using the alternative helper (VERSION=... required)
yarn-check-and-upgrade: ## Check and upgrade Yarn to the latest stable version
ci-summary: ## Render actual job results from CI_NEEDS_JSON
classify-ci-changes: ## Report committed changes using CI_EVENT_NAME, CI_BASE_SHA, CI_HEAD_SHA
ci-classification-summary: ## Render a shadow section from CLASSIFICATION_FILE
dependabot-pr-status: ## Report open Dependabot pull request merge states
prepare-dependabot-consolidation: ## Prepare reviewed Dependabot updates (GitHub Actions only)
validate-cve-source: ## Validate a CVE evidence source run
update-skill-prs: ## Resolve eligible skill PR conflicts (publication authorization required)
auto-rebase: ## Rebase eligible same-repository pull requests (CI-only)
cve-yarn-context: ## Record Yarn audit context for CI evidence
cve-yarn-audit: ## Collect Yarn advisory evidence and its native exit status
test-scripts: ## Run development-container script regression suites
test-pre-pr-checks: ## Test local pre-PR orchestration
test-yarn-upgrade: ## Test Yarn upgrade helpers
test-project-stats: ## Test project statistics
test-action-updates: ## Test the GitHub Actions updater
test-workflows: ## Test workflow validation
test-shell: ## Test standalone shell lint
test-workflow-audit: ## Test workflow auditing
test-workflow-validator-pins: ## Test workflow validator pin inventory validation
test-ci-summary: ## Test actual and shadow CI reporting
test-ci-classification: ## Test conservative change classification
test-main-ci: ## Test main CI event and gate wiring
test-dependabot-pr-status: ## Test the read-only Dependabot PR report
test-dependency-pr-consolidation: ## Test Dependabot PR consolidation
test-auto-rebase: ## Test automatic pull request rebasing
test-cve-source: ## Test CVE source validation
test-skill-prs: ## Test skill conflict automation
test-make-entrypoints: ## Test Make routing, contexts, and argument forwarding
test-node-version-drift: ## Test Docker and CI Node version pin alignment
test-local-certificates: ## Test local HTTPS certificate creation and renewal
test-production-image: ## Test the production image header check

COMMAND_lint = $(MAKE) lint-ts lint-scss lint-md check-skills
COMMAND_lint-ts = yarn run lint:ts
COMMAND_lint-scss = yarn run lint:scss
COMMAND_lint-md = yarn run lint:md
COMMAND_fix = $(MAKE) fix-ts fix-scss fix-md
COMMAND_fix-ts = yarn run fix:ts
COMMAND_fix-scss = yarn run fix:scss
COMMAND_fix-md = yarn run fix:md
COMMAND_check-skills = node scripts/check-skills.cjs
COMMAND_test-skills = node --test scripts/tests/check-skills.test.cjs
COMMAND_lint-workflows = bash scripts/lint-workflows.sh
COMMAND_lint-python = ruff check scripts
COMMAND_typecheck-python = pyright
COMMAND_lint-shell = bash scripts/lint-shell.sh
COMMAND_audit-workflows = bash scripts/audit-workflows.sh
COMMAND_workflow-validator-pins = python3 scripts/workflow-validator-pins.py --report
COMMAND_pre-pr-checks = bash scripts/pre-pr-checks.sh
COMMAND_pre-pr-checks-targeted = bash scripts/pre-pr-checks.sh --targeted
COMMAND_test = yarn run test --watch $${SPEC:+"--include=$$SPEC"}
COMMAND_test-headless = yarn run test --watch=false $${SPEC:+"--include=$$SPEC"}
COMMAND_e2e = yarn run e2e
COMMAND_e2e-install = yarn playwright install chromium --only-shell
COMMAND_e2e-install-deps = yarn playwright install-deps chromium
COMMAND_start-e2e = yarn run start-e2e
COMMAND_ng = yarn run ng
COMMAND_i18n-extract = yarn run i18n:extract
COMMAND_i18n-find = yarn run i18n:find
COMMAND_build = yarn run build
COMMAND_build-prod = yarn run build-prod
COMMAND_install = yarn install
COMMAND_install-immutable = yarn install --immutable
COMMAND_setup-corepack = corepack enable
COMMAND_bootstrap-corepack = npm install -g corepack && corepack enable
COMMAND_prepare-yarn = corepack prepare "$$(node -p "require('./package.json').packageManager")" --activate
COMMAND_version = node version.js
COMMAND_protect-dependencies = yarn exec snyk-protect
COMMAND_start-yarn = $(MAKE) generate-ssl-cert && yarn run start
COMMAND_start-yarn-prod = yarn run start-prod
COMMAND_generate-ssl-cert = bash docker/ssl/create-keys.sh
COMMAND_extract-translations = yarn run extract-translations
COMMAND_check-translations = yarn run check-translations
COMMAND_check-translation-drift = yarn run extract-translations && git diff --exit-code
COMMAND_update = yarn upgrade-interactive
COMMAND_check-action-updates = status=0; ./scripts/check-action-updates.sh || status=$$?; case "$$status" in 0) ;; 1|2) printf '\033[1;31m[check-action-updates] exited with code %s - see output above.\033[0m\n' "$$status";; *) exit "$$status";; esac
COMMAND_action-pins = ./scripts/check-action-updates.sh --current-pins-md
COMMAND_project-stats = ./scripts/project-stats.sh
COMMAND_yarn-status = ./scripts/yarn-status.sh
COMMAND_yarn-upgrade-check = ./scripts/yarn-upgrade-check.sh
COMMAND_yarn-upgrade = ./scripts/yarn-upgrade.sh "$$VERSION"
COMMAND_yarn-update = ./scripts/update-yarn.sh "$$VERSION"
COMMAND_yarn-check-and-upgrade = $(MAKE) yarn-status yarn-upgrade-check yarn-upgrade
COMMAND_ci-summary = python3 scripts/ci-summary.py
COMMAND_classify-ci-changes = python3 scripts/classify-ci-changes.py --event "$$CI_EVENT_NAME" --base "$$CI_BASE_SHA" --head "$$CI_HEAD_SHA"
COMMAND_ci-classification-summary = python3 scripts/ci-summary.py --classification "$$CLASSIFICATION_FILE"
COMMAND_dependabot-pr-status = python3 scripts/dependabot-pr-status.py
COMMAND_validate-cve-source = python3 scripts/validate-cve-source.py
COMMAND_update-skill-prs = python3 scripts/update-skill-prs.py
COMMAND_auto-rebase = if [ "$$EXECUTION_ENV" != ci ]; then printf '%s\n' 'Automatic pull request rebasing is CI-only.' >&2; exit 2; fi; python3 scripts/ci/auto-rebase.py
COMMAND_cve-yarn-context = mkdir -p build/cve-evidence/yarn && git rev-parse HEAD > build/cve-evidence/yarn/source-sha.txt && node --version > build/cve-evidence/yarn/node-version.txt && yarn --version > build/cve-evidence/yarn/yarn-version.txt
COMMAND_cve-yarn-audit = mkdir -p build/cve-evidence/yarn; status=0; yarn npm audit --all --recursive --json --no-deprecations > build/cve-evidence/yarn/audit.ndjson || status=$$?; printf '%s\n' "$$status" > build/cve-evidence/yarn/exit-code.txt; exit "$$status"
COMMAND_test-scripts = $(MAKE) $(SCRIPT_REGRESSION_TESTS)
COMMAND_test-pre-pr-checks = python3 scripts/tests/pre-pr-checks.py
COMMAND_test-yarn-upgrade = python3 scripts/tests/yarn-upgrade.py
COMMAND_test-project-stats = python3 scripts/tests/project-stats.py
COMMAND_test-action-updates = python3 scripts/tests/check-action-updates.py
COMMAND_test-workflows = python3 scripts/tests/lint-workflows.py
COMMAND_test-shell = python3 scripts/tests/lint-shell.py
COMMAND_test-workflow-audit = python3 scripts/tests/audit-workflows.py
COMMAND_test-workflow-validator-pins = python3 scripts/tests/workflow-validator-pins.py
COMMAND_test-ci-summary = python3 scripts/tests/ci-summary.py
COMMAND_test-ci-classification = python3 scripts/tests/classify-ci-changes.py
COMMAND_test-main-ci = node --test scripts/tests/main-ci.test.cjs
COMMAND_test-dependabot-pr-status = python3 scripts/tests/dependabot-pr-status.py
COMMAND_prepare-dependabot-consolidation = python3 scripts/dependency-pr-consolidation.py
COMMAND_test-dependency-pr-consolidation = python3 scripts/tests/dependency-pr-consolidation.py
COMMAND_test-auto-rebase = python3 scripts/tests/auto-rebase.py
COMMAND_test-cve-source = python3 scripts/tests/validate-cve-source.py
COMMAND_test-skill-prs = python3 scripts/tests/update-skill-prs.py
COMMAND_test-make-entrypoints = python3 scripts/tests/make-entrypoints.py
COMMAND_test-node-version-drift = python3 scripts/node-version-drift.py && python3 scripts/tests/node-version-drift.py
COMMAND_test-local-certificates = python3 scripts/tests/local-certificates.py
COMMAND_test-production-image = python3 scripts/tests/check-production-image.py

HOST_TARGETS = bash fish start-immutable start-production stop start-build \
	docker-kill-containers docker-remove-containers docker-remove-images trust-ssl-cert \
	docker-image-digest docker-image-verify-pins docker-image-updates docker-image-update-pins \
	docker-builder-platforms docker-setup-qemu docker-build-platform docker-build-multi-platform check-production-image test-docker-images
.PHONY: $(HOST_TARGETS) start yarn upgrade
$(HOST_TARGETS):
	$(call RUN_HOST,$(HOST_COMMAND_$@))

bash: ## Open bash in the Node development container
fish: ## Open fish in the Node development container
start: ## Start the development container and Angular server
ifeq ($(INSIDE_DOCKER),1)
	@$(MAKE) start-yarn
else
	@docker compose up
endif
start-immutable: ## Start development with immutable dependency installation
start-production: ## Start local-production mode in the development container
stop: ## Stop application containers
start-build: ## Build and start development containers
docker-kill-containers: ## Kill all Docker containers (destructive, explicit authorization required)
docker-remove-containers: ## Remove all Docker containers (destructive, explicit authorization required)
docker-remove-images: ## Remove all Docker images (destructive, explicit authorization required)
trust-ssl-cert: ## Trust the local HTTPS certificates in the browsers of this computer
docker-image-digest: ## Show a multi-platform image digest (IMAGE=...)
docker-image-verify-pins: ## Verify Dockerfile multi-platform image pins
docker-image-updates: ## Check newer same-major Docker image versions
docker-image-update-pins: ## Apply Docker image pin updates
docker-builder-platforms: ## Show platforms supported by Buildx
docker-setup-qemu: ## Install QEMU on the Docker host (PLATFORMS=...)
docker-build-platform: ## Build and load one platform (PLATFORM=...)
docker-build-multi-platform: ## Build and push multiple platforms (PLATFORMS=... TAG=...)
check-production-image: ## Check headers of a built production image (IMAGE=...)
test-docker-images: ## Run isolated Docker helper regressions on the Docker host

HOST_COMMAND_bash = docker compose exec node bash
HOST_COMMAND_fish = docker compose exec node fish
HOST_COMMAND_start-immutable = APP_YARN_IMMUTABLE=1 docker compose up
HOST_COMMAND_start-production = PROD_MODE=1 docker compose up
HOST_COMMAND_stop = docker compose down
HOST_COMMAND_start-build = docker compose up --build
HOST_COMMAND_trust-ssl-cert = bash docker/ssl/trust-ca.sh
HOST_COMMAND_docker-kill-containers = docker kill $$(docker ps -q)
HOST_COMMAND_docker-remove-containers = docker rm $$(docker ps -a -q)
HOST_COMMAND_docker-remove-images = docker rmi $$(docker images -q)
HOST_COMMAND_docker-image-digest = ./scripts/docker-images.sh digest
HOST_COMMAND_docker-image-verify-pins = ./scripts/docker-images.sh verify
HOST_COMMAND_docker-image-updates = ./scripts/docker-images.sh updates
HOST_COMMAND_docker-image-update-pins = ./scripts/docker-images.sh update-pins
HOST_COMMAND_docker-builder-platforms = ./scripts/docker-images.sh platforms
HOST_COMMAND_docker-setup-qemu = ./scripts/docker-images.sh setup-qemu
HOST_COMMAND_docker-build-platform = ./scripts/docker-images.sh build
HOST_COMMAND_docker-build-multi-platform = ./scripts/docker-images.sh push
HOST_COMMAND_check-production-image = python3 scripts/check-production-image.py "$$IMAGE"
HOST_COMMAND_test-docker-images = bash scripts/tests/docker-images.sh

yarn: ## Compatibility prefix for make yarn upgrade
	@true
upgrade: ## Compatibility alias for yarn-upgrade
	@$(MAKE) yarn-upgrade
