from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    app_name: str = "BBT Radar"
    app_env: str = "development"
    debug: bool = True
    host: str = "127.0.0.1"
    port: int = 8000
    database_url: str = "sqlite:///./data/bbt_radar.db"
    user_agent: str = "BBTRadar/0.1 (+internal research tool)"
    request_timeout_seconds: int = 20
    max_article_bytes: int = 3_000_000
    max_content_characters: int = 50_000
    default_crawl_interval_minutes: int = 60
    min_seconds_between_requests_per_domain: float = 5
    max_articles_per_source_per_run: int = 20
    max_full_body_articles_per_source_per_run: int = 4
    scheduler_enabled: bool = True
    scheduler_interval_minutes: int = 30
    run_ingestion_on_startup: bool = True
    min_visible_score: int = 55
    high_priority_score: int = 80
    article_retention_days: int = 365
    raw_content_retention_days: int = 30
    allow_private_source_hosts: bool = False
    csrf_secret: str = "change-this-local-secret"
    ollama_enabled: bool = False
    local_summarizer_enabled: bool = False
    local_summarizer_model: str = "google-t5/t5-small"
    local_summarizer_max_input_tokens: int = 512
    local_summarizer_max_new_tokens: int = 110

    @field_validator("debug", mode="before")
    @classmethod
    def normalize_debug(cls, value: object) -> object:
        if isinstance(value, str) and value.lower() not in {"1", "0", "true", "false", "yes", "no", "on", "off"}:
            return False
        return value

    def ensure_directories(self) -> None:
        (ROOT / "data").mkdir(exist_ok=True)
        (ROOT / "logs").mkdir(exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
