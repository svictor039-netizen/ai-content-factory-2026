"""Проверка артефактов запуска pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any


class OutputValidator:
    """Валидирует папку output/<run_id> после завершения pipeline."""

    def validate(self, run_dir: Path) -> dict[str, Any]:
        """
        Проверяет наличие обязательных файлов и базовую структуру JSON.

        Возвращает отчёт: {"ok": bool, "issues": [...], "files": [...]}.
        """
        raise NotImplementedError(
            "OutputValidator.validate будет реализован на Этапе 3"
        )
