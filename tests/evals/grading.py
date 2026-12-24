from deepeval.evaluate import assert_test
from deepeval.metrics import BaseMetric
from deepeval.test_case import LLMTestCase

from tests.evals.metrics import ScoredGEval, correctness


def grade_reply(test_case: LLMTestCase) -> tuple[bool, float | None]:
    """Grade one drafted reply with DeepEval and return (passed, score).

    `assert_test` puts every trial in DeepEval's test run report. A failed metric is a result here, not an error, so
    the failure is caught. A judge that never returns a valid reply raises `JudgeError`, which is not caught.
    """
    ScoredGEval.last_score = None
    graders: list[BaseMetric] = [correctness]
    try:
        assert_test(test_case=test_case, metrics=graders)
    except AssertionError:
        return False, ScoredGEval.last_score
    return True, ScoredGEval.last_score
