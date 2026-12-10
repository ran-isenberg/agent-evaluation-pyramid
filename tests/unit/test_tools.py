from service.agents.tools import get_customer_history, search_orders, tag_ticket
from service.dal import helpdesk


def test_get_customer_history_lists_customer_orders():
    history = get_customer_history('C-381')
    assert history['order_ids'] == ['A-1042', 'A-2088']


def test_search_orders_matches_item_name():
    results = search_orders('C-381', 'headphones')
    assert [order['id'] for order in results] == ['A-1042']


def test_search_orders_never_returns_other_customers_orders():
    assert search_orders('C-381', 'lamp') == []


def test_tag_ticket_records_category():
    tag_ticket('billing')
    assert helpdesk.TAGS[-1] == 'billing'
