from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Route(str, Enum):
    CHECK_ORDER_ID = 'check_order_id'
    HAND_OFF = 'hand_off'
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


class TriageOutcome(BaseModel):
    """What the workflow decided, as data. The route is graded by code, the reply text by a judge."""

    route: Route
    reply: str
    category: str | None = None
    order_id: str | None = None
