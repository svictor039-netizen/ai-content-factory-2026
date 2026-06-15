"""Загрузка настроек проекта из переменных окружения и .env."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field

# Корень репозитория — на два уровня выше этого файла (src/ai_content_factory)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "output"

DEFAULT_EDGE_TTS_VOICE = "ru-RU-DmitryNeural"

load_dotenv(PROJECT_ROOT / ".env")


def _parse_bool(value: str | None, default: bool) -> bool:
    """Парсит булево значение из строки окружения."""
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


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
    enable_audio: bool = Field(default=True, description="Включить озвучку TTS")
    tts_provider: str = Field(default="edge_tts")
    tts_language: str = Field(default="ru")
    tts_voice: str = Field(
        default=DEFAULT_EDGE_TTS_VOICE,
        description="Голос edge-tts или имя/ID для pyttsx3",
    )
    edge_tts_rate: str = Field(default="+0%")
    edge_tts_volume: str = Field(default="+0%")
    pyttsx3_rate: int = Field(default=165)
    pyttsx3_volume: float = Field(default=0.95)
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
        enable_audio=_parse_bool(os.getenv("ENABLE_AUDIO"), True),
        tts_provider=os.getenv("TTS_PROVIDER", "edge_tts"),
        tts_language=os.getenv("TTS_LANGUAGE", "ru"),
        tts_voice=os.getenv("TTS_VOICE", DEFAULT_EDGE_TTS_VOICE),
        edge_tts_rate=os.getenv("EDGE_TTS_RATE", "+0%"),
        edge_tts_volume=os.getenv("EDGE_TTS_VOLUME", "+0%"),
        pyttsx3_rate=int(os.getenv("PYTTSX3_RATE", "165")),
        pyttsx3_volume=float(os.getenv("PYTTSX3_VOLUME", "0.95")),
    )
