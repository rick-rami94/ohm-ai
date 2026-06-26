.PHONY: help install lint type security audit test cov check demo build clean

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

install:  ## Sync the dev environment (uv)
	uv sync

lint:  ## Ruff lint + format check
	uv run ruff check ohm_ai tests
	uv run ruff format --check ohm_ai tests

type:  ## mypy type check
	uv run mypy

security:  ## Bandit static security scan
	uv run bandit -r ohm_ai -q

audit:  ## pip-audit dependency vulnerability scan
	uv run pip-audit

test:  ## Run the test suite
	uv run pytest

cov:  ## Run tests with coverage (85% floor)
	uv run pytest --cov=ohm_ai --cov-report=term-missing --cov-fail-under=85

demo:  ## Run the offline, key-free demo
	uv run python -m ohm_ai.demo

build:  ## Build the standards catalog (catalog.db)
	uv run ohm-standards build

check: lint type security audit cov  ## Run the full CI gate locally

clean:  ## Remove caches + build artifacts
	rm -rf .pytest_cache .ruff_cache .mypy_cache htmlcov .coverage dist
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
