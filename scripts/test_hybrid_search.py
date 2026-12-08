from tech_support.infrastructure.ai.embeddings.sentence_transformer_service import (
    SentenceTransformerService,
)
from tech_support.infrastructure.external_services.elasticsearch_client import (
    ElasticsearchClient,
)
from tech_support.infrastructure.database.repositories.elasticsearch_knowledge_repository import (
    ElasticsearchKnowledgeRepository,
)


def main():
    es_client = ElasticsearchClient()

    try:
        es_client.connect()

        embedding_service = SentenceTransformerService()
        repository = ElasticsearchKnowledgeRepository(es_client)

        question = "I cannot create a new account"

        query_embedding = embedding_service.embed_text(question)

        results = repository.search_hybrid(
            question=question,
            query_embedding=query_embedding,
            limit=5,
        )

        print("\nHybrid Search Results")
        print("=====================")

        for result in results:
            print("\nTitle:", result["title"])
            print("Chunk:", result["chunk_index"])
            print("RRF Score:", result["rrf_score"])
            print("BM25 Score:", result["bm25_score"])
            print("Vector Score:", result["vector_score"])
            print("Content:", result["content"])

        print("\nTotal results:", len(results))

    finally:
        es_client.close()


if __name__ == "__main__":
    main()
