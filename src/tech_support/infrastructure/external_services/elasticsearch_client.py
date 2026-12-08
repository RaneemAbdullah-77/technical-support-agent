from elasticsearch import Elasticsearch
from elasticsearch import ApiError, ConnectionError as ESConnectionError

from tech_support.infrastructure.settings import settings


class ElasticsearchClient:
    def __init__(self):
        self._client: Elasticsearch | None = None

    def connect(self) -> None:
        if self._client is not None:
            return

        if not settings.elasticsearch_password:
            raise ValueError("ELASTICSEARCH_PASSWORD is missing")

        if not settings.elasticsearch_ca_certs:
            raise ValueError("ELASTICSEARCH_CA_CERTS is missing")

        self._client = Elasticsearch(
            settings.elasticsearch_url,
            basic_auth=(
                settings.elasticsearch_username,
                settings.elasticsearch_password,
            ),
            ca_certs=settings.elasticsearch_ca_certs,
            request_timeout=30,
        )

    @property
    def client(self) -> Elasticsearch:
        if self._client is None:
            raise RuntimeError("Elasticsearch is not connected. Call connect() first.")

        return self._client

    def is_connected(self) -> bool:
        try:
            return self.client.ping()
        except (ESConnectionError, ApiError):
            return False

    def get_info(self) -> dict:
        return self.client.info()

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
