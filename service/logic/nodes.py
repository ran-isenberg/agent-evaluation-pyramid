from strands import Agent

from service.agents.triage_agents import classifier_agent, resolution_agent
from service.dal import orders
from service.models.classification import Classification
from service.models.state import TriageState


def tool_calls(agent: Agent) -> list[str]:
    """Tool names, in the order the agent called them."""
    return [block['toolUse']['name'] for message in agent.messages for block in message['content'] if 'toolUse' in block]


def classify_ticket(ticket: str) -> TriageState:
    """Agentic node: categorize the ticket and find the order it is about."""
    agent = classifier_agent()
    result = agent(ticket, structured_output_model=Classification)
    classification = result.structured_output
    if not isinstance(classification, Classification):
        raise ValueError('classify_ticket returned no classification')
    return TriageState(
        ticket=ticket,
        category=classification.category,
        order_id=classification.order_id,
        tool_calls=tool_calls(agent),
        tokens=result.metrics.accumulated_usage['totalTokens'],
    )


def lookup_order(state: TriageState) -> TriageState:
    """Code node: load the order the ticket refers to."""
    order = orders.get_order(state.order_id) if state.order_id else None
    return state.model_copy(update={'order': order})


def resolution_prompt(state: TriageState) -> str:
    return f'Ticket: {state.ticket}\nOrder: {state.order}'


def draft_resolution(state: TriageState) -> str:
    """Agentic node: write the reply to the customer."""
    return str(resolution_agent()(resolution_prompt(state)))
