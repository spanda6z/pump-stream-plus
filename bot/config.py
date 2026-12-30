"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Telegram
    bot_token: str = Field(..., description="Telegram Bot API token")
    admin_ids: str = Field(default="", description="Comma-separated Telegram user IDs of admins")

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/pump_stream",
        description="Async SQLAlchemy database URL",
    )

    # Bot Settings defaults (overridable via admin panel / DB)
    support_username: str = Field(default="PumpStreamSupport")
    payment_wallet: str = Field(default="")
    bot_name: str = Field(default="Pump Stream")
    invoice_prefix: str = Field(default="PS")

    # Runtime
    environment: str = Field(default="production")
    log_level: str = Field(default="INFO")
    webhook_host: str = Field(default="")
    webhook_path: str = Field(default="/webhook")
    webhook_secret: str = Field(default="")

    @field_validator("database_url")
    @classmethod
    def use_asyncpg_driver(cls, v: str) -> str:
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+asyncpg://" + v[len(prefix):]
        return v

    @field_validator("admin_ids", mode="before")
    @classmethod
    def parse_admin_ids(cls, v: str | int | List[int]) -> str:
        if isinstance(v, list):
            return ",".join(str(i) for i in v)
        return str(v) if v is not None else ""

    @property
    def admin_id_list(self) -> List[int]:
        if not self.admin_ids.strip():
            return []
        return [int(x.strip()) for x in self.admin_ids.split(",") if x.strip().isdigit()]

    @property
    def is_webhook(self) -> bool:
        return bool(self.webhook_host)


@lru_cache
def get_settings() -> Settings:
    return Settings()
