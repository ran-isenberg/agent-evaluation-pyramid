import pytest
from pydantic import BaseModel

from tests.evals.judge import JudgeError, JudgeModel


class Score(BaseModel):
    score: float
    reason: str


class FakeBedrock:
    def __init__(self, replies: list[str]):
        self.replies = replies
        self.calls = 0

    def converse(self, **kwargs):
        self.calls += 1
        reasoning = {'reasoningContent': {'reasoningText': {'text': ''}}}
        return {'output': {'message': {'content': [reasoning, {'text': self.replies.pop(0)}]}}}


@pytest.fixture
def judge(mocker):
    mocker.patch('tests.evals.judge.boto3.client')
    return JudgeModel(model_id='judge-model', region='us-east-1')


def test_judge_validates_reply_against_schema(judge):
    judge.model = FakeBedrock(['{"score": 0.8, "reason": "grounded"}'])
    assert judge.generate('prompt', schema=Score) == Score(score=0.8, reason='grounded')


def test_judge_retries_a_broken_reply(judge):
    judge.model = FakeBedrock(['not json', '```json\n{"score": 1, "reason": "ok"}\n```'])
    assert judge.generate('prompt', schema=Score).score == 1
    assert judge.model.calls == 2


def test_judge_raises_instead_of_scoring_invalid_output(judge):
    judge.model = FakeBedrock(['bad'] * 3)
    with pytest.raises(JudgeError):
        judge.generate('prompt', schema=Score)


def test_judge_raises_when_the_reply_has_no_text(judge):
    judge.model = FakeBedrock([''] * 3)
    with pytest.raises(JudgeError):
        judge.generate('prompt')


def test_judge_returns_text_without_schema(judge):
    judge.model = FakeBedrock(['plain text'])
    assert judge.generate('prompt') == 'plain text'
