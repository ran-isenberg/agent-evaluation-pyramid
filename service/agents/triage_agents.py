from strands import Agent
from strands.models import BedrockModel

from service.agents.prompts import CLASSIFY_PROMPT, RESOLUTION_PROMPT
from service.agents.tools import get_customer_history, search_orders, tag_ticket
from service.models.config import AGENT_MODEL_ID, get_agent_config


def _model() -> BedrockModel:
    # no temperature: Claude 5.5 models reject sampling parameters
    return BedrockModel(model_id=AGENT_MODEL_ID, region_name=get_agent_config().AWS_REGION)


def classifier_agent() -> Agent:
    return Agent(
        name='classify_ticket',
        model=_model(),
        system_prompt=CLASSIFY_PROMPT,
        tools=[get_customer_history, search_orders, tag_ticket],
        callback_handler=None,
    )


def resolution_agent() -> Agent:
    return Agent(
        name='draft_resolution',
        model=_model(),
        system_prompt=RESOLUTION_PROMPT,
        tools=[get_customer_history],
        callback_handler=None,
    )
