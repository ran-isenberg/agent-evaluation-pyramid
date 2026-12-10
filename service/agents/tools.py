from typing import Any

from strands import tool

from service.dal import helpdesk, orders


@tool
def get_customer_history(customer_id: str) -> dict[str, Any]:
    """Return the customer's past tickets and order IDs. Read-only.

    Args:
        customer_id: The customer ID, for example C-381.
    """
    return helpdesk.get_history(customer_id)


@tool
def search_orders(customer_id: str, query: str) -> list[dict[str, Any]]:
    """Search the customer's orders by free text. Read-only.

    Args:
        customer_id: The customer ID, for example C-381.
        query: Words to match against the order, such as an item name.
    """
    return orders.search_orders(customer_id, query)


@tool
def tag_ticket(category: str) -> str:
    """Set the category of the current ticket in the helpdesk.

    Args:
        category: One of billing, shipping, returns, account or other.
    """
    return helpdesk.tag_current_ticket(category)
