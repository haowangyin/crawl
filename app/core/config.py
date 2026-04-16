from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Crawler Admin System"
    app_env: str = "dev"
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/crawler_admin"
    app_secret_key: str = "change-this-secret-key"
    jwt_algorithm: str = "HS256"
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"
    crawl_run_mode: str = "async"
    crawler_http_timeout: int = 15
    crawler_user_agent: str = "CrawlerAdminBot/0.1"
    object_storage_enabled: bool = False
    object_storage_mode: str = "local"
    object_storage_endpoint: str = "localhost:9000"
    object_storage_access_key: str = "minioadmin"
    object_storage_secret_key: str = "minioadmin"
    object_storage_bucket: str = "crawler-raw"
    object_storage_secure: bool = False
    object_storage_local_dir: str = "storage"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
