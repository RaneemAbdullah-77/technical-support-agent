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

        repository = ElasticsearchKnowledgeRepository(es_client)

        question = "account registration"

        results = repository.search_bm25(
            question=question,
            limit=5,
        )

        print("\nBM25 Search Results")
        print("===================")

        for result in results:
            print("\nTitle:", result["title"])
            print("Chunk:", result["chunk_index"])
            print("Score:", result["score"])
            print("Content:", result["content"])

        print("\nTotal results:", len(results))

    finally:
        es_client.close()


if __name__ == "__main__":
    main()
