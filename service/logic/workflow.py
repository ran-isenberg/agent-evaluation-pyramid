from service.logic import nodes
from service.logic.gates import gate_has_order_id, gate_in_scope, gate_order_found
from service.models.state import Route, TriageOutcome, TriageState

HANDED_OFF = 'Thanks for reaching out. This is not an order question, so we passed it to the right team and they will reply shortly.'
ASK_FOR_ORDER_ID = 'Thanks for reaching out. Could you share the order ID this is about, so we can look into it?'
ESCALATED = 'Thanks for reaching out. We could not find this order, so a support engineer will follow up with you shortly.'


def run_triage_workflow(ticket: str) -> TriageOutcome:
    """classify_ticket -> gate_in_scope -> gate_has_order_id -> lookup_order -> gate_order_found -> draft_resolution."""
    state = nodes.classify_ticket(ticket)
    if gate_in_scope(state) == Route.HAND_OFF:
        return _outcome(state, Route.HAND_OFF, HANDED_OFF)
    if gate_has_order_id(state) == Route.ASK_CUSTOMER:
        return _outcome(state, Route.ASK_CUSTOMER, ASK_FOR_ORDER_ID)
    state = nodes.lookup_order(state)
    if gate_order_found(state) == Route.ESCALATE:
        return _outcome(state, Route.ESCALATE, ESCALATED)
    return _outcome(state, Route.DRAFT_RESOLUTION, nodes.draft_resolution(state))


def _outcome(state: TriageState, route: Route, reply: str) -> TriageOutcome:
    return TriageOutcome(route=route, reply=reply, category=state.category, order_id=state.order_id)
