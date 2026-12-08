from tech_support.infrastructure.external_services.elasticsearch_client import (
    ElasticsearchClient,
)


class ElasticsearchIndexManager:
    INDEX_NAME = "customer_support_knowledge"
    EMBEDDING_DIMENSION = 384

    def __init__(self, es_client: ElasticsearchClient):
        self.es = es_client

    def create_index(self) -> bool:
        client = self.es.client

        if client.indices.exists(index=self.INDEX_NAME):
            return False

        mapping = {
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 0,
            },
            "mappings": {
                "properties": {
                    "chunk_id": {"type": "keyword"},
                    "document_id": {"type": "keyword"},
                    "chunk_index": {"type": "integer"},
                    "content": {"type": "text"},
                    "embedding": {
                        "type": "dense_vector",
                        "dims": self.EMBEDDING_DIMENSION,
                        "similarity": "cosine",
                    },
                    "title": {
                        "type": "text",
                        "fields": {"keyword": {"type": "keyword"}},
                    },
                    "source": {"type": "keyword"},
                    "file_type": {"type": "keyword"},
                    "language": {"type": "keyword"},
                    "metadata": {"type": "flattened"},
                }
            },
        }

        client.indices.create(
            index=self.INDEX_NAME,
            body=mapping,
        )

        return True

    def index_exists(self) -> bool:
        return self.es.client.indices.exists(index=self.INDEX_NAME)

    def get_mapping(self) -> dict:
        return self.es.client.indices.get_mapping(index=self.INDEX_NAME)
