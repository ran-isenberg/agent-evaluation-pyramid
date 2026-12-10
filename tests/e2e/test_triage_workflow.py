import pytest
from deepeval.test_case import LLMTestCase

from service.logic.workflow import run_triage_workflow
from tests.evals.goldens import goldens
from tests.evals.metrics import correctness

RUNS = 5
MIN_PASS_RATE = 0.8


@pytest.mark.parametrize('golden', goldens, ids=lambda golden: golden.input[:40])
def test_triage_workflow_end_to_end(golden):
    passed = 0
    for _ in range(RUNS):
        reply = run_triage_workflow(golden.input)
        correctness.measure(LLMTestCase(input=golden.input, actual_output=reply, expected_output=golden.expected_output))
        passed += bool(correctness.is_successful())
    assert passed / RUNS >= MIN_PASS_RATE, f'passed {passed} of {RUNS} runs'
