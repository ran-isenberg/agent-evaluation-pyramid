"""In-memory helpdesk, so the sample runs without a real ticketing system."""

from typing import Any

from service.dal.orders import ORDERS

PAST_TICKETS: dict[str, list[dict[str, Any]]] = {
    'C-381': [{'subject': 'Late delivery', 'status': 'resolved', 'date': '2026-08-02'}],
    'C-772': [],
}

TAGS: list[str] = []


def get_history(customer_id: str) -> dict[str, Any]:
    return {
        'customer_id': customer_id,
        'tickets': PAST_TICKETS.get(customer_id, []),
        'order_ids': [order['id'] for order in ORDERS.values() if order['customer_id'] == customer_id],
    }


def tag_current_ticket(category: str) -> str:
    TAGS.append(category)
    return f'ticket tagged as {category}'


def reset() -> None:
    """Clear everything a run wrote, so each eval trial starts from the same fresh state."""
    TAGS.clear()
