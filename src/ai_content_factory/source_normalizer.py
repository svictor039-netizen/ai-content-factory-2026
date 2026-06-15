"""Нормализация и дедупликация источников из ответа Tavily."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

MAX_CONTENT_LENGTH = 1200


def _extract_source_name(url: str) -> str:
    """Имя источника — домен URL без префикса www."""
    netloc = urlparse(url).netloc
    return netloc.removeprefix("www.") if netloc else ""


def _normalize_url(url: str) -> str:
    """Ключ для дедупликации: URL без завершающего слэша, в нижнем регистре."""
    return url.strip().rstrip("/").lower()


def _truncate_content(text: str) -> str:
    """Обрезает content до MAX_CONTENT_LENGTH символов."""
    text = text.strip()
    if len(text) <= MAX_CONTENT_LENGTH:
        return text
    return text[:MAX_CONTENT_LENGTH].rstrip() + "…"


def normalize_sources(
    raw_results: list[dict[str, Any]],
    limit: int = 5,
) -> list[dict[str, Any]]:
    """
    Приводит сырые результаты Tavily к единому формату.

    Удаляет записи без title/url, дубли по url, сортирует по score,
    возвращает не более limit источников.
    """
    normalized: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    for item in raw_results:
        title = str(item.get("title") or "").strip()
        url = str(item.get("url") or "").strip()

        if not title or not url:
            continue

        url_key = _normalize_url(url)
        if url_key in seen_urls:
            continue
        seen_urls.add(url_key)

        content = _truncate_content(str(item.get("content") or ""))
        score_raw = item.get("score")
        score = float(score_raw) if score_raw is not None else 0.0

        published = item.get("published_date")
        published_date = str(published).strip() if published else None

        normalized.append(
            {
                "title": title,
                "url": url,
                "content": content,
                "score": score,
                "source_name": _extract_source_name(url),
                "published_date": published_date,
            }
        )

    # Сортировка по релевантности (score), если хотя бы у одного источника score > 0
    if any(src["score"] for src in normalized):
        normalized.sort(key=lambda s: s["score"], reverse=True)

    return normalized[:limit]
