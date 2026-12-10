import pytest

from service.agents.triage_agents import classifier_agent, resolution_agent


@pytest.fixture(autouse=True)
def agent_env(monkeypatch):
    monkeypatch.setenv('LAMBDA_ENV_MODELER_DISABLE_CACHE', 'true')
    monkeypatch.setenv('AWS_REGION', 'us-east-1')


def test_classifier_agent_has_read_tools_and_tagging_only():
    assert sorted(classifier_agent().tool_names) == ['get_customer_history', 'search_orders', 'tag_ticket']


def test_resolution_agent_is_read_only():
    assert resolution_agent().tool_names == ['get_customer_history']
