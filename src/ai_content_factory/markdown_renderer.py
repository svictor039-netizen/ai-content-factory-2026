"""Рендеринг content_package.json в человекочитаемый Markdown-отчёт."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


class MarkdownRenderer:
    """Формирует report.md из content_package.json."""

    def render(self, package: dict[str, Any], output_path: Path) -> Path:
        """Собирает Markdown и сохраняет в output_path."""
        content = self.build_markdown(package)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(content, encoding="utf-8")
        return output_path

    def render_from_file(
        self,
        package_path: Path,
        output_path: Path | None = None,
    ) -> Path:
        """Читает JSON-пакет и создаёт report.md рядом или по указанному пути."""
        package = json.loads(package_path.read_text(encoding="utf-8"))
        if not isinstance(package, dict):
            raise ValueError("content_package.json: ожидается JSON-объект")

        target = output_path or (package_path.parent / "report.md")
        return self.render(package, target)

    def build_markdown(self, package: dict[str, Any]) -> str:
        """Строит текст report.md без записи на диск."""
        run_dir = "output\\latest_run"
        lines: list[str] = [
            "# AI Content Factory 2026",
            "",
            "## Тема",
            "",
            str(package.get("topic") or "").strip(),
            "",
            "## Заголовок видео",
            "",
            str(package.get("video_title") or "").strip(),
            "",
            "## Главный смысл ролика",
            "",
            str(package.get("main_angle") or "").strip(),
            "",
            "## Хук",
            "",
            str(package.get("hook") or "").strip(),
            "",
            "## Краткий сценарий",
            "",
            str(package.get("script_summary") or "").strip(),
            "",
            "## Сцены видео",
            "",
        ]

        scenes = package.get("scenes") or []
        if not isinstance(scenes, list):
            scenes = []

        for scene in scenes:
            if not isinstance(scene, dict):
                continue
            scene_num = scene.get("scene", "?")
            duration = scene.get("duration_seconds", "?")
            headline = str(scene.get("headline") or "").strip()
            body = str(scene.get("body") or "").strip()
            source_url = str(scene.get("source_url") or "").strip()

            lines.extend(
                [
                    f"### Сцена {scene_num}",
                    "",
                    f"- **Номер сцены:** {scene_num}",
                    f"- **duration_seconds:** {duration}",
                    f"- **headline:** {headline}",
                    f"- **body:** {body}",
                    f"- **source_url:** {source_url}",
                    "",
                ]
            )

        lines.extend(
            [
                "## Telegram-пост",
                "",
                str(package.get("telegram_post") or "").strip(),
                "",
                "## Описание для YouTube",
                "",
                str(package.get("youtube_description") or "").strip(),
                "",
                "## Теги",
                "",
                self._format_list(package.get("tags")),
                "",
                "## Хештеги",
                "",
                self._format_list(package.get("hashtags")),
                "",
                "## Источники",
                "",
            ]
        )

        sources = package.get("sources") or []
        if not isinstance(sources, list):
            sources = []

        for index, source in enumerate(sources, start=1):
            if not isinstance(source, dict):
                continue
            title = str(source.get("title") or "").strip()
            url = str(source.get("url") or "").strip()
            source_name = str(source.get("source_name") or "").strip()
            score = source.get("score")

            lines.append(f"### Источник {index}")
            lines.append("")
            lines.append(f"- **title:** {title}")
            lines.append(f"- **url:** {url}")
            lines.append(f"- **source_name:** {source_name}")
            if score is not None:
                lines.append(f"- **score:** {score}")
            lines.append("")

        disclaimer = str(package.get("disclaimer") or "").strip()
        lines.extend(
            [
                "## Дисклеймер",
                "",
                disclaimer,
                "",
                "## Где будет лежать mp4",
                "",
                f"{run_dir}\\video.mp4 — будет создан на следующем этапе.",
                "",
            ]
        )
        return "\n".join(lines)

    @staticmethod
    def _format_list(items: Any) -> str:
        """Форматирует tags/hashtags как маркированный список."""
        if not isinstance(items, list) or not items:
            return "- (нет данных)"
        return "\n".join(f"- {str(item).strip()}" for item in items if str(item).strip())
