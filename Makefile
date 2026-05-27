.PHONY: install lint format test test-unit test-integration check clean

install:
	pip install -e ".[dev]"

lint:
	ruff check src/ tests/
	mypy src/ --ignore-missing-imports

format:
	ruff format src/ tests/

test:
	pytest tests/ -v

test-unit:
	pytest tests/ -m unit -v

test-integration:
	pytest tests/ -m integration -v

check: lint test
	@echo "=== 全部检查通过 ==="

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache .mypy_cache htmlcov .coverage
