from sentence_transformers import CrossEncoder


class CrossEncoderRerankerService:

    MODEL_NAME = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
    DEFAULT_MAX_PER_SOURCE = 1
    FUSION_K = 10
    RERANK_WEIGHT = 1.5
    HYBRID_WEIGHT = 1.0

    def __init__(self):
        self.model = CrossEncoder(
            self.MODEL_NAME,
            device="cpu",
            max_length=512,
        )

    @staticmethod
    def _get_source_key(document: dict) -> str:
        source = document.get("source")

        if source:
            return str(source).replace("\\", "/").strip().casefold()

        document_id = document.get("document_id")

        if document_id:
            return str(document_id)

        return str(document.get("title", "unknown")).strip().casefold()

    def score_documents(
        self,
        question: str,
        documents: list[dict],
    ) -> list[float]:
        if not documents:
            return []

        pairs = [
            (
                question,
                f"Title: {doc.get('title', '')}\n"
                f"Content: {doc.get('content', '')}",
            )
            for doc in documents
        ]

        scores = self.model.predict(
            pairs,
            batch_size=16,
            show_progress_bar=False,
        )

        return [float(score) for score in scores]

    def rerank(
        self,
        question: str,
        documents: list[dict],
        top_k: int = 5,
        max_per_source: int = DEFAULT_MAX_PER_SOURCE,
    ) -> list[dict]:

        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        if top_k <= 0 or max_per_source <= 0:
            raise ValueError("top_k and max_per_source must be greater than zero.")

        if not documents:
            return []

        scores = self.score_documents(question, documents)

        ranked_documents = []

        for fallback_rank, (document, score) in enumerate(
            zip(documents, scores), start=1
        ):
            result = dict(document)
            result["rerank_score"] = float(score)
            result["hybrid_rank"] = int(document.get("hybrid_rank", fallback_rank))
            ranked_documents.append(result)

        # The small cross-encoder alone often drops chunks that both BM25 and
        # vector search agree on (e.g. markdown tables). Fuse both rankings
        # with RRF so a strong hybrid hit is not thrown away.
        rerank_weight = (
            self.RERANK_WEIGHT if max(scores) >= 0.0 else self.HYBRID_WEIGHT
        )

        by_rerank = sorted(
            ranked_documents,
            key=lambda item: item["rerank_score"],
            reverse=True,
        )

        for rerank_rank, document in enumerate(by_rerank, start=1):
            document["fused_score"] = (
                rerank_weight / (self.FUSION_K + rerank_rank)
                + self.HYBRID_WEIGHT / (self.FUSION_K + document["hybrid_rank"])
            )

        ranked_documents.sort(
            key=lambda item: item["fused_score"],
            reverse=True,
        )

        selected = []
        deferred = []
        source_counts = {}

        for document in ranked_documents:
            source_key = self._get_source_key(document)
            count = source_counts.get(source_key, 0)

            if count < max_per_source:
                selected.append(document)
                source_counts[source_key] = count + 1
            else:
                deferred.append(document)

            if len(selected) == top_k:
                break

        if len(selected) < top_k:
            selected.extend(deferred[:top_k - len(selected)])

        return selected
