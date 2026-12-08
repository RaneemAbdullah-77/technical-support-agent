from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from tech_support.application.rag.text_chunker import TextChunker
from tech_support.infrastructure.ai.embeddings.sentence_transformer_service import (
    SentenceTransformerService,
)
from tech_support.infrastructure.database.models import Document, DocumentChunk
from tech_support.infrastructure.database.repositories.elasticsearch_knowledge_repository import (
    ElasticsearchKnowledgeRepository,
)
from tech_support.infrastructure.document_processing.loaders.document_loader import (
    DocumentLoader,
)


@dataclass(frozen=True)
class IngestionResult:
    document_id: UUID
    title: str
    chunks_count: int


@dataclass(frozen=True)
class DirectoryIngestionResult:
    total_files: int
    supported_files: int
    succeeded_files: int
    failed_files: int
    errors: tuple[str, ...]


class IngestionService:

    def __init__(
        self,
        loader: DocumentLoader,
        chunker: TextChunker,
        embedding_service: SentenceTransformerService,
        knowledge_repository: ElasticsearchKnowledgeRepository | None = None,
    ):
        self.loader = loader
        self.chunker = chunker
        self.embedding_service = embedding_service
        self.knowledge_repository = knowledge_repository

    def ingest_file(
        self,
        file_path: str | Path,
        db: Session,
    ) -> IngestionResult:

        try:
            # 1. Load document
            loaded_document = self.loader.load(file_path)

            # 2. Split document into chunks
            chunks = self.chunker.split(
                loaded_document.content,
                title=loaded_document.title,
            )

            # 3. Generate embeddings
            chunk_texts = [chunk.content for chunk in chunks]
            embeddings = self.embedding_service.embed_texts(chunk_texts)

            if len(chunks) != len(embeddings):
                raise ValueError(
                    "Number of embeddings does not match number of chunks."
                )

            if any(
                len(embedding) != self.embedding_service.dimension
                for embedding in embeddings
            ):
                raise ValueError("Invalid embedding dimensions.")

            # 4. Find existing document by source path
            existing_document = db.scalar(
                select(Document).where(
                    Document.source_path == loaded_document.source_path
                )
            )

            if existing_document:
                document = existing_document

                db.execute(
                    delete(DocumentChunk).where(
                        DocumentChunk.document_id == document.id
                    )
                )

                document.title = loaded_document.title
                document.file_name = loaded_document.file_name
                document.file_type = loaded_document.file_type
                document.content = loaded_document.content

            else:
                document = Document(
                    title=loaded_document.title,
                    file_name=loaded_document.file_name,
                    file_type=loaded_document.file_type,
                    source_path=loaded_document.source_path,
                    content=loaded_document.content,
                )

                db.add(document)

            db.flush()

            # 5. Save chunks and embeddings
            document_chunks = [
                DocumentChunk(
                    document_id=document.id,
                    content=chunk.content,
                    chunk_index=chunk.chunk_index,
                    embedding=embedding,
                )
                for chunk, embedding in zip(chunks, embeddings)
            ]

            db.add_all(document_chunks)

            # 6. Commit PostgreSQL changes
            db.commit()

            # 7. Index chunks in Elasticsearch
            if self.knowledge_repository is not None:
                self.knowledge_repository.index_chunks(
                    document_id=document.id,
                    title=document.title,
                    source=document.source_path or document.file_name,
                    file_type=document.file_type,
                    chunks=chunks,
                    embeddings=embeddings,
                )

            return IngestionResult(
                document_id=document.id,
                title=document.title,
                chunks_count=len(document_chunks),
            )

        except Exception:
            db.rollback()
            raise

    def ingest_directory(
        self,
        directory_path: str | Path,
        db: Session,
    ) -> DirectoryIngestionResult:

        root = Path(directory_path).resolve()

        if not root.exists() or not root.is_dir():
            raise NotADirectoryError(f"Directory not found: {root}")

        all_files = sorted(path for path in root.rglob("*") if path.is_file())

        supported_files = [
            path
            for path in all_files
            if path.suffix.lower() in self.loader.SUPPORTED_EXTENSIONS
        ]

        succeeded = 0
        errors = []

        for index, file_path in enumerate(supported_files, start=1):
            try:
                result = self.ingest_file(file_path, db)
                succeeded += 1

                print(
                    f"[{index}/{len(supported_files)}] "
                    f"SUCCESS: {result.title} "
                    f"({result.chunks_count} chunks)",
                    flush=True,
                )

            except Exception as exc:
                errors.append(f"{file_path}: {exc}")

                print(
                    f"[{index}/{len(supported_files)}] "
                    f"FAILED: {file_path.name}: {exc}",
                    flush=True,
                )

        return DirectoryIngestionResult(
            total_files=len(all_files),
            supported_files=len(supported_files),
            succeeded_files=succeeded,
            failed_files=len(errors),
            errors=tuple(errors),
        )
