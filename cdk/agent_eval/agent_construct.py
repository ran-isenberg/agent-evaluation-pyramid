"""The triage workflow on Amazon Bedrock AgentCore Runtime, deployed as a direct code artifact."""

from aws_cdk import Aws
from aws_cdk import aws_bedrockagentcore as agentcore
from aws_cdk import aws_iam as iam
from constructs import Construct

from cdk.agent_eval.constants import BUILD_AGENT_DIR, FOUNDATION_MODEL, RUNTIME_NAME
from service.models.config import AGENT_MODEL_ID


def model_arns(profile_id: str, foundation_model: str) -> list[str]:
    """A global inference profile routes to any commercial Region, so the role may invoke the model in every one."""
    return [
        f'arn:aws:bedrock:{Aws.REGION}:{Aws.ACCOUNT_ID}:inference-profile/{profile_id}',
        f'arn:aws:bedrock:*::foundation-model/{foundation_model}',
        f'arn:aws:bedrock:::foundation-model/{foundation_model}',
    ]


class TriageAgentRuntime(Construct):
    def __init__(self, scope: Construct, id: str, *, code_dir: str = BUILD_AGENT_DIR) -> None:
        super().__init__(scope, id)

        self.runtime = agentcore.Runtime(
            self,
            'Runtime',
            runtime_name=RUNTIME_NAME,
            description='Support ticket triage workflow (Strands Agents), the agent evaluation pyramid sample',
            agent_runtime_artifact=agentcore.AgentRuntimeArtifact.from_code_asset(
                path=code_dir,
                runtime=agentcore.AgentCoreRuntime.PYTHON_3_14,
                entrypoint=['main.py'],
            ),
            environment_variables={
                'AWS_REGION': Aws.REGION,
                'OBSERVABILITY_ENABLED': 'true',
            },
            tracing_enabled=True,  # AgentCore Observability: runtime traces in CloudWatch, needs Transaction Search
        )

        self.runtime.role.add_to_principal_policy(
            iam.PolicyStatement(
                actions=['bedrock:InvokeModel', 'bedrock:InvokeModelWithResponseStream'],
                resources=model_arns(AGENT_MODEL_ID, FOUNDATION_MODEL),
            )
        )
