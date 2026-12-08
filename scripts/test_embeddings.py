from tech_support.infrastructure.ai.embeddings.sentence_transformer_service import (
    SentenceTransformerService,
)

embedding_service = SentenceTransformerService()

texts = [
    "How can I reset my password?",
    "How do I change my account password?",
    "The weather is sunny today.",
]

embeddings = embedding_service.embed_texts(texts)

print("Embedding successful!")
print("Number of embeddings:", len(embeddings))
print("Vector dimensions:", len(embeddings[0]))

print("\nFirst 5 values:")
print(embeddings[0][:5])

print("\nAll dimensions valid:")
print(all(len(vector) == 384 for vector in embeddings))
