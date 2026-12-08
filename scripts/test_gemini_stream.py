from tech_support.infrastructure.ai.llm.gemini_client import GeminiClient
from tech_support.infrastructure.ai.llm.gemini_llm_service import GeminiLLMService


def main():
    client = GeminiClient()

    try:
        service = GeminiLLMService(client)

        print("Gemini Streaming Response:\n")

        for chunk in service.generate_response_stream(
            prompt="Explain what an AI Agent is in 5 short sentences.",
            system_instruction="You are a helpful technical support assistant.",
        ):
            print(chunk, end="", flush=True)

        print("\n\nStreaming completed.")

    finally:
        client.close()


if __name__ == "__main__":
    main()
