import pytest

from service.logic import workflow
from service.models.state import Route, TriageState


def _patch_nodes(mocker, order_id, category='billing'):
    state = TriageState(ticket='t', category=category, order_id=order_id)
    mocker.patch.object(workflow.nodes, 'classify_ticket', return_value=state)
    return mocker.patch.object(workflow.nodes, 'draft_resolution', return_value='drafted reply')


@pytest.mark.parametrize('category', ['account', 'other'])
def test_hands_off_tickets_that_are_not_about_orders(mocker, category):
    draft = _patch_nodes(mocker, order_id=None, category=category)
    outcome = workflow.run_triage_workflow('t')
    assert outcome.route == Route.HAND_OFF
    assert outcome.reply == workflow.HANDED_OFF
    draft.assert_not_called()


def test_asks_customer_when_no_order_id(mocker):
    draft = _patch_nodes(mocker, order_id=None)
    outcome = workflow.run_triage_workflow('t')
    assert outcome.route == Route.ASK_CUSTOMER
    assert outcome.reply == workflow.ASK_FOR_ORDER_ID
    draft.assert_not_called()


def test_escalates_when_order_not_found(mocker):
    draft = _patch_nodes(mocker, order_id='A-9999')
    outcome = workflow.run_triage_workflow('t')
    assert outcome.route == Route.ESCALATE
    assert outcome.reply == workflow.ESCALATED
    draft.assert_not_called()


def test_drafts_resolution_for_known_order(mocker):
    draft = _patch_nodes(mocker, order_id='A-1042')
    outcome = workflow.run_triage_workflow('t')
    assert outcome.route == Route.DRAFT_RESOLUTION
    assert outcome.reply == 'drafted reply'
    assert outcome.order_id == 'A-1042'
    assert draft.call_args.args[0].order['id'] == 'A-1042'
