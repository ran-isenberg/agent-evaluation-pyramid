STACK_NAME = 'AgentEvaluationPyramidStack'
RUNTIME_NAME = 'agent_evaluation_triage'

# the code artifact that `make build-agent` assembles: the service package, its dependencies and main.py
BUILD_AGENT_DIR = 'build/agent'

# the agent's Bedrock model and the foundation model behind its global cross-Region inference profile
FOUNDATION_MODEL = 'anthropic.claude-sonnet-5-5'
