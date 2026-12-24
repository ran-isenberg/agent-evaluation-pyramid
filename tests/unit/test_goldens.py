import pytest

from service.models.state import Route
from tests.evals import goldens as golden_set
from tests.evals.goldens import case_id, fixture_hash, load_all_goldens, load_goldens, metadata, selected_suite, state_from_golden


def test_every_case_has_valid_metadata():
    for golden in load_all_goldens():
        assert golden.input and golden.expected_output
        assert metadata(golden)


def test_case_ids_are_unique():
    ids = [case_id(golden) for golden in load_all_goldens()]
    assert len(ids) == len(set(ids))


def test_representative_suite_is_a_smaller_selection_of_the_complete_set():
    gate, complete = ({case_id(golden) for golden in load_goldens(suite)} for suite in ('representative', 'regression'))
    assert gate < complete


def test_representative_suite_covers_order_categories_and_earlier_failures():
    gate = [metadata(golden) for golden in load_goldens('representative')]
    assert {'billing', 'shipping', 'returns'} <= {meta.category for meta in gate}
    assert any('failure' in meta.source for meta in gate)
    assert any('failure' not in meta.source for meta in gate)


def test_representative_id_without_a_case_fails_loudly(mocker):
    mocker.patch.object(golden_set, 'representative_ids', return_value=frozenset({'no-such-case'}))
    with pytest.raises(ValueError, match='no-such-case'):
        load_all_goldens('representative')


def test_pending_review_cases_are_not_loaded():
    pending = {golden.input for golden in load_all_goldens() if metadata(golden).review == 'pending'}
    assert pending
    assert not pending & {golden.input for golden in load_goldens()}


def test_representative_suite_includes_tickets_that_must_exit_early():
    # without these negatives, an agent that drafts a reply for everything still scores well
    exits = {metadata(golden).final_route for golden in load_goldens('representative')}
    assert {Route.HAND_OFF, Route.ASK_CUSTOMER, Route.ESCALATE} <= exits
    assert Route.DRAFT_RESOLUTION in exits


def test_order_data_has_not_changed_since_review():
    # a mismatch means the case may have rotted: re-review it, then update its fixture_hash
    for golden in load_all_goldens():
        assert metadata(golden).fixture_hash == fixture_hash(metadata(golden).order_id), metadata(golden).id


def test_state_from_golden_pins_the_order():
    golden = next(g for g in load_goldens() if metadata(g).order_id == 'A-3150')
    state = state_from_golden(golden)
    assert state.order is not None
    assert state.order['refundable'] is False


def test_eval_suite_defaults_to_the_small_gate(monkeypatch):
    monkeypatch.delenv('EVAL_SUITE', raising=False)
    assert selected_suite() == 'representative'
    monkeypatch.setenv('EVAL_SUITE', '')  # the Makefile exports it empty when unset
    assert selected_suite() == 'representative'


def test_eval_suite_selects_the_complete_set(monkeypatch):
    monkeypatch.setenv('EVAL_SUITE', 'regression')
    assert selected_suite() == 'regression'


def test_unknown_eval_suite_fails_loudly(monkeypatch):
    monkeypatch.setenv('EVAL_SUITE', 'everything')
    with pytest.raises(ValueError):
        selected_suite()
