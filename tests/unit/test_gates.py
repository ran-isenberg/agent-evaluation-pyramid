import pytest

from service.logic.gates import gate_has_order_id, gate_in_scope, gate_order_found
from service.models.state import Route, TriageState


@pytest.mark.parametrize(
    'order_id, expected_route',
    [
        ('A-1042', Route.LOOKUP_ORDER),
        (None, Route.ASK_CUSTOMER),
        ('', Route.ASK_CUSTOMER),
    ],
)
def test_gate_has_order_id_routes(order_id, expected_route):
    state = TriageState(ticket='Where is my refund?', order_id=order_id)
    assert gate_has_order_id(state) == expected_route


def test_gate_order_found_drafts_when_order_exists():
    state = TriageState(ticket='Where is my order?', order_id='A-2088', order={'id': 'A-2088'})
    assert gate_order_found(state) == Route.DRAFT_RESOLUTION


def test_gate_order_found_escalates_when_order_missing():
    state = TriageState(ticket='Where is my order?', order_id='A-9999', order=None)
    assert gate_order_found(state) == Route.ESCALATE


@pytest.mark.parametrize(
    'category, expected_route',
    [
        ('billing', Route.CHECK_ORDER_ID),
        ('shipping', Route.CHECK_ORDER_ID),
        ('returns', Route.CHECK_ORDER_ID),
        ('account', Route.HAND_OFF),
        ('other', Route.HAND_OFF),
        (None, Route.HAND_OFF),
    ],
)
def test_gate_in_scope_routes(category, expected_route):
    state = TriageState(ticket='t', category=category)
    assert gate_in_scope(state) == expected_route
