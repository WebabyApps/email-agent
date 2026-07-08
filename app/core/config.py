from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AI Office Mail Agent"
    app_env: Literal["local", "test", "staging", "production"] = "local"
    app_secret_key: str = Field(default="change-me-in-production", min_length=16)
    access_token_expire_minutes: int = 60 * 24
    auto_create_tables: bool = False

    database_url: str = "postgresql+asyncpg://mail_agent:mail_agent@localhost:5432/mail_agent"
    redis_url: str = "redis://localhost:6379/0"
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "email_agent_documents"
    encryption_key: str | None = None

    llm_provider: str = "rules"
    llm_model: str = "local-rules"
    openai_api_key: str | None = None
    azure_openai_endpoint: AnyHttpUrl | None = None
    azure_openai_api_key: str | None = None
    openrouter_api_key: str | None = None
    anthropic_api_key: str | None = None
    gemini_api_key: str | None = None
    ollama_base_url: str = "http://localhost:11434"

    google_client_id: str | None = None
    google_client_secret: str | None = None
    microsoft_client_id: str | None = None
    microsoft_client_secret: str | None = None

    log_level: str = "INFO"
    otel_exporter_otlp_endpoint: str | None = None

    cookie_name: str = "mail_agent_session"
    frontend_origins: str = "http://localhost:4200,http://127.0.0.1:4200"

    @field_validator(
        "azure_openai_endpoint",
        "openai_api_key",
        "azure_openai_api_key",
        "openrouter_api_key",
        "anthropic_api_key",
        "gemini_api_key",
        "google_client_id",
        "google_client_secret",
        "microsoft_client_id",
        "microsoft_client_secret",
        "encryption_key",
        "otel_exporter_otlp_endpoint",
        mode="before",
    )
    @classmethod
    def empty_string_to_none(cls, value: object) -> object:
        return None if value == "" else value

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.frontend_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
