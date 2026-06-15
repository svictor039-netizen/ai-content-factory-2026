"""Генерация текста озвучки и TTS-аудио из content_package.json."""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from typing import Any

from .settings import DEFAULT_EDGE_TTS_VOICE, Settings, get_settings

# Паттерн URL для исключения из озвучки
_URL_PATTERN = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
# Домены в тексте (example.com)
_DOMAIN_PATTERN = re.compile(
    r"\b(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}\b",
    re.IGNORECASE,
)

SCRIPT_FILENAME = "script.txt"
TEST_PHRASE = (
    "Здравствуйте. Это тест мужской русской озвучки для проекта AI Content Factory."
)


class Pyttsx3NotInstalledError(ImportError):
    """pyttsx3 не установлен в окружении."""


class EdgeTtsNotInstalledError(ImportError):
    """edge-tts не установлен в окружении."""


class AudioRenderError(RuntimeError):
    """Ошибка генерации озвучки."""


def normalize_tts_provider(provider: str) -> str:
    """Нормализует имя провайдера (edge-tts → edge_tts)."""
    return provider.strip().lower().replace("-", "_")


def audio_relative_path_for_provider(provider: str) -> str:
    """Относительный путь к файлу озвучки для провайдера."""
    if normalize_tts_provider(provider) == "pyttsx3":
        return "audio/voiceover.wav"
    return "audio/voiceover.mp3"


