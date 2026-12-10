.PHONY: dev format format-fix lint complex pre-commit unit component e2e evals pr update-deps

# use the project .venv even when another virtualenv is active
unexport VIRTUAL_ENV

# evals call Amazon Bedrock and cost money, telemetry is off for every eval run
DEEPEVAL := DEEPEVAL_TELEMETRY_OPT_OUT=YES uv run deepeval test run

dev:
	uv sync
	uv run pre-commit install

format:
	uv run ruff check . --fix

format-fix:
	uv run ruff format .

lint: format
	uv run mypy --pretty service tests

complex:
	uv run radon cc -e 'tests/*,.venv/*' .
	uv run xenon --max-absolute B --max-modules A --max-average A -e 'tests/*,.venv/*' .

pre-commit:
	uv run pre-commit run -a --show-diff-on-failure

unit:
	uv run pytest tests/unit --cov-config=.coveragerc --cov=service --cov-report xml

component:
	$(DEEPEVAL) tests/component

e2e:
	$(DEEPEVAL) tests/e2e

evals: component e2e

pr: format pre-commit complex lint unit

update-deps:
	uv lock --upgrade
	uv sync
	uv run pre-commit autoupdate
