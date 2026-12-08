
from collections.abc import Iterator

from ollama import Client


class OllamaClient:
    def __init__(
        self,
        host: str = "http://127.0.0.1:11434",
        model: str = "qwen3:1.7b",
        num_gpu: int | None = 0,
    ):
        # num_gpu=0 runs on CPU. On this machine (Quadro M2000M) the CPU
        # processes prompts ~2.3x faster than the GPU. Set None to let
        # Ollama decide (GPU).
        self.client = Client(host=host)
        self.model = model
        self.options = {"num_ctx": 8192}
        if num_gpu is not None:
            self.options["num_gpu"] = num_gpu

    def generate_content(
        self,
        prompt: str,
        system_instruction: str | None = None,
        max_output_tokens: int = 200,
    ) -> str:
        messages = []

        if system_instruction:
            messages.append({
                "role": "system",
                "content": system_instruction,
            })

        messages.append({
            "role": "user",
            "content": f"/no_think\n{prompt}",
        })

        response = self.client.chat(
            model=self.model,
            messages=messages,
            stream=False,
            think=False,
            keep_alive="30m",
            options={
                **self.options,
                "num_predict": max_output_tokens,
            },
        )

        return response.message.content

    def generate_content_stream(
        self,
        prompt: str,
        system_instruction: str | None = None,
        max_output_tokens: int = 200,
    ) -> Iterator[str]:
        messages = []

        if system_instruction:
            messages.append({
                "role": "system",
                "content": system_instruction,
            })

        messages.append({
            "role": "user",
            "content": f"/no_think\n{prompt}",
        })

        stream = self.client.chat(
            model=self.model,
            messages=messages,
            stream=True,
            think=False,
            keep_alive="30m",
            options={
                **self.options,
                "num_predict": max_output_tokens,
            },
        )

        for chunk in stream:
            content = chunk.message.content

            if content:
                yield content
