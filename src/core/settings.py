from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class ClickhouseSettings(BaseSettings):
    # Clickhouse params
    CLICKHOUSE_HOST: str = "localhost"
    CLICKHOUSE_PORT: int = 8123
    CLICKHOUSE_DATABASE: str = "default"
    CLICKHOUSE_USER: str = "default"
    CLICKHOUSE_PASSWORD: str = ""
    CLICKHOUSE_SECURE: bool = False


class Settings(BaseSettings):
    # FastAPI app params
    APP_PORT: int = 8004
    APP_HOST: str = "localhost"
    PROJECT_NAME: str = "Data Warehouse Service [ORKENDEU]"
    PROJECT_VERSION: str = "1.0.0"
    API_PREFIX: str = "/api/v1"
    API_ENABLE_DOCS: bool = True
    BACKEND_CORS_ORIGINS: List[str] = []
    DEBUG: bool = True

    # Auth Service params
    AUTH_SERVICE_BASE_URL: str = "https://auth-service-app-dev:8001/api/v1"

    # HTTPX Client params
    TIMEOUT: int = 5
    MAX_KEEPALIVE_CONNECTIONS: int = 10
    MAX_CONNECTIONS: int = 100

    clickhouse: ClickhouseSettings = ClickhouseSettings()

    model_config = SettingsConfigDict(
        env_file="../../.envs/app/dev.env",
        env_file_encoding="utf-8",
        validate_environment=True,
    )

project_settings = Settings()
