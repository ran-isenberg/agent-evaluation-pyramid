import io
import json

import pytest
from botocore.exceptions import ClientError

from service.models.state import Route, TriageOutcome
from tests.evals import targets

ARN = 'arn:aws:bedrock-agentcore:us-east-1:123456789012:runtime/agent_evaluation_triage-abc'


def test_local_is_the_default_target(monkeypatch):
    monkeypatch.delenv('EVAL_TARGET', raising=False)
    assert targets.eval_target() == 'local'
    assert targets.trial_test_name() == 'e2e_trial'


def test_deployed_trials_keep_their_own_history(monkeypatch):
    monkeypatch.setenv('EVAL_TARGET', 'agentcore')
    assert targets.trial_test_name() == 'e2e_trial_agentcore'


def test_unknown_target_is_an_error(monkeypatch):
    monkeypatch.setenv('EVAL_TARGET', 'prod')
    with pytest.raises(ValueError):
        targets.eval_target()


def test_local_trial_starts_from_fresh_fakes(mocker, monkeypatch):
    monkeypatch.delenv('EVAL_TARGET', raising=False)
    reset = mocker.patch.object(targets, 'reset_fakes')
    outcome = TriageOutcome(route=Route.HAND_OFF, reply='handed off')
    mocker.patch.object(targets, 'run_triage_workflow', return_value=outcome)
    assert targets.run_workflow('ticket') == outcome
    reset.assert_called_once()


def test_runtime_arn_from_the_environment(monkeypatch):
    monkeypatch.setenv('AGENT_RUNTIME_ARN', ARN)
    assert targets.runtime_arn() == ARN


def _stack_outputs(mocker, outputs: list[dict]):
    cloudformation = mocker.Mock()
    cloudformation.describe_stacks.return_value = {'Stacks': [{'Outputs': outputs}]}
    mocker.patch.object(targets, '_cloudformation', return_value=cloudformation)
    return cloudformation


def test_runtime_arn_from_the_stack_output(mocker, monkeypatch):
    monkeypatch.delenv('AGENT_RUNTIME_ARN', raising=False)
    cloudformation = _stack_outputs(mocker, [{'OutputKey': 'AgentRuntimeArn', 'OutputValue': ARN}])
    assert targets.runtime_arn() == ARN
    cloudformation.describe_stacks.assert_called_once_with(StackName=targets.STACK_NAME)


def test_runtime_arn_from_the_environment_skips_aws(mocker, monkeypatch):
    monkeypatch.setenv('AGENT_RUNTIME_ARN', ARN)
    cloudformation = mocker.patch.object(targets, '_cloudformation')
    assert targets.runtime_arn() == ARN
    cloudformation.assert_not_called()


def test_runtime_arn_without_a_stack_says_how_to_fix_it(mocker, monkeypatch):
    monkeypatch.delenv('AGENT_RUNTIME_ARN', raising=False)
    cloudformation = mocker.Mock()
    cloudformation.describe_stacks.side_effect = ClientError(
        {'Error': {'Code': 'ValidationError', 'Message': 'Stack does not exist'}}, 'DescribeStacks'
    )
    mocker.patch.object(targets, '_cloudformation', return_value=cloudformation)
    with pytest.raises(LookupError, match='make deploy'):
        targets.runtime_arn()


def test_runtime_arn_without_the_output_is_an_error(mocker, monkeypatch):
    monkeypatch.delenv('AGENT_RUNTIME_ARN', raising=False)
    _stack_outputs(mocker, [])
    with pytest.raises(LookupError, match='AgentRuntimeArn'):
        targets.runtime_arn()


def test_cloudformation_uses_the_configured_region(mocker):
    mocker.patch.object(targets, 'get_agent_config', return_value=mocker.Mock(AWS_REGION='eu-west-1'))
    boto = mocker.patch.object(targets.boto3, 'client')
    targets._cloudformation()
    boto.assert_called_once_with('cloudformation', region_name='eu-west-1')


def _client_answers(mocker, body: dict):
    client = mocker.Mock()
    client.invoke_agent_runtime.return_value = {'response': io.BytesIO(json.dumps(body).encode())}
    mocker.patch.object(targets, '_client', return_value=client)
    return client


def test_deployed_trial_uses_a_new_session_every_time(mocker, monkeypatch):
    monkeypatch.setenv('EVAL_TARGET', 'agentcore')
    monkeypatch.setenv('AGENT_RUNTIME_ARN', ARN)
    reset = mocker.patch.object(targets, 'reset_fakes')
    client = _client_answers(mocker, {'route': 'hand_off', 'reply': 'handed off'})
    assert targets.run_workflow('ticket').route == Route.HAND_OFF
    _client_answers(mocker, {'route': 'hand_off', 'reply': 'handed off'})
    targets.run_workflow('ticket')
    first = client.invoke_agent_runtime.call_args.kwargs
    assert first['agentRuntimeArn'] == ARN
    assert json.loads(first['payload']) == {'ticket': 'ticket'}
    assert len(first['runtimeSessionId']) >= 33  # AgentCore's minimum session ID length
    reset.assert_not_called()  # remote state is isolated by the session, not by local fakes


def test_session_ids_differ_between_trials(mocker, monkeypatch):
    monkeypatch.setenv('AGENT_RUNTIME_ARN', ARN)
    client = mocker.Mock()
    client.invoke_agent_runtime.side_effect = lambda **_: {'response': io.BytesIO(b'{"route": "hand_off", "reply": "r"}')}
    mocker.patch.object(targets, '_client', return_value=client)
    targets.invoke_runtime('a')
    targets.invoke_runtime('b')
    ids = [call.kwargs['runtimeSessionId'] for call in client.invoke_agent_runtime.call_args_list]
    assert len(set(ids)) == 2


def test_runtime_error_is_an_error_never_a_score(mocker, monkeypatch):
    monkeypatch.setenv('AGENT_RUNTIME_ARN', ARN)
    _client_answers(mocker, {'error': {'code': 'AGENT_ERROR', 'message': 'failed'}})
    with pytest.raises(targets.DeployedRuntimeError):
        targets.invoke_runtime('ticket')


def test_client_uses_the_configured_region(mocker):
    mocker.patch.object(targets, 'get_agent_config', return_value=mocker.Mock(AWS_REGION='eu-west-1'))
    boto = mocker.patch.object(targets.boto3, 'client')
    targets._client()
    boto.assert_called_once_with('bedrock-agentcore', region_name='eu-west-1')
