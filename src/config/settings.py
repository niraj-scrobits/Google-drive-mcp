"""Application settings and configuration management."""

import os
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    # Google OAuth Configuration
    client_id: str = Field(..., alias="CLIENT_ID")
    client_secret: str = Field(..., alias="CLIENT_SECRET")
    redirect_uri: str = Field(default="http://localhost:3000", alias="REDIRECT_URI")

    # Pinecone Configuration
    pinecone_api_key: Optional[str] = Field(default=None, alias="PINECONE_API_KEY")
    pinecone_environment: Optional[str] = Field(default="us-east-1-aws", alias="PINECONE_ENVIRONMENT")
    pinecone_folders_host: Optional[str] = Field(default=None, alias="PINECONE_FOLDERS_HOST")
    pinecone_files_host: Optional[str] = Field(default=None, alias="PINECONE_FILES_HOST")
    pinecone_index_folders: str = Field(default="drive-folders", alias="PINECONE_INDEX_FOLDERS")
    pinecone_index_files: str = Field(default="drive-files", alias="PINECONE_INDEX_FILES")

    # Google Gemini Configuration
    gemini_api_key: Optional[str] = Field(default=None, alias="GEMINI_API_KEY")
    embedding_model: str = Field(default="text-embedding-004", alias="EMBEDDING_MODEL")

    # Application Settings
    token_path: Path = Field(default=Path("token.json"), alias="TOKEN_PATH")
    max_content_length: int = Field(default=100_000, alias="MAX_CONTENT_LENGTH")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def semantic_search_enabled(self) -> bool:
        """Check if semantic search is properly configured."""
        return bool(
            self.pinecone_api_key
            and self.gemini_api_key
            and self.pinecone_folders_host
            and self.pinecone_files_host
        )


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create global settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reload_settings() -> Settings:
    """Reload settings from environment (useful for testing)."""
    global _settings
    _settings = Settings()
    return _settings
