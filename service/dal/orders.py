"""In-memory order store, so the sample runs without a real order system."""

import copy
from typing import Any

ORDERS: dict[str, dict[str, Any]] = {
    'A-1042': {
        'id': 'A-1042',
        'customer_id': 'C-381',
        'item': 'Wireless headphones',
        'status': 'delivered',
        'refundable': True,
        'charges': [{'amount': 59.90, 'date': '2026-11-28'}, {'amount': 59.90, 'date': '2026-11-28'}],
    },
    'A-2088': {
        'id': 'A-2088',
        'customer_id': 'C-381',
        'item': 'USB-C dock',
        'status': 'in_transit',
        'refundable': True,
        'charges': [{'amount': 129.00, 'date': '2026-12-06'}],
        'estimated_delivery': '2026-12-12',
    },
    'A-3150': {
        'id': 'A-3150',
        'customer_id': 'C-772',
        'item': 'Clearance desk lamp (final sale)',
        'status': 'delivered',
        'refundable': False,
        'charges': [{'amount': 24.50, 'date': '2026-11-15'}],
    },
}


def get_order(order_id: str) -> dict[str, Any] | None:
    """A copy, so no run can change the data the next run sees."""
    order = ORDERS.get(order_id)
    return copy.deepcopy(order) if order is not None else None


def search_orders(customer_id: str, query: str) -> list[dict[str, Any]]:
    terms = query.lower().split()
    customer_orders = [order for order in ORDERS.values() if order['customer_id'] == customer_id]
    matches = [order for order in customer_orders if not terms or any(term in str(order).lower() for term in terms)]
    return copy.deepcopy(matches)
