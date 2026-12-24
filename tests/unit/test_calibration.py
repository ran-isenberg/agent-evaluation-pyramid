import json

import pytest

from tests.evals import calibration
from tests.evals.calibration import MIN_LABELS_PER_CLASS, agreement, holdout_used, load_labels


def _pairs(passes_agree: int, passes_disagree: int, fails_agree: int, fails_disagree: int) -> list[tuple[str, bool]]:
    return [('pass', True)] * passes_agree + [('pass', False)] * passes_disagree + [('fail', False)] * fails_agree + [('fail', True)] * fails_disagree


def test_calibrated_when_judge_agrees_on_passes_and_on_fails():
    result = agreement(_pairs(57, 3, 37, 3), split='holdout')
    assert result.pass_agreement == 0.95 and result.fail_agreement == 0.925
    assert result.calibrated


def test_a_judge_that_passes_everything_is_not_calibrated():
    # 90 passes and 10 fails: overall agreement is 90%, but the judge catches no failures
    result = agreement(_pairs(90, 0, 0, 10), split='dev')
    assert result.pass_agreement == 1.0
    assert result.fail_agreement == 0.0
    assert not result.calibrated


def test_too_few_labels_is_not_calibrated():
    result = agreement(_pairs(MIN_LABELS_PER_CLASS - 1, 0, MIN_LABELS_PER_CLASS, 0), split='dev')
    assert not result.calibrated


def test_agreement_below_the_target_on_fails_is_not_calibrated():
    assert agreement(_pairs(24, 1, 22, 3), split='dev').calibrated  # 96% and 88%
    assert not agreement(_pairs(24, 1, 21, 4), split='dev').calibrated  # 96% and 84%


def test_held_out_labels_are_used_once_per_judge(tmp_path):
    log = tmp_path / 'holdout_log.jsonl'
    assert not holdout_used('abc', log)
    log.write_text(json.dumps({'fingerprint': 'abc'}) + '\n')
    assert holdout_used('abc', log)
    assert not holdout_used('def', log)


def test_second_holdout_run_for_the_same_judge_is_refused(mocker):
    mocker.patch.object(calibration, 'holdout_used', return_value=True)
    with pytest.raises(SystemExit):
        calibration.calibrate('holdout')


def test_labels_are_valid_and_split_into_dev_and_holdout():
    labels = load_labels()
    assert len({label.id for label in labels}) == len(labels)
    assert {label.split for label in labels} == {'dev', 'holdout'}
    assert {label.human for label in labels} == {'pass', 'fail'}
