from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "SentraForge Security Platform"
    app_env: str = "dev"
    app_port: int = 8000
    jwt_secret: str = "change-me-in-prod"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    postgres_dsn: str = "postgresql+psycopg://postgres:postgres@localhost:5432/sentraforge"
    redis_url: str = "redis://localhost:6379/0"
    otlp_endpoint: str | None = None
    enable_redis_worker: bool = True
    redis_stream_name: str = "sentraforge.events"
    redis_consumer_group: str = "sentraforge-workers"
    redis_consumer_name: str = "worker-1"
    execution_webhook_secret: str = "change-me-webhook-secret"

    llm_provider_order: str = "ollama_llama3,ollama_qwen"
    ollama_base_url: str = "http://localhost:11434"
    ollama_llama3_model: str = "llama3"
    ollama_qwen_model: str = "qwen2.5"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-1.5-flash"

    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
