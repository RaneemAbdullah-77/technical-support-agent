from uuid import uuid4
from types import SimpleNamespace

from tech_support.infrastructure.external_services.elasticsearch_client import (
    ElasticsearchClient,
)
from tech_support.infrastructure.database.repositories.elasticsearch_knowledge_repository import (
    ElasticsearchKnowledgeRepository,
)


def main():
    es = ElasticsearchClient()

    try:
        es.connect()

        repository = ElasticsearchKnowledgeRepository(es)

        document_id = uuid4()

        chunks = [
            SimpleNamespace(
                chunk_index=0,
                content="How to reset a customer account password.",
            ),
            SimpleNamespace(
                chunk_index=1,
                content="How to contact technical support.",
            ),
        ]

        embeddings = [
            [0.1] * 384,
            [0.2] * 384,
        ]

        indexed = repository.index_chunks(
            document_id=document_id,
            title="Customer Support Guide",
            source="test_document.txt",
            file_type="txt",
            chunks=chunks,
            embeddings=embeddings,
        )

        print("Indexed chunks:", indexed)
        print("Stored chunks:", repository.count_chunks(document_id))

        # Test re-indexing: should update, not duplicate.
        repository.index_chunks(
            document_id=document_id,
            title="Customer Support Guide",
            source="test_document.txt",
            file_type="txt",
            chunks=chunks,
            embeddings=embeddings,
        )

        print(
            "Chunks after re-indexing:",
            repository.count_chunks(document_id),
        )

        # Clean up test data.
        repository.delete_document(document_id)

        print("Test document deleted successfully.")

    finally:
        es.close()


if __name__ == "__main__":
    main()
