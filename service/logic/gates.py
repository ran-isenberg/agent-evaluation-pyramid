from service.models.state import Route, TriageState

ORDER_CATEGORIES = frozenset({'billing', 'shipping', 'returns'})


def gate_in_scope(state: TriageState) -> Route:
    """Code node: this workflow handles order tickets only, everything else goes to another team."""
    if state.category in ORDER_CATEGORIES:
        return Route.CHECK_ORDER_ID
    return Route.HAND_OFF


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
