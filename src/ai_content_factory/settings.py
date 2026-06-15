"""Загрузка настроек проекта из переменных окружения и .env."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field

# Корень репозитория — на два уровня выше этого файла (src/ai_content_factory)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "output"

load_dotenv(PROJECT_ROOT / ".env")


class Settings(BaseModel):
    """Конфигурация pipeline: Tavily, Ollama и параметры видео по умолчанию."""

    tavily_api_key: str = Field(default="", description="Ключ Tavily API")
    ollama_base_url: str = Field(default="http://localhost:11434")
    ollama_model: str = Field(default="kimi-k2.6:cloud")
    default_language: str = Field(default="ru")
    default_video_width: int = Field(default=1080)
    default_video_height: int = Field(default=1920)
    default_time_range: str = Field(default="week")
    default_max_results: int = Field(default=8)
    project_root: Path = Field(default=PROJECT_ROOT)
    output_dir: Path = Field(default=OUTPUT_DIR)


def get_settings() -> Settings:
    """Собирает настройки из окружения с разумными значениями по умолчанию."""
    return Settings(
        tavily_api_key=os.getenv("TAVILY_API_KEY", ""),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        ollama_model=os.getenv("OLLAMA_MODEL", "kimi-k2.6:cloud"),
        default_language=os.getenv("DEFAULT_LANGUAGE", "ru"),
        default_video_width=int(os.getenv("DEFAULT_VIDEO_WIDTH", "1080")),
        default_video_height=int(os.getenv("DEFAULT_VIDEO_HEIGHT", "1920")),
        default_time_range=os.getenv("DEFAULT_TIME_RANGE", "week"),
        default_max_results=int(os.getenv("DEFAULT_MAX_RESULTS", "8")),
    )
