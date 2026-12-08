from tech_support.infrastructure.ai.embeddings.sentence_transformer_service import (
    SentenceTransformerService,
)
from tech_support.infrastructure.external_services.elasticsearch_client import (
    ElasticsearchClient,
)
from tech_support.infrastructure.database.repositories.elasticsearch_knowledge_repository import (
    ElasticsearchKnowledgeRepository,
)
from tech_support.application.rag.elasticsearch_retrieval_service import (
    ElasticsearchRetrievalService,
)


def main():
    es_client = ElasticsearchClient()

    try:
        es_client.connect()

        embedding_service = SentenceTransformerService()

        repository = ElasticsearchKnowledgeRepository(es_client)

        retrieval_service = ElasticsearchRetrievalService(
            embedding_service=embedding_service,
            search_repository=repository,
        )

        question = "I cannot create a new account"

        results = retrieval_service.retrieve(
            question=question,
            limit=5,
        )

        print("\nElasticsearch Retrieval Results")
        print("================================")

        for result in results:
            print("\nTitle:", result["title"])
            print("Content:", result["content"])
            print("RRF Score:", result["rrf_score"])
            print("Source:", result["source"])

        print("\nTotal results:", len(results))

    finally:
        es_client.close()


if __name__ == "__main__":
    main()
