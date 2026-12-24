"""Golden set health: look at every case's history, not just the suite average.

A suite can look fine on average while single cases have gone bad. This report flags each case:

- dead: fails every recent run. The task, its reference answer or the grader is probably broken.
- saturated: a case outside the representative suite that passes every run. Keep it as a guard, and write a harder one.
- flaky: passes only sometimes. Look for non-determinism or an ambiguous expected answer.
- drifting: the judge score keeps falling, even while it still passes.
- regressed: the pass rate dropped after the agent model or the judge changed.
- errors: a run errored, for example the judge never returned a valid reply.
- stale: nobody reviewed the case in the last 90 days.
- rotted: the order data the case relies on changed since it was reviewed.
- no-data: the case never ran.

    python -m tests.evals.golden_health [--strict]
"""

import argparse
import sys
from collections import defaultdict
from datetime import date
from itertools import groupby
from statistics import mean

from deepeval.dataset import Golden
from pydantic import BaseModel

from tests.evals.goldens import case_id, fixture_hash, load_all_goldens, metadata, representative_ids
from tests.evals.results import EvalRecord, load_records

WINDOW = 10  # the most recent results per case and test
MIN_RUNS = 5  # fewer results than this are too few to judge
STALE_AFTER_DAYS = 90
FLAKY_BAND = (0.2, 0.8)
SCORE_DROP = 0.15
VERSION_DROP = 0.3
BLOCKING_FLAGS = frozenset({'dead', 'regressed', 'stale', 'rotted'})


class CaseHealth(BaseModel):
    case_id: str
    representative: bool
    review: str
    runs: int
    pass_rate: float | None
    flags: list[str]


def _pass_rate(records: list[EvalRecord]) -> float | None:
    graded = [entry for entry in records if entry.outcome != 'error']
    return sum(entry.outcome == 'passed' for entry in graded) / len(graded) if graded else None


def _history_flags(records: list[EvalRecord], representative: bool) -> set[str]:
    """Flags from one test's history of a case, oldest record first."""
    flags: set[str] = set()
    recent = records[-WINDOW:]
    rate = _pass_rate(recent)
    if any(entry.outcome == 'error' for entry in recent):
        flags.add('errors')
    if rate is not None and len(recent) >= MIN_RUNS:
        if rate == 0:
            flags.add('dead')
        elif rate == 1 and len(recent) >= WINDOW and not representative:
            flags.add('saturated')
        elif FLAKY_BAND[0] < rate < FLAKY_BAND[1]:
            flags.add('flaky')
    scores = [entry.score for entry in records if entry.score is not None]
    if len(scores) >= 2 * MIN_RUNS and mean(scores[-MIN_RUNS:]) <= mean(scores[-2 * MIN_RUNS : -MIN_RUNS]) - SCORE_DROP:
        flags.add('drifting')
    versions = [list(group) for _, group in groupby(records, key=lambda entry: (entry.agent_model, entry.judge_fingerprint))]
    if len(versions) >= 2 and len(versions[-1]) >= MIN_RUNS and len(versions[-2]) >= MIN_RUNS:
        before, after = _pass_rate(versions[-2]), _pass_rate(versions[-1])
        if before is not None and after is not None and after <= before - VERSION_DROP:
            flags.add('regressed')
    return flags


def case_health(golden: Golden, records: list[EvalRecord], today: date) -> CaseHealth:
    meta = metadata(golden)
    representative = case_id(golden) in representative_ids()
    flags: set[str] = set()
    if (today - meta.last_reviewed).days > STALE_AFTER_DAYS:
        flags.add('stale')
    if meta.fixture_hash != fixture_hash(meta.order_id):
        flags.add('rotted')
    if not records:
        flags.add('no-data')
    by_test: dict[str, list[EvalRecord]] = defaultdict(list)
    for entry in sorted(records, key=lambda entry: entry.timestamp):
        by_test[entry.test].append(entry)
    for test_records in by_test.values():
        flags |= _history_flags(test_records, representative)
    recent = [entry for test_records in by_test.values() for entry in test_records[-WINDOW:]]
    rate = _pass_rate(recent)
    return CaseHealth(
        case_id=case_id(golden),
        representative=representative,
        review=meta.review,
        runs=len(records),
        pass_rate=None if rate is None else round(rate, 2),
        flags=sorted(flags),
    )


def health_report(today: date | None = None) -> list[CaseHealth]:
    today = today or date.today()
    records_by_case: dict[str, list[EvalRecord]] = defaultdict(list)
    for entry in load_records():
        records_by_case[entry.case_id].append(entry)
    return [case_health(golden, records_by_case[case_id(golden)], today) for golden in load_all_goldens()]


def print_report(report: list[CaseHealth]) -> None:
    groups = {
        'representative suite': [case for case in report if case.representative],
        'regression suite only': [case for case in report if not case.representative],
    }
    for name, cases in groups.items():
        rates = [case.pass_rate for case in cases if case.pass_rate is not None]
        average = f'{mean(rates):.0%}' if rates else 'n/a'
        print(f'\n{name}: average pass rate {average}, but look at each case:')
        for case in cases:
            rate = 'n/a' if case.pass_rate is None else f'{case.pass_rate:.0%}'
            flags = ', '.join(case.flags) or 'ok'
            print(f'  {case.case_id:<50} {case.review:<9} runs={case.runs:<4} pass={rate:<5} {flags}')


def main() -> None:
    parser = argparse.ArgumentParser(description='Golden set health report')
    parser.add_argument('--strict', action='store_true', help=f'exit 1 when an approved case is {", ".join(sorted(BLOCKING_FLAGS))}')
    args = parser.parse_args()
    report = health_report()
    print_report(report)
    blocking = [case for case in report if case.review == 'approved' and BLOCKING_FLAGS & set(case.flags)]
    if args.strict and blocking:
        sys.exit(f'{len(blocking)} approved golden case(s) need attention')


if __name__ == '__main__':
    main()
