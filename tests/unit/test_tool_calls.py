from types import SimpleNamespace

from service.logic.nodes import tool_calls


def _tool_use(name: str) -> dict:
    return {'toolUse': {'name': name, 'toolUseId': name, 'input': {}}}


def test_tool_calls_keeps_call_order():
    agent = SimpleNamespace(
        messages=[
            {'role': 'user', 'content': [{'text': 'ticket'}]},
            {'role': 'assistant', 'content': [{'text': 'checking'}, _tool_use('get_customer_history')]},
            {'role': 'user', 'content': [{'toolResult': {'toolUseId': 'get_customer_history', 'content': []}}]},
            {'role': 'assistant', 'content': [_tool_use('search_orders'), _tool_use('tag_ticket')]},
        ]
    )
    assert tool_calls(agent) == ['get_customer_history', 'search_orders', 'tag_ticket']


def test_tool_calls_empty_when_no_tools_used():
    agent = SimpleNamespace(messages=[{'role': 'assistant', 'content': [{'text': 'done'}]}])
    assert tool_calls(agent) == []
