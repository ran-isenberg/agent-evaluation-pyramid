from typing import Annotated

from aws_lambda_env_modeler import get_environment_variables
from pydantic import BaseModel, Field

AGENT_MODEL_ID = 'global.anthropic.claude-sonnet-5-5'


class AgentConfig(BaseModel):
    AWS_REGION: Annotated[str, Field(min_length=1)]


def get_agent_config() -> AgentConfig:
    """Agent settings from the environment, validated once and cached."""
    return get_environment_variables(model=AgentConfig)
