"""Amazon Bedrock AgentCore Runtime entrypoint. `make build-agent` copies it to the root of the code artifact."""

import logging

# tracing must start before boto3 and strands are imported, so their instrumentors can patch them
from service.runtime import observability

observability.setup()

from bedrock_agentcore.runtime import BedrockAgentCoreApp  # noqa: E402

from service.runtime.handler import handle  # noqa: E402

logging.basicConfig(level=logging.INFO, format='%(levelname)s %(name)s %(message)s')

app = BedrockAgentCoreApp()


@app.entrypoint
def invoke(payload: dict) -> dict:
    return handle(payload)


if __name__ == '__main__':  # pragma: no cover
    app.run()
