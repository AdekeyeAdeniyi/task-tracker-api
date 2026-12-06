
from pydantic import Field, PostgresDsn, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Task Tracker API"

    app_env: str = Field(default="development")

    debug: bool = False

    database_url: PostgresDsn = (
        "postgresql+asyncpg://postgres:postgres@localhost:5432/task_tracker"
    )

    jwt_secret_key: SecretStr
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30


settings = Settings()
