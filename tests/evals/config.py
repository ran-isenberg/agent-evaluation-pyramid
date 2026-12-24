# The judge should come from a different model family than the agent: a model can recognize its own
# outputs and rate them higher, and models from the same family likely share that bias. Also pick the
# most capable judge you can afford: judge calls are far fewer than agent calls.
JUDGE_MODEL_ID = 'global.openai.gpt-6.3-astra'

# Required when the judge shares the agent's model family: say why. Leave empty to enforce a different family.
SAME_FAMILY_JUDGE_REASON = ''

BEDROCK_GEO_PREFIXES = frozenset({'global', 'us', 'eu', 'apac', 'jp', 'au', 'ca', 'us-gov'})


def model_family(model_id: str) -> str:
    """The provider in a Bedrock model ID: 'global.anthropic.claude-opus-5-5' -> 'anthropic'."""
    parts = model_id.removeprefix('arn:aws:bedrock:').split('/')[-1].split('.')
    if parts[0] in BEDROCK_GEO_PREFIXES and len(parts) > 1:
        parts = parts[1:]
    return parts[0]
