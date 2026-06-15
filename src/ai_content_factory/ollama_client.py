"""Клиент Ollama для генерации сценария через kimi-k2.6:cloud."""

from __future__ import annotations

from typing import Any

import requests

from .settings import Settings, get_settings

MODEL_UNAVAILABLE_MSG = (
    "Модель kimi-k2.6:cloud через Ollama недоступна. "
    "Проверьте, что Ollama запущен и модель доступна."
)


class OllamaError(RuntimeError):
    """Базовая ошибка при работе с Ollama."""


class OllamaConnectionError(OllamaError):
    """Ollama не запущен или недоступен по сети."""


class OllamaModelError(OllamaError):
    """Запрошенная модель не найдена в Ollama."""


class OllamaClient:
    """HTTP-клиент к локальному Ollama-compatible endpoint."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.base_url = self.settings.ollama_base_url.rstrip("/")
        self.model = self.settings.ollama_model

    def _request(
        self,
        method: str,
        path: str,
        *,
        json_payload: dict[str, Any] | None = None,
        timeout: float = 300.0,
    ) -> dict[str, Any]:
        """Выполняет HTTP-запрос к Ollama API с обработкой ошибок подключения."""
        url = f"{self.base_url}{path}"
        try:
            response = requests.request(
                method,
                url,
                json=json_payload,
                timeout=timeout,
            )
        except requests.ConnectionError as exc:
            raise OllamaConnectionError(
                f"Не удалось подключиться к Ollama по адресу {self.base_url}. "
                "Убедитесь, что Ollama запущен."
            ) from exc
        except requests.Timeout as exc:
            raise OllamaConnectionError(
                "Превышено время ожидания ответа от Ollama."
            ) from exc
        except requests.RequestException as exc:
            raise OllamaError(f"Ошибка запроса к Ollama: {exc}") from exc

        if response.status_code == 404:
            raise OllamaModelError(MODEL_UNAVAILABLE_MSG)

        if not response.ok:
            detail = response.text.strip()[:500]
            if response.status_code in (400, 422) and "model" in detail.lower():
                raise OllamaModelError(MODEL_UNAVAILABLE_MSG)
            raise OllamaError(
                f"Ollama вернул ошибку {response.status_code}: {detail or 'без описания'}"
            )

        try:
            return response.json()
        except ValueError as exc:
            raise OllamaError("Ollama вернул некорректный JSON.") from exc

    def _list_model_names(self) -> list[str]:
        """Возвращает список имён моделей, доступных в Ollama."""
        data = self._request("GET", "/api/tags", timeout=30.0)
        models = data.get("models") or []
        return [str(item.get("name", "")).strip() for item in models if item.get("name")]

    def _is_model_available(self) -> bool:
        """Проверяет, что нужная модель присутствует в списке Ollama."""
        names = self._list_model_names()
        target = self.model
        return any(
            name == target or name.startswith(f"{target}:")
            for name in names
        )

    def ensure_model_available(self) -> None:
        """Проверяет доступность модели до генерации (без fallback на шаблон)."""
        try:
            available = self._is_model_available()
        except OllamaConnectionError:
            raise
        except OllamaError as exc:
            raise OllamaModelError(MODEL_UNAVAILABLE_MSG) from exc

        if not available:
            raise OllamaModelError(MODEL_UNAVAILABLE_MSG)

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        options: dict[str, Any] | None = None,
    ) -> str:
        """
        Отправляет промпт в локальную модель Ollama и возвращает текст ответа.

        Использует /api/chat; внешние облачные API не вызываются напрямую.
        """
        self.ensure_model_available()

        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "format": "json",
        }
        if options:
            payload["options"] = options

        data = self._request("POST", "/api/chat", json_payload=payload)
        message = data.get("message") or {}
        content = str(message.get("content") or "").strip()

        if not content:
            raise OllamaError("Ollama вернул пустой ответ модели.")

        return content
