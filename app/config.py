"""
Configuration management for the Turkish Video Translation System.
Uses pydantic-settings for type-safe environment variable parsing.
"""

import os
from pathlib import Path
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Redis Configuration
    redis_url: str = "redis://localhost:6379"
    
    # Whisper Model Selection
    # Options: tiny, base, small, medium, large
    whisper_model: str = "medium"
    
    # OpenAI API Key (optional, for GPT-4 translation)
    openai_api_key: str = ""
    
    # Data Directory
    data_dir: Path = Path("./data")
    
    # Job Timeout (seconds)
    job_timeout: int = 7200  # 2 hours
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
    
    @property
    def downloads_dir(self) -> Path:
        """Directory for downloaded YouTube videos."""
        path = self.data_dir / "downloads"
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @property
    def outputs_dir(self) -> Path:
        """Directory for final output files."""
        path = self.data_dir / "outputs"
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @property
    def temp_dir(self) -> Path:
        """Directory for temporary processing files."""
        path = self.data_dir / "temp"
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
