from collections.abc import Iterator

from tech_support.application.agent.agent_graph import build_agent_graph
from tech_support.application.agent.agent_state import AgentState
from tech_support.application.rag.elasticsearch_retrieval_service import (
    ElasticsearchRetrievalService,
)
from tech_support.infrastructure.ai.llm.qwen_llm_service import QwenLLMService


class ChatService:
    def __init__(
        self,
        retrieval_service: ElasticsearchRetrievalService,
        llm_service: QwenLLMService,
    ):
        self.retrieval_service = retrieval_service
        self.llm_service = llm_service

        self.agent = build_agent_graph(
            retrieval_service=retrieval_service,
            llm_service=llm_service,
        )

    def retrieve(self, question: str) -> list[dict]:
        """Retrieve relevant knowledge base documents."""
        return self.retrieval_service.retrieve(
            question,
            limit=5,
        )

    def get_sources(self, results: list[dict]) -> list[dict]:
        sources = []
        seen = set()

        for result in results:
            key = result.get("document_id") or result.get("source")

            if key in seen:
                continue

            seen.add(key)

            sources.append(
                {
                    "title": result.get("title", "Untitled"),
                    "source": result.get("source", ""),
                }
            )

        return sources

    def stream_agent_answer(self, question: str) -> Iterator[dict]:
        """Run the complete LangGraph workflow and stream its events."""

        initial_state: AgentState = {
            "question": question,
            "documents": [],
            "answer": "",
            "emotion": "neutral",
            "intent": "general_question",
            "response_style": "friendly_and_clear",
        }

        for event in self.agent.stream(
            initial_state,
            stream_mode="custom",
        ):
            yield event
