from pathlib import Path

from tech_support.infrastructure.document_processing.loaders.document_loader import (
    DocumentLoader,
)
from tech_support.application.rag.text_chunker import TextChunker

# Load the sample document
loader = DocumentLoader()
document = loader.load(Path("data/raw/sample.txt"))

# Split document content into chunks
chunker = TextChunker(
    chunk_size=100,
    chunk_overlap=20,
)

chunks = chunker.split(document.content)

print(f"Document: {document.title}")
print(f"Total chunks: {len(chunks)}")

for chunk in chunks:
    print("\n" + "=" * 50)
    print(f"Chunk index: {chunk.chunk_index}")
    print(f"Characters: {len(chunk.content)}")
    print(chunk.content)
