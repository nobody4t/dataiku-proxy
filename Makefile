.PHONY: help install install-dev test test-cov lint format type-check clean build run

# Default target
help:  ## Show this help message
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

# Installation
install:  ## Install package in development mode
	pip install -e .

install-dev:  ## Install package with development dependencies
	pip install -e ".[dev,test]"

# Testing
test:  ## Run tests
	pytest tests/ -v

test-cov:  ## Run tests with coverage
	pytest tests/ --cov=src/dataiku_proxy --cov-report=html --cov-report=term-missing -v

# Code quality
lint:  ## Run linter
	flake8 src/ tests/

format:  ## Format code
	black src/ tests/
	isort src/ tests/

format-check:  ## Check code formatting
	black --check src/ tests/
	isort --check-only src/ tests/

type-check:  ## Run type checker
	mypy src/dataiku_proxy/

# Cleaning
clean:  ## Clean build artifacts
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf htmlcov/
	rm -rf .coverage
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	find . -type d -name __pycache__ -delete
	find . -type f -name "*.pyc" -delete

# Building
build:  ## Build package
	python -m build

# Running
run:  ## Run the proxy server
	python scripts/run.py

run-dev:  ## Run with development settings
	python scripts/run.py --reload

# Development workflow
dev-setup: install-dev  ## Set up development environment
	@echo "Development environment ready!"
	@echo "Run 'make run-dev' to start the server with auto-reload"

check-all: format-check lint type-check test  ## Run all checks

# Docker (future)
docker-build:  ## Build Docker image
	docker build -t dataiku-proxy .

docker-run:  ## Run Docker container
	docker run -p 8000:8000 --env-file .env dataiku-proxy