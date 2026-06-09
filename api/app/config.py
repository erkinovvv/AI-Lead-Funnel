from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки приложения берутся из .env / переменных окружения Docker."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    internal_api_key: str = Field(default="change-me-internal-key", alias="INTERNAL_API_KEY")
    telegram_bot_token: str | None = Field(default=None, alias="TELEGRAM_BOT_TOKEN")
    manager_telegram_chat_id: str | None = Field(default=None, alias="MANAGER_TELEGRAM_CHAT_ID")
    leads_db_path: str = Field(default="/data/leads.db", alias="LEADS_DB_PATH")


settings = Settings()
