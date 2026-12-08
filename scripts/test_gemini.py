from tech_support.infrastructure.ai.llm.gemini_client import (
    GeminiClient,
)
from tech_support.infrastructure.ai.llm.gemini_llm_service import (
    GeminiLLMService,
)


def main():
    client = GeminiClient()

    try:
        llm_service = GeminiLLMService(client)

        response = llm_service.generate_response(
            prompt="What is Retrieval Augmented Generation? Explain briefly.",
            system_instruction=(
                "You are a helpful technical support assistant. "
                "Answer clearly and accurately."
            ),
        )

        print("\nGemini Response")
        print("================")
        print(response)

    finally:
        client.close()


if __name__ == "__main__":
    main()
