"""Every eval result, appended to a JSONL file, so golden cases can be judged on their history."""

import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from deepeval.dataset import Golden
from pydantic import BaseModel, Field

from service.models.config import AGENT_MODEL_ID
from service.models.state import Route
from tests.evals.baseline import judge_fingerprint
from tests.evals.goldens import case_id

DEFAULT_RESULTS_FILE = Path(__file__).parents[2] / '.eval-results' / 'results.jsonl'
Outcome = Literal['passed', 'failed', 'error']


class EvalRecord(BaseModel):
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    case_id: str
    test: str
    trial: int | None = None
    outcome: Outcome
    score: float | None = None
    route: Route | None = None  # the exit an end-to-end trial took, so a wrong exit can be diagnosed
    agent_model: str = AGENT_MODEL_ID
    judge_fingerprint: str = Field(default_factory=judge_fingerprint)


def results_file() -> Path:
    """EVAL_RESULTS_FILE moves the history, for example to a path your CI keeps between runs."""
    return Path(os.environ.get('EVAL_RESULTS_FILE', DEFAULT_RESULTS_FILE))


def new_record(
    golden: Golden, test: str, outcome: Outcome, trial: int | None = None, score: float | None = None, route: Route | None = None
) -> EvalRecord:
    return EvalRecord(case_id=case_id(golden), test=test, trial=trial, outcome=outcome, score=score, route=route)


def record(entry: EvalRecord, path: Path | None = None) -> None:
    path = path or results_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a') as results:
        results.write(entry.model_dump_json() + '\n')


def load_records(path: Path | None = None) -> list[EvalRecord]:
    path = path or results_file()
    if not path.exists():
        return []
    return [EvalRecord.model_validate_json(line) for line in path.read_text().splitlines() if line.strip()]
