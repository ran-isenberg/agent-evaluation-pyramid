from aws_cdk import CfnOutput, Stack
from constructs import Construct

from cdk.agent_eval.agent_construct import TriageAgentRuntime
from cdk.agent_eval.constants import BUILD_AGENT_DIR


class AgentEvaluationPyramidStack(Stack):
    def __init__(self, scope: Construct, id: str, *, code_dir: str = BUILD_AGENT_DIR, **kwargs) -> None:
        super().__init__(scope, id, **kwargs)

        agent = TriageAgentRuntime(self, 'Agent', code_dir=code_dir)

        # the end-to-end evals read this stack output when EVAL_TARGET=agentcore
        CfnOutput(self, 'AgentRuntimeArn', value=agent.runtime.agent_runtime_arn)
