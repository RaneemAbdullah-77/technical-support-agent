from pathlib import Path

from tech_support.application.rag.text_chunker import TextChunker
from tech_support.infrastructure.ai.embeddings.sentence_transformer_service import (
    SentenceTransformerService,
)
from tech_support.infrastructure.database.connection import SessionLocal
from tech_support.infrastructure.document_processing.loaders.document_loader import (
    DocumentLoader,
)
from tech_support.infrastructure.document_processing.ingestion_service import (
    IngestionService,
)
from tech_support.infrastructure.external_services.elasticsearch_client import (
    ElasticsearchClient,
)
from tech_support.infrastructure.external_services.elasticsearch_index_manager import (
    ElasticsearchIndexManager,
)
from tech_support.infrastructure.database.repositories.elasticsearch_knowledge_repository import (
    ElasticsearchKnowledgeRepository,
)

sample_file = Path("data/raw/reindex_test.txt")

if not sample_file.exists():
    raise FileNotFoundError(f"Sample file not found: {sample_file}")

if SessionLocal is None:
    raise RuntimeError("Database is not configured.")


# 1. Connect to Elasticsearch
es_client = ElasticsearchClient()

try:
    es_client.connect()

    if not es_client.is_connected():
        raise RuntimeError("Elasticsearch connection failed.")

    # 2. Make sure the knowledge index exists
    index_manager = ElasticsearchIndexManager(es_client)
    index_manager.create_index()

    # 3. Create Elasticsearch repository
    knowledge_repository = ElasticsearchKnowledgeRepository(es_client)

    # 4. Create ingestion service
    ingestion_service = IngestionService(
        loader=DocumentLoader(),
        chunker=TextChunker(chunk_size=120, chunk_overlap=20),
        embedding_service=SentenceTransformerService(),
        knowledge_repository=knowledge_repository,
    )

    # 5. Ingest document
    with SessionLocal() as db:
        result = ingestion_service.ingest_file(
            file_path=sample_file,
            db=db,
        )

        es_chunks_count = knowledge_repository.count_chunks(result.document_id)

        print("\nIngestion successful!")
        print("Document ID:", result.document_id)
        print("Document title:", result.title)
        print("Chunks saved in PostgreSQL:", result.chunks_count)
        print("Chunks indexed in Elasticsearch:", es_chunks_count)

finally:
    es_client.close()
