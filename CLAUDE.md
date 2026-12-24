## CLAUDE.md

Guidance for Claude Code in this repository.

### Project

A sample Strands Agents workflow on Amazon Bedrock with an agent evaluation pyramid: unit tests,
component and trajectory evals, and end-to-end evals with DeepEval and pytest.

- **Runtime:** Python `>=3.14` (AgentCore code deploy supports up to 3.14), managed with `uv`. **Agents:** Strands Agents. **Evals:** DeepEval. **Deploy:** AWS CDK to Amazon Bedrock AgentCore Runtime.

### Layout

- [service/](service/) — the workflow: `agents/` (Strands agents, tools, prompts), `logic/` (nodes, gates,
  workflow), `dal/` (in-memory fakes), `models/` (Pydantic), `runtime/` (AgentCore entrypoint). Never import DeepEval here.
- [cdk/agent_eval/](cdk/agent_eval/) and [app.py](app.py) — the CDK stack for AgentCore Runtime.
- [tests/unit/](tests/unit/) — no model calls, no AWS.
- [tests/component/](tests/component/) and [tests/e2e/](tests/e2e/) — evals that call Bedrock.
- [tests/evals/](tests/evals/) — judge, metrics, golden set and tracing shared by the evals, plus the judge
  baseline, calibration, result recording and the golden health report.

### Rules

- Drive everything through the Makefile (`make unit`, `make lint`, `make pr`, ...).
- `make component`, `make e2e`, `make e2e-agentcore`, `make evals` and `make pr` call Amazon Bedrock and cost money. `make deploy` creates AWS resources; never run it or `make destroy` without being asked. Don't run
  them without a clear reason; `make unit` and `make lint` are safe to run anytime.
- Put a test at the cheapest layer that catches the problem: code check before LLM judge,
  component-level before trajectory, trajectory before end-to-end.
- The judge model must differ from the agent model, and should come from a different model family.
  A same-family judge needs a written reason in `SAME_FAMILY_JUDGE_REASON`.
- Any change to a judge prompt, metric steps or judge model is a new test: `test_judge_baseline` fails
  until you run `make calibrate-judge` and `make judge-baseline`. Say so in the PR.
- Never raise a judge threshold above 0.5 without a calibrated baseline (at least 85% agreement on human
  passes and, separately, on human fails). Never tune the judge on the holdout labels.
- Golden cases need human review: new or changed cases start as `"review": "pending"`. `regression.json` is
  the complete set. `representative.json` lists the IDs of the small mix that gates the pipeline: positive cases, negative
  cases that must exit early and cases that failed before. Evals run the representative suite unless `EVAL_SUITE=regression`.
- End-to-end runs are fixed at 5 with a gate of at least 4 passes. Grade with code first; use the judge
  only for what code cannot check. Every trial starts from fresh state: `reset_fakes()` locally, a new runtime session on AgentCore (`EVAL_TARGET=agentcore`).
- Use `make golden-health` to find dead, saturated, flaky, drifting, regressed, stale or rotted cases.
- Verify before claiming done: run `make pr` and report real output.
