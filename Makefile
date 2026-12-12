.DEFAULT_GOAL := help

.PHONY: help install serve about test unit-test integration-test coverage \
	lint format format-check types typecheck docs-check comments-check \
	line-length-check syntax-check architecture security audit \
	secrets-check license-check complexity dead-code duplication \
	deps-check lock-check workflows-check build docker-check check ci \
	fix clean hooks hooks-check key-generate migrate migrate-rollback \
	migrate-current migrate-history migration seed queue-work \
	queue-status queue-clear docs-serve docs-build

HOST ?= 127.0.0.1
PORT ?= 8000
ARGS ?=
NAME ?= change
PYTEST := uv run pytest
ifneq ($(COVERAGE),)
PYTEST += --cov-fail-under=0
ifeq ($(COVERAGE),collect)
PYTEST += --cov-append
endif
endif

help: ## Show the available commands.
	@awk 'BEGIN {FS = ":.*##"} /^[a-zA-Z_-]+:.*##/ {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Install development dependencies.
	uv sync --group dev

serve: ## Run the HTTP server (HOST, PORT, RELOAD=1).
	uv run cobalt serve --host $(HOST) --port $(PORT) $(if $(RELOAD),--reload)

about: ## Show the application name and environment.
	uv run cobalt about

key-generate: ## Generate the application key in .env.
	uv run cobalt key:generate

test: ## Run the test suite (ARGS="-k queue").
	$(PYTEST) -q $(ARGS)

unit-test: ## Run unit tests only.
	$(PYTEST) tests/unit -q

integration-test: ## Run integration tests against real infrastructure.
	$(PYTEST) tests/integration -q

coverage: ## Run tests with the enforced 95% branch coverage gate.
	uv run pytest -q $(ARGS)

lint: ## Check code style and imports.
	uv run ruff check .

format: ## Fix code style and imports.
	uv run ruff check --fix .
	uv run ruff format .

format-check: ## Verify formatting without changing files.
	uv run ruff format --check .

fix: ## Apply safe Ruff lint fixes and formatting.
	uv run ruff check --fix .
	uv run ruff format .

types: ## Run strict Pyright over production code.
	uv run pyright

typecheck: ## Type-check the source and tests with strict Mypy.
	uv run mypy src tests

docs-check: ## Verify multiline docstrings and documentation coverage.
	uv run python scripts/check_python_standards.py --docblocks-only
	uv run interrogate src

comments-check: ## Reject commented-out code.
	uv run ruff check --select ERA001 .

line-length-check: ## Enforce the strict 80-column source limit.
	uv run python scripts/check_python_standards.py --line-length-only

syntax-check: ## Parse maintained Python files without importing them.
	uv run python scripts/check_python_standards.py --syntax-only

architecture: ## Enforce package dependency boundaries.
	uv run lint-imports

complexity: ## Enforce cyclomatic complexity and maintainability ranks.
	uv run xenon --max-absolute B --max-modules B --max-average A src

dead-code: ## Detect unused code at high confidence.
	uv run vulture src tests scripts --min-confidence 80

duplication: ## Detect duplicated code blocks in production sources.
	uv run pylint --disable=all --enable=duplicate-code \
		--min-similarity-lines=10 src

deps-check: ## Verify declared dependencies match actual imports.
	uv run deptry src

security: ## Run Bandit, dependency audit, license, and secret checks.
	uv run bandit -r src -q
	$(MAKE) audit
	$(MAKE) license-check
	$(MAKE) secrets-check

audit: ## Audit every locked dependency against advisory databases.
	mkdir -p .cache/ci
	uv export --locked --all-groups --no-emit-project \
		--format requirements.txt \
		--output-file .cache/ci/audit-requirements.txt >/dev/null
	uv run pip-audit --strict --disable-pip --require-hashes \
		--requirement .cache/ci/audit-requirements.txt

secrets-check: ## Scan tracked files against the secret baseline.
	uv run detect-secrets-hook --baseline .secrets.baseline

license-check: ## Audit runtime dependency licenses against policy.
	uv run python scripts/ci/check_licenses.py

lock-check: ## Confirm uv.lock matches the dependency declarations.
	uv lock --check

workflows-check: ## Validate the CI workflow structure and policy.
	uv run python scripts/ci/check_workflows.py

build: ## Build the wheel and source distribution.
	uv build

docker-check: ## Build the Docker image and verify the health endpoint.
	@set -eu; \
	project="cobalt-check-$$$$"; \
	export APP_PORT=18000 REDIS_PORT=16379 DB_USERNAME=postgres \
		DB_PASSWORD=postgres DB_DATABASE=cobalt; \
	cleanup() { status=$$?; \
		docker compose -p "$$project" down -v --rmi local \
			>/dev/null 2>&1 || true; \
		exit "$$status"; }; \
	trap cleanup EXIT INT TERM; \
	[ -f .env ] || cp .env.example .env; \
	grep -q '^APP_KEY=.\+' .env || uv run cobalt key:generate; \
	docker compose -p "$$project" config --quiet; \
	docker compose -p "$$project" build; \
	docker compose -p "$$project" up -d; \
	healthy=""; \
	for i in $$(seq 1 60); do \
		if curl -fsS "http://127.0.0.1:18000/health" >/dev/null 2>&1; then \
			healthy="yes"; break; \
		fi; \
		sleep 2; \
	done; \
	if [ -z "$$healthy" ]; then \
		docker compose -p "$$project" logs --tail=100 app; \
		echo "Application did not become healthy." >&2; exit 1; \
	fi; \
	curl -fsS "http://127.0.0.1:18000/health"

hooks: ## Install repository pre-commit hooks.
	uv run pre-commit install --install-hooks

hooks-check: ## Run configured hooks against every tracked file.
	uv run pre-commit run --all-files

check: ## Run every mandatory quality gate except network audits.
	$(MAKE) lint
	$(MAKE) format-check
	$(MAKE) docs-check
	$(MAKE) comments-check
	$(MAKE) line-length-check
	$(MAKE) syntax-check
	$(MAKE) types
	$(MAKE) typecheck
	$(MAKE) architecture
	$(MAKE) complexity
	$(MAKE) dead-code
	$(MAKE) duplication
	$(MAKE) deps-check
	$(MAKE) coverage
	$(MAKE) build

ci: check security hooks-check ## Run the full CI-equivalent gate.

migrate: ## Run every pending database migration.
	uv run cobalt migrate

migrate-rollback: ## Roll back the latest database migration.
	uv run cobalt migrate:rollback

migrate-current: ## Show the current database migration.
	uv run alembic current

migrate-history: ## Show the database migration history.
	uv run alembic history

migration: ## Create a migration (NAME="add a table").
	uv run alembic revision --autogenerate -m "$(NAME)"

seed: ## Seed the database with records.
	uv run cobalt db:seed

queue-work: ## Run the queue worker (ARGS="--once --queue mail").
	uv run cobalt queue:work $(ARGS)

queue-status: ## Show the number of waiting jobs.
	uv run cobalt queue:status

queue-clear: ## Remove every waiting job.
	uv run cobalt queue:clear

docs-serve: ## Serve the documentation site locally.
	uv run zensical serve

docs-build: ## Build the documentation site into site/.
	uv run zensical build --strict

clean: ## Remove caches and build artifacts.
	rm -rf .pytest_cache .ruff_cache .mypy_cache .cache .coverage \
		coverage.xml htmlcov site .tmp dist build *.egg-info
	find . -path ./.venv -prune -o -path ./.git -prune -o \
		-type d -name '__pycache__' -prune -exec rm -rf {} +
