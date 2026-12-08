
from collections.abc import Iterator

from tech_support.infrastructure.ai.llm.ollama_client import (
    OllamaClient,
)


class QwenLLMService:
    def __init__(self, client: OllamaClient):
        self.client = client

    def generate_response(
        self,
        prompt: str,
        system_instruction: str | None = None,
        max_output_tokens: int = 200,
    ) -> str:
        return self.client.generate_content(
            prompt=prompt,
            system_instruction=system_instruction,
            max_output_tokens=max_output_tokens,
        )

    def generate_response_stream(
        self,
        prompt: str,
        system_instruction: str | None = None,
        max_output_tokens: int = 200,
    ) -> Iterator[str]:
        return self.client.generate_content_stream(
            prompt=prompt,
            system_instruction=system_instruction,
            max_output_tokens=max_output_tokens,
        )
