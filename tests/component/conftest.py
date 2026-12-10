import pytest

from service.models.config import get_agent_config


@pytest.fixture(scope='session', autouse=True)
def agent_config():
    """Evals call Amazon Bedrock: fail fast with a clear message when AWS_REGION is not set."""
    return get_agent_config()
