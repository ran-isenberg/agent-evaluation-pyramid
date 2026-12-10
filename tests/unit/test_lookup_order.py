from service.logic.nodes import lookup_order
from service.models.state import TriageState


def test_lookup_order_loads_known_order():
    state = lookup_order(TriageState(ticket='t', order_id='A-1042'))
    assert state.order is not None
    assert state.order['customer_id'] == 'C-381'
    assert len(state.order['charges']) == 2


def test_lookup_order_leaves_unknown_order_empty():
    state = lookup_order(TriageState(ticket='t', order_id='A-9999'))
    assert state.order is None


def test_lookup_order_without_order_id():
    state = lookup_order(TriageState(ticket='t'))
    assert state.order is None
