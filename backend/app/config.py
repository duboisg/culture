from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./culture.sqlite3"
    cors_origins: str = "http://localhost:3000"
    raw_retention_days: int = 14
    monthly_budget_cad: float = 50.0
    job_cost_per_second_cad: float = 0.0
    job_cost_per_gb_cad: float = 0.0
    culture_api_key: str = ""
    culture_admin_api_key: str = ""
    expose_api_docs: bool = False
    api_cache_ttl_seconds: int = 300
    api_rate_limit_per_minute: int = 60
    api_max_response_bytes: int = 5_000_000
    api_request_timeout_seconds: float = 10.0
    db_statement_timeout_ms: int = 5_000
    qds_ingestion_enabled: bool = False

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
