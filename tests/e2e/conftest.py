import pytest

from service.dal import reset_fakes
from service.models.config import get_agent_config
from tests.evals.recording import pytest_runtest_makereport  # noqa: F401  records every eval outcome


@pytest.fixture(scope='session', autouse=True)
def agent_config():
    """Evals call Amazon Bedrock: fail fast with a clear message when AWS_REGION is not set."""
    return get_agent_config()


@pytest.fixture(autouse=True)
def fresh_fakes():
    """Every test starts from fresh fake state, so no test sees another test's writes."""
    reset_fakes()
    yield
    reset_fakes()
