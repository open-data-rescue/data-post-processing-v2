# -*- coding: utf-8 -*-
"""Application configuration."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    # Database configuration
    db_host: str = "localhost"
    db_port: int = 3306
    db_database: str = "climate_data_rescue"
    db_user: str
    db_password: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    #
    log_level: str = "DEBUG"
    # log_format: str = "json"
    log_format: str = "text"


settings = Settings()
