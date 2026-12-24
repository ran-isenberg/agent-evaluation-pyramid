import aws_cdk as cdk
from aws_cdk.assertions import Match, Template

from cdk.agent_eval.constants import RUNTIME_NAME, STACK_NAME
from cdk.agent_eval.stack import AgentEvaluationPyramidStack
from service.models.config import AGENT_MODEL_ID


def _template(tmp_path) -> Template:
    # the code asset must exist at synth time, so give it an empty folder
    asset = tmp_path / 'build' / 'agent'
    asset.mkdir(parents=True)
    (asset / 'main.py').write_text('')
    app = cdk.App(outdir=str(tmp_path / 'cdk.out'))
    env = cdk.Environment(account='123456789012', region='us-east-1')
    stack = AgentEvaluationPyramidStack(app, STACK_NAME, code_dir=str(asset), env=env)
    return Template.from_stack(stack)


def test_runtime_is_python_3_14_code_deploy_with_tracing(tmp_path):
    template = _template(tmp_path)
    template.has_resource_properties(
        'AWS::BedrockAgentCore::Runtime',
        {
            'AgentRuntimeName': RUNTIME_NAME,
            'AgentRuntimeArtifact': {'CodeConfiguration': Match.object_like({'Runtime': 'PYTHON_3_14', 'EntryPoint': ['main.py']})},
            'EnvironmentVariables': Match.object_like({'OBSERVABILITY_ENABLED': 'true'}),
        },
    )


def test_runtime_role_may_invoke_only_the_agent_model(tmp_path):
    template = _template(tmp_path)
    policies = template.find_resources('AWS::IAM::Policy')
    statements = [statement for policy in policies.values() for statement in policy['Properties']['PolicyDocument']['Statement']]
    bedrock = [statement for statement in statements if 'bedrock:InvokeModel' in statement['Action']]
    assert len(bedrock) == 1
    assert AGENT_MODEL_ID in str(bedrock[0]['Resource'])


def test_stack_outputs_the_runtime_arn_for_the_evals(tmp_path):
    template = _template(tmp_path)
    template.has_output('AgentRuntimeArn', {})
