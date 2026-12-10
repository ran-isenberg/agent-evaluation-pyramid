from service.logic import nodes
from service.logic.gates import gate_has_order_id, gate_order_found
from service.models.state import Route

ASK_FOR_ORDER_ID = 'Thanks for reaching out. Could you share the order ID this is about, so we can look into it?'
ESCALATED = 'Thanks for reaching out. We could not find this order, so a support engineer will follow up with you shortly.'


def run_triage_workflow(ticket: str) -> str:
    """classify_ticket -> gate_has_order_id -> lookup_order -> gate_order_found -> draft_resolution."""
    state = nodes.classify_ticket(ticket)
    if gate_has_order_id(state) == Route.ASK_CUSTOMER:
        return ASK_FOR_ORDER_ID
    state = nodes.lookup_order(state)
    if gate_order_found(state) == Route.ESCALATE:
        return ESCALATED
    return nodes.draft_resolution(state)
