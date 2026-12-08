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

        index_manager = ElasticsearchIndexManager(es)

        created = index_manager.create_index()

        if created:
            print("Knowledge index created successfully!")
        else:
            print("Knowledge index already exists.")

        print("Index exists:", index_manager.index_exists())

        mapping = index_manager.get_mapping()

        print("Index mapping retrieved successfully!")
        print("Index name:", index_manager.INDEX_NAME)

    finally:
        es.close()


if __name__ == "__main__":
    main()
