import asyncio

from deepeval.metrics import TaskCompletionMetric
from deepeval.metrics.utils import copy_metrics
from deepeval.test_case import LLMTestCase

from tests.evals.metrics import CLASSIFY_TASK, TriageStepEfficiency, trajectory_metrics


class FakeJudge:
    """Records every prompt and answers with a valid reply for the requested schema."""

    def __init__(self):
        self.prompts = []

    async def a_generate(self, prompt, schema=None):
        self.prompts.append(prompt)
        values = {'task': 'resolve the whole ticket', 'outcome': 'ticket triaged', 'verdict': 1.0, 'score': 1.0, 'reason': 'ok'}
        return schema(**{name: values[name] for name in schema.model_fields})


def _measure(metric, monkeypatch):
    judge = FakeJudge()
    monkeypatch.setattr(metric.model, 'a_generate', judge.a_generate)
    test_case = LLMTestCase(input='Customer C-381: refund order A-1042', actual_output='billing')
    test_case._trace_dict = {'name': 'classify_ticket', 'input': test_case.input}
    asyncio.run(metric.a_measure(test_case, _show_indicator=False))
    return judge.prompts


def test_task_completion_grades_the_node_and_not_the_inferred_task(monkeypatch):
    completion = copy_metrics(trajectory_metrics())[0]  # assert_test grades copies
    assert isinstance(completion, TaskCompletionMetric)
    prompts = _measure(completion, monkeypatch)
    assert CLASSIFY_TASK in prompts[-1]
    assert 'resolve the whole ticket' not in prompts[-1]


def test_step_efficiency_uses_the_node_task_without_asking_the_judge_for_one(monkeypatch):
    efficiency = copy_metrics(trajectory_metrics())[1]
    assert isinstance(efficiency, TriageStepEfficiency)
    prompts = _measure(efficiency, monkeypatch)
    assert len(prompts) == 1 and CLASSIFY_TASK in prompts[0]
