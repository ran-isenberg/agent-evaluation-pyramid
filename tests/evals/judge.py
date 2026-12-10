from typing import Any

import boto3
from deepeval.models import DeepEvalBaseLLM
from pydantic import BaseModel, ValidationError


class JudgeError(RuntimeError):
    """The judge did not return a valid reply. This is an error, never a score."""


class JudgeModel(DeepEvalBaseLLM):
    """LLM judge on Amazon Bedrock. Use a different model than the agent."""

    def __init__(self, model_id: str, region: str | None = None, max_retries: int = 2):
        self.model_id = model_id
        self.region = region
        self.max_retries = max_retries
        super().__init__(model_id)

    def load_model(self) -> Any:
        return boto3.client('bedrock-runtime', region_name=self.region)

    def get_model_name(self) -> str:
        return self.model_id

    def generate(self, prompt: str, schema: type[BaseModel] | None = None) -> Any:
        client: Any = self.model
        for _ in range(self.max_retries + 1):
            response = client.converse(
                modelId=self.model_id,
                messages=[{'role': 'user', 'content': [{'text': prompt}]}],
            )
            text = _reply_text(response)
            if not text:
                continue  # no answer, for example a refusal
            if schema is None:
                return text
            try:
                return schema.model_validate_json(_strip_code_fence(text))
            except ValidationError:
                continue  # a broken reply is retried, never turned into a score
        raise JudgeError(f'judge {self.model_id} returned invalid output {self.max_retries + 1} times')

    async def a_generate(self, prompt: str, schema: type[BaseModel] | None = None) -> Any:
        return self.generate(prompt, schema)


def _reply_text(response: dict[str, Any]) -> str:
    """The text blocks only: a thinking model also returns reasoning blocks."""
    return ''.join(block['text'] for block in response['output']['message']['content'] if 'text' in block)


def _strip_code_fence(text: str) -> str:
    """Some models wrap JSON in a markdown code fence."""
    text = text.strip()
    if text.startswith('```'):
        text = text.split('\n', 1)[1] if '\n' in text else ''
        text = text.rsplit('```', 1)[0]
    return text.strip()
