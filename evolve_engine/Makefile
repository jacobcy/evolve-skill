.PHONY: install test lint format check clean run help

PYTHON := python
UV := uv

help: ## Show this help message
	@echo "OpenClaw Evolution Engine V2"
	@echo ""
	@echo "Available targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

install: ## Install dependencies using uv
	$(UV) sync

test: ## Run all tests
	$(UV) run pytest tests/ -v --tb=short

test-cov: ## Run tests with coverage
	$(UV) run pytest tests/ -v --tb=short --cov=evolve_engine --cov-report=term-missing --cov-report=html

lint: ## Run ruff linter
	$(UV) run ruff check evolve_engine/ tests/

format: ## Format code with ruff
	$(UV) run ruff format evolve_engine/ tests/

format-check: ## Check formatting without modifying files
	$(UV) run ruff format --check evolve_engine/ tests/

typecheck: ## Run mypy type checker
	$(UV) run mypy evolve_engine/

check: lint format-check typecheck ## Run all checks (lint, format, typecheck)

clean: ## Clean build artifacts
	rm -rf build/ dist/ *.egg-info/ .pytest_cache/ .mypy_cache/ .ruff_cache/
	rm -rf htmlcov/ .coverage
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	rm -rf evolve_engine.db

db-init: ## Initialize the database
	$(UV) run python -c "from evolve_engine.store.database import init_database; init_database(); print('Database initialized')"

db-reset: ## Reset the database (drops and recreates all tables)
	$(UV) run python -c "from evolve_engine.store.database import reset_database; reset_database(); print('Database reset')"

run: ## Run the main application
	$(UV) run python -m evolve_engine.main

dev: ## Run in development mode with hot reload
	$(UV) run --watch python -m evolve_engine.main
