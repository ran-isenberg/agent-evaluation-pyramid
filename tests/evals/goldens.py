from pathlib import Path
from typing import Literal

from deepeval.dataset import EvaluationDataset, Golden
from pydantic import BaseModel

from service.dal import orders
from service.models.state import TriageState

GOLDENS_FILE = Path(__file__).parent / 'goldens' / 'triage.json'


class GoldenMetadata(BaseModel):
    """What a golden case expects from each node. Validated so a typo fails loudly."""

    review: Literal['approved', 'pending']
    category: str
    order_id: str | None
    expected_route: list[str]
    forbidden_tools: list[str]
    baseline_tokens: int
    baseline_seconds: float


def load_goldens(path: Path = GOLDENS_FILE) -> list[Golden]:
    """Approved golden cases only: cases still pending review are not final, so they don't run."""
    dataset = EvaluationDataset()
    dataset.add_goldens_from_json_file(file_path=str(path))
    single_turn = [golden for golden in dataset.goldens if isinstance(golden, Golden)]
    return [golden for golden in single_turn if metadata(golden).review == 'approved']


def metadata(golden: Golden) -> GoldenMetadata:
    return GoldenMetadata.model_validate(golden.additional_metadata)


def state_from_golden(golden: Golden) -> TriageState:
    """Pinned inputs for a node-level test: the ticket, the expected category and the order."""
    meta = metadata(golden)
    order = orders.get_order(meta.order_id) if meta.order_id else None
    return TriageState(ticket=golden.input, category=meta.category, order_id=meta.order_id, order=order)


goldens = load_goldens()
draft_goldens = [golden for golden in goldens if 'draft_resolution' in metadata(golden).expected_route]
