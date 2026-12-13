.PHONY: install test lint links demo clean

install:            ## Install with dev dependencies
	pip install -e ".[dev]"

test:               ## Run the offline test suite
	pytest

lint:               ## Lint with ruff
	ruff check .

links:              ## Validate internal links and curriculum metadata
	pytest tests/test_links.py -v

demo:               ## Run the deterministic mock-model agent demo
	python -m harness.cli demo

clean:              ## Remove caches and scratch output
	rm -rf .pytest_cache .ruff_cache harness.egg-info build dist
	rm -rf experiments/scratch
	find . -name __pycache__ -type d -exec rm -rf {} +
