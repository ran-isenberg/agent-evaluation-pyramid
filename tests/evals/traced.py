"""DeepEval instrumentation for the workflow nodes.

The service code has no evaluation dependency. These wrappers add the @observe spans that the
component and trajectory evals grade, and instrument_strands() nests every Strands model call
and tool call under them.
"""

from deepeval.integrations.strands import instrument_strands
from deepeval.tracing import observe, update_current_span

from service.logic import nodes
from service.models.state import TriageState
from tests.evals.metrics import resolution_quality

instrument_strands()


@observe(type='agent', name='classify_ticket')
def traced_classify_ticket(ticket: str) -> TriageState:
    return nodes.classify_ticket(ticket)


@observe(type='agent', name='draft_resolution', metrics=[resolution_quality])
def traced_draft_resolution(state: TriageState) -> str:
    reply = nodes.draft_resolution(state)
    update_current_span(input=nodes.resolution_prompt(state), output=reply)
    return reply
