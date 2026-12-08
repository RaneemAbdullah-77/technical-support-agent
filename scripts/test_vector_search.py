from tech_support.infrastructure.ai.embeddings.sentence_transformer_service import (
    SentenceTransformerService,
)
from tech_support.infrastructure.database.connection import SessionLocal
from tech_support.infrastructure.database.repositories.vector_search_repository import (
    VectorSearchRepository,
)

if SessionLocal is None:
    raise RuntimeError("Database is not configured.")

embedding_service = SentenceTransformerService()
search_repository = VectorSearchRepository()

question = "What technologies does this project use?"

# Convert the question into an embedding
query_embedding = embedding_service.embed_text(question)

# Search PostgreSQL
with SessionLocal() as db:
    results = search_repository.search(
        db=db,
        query_embedding=query_embedding,
        limit=5,
    )

print("\nVector Search Results")
print("=" * 50)

if not results:
    print("No matching documents found.")

for result in results:
    print("\nDocument:", result.document_title)
    print("File:", result.file_name)
    print("Chunk index:", result.chunk_index)
    print("Cosine distance:", round(result.distance, 4))
    print("Content:")
    print(result.content)
    print("-" * 50)