class AudioRenderer:
    """Собирает script.txt и озвучку через edge-tts (по умолчанию) или pyttsx3."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.voice_warning: str | None = None

    @property
    def provider(self) -> str:
        return normalize_tts_provider(self.settings.tts_provider)

    def audio_relative_path(self) -> str:
        """Относительный путь к audio-файлу для текущего провайдера."""
        return audio_relative_path_for_provider(self.settings.tts_provider)

    def render(self, package: dict[str, Any], run_dir: Path) -> tuple[Path, Path]:
        """
        Создаёт script.txt и audio/voiceover.mp3 (или .wav) в run_dir.

        Возвращает (script_path, audio_path).
        """
        if not self.settings.enable_audio:
            raise AudioRenderError("Озвучка отключена (ENABLE_AUDIO=false).")

        script_path = run_dir / SCRIPT_FILENAME
        audio_dir = run_dir / "audio"
        audio_dir.mkdir(parents=True, exist_ok=True)
        audio_path = audio_dir / Path(self.audio_relative_path()).name

        narration = self.build_narration_text(package)
        if not narration.strip():
            raise AudioRenderError("Текст озвучки пустой.")

        script_path.write_text(narration, encoding="utf-8")
        self.synthesize_text(narration, audio_path)

        if not audio_path.is_file() or audio_path.stat().st_size == 0:
            raise AudioRenderError("Не удалось создать файл озвучки.")

        return script_path, audio_path

    def synthesize_text(self, text: str, output_path: Path) -> None:
        """Синтезирует речь в файл согласно TTS_PROVIDER."""
        if self.provider == "edge_tts":
            self._synthesize_edge_tts(text, output_path)
        elif self.provider == "pyttsx3":
            self._synthesize_pyttsx3(text, output_path)
        else:
            raise AudioRenderError(
                f"Неизвестный TTS_PROVIDER: {self.settings.tts_provider!r}. "
                "Используйте edge_tts или pyttsx3."
            )

    def build_narration_text(self, package: dict[str, Any]) -> str:
        """Собирает русский текст озвучки: headline + body по сценам."""
        scenes = package.get("scenes")
        if not isinstance(scenes, list) or not scenes:
            raise AudioRenderError("content_package.json: отсутствуют scenes")

        blocks: list[str] = []
        for scene in scenes:
            if not isinstance(scene, dict):
                continue
            headline = self._clean_speech_text(str(scene.get("headline") or ""))
            body = self._clean_speech_text(str(scene.get("body") or ""))
            parts = [p for p in (headline, body) if p]
            if parts:
                blocks.append(". ".join(parts))

        return "\n\n".join(blocks)

    def _clean_speech_text(self, text: str) -> str:
        """Убирает URL и лишние пробелы; домены не читаем."""
        cleaned = _URL_PATTERN.sub("", text)
        cleaned = _DOMAIN_PATTERN.sub("", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned.rstrip(".,;:")

    def _resolve_edge_voice(self) -> str:
        """Возвращает голос edge-tts (по умолчанию ru-RU-DmitryNeural)."""
        voice = (self.settings.tts_voice or "").strip()
        return voice or DEFAULT_EDGE_TTS_VOICE

    def _synthesize_edge_tts(self, text: str, output_path: Path) -> None:
        """Озвучивает текст через edge-tts в MP3 (без API-ключей)."""
        try:
            import edge_tts
        except ImportError as exc:
            raise EdgeTtsNotInstalledError(
                "edge-tts не установлен. Выполните: pip install -r requirements.txt"
            ) from exc

        voice = self._resolve_edge_voice()
        output_path.parent.mkdir(parents=True, exist_ok=True)

        async def _run() -> None:
            communicate = edge_tts.Communicate(
                text,
                voice,
                rate=self.settings.edge_tts_rate,
                volume=self.settings.edge_tts_volume,
            )
            await communicate.save(str(output_path))

        try:
            asyncio.run(_run())
        except Exception as exc:
            raise AudioRenderError(
                f"Ошибка edge-tts (голос {voice}): {exc}. "
                "Проверьте интернет-соединение и имя голоса."
            ) from exc

    def _synthesize_pyttsx3(self, text: str, output_path: Path) -> None:
        """Озвучивает текст через pyttsx3 в WAV (офлайн fallback)."""
        try:
            import pyttsx3
        except ImportError as exc:
            raise Pyttsx3NotInstalledError(
                "pyttsx3 не установлен. Выполните: pip install -r requirements.txt"
            ) from exc

        try:
            engine = pyttsx3.init()
        except Exception as exc:
            raise AudioRenderError(
                "Не удалось инициализировать pyttsx3. Проверьте голосовые движки Windows."
            ) from exc

        engine.setProperty("rate", self.settings.pyttsx3_rate)
        engine.setProperty("volume", self.settings.pyttsx3_volume)
        self._configure_pyttsx3_voice(engine)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            engine.save_to_file(text, str(output_path))
            engine.runAndWait()
        except Exception as exc:
            raise AudioRenderError(f"Ошибка синтеза pyttsx3: {exc}") from exc
        finally:
            try:
                engine.stop()
            except Exception:
                pass

    def _configure_pyttsx3_voice(self, engine: Any) -> None:
        """Выбирает русский голос или системный по умолчанию для pyttsx3."""
        voices = engine.getProperty("voices") or []
        preferred = (self.settings.tts_voice or "").strip()

        if preferred and preferred != DEFAULT_EDGE_TTS_VOICE:
            for voice in voices:
                voice_id = getattr(voice, "id", "") or ""
                voice_name = getattr(voice, "name", "") or ""
                if preferred in (voice_id, voice_name):
                    engine.setProperty("voice", voice_id)
                    return

        lang = (self.settings.tts_language or "ru").lower()
        for voice in voices:
            voice_id = getattr(voice, "id", "") or ""
            voice_name = getattr(voice, "name", "") or ""
            languages = getattr(voice, "languages", None) or []
            lang_str = " ".join(
                (l.decode("utf-8", errors="ignore") if isinstance(l, bytes) else str(l))
                for l in languages
            ).lower()
            haystack = f"{voice_id} {voice_name} {lang_str}".lower()
            if lang in haystack or "russian" in haystack or "рус" in haystack:
                engine.setProperty("voice", voice_id)
                return

        if voices:
            default_id = getattr(voices[0], "id", None)
            if default_id:
                engine.setProperty("voice", default_id)
            self.voice_warning = (
                "Русский голос pyttsx3 не найден — используется системный голос. "
                "Для лучшего качества используйте TTS_PROVIDER=edge_tts."
            )


def update_package_audio_metadata(
    package_path: Path,
    *,
    has_audio: bool,
    audio_provider: str,
    audio_file: str | None,
) -> None:
    """Дополняет video_format в content_package.json полями озвучки."""
    data = json.loads(package_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise AudioRenderError("content_package.json: ожидается JSON-объект")

    video_format = data.get("video_format")
    if not isinstance(video_format, dict):
        video_format = {}
        data["video_format"] = video_format

    video_format["has_audio"] = has_audio
    video_format["audio_provider"] = audio_provider
    video_format["audio_file"] = audio_file

    package_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
