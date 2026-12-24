"""The request handler behind the AgentCore Runtime entrypoint: one ticket in, one triage outcome out."""

import logging
from typing import Any

from service.logic.workflow import run_triage_workflow

log = logging.getLogger(__name__)

MAX_TICKET_LENGTH = 4000


def handle(payload: dict[str, Any]) -> dict[str, Any]:
    """Run the triage workflow on `payload['ticket']` and return the TriageOutcome as JSON.

    The end-to-end evals call the deployed runtime with the same golden inputs they use locally, and grade this
    outcome with the same code grader and LLM judge.
    """
    ticket = str(payload.get('ticket', '')).strip()
    if not ticket or len(ticket) > MAX_TICKET_LENGTH:
        return {'error': {'code': 'INVALID_REQUEST', 'message': f'ticket must be 1 to {MAX_TICKET_LENGTH} characters'}}
    try:
        return run_triage_workflow(ticket).model_dump(mode='json')
    except Exception:
        log.exception('triage workflow failed')
        return {'error': {'code': 'AGENT_ERROR', 'message': 'the triage workflow failed'}}
