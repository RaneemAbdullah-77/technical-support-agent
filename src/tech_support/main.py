from contextlib import asynccontextmanager

from fastapi import FastAPI
# from tech_support.infrastructure.ai.emotion.qwen_emotion_analysis_service import (
#     QwenEmotionAnalysisService,
# )
from tech_support.application.agent.chat_service import ChatService
from tech_support.application.rag.elasticsearch_retrieval_service import (
    ElasticsearchRetrievalService,
)
from tech_support.infrastructure.ai.embeddings.sentence_transformer_service import (
    SentenceTransformerService,
)
from tech_support.infrastructure.ai.reranking.cross_encoder_reranker_service import (
    CrossEncoderRerankerService,
)
from tech_support.infrastructure.ai.llm.ollama_client import OllamaClient
from tech_support.infrastructure.ai.llm.qwen_llm_service import QwenLLMService
from tech_support.infrastructure.database.repositories.elasticsearch_knowledge_repository import (
    ElasticsearchKnowledgeRepository,
)
from tech_support.infrastructure.external_services.elasticsearch_client import (
    ElasticsearchClient,
)
from tech_support.presentation.api.routes.health import router as health_router
from tech_support.presentation.api.routes.chat import router as chat_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    es_client = ElasticsearchClient()

    try:
        es_client.connect()

        embedding_service = SentenceTransformerService()
        reranker_service = CrossEncoderRerankerService()
        search_repository = ElasticsearchKnowledgeRepository(es_client)

        retrieval_service = ElasticsearchRetrievalService(
            embedding_service=embedding_service,
            search_repository=search_repository,
            reranker_service=reranker_service,
        )

        ollama_client = OllamaClient()
        llm_service = QwenLLMService(ollama_client)

        # emotion_service = QwenEmotionAnalysisService(
        #     llm_service=llm_service,
        # )

        app.state.chat_service = ChatService(
            retrieval_service=retrieval_service,
            llm_service=llm_service,
            # emotion_service=emotion_service,
        )

        yield

    finally:
        es_client.close()




app = FastAPI(
    title="Technical Support Agent API",
    description="AI-powered software technical support agent using RAG and Tools",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(health_router)
app.include_router(chat_router)
