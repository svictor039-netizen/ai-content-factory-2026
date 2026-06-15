"""Сборка content package — JSON-пакета одного запуска pipeline."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import __version__
from .audio_renderer import audio_relative_path_for_provider
from .settings import Settings, get_settings, resolve_avatar_file

DISCLAIMER = "Видео подготовлено на основе открытых источников."


class PackageBuilder:
    """Собирает и сохраняет content_package.json в папку запуска."""

    def __init__(
        self,
        output_dir: Path,
        settings: Settings | None = None,
    ) -> None:
        self.output_dir = output_dir
        self.settings = settings or get_settings()

    def build(
        self,
        *,
        topic: str,
        sources: list[dict[str, Any]],
        script_result: dict[str, Any],
    ) -> Path:
        """
        Формирует content_package.json и сохраняет в output_dir.

        Возвращает путь к сохранённому файлу.
        """
        width = self.settings.default_video_width
        height = self.settings.default_video_height
        has_audio = self.settings.enable_audio
        audio_provider = self.settings.tts_provider if has_audio else "none"
        audio_file = (
            audio_relative_path_for_provider(self.settings.tts_provider)
            if has_audio
            else None
        )
        avatar_file = resolve_avatar_file(self.settings)
        has_avatar = avatar_file is not None
        watermark = (
            (self.settings.watermark_text or "").strip()
            if has_avatar and self.settings.watermark_text
            else None
        )

        package: dict[str, Any] = {
            "project": "AI Content Factory 2026",
            "content_type": "news_short_video",
            "topic": topic,
            "language": self.settings.default_language,
            "video_format": {
                "duration_seconds": 60,
                "orientation": "vertical",
                "aspect_ratio": "9:16",
                "resolution": f"{width}x{height}",
                "format": "mp4",
                "file": "video.mp4",
                "has_audio": has_audio,
                "audio_provider": audio_provider,
                "audio_file": audio_file,
                "has_avatar": has_avatar,
                "avatar_path": self.settings.avatar_path if has_avatar else None,
                "watermark_text": watermark,
            },
            "sources": sources,
            "main_angle": script_result["main_angle"],
            "video_title": script_result["video_title"],
            "hook": script_result["hook"],
            "script_summary": script_result["script_summary"],
            "scenes": script_result["scenes"],
            "telegram_post": script_result["telegram_post"],
            "youtube_description": script_result["youtube_description"],
            "tags": script_result["tags"],
            "hashtags": script_result["hashtags"],
            "cta": script_result["cta"],
            "disclaimer": DISCLAIMER,
            "metadata": {
                "search_provider": "Tavily",
                "model": self.settings.ollama_model,
                "model_provider": "Ollama",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "version": __version__,
            },
        }

        self.output_dir.mkdir(parents=True, exist_ok=True)
        package_path = self.output_dir / "content_package.json"
        package_path.write_text(
            json.dumps(package, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return package_path
