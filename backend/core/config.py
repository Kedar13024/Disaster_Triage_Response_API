"""Application settings loaded from environment variables and the .env file."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Define required database and token settings for the API."""

    database_user: str
    database_password: str
    database_host: str
    database_name: str
    database_port: int = Field(ge=1, le=65535)
    secret_key: SecretStr = Field(min_length=32)
    algorithm: Literal["HS256"]
    access_token_minutes: int = Field(gt=0)

    @property
    def database_pass(self) -> str:
        """Keep existing database URL callers compatible."""
        return self.database_password

    model_config = SettingsConfigDict(env_file=".env")


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings instance."""
    return Settings()
