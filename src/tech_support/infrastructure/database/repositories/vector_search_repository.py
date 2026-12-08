from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from tech_support.infrastructure.database.models import (
    Document,
    DocumentChunk,
)
from tech_support.infrastructure.settings import settings


@dataclass(frozen=True)
class SearchResult:
    chunk_id: UUID
    document_id: UUID
    document_title: str
    file_name: str
    content: str
    chunk_index: int
    distance: float


class VectorSearchRepository:

    def search(
        self,
        db: Session,
        query_embedding: list[float],
        limit: int = 5,
    ) -> list[SearchResult]:

        if not query_embedding:
            raise ValueError("Query embedding cannot be empty.")

        if len(query_embedding) != settings.embedding_dimension:
            raise ValueError(
                f"Expected {settings.embedding_dimension} dimensions, "
                f"got {len(query_embedding)}."
            )

        if limit <= 0:
            raise ValueError("Limit must be greater than zero.")

        # Calculate cosine distance between query and stored embeddings
        distance = DocumentChunk.embedding.cosine_distance(query_embedding).label(
            "distance"
        )

        statement = (
            select(
                DocumentChunk,
                Document.title,
                Document.file_name,
                distance,
            )
            .join(
                Document,
                Document.id == DocumentChunk.document_id,
            )
            .where(DocumentChunk.embedding.is_not(None))
            .order_by(distance.asc())
            .limit(limit)
        )

        rows = db.execute(statement).all()

        return [
            SearchResult(
                chunk_id=row[0].id,
                document_id=row[0].document_id,
                document_title=row[1],
                file_name=row[2],
                content=row[0].content,
                chunk_index=row[0].chunk_index,
                distance=float(row[3]),
            )
            for row in rows
        ]
