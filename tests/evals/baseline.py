"""The judge's fingerprint and its recorded baseline.

The fingerprint covers what makes the judge a judge: its model ID and every metric's name, evaluation
steps and inputs. Any change to them is a new test, so the thresholds must be re-calibrated and the
baseline re-recorded. A unit test fails until that happens.
"""

import hashlib
import json
from datetime import date
from pathlib import Path

from deepeval.metrics import GEval
from pydantic import BaseModel

from tests.evals.config import JUDGE_MODEL_ID

BASELINE_FILE = Path(__file__).parent / 'judge_baseline.json'


class CalibrationResult(BaseModel):
    """Judge vs human agreement on a labelled set, counted separately for passes and fails."""

    split: str
    human_passes: int
    human_fails: int
    pass_agreement: float
    fail_agreement: float
    calibrated: bool


class JudgeBaseline(BaseModel):
    fingerprint: str
    judge_model_id: str
    recorded: date
    calibration: CalibrationResult | None = None

    @property
    def calibrated(self) -> bool:
        """Calibrated only by a passing run on the held-out labels, never on the dev labels alone."""
        return self.calibration is not None and self.calibration.split == 'holdout' and self.calibration.calibrated


def judge_metrics() -> list[GEval]:
    from tests.evals.metrics import correctness, resolution_quality

    return [resolution_quality, correctness]


def judge_fingerprint() -> str:
    definition = {
        'judge_model_id': JUDGE_MODEL_ID,
        'metrics': [
            {
                'name': metric.name,
                'evaluation_steps': metric.evaluation_steps,
                'evaluation_params': [param.value for param in metric.evaluation_params or []],
            }
            for metric in judge_metrics()
        ],
    }
    return hashlib.sha256(json.dumps(definition, sort_keys=True).encode()).hexdigest()[:12]


def load_baseline(path: Path = BASELINE_FILE) -> JudgeBaseline:
    return JudgeBaseline.model_validate_json(path.read_text())


def save_baseline(baseline: JudgeBaseline, path: Path = BASELINE_FILE) -> None:
    path.write_text(baseline.model_dump_json(indent=2) + '\n')


def record_baseline() -> JudgeBaseline:
    """Record the current judge as the baseline. A new judge starts uncalibrated."""
    from tests.evals.config import JUDGE_MODEL_ID

    baseline = JudgeBaseline(fingerprint=judge_fingerprint(), judge_model_id=JUDGE_MODEL_ID, recorded=date.today())
    save_baseline(baseline)
    return baseline


if __name__ == '__main__':
    recorded = record_baseline()
    print(f'recorded judge baseline {recorded.fingerprint} for {recorded.judge_model_id}, calibrate it next: make calibrate-judge')
