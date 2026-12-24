"""AgentCore Observability: start AWS Distro for OpenTelemetry (ADOT) inside the runtime process.

The AgentCore docs start agents with `opentelemetry-instrument python main.py`. A direct code deploy installs the
dependencies with `pip install --target`, so that console script points at the build machine's interpreter. Calling
the same initializer from code avoids it. AgentCore Runtime supplies the exporter settings as environment variables,
and Strands emits its own GenAI spans.

Tracing only starts when OBSERVABILITY_ENABLED is true, which the CDK stack sets on the runtime, so local runs and
tests export nothing.
"""

import logging
import os
from collections.abc import Callable

log = logging.getLogger(__name__)


def _initializer() -> Callable[[], None]:
    from opentelemetry.instrumentation.auto_instrumentation import initialize

    return initialize


def setup() -> bool:
    """Start tracing on the runtime. Returns True when tracing started."""
    if os.environ.get('OBSERVABILITY_ENABLED', 'false').lower() != 'true':
        return False
    os.environ.setdefault('OTEL_PYTHON_DISTRO', 'aws_distro')
    os.environ.setdefault('OTEL_PYTHON_CONFIGURATOR', 'aws_configurator')
    try:
        _initializer()()
    except Exception:  # noqa: BLE001  tracing must never break the agent
        log.exception('ADOT initialization failed, continuing without tracing')
        return False
    return True
