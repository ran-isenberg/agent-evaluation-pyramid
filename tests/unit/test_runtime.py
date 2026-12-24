import importlib
import sys

from service.models.state import Route, TriageOutcome
from service.runtime import handler, observability


def test_handler_returns_the_outcome_as_json(mocker):
    outcome = TriageOutcome(route=Route.ASK_CUSTOMER, reply='please send the order ID', category='shipping')
    run = mocker.patch.object(handler, 'run_triage_workflow', return_value=outcome)
    assert handler.handle({'ticket': '  where is my package?  '}) == {
        'route': 'ask_customer',
        'reply': 'please send the order ID',
        'category': 'shipping',
        'order_id': None,
    }
    run.assert_called_once_with('where is my package?')


def test_handler_rejects_an_empty_or_huge_ticket(mocker):
    run = mocker.patch.object(handler, 'run_triage_workflow')
    assert handler.handle({})['error']['code'] == 'INVALID_REQUEST'
    assert handler.handle({'ticket': 'x' * (handler.MAX_TICKET_LENGTH + 1)})['error']['code'] == 'INVALID_REQUEST'
    run.assert_not_called()


def test_handler_turns_a_failure_into_an_error_reply(mocker):
    mocker.patch.object(handler, 'run_triage_workflow', side_effect=RuntimeError('model throttled'))
    assert handler.handle({'ticket': 'refund please'})['error']['code'] == 'AGENT_ERROR'


def test_tracing_is_off_outside_the_runtime(monkeypatch, mocker):
    monkeypatch.delenv('OBSERVABILITY_ENABLED', raising=False)
    init = mocker.patch.object(observability, '_initializer')
    assert observability.setup() is False
    init.assert_not_called()


def test_tracing_starts_on_the_runtime(monkeypatch, mocker):
    monkeypatch.setenv('OBSERVABILITY_ENABLED', 'true')
    monkeypatch.delenv('OTEL_PYTHON_DISTRO', raising=False)
    init = mocker.patch.object(observability, '_initializer')
    assert observability.setup() is True
    init.return_value.assert_called_once()
    import os

    assert os.environ['OTEL_PYTHON_DISTRO'] == 'aws_distro'


def test_broken_tracing_never_breaks_the_agent(monkeypatch, mocker):
    monkeypatch.setenv('OBSERVABILITY_ENABLED', 'true')
    mocker.patch.object(observability, '_initializer', side_effect=ImportError('no ADOT'))
    assert observability.setup() is False


def test_initializer_is_the_adot_auto_instrumentation():
    assert callable(observability._initializer())


def test_entrypoint_delegates_to_the_handler(monkeypatch, mocker):
    monkeypatch.delenv('OBSERVABILITY_ENABLED', raising=False)
    sys.modules.pop('service.runtime.main', None)
    main = importlib.import_module('service.runtime.main')
    handle = mocker.patch.object(main, 'handle', return_value={'route': 'hand_off'})
    assert main.invoke({'ticket': 't'}) == {'route': 'hand_off'}
    handle.assert_called_once_with({'ticket': 't'})


def test_runtime_http_contract(monkeypatch, mocker):
    """AgentCore Runtime calls POST /invocations with the JSON payload, the way invoke_agent_runtime sends it."""
    from starlette.testclient import TestClient

    monkeypatch.delenv('OBSERVABILITY_ENABLED', raising=False)
    sys.modules.pop('service.runtime.main', None)
    main = importlib.import_module('service.runtime.main')
    outcome = TriageOutcome(route=Route.HAND_OFF, reply='handed off', category='account')
    mocker.patch.object(handler, 'run_triage_workflow', return_value=outcome)
    with TestClient(main.app) as client:
        assert client.get('/ping').status_code == 200
        response = client.post('/invocations', json={'ticket': 'change my email'})
    assert response.status_code == 200
    assert response.json()['route'] == 'hand_off'
