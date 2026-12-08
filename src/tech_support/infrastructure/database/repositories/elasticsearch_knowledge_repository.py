
import re
from uuid import UUID

from elasticsearch import helpers

from tech_support.infrastructure.external_services.elasticsearch_client import (
    ElasticsearchClient,
)

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "shall",
    "should", "can", "could", "may", "might", "must",
    "i", "me", "my", "we", "our", "you", "your", "he", "him", "his",
    "she", "her", "it", "its", "they", "them", "their",
    "what", "which", "who", "whom", "this", "that", "these", "those",
    "how", "why", "when", "where",
    "in", "on", "at", "to", "for", "of", "with", "by", "from", "about",
    "into", "through", "during", "before", "after",
    "between", "betn", "btw", "and", "or", "but", "if", "then", "so",
    "than", "too", "very", "just",
    "want", "need", "tell", "give", "show", "explain", "know", "please",
    "help", "details", "detail", "info", "information",
    "difference", "differences", "compare", "comparison", "vs", "versus",
    "ما", "هو", "هي", "عن", "من", "في", "على", "إلى", "الى", "هل",
    "كيف", "ايه", "إيه", "عايز", "عاوز", "عايزه", "عاوزة", "الفرق",
    "بين", "و", "أو", "او", "تفاصيل",
}

NUMBER_EQUIVALENTS: dict[str, str] = {
    "1": "one", "one": "1",
    "2": "two", "two": "2",
    "3": "three", "three": "3",
    "4": "four", "four": "4",
    "5": "five", "five": "5",
    "6": "six", "six": "6",
    "7": "seven", "seven": "7",
    "8": "eight", "eight": "8",
    "9": "nine", "nine": "9",
    "10": "ten", "ten": "10",
    "11": "eleven", "eleven": "11",
    "12": "twelve", "twelve": "12",
}


