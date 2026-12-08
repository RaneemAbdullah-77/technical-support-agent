
from tech_support.infrastructure.external_services.elasticsearch_client import (
    ElasticsearchClient,
)

INDEX_NAME = "customer_support_knowledge"


def main():
    es = ElasticsearchClient()

    try:
        es.connect()

        response = es.client.search(
            index=INDEX_NAME,
            size=5,
            query={"match_all": {}},
            source=[
                "document_id",
                "chunk_id",
                "chunk_index",
                "title",
                "source",
                "file_type",
                "content",
            ],
            aggs={
                "unique_documents": {
                    "cardinality": {"field": "document_id"}
                },
                "file_types": {
                    "terms": {"field": "file_type", "size": 20}
                },
                "top_sources": {
                    "terms": {"field": "source", "size": 10}
                },
            },
        )

        aggregations = response["aggregations"]

        print("Unique Documents:",
              aggregations["unique_documents"]["value"])

        print("\nFile Types:")
        for item in aggregations["file_types"]["buckets"]:
            print(item["key"], ":", item["doc_count"])

        print("\nTop Sources:")
        for item in aggregations["top_sources"]["buckets"]:
            print(item["key"], ":", item["doc_count"])

        print("\nSample Chunks:")
        for hit in response["hits"]["hits"]:
            print("\n-------------------------")
            print(hit["_source"])

    finally:
        es.close()


if __name__ == "__main__":
    main()
