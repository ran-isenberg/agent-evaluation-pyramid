.PHONY: dev format format-fix lint complex pre-commit unit component e2e evals pr update-deps build-agent synth deploy e2e-agentcore destroy calibrate-judge calibrate-judge-holdout judge-baseline golden-health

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
	uv run radon cc -e 'tests/*,.venv/*,build/*,cdk.out/*' .
	uv run xenon --max-absolute B --max-modules A --max-average A -e 'tests/*,.venv/*,build/*,cdk.out/*' .

pre-commit:
	uv run pre-commit run -a --show-diff-on-failure

unit:
	uv run pytest tests/unit --cov-config=.coveragerc --cov=service --cov-report xml

component:
	$(DEEPEVAL) tests/component

e2e:
	$(DEEPEVAL) tests/e2e

evals: component e2e

# evals run last, so a cheaper failure stops the gate before Bedrock is called
pr: format pre-commit complex lint unit evals

# judge calibration calls the judge on Amazon Bedrock and costs money. THRESHOLD=0.7 tests a raised threshold
CALIBRATE := DEEPEVAL_TELEMETRY_OPT_OUT=YES uv run python -m tests.evals.calibration $(if $(THRESHOLD),--threshold $(THRESHOLD))

calibrate-judge:
	$(CALIBRATE) --split dev

# allowed once per judge fingerprint
calibrate-judge-holdout:
	$(CALIBRATE) --split holdout

judge-baseline:
	uv run python -m tests.evals.baseline

golden-health:
	uv run python -m tests.evals.golden_health

# the AgentCore Runtime code artifact: runtime dependencies for Linux ARM64 and Python 3.14, the service package,
# and the entrypoint at the root
AGENT_DIR := build/agent

build-agent:
	rm -rf $(AGENT_DIR)
	mkdir -p $(AGENT_DIR)
	uv export --quiet --frozen --no-hashes --no-emit-project --no-default-groups --group runtime -o build/requirements.txt
	uv pip install --quiet --target $(AGENT_DIR) --python-platform aarch64-manylinux2014 --python-version 3.14 \
		--only-binary=:all: -r build/requirements.txt
	cp -R service $(AGENT_DIR)/service
	cp service/runtime/main.py $(AGENT_DIR)/main.py
	find $(AGENT_DIR) -name '__pycache__' -type d -prune -exec rm -rf {} +

synth: build-agent
	cdk synth

# creates AWS resources that cost money while sessions run: run `make destroy` when you are done
deploy: build-agent
	cdk deploy --require-approval never

# end-to-end evals against the deployed runtime, which costs money (Bedrock, AgentCore)
e2e-agentcore:
	EVAL_TARGET=agentcore $(DEEPEVAL) tests/e2e

destroy:
	cdk destroy --force

update-deps:
	uv lock --upgrade
	uv sync
	uv run pre-commit autoupdate
