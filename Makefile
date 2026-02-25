.PHONY: install test lint format check clean run

install:
	uv pip install -e ".[dev]"

test:
	pytest tests/ -v --cov=evolve_engine --cov-report=term-missing

lint:
	ruff check evolve_engine tests
	mypy evolve_engine

format:
	ruff format evolve_engine tests

check: lint test

clean:
	rm -rf .venv __pycache__ .pytest_cache .coverage *.egg-info

run:
	python -m evolve_engine
