# Agent Evaluation Pyramid (Python)

[![license](https://img.shields.io/github/license/ran-isenberg/agent-evaluation-pyramid)](https://github.com/ran-isenberg/agent-evaluation-pyramid/blob/main/LICENSE)
![PythonSupport](https://img.shields.io/static/v1?label=python&message=3.14&color=blue?style=flat-square&logo=python)
![github-star-badge](https://img.shields.io/github/stars/ran-isenberg/agent-evaluation-pyramid.svg?style=social)
![issues](https://img.shields.io/github/issues/ran-isenberg/agent-evaluation-pyramid)

This project provides a working, open source agentic workflow built with [Strands Agents](https://strandsagents.com/) on Amazon Bedrock and deployed to [Amazon Bedrock AgentCore Runtime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agents-tools-runtime.html) with AWS CDK, tested with an agent evaluation pyramid: unit tests, component and trajectory evals, and end-to-end evals using [DeepEval](https://deepeval.com/) and pytest.

This project can serve as a blueprint for testing your own AI agents - the workflow, the LLM judge, the golden set and the three test layers are covered.

**[Blogs website](https://ranthebuilder.cloud/)**
> **Contact details | mailto:ran.isenberg@ranthebuilder.cloud**

[![Twitter Follow](https://img.shields.io/twitter/follow/IsenbergRan?label=Follow&style=social)](https://twitter.com/RanBuilder)
[![Website](https://img.shields.io/badge/Website-www.ranthebuilder.cloud-blue)](https://ranthebuilder.cloud/)

## Concepts

This is the companion code for the blog post *How to Test AI Agents: The Agent Evaluation Pyramid* on [ranthebuilder.cloud](https://ranthebuilder.cloud/). The post covers the guidelines, and this repository implements them.

## Getting Started

Make sure you have Python 3.14+ and [uv](https://docs.astral.sh/uv/) installed. The unit tests need nothing else:

```bash
make dev    # install dependencies and pre-commit hooks
make unit   # unit layer, runs anywhere
```

The evals call Amazon Bedrock and cost money. They need AWS credentials with Amazon Bedrock access, and they read the credentials and `AWS_REGION` from your local environment:

```bash
export AWS_REGION=us-east-1
make component   # component-level and trajectory evals
make e2e         # end-to-end evals
make evals       # both
```

The models are set in code: the agent runs on Claude Sonnet 5.5 ([service/models/config.py](service/models/config.py)) and the judge on OpenAI GPT-6.3 Astra, a different model family ([tests/evals/config.py](tests/evals/config.py)).

You can also run `make pr` to run all checks, file formatters and every test layer. The evals run last, so a failing check or unit test stops the run before Bedrock is called.

### Deploy to Amazon Bedrock AgentCore Runtime

The workflow also runs on [AgentCore Runtime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agents-tools-runtime.html), deployed with AWS CDK as a direct code artifact (no container). You need [Node.js](https://nodejs.org/) and the CDK CLI (`npm install -g aws-cdk`), a [bootstrapped](https://docs.aws.amazon.com/cdk/v2/guide/bootstrapping.html) account, and Bedrock model access to Claude Sonnet 5.5 in your Region. A deployed runtime costs money while sessions run, so destroy it when you are done:

```bash
export AWS_REGION=us-east-1
make deploy          # build the artifact and deploy the stack
make e2e-agentcore   # the end-to-end evals against the deployed runtime
make destroy
```

`make deploy` runs `make build-agent`, which installs the runtime dependencies for Linux ARM64 and Python 3.14 into `build/agent`, copies the `service` package and puts the entrypoint, [service/runtime/main.py](service/runtime/main.py), at the root of the artifact. The stack ([cdk/agent_eval/](cdk/agent_eval/)) creates the runtime with tracing on, and a role that can invoke only the agent's model. AgentCore code deploy supports Python up to 3.14, which is why the whole project uses 3.14. For runtime traces in CloudWatch, turn on [CloudWatch Transaction Search](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/observability-configure.html) once per account.

Every eval result is appended to `.eval-results/results.jsonl`, so `make golden-health` can report on each golden case over time. Eval targets run the small representative suite by default. Add `EVAL_SUITE=regression` to run the complete golden set, for example `make e2e EVAL_SUITE=regression`.

## **The Problem**

Testing an AI agent is not like testing regular code. The same input can produce a different answer on every run, and you need to figure out many questions:

* What can you still test with plain unit tests, and what needs a model call?
* When is a code check enough, and when do you need an LLM judge?
* How do you check that the agent took the right path, and not only that its answer looks right?
* How do you trust the judge that grades your agent?
* Where do test cases come from, and who decides what a correct answer is?
* What does "passing" mean when results change between runs?
* Does a pass rate on your test cases tell you anything about production?
* How do you keep test cases from quietly going bad over time?

## **The Solution**

This project answers these questions with one small workflow and three layers of tests. Use the cheapest layer that catches the problem: a deterministic check before an LLM judge, component-level before trajectory, and trajectory before end-to-end.

### Strands Workflow - Support Ticket Triage

A support ticket triage workflow that mixes agentic nodes and code nodes:

```mermaid
flowchart LR
    TICKET((Support<br/>ticket)) --> CLASSIFY["classify_ticket<br/>Strands agent"]
    CLASSIFY --> SCOPE{"gate_in_scope<br/>code"}
    SCOPE -- order ticket --> HAS_ID{"gate_has_order_id<br/>code"}
    SCOPE -- not an order ticket --> HANDOFF["Hand off to<br/>another team"]
    HAS_ID -- order ID --> LOOKUP["lookup_order<br/>code"]
    HAS_ID -- no order ID --> ASK["Ask the customer<br/>for the order ID"]
    LOOKUP --> FOUND{"gate_order_found<br/>code"}
    FOUND -- found --> DRAFT["draft_resolution<br/>Strands agent"]
    FOUND -- not found --> ESCALATE["Escalate to<br/>a support engineer"]
    CLASSIFY -.-> BEDROCK["Amazon Bedrock<br/>Claude Sonnet 5.5"]
    DRAFT -.-> BEDROCK

    classDef client fill:#232F3E,stroke:#232F3E,color:#fff
    classDef agent fill:#8C4FFF,stroke:#5A30B5,color:#fff
    classDef code fill:#ED7100,stroke:#B35500,color:#1b1b1b
    classDef model fill:#01A88D,stroke:#017A66,color:#1b1b1b
    class TICKET,HANDOFF,ASK,ESCALATE client
    class CLASSIFY,DRAFT agent
    class SCOPE,HAS_ID,LOOKUP,FOUND code
    class BEDROCK model
```

* `classify_ticket` is a Strands agent that reads the customer's history, tags the ticket and returns a typed `Classification` through structured output.
* `draft_resolution` is a Strands agent that writes the reply from the ticket and the order data.
* The gates and the order lookup are plain Python. `gate_in_scope` hands tickets that are not about orders to another team, `gate_has_order_id` asks the customer for a missing order ID, and `gate_order_found` escalates an unknown order.
* The workflow returns a `TriageOutcome`: the exit it took (`hand_off`, `ask_customer`, `escalate` or `draft_resolution`) and the reply. Code grades the exit, and the judge only grades the drafted reply.
* The order system and helpdesk are in-memory fakes ([service/dal](service/dal)), so the only external dependency is Amazon Bedrock.

### The Evaluation Pyramid

| Layer | Question | What it covers | Grader | Command |
| --- | --- | --- | --- | --- |
| Unit | Does the plumbing hold? | Gates, routing, order lookup, tools, the judge's validation logic, the golden set schema | Code only, no model calls | `make unit` |
| Component | Did it get there the right way? | `draft_resolution` scored on its span (component-level), `classify_ticket` graded on its tool path and full Strands trace (trajectory) | Code checks and an LLM judge | `make component` |
| End-to-End | Did the task get done? | The whole workflow as a black box, 5 runs per case from fresh state, at least 4 of 5 must pass, locally or on the deployed AgentCore Runtime | Code checks the exit, LLM judge (GEval) only for drafted replies | `make e2e`, `make e2e-agentcore` |

Evals run through `deepeval test run`, which captures the traces that `assert_test(golden=...)` grades. DeepEval telemetry is turned off for every eval run.

#### Where each layer runs

The unit and component layers always run in this process: the component evals need the Strands spans that [tests/evals/traced.py](tests/evals/traced.py) adds, and the fakes they reset. The end-to-end layer treats the workflow as a black box, so it can run anywhere ([tests/evals/targets.py](tests/evals/targets.py)):

* `EVAL_TARGET=local` (the default, `make e2e`): the workflow runs here, and every trial calls `reset_fakes()`.
* `EVAL_TARGET=agentcore` (`make e2e-agentcore`): every trial calls `invoke_agent_runtime` on the deployed runtime with a new session ID. AgentCore runs each session in its own microVM, so no trial sees what an earlier one wrote. The runtime returns the same `TriageOutcome`, so the code grader and the LLM judge do not change. The runtime ARN comes from `AGENT_RUNTIME_ARN` or from the `AgentRuntimeArn` output of the deployed stack.

Deployed trials are recorded under their own test name (`e2e_trial_agentcore`), so `make golden-health` never mixes the local and the deployed history. A case that passes locally and fails on the runtime points at the deployment (packaging, permissions, model access) rather than the agent.

### **Features**

* Strands Agents workflow that mixes agentic nodes with plain Python gates, with a recommended file structure.
* Typed agent output with Pydantic and Strands structured output.
* Unit tests that need no model calls and no AWS account.
* Component-level evals that score a single node, with pinned inputs.
* Trajectory evals that grade the tools the agent called, their order and the full Strands trace.
* End-to-end evals with a fixed number of runs, a gate written as a count (at least 4 of 5) and pass@k / pass^k reporting.
* End-to-end grading by code first: the workflow's exit is checked by code, and the LLM judge only grades the drafted reply.
* Trial isolation: every trial starts from fresh fake state, and the fakes hand out copies so no run can change what the next run sees.
* LLM judge that uses a different model than the agent, with fixed evaluation steps and schema-validated replies. A judge from the agent's own model family needs a written reason.
* Judge fingerprint and baseline: any change to the judge model or its evaluation steps fails a unit test until the judge is re-calibrated and re-baselined.
* Judge calibration against human labels, with agreement counted separately on passes and fails, and held-out labels that are used once per judge.
* Two golden suites: a complete regression suite to run from time to time, and a small representative selection from it that gates the pipeline.
* Golden set with a validated schema, an owner, a source, a review date and a human review status for every case.
* Golden set health report that flags dead, saturated, flaky, drifting, regressed, stale and rotted cases from the recorded eval history.
* Token and time limits, and forbidden tools, for every golden case.
* Service code with no evaluation dependency: it never imports DeepEval.
* Deployment to Amazon Bedrock AgentCore Runtime with AWS CDK (direct code deploy, Python 3.14, tracing on), and end-to-end evals that run against the deployed runtime with the same golden set and graders.
* Makefile for simple developer experience, with python linters, type checks, complexity checks and style formatters.

## Project Structure

```text
service/                 the workflow, no evaluation dependencies
  agents/                Strands agents, tools and prompts
  logic/                 workflow, agentic nodes and code gates
  dal/                   in-memory order system and helpdesk
  models/                Pydantic models: state, classification, config
  runtime/               AgentCore Runtime entrypoint (main.py), request handler and tracing setup
cdk/agent_eval/          the CDK stack: AgentCore Runtime, its role and the runtime ARN output
app.py, cdk.json         the CDK app
tests/
  unit/                  no model calls, no AWS, runs on every PR
  component/             component-level and trajectory evals (Bedrock)
  e2e/                   end-to-end evals with repeats and a pass rate (Bedrock)
  evals/                 shared eval code
    config.py            the judge model and the same-family rule
    baseline.py          the judge fingerprint and its recorded baseline (judge_baseline.json)
    calibration.py       judge vs human labels, per-class agreement, one-time holdout
    calibration/         human labels (labels.json) and the holdout log
    judge.py             the LLM judge (DeepEvalBaseLLM on Bedrock, schema-validated replies)
    metrics.py           GEval metrics with fixed evaluation steps, trajectory metrics
    goldens.py           golden set loader and schema
    goldens/             the golden set: regression.json and representative.json
    results.py           every eval result, appended to .eval-results/results.jsonl
    recording.py         the pytest hook that records each eval test's outcome
    golden_health.py     the per-case golden set health report
    targets.py           where the end-to-end layer runs: locally or on the deployed AgentCore Runtime
    traced.py            @observe spans and Strands instrumentation for the evals
```

The spans the evals grade are added in [tests/evals/traced.py](tests/evals/traced.py), so production code carries no evaluation dependency.

## Agent Evaluation Best Practices

### The LLM Judge

The judge is treated as a test asset:

1. **A different model, ideally a different family.** The judge must not be the agent's model, and a [unit test](tests/unit/test_config.py) enforces it. A model can recognize its own outputs and rate them higher ([Panickssery et al., NeurIPS 2024](https://arxiv.org/abs/2404.13076)), and models from the same family likely share that bias, so prefer a judge from a different family. The family is read from the Bedrock model ID (`global.anthropic.claude-opus-5-5` is `anthropic`). A judge from the agent's family needs a written reason in `SAME_FAMILY_JUDGE_REASON` ([tests/evals/config.py](tests/evals/config.py)), or the unit test fails. This sample judges a Claude Sonnet agent with OpenAI GPT-6.3 Astra, both on Amazon Bedrock. Use any strong model from another family that supports the Converse API.
2. **The strongest judge you can afford.** Judge calls are far fewer than agent calls, so a judge larger than the agent is usually worth it.
3. **An explicit prompt.** GEval metrics with fixed `evaluation_steps` ([tests/evals/metrics.py](tests/evals/metrics.py)).
4. **Its code lives in the repo** ([tests/evals/judge.py](tests/evals/judge.py)). Replies are validated against DeepEval's schema, a broken reply is retried, and a reply that never validates raises an error instead of becoming a score.
5. **Known biases.** Besides self-preference, judges tend to favor longer answers and the answer shown first. Keep the evaluation steps explicit about what a good answer is, so length alone cannot win, and judge one reply at a time. The judge is also non-deterministic, so the end-to-end loop repeats the judge together with the agent in every trial.
6. **Pinned, with a baseline.** The judge's fingerprint is a hash of its model ID and every metric's name, evaluation steps and inputs ([tests/evals/baseline.py](tests/evals/baseline.py)). It is recorded in [judge_baseline.json](tests/evals/judge_baseline.json), and a [unit test](tests/unit/test_judge_baseline.py) fails when the judge no longer matches. Any change to the judge's prompt or model is a new test: re-calibrate it, then run `make judge-baseline`. Every eval result also carries the fingerprint, so the golden health report can tell a judge change from an agent change.

### Judge Calibration

Before the judge's threshold goes above 0.5, it must be calibrated, and a [unit test](tests/unit/test_judge_baseline.py) refuses a raised threshold without it:

* **Labels:** a human expert labels 30 to 50 real agent outputs as pass or fail, about half of each, in [labels.json](tests/evals/calibration/labels.json). The labels shipped here are 8 examples of the format, not real data. Replace them with your own. Have a second person label a subset: if the two humans disagree often, the rubric is ambiguous and no judge can match it.
* **Calibrated means** the judge agrees with the human on at least 85% of the human passes and, separately, on at least 85% of the human fails, with at least 15 labels of each ([tests/evals/calibration.py](tests/evals/calibration.py)). Raise the target when a wrong answer is costly. The two are counted separately because a judge that passes everything still shows high overall agreement when failures are rare. This is a starting point: agreeing on 22 of 25 is 88%, but the 95% confidence interval reaches down to about 69%, so keep adding labels over time.
* **Tune on dev:** run `make calibrate-judge`, then fix the evaluation steps where the judge disagrees with the human. A calibrated dev run is enough for the default 0.5 threshold.
* **Holdout, only to raise the threshold:** the judge's 0 to 1 score becomes a pass or a fail at your threshold, so a raised threshold needs its own check. Label a fresh batch of the same size with `"split": "holdout"` and run `make calibrate-judge-holdout THRESHOLD=0.7`. It is allowed once per judge fingerprint and logged in `holdout_log.jsonl`, and a passing run marks the baseline as calibrated.

### Two Golden Suites

The golden set has two suites with different jobs ([tests/evals/goldens/](tests/evals/goldens/)):

* **Regression** ([regression.json](tests/evals/goldens/regression.json)): the complete golden set. It costs more, so run it from time to time: on a schedule, before a release or when you swap the model. It shows how each case changes over time, how one model compares with another, and where the golden set needs refining. Start with 20 to 50 cases drawn from real failures and let it grow.
* **Representative** ([representative.json](tests/evals/goldens/representative.json)): a small selection from the complete set, listed by case ID. It gates the pipeline at a low cost, and it is the default for every eval target. Pick a few cases from every category you see in production: positive cases that should end in a good reply, negative cases that must exit early and cases that failed before. Here the negatives are tickets that are not about orders (`hand_off`), tickets without enough information (`ask_customer`) and unknown orders (`escalate`). Without them, an agent that drafts a reply for everything still scores well.

When the regression suite catches a failure that the gate missed, add that case's ID to `representative.json`. The representative suite is a hand-picked mix, so its pass rate is a gate, not an estimate of the production success rate.

Each case states what it expects per node in `additional_metadata`: the category, the order ID, the expected route and exit, forbidden tools and token and time baselines. It also records who owns it (`owner`), where it came from (`source`), when it was last reviewed (`last_reviewed`) and a hash of the order data it relies on (`fixture_hash`). The schema is validated in [tests/evals/goldens.py](tests/evals/goldens.py).

* Every case is reviewed by a person before it counts. Cases with `"review": "pending"` are not loaded. A changed case goes back to `pending`.
* The cases in this sample are examples. Their `source` says so: replace them with your own tickets.
* `baseline_tokens` is the median of 5 `classify_ticket` runs per case, rounded to the nearest 100, and a run may use up to 1.5 times that. Measure it again when the agent's model, prompt or tools change. `baseline_seconds` is still a placeholder: record your own.

### Golden Set Health

A suite can look fine on average while single cases have gone bad, so the health report looks at every case. Every eval result is appended to `.eval-results/results.jsonl` ([tests/evals/results.py](tests/evals/results.py)) with the case, the test, the outcome, the judge score, the agent model and the judge fingerprint. Set `EVAL_RESULTS_FILE` to keep the history somewhere your CI keeps between runs. `make golden-health` ([tests/evals/golden_health.py](tests/evals/golden_health.py)) flags each case:

| Flag | Meaning | What to do |
| --- | --- | --- |
| `dead` | Fails every recent run | Check the task, its reference answer and the grader before blaming the agent |
| `saturated` | A case outside the representative suite that passes every run | Keep it as a guard, and write a harder one |
| `flaky` | Passes only sometimes | A prompt to look, not a gate: some flakiness is normal for a healthy agent. Look for non-determinism or an ambiguous expected answer |
| `drifting` | The judge score keeps falling, even while it still passes | Find out what changed before it starts failing |
| `regressed` | The pass rate dropped after the agent model or the judge changed | Compare the runs before and after the change |
| `errors` | A run errored, for example the judge never returned a valid reply | Errors are never counted as scores: fix the cause |
| `stale` | Nobody reviewed the case in the last 90 days | Re-review it and update `last_reviewed` |
| `rotted` | The order data the case relies on changed since it was reviewed | Re-review it and update `fixture_hash` |
| `no-data` | The case never ran | Run the evals |

Run it weekly, and review the whole set quarterly. `python -m tests.evals.golden_health --strict` exits with an error when an approved case is `dead`, `regressed`, `stale` or `rotted`.

### Repeat Runs and Pass Rates

The same input can produce a different result on every run, so each end-to-end case runs a fixed number of times and the gate is written as a count: **at least 4 of 5 runs must pass** ([tests/e2e/test_triage_workflow.py](tests/e2e/test_triage_workflow.py)). A percentage over a varying number of runs is ambiguous: "80% of 3 to 5 runs" means 3 of 3, 4 of 4 or 4 of 5. An agent that succeeds 90% of the time passes 3 of 3 runs only 73% of the time, but at least 4 of 5 runs 92% of the time.

The gate is per case, and that adds up. With 12 cases that each pass 92% of the time, the whole suite is green only about 36% of the time. Flaky flags do not fix that: at 90% per run, about 4 in 10 cases show at least one failed run in five, so a healthy agent flags about five flaky cases out of twelve. Use a suite-level rule instead: **rerun only the cases that failed the gate, once, and fail the build only when the same case fails twice.** That cuts the false red rate of a 12-case suite from about 64% to about 8%. A case that really passes only 70% of its runs fails twice in about one build of five, so it still shows up within a few runs, and the suite pass rate over time shows the trend. This repository documents the rule and does not automate it: rerun the failed tests once in your CI.

Each case also reports pass@k, where at least one of the k runs passed, and pass^k, where all k runs passed. When one good answer is enough, pass@k is the right lens. A customer-facing agent has to be right every time, so look at pass^k.

### End-to-End Grading and Trial Isolation

* **Code first.** The workflow returns a structured `TriageOutcome`, so the end-to-end test checks the exit it took with code. The `hand_off`, `ask_customer` and `escalate` exits reply with fixed text, so code grades them completely. The LLM judge only grades the reply that `draft_resolution` wrote, through DeepEval's `assert_test` ([tests/evals/grading.py](tests/evals/grading.py)), so every judged trial shows up in DeepEval's test run report (and Confident AI, if you use it). The count gate stays in our own test, because `assert_test` raises on the first failing run: the helper turns a failed assertion into a result and keeps the score, and a judge that never returns a valid reply still raises as an error. When an outcome is verifiable, grade it with code, even end to end. An agent that fixes bugs, for example, is best graded by running the bug's fail-to-pass tests.
* **One trial at a time.** `grade_reply` keeps the judge score in a class variable ([tests/evals/metrics.py](tests/evals/metrics.py)), because `assert_test` grades a copy of the metric. That is safe while trials run one after another. If you run trials in parallel, collect the scores another way.
* **Fresh state for every trial.** Every trial calls `reset_fakes()` before it runs, and every eval test starts and ends with fresh fakes. The fakes hand out copies of their data, so no run can change what the next run sees. With a real system, give every trial its own fresh environment that cannot reach the answer, for example a fresh clone that cannot reach the fix commit.

### Example Thresholds

| Metric | Threshold |
| --- | --- |
| Code checks (category, order ID, tool order, end-to-end exit) | 1.0 (must pass) |
| LLM judge scores (resolution quality, correctness) | 0.5, raise to 0.7 only once the judge is calibrated |
| Trajectory task completion / step efficiency | 0.5 |
| End-to-end runs per case | 5, fixed |
| End-to-end gate | At least 4 of 5 runs pass |
| Suite-level rule | Rerun failed cases once, fail only if the same case fails twice |
| Judge calibration | At least 85% agreement on human passes and, separately, on human fails |
| Tokens and time per node | Within 1.5x of the golden case baseline |
| Forbidden tool calls | 0 |

## Production Monitoring

The golden suites gate changes before they ship. Once the agent runs on AgentCore Runtime, [Amazon Bedrock AgentCore Evaluations](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/evaluations.html) can score a sample of live sessions from their traces, with results in CloudWatch. That is outside this repository, but it closes the loop: failures that production monitoring catches become the next golden cases.

## Cost, CI and Model Swaps

Component and end-to-end evals call Amazon Bedrock: the agent runs 5 times per end-to-end case, and the judge runs on top of that. The trajectory metrics read the full trace, so they cost the most per case. Run each layer where it pays off:

| When | What |
| --- | --- |
| Every commit | `make unit` (no model calls) |
| Before you open a pull request | `make pr`: every check, then the component and end-to-end evals on the representative suite, run locally with your AWS credentials, as the gate |
| On a schedule, and before a release | `make evals EVAL_SUITE=regression`, then `make golden-health` |
| After a deployment | `make e2e-agentcore` on the representative suite, to check the deployed runtime |
| When the judge changes | `make calibrate-judge`, then `make judge-baseline`, plus the holdout run if you raised the threshold |
| When the agent model changes | Run `make evals EVAL_SUITE=regression` against the candidate model and compare pass rate, tokens and cost per case with the last results |

The agent model is one constant ([service/models/config.py](service/models/config.py)), and every result records it, so `golden-health` flags a `regressed` case after a model swap.

The tools in this sample are fakes ([service/dal/](service/dal/)), so the model is the only source of non-determinism, and no eval can touch a real system. The write tools, such as `issue_refund`, are listed as forbidden for the read-only node.

The component test and the trajectory test of `classify_ticket` each run the agent once. Combine them if you need to save cost.

## Versions

The sample is tested with Python 3.14, Strands Agents 1.69, DeepEval 4.3.7, bedrock-agentcore 1.30 and AWS CDK 2.279 (see [pyproject.toml](pyproject.toml)). The evals have not been run against your Bedrock account: expect to adjust the baselines, thresholds and model IDs.

## Make Targets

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
| `make evals` | Component and end-to-end evals (Bedrock) |
| `make evals EVAL_SUITE=regression` | Any eval target on the complete golden set. The default is the representative suite |
| `make calibrate-judge` | Judge vs human labels on the dev split (Bedrock). `THRESHOLD=0.7` tests a raised threshold |
| `make calibrate-judge-holdout` | The final judge check on the held-out labels, once per judge (Bedrock) |
| `make judge-baseline` | Record the current judge as the baseline after a judge change |
| `make build-agent` | Build the AgentCore Runtime code artifact in `build/agent` |
| `make synth` | Build the artifact and synthesize the CDK stack |
| `make deploy` | Build and deploy to AgentCore Runtime |
| `make e2e-agentcore` | End-to-end evals against the deployed runtime (Bedrock, AgentCore) |
| `make destroy` | Delete the stack |
| `make golden-health` | Per-case golden set health from the recorded eval history |
| `make pr` | Full local gate with every test layer: format, pre-commit, complexity, lint, unit, component and end-to-end evals (Bedrock) |
| `make update-deps` | Upgrade dependencies and pre-commit hooks |

## CI/CD Pipelines

* [pr.yml](.github/workflows/pr.yml) runs pre-commit, linting, mypy, complexity checks and the unit layer on every PR, with no AWS credentials. Nothing is deployed after a merge, so there is no main branch workflow.
* The evals are not part of CI: they call Amazon Bedrock and cost money, so run them locally with `make pr` before you open a PR, with your own AWS credentials. To run them in CI, add a workflow that assumes an AWS role through GitHub OIDC (an `AWS_ROLE_ARN` secret) and runs `make evals`, and keep `.eval-results` between runs, for example with the GitHub Actions cache, so `make golden-health` sees the history.

## Code Contributions

Code contributions are welcomed. Open an issue or a pull request, and run `make lint` and `make unit` before you push.

## Code of Conduct

Read our code of conduct [here.](https://github.com/ran-isenberg/aws-lambda-handler-cookbook/blob/main/CODE_OF_CONDUCT.md)

## Connect

* Email: ran.isenberg@ranthebuilder.cloud
* Blog: https://ranthebuilder.cloud/
* Bluesky: [@ranthebuilder.cloud](https://bsky.app/profile/ranthebuilder.cloud)
* X: [@RanBuilder](https://twitter.com/RanBuilder)
* LinkedIn: https://www.linkedin.com/in/ranbuilder/

## AI-Assisted Development

The repository ships persistent instructions for [Claude Code](https://claude.com/claude-code) and other `CLAUDE.md`-aware AI agents, so generated code follows the project's conventions automatically:

* [CLAUDE.md](CLAUDE.md) - project overview, layout, and the rules for tests, the judge and the golden set, loaded every session.

## Credits

* [Strands Agents](https://strandsagents.com/)
* [DeepEval](https://deepeval.com/)

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file.

Copyright (c) 2026 Ran Isenberg
