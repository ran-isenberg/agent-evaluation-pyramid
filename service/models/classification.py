from typing import Literal

from pydantic import BaseModel, Field

Category = Literal['billing', 'shipping', 'returns', 'account', 'other']


class Classification(BaseModel):
    """Structured output of the classify_ticket agent."""

    category: Category = Field(description='The ticket category')
    order_id: str | None = Field(default=None, description='The order ID the ticket is about, or null if it is not stated or ambiguous')
