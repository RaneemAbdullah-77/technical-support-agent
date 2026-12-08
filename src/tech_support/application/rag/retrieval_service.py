class RetrievalService:

    def __init__(
        self,
        embedding_service,
        search_repository,
    ):
        self.embedding_service = embedding_service
        self.search_repository = search_repository

    def retrieve(
        self,
        question: str,
        db,
        limit: int = 5,
    ):
        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        if limit <= 0:
            raise ValueError("Limit must be greater than zero.")

        query_embedding = self.embedding_service.embed_text(question.strip())

        results = self.search_repository.search(
            db=db,
            query_embedding=query_embedding,
            limit=limit,
        )

        return results
