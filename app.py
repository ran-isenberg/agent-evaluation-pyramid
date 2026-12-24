#!/usr/bin/env python3
import os

import aws_cdk as cdk

from cdk.agent_eval.constants import STACK_NAME
from cdk.agent_eval.stack import AgentEvaluationPyramidStack

app = cdk.App()
AgentEvaluationPyramidStack(
    app,
    STACK_NAME,
    env=cdk.Environment(account=os.environ.get('CDK_DEFAULT_ACCOUNT'), region=os.environ.get('CDK_DEFAULT_REGION', 'us-east-1')),
)
app.synth()
