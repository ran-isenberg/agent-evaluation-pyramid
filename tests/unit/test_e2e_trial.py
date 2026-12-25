import pytest

from service.models.state import Route, TriageOutcome
from tests.e2e import test_triage_workflow as e2e
from tests.evals.goldens import goldens, metadata


def _golden(final_route: Route):
    return next(golden for golden in goldens if metadata(golden).final_route == final_route)


@pytest.fixture
def records(mocker):
    recorded = []
    mocker.patch.object(e2e, 'record', side_effect=recorded.append)
    return recorded


@pytest.fixture
def judge(mocker):
    return mocker.patch.object(e2e, 'grade_reply')


def _workflow_returns(mocker, route: Route):
    return mocker.patch.object(e2e, 'run_workflow', return_value=TriageOutcome(route=route, reply='reply'))


def test_wrong_exit_fails_without_calling_the_judge(mocker, records, judge):
    _workflow_returns(mocker, Route.ESCALATE)
    assert e2e.run_trial(_golden(Route.DRAFT_RESOLUTION), trial=0) is False
    judge.assert_not_called()
    assert records[0].outcome == 'failed' and records[0].score is None
    assert records[0].route == Route.ESCALATE  # the exit it took, not the expected one


def test_fixed_text_exit_is_graded_by_code_only(mocker, records, judge):
    _workflow_returns(mocker, Route.HAND_OFF)
    assert e2e.run_trial(_golden(Route.HAND_OFF), trial=1) is True
    judge.assert_not_called()
    assert records[0].trial == 1


@pytest.mark.parametrize('judge_says', [True, False])
def test_drafted_reply_is_graded_by_the_judge(mocker, records, judge, judge_says):
    _workflow_returns(mocker, Route.DRAFT_RESOLUTION)
    score = 0.9 if judge_says else 0.2
    judge.return_value = (judge_says, score)
    assert e2e.run_trial(_golden(Route.DRAFT_RESOLUTION), trial=0) is judge_says
    judge.assert_called_once()
    assert records[0].score == score


def test_gate_is_at_least_four_of_five():
    assert (e2e.RUNS, e2e.MIN_PASSES) == (5, 4)
