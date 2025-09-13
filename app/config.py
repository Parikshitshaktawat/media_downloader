"""Configuration management for the media downloader service."""

import os
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application Configuration
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8080, alias="APP_PORT")
    
    # Download Configuration
    download_dir: Path = Field(default=Path("/app/downloads"), alias="DOWNLOAD_DIR")
    max_duration_minutes: int = Field(default=30, alias="MAX_DURATION_MINUTES")
    max_file_size_bytes: int = Field(default=524288000, alias="MAX_FILE_SIZE_BYTES")  # 500MB
    sync_timeout_seconds: int = Field(default=30, alias="SYNC_TIMEOUT_SECONDS")
    job_timeout_seconds: int = Field(default=900, alias="JOB_TIMEOUT_SECONDS")  # 15 minutes
    
    # Concurrency and Resource Limits
    max_concurrent_downloads: int = Field(default=3, alias="MAX_CONCURRENT_DOWNLOADS")
    min_disk_space_bytes: int = Field(default=1073741824, alias="MIN_DISK_SPACE_BYTES")  # 1GB
    
    # Cleaner Configuration
    cleaner_interval_hours: int = Field(default=1, alias="CLEANER_INTERVAL_HOURS")
    file_retention_hours: int = Field(default=24, alias="FILE_RETENTION_HOURS")
    
    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Ensure download directory exists
        self.download_dir.mkdir(parents=True, exist_ok=True)
    
    @property
    def max_duration_seconds(self) -> int:
        """Convert max duration from minutes to seconds."""
        return self.max_duration_minutes * 60
    
    @property
    def file_retention_seconds(self) -> int:
        """Convert file retention from hours to seconds."""
        return self.file_retention_hours * 3600


# Global settings instance
settings = Settings()
