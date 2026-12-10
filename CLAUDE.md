## CLAUDE.md

Guidance for Claude Code in this repository.

### Project

A sample Strands Agents workflow on Amazon Bedrock with an agent evaluation pyramid: unit tests,
component and trajectory evals, and end-to-end evals with DeepEval and pytest.

- **Runtime:** Python `>=3.15`, managed with `uv`. **Agents:** Strands Agents. **Evals:** DeepEval.

### Layout

- [service/](service/) — the workflow: `agents/` (Strands agents, tools, prompts), `logic/` (nodes, gates,
  workflow), `dal/` (in-memory fakes), `models/` (Pydantic). Never import DeepEval here.
- [tests/unit/](tests/unit/) — no model calls, no AWS.
- [tests/component/](tests/component/) and [tests/e2e/](tests/e2e/) — evals that call Bedrock.
- [tests/evals/](tests/evals/) — judge, metrics, golden set and tracing shared by the evals.

### Rules

- Drive everything through the Makefile (`make unit`, `make lint`, `make pr`, ...).
- `make component`, `make e2e` and `make evals` call Amazon Bedrock and cost money. Don't run them
  without a clear reason; `make pr` and `make unit` are safe to run anytime.
- Put a test at the cheapest layer that catches the problem: code check before LLM judge,
  component-level before trajectory, trajectory before end-to-end.
- The judge model must differ from the agent model. Any change to a judge prompt, metric steps or judge
  model is a new test: re-baseline the thresholds and say so in the PR.
- Golden cases need human review: new cases start as `"review": "pending"`.
- Verify before claiming done: run `make pr` and report real output.
