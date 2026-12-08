
from tech_support.infrastructure.external_services.elasticsearch_client import (
    ElasticsearchClient,
)

from tech_support.infrastructure.external_services.elasticsearch_index_manager import (
    ElasticsearchIndexManager,
)


def main():
    es = ElasticsearchClient()

    try:
        es.connect()

        manager = ElasticsearchIndexManager(es)

        exists = manager.index_exists()

        print(f"Index: {manager.INDEX_NAME}")
        print(f"Exists: {exists}")

        if exists:
            print("\nMapping:")
            print(manager.get_mapping())

            count_result = es.client.count(
                index=manager.INDEX_NAME
            )

            print("\nTotal indexed chunks:", count_result["count"])

        else:
            print("Index does not exist yet.")

    finally:
        es.close()


if __name__ == "__main__":
    main()
