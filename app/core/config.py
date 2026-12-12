"""Read process settings and build role-specific database URLs."""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    """Hold deployment settings read from the environment or local .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    http_port: int = Field(default=8000, ge=1, le=65535)
    db_host: str = "localhost"
    db_port: int = Field(default=5432, ge=1, le=65535)
    db_name: str = "courier_hub"
    db_app_user: str = "courier_app"
    db_app_password: SecretStr | None = None
    db_migration_user: str = "courier_migrator"
    db_migration_password: SecretStr | None = None
    jwt_secret: SecretStr | None = None
    demo_password: SecretStr | None = None
    jwt_access_ttl_minutes: int = Field(default=30, gt=0)
    jwt_issuer: str = "courier-hub"
    jwt_audience: str = "courier-hub-api"
    city_timezone: str = "Europe/Moscow"

    def database_url(self, *, migration: bool = False) -> URL:
        """Build an async PostgreSQL URL with credentials for the selected role."""
        password = self.db_migration_password if migration else self.db_app_password
        username = self.db_migration_user if migration else self.db_app_user
        if password is None or not password.get_secret_value():
            setting = "DB_MIGRATION_PASSWORD" if migration else "DB_APP_PASSWORD"
            raise RuntimeError(f"Set {setting} to open a database connection.")
        return URL.create(
            "postgresql+asyncpg",
            username=username,
            password=password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )


@lru_cache
def get_settings() -> Settings:
    """Reuse one validated settings instance for the process."""
    return Settings()


SettingsDep = Annotated[Settings, Depends(get_settings)]
