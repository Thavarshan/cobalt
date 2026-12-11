.DEFAULT_GOAL := help

.PHONY: help install serve about test lint format typecheck check clean \
	key-generate migrate migrate-rollback migrate-current migrate-history \
	migration seed queue-work queue-status queue-clear

HOST ?= 127.0.0.1
PORT ?= 8000
ARGS ?=
NAME ?= change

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
	uv run pytest -q $(ARGS)

lint: ## Check code style and imports.
	uv run ruff check .

format: ## Fix code style and imports.
	uv run ruff check --fix .
	uv run ruff format .

typecheck: ## Type-check the source and tests.
	uv run mypy src tests

check: ## Run lint, formatting, types and tests.
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy src tests
	uv run pytest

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

clean: ## Remove caches and build artifacts.
	rm -rf .pytest_cache .ruff_cache .mypy_cache .benchmarks .coverage \
		coverage.xml htmlcov site .cache .tmp dist build *.egg-info
	find . -path ./.venv -prune -o -path ./.git -prune -o \
		-type d -name '__pycache__' -prune -exec rm -rf {} +
