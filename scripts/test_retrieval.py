from tech_support.application.rag.retrieval_service import (
    RetrievalService,
)
from tech_support.infrastructure.ai.embeddings.sentence_transformer_service import (
    SentenceTransformerService,
)
from tech_support.infrastructure.database.connection import SessionLocal
from tech_support.infrastructure.database.repositories.vector_search_repository import (
    VectorSearchRepository,
)

if SessionLocal is None:
    raise RuntimeError("Database is not configured.")

retrieval_service = RetrievalService(
    embedding_service=SentenceTransformerService(),
    search_repository=VectorSearchRepository(),
)

question = "What technologies does this project use?"

with SessionLocal() as db:
    results = retrieval_service.retrieve(
        question=question,
        db=db,
        limit=5,
    )

print("\nRetrieval Results")
print("=" * 50)
print("Question:", question)
print("Results found:", len(results))

for index, result in enumerate(results, start=1):
    print(f"\nResult {index}")
    print("Document:", result.document_title)
    print("Chunk index:", result.chunk_index)
    print("Distance:", round(result.distance, 4))
    print("Content:", result.content)
    print("-" * 50)
