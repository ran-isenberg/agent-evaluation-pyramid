from service.models.config import AGENT_MODEL_ID
from tests.evals.config import JUDGE_MODEL_ID


def test_judge_must_differ_from_agent():
    assert JUDGE_MODEL_ID != AGENT_MODEL_ID
