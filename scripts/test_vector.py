from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from tech_support.infrastructure.settings import settings
from tech_support.infrastructure.database.models import Document, DocumentChunk

engine = create_engine(settings.database_url)

# Test embedding: 384 dimensions
test_embedding = [0.1] * 384

try:
    with Session(engine) as session:
        try:
            # Create a temporary document
            document = Document(
                title="Vector Test",
                file_name="vector-test.txt",
                file_type="txt",
                content="Testing PostgreSQL pgvector.",
            )

            session.add(document)
            session.flush()

            # Create a chunk with its embedding
            chunk = DocumentChunk(
                document_id=document.id,
                content="Testing vector storage and similarity.",
                chunk_index=0,
                embedding=test_embedding,
            )

            session.add(chunk)
            session.flush()

            # Test vector similarity search
            statement = select(
                DocumentChunk.id,
                DocumentChunk.embedding.cosine_distance(test_embedding).label(
                    "distance"
                ),
            ).where(DocumentChunk.id == chunk.id)

            result = session.execute(statement).one()

            print("Vector insertion: SUCCESS")
            print("Vector dimensions:", len(test_embedding))
            print("Cosine distance:", result.distance)

        finally:
            # Roll back test data; nothing is permanently stored
            session.rollback()

finally:
    engine.dispose()
