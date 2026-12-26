.PHONY: sync format-check lint typecheck test coverage check examples

sync:
	uv sync --locked

format-check:
	uv run --locked ruff format --check .

lint:
	uv run --locked ruff check .

typecheck:
	uv run --locked mypy src tests evaluations

test:
	uv run --locked pytest -m unit -v
	uv run --locked pytest -m graph -v
	uv run --locked pytest -m integration -v
	uv run --locked pytest -q

coverage:
	uv run --locked pytest --disable-socket --cov=agent_testing_demo --cov-report=term-missing --cov-report=xml --cov-report=html --cov-fail-under=85

check: sync format-check lint typecheck test coverage

examples:
	@set -e; for name in successful_lookup unauthorized_tool invalid_output retry_success retry_failure approval_workflow duplicate_protection; do \
		echo "== $$name =="; \
		uv run --locked python "examples/$$name.py"; \
		uv run --locked python -m agent_testing_demo.cli "$$name"; \
	done
