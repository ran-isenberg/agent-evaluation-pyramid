# Agent Evaluation Pyramid

A sample agentic workflow built with [Strands Agents](https://strandsagents.com/) on Amazon Bedrock, tested with an agent evaluation pyramid of unit tests, component and trajectory evals, and end-to-end evals using [DeepEval](https://deepeval.com/) and pytest.

It is the companion code for the blog post *How to Test AI Agents: The Agent Evaluation Pyramid* on [ranthebuilder.cloud](https://ranthebuilder.cloud).

## The workflow

A support ticket triage workflow that mixes agentic nodes and code nodes:

```text
classify_ticket -> gate_has_order_id -> lookup_order -> gate_order_found -> draft_resolution
   (agentic)          (code)              (code)           (code)             (agentic)
                         |                                    |
                  ask customer for order ID            escalate to a human
```

- `classify_ticket` is a Strands agent that reads the customer's history, tags the ticket and returns a typed `Classification` through structured output.
- `draft_resolution` is a Strands agent that writes the reply from the ticket and the order data.
- The gates and the order lookup are plain Python.

The order system and helpdesk are in-memory fakes ([service/dal](service/dal)), so the only external dependency is Amazon Bedrock.

## The evaluation pyramid

| Layer | Question | What it covers | Grader | Command |
| --- | --- | --- | --- | --- |
| Unit | Does the plumbing hold? | Gates, routing, order lookup, tools, the judge's validation logic, the golden set schema | Code only, no model calls | `make unit` |
| Component | Did it get there the right way? | `draft_resolution` scored on its span (component-level), `classify_ticket` graded on its tool path and full Strands trace (trajectory) | Code checks and an LLM judge | `make component` |
| End-to-End | Did the task get done? | The whole workflow as a black box, 5 runs per case, at least 80% must pass | LLM judge (GEval) | `make e2e` |

Use the cheapest layer that catches the problem: a deterministic check before an LLM judge, component-level before trajectory, and trajectory before end-to-end.

## Project structure

```text
service/                 the workflow, no evaluation dependencies
  agents/                Strands agents, tools and prompts
  logic/                 workflow, agentic nodes and code gates
  dal/                   in-memory order system and helpdesk
  models/                Pydantic models: state, classification, config
tests/
  unit/                  no model calls, no AWS, runs on every PR
  component/             component-level and trajectory evals (Bedrock)
  e2e/                   end-to-end evals with repeats and a pass rate (Bedrock)
  evals/                 shared eval code
    judge.py             the LLM judge (DeepEvalBaseLLM on Bedrock, schema-validated replies)
    metrics.py           GEval metrics with fixed evaluation steps, trajectory metrics
    goldens.py           golden set loader and schema
    goldens/triage.json  the golden set
    traced.py            @observe spans and Strands instrumentation for the evals
```

The service code never imports DeepEval. The spans the evals grade are added in [tests/evals/traced.py](tests/evals/traced.py), so production code carries no evaluation dependency.

## Getting started

Requirements: Python 3.15+, [uv](https://docs.astral.sh/uv/) and, for the evals, AWS credentials with Amazon Bedrock access.

```bash
make dev    # install dependencies and pre-commit hooks
make unit   # unit layer, runs anywhere
```

The evals read your AWS credentials and `AWS_REGION` from the local environment. The models are set in code: the agent runs on Claude Sonnet 5.5 ([service/models/config.py](service/models/config.py)) and the judge on Claude Opus 5.5 ([tests/evals/config.py](tests/evals/config.py)).

```bash
export AWS_REGION=us-east-1
make component   # component-level and trajectory evals
make e2e         # end-to-end evals
make evals       # both
```

Evals run through `deepeval test run`, which captures the traces that `assert_test(golden=...)` grades. DeepEval telemetry is turned off for every eval run.

## The LLM judge

The judge is treated as a test asset:

1. It uses a different model than the agent (a [unit test](tests/unit/test_config.py) enforces it).
2. Its prompt is defined explicitly as GEval metrics with fixed `evaluation_steps` ([tests/evals/metrics.py](tests/evals/metrics.py)).
3. The code that runs it lives in the repo ([tests/evals/judge.py](tests/evals/judge.py)). Replies are validated against DeepEval's schema, a broken reply is retried, and a reply that never validates raises an error instead of becoming a score.
4. People review a sample of judge scores. Where they disagree with the judge, fix the steps. Any change to the judge's prompt or model is a new test, so re-baseline the thresholds.

## The golden set

[tests/evals/goldens/triage.json](tests/evals/goldens/triage.json) holds real or reduced scenarios with pinned inputs and the known correct answer. Each case states what it expects per node in `additional_metadata`: the category, the order ID, the expected route, forbidden tools and token and time baselines. The schema is validated in [tests/evals/goldens.py](tests/evals/goldens.py).

- Every case is reviewed by a person before it counts. Cases with `"review": "pending"` are not loaded.
- Start from real production failures and keep the set to 20 to 50 cases.
- Keep it balanced: tickets that should reach `draft_resolution` and tickets that must stop and ask the customer.
- The `baseline_tokens` and `baseline_seconds` values in this sample are placeholders. Record your own from a first run of your agent and model.

## Example thresholds

| Metric | Threshold |
| --- | --- |
| Code checks (category, order ID, tool order) | 1.0 (must pass) |
| LLM judge scores (resolution quality, correctness) | 0.5, raise to 0.7 once the judge is calibrated |
| Trajectory task completion / step efficiency | 0.7 / 0.5 |
| Repeat runs per case | 5 |
| Pass rate across repeats | 80% or higher |
| Tokens and time per node | Within 1.5x of the golden case baseline |
| Forbidden tool calls | 0 |

## CI

- [pr.yml](.github/workflows/pr.yml) runs pre-commit, linting, mypy, complexity checks and the unit layer on every PR, with no AWS credentials.
- [evals.yml](.github/workflows/evals.yml) runs the component and end-to-end evals on demand and nightly. It assumes an AWS role through GitHub OIDC (`AWS_ROLE_ARN` secret).

## Make targets

| Target | What it does |
| --- | --- |
| `make dev` | Install dependencies and pre-commit hooks |
| `make format` / `make format-fix` | Ruff lint with fixes / Ruff format |
| `make lint` | Ruff and mypy |
| `make complex` | Radon and xenon complexity checks |
| `make pre-commit` | Run all pre-commit hooks |
| `make unit` | Unit layer with coverage |
| `make component` | Component-level and trajectory evals (Bedrock) |
| `make e2e` | End-to-end evals (Bedrock) |
| `make evals` | Component and end-to-end evals |
| `make pr` | Full local gate without Bedrock: format, pre-commit, complexity, lint, unit |
| `make update-deps` | Upgrade dependencies and pre-commit hooks |

## License

[MIT](LICENSE)
