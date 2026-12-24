from service.agents.tools import tag_ticket
from service.dal import helpdesk, orders, reset_fakes


def test_reset_fakes_clears_what_a_trial_wrote():
    tag_ticket('billing')
    reset_fakes()
    assert helpdesk.TAGS == []


def test_a_trial_cannot_change_the_order_data_the_next_trial_sees():
    order = orders.get_order('A-1042')
    assert order is not None
    order['status'] = 'refunded'
    order['charges'].clear()
    fresh = orders.get_order('A-1042')
    assert fresh is not None
    assert fresh['status'] == 'delivered'
    assert len(fresh['charges']) == 2


def test_search_results_are_copies():
    results = orders.search_orders('C-381', 'headphones')
    results[0]['refundable'] = False
    assert orders.get_order('A-1042')['refundable'] is True
