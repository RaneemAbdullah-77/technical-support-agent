from tech_support.infrastructure.external_services.elasticsearch_client import (
    ElasticsearchClient,
)


def main():
    es = ElasticsearchClient()

    try:
        es.connect()

        if not es.is_connected():
            raise RuntimeError("Elasticsearch connection failed")

        info = es.get_info()

        print("Connection successful!")
        print("Cluster:", info["cluster_name"])
        print("Version:", info["version"]["number"])

    finally:
        es.close()


if __name__ == "__main__":
    main()
