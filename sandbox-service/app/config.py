from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    sandbox_service_host: str = Field(default="0.0.0.0", alias="SANDBOX_SERVICE_HOST")
    sandbox_service_port: int = Field(default=8090, alias="SANDBOX_SERVICE_PORT")
    sandbox_service_api_key: str = Field(
        default="change-me-sandbox-key", alias="SANDBOX_SERVICE_API_KEY"
    )
    sandbox_image: str = Field(default="nexus-sandbox:latest", alias="SANDBOX_IMAGE")
    sandbox_enabled: bool = Field(default=True, alias="SANDBOX_ENABLED")
    max_code_bytes: int = Field(default=65536, alias="SANDBOX_MAX_CODE_BYTES")
    default_timeout_seconds: int = Field(default=30, alias="SANDBOX_DEFAULT_TIMEOUT")
    max_timeout_seconds: int = Field(default=300, alias="SANDBOX_MAX_TIMEOUT")
    mem_limit: str = Field(default="256m", alias="SANDBOX_MEM_LIMIT")
    cpu_quota: int = Field(default=50000, alias="SANDBOX_CPU_QUOTA")


@lru_cache
def get_settings() -> Settings:
    return Settings()
