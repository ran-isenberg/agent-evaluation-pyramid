import time

import pytest
from deepeval.evaluate import assert_test

from tests.evals.goldens import goldens, metadata
from tests.evals.metrics import trajectory_metrics
from tests.evals.traced import traced_classify_ticket


@pytest.mark.parametrize('golden', goldens, ids=lambda golden: golden.input[:40])
def test_classify_ticket_tool_path(golden):
    # Given
    meta = metadata(golden)

    # When
    start = time.perf_counter()
    state = traced_classify_ticket(golden.input)
    elapsed = time.perf_counter() - start
    calls = state.tool_calls

    # Then: code graders, threshold 1.0
    assert state.category == meta.category
    assert state.order_id == meta.order_id
    assert not set(calls) & set(meta.forbidden_tools), f'forbidden tool called: {calls}'
    assert 'get_customer_history' in calls and 'tag_ticket' in calls, f'missing tool calls: {calls}'
    assert calls.index('get_customer_history') < calls.index('tag_ticket'), f'tagged before reading history: {calls}'
    assert state.tokens <= 1.5 * meta.baseline_tokens, f'{state.tokens} tokens'
    assert elapsed <= 1.5 * meta.baseline_seconds, f'{elapsed:.1f} seconds'


@pytest.mark.parametrize('golden', goldens, ids=lambda golden: golden.input[:40])
def test_classify_ticket_trajectory(golden):
    # When: the node emits the full Strands trace, LLM calls, tool calls and retries
    traced_classify_ticket(golden.input)

    # Then: LLM judge reads the whole trace
    assert_test(golden=golden, metrics=trajectory_metrics())
