from tests.evals.baseline import judge_fingerprint, judge_metrics, load_baseline
from tests.evals.config import JUDGE_MODEL_ID

UNCALIBRATED_MAX_THRESHOLD = 0.5


def test_judge_matches_its_recorded_baseline():
    # any change to the judge model or its evaluation steps is a new test
    baseline = load_baseline()
    assert baseline.judge_model_id == JUDGE_MODEL_ID
    assert baseline.fingerprint == judge_fingerprint(), (
        'the judge changed: calibrate it (make calibrate-judge), then re-record the baseline (make judge-baseline)'
    )


def test_threshold_above_the_default_needs_a_calibrated_judge():
    raised = [metric.name for metric in judge_metrics() if metric.threshold > UNCALIBRATED_MAX_THRESHOLD]
    if raised:
        assert load_baseline().calibrated, f'{raised} raised above {UNCALIBRATED_MAX_THRESHOLD} without a calibrated judge'
