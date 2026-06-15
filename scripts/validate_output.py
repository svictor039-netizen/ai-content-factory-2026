#!/usr/bin/env python3
"""
Проверка артефактов запуска pipeline в указанной папке.

Этап 5: полная проверка MVP включая video.mp4.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

MIN_SOURCES = 3
MIN_SCENES = 6
MIN_VIDEO_BYTES = 10 * 1024  # 10 KB
EXPECTED_MODEL = "kimi-k2.6:cloud"

PACKAGE_STRING_FIELDS = (
    "video_title",
    "hook",
    "script_summary",
    "telegram_post",
    "youtube_description",
    "cta",
)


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


def _validate_report_and_frames(run_dir: Path, package: dict | None) -> list[str]:
    """Проверяет report.md и PNG-кадры в frames/."""
    issues: list[str] = []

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


def _validate_video(run_dir: Path) -> list[str]:
    """Проверяет итоговый video.mp4."""
    issues: list[str] = []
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

    return issues


def validate_run_dir(run_dir: Path) -> list[str]:
    """Полная проверка папки запуска."""
    issues: list[str] = []

    if not run_dir.is_dir():
        issues.append(f"Папка не найдена: {run_dir}")
        return issues

    issues.extend(_validate_sources(run_dir))

    package_issues, package = _validate_content_package(run_dir)
    issues.extend(package_issues)
    issues.extend(_validate_report_and_frames(run_dir, package))
    issues.extend(_validate_video(run_dir))
    return issues


def main() -> int:
    args = parse_args()
    run_dir = args.run_dir.resolve()

    issues = validate_run_dir(run_dir)
    if issues:
        for issue in issues:
            print(f"Ошибка: {issue}", file=sys.stderr)
        return 1

    print("OK: full MVP video validation passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
