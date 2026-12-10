from service.logic import workflow
from service.models.state import TriageState


def _patch_nodes(mocker, order_id):
    mocker.patch.object(workflow.nodes, 'classify_ticket', return_value=TriageState(ticket='t', category='billing', order_id=order_id))
    return mocker.patch.object(workflow.nodes, 'draft_resolution', return_value='drafted reply')


def test_asks_customer_when_no_order_id(mocker):
    draft = _patch_nodes(mocker, order_id=None)
    assert workflow.run_triage_workflow('t') == workflow.ASK_FOR_ORDER_ID
    draft.assert_not_called()


def test_escalates_when_order_not_found(mocker):
    draft = _patch_nodes(mocker, order_id='A-9999')
    assert workflow.run_triage_workflow('t') == workflow.ESCALATED
    draft.assert_not_called()


def test_drafts_resolution_for_known_order(mocker):
    draft = _patch_nodes(mocker, order_id='A-1042')
    assert workflow.run_triage_workflow('t') == 'drafted reply'
    state = draft.call_args.args[0]
    assert state.order['id'] == 'A-1042'
