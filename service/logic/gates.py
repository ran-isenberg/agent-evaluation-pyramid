from service.models.state import Route, TriageState


def gate_has_order_id(state: TriageState) -> Route:
    """Code node: continue to the order lookup only when the ticket names an order."""
    if state.order_id:
        return Route.LOOKUP_ORDER
    return Route.ASK_CUSTOMER


def gate_order_found(state: TriageState) -> Route:
    """Code node: draft a reply only for an order we found, otherwise escalate to a human."""
    if state.order is not None:
        return Route.DRAFT_RESOLUTION
    return Route.ESCALATE
