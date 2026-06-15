"""Клиент Tavily API для поиска свежих новостей по теме."""

from __future__ import annotations

from typing import Any

from tavily import TavilyClient as TavilyApiClient

from .settings import Settings, get_settings


class TavilyConfigError(ValueError):
    """Ошибка конфигурации Tavily (например, отсутствует API-ключ)."""


class TavilyClient:
    """Обёртка над Tavily Search API для поиска новостей по теме."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._client: TavilyApiClient | None = None

    def _ensure_client(self) -> TavilyApiClient:
        """Создаёт SDK-клиент после проверки наличия ключа (ключ не логируется)."""
        api_key = (self.settings.tavily_api_key or "").strip()
        if not api_key or api_key == "your_tavily_api_key_here":
            raise TavilyConfigError(
                "TAVILY_API_KEY не указан. Скопируйте .env.example в .env "
                "и добавьте ваш ключ Tavily API."
            )
        if self._client is None:
            self._client = TavilyApiClient(api_key=api_key)
        return self._client

    def search_news(
        self,
        topic: str,
        *,
        time_range: str | None = None,
        max_results: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Ищет свежие новости по теме через Tavily API.

        Параметры Tavily: topic=news, search_depth=basic, без answer/raw_content/images.
        Возвращает сырой список результатов из response["results"].
        """
        query = topic.strip()
        if not query:
            raise ValueError("Тема поиска не может быть пустой.")

        resolved_time_range = time_range or self.settings.default_time_range
        resolved_max_results = max_results or self.settings.default_max_results

        client = self._ensure_client()
        response = client.search(
            query=query,
            topic="news",
            search_depth="basic",
            time_range=resolved_time_range,
            max_results=resolved_max_results,
            include_answer=False,
            include_raw_content=False,
            include_images=False,
        )

        results = response.get("results")
        if not isinstance(results, list):
            return []
        return results
