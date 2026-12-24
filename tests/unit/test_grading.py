import pytest
from deepeval.test_case import LLMTestCase

from tests.evals import grading
from tests.evals.metrics import ScoredGEval


def _case() -> LLMTestCase:
    return LLMTestCase(input='ticket', actual_output='reply', expected_output='answer')


def test_a_passing_reply_returns_its_score(mocker):
    def fake_assert_test(**_):
        ScoredGEval.last_score = 0.9

    mocker.patch.object(grading, 'assert_test', side_effect=fake_assert_test)
    assert grading.grade_reply(_case()) == (True, 0.9)


def test_a_failing_reply_is_a_result_not_an_error(mocker):
    def fake_assert_test(**_):
        ScoredGEval.last_score = 0.2
        raise AssertionError('Metrics: Correctness failed')

    mocker.patch.object(grading, 'assert_test', side_effect=fake_assert_test)
    assert grading.grade_reply(_case()) == (False, 0.2)


def test_a_judge_that_breaks_is_still_an_error(mocker):
    mocker.patch.object(grading, 'assert_test', side_effect=RuntimeError('judge returned invalid output'))
    with pytest.raises(RuntimeError):
        grading.grade_reply(_case())


def test_the_score_of_an_earlier_trial_is_not_reused(mocker):
    ScoredGEval.last_score = 0.8
    mocker.patch.object(grading, 'assert_test')
    assert grading.grade_reply(_case()) == (True, None)
