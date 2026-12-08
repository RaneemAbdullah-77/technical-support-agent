import csv
import traceback
from pathlib import Path

from sqlalchemy import func, select

from tech_support.application.rag.text_chunker import TextChunker
from tech_support.infrastructure.ai.embeddings.sentence_transformer_service import (
    SentenceTransformerService,
)
from tech_support.infrastructure.database.connection import SessionLocal
from tech_support.infrastructure.database.models import Document, DocumentChunk
from tech_support.infrastructure.database.repositories.elasticsearch_knowledge_repository import (
    ElasticsearchKnowledgeRepository,
)
from tech_support.infrastructure.document_processing.ingestion_service import (
    IngestionService,
)
from tech_support.infrastructure.document_processing.loaders.document_loader import (
    DocumentLoader,
)
from tech_support.infrastructure.external_services.elasticsearch_client import (
    ElasticsearchClient,
)
from tech_support.infrastructure.external_services.elasticsearch_index_manager import (
    ElasticsearchIndexManager,
)

SOURCE_DIRECTORY = Path(r"D:\AI\i-fikra\01 PDLC Documentation")

TEST_FILE_LIMIT = None

# Set to True after changing the chunker so every file is re-chunked.
FORCE_REINGEST = False

FAILED_REPORT = Path("reports/failed_ingestion.csv")


def main():
    if not SOURCE_DIRECTORY.exists():
        raise FileNotFoundError(
            f"Knowledge base directory not found: {SOURCE_DIRECTORY}"
        )

    if SessionLocal is None:
        raise RuntimeError("Database is not configured.")

    loader = DocumentLoader()

    all_supported_files = sorted(
        path
        for path in SOURCE_DIRECTORY.rglob("*")
        if path.is_file() and path.suffix.lower() in loader.SUPPORTED_EXTENSIONS
    )

    supported_files = (
        all_supported_files[:TEST_FILE_LIMIT]
        if TEST_FILE_LIMIT is not None
        else all_supported_files
    )

    if not supported_files:
        raise RuntimeError("No supported files found.")

    print(f"Selected {len(supported_files)} files.")

    es_client = ElasticsearchClient()

    try:
        es_client.connect()

        if not es_client.is_connected():
            raise RuntimeError("Elasticsearch connection failed.")

        index_manager = ElasticsearchIndexManager(es_client)
        index_manager.create_index()

        knowledge_repository = ElasticsearchKnowledgeRepository(es_client)

        ingestion_service = IngestionService(
            loader=loader,
            chunker=TextChunker(
                chunk_size=1000,
                chunk_overlap=150,
            ),
            embedding_service=SentenceTransformerService(),
            knowledge_repository=knowledge_repository,
        )

        succeeded = 0
        failed = 0
        skipped = 0
        failed_records = []

        with SessionLocal() as db:

            for index, file_path in enumerate(supported_files, start=1):

                print(
                    f"\n[{index}/{len(supported_files)}] "
                    f"Processing: {file_path.name}",
                    flush=True,
                )

                try:
                    # Check whether this file was already ingested.
                    existing_document = db.scalar(
                        select(Document).where(
                            Document.source_path == str(file_path.resolve())
                        )
                    )

                    if existing_document and not FORCE_REINGEST:
                        postgres_existing = db.scalar(
                            select(func.count())
                            .select_from(DocumentChunk)
                            .where(DocumentChunk.document_id == existing_document.id)
                        )

                        elastic_existing = knowledge_repository.count_chunks(
                            existing_document.id
                        )

                        if (
                            postgres_existing > 0
                            and postgres_existing == elastic_existing
                        ):
                            skipped += 1
                            print("STATUS: SKIPPED - Already ingested successfully")
                            continue

                    # Ingest the file.
                    result = ingestion_service.ingest_file(
                        file_path=file_path,
                        db=db,
                    )

                    postgres_count = db.scalar(
                        select(func.count())
                        .select_from(DocumentChunk)
                        .where(DocumentChunk.document_id == result.document_id)
                    )

                    elasticsearch_count = knowledge_repository.count_chunks(
                        result.document_id
                    )

                    print("Document:", result.title)
                    print("Document ID:", result.document_id)
                    print("PostgreSQL chunks:", postgres_count)
                    print("Elasticsearch chunks:", elasticsearch_count)

                    if postgres_count != elasticsearch_count:
                        raise RuntimeError(
                            "PostgreSQL and Elasticsearch chunk counts " "do not match."
                        )

                    succeeded += 1
                    print("STATUS: SUCCESS")

                except Exception as exc:
                    failed += 1

                    failed_records.append(
                        {
                            "file_path": str(file_path),
                            "error_type": type(exc).__name__,
                            "error_message": str(exc),
                            "traceback": traceback.format_exc(),
                        }
                    )

                    print(
                        f"STATUS: FAILED - {type(exc).__name__}: {exc}",
                        flush=True,
                    )

        # Save failure details.
        if failed_records:
            FAILED_REPORT.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            with FAILED_REPORT.open(
                "w",
                newline="",
                encoding="utf-8-sig",
            ) as file:

                writer = csv.DictWriter(
                    file,
                    fieldnames=[
                        "file_path",
                        "error_type",
                        "error_message",
                        "traceback",
                    ],
                )

                writer.writeheader()
                writer.writerows(failed_records)

            print(
                "\nFailed report saved to:",
                FAILED_REPORT.resolve(),
            )

        print("\n========== INGESTION TEST SUMMARY ==========")
        print("Selected files:", len(supported_files))
        print("Succeeded:", succeeded)
        print("Skipped:", skipped)
        print("Failed:", failed)

    finally:
        es_client.close()


if __name__ == "__main__":
    main()
