"""Where the end-to-end layer runs the workflow: in this process, or on the deployed AgentCore Runtime.

EVAL_TARGET=local (the default) runs the workflow here, on fresh fakes. EVAL_TARGET=agentcore invokes the runtime
that `make deploy` created, with the same golden input, and returns the same TriageOutcome, so the code grader and
the LLM judge do not change. Every remote trial uses a new runtime session, and AgentCore runs each session in its
own microVM, so no trial sees what an earlier one wrote.
"""

import json
import os
import uuid
from typing import Any

import boto3
from botocore.exceptions import ClientError

from service.dal import reset_fakes
from service.logic.workflow import run_triage_workflow
from service.models.config import get_agent_config
from service.models.state import TriageOutcome

STACK_NAME = 'AgentEvaluationPyramidStack'
TARGETS = ('local', 'agentcore')


class DeployedRuntimeError(RuntimeError):
    """The deployed runtime answered with an error instead of a triage outcome. This is an error, never a score."""


def eval_target() -> str:
    target = os.environ.get('EVAL_TARGET', 'local')
    if target not in TARGETS:
        raise ValueError(f'EVAL_TARGET must be one of {TARGETS}, got {target!r}')
    return target


def trial_test_name() -> str:
    """Local and deployed trials keep separate histories, so golden health never mixes the two."""
    target = eval_target()
    return 'e2e_trial' if target == 'local' else f'e2e_trial_{target}'


def runtime_arn() -> str:
    """AGENT_RUNTIME_ARN wins, otherwise the AgentRuntimeArn output of the stack that `make deploy` created."""
    if arn := os.environ.get('AGENT_RUNTIME_ARN'):
        return arn
    try:
        stack = _cloudformation().describe_stacks(StackName=STACK_NAME)['Stacks'][0]
    except ClientError as error:
        raise LookupError(f'no {STACK_NAME} stack: run `make deploy` or set AGENT_RUNTIME_ARN') from error
    outputs = {output['OutputKey']: output['OutputValue'] for output in stack.get('Outputs', [])}
    if 'AgentRuntimeArn' not in outputs:
        raise LookupError(f'the {STACK_NAME} stack has no AgentRuntimeArn output: run `make deploy` again')
    return outputs['AgentRuntimeArn']


def _cloudformation() -> Any:
    return boto3.client('cloudformation', region_name=get_agent_config().AWS_REGION)


def _client() -> Any:
    return boto3.client('bedrock-agentcore', region_name=get_agent_config().AWS_REGION)


def invoke_runtime(ticket: str) -> TriageOutcome:
    response = _client().invoke_agent_runtime(
        agentRuntimeArn=runtime_arn(),
        runtimeSessionId=str(uuid.uuid4()),  # a new session, so a fresh microVM, for every trial
        payload=json.dumps({'ticket': ticket}).encode(),
    )
    body = json.loads(response['response'].read())
    if 'error' in body:
        raise DeployedRuntimeError(f'the deployed runtime failed: {body["error"]}')
    return TriageOutcome.model_validate(body)


def run_workflow(ticket: str) -> TriageOutcome:
    """Run one end-to-end trial on the selected target, from fresh state."""
    if eval_target() == 'agentcore':
        return invoke_runtime(ticket)
    reset_fakes()  # every local trial starts from the same fresh state
    return run_triage_workflow(ticket)
