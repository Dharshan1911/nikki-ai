from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    nexus_env: str = Field(default="development", alias="NEXUS_ENV")
    nexus_debug: bool = Field(default=True, alias="NEXUS_DEBUG")
    nexus_secret_key: str = Field(default="dev-secret-change-me", alias="NEXUS_SECRET_KEY")
    nexus_api_key: str | None = Field(default=None, alias="NEXUS_API_KEY")
    nexus_api_host: str = Field(default="0.0.0.0", alias="NEXUS_API_HOST")
    nexus_api_port: int = Field(default=8000, alias="NEXUS_API_PORT")
    nexus_cors_origins: str = Field(
        default="http://localhost:5173,http://localhost:3000",
        alias="NEXUS_CORS_ORIGINS",
    )

    database_url: str = Field(
        default="postgresql+asyncpg://nexus:nexus@localhost:5432/nexus_ai",
        alias="DATABASE_URL",
    )
    database_sync_url: str = Field(
        default="postgresql://nexus:nexus@localhost:5432/nexus_ai",
        alias="DATABASE_SYNC_URL",
    )

    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")
    use_redis_bus: bool = Field(default=True, alias="USE_REDIS_BUS")

    wake_word: str = Field(default="nexus", alias="WAKE_WORD")
    voice_stt_provider: str = Field(default="whisper_local", alias="VOICE_STT_PROVIDER")
    voice_tts_provider: str = Field(default="piper", alias="VOICE_TTS_PROVIDER")

    llm_provider: str = Field(default="ollama", alias="LLM_PROVIDER")
    llm_base_url: str = Field(default="http://localhost:11434", alias="LLM_BASE_URL")
    llm_model: str = Field(default="llama3.2", alias="LLM_MODEL")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    anthropic_api_key: str | None = Field(default=None, alias="ANTHROPIC_API_KEY")
    github_token: str | None = Field(default=None, alias="GITHUB_TOKEN")

    require_approval_for_dangerous: bool = Field(
        default=True, alias="REQUIRE_APPROVAL_FOR_DANGEROUS"
    )
    sandbox_enabled: bool = Field(default=True, alias="SANDBOX_ENABLED")
    sandbox_service_url: str = Field(
        default="http://sandbox-service:8090", alias="SANDBOX_SERVICE_URL"
    )
    sandbox_service_api_key: str = Field(
        default="change-me-sandbox-key", alias="SANDBOX_SERVICE_API_KEY"
    )
    audit_log_retention_days: int = Field(default=90, alias="AUDIT_LOG_RETENTION_DAYS")

    allowed_command_prefixes: str = Field(
        default="ls,cat,grep,find,git,python,pip,npm,node",
        alias="ALLOWED_COMMAND_PREFIXES",
    )
    blocked_command_patterns: str = Field(
        default="rm -rf /,mkfs,dd if=,:(){ :|:& };:",
        alias="BLOCKED_COMMAND_PATTERNS",
    )

    pi_default_user: str = Field(default="pi", alias="PI_DEFAULT_USER")
    pi_ssh_key_path: str = Field(
        default="/app/data/secrets/pi_key", alias="PI_SSH_KEY_PATH"
    )

    data_dir: str = Field(default="/app/data", alias="NEXUS_DATA_DIR")
    projects_dir: str = Field(default="/app/data/projects", alias="NEXUS_PROJECTS_DIR")
    linux_workspace_dir: str = Field(
        default="/app/data/workspace", alias="NEXUS_LINUX_WORKSPACE_DIR"
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.nexus_cors_origins.split(",") if o.strip()]

    @property
    def allowed_prefixes_list(self) -> List[str]:
        return [p.strip() for p in self.allowed_command_prefixes.split(",") if p.strip()]

    @property
    def blocked_patterns_list(self) -> List[str]:
        return [p.strip() for p in self.blocked_command_patterns.split(",") if p.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
