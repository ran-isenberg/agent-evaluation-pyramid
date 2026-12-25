from typing import Literal

from pydantic import BaseModel, Field

Category = Literal['billing', 'shipping', 'returns', 'account', 'other']


class Classification(BaseModel):
    """Structured output of the classify_ticket agent."""

    category: Category = Field(description='The ticket category')
    order_id: str | None = Field(
        default=None,
        description='The order ID exactly as the ticket states it, even if it is not in the customer history. If none is stated, the single matching order, or null',
    )
