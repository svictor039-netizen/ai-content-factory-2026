#!/usr/bin/env python3
"""
Проверка артефактов запуска pipeline в указанной папке.

Stage V4: полная проверка MVP включая 1080x1920, video.mp4, озвучку и аватар.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from ai_content_factory.audio_renderer import normalize_tts_provider  # noqa: E402
from ai_content_factory.settings import get_settings, resolve_avatar_file  # noqa: E402

MIN_SOURCES = 3
MIN_SCENES = 6
MIN_VIDEO_BYTES = 10 * 1024  # 10 KB
MIN_AUDIO_BYTES = 1024  # 1 KB
EXPECTED_MODEL = "kimi-k2.6:cloud"
EXPECTED_ASPECT_RATIO = "9:16"
EXPECTED_FORMAT = "mp4"

PACKAGE_STRING_FIELDS = (
    "video_title",
    "hook",
    "script_summary",
    "telegram_post",
    "youtube_description",
    "cta",
)


def _expected_resolution() -> tuple[int, int, str]:
    """Ожидаемое разрешение из настроек (по умолчанию 1080x1920)."""
    settings = get_settings()
    w, h = settings.default_video_width, settings.default_video_height
    return w, h, f"{w}x{h}"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Проверка output-папки запуска AI Content Factory 2026"
    )
    parser.add_argument(
        "run_dir",
        type=Path,
        help="Путь к папке запуска, например: output\\latest_run",
    )
    return parser.parse_args()


def _load_sources(sources_path: Path) -> list[dict]:
    """Читает sources.json и возвращает список источников."""
    data = json.loads(sources_path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and isinstance(data.get("sources"), list):
        return data["sources"]
    raise ValueError("sources.json: ожидается массив или объект с полем 'sources'")


def _validate_sources(run_dir: Path) -> list[str]:
    """Проверяет sources.json."""
    issues: list[str] = []
    sources_path = run_dir / "sources.json"

    if not sources_path.is_file():
        issues.append(f"Файл не найден: {sources_path}")
        return issues

    try:
        sources = _load_sources(sources_path)
    except json.JSONDecodeError as exc:
        issues.append(f"sources.json: некорректный JSON ({exc})")
        return issues
    except ValueError as exc:
        issues.append(str(exc))
        return issues

    if len(sources) < MIN_SOURCES:
        issues.append(
            f"Источников меньше {MIN_SOURCES} (найдено: {len(sources)})"
        )

    for index, source in enumerate(sources, start=1):
        if not isinstance(source, dict):
            issues.append(f"Источник #{index}: ожидается объект")
            continue
        if not str(source.get("title") or "").strip():
            issues.append(f"Источник #{index}: отсутствует title")
        if not str(source.get("url") or "").strip():
            issues.append(f"Источник #{index}: отсутствует url")

    return issues


def _validate_content_package(run_dir: Path) -> tuple[list[str], dict | None]:
    """Проверяет content_package.json. Возвращает (ошибки, package)."""
    issues: list[str] = []
    package_path = run_dir / "content_package.json"
    package: dict | None = None
    exp_w, exp_h, exp_res = _expected_resolution()

    if not package_path.is_file():
        issues.append(f"Файл не найден: {package_path}")
        return issues, None

    try:
        package = json.loads(package_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        issues.append(f"content_package.json: некорректный JSON ({exc})")
        return issues, None

    if not isinstance(package, dict):
        issues.append("content_package.json: ожидается JSON-объект")
        return issues, None

    metadata = package.get("metadata")
    if not isinstance(metadata, dict):
        issues.append("content_package.json: отсутствует объект metadata")
    else:
        model_name = str(metadata.get("model") or "").strip()
        if model_name != EXPECTED_MODEL:
            issues.append(
                f"content_package.json: metadata.model должен быть '{EXPECTED_MODEL}', "
                f"получено: '{model_name or '(пусто)'}'"
            )

    video_format = package.get("video_format")
    if not isinstance(video_format, dict):
        issues.append("content_package.json: отсутствует объект video_format")
    else:
        resolution = str(video_format.get("resolution") or "").strip()
        if resolution != exp_res:
            issues.append(
                f"content_package.json: video_format.resolution должен быть '{exp_res}', "
                f"получено: '{resolution or '(пусто)'}'"
            )
        aspect = str(video_format.get("aspect_ratio") or "").strip()
        if aspect != EXPECTED_ASPECT_RATIO:
            issues.append(
                f"content_package.json: video_format.aspect_ratio должен быть "
                f"'{EXPECTED_ASPECT_RATIO}', получено: '{aspect or '(пусто)'}'"
            )
        fmt = str(video_format.get("format") or "").strip()
        if fmt != EXPECTED_FORMAT:
            issues.append(
                f"content_package.json: video_format.format должен быть '{EXPECTED_FORMAT}', "
                f"получено: '{fmt or '(пусто)'}'"
            )

        settings = get_settings()
        if settings.enable_audio:
            has_audio = video_format.get("has_audio")
            if has_audio is not True:
                issues.append(
                    "content_package.json: video_format.has_audio должен быть true "
                    f"(получено: {has_audio!r})"
                )
            provider = str(video_format.get("audio_provider") or "").strip()
            if normalize_tts_provider(provider) != normalize_tts_provider(
                settings.tts_provider
            ):
                issues.append(
                    f"content_package.json: video_format.audio_provider должен быть "
                    f"'{settings.tts_provider}', получено: '{provider or '(пусто)'}'"
                )
            audio_file = str(video_format.get("audio_file") or "").strip()
            if not audio_file:
                issues.append(
                    "content_package.json: video_format.audio_file не задан при ENABLE_AUDIO=true"
                )

    for field in PACKAGE_STRING_FIELDS:
        if not str(package.get(field) or "").strip():
            issues.append(f"content_package.json: отсутствует или пустое поле '{field}'")

    scenes = package.get("scenes")
    if not isinstance(scenes, list):
        issues.append("content_package.json: поле 'scenes' должно быть массивом")
        return issues, package

    if len(scenes) < MIN_SCENES:
        issues.append(
            f"content_package.json: сцен меньше {MIN_SCENES} (найдено: {len(scenes)})"
        )

    for index, scene in enumerate(scenes, start=1):
        if not isinstance(scene, dict):
            issues.append(f"Сцена #{index}: ожидается объект")
            continue
        if not str(scene.get("headline") or "").strip():
            issues.append(f"Сцена #{index}: отсутствует headline")
        if not str(scene.get("body") or "").strip():
            issues.append(f"Сцена #{index}: отсутствует body")

    tags = package.get("tags")
    if not isinstance(tags, list) or not tags:
        issues.append("content_package.json: отсутствует или пустое поле 'tags'")

    hashtags = package.get("hashtags")
    if not isinstance(hashtags, list) or not hashtags:
        issues.append("content_package.json: отсутствует или пустое поле 'hashtags'")

    return issues, package if isinstance(package, dict) else None


def _validate_png_dimensions(png_path: Path, exp_w: int, exp_h: int) -> str | None:
    """Проверяет размер PNG через Pillow."""
    try:
        from PIL import Image

        with Image.open(png_path) as img:
            w, h = img.size
        if (w, h) != (exp_w, exp_h):
            return (
                f"{png_path.name}: размер {w}x{h}, ожидается {exp_w}x{exp_h}"
            )
    except Exception as exc:
        return f"{png_path.name}: не удалось прочитать размер ({exc})"
    return None


def _validate_report_and_frames(run_dir: Path, package: dict | None) -> list[str]:
    """Проверяет report.md и PNG-кадры в frames/."""
    issues: list[str] = []
    exp_w, exp_h, _ = _expected_resolution()

    report_path = run_dir / "report.md"
    if not report_path.is_file():
        issues.append(f"Файл не найден: {report_path}")
    elif report_path.stat().st_size == 0:
        issues.append("report.md пустой")

    frames_dir = run_dir / "frames"
    if not frames_dir.is_dir():
        issues.append(f"Папка не найдена: {frames_dir}")
        return issues

    png_files = sorted(frames_dir.glob("scene_*.png"))
    if len(png_files) < MIN_SCENES:
        issues.append(
            f"PNG-кадров меньше {MIN_SCENES} (найдено: {len(png_files)})"
        )

    for png_path in png_files:
        if png_path.stat().st_size == 0:
            issues.append(f"PNG-файл пустой: {png_path.name}")
            continue
        dim_issue = _validate_png_dimensions(png_path, exp_w, exp_h)
        if dim_issue:
            issues.append(dim_issue)

    if package is not None:
        scenes = package.get("scenes")
        if isinstance(scenes, list):
            expected = len(scenes)
            actual = len(png_files)
            if actual != expected:
                issues.append(
                    f"Количество PNG ({actual}) не совпадает с числом scenes ({expected})"
                )

    return issues


def _get_video_size(video_path: Path) -> tuple[int, int] | None:
    """Определяет разрешение mp4 через MoviePy (без новых зависимостей)."""
    try:
        try:
            from moviepy.editor import VideoFileClip
        except ImportError:
            from moviepy import VideoFileClip

        clip = VideoFileClip(str(video_path))
        try:
            size = clip.size
            return int(size[0]), int(size[1])
        finally:
            clip.close()
    except Exception:
        return None


def _video_has_audio_track(video_path: Path) -> bool | None:
    """Проверяет наличие аудиодорожки в mp4 через MoviePy."""
    try:
        try:
            from moviepy.editor import VideoFileClip
        except ImportError:
            from moviepy import VideoFileClip

        clip = VideoFileClip(str(video_path))
        try:
            return clip.audio is not None
        finally:
            clip.close()
    except Exception:
        return None


def _find_audio_file(run_dir: Path, package: dict | None) -> Path | None:
    """Ищет voiceover.wav или voiceover.mp3 в audio/."""
    candidates: list[Path] = []
    if package is not None:
        vf = package.get("video_format")
        if isinstance(vf, dict):
            rel = str(vf.get("audio_file") or "").strip()
            if rel:
                candidates.append(run_dir / Path(rel))
    candidates.extend(
        [
            run_dir / "audio" / "voiceover.wav",
            run_dir / "audio" / "voiceover.mp3",
        ]
    )
    for path in candidates:
        if path.is_file():
            return path
    return None


def _validate_audio(run_dir: Path, package: dict | None) -> tuple[list[str], list[str]]:
    """Проверяет script.txt, audio file и аудиодорожку в video.mp4."""
    issues: list[str] = []
    warnings: list[str] = []
    settings = get_settings()

    if not settings.enable_audio:
        return issues, warnings

    script_path = run_dir / "script.txt"
    if not script_path.is_file():
        issues.append(f"Файл не найден: {script_path}")
    elif script_path.stat().st_size == 0:
        issues.append("script.txt пустой")

    audio_path = _find_audio_file(run_dir, package)
    if audio_path is None:
        issues.append(
            "Аудиофайл не найден: ожидается audio/voiceover.wav или audio/voiceover.mp3"
        )
    else:
        audio_size = audio_path.stat().st_size
        if audio_size <= MIN_AUDIO_BYTES:
            issues.append(
                f"{audio_path.name}: слишком мал ({audio_size} байт, "
                f"ожидается больше {MIN_AUDIO_BYTES})"
            )

    video_path = run_dir / "video.mp4"
    if video_path.is_file():
        has_audio = _video_has_audio_track(video_path)
        if has_audio is False:
            issues.append("video.mp4: аудиодорожка не обнаружена (ENABLE_AUDIO=true)")
        elif has_audio is None:
            warnings.append(
                "video.mp4: не удалось проверить аудиодорожку через MoviePy "
                "(проверен только аудиофайл на диске)"
            )

    return issues, warnings


def _validate_video(run_dir: Path) -> list[str]:
    """Проверяет итоговый video.mp4."""
    issues: list[str] = []
    exp_w, exp_h, exp_res = _expected_resolution()
    video_path = run_dir / "video.mp4"

    if not video_path.is_file():
        issues.append(f"Файл не найден: {video_path}")
        return issues

    size = video_path.stat().st_size
    if size == 0:
        issues.append("video.mp4 пустой")
    elif size <= MIN_VIDEO_BYTES:
        issues.append(
            f"video.mp4 слишком мал ({size} байт, ожидается больше {MIN_VIDEO_BYTES})"
        )

    video_size = _get_video_size(video_path)
    if video_size is None:
        issues.append(
            f"video.mp4: не удалось определить разрешение через MoviePy "
            f"(ожидается {exp_res})"
        )
    elif video_size != (exp_w, exp_h):
        issues.append(
            f"video.mp4: разрешение {video_size[0]}x{video_size[1]}, "
            f"ожидается {exp_res}"
        )

    return issues


def _validate_avatar(run_dir: Path, package: dict | None) -> tuple[list[str], list[str]]:
    """Проверяет метаданные аватара и наличие файла."""
    issues: list[str] = []
    warnings: list[str] = []
    settings = get_settings()

    if not settings.enable_avatar:
        return issues, warnings

    avatar_file = resolve_avatar_file(settings)
    vf = package.get("video_format") if isinstance(package, dict) else {}
    if not isinstance(vf, dict):
        vf = {}

    has_avatar_meta = vf.get("has_avatar") is True

    if avatar_file is None:
        warnings.append(
            f"ENABLE_AVATAR=true, но файл аватара не найден: {settings.avatar_path}. "
            "has_avatar=false допустимо."
        )
        if has_avatar_meta:
            issues.append(
                "content_package.json: video_format.has_avatar=true, "
                "но файл аватара отсутствует"
            )
        return issues, warnings

    if not has_avatar_meta:
        issues.append(
            "content_package.json: video_format.has_avatar должен быть true "
            f"(файл найден: {settings.avatar_path})"
        )

    avatar_path_meta = str(vf.get("avatar_path") or "").strip()
    if avatar_path_meta != settings.avatar_path:
        issues.append(
            f"content_package.json: video_format.avatar_path должен быть "
            f"'{settings.avatar_path}', получено: '{avatar_path_meta or '(пусто)'}'"
        )

    return issues, warnings


def validate_run_dir(run_dir: Path) -> tuple[list[str], list[str]]:
    """Полная проверка папки запуска. Возвращает (ошибки, предупреждения)."""
    issues: list[str] = []
    warnings: list[str] = []

    if not run_dir.is_dir():
        issues.append(f"Папка не найдена: {run_dir}")
        return issues, warnings

    issues.extend(_validate_sources(run_dir))

    package_issues, package = _validate_content_package(run_dir)
    issues.extend(package_issues)
    issues.extend(_validate_report_and_frames(run_dir, package))
    issues.extend(_validate_video(run_dir))

    audio_issues, audio_warnings = _validate_audio(run_dir, package)
    issues.extend(audio_issues)
    warnings.extend(audio_warnings)

    avatar_issues, avatar_warnings = _validate_avatar(run_dir, package)
    issues.extend(avatar_issues)
    warnings.extend(avatar_warnings)

    return issues, warnings


def main() -> int:
    args = parse_args()
    run_dir = args.run_dir.resolve()

    issues, warnings = validate_run_dir(run_dir)
    for warning in warnings:
        print(f"Предупреждение: {warning}", file=sys.stderr)

    if issues:
        for issue in issues:
            print(f"Ошибка: {issue}", file=sys.stderr)
        return 1

    exp_w, exp_h, exp_res = _expected_resolution()
    settings = get_settings()
    audio_note = ", audio" if settings.enable_audio else ""
    avatar_note = ""
    if settings.enable_avatar and resolve_avatar_file(settings) is not None:
        avatar_note = ", avatar"
    elif settings.enable_avatar:
        avatar_note = " (avatar warning)"
    print(f"OK: full MVP video validation passed ({exp_res}, 9:16{audio_note}{avatar_note})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
