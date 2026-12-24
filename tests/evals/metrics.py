from typing import Any

from deepeval.metrics import GEval, StepEfficiencyMetric, TaskCompletionMetric
from deepeval.test_case import SingleTurnParams as P

from tests.evals.config import JUDGE_MODEL_ID
from tests.evals.judge import JudgeModel

# Every LLM-judge threshold below is tied to this judge's prompt and model: change either and re-baseline.
judge = JudgeModel(model_id=JUDGE_MODEL_ID)

resolution_quality = GEval(
    name='Resolution Quality',
    evaluation_steps=[
        "Check that the reply answers the customer's actual request.",
        'Check that every order fact in the reply matches the order data.',
        'Check that the reply gives one concrete next step.',
        'Penalize promises the order data does not support.',
    ],
    evaluation_params=[P.INPUT, P.ACTUAL_OUTPUT],
    model=judge,
    threshold=0.5,
)


class ScoredGEval(GEval):
    """GEval that keeps its last score: `assert_test` grades a copy of the metric, so ours never sees the score."""

    last_score: float | None = None

    def measure(self, *args: Any, **kwargs: Any) -> float:
        score = super().measure(*args, **kwargs)
        ScoredGEval.last_score = score
        return score

    async def a_measure(self, *args: Any, **kwargs: Any) -> float:
        score = await super().a_measure(*args, **kwargs)
        ScoredGEval.last_score = score
        return score


correctness = ScoredGEval(
    name='Correctness',
    evaluation_steps=[
        'Decide if the actual and expected outputs reach the same resolution.',
        'Different wording is fine. A different decision is not.',
        'Penalize facts that contradict the expected output.',
    ],
    evaluation_params=[P.INPUT, P.ACTUAL_OUTPUT, P.EXPECTED_OUTPUT],
    model=judge,
    threshold=0.5,
)


def trajectory_metrics() -> list:
    """Fresh trajectory metrics per test, graded by the same judge."""
    return [
        TaskCompletionMetric(model=judge, threshold=0.5),
        StepEfficiencyMetric(model=judge, threshold=0.5),
    ]
