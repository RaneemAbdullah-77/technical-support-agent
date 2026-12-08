from elasticsearch import Elasticsearch

from tech_support.infrastructure.settings import settings


def test_connection():
    if not settings.elasticsearch_password:
        raise ValueError("ELASTICSEARCH_PASSWORD is missing")

    if not settings.elasticsearch_ca_certs:
        raise ValueError("ELASTICSEARCH_CA_CERTS is missing")

    client = Elasticsearch(
        settings.elasticsearch_url,
        basic_auth=(
            settings.elasticsearch_username,
            settings.elasticsearch_password,
        ),
        ca_certs=settings.elasticsearch_ca_certs,
    )

    try:
        info = client.info()

        print("Elasticsearch connection successful!")
        print(f"Cluster: {info['cluster_name']}")
        print(f"Version: {info['version']['number']}")

    finally:
        client.close()


if __name__ == "__main__":
    test_connection()
