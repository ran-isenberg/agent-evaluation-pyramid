"""Calibrate the LLM judge against human labels before trusting it, or raising its threshold.

Calibrated means: on human-labelled outputs, the judge agrees with the human on at least 85% of the
human passes and, separately, on at least 85% of the human fails. The two are counted separately
because a judge that passes everything still shows high overall agreement when failures are rare.

Start with 30 to 50 dev labels, about half of each kind, and tune the judge on them as often as you like.
That is enough for the default 0.5 threshold. To raise it, label a fresh held-out batch of the same size,
which tests the final judge prompt once: a second holdout run for the same judge fingerprint is refused.

    python -m tests.evals.calibration --split dev [--threshold 0.7]
    python -m tests.evals.calibration --split holdout [--threshold 0.7]
"""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from deepeval.test_case import LLMTestCase
from pydantic import BaseModel, Field

from tests.evals.baseline import CalibrationResult, judge_fingerprint, load_baseline, save_baseline

CALIBRATION_DIR = Path(__file__).parent / 'calibration'
LABELS_FILE = CALIBRATION_DIR / 'labels.json'
HOLDOUT_LOG = CALIBRATION_DIR / 'holdout_log.jsonl'
MIN_AGREEMENT = 0.85
MIN_LABELS_PER_CLASS = 15  # 30 to 50 labels per run, about half passes and half fails

Split = Literal['dev', 'holdout']


class HumanLabel(BaseModel):
    id: str
    metric: Literal['correctness', 'resolution_quality']
    input: str
    actual_output: str
    expected_output: str | None = None
    human: Literal['pass', 'fail']
    split: Split
    labeller: str = Field(min_length=1)


def load_labels(path: Path = LABELS_FILE) -> list[HumanLabel]:
    return [HumanLabel.model_validate(label) for label in json.loads(path.read_text())]


def agreement(pairs: list[tuple[str, bool]], split: str) -> CalibrationResult:
    """pairs: (human label, judge passed). Agreement is counted separately for passes and fails."""
    on_human_passes = [judge_passed for human, judge_passed in pairs if human == 'pass']
    on_human_fails = [not judge_passed for human, judge_passed in pairs if human == 'fail']
    pass_agreement = sum(on_human_passes) / len(on_human_passes) if on_human_passes else 0.0
    fail_agreement = sum(on_human_fails) / len(on_human_fails) if on_human_fails else 0.0
    enough_labels = len(on_human_passes) >= MIN_LABELS_PER_CLASS and len(on_human_fails) >= MIN_LABELS_PER_CLASS
    return CalibrationResult(
        split=split,
        human_passes=len(on_human_passes),
        human_fails=len(on_human_fails),
        pass_agreement=round(pass_agreement, 3),
        fail_agreement=round(fail_agreement, 3),
        calibrated=enough_labels and pass_agreement >= MIN_AGREEMENT and fail_agreement >= MIN_AGREEMENT,
    )


def holdout_used(fingerprint: str, log: Path = HOLDOUT_LOG) -> bool:
    if not log.exists():
        return False
    return any(json.loads(line)['fingerprint'] == fingerprint for line in log.read_text().splitlines() if line.strip())


def judge_passes(label: HumanLabel, threshold: float | None) -> bool:
    from tests.evals.metrics import correctness, resolution_quality

    metric = {'correctness': correctness, 'resolution_quality': resolution_quality}[label.metric]
    if threshold is not None:
        metric.threshold = threshold
    metric.measure(LLMTestCase(input=label.input, actual_output=label.actual_output, expected_output=label.expected_output))
    return bool(metric.is_successful())


def calibrate(split: Split, threshold: float | None = None) -> CalibrationResult:
    fingerprint = judge_fingerprint()
    if split == 'holdout' and holdout_used(fingerprint):
        raise SystemExit(f'the held-out labels were already used for judge {fingerprint}. Change the judge, then use them again.')
    labels = [label for label in load_labels() if label.split == split]
    result = agreement([(label.human, judge_passes(label, threshold)) for label in labels], split)
    if split == 'holdout':
        with HOLDOUT_LOG.open('a') as log:
            entry = {'fingerprint': fingerprint, 'threshold': threshold, 'timestamp': datetime.now(UTC).isoformat()}
            log.write(json.dumps(entry | result.model_dump()) + '\n')
        baseline = load_baseline()
        if baseline.fingerprint == fingerprint:
            save_baseline(baseline.model_copy(update={'calibration': result}))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description='Calibrate the LLM judge against human labels')
    parser.add_argument('--split', choices=['dev', 'holdout'], default='dev')
    parser.add_argument('--threshold', type=float, default=None, help='judge threshold to test, for example 0.7')
    args = parser.parse_args()
    result = calibrate(args.split, args.threshold)
    print(result.model_dump_json(indent=2))
    if not result.calibrated:
        print(f'not calibrated: need >= {MIN_AGREEMENT:.0%} agreement on passes and on fails, with >= {MIN_LABELS_PER_CLASS} labels each')


if __name__ == '__main__':
    main()
