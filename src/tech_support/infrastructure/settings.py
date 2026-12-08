from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Technical Support Agent"
    app_env: str = "development"
    debug: bool = True

    database_url: str | None = None

    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimension: int = 384

    llm_provider: str = "gemini"
    llm_api_key: str | None = None
    llm_model: str = "gemini-3.8-flash"

    elasticsearch_url: str = "https://localhost:9200"
    elasticsearch_username: str = "elastic"
    elasticsearch_password: str | None = None
    elasticsearch_ca_certs: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
