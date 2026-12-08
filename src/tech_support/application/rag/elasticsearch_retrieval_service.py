from tech_support.infrastructure.ai.embeddings.sentence_transformer_service import (
    SentenceTransformerService,
)
from tech_support.infrastructure.ai.reranking.cross_encoder_reranker_service import (
    CrossEncoderRerankerService,
)
from tech_support.infrastructure.database.repositories.elasticsearch_knowledge_repository import (
    ElasticsearchKnowledgeRepository,
)


class ElasticsearchRetrievalService:

    def __init__(
        self,
        embedding_service: SentenceTransformerService,
        search_repository: ElasticsearchKnowledgeRepository,
        reranker_service: CrossEncoderRerankerService,
    ):
        self.embedding_service = embedding_service
        self.search_repository = search_repository
        self.reranker_service = reranker_service

    def retrieve(
        self,
        question: str,
        limit: int = 5,
        candidate_limit: int = 40,
    ) -> list[dict]:

        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        if limit <= 0 or candidate_limit < limit:
            raise ValueError("Invalid retrieval limits.")

        query_embedding = self.embedding_service.embed_text(
            question.strip()
        )

        candidates = self.search_repository.search_hybrid(
            question=question.strip(),
            query_embedding=query_embedding,
            limit=candidate_limit,
            candidate_limit=candidate_limit,
        )

        results = self.reranker_service.rerank(
            question=question.strip(),
            documents=candidates,
            top_k=limit,
        )

        results = self._refine_with_neighbors(question.strip(), results)
        results = self._expand_same_section_siblings(results)

        print("\n========== RERANKED RESULTS ==========", flush=True)

        for rank, doc in enumerate(results, start=1):
            print(
                f"Rank: {rank} | "
                f"Title: {doc.get('title')} | "
                f"Rerank Score: {doc.get('rerank_score'):.6f} | "
                f"Hybrid Rank: {doc.get('hybrid_rank')} | "
                f"Fused: {doc.get('fused_score'):.4f}",
                flush=True,
            )

        return results

    def _refine_with_neighbors(
        self,
        question: str,
        results: list[dict],
    ) -> list[dict]:
        existing_ids = {
            doc.get("chunk_id") for doc in results if doc.get("chunk_id")
        }
        neighbor_ids: list[str] = []

        for doc in results:
            if doc.get("source_type") == "archived":
                continue
            document_id = doc.get("document_id")
            chunk_index = doc.get("chunk_index")
            if not document_id or chunk_index is None:
                continue

            for offset in (-1, 1):
                neighbor_idx = chunk_index + offset
                if neighbor_idx < 0:
                    continue
                neighbor_id = f"{document_id}:{neighbor_idx}"
                if neighbor_id not in existing_ids and neighbor_id not in neighbor_ids:
                    neighbor_ids.append(neighbor_id)

        if not neighbor_ids:
            return results

        fetched = self.search_repository.get_chunks_by_ids(neighbor_ids)
        neighbor_list = [
            chunk
            for chunk in fetched.values()
            if chunk.get("source_type") != "archived"
        ]
        if not neighbor_list:
            return results

        scores = self.reranker_service.score_documents(question, neighbor_list)
        scores_by_id = {
            chunk["chunk_id"]: score
            for chunk, score in zip(neighbor_list, scores)
            if chunk.get("chunk_id")
        }

        refined: list[dict] = []
        for doc in results:
            if doc.get("source_type") == "archived":
                refined.append(doc)
                continue

            document_id = doc.get("document_id")
            chunk_index = doc.get("chunk_index")
            if not document_id or chunk_index is None:
                refined.append(doc)
                continue

            best_neighbor: dict | None = None
            best_score: float | None = None

            for offset in (-1, 1):
                neighbor_id = f"{document_id}:{chunk_index + offset}"
                neighbor = fetched.get(neighbor_id)
                if not neighbor or neighbor.get("source_type") == "archived":
                    continue
                score = scores_by_id.get(neighbor_id)
                if score is None:
                    continue
                if best_score is None or score > best_score:
                    best_neighbor = neighbor
                    best_score = score

            current_score = float(doc.get("rerank_score", 0.0))
            if best_neighbor is not None and best_score is not None and (
                (best_score > 0.0 and best_score > current_score)
                or (best_score > current_score + 0.5)
            ):
                swapped = dict(best_neighbor)
                swapped["rerank_score"] = float(best_score)
                swapped["hybrid_rank"] = doc.get("hybrid_rank")
                swapped["fused_score"] = doc.get("fused_score", 0.0)
                refined.append(swapped)
            else:
                refined.append(doc)

        return refined

    @staticmethod
    def _breadcrumb(content: str) -> str | None:
        first_line = content.split("\n", 1)[0].strip()
        return first_line if " > " in first_line else None

    def _expand_same_section_siblings(
        self,
        results: list[dict],
        max_merged_chars: int = 2200,
    ) -> list[dict]:
        existing_ids = {doc.get("chunk_id") for doc in results if doc.get("chunk_id")}
        neighbor_ids: list[str] = []

        for doc in results:
            breadcrumb = self._breadcrumb(doc.get("content", ""))
            document_id = doc.get("document_id")
            chunk_index = doc.get("chunk_index")

            if not breadcrumb or not document_id or chunk_index is None:
                continue

            for offset in (-1, 1):
                neighbor_idx = chunk_index + offset
                if neighbor_idx < 0:
                    continue
                neighbor_id = f"{document_id}:{neighbor_idx}"
                if neighbor_id not in existing_ids and neighbor_id not in neighbor_ids:
                    neighbor_ids.append(neighbor_id)

        neighbors_by_id = self.search_repository.get_chunks_by_ids(neighbor_ids)
        if not neighbors_by_id:
            return results

        expanded: list[dict] = []
        for doc in results:
            content = doc.get("content", "")
            breadcrumb = self._breadcrumb(content)
            document_id = doc.get("document_id")
            chunk_index = doc.get("chunk_index")

            if not breadcrumb or not document_id or chunk_index is None:
                expanded.append(doc)
                continue

            parts = [(chunk_index, content)]
            total_len = len(content)

            for offset in (-1, 1):
                neighbor = neighbors_by_id.get(f"{document_id}:{chunk_index + offset}")
                if not neighbor:
                    continue
                neighbor_content = neighbor.get("content", "")
                if self._breadcrumb(neighbor_content) != breadcrumb:
                    continue
                if "\n" in neighbor_content:
                    body = neighbor_content.split("\n", 1)[1].lstrip("\n")
                else:
                    body = neighbor_content
                if not body:
                    continue
                candidate_addition = len("\n\n") + len(body)
                if total_len + candidate_addition > max_merged_chars:
                    continue
                parts.append((chunk_index + offset, body))
                total_len += candidate_addition

            if len(parts) == 1:
                expanded.append(doc)
                continue

            parts.sort(key=lambda item: item[0])
            merged = dict(doc)
            # Ensure breadcrumb stays only once at the top when prev chunk preceded current chunk
            if parts[0][0] < chunk_index:
                first_body = parts[0][1]
                cur_body = content.split("\n", 1)[1].lstrip("\n") if "\n" in content else content
                ordered_bodies = [first_body, cur_body] + [
                    body for idx, body in parts if idx > chunk_index
                ]
                merged["content"] = breadcrumb + "\n\n" + "\n\n".join(ordered_bodies)
            else:
                merged["content"] = "\n\n".join(text for _, text in parts)
            expanded.append(merged)

        return expanded
