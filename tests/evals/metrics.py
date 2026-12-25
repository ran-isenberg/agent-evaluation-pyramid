from typing import Any

from deepeval.metrics import GEval, StepEfficiencyMetric, TaskCompletionMetric
from deepeval.test_case import LLMTestCase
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


# What the classify_ticket node owes. Without it, DeepEval infers the task from the ticket and grades this node on
# resolving the whole request, which is the job of later nodes. Keep it in step with CLASSIFY_PROMPT.
CLASSIFY_TASK = (
    'Triage the customer support ticket, without answering the customer or resolving the request, which later steps do. '
    'Required steps: read the customer history first, search the orders only if the ticket refers to an order without giving its ID, '
    'tag the ticket exactly once with its category, and return the category and the order ID as structured output. '
    'The order ID is null when the ticket gives none and no single order matches.'
)


class TriageStepEfficiency(StepEfficiencyMetric):
    """Step efficiency against CLASSIFY_TASK: the stock metric always infers the task and takes no `task` argument."""

    def _get_prompt(self, method: Any, **kwargs: Any) -> str:
        # DeepEval finds prompt templates by class name, so a subclass has to name the class it borrows them from
        return super()._get_prompt(method, **{'template_class': StepEfficiencyMetric.__name__} | kwargs)

    def _extract_task_from_trace(self, test_case: LLMTestCase) -> str:
        return CLASSIFY_TASK

    async def _a_extract_task_from_trace(self, test_case: LLMTestCase) -> str:
        return CLASSIFY_TASK


def trajectory_metrics() -> list:
    """Fresh classify_ticket trajectory metrics per test, graded by the same judge."""
    return [
        TaskCompletionMetric(model=judge, task=CLASSIFY_TASK, threshold=0.5),
        TriageStepEfficiency(model=judge, threshold=0.5),
    ]
