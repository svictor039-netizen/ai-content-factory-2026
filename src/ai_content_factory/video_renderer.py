"""Сборка вертикального mp4 из PNG-кадров через MoviePy."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, TypeVar

DEFAULT_DURATION_SECONDS = 6
DEFAULT_WIDTH = 1080
DEFAULT_HEIGHT = 1920

TClip = TypeVar("TClip")


class MoviePyNotInstalledError(ImportError):
    """MoviePy не установлен в окружении."""


class VideoRenderError(RuntimeError):
    """Ошибка сборки mp4 из кадров."""


def _import_moviepy() -> tuple[Any, Any]:
    """
    Совместимый импорт MoviePy для разных версий.

    Сначала moviepy.editor, затем moviepy.
    """
    try:
        from moviepy.editor import ImageClip, concatenate_videoclips

        return ImageClip, concatenate_videoclips
    except ImportError:
        try:
            from moviepy import ImageClip, concatenate_videoclips

            return ImageClip, concatenate_videoclips
        except ImportError as exc:
            raise MoviePyNotInstalledError(
                "MoviePy не установлен. Выполните: pip install -r requirements.txt"
            ) from exc


def _import_audio_clip() -> Any:
    """Импорт AudioFileClip для разных версий MoviePy."""
    try:
        from moviepy.editor import AudioFileClip

        return AudioFileClip
    except ImportError:
        from moviepy import AudioFileClip

        return AudioFileClip


def _set_clip_duration(clip: TClip, duration: float) -> TClip:
    """set_duration (старые версии) или with_duration (новые версии MoviePy)."""
    if hasattr(clip, "with_duration"):
        return clip.with_duration(duration)  # type: ignore[union-attr]
    if hasattr(clip, "set_duration"):
        return clip.set_duration(duration)  # type: ignore[union-attr]
    raise VideoRenderError("Не удалось задать длительность клипа MoviePy.")


def _set_clip_audio(video: Any, audio: Any) -> Any:
    """set_audio (старые версии) или with_audio (новые версии MoviePy)."""
    if hasattr(video, "with_audio"):
        return video.with_audio(audio)
    if hasattr(video, "set_audio"):
        return video.set_audio(audio)
    raise VideoRenderError("Не удалось прикрепить аудиодорожку к видео.")


def _trim_audio(audio: Any, duration: float) -> Any:
    """Обрезает аудио до длительности видео."""
    if hasattr(audio, "subclipped"):
        return audio.subclipped(0, duration)
    if hasattr(audio, "subclip"):
        return audio.subclip(0, duration)
    return _set_clip_duration(audio, duration)


def _close_clip(clip: Any) -> None:
    """Освобождает ресурсы клипа, если метод доступен."""
    close = getattr(clip, "close", None)
    if callable(close):
        close()


class VideoRenderer:
    """Собирает вертикальный mp4; при наличии аудио — с озвучкой, без музыки."""

    def __init__(
        self,
        fps: int = 24,
        width: int = DEFAULT_WIDTH,
        height: int = DEFAULT_HEIGHT,
    ) -> None:
        self.fps = fps
        self.width = width
        self.height = height

    def render_from_run_dir(self, run_dir: Path, audio_path: Path | None = None) -> Path:
        """
        Читает content_package.json и frames/ в папке запуска,
        сохраняет video.mp4 в run_dir.
        """
        package_path = run_dir / "content_package.json"
        frames_dir = run_dir / "frames"
        output_path = run_dir / "video.mp4"

        if not package_path.is_file():
            raise VideoRenderError(f"Файл не найден: {package_path}")

        package = json.loads(package_path.read_text(encoding="utf-8"))
        if not isinstance(package, dict):
            raise VideoRenderError("content_package.json: ожидается JSON-объект")

        silent_path = run_dir / "video_silent.mp4" if audio_path else None
        return self.render(
            package,
            frames_dir,
            output_path,
            audio_path=audio_path,
            silent_intermediate_path=silent_path,
        )

    def render(
        self,
        package: dict[str, Any],
        frames_dir: Path,
        output_path: Path,
        audio_path: Path | None = None,
        silent_intermediate_path: Path | None = None,
    ) -> Path:
        """Склеивает PNG-кадры в mp4; при audio_path — добавляет озвучку."""
        if not frames_dir.is_dir():
            raise VideoRenderError(
                "Папка frames не найдена. Сначала выполните Этап 4."
            )

        scenes = package.get("scenes")
        if not isinstance(scenes, list) or not scenes:
            raise VideoRenderError("content_package.json: отсутствуют scenes")

        frame_paths = sorted(frames_dir.glob("scene_*.png"))
        if len(frame_paths) < 1:
            raise VideoRenderError("PNG-кадры не найдены.")

        if len(frame_paths) != len(scenes):
            raise VideoRenderError(
                "Количество PNG-кадров не совпадает с количеством сцен."
            )

        use_audio = audio_path is not None and audio_path.is_file()
        silent_target = silent_intermediate_path if use_audio else output_path

        self._render_silent_video(frame_paths, scenes, silent_target)

        if use_audio:
            self._mux_audio(silent_target, audio_path, output_path)

        if not output_path.is_file() or output_path.stat().st_size == 0:
            raise VideoRenderError(
                "Не удалось собрать mp4. Проверьте установку MoviePy/ffmpeg."
            )

        return output_path

    def _render_silent_video(
        self,
        frame_paths: list[Path],
        scenes: list[Any],
        output_path: Path,
    ) -> None:
        """Собирает беззвучный mp4 из PNG-кадров."""
        try:
            ImageClip, concatenate_videoclips = _import_moviepy()
        except MoviePyNotInstalledError:
            raise

        clips: list[Any] = []
        video: Any = None
        try:
            for scene, frame_path in zip(scenes, frame_paths, strict=True):
                duration = self._scene_duration(scene)
                clip = ImageClip(str(frame_path))
                clip = _set_clip_duration(clip, duration)
                clips.append(clip)

            video = concatenate_videoclips(clips, method="compose")
            output_path.parent.mkdir(parents=True, exist_ok=True)

            write_kwargs: dict[str, Any] = {
                "fps": self.fps,
                "codec": "libx264",
                "audio": False,
            }
            try:
                video.write_videofile(str(output_path), **write_kwargs)
            except TypeError:
                write_kwargs.pop("audio", None)
                video.write_videofile(str(output_path), **write_kwargs)
        except MoviePyNotInstalledError:
            raise
        except VideoRenderError:
            raise
        except Exception as exc:
            raise VideoRenderError(
                "Не удалось собрать mp4. Проверьте установку MoviePy/ffmpeg."
            ) from exc
        finally:
            if video is not None:
                _close_clip(video)
            for clip in clips:
                _close_clip(clip)

    def _mux_audio(
        self,
        silent_video_path: Path,
        audio_path: Path,
        output_path: Path,
    ) -> None:
        """Прикрепляет озвучку к беззвучному mp4 (обрезает аудио, если длиннее видео)."""
        try:
            try:
                from moviepy.editor import VideoFileClip
            except ImportError:
                from moviepy import VideoFileClip

            AudioFileClip = _import_audio_clip()
        except ImportError as exc:
            raise MoviePyNotInstalledError(
                "MoviePy не установлен. Выполните: pip install -r requirements.txt"
            ) from exc

        video_clip: Any = None
        audio_clip: Any = None
        final_clip: Any = None
        try:
            video_clip = VideoFileClip(str(silent_video_path))
            audio_clip = AudioFileClip(str(audio_path))

            video_duration = float(video_clip.duration or 0)
            audio_duration = float(audio_clip.duration or 0)

            if video_duration > 0 and audio_duration > video_duration:
                audio_clip = _trim_audio(audio_clip, video_duration)

            final_clip = _set_clip_audio(video_clip, audio_clip)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            write_kwargs: dict[str, Any] = {
                "fps": self.fps,
                "codec": "libx264",
                "audio_codec": "aac",
            }
            try:
                final_clip.write_videofile(str(output_path), **write_kwargs)
            except TypeError:
                write_kwargs.pop("audio_codec", None)
                final_clip.write_videofile(str(output_path), **write_kwargs)
        except MoviePyNotInstalledError:
            raise
        except Exception as exc:
            raise VideoRenderError(
                "Не удалось добавить аудио к видео. Проверьте MoviePy/ffmpeg."
            ) from exc
        finally:
            for clip in (final_clip, audio_clip, video_clip):
                if clip is not None:
                    _close_clip(clip)

    def _scene_duration(self, scene: dict[str, Any]) -> float:
        """Берёт duration_seconds из сцены или 6 секунд по умолчанию."""
        if not isinstance(scene, dict):
            return float(DEFAULT_DURATION_SECONDS)

        raw = scene.get("duration_seconds")
        if raw is None:
            return float(DEFAULT_DURATION_SECONDS)

        try:
            duration = float(raw)
        except (TypeError, ValueError):
            return float(DEFAULT_DURATION_SECONDS)

        if duration <= 0:
            return float(DEFAULT_DURATION_SECONDS)
        return duration
