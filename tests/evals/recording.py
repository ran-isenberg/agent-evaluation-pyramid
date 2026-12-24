"""A pytest hook that records the outcome of every eval test that runs on a golden case.

Import it into a conftest.py. A failed assertion is a failure. Any other exception, such as a judge
that never returned a valid reply, is an error, never a score.
"""

from typing import Any

import pytest

from tests.evals.results import Outcome, new_record, record


def outcome_of(passed: bool, exception: BaseException | None) -> Outcome:
    if passed:
        return 'passed'
    if isinstance(exception, AssertionError):
        return 'failed'
    return 'error'


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[Any]):
    report = yield
    golden = getattr(item, 'callspec', None) and item.callspec.params.get('golden')  # type: ignore[attr-defined]
    if report.when == 'call' and golden is not None:
        exception = call.excinfo.value if call.excinfo is not None else None
        record(new_record(golden, test=getattr(item, 'originalname', item.name), outcome=outcome_of(report.passed, exception)))
    return report
