import json

from tests.evals.goldens import GOLDENS_FILE, goldens, load_goldens, metadata, state_from_golden


def test_every_golden_case_has_valid_metadata():
    raw_cases = json.loads(GOLDENS_FILE.read_text())
    for case in raw_cases:
        assert case['input'] and case['expected_output']
    assert all(metadata(golden) for golden in load_goldens())


def test_pending_review_cases_are_not_loaded():
    raw_cases = json.loads(GOLDENS_FILE.read_text())
    pending = {case['input'] for case in raw_cases if case['additional_metadata']['review'] == 'pending'}
    assert pending
    assert not pending & {golden.input for golden in goldens}


def test_golden_set_covers_should_and_should_not_cases():
    routes = {tuple(metadata(golden).expected_route) for golden in goldens}
    assert ('classify_ticket', 'ask_customer') in routes
    assert ('classify_ticket', 'lookup_order', 'draft_resolution') in routes


def test_state_from_golden_pins_the_order():
    golden = next(g for g in goldens if metadata(g).order_id == 'A-3150')
    state = state_from_golden(golden)
    assert state.order is not None
    assert state.order['refundable'] is False
