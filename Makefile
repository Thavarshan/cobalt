.PHONY: install test lint format typecheck check clean

install:
	uv sync --group dev

test:
	uv run pytest -q

lint:
	uv run ruff check .

format:
	uv run ruff check --fix .
	uv run ruff format .

typecheck:
	uv run mypy src tests

check:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy src tests
	uv run pytest

clean:
	rm -rf .pytest_cache .ruff_cache .coverage htmlcov dist build
