from service.models.config import AGENT_MODEL_ID
from tests.evals.config import JUDGE_MODEL_ID, SAME_FAMILY_JUDGE_REASON, model_family


def test_judge_must_differ_from_agent():
    assert JUDGE_MODEL_ID != AGENT_MODEL_ID


def test_judge_from_the_agent_family_needs_a_written_reason():
    # a model can recognize its own outputs and rate them higher, and a family likely shares that bias
    if model_family(JUDGE_MODEL_ID) == model_family(AGENT_MODEL_ID):
        assert SAME_FAMILY_JUDGE_REASON.strip(), 'the judge shares the agent family: pick another family or say why in SAME_FAMILY_JUDGE_REASON'


def test_sample_judge_comes_from_another_family():
    assert model_family(JUDGE_MODEL_ID) != model_family(AGENT_MODEL_ID)


def test_model_family_reads_the_provider_from_bedrock_model_ids():
    assert model_family('global.anthropic.claude-opus-5-5') == 'anthropic'
    assert model_family('global.openai.gpt-6.3-astra') == 'openai'
    assert model_family('us.amazon.nova-pro-v1:0') == 'amazon'
    assert model_family('openai.gpt-oss-120b-1:0') == 'openai'
    assert model_family('arn:aws:bedrock:us-east-1::foundation-model/meta.llama3-70b-instruct-v1:0') == 'meta'
