"""Генерация сценария новостного ролика на основе источников Tavily."""

from __future__ import annotations

import json
from typing import Any

from .ollama_client import OllamaClient
from .prompts import SYSTEM_PROMPT_RU, build_user_prompt

MIN_SOURCES = 3
MIN_SCENES = 6
MAX_SCENES = 8
MAX_HEADLINE_LENGTH = 60

REQUIRED_FIELDS = (
    "main_angle",
    "video_title",
    "hook",
    "script_summary",
    "scenes",
    "telegram_post",
    "youtube_description",
    "tags",
    "hashtags",
    "cta",
)


class ScriptGenerationError(ValueError):
    """Ошибка генерации или валидации сценария."""


class ScriptGenerator:
    """Связывает нормализованные источники с Ollama для получения сценария."""

    def __init__(self, ollama: OllamaClient | None = None) -> None:
        self.ollama = ollama or OllamaClient()

    def generate_script(
        self,
        topic: str,
        sources: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Формирует промпт, вызывает Ollama и возвращает проверенный dict сценария.
        """
        if len(sources) < MIN_SOURCES:
            raise ScriptGenerationError(
                f"Недостаточно источников для сценария: нужно минимум {MIN_SOURCES}."
            )

        prompt = build_user_prompt(topic, sources)
        raw_response = self.ollama.generate(prompt, system=SYSTEM_PROMPT_RU)
        cleaned = self._strip_markdown_json(raw_response)

        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ScriptGenerationError(
                "Не удалось распарсить JSON ответа модели. "
                f"Проверьте формат ответа Ollama. Детали: {exc}"
            ) from exc

        if not isinstance(parsed, dict):
            raise ScriptGenerationError(
                "Ответ модели должен быть JSON-объектом."
            )

        if "error" in parsed and str(parsed["error"]).strip():
            raise ScriptGenerationError(
                f"Модель сообщила о недостатке данных: {parsed['error']}"
            )

        allowed_urls = {
            str(s.get("url", "")).strip().rstrip("/").lower()
            for s in sources
            if s.get("url")
        }
        self._validate_script(parsed, allowed_urls)
        return parsed

    def _strip_markdown_json(self, text: str) -> str:
        """Убирает случайные markdown-обёртки ```json ... ``` из ответа модели."""
        text = text.strip()
        if not text.startswith("```"):
            return text

        # Снимаем открывающий fence: ``` или ```json
        first_line_end = text.find("\n")
        if first_line_end == -1:
            return text.strip("`").removeprefix("json").strip()
        text = text[first_line_end + 1 :]

        # Снимаем закрывающий ```
        if text.rstrip().endswith("```"):
            text = text.rstrip()[:-3]
        return text.strip()

    def _validate_script(
        self,
        script: dict[str, Any],
        allowed_urls: set[str],
    ) -> None:
        """Проверяет обязательные поля и структуру scenes."""
        missing = [field for field in REQUIRED_FIELDS if field not in script]
        if missing:
            raise ScriptGenerationError(
                f"В ответе модели отсутствуют обязательные поля: {', '.join(missing)}"
            )

        for field in ("main_angle", "video_title", "hook", "script_summary",
                      "telegram_post", "youtube_description", "cta"):
            if not str(script.get(field) or "").strip():
                raise ScriptGenerationError(
                    f"Поле '{field}' не должно быть пустым."
                )

        tags = script.get("tags")
        hashtags = script.get("hashtags")
        if not isinstance(tags, list) or not tags:
            raise ScriptGenerationError("Поле 'tags' должно быть непустым массивом.")
        if not isinstance(hashtags, list) or not hashtags:
            raise ScriptGenerationError("Поле 'hashtags' должно быть непустым массивом.")

        scenes = script.get("scenes")
        if not isinstance(scenes, list):
            raise ScriptGenerationError("Поле 'scenes' должно быть массивом.")

        scene_count = len(scenes)
        if scene_count < MIN_SCENES or scene_count > MAX_SCENES:
            raise ScriptGenerationError(
                f"Количество сцен должно быть от {MIN_SCENES} до {MAX_SCENES}, "
                f"получено: {scene_count}."
            )

        for index, scene in enumerate(scenes, start=1):
            if not isinstance(scene, dict):
                raise ScriptGenerationError(f"Сцена #{index}: ожидается объект.")

            headline = str(scene.get("headline") or "").strip()
            body = str(scene.get("body") or "").strip()
            source_url = str(scene.get("source_url") or "").strip()

            if not headline:
                raise ScriptGenerationError(f"Сцена #{index}: отсутствует headline.")
            if len(headline) > MAX_HEADLINE_LENGTH:
                raise ScriptGenerationError(
                    f"Сцена #{index}: headline длиннее {MAX_HEADLINE_LENGTH} символов."
                )
            if not body:
                raise ScriptGenerationError(f"Сцена #{index}: отсутствует body.")
            if not source_url:
                raise ScriptGenerationError(f"Сцена #{index}: отсутствует source_url.")

            normalized_url = source_url.rstrip("/").lower()
            if normalized_url not in allowed_urls:
                raise ScriptGenerationError(
                    f"Сцена #{index}: source_url не найден в sources.json."
                )
