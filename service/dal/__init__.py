from service.dal import helpdesk


def reset_fakes() -> None:
    """Fresh state for the in-memory fakes. Eval trials call this so no trial sees another trial's writes."""
    helpdesk.reset()
