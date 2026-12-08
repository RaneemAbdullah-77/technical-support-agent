from pathlib import Path

from tech_support.infrastructure.document_processing.loaders.document_loader import (
    DocumentLoader,
)

loader = DocumentLoader()

sample_file = Path("data/raw/sample.txt")
sample_file.parent.mkdir(parents=True, exist_ok=True)

sample_file.write_text(
    """
    Technical Support AI Agent

    This project uses FastAPI, PostgreSQL, pgvector,
    Sentence Transformers and LangGraph.

    The system supports Retrieval Augmented Generation.
    """,
    encoding="utf-8",
)

document = loader.load(sample_file)

print("Loading successful!")
print("Title:", document.title)
print("File name:", document.file_name)
print("File type:", document.file_type)
print("Content:")
print(document.content)
