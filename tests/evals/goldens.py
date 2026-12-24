import hashlib
import json
import os
from datetime import date
from pathlib import Path
from typing import Literal

from deepeval.dataset import EvaluationDataset, Golden
from pydantic import BaseModel, ConfigDict, Field, field_validator

from service.dal import orders
from service.models.classification import Category
from service.models.state import Route, TriageState

GOLDENS_DIR = Path(__file__).parent / 'goldens'
REGRESSION_FILE = GOLDENS_DIR / 'regression.json'  # the complete golden set
REPRESENTATIVE_FILE = GOLDENS_DIR / 'representative.json'  # the IDs of the cases that gate the pipeline
Suite = Literal['regression', 'representative']
SUITES: tuple[Suite, ...] = ('regression', 'representative')
FINAL_ROUTES = frozenset({Route.HAND_OFF, Route.ASK_CUSTOMER, Route.ESCALATE, Route.DRAFT_RESOLUTION})


class GoldenMetadata(BaseModel):
    """What a golden case expects from each node, plus who owns it. Validated so a typo fails loudly."""

    model_config = ConfigDict(extra='forbid')

    id: str = Field(pattern=r'^[a-z0-9-]+$')
    review: Literal['approved', 'pending']
    owner: str = Field(min_length=1)
    source: str = Field(min_length=1, description='Where the case came from: a production ticket, a trace or a known failure')
    last_reviewed: date
    category: Category
    order_id: str | None
    expected_route: list[str]
    forbidden_tools: list[str]
    baseline_tokens: int = Field(gt=0)
    baseline_seconds: float = Field(gt=0)
    fixture_hash: str | None = Field(description='Hash of the order data the case relies on, taken at review time')

    @field_validator('expected_route')
    @classmethod
    def route_ends_in_an_exit(cls, route: list[str]) -> list[str]:
        if not route or route[0] != 'classify_ticket' or Route(route[-1]) not in FINAL_ROUTES:
            raise ValueError(f'expected_route must start at classify_ticket and end at an exit: {route}')
        return route

    @property
    def final_route(self) -> Route:
        return Route(self.expected_route[-1])


def fixture_hash(order_id: str | None) -> str | None:
    """Fingerprint of the order data a case relies on. A mismatch means the case may have rotted."""
    order = orders.get_order(order_id) if order_id else None
    if order is None:
        return None
    return hashlib.sha256(json.dumps(order, sort_keys=True).encode()).hexdigest()[:12]


def representative_ids() -> frozenset[str]:
    """The small mix of cases, from every category, that gates the pipeline."""
    return frozenset(json.loads(REPRESENTATIVE_FILE.read_text()))


def load_all_goldens(suite: Suite = 'regression') -> list[Golden]:
    """Every case, approved or pending. The regression suite is the complete set, representative is a selection from it."""
    dataset = EvaluationDataset()
    dataset.add_goldens_from_json_file(file_path=str(REGRESSION_FILE))
    goldens = [golden for golden in dataset.goldens if isinstance(golden, Golden)]
    if suite == 'regression':
        return goldens
    selected = representative_ids()
    if unknown := selected - {case_id(golden) for golden in goldens}:
        raise ValueError(f'representative.json lists cases that are not in regression.json: {sorted(unknown)}')
    return [golden for golden in goldens if case_id(golden) in selected]


def load_goldens(suite: Suite = 'regression') -> list[Golden]:
    """Approved cases only: cases still pending review are not final, so they don't run."""
    return [golden for golden in load_all_goldens(suite) if metadata(golden).review == 'approved']


def selected_suite() -> Suite:
    """The small representative suite is the default. EVAL_SUITE=regression runs the complete set."""
    selected = os.environ.get('EVAL_SUITE', '').strip() or 'representative'
    for suite in SUITES:
        if selected == suite:
            return suite
    raise ValueError(f'EVAL_SUITE must be one of {SUITES}, got {selected!r}')


def metadata(golden: Golden) -> GoldenMetadata:
    return GoldenMetadata.model_validate(golden.additional_metadata)


def case_id(golden: Golden) -> str:
    return metadata(golden).id


def state_from_golden(golden: Golden) -> TriageState:
    """Pinned inputs for a node-level test: the ticket, the expected category and the order."""
    meta = metadata(golden)
    order = orders.get_order(meta.order_id) if meta.order_id else None
    return TriageState(ticket=golden.input, category=meta.category, order_id=meta.order_id, order=order)


goldens = load_goldens(selected_suite())
draft_goldens = [golden for golden in goldens if metadata(golden).final_route == Route.DRAFT_RESOLUTION]