class ElasticsearchKnowledgeRepository:

    INDEX_NAME = "customer_support_knowledge"
    EMBEDDING_DIMENSION = 384

    def __init__(self, es_client: ElasticsearchClient):
        self.es = es_client

    @staticmethod
    def _classify_source(source: str) -> str:
        path = source.replace("\\", "/").casefold()

        if "_04 versions" in path or "replaced " in path:
            return "archived"

        if "prototyping" in path or "prototype" in path:
            return "prototype"

        if "test" in path or "testing" in path:
            return "test"

        if path.endswith((".py", ".xml", ".feature")):
            return "code"

        if path.endswith(".md"):
            return "documentation"

        if path.endswith(".json"):
            return "data"

        if path.endswith(".html"):
            return "web_content"

        return "unknown"

    @staticmethod
    def _extract_keywords(question: str) -> str:
        tokens = re.findall(r"[A-Za-z0-9\u0600-\u06FF]+", question.casefold())
        kept = []
        seen = set()
        for token in tokens:
            if (
                token not in STOPWORDS
                and (len(token) > 1 or token.isdigit())
                and token not in seen
            ):
                seen.add(token)
                kept.append(token)
        return " ".join(kept) if kept else question.strip()

    @staticmethod
    def _expand_plurals(keywords: str) -> str:
        tokens = keywords.split()
        expanded = []
        seen = set()
        for token in tokens:
            if token not in seen:
                seen.add(token)
                expanded.append(token)
        for token in tokens:
            if token in NUMBER_EQUIVALENTS:
                equiv = NUMBER_EQUIVALENTS[token]
                if equiv not in seen:
                    seen.add(equiv)
                    expanded.append(equiv)
            if token.isascii() and len(token) >= 3:
                variant = (
                    token[:-1]
                    if token.endswith("s") and not token.endswith("ss")
                    else token + "s"
                )
                if variant not in seen:
                    seen.add(variant)
                    expanded.append(variant)
        return " ".join(expanded)

    def index_chunks(
        self,
        document_id: UUID,
        title: str,
        source: str,
        file_type: str,
        chunks: list,
        embeddings: list[list[float]],
    ) -> int:

        if len(chunks) != len(embeddings):
            raise ValueError("Number of embeddings does not match number of chunks.")

        for embedding in embeddings:
            if len(embedding) != self.EMBEDDING_DIMENSION:
                raise ValueError("Invalid embedding dimensions.")

        actions = []

        for chunk, embedding in zip(chunks, embeddings):
            chunk_id = f"{document_id}:{chunk.chunk_index}"

            actions.append(
                {
                    "_op_type": "index",
                    "_index": self.INDEX_NAME,
                    "_id": chunk_id,
                    "_source": {
                        "chunk_id": chunk_id,
                        "document_id": str(document_id),
                        "chunk_index": chunk.chunk_index,
                        "content": chunk.content,
                        "embedding": embedding,
                        "title": title,
                        "source": source,
                        "file_type": file_type,
                    },
                }
            )

        client = self.es.client

        if actions:
            success, errors = helpers.bulk(
                client,
                actions,
                refresh="wait_for",
                raise_on_error=False,
            )

            if errors:
                raise RuntimeError(f"Elasticsearch indexing failed: {errors[:3]}")
        else:
            success = 0

        client.delete_by_query(
            index=self.INDEX_NAME,
            query={
                "bool": {
                    "filter": [
                        {"term": {"document_id": str(document_id)}},
                        {"range": {"chunk_index": {"gte": len(chunks)}}},
                    ]
                }
            },
            refresh=True,
        )

        return success

    def search_bm25(self, question: str, limit: int = 20):
        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        if limit <= 0:
            raise ValueError("Limit must be greater than zero.")

        keywords = self._extract_keywords(question)
        expanded = self._expand_plurals(keywords)

        response = self.es.client.search(
            index=self.INDEX_NAME,
            query={
                "bool": {
                    "should": [
                        {
                            "multi_match": {
                                "query": keywords,
                                "fields": ["title^3", "content^2"],
                                "type": "best_fields",
                                "operator": "or",
                                "minimum_should_match": "75%",
                                "fuzziness": "AUTO",
                                "boost": 4.0,
                            }
                        },
                        {
                            "multi_match": {
                                "query": expanded,
                                "fields": ["title^3", "content^2"],
                                "type": "best_fields",
                                "operator": "or",
                                "minimum_should_match": "50%",
                                "fuzziness": "AUTO",
                                "boost": 2.0,
                            }
                        },
                        {
                            "multi_match": {
                                "query": question,
                                "fields": ["title^3", "content^2"],
                                "type": "best_fields",
                                "operator": "or",
                                "fuzziness": "AUTO",
                                "boost": 0.5,
                            }
                        },
                    ],
                    "minimum_should_match": 1,
                }
            },
            size=limit,
        )

        results = []

        for hit in response["hits"]["hits"]:
            source = hit["_source"]

            results.append({
                "chunk_id": source["chunk_id"],
                "document_id": source["document_id"],
                "chunk_index": source["chunk_index"],
                "content": source["content"],
                "title": source["title"],
                "source": source["source"],
                "file_type": source.get("file_type", ""),
                "source_type": self._classify_source(source["source"]),
                "score": hit["_score"],
            })

        return results
    def search_vector(
        self,
        query_embedding: list[float],
        limit: int = 5,
    ) -> list[dict]:

        if len(query_embedding) != self.EMBEDDING_DIMENSION:
            raise ValueError("Invalid query embedding dimensions.")

        if limit <= 0:
            raise ValueError("Limit must be greater than zero.")

        response = self.es.client.search(
            index=self.INDEX_NAME,
            knn={
                "field": "embedding",
                "query_vector": query_embedding,
                "k": limit,
                "num_candidates": max(limit * 10, 50),
            },
            size=limit,
        )

        results = []

        for hit in response["hits"]["hits"]:
            source = hit["_source"]

            results.append(
                {
                    "chunk_id": source["chunk_id"],
                    "document_id": source["document_id"],
                    "chunk_index": source["chunk_index"],
                    "content": source["content"],
                    "title": source["title"],
                    "source": source["source"],
                    "file_type": source.get("file_type", ""),
                    "source_type": self._classify_source(source["source"]),
                    "score": hit["_score"],
                }
            )

        return results

    def search_hybrid(
        self,
        question: str,
        query_embedding: list[float],
        limit: int = 5,
        candidate_limit: int = 20,
        rrf_k: int = 20,
        max_per_source: int = 3,
    ) -> list[dict]:

        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        if len(query_embedding) != self.EMBEDDING_DIMENSION:
            raise ValueError("Invalid query embedding dimensions.")

        if limit <= 0 or candidate_limit <= 0 or rrf_k <= 0:
            raise ValueError("Search limits and rrf_k must be greater than zero.")

        bm25_results = self.search_bm25(
            question=question,
            limit=candidate_limit,
        )

        vector_results = self.search_vector(
            query_embedding=query_embedding,
            limit=candidate_limit,
        )
        fused_results = {}

        for search_type, results in (
            ("bm25", bm25_results),
            ("vector", vector_results),
        ):
            for rank, result in enumerate(results, start=1):
                chunk_id = result["chunk_id"]

                if chunk_id not in fused_results:
                    fused_results[chunk_id] = {
                        **result,
                        "rrf_score": 0.0,
                        "bm25_score": None,
                        "vector_score": None,
                    }

                fused_results[chunk_id]["rrf_score"] += (
                    1.0 / (rrf_k + rank)
                )

                if search_type == "bm25":
                    fused_results[chunk_id]["bm25_score"] = result["score"]
                else:
                    fused_results[chunk_id]["vector_score"] = result["score"]

        source_weights = {
            "documentation": 1.15,
            "code": 0.90,
            "data": 0.85,
            "web_content": 0.75,
            "prototype": 0.65,
            "test": 0.70,
            "archived": 0.35,
            "unknown": 0.90,
        }

        for result in fused_results.values():
            result["final_score"] = result["rrf_score"] * source_weights.get(
                result.get("source_type", "unknown"),
                0.90,
            )

        ranked_results = sorted(
            fused_results.values(),
            key=lambda item: item["final_score"],
            reverse=True,
        )

        unique_results = []
        deferred_results = []
        seen_content = set()
        source_counts: dict[str, int] = {}

        for result in ranked_results:
            normalized_content = " ".join(
                result["content"].split()
            ).casefold()

            if normalized_content in seen_content:
                continue

            seen_content.add(normalized_content)

            source_key = (
                str(result.get("source") or result.get("document_id") or "")
                .replace("\\", "/")
                .strip()
                .casefold()
            )
            count = source_counts.get(source_key, 0)
            if count < max_per_source:
                unique_results.append(result)
                source_counts[source_key] = count + 1
            else:
                deferred_results.append(result)

            if len(unique_results) == limit:
                break

        if len(unique_results) < limit:
            unique_results.extend(deferred_results[: limit - len(unique_results)])

        print("\n========== HYBRID SEARCH RANKING ==========")

        for rank, result in enumerate(unique_results[:limit], start=1):
            print(f"\nRank: {rank}")
            print(f"Title: {result['title']}")
            print(f"Source: {result.get('source', 'N/A')}")
            print(f"File Type: {result['file_type']}")
            print(f"RRF Score: {result['rrf_score']:.6f}")
            print(f"Final Score: {result['final_score']:.6f}")
            print(f"BM25 Score: {result['bm25_score']}")
            print(f"Vector Score: {result['vector_score']}")

        return unique_results[:limit]

    def get_chunks_by_ids(self, chunk_ids: list[str]) -> dict[str, dict]:
        if not chunk_ids:
            return {}

        response = self.es.client.mget(
            index=self.INDEX_NAME,
            ids=chunk_ids,
        )

        chunks: dict[str, dict] = {}
        for doc in response.get("docs", []):
            if not doc.get("found"):
                continue
            src = dict(doc["_source"])
            src["source_type"] = self._classify_source(src.get("source", ""))
            src.setdefault("score", 0.0)
            chunks[doc["_id"]] = src
        return chunks

    def delete_document(self, document_id: UUID) -> None:
        self.es.client.delete_by_query(
            index=self.INDEX_NAME,
            query={
                "term": {
                    "document_id": str(document_id)
                }
            },
            refresh=True,
        )

    def count_chunks(self, document_id: UUID) -> int:
        result = self.es.client.count(
            index=self.INDEX_NAME,
            query={"term": {"document_id": str(document_id)}},
        )

        return result["count"]




