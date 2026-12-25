import pytest
from deepeval.dataset import Golden
from deepeval.test_case import LLMTestCase

from service.models.state import Route
from tests.evals.goldens import case_id, goldens, metadata
from tests.evals.grading import grade_reply
from tests.evals.results import new_record, record
from tests.evals.targets import run_workflow, trial_test_name

RUNS = 5  # k is fixed, so a pass rate always means the same thing
MIN_PASSES = 4  # the gate, written as a count: at least 4 of 5 runs must pass


@pytest.mark.parametrize('golden', goldens, ids=case_id)
def test_triage_workflow_end_to_end(golden: Golden):
    passes = sum(run_trial(golden, trial) for trial in range(RUNS))

    # pass@k: at least one run passed. pass^k: every run passed. Both are reported, the gate is MIN_PASSES.
    report = f'{passes}/{RUNS} runs passed, pass@{RUNS}={passes > 0}, pass^{RUNS}={passes == RUNS}'
    assert passes >= MIN_PASSES, report


def run_trial(golden: Golden, trial: int) -> bool:
    outcome = run_workflow(golden.input)  # local or the deployed AgentCore Runtime, always from fresh state

    # code grader first: did the workflow take the right exit?
    passed, score = outcome.route == metadata(golden).final_route, None

    # LLM judge only for the drafted reply, the one part code cannot check (the other exits are fixed text)
    if passed and outcome.route == Route.DRAFT_RESOLUTION:
        passed, score = grade_reply(LLMTestCase(input=golden.input, actual_output=outcome.reply, expected_output=golden.expected_output))

    record(new_record(golden, test=trial_test_name(), outcome='passed' if passed else 'failed', trial=trial, score=score, route=outcome.route))
    return passed
