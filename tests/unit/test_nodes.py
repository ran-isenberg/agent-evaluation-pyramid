from types import SimpleNamespace

import pytest

from service.logic import nodes
from service.models.classification import Classification
from service.models.state import TriageState


class FakeAgent:
    """Stands in for a Strands agent: records the prompt and returns a canned result."""

    def __init__(self, structured_output=None, tools=()):
        self.messages = [{'role': 'assistant', 'content': [{'toolUse': {'name': name, 'toolUseId': name, 'input': {}}}]} for name in tools]
        self.result = SimpleNamespace(structured_output=structured_output, metrics=SimpleNamespace(accumulated_usage={'totalTokens': 1234}))

    def __call__(self, prompt, **kwargs):
        return self.result


def test_classify_ticket_builds_state_from_agent_result(mocker):
    agent = FakeAgent(Classification(category='billing', order_id='A-1042'), tools=['get_customer_history', 'tag_ticket'])
    mocker.patch.object(nodes, 'classifier_agent', return_value=agent)

    state = nodes.classify_ticket('Customer C-381: charged twice for A-1042')

    assert state.category == 'billing'
    assert state.order_id == 'A-1042'
    assert state.tool_calls == ['get_customer_history', 'tag_ticket']
    assert state.tokens == 1234


def test_classify_ticket_fails_without_classification(mocker):
    mocker.patch.object(nodes, 'classifier_agent', return_value=FakeAgent(structured_output=None))
    with pytest.raises(ValueError):
        nodes.classify_ticket('ticket')


def test_draft_resolution_sends_ticket_and_order(mocker):
    agent = mocker.MagicMock(return_value='Your refund is on its way.')
    mocker.patch.object(nodes, 'resolution_agent', return_value=agent)
    state = TriageState(ticket='charged twice', order={'id': 'A-1042'})

    reply = nodes.draft_resolution(state)

    assert reply == 'Your refund is on its way.'
    prompt = agent.call_args.args[0]
    assert 'charged twice' in prompt and 'A-1042' in prompt
