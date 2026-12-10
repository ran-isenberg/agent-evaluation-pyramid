from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Route(str, Enum):
    LOOKUP_ORDER = 'lookup_order'
    ASK_CUSTOMER = 'ask_customer'
    DRAFT_RESOLUTION = 'draft_resolution'
    ESCALATE = 'escalate'


class TriageState(BaseModel):
    """State passed between the nodes of the triage workflow."""

    ticket: str
    category: str | None = None
    order_id: str | None = None
    order: dict[str, Any] | None = None
    tool_calls: list[str] = Field(default_factory=list)
    tokens: int = 0
