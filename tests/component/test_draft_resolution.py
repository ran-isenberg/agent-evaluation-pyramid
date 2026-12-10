import pytest
from deepeval.evaluate import assert_test

from tests.evals.goldens import draft_goldens, state_from_golden
from tests.evals.traced import traced_draft_resolution


@pytest.mark.parametrize('golden', draft_goldens, ids=lambda golden: golden.input[:40])
def test_draft_resolution(golden):
    # Given: pinned ticket, category and order from the golden case
    state = state_from_golden(golden)

    # When: the node runs, its span scores itself with resolution_quality
    traced_draft_resolution(state)

    # Then
    assert_test(golden=golden)
