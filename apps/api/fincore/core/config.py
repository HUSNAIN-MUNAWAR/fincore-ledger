from functools import lru_cache
from typing import Annotated

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="FINCORE_", env_file=".env", extra="ignore")

    env: str = "development"
    database_url: str = "sqlite:///./fincore.db"
    redis_url: str = "redis://localhost:6379/0"
    jwt_secret: str = "development-only-secret-change-me-32-chars"
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000"]
    )
    allowed_hosts: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["localhost", "127.0.0.1", "api", "testserver"]
    )
    provider_mode: str = "development"
    webhook_worker_enabled: bool = True
    max_request_bytes: int = 1_048_576
    rate_limit_per_minute: int = 120

    @field_validator("cors_origins", "allowed_hosts", mode="before")
    @classmethod
    def split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @model_validator(mode="after")
    def validate_runtime_security(self) -> "Settings":
        if self.env.lower() != "production":
            return self

        insecure_secret_markers = (
            "development-only",
            "replace-with",
            "change-before-production",
        )
        if len(self.jwt_secret) < 32 or any(
            marker in self.jwt_secret.lower() for marker in insecure_secret_markers
        ):
            raise ValueError("FINCORE_JWT_SECRET must be a unique production secret")
        if self.provider_mode.lower() == "development":
            raise ValueError("FINCORE_PROVIDER_MODE=development is not allowed in production")
        if self.database_url.lower().startswith("sqlite"):
            raise ValueError("SQLite is not allowed for production money movement")
        if not self.cors_origins or "*" in self.cors_origins:
            raise ValueError("FINCORE_CORS_ORIGINS must explicitly list production origins")
        if not self.allowed_hosts or "*" in self.allowed_hosts:
            raise ValueError("FINCORE_ALLOWED_HOSTS must explicitly list production hosts")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
