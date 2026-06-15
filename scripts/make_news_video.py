#!/usr/bin/env python3
"""
Точка входа: Tavily → sources.json → Ollama → content_package.json → report.md → frames → video.mp4.

Этап 5: полный MVP pipeline до готового mp4 (без озвучки).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from ai_content_factory.frame_renderer import FrameRenderer  # noqa: E402
from ai_content_factory.markdown_renderer import MarkdownRenderer  # noqa: E402
from ai_content_factory.ollama_client import (  # noqa: E402
    OllamaConnectionError,
    OllamaError,
    OllamaModelError,
)
from ai_content_factory.package_builder import PackageBuilder  # noqa: E402
from ai_content_factory.script_generator import (  # noqa: E402
    ScriptGenerationError,
    ScriptGenerator,
)
from ai_content_factory.settings import get_settings  # noqa: E402
from ai_content_factory.source_normalizer import normalize_sources  # noqa: E402
from ai_content_factory.tavily_client import TavilyClient, TavilyConfigError  # noqa: E402
from ai_content_factory.video_renderer import (  # noqa: E402
    MoviePyNotInstalledError,
    VideoRenderError,
    VideoRenderer,
)

MIN_SOURCES = 3
INSUFFICIENT_SOURCES_MSG = (
    "Недостаточно свежих источников по теме. "
    "Попробуйте изменить тему или увеличить период поиска."
)


def parse_args() -> argparse.Namespace:
    settings = get_settings()
    parser = argparse.ArgumentParser(
        description="AI Content Factory 2026 — полный pipeline до video.mp4"
    )
    parser.add_argument(
        "--topic",
        required=True,
        help='Тема для поиска, например: "искусственный интеллект и рынок труда"',
    )
    parser.add_argument(
        "--time-range",
        default=settings.default_time_range,
        choices=["day", "week", "month", "year", "d", "w", "m", "y"],
        help="Период поиска (по умолчанию: week)",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=settings.default_max_results,
        help="Максимум результатов Tavily (по умолчанию: 8)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Папка для результатов (по умолчанию: output/latest_run)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    settings = get_settings()

    run_dir = args.output or (settings.output_dir / "latest_run")
    run_dir.mkdir(parents=True, exist_ok=True)

    # --- Этап 2: Tavily ---
    try:
        tavily = TavilyClient(settings)
        raw_results = tavily.search_news(
            args.topic,
            time_range=args.time_range,
            max_results=args.max_results,
        )
    except TavilyConfigError as exc:
        print(f"Ошибка конфигурации Tavily: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Ошибка поиска Tavily: {exc}", file=sys.stderr)
        return 1

    sources = normalize_sources(raw_results, limit=5)

    if len(sources) < MIN_SOURCES:
        print(INSUFFICIENT_SOURCES_MSG, file=sys.stderr)
        return 1

    sources_payload = {
        "topic": args.topic,
        "time_range": args.time_range,
        "max_results": args.max_results,
        "source_count": len(sources),
        "sources": sources,
    }

    sources_path = run_dir / "sources.json"
    sources_path.write_text(
        json.dumps(sources_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # --- Этап 3: Ollama / сценарий ---
    try:
        generator = ScriptGenerator()
        script_result = generator.generate_script(args.topic, sources)
    except OllamaConnectionError as exc:
        print(f"Ошибка Ollama: {exc}", file=sys.stderr)
        return 1
    except OllamaModelError as exc:
        print(f"Ошибка Ollama: {exc}", file=sys.stderr)
        return 1
    except OllamaError as exc:
        print(f"Ошибка Ollama: {exc}", file=sys.stderr)
        return 1
    except ScriptGenerationError as exc:
        print(f"Ошибка генерации сценария: {exc}", file=sys.stderr)
        return 1

    package_path = PackageBuilder(run_dir, settings).build(
        topic=args.topic,
        sources=sources,
        script_result=script_result,
    )

    package = json.loads(package_path.read_text(encoding="utf-8"))

    # --- Этап 4: report.md + PNG-кадры ---
    try:
        report_path = MarkdownRenderer().render(
            package,
            run_dir / "report.md",
        )
        frame_renderer = FrameRenderer(
            width=settings.default_video_width,
            height=settings.default_video_height,
        )
        frames_dir = run_dir / "frames"
        frame_paths = frame_renderer.render_frames(package, frames_dir)
        if frame_renderer.font_warning:
            print(f"Предупреждение: {frame_renderer.font_warning}", file=sys.stderr)
    except Exception as exc:
        print(f"Ошибка генерации отчёта или кадров: {exc}", file=sys.stderr)
        return 1

    # --- Этап 5: video.mp4 ---
    try:
        video_renderer = VideoRenderer(
            fps=24,
            width=settings.default_video_width,
            height=settings.default_video_height,
        )
        video_path = video_renderer.render(package, frames_dir, run_dir / "video.mp4")
    except MoviePyNotInstalledError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except VideoRenderError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(f"sources.json: {sources_path}")
    print(f"content_package.json: {package_path}")
    print(f"report.md: {report_path}")
    print(f"Создано кадров: {len(frame_paths)}")
    print(f"video.mp4: {video_path}")
    print("OK: video.mp4 generated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
