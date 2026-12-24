from datetime import UTC, date, datetime, timedelta

from tests.evals.golden_health import STALE_AFTER_DAYS, WINDOW, case_health
from tests.evals.goldens import case_id, load_goldens, metadata, representative_ids
from tests.evals.results import EvalRecord

TODAY = date(2026, 12, 16)
START = datetime(2026, 12, 1, tzinfo=UTC)


def _golden(representative=False):
    return next(golden for golden in load_goldens() if (case_id(golden) in representative_ids()) == representative)


def _records(golden, outcomes, scores=None, test='e2e_trial', agent_model='agent-a', judge='judge-a', start=0):
    scores = scores or [None] * len(outcomes)
    return [
        EvalRecord(
            timestamp=START + timedelta(minutes=start + index),
            case_id=case_id(golden),
            test=test,
            outcome=outcome,
            score=score,
            agent_model=agent_model,
            judge_fingerprint=judge,
        )
        for index, (outcome, score) in enumerate(zip(outcomes, scores, strict=True))
    ]


def _flags(golden, records, today=TODAY):
    return case_health(golden, records, today).flags


def test_healthy_case_has_no_flags():
    golden = _golden(representative=True)
    assert _flags(golden, _records(golden, ['passed'] * 8 + ['failed'])) == []


def test_case_that_never_ran():
    assert 'no-data' in _flags(_golden(), [])


def test_dead_case_fails_every_recent_run():
    golden = _golden()
    assert 'dead' in _flags(golden, _records(golden, ['passed'] * 5 + ['failed'] * WINDOW))


def test_case_outside_the_gate_that_always_passes_is_saturated():
    golden = _golden()
    assert 'saturated' in _flags(golden, _records(golden, ['passed'] * WINDOW))


def test_representative_case_that_always_passes_is_healthy():
    # the representative suite gates the pipeline: always passing there is good news
    golden = _golden(representative=True)
    assert _flags(golden, _records(golden, ['passed'] * WINDOW)) == []


def test_flaky_case_passes_only_sometimes():
    golden = _golden()
    assert 'flaky' in _flags(golden, _records(golden, ['passed', 'failed'] * 5))


def test_drifting_score_is_flagged_while_still_passing():
    golden = _golden(representative=True)
    scores = [0.95] * 5 + [0.7] * 5
    flags = _flags(golden, _records(golden, ['passed'] * 10, scores=scores))
    assert 'drifting' in flags and 'dead' not in flags


def test_pass_rate_drop_after_a_judge_change_is_flagged():
    golden = _golden(representative=True)
    before = _records(golden, ['passed'] * 6, judge='judge-a')
    after = _records(golden, ['failed', 'failed', 'failed', 'passed', 'passed', 'failed'], judge='judge-b', start=10)
    assert 'regressed' in _flags(golden, before + after)


def test_errors_are_flagged_and_not_counted_as_failures():
    golden = _golden(representative=True)
    health = case_health(golden, _records(golden, ['passed'] * 6 + ['error']), TODAY)
    assert 'errors' in health.flags
    assert health.pass_rate == 1.0


def test_case_not_reviewed_for_90_days_is_stale():
    golden = _golden()
    reviewed = metadata(golden).last_reviewed
    assert 'stale' in _flags(golden, [], today=reviewed + timedelta(days=STALE_AFTER_DAYS + 1))
    assert 'stale' not in _flags(golden, [], today=reviewed + timedelta(days=STALE_AFTER_DAYS))


def test_case_whose_order_data_changed_has_rotted():
    golden = _golden()
    changed = golden.model_copy(update={'additional_metadata': {**golden.additional_metadata, 'fixture_hash': 'changed'}})
    assert 'rotted' in _flags(changed, [])
    assert 'rotted' not in _flags(golden, [])
