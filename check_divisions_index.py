
from tech_support.infrastructure.external_services.elasticsearch_client import (
    ElasticsearchClient,
)

INDEX_NAME = "customer_support_knowledge"

DIVISIONS = [
    "Marketplace",
    "Academy",
    "Talents",
    "Solutions",
    "Services",
    "Community",
]


def main():
    es = ElasticsearchClient()

    try:
        es.connect()
        client = es.client

        print("Connected to Elasticsearch.")
        print(f"Index: {INDEX_NAME}")

        found_chunks = {}

        for division in DIVISIONS:
            response = client.search(
                index=INDEX_NAME,
                query={
                    "match_phrase": {
                        "content": division
                    }
                },
                size=20,
                track_total_hits=True,
            )

            total = response["hits"]["total"]
            count = total["value"] if isinstance(total, dict) else total

            print(f"\n{'=' * 60}")
            print(f"Division: {division}")
            print(f"Matching chunks: {count}")

            for hit in response["hits"]["hits"]:
                source = hit["_source"]
                chunk_id = source.get("chunk_id", hit["_id"])

                found_chunks[chunk_id] = source

                print(f"\nTitle: {source.get('title', 'N/A')}")
                print(f"Source: {source.get('source', 'N/A')}")
                print(f"Chunk ID: {chunk_id}")
                print("Content:")
                print(source.get("content", "")[:1500])

        print(f"\n{'=' * 60}")
        print("SUMMARY")
        print(f"Total unique matching chunks: {len(found_chunks)}")

        for division in DIVISIONS:
            print(f"- {division}")

    except Exception as exc:
        print(f"\nERROR: {type(exc).__name__}: {exc}")

    finally:
        es.close()


if __name__ == "__main__":
    main()
