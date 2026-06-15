# SCREENSHOTS_CHECKLIST — финальная сдача MVP

Список скриншотов для сдачи домашнего задания **AI Content Factory 2026**.

## Структура и настройка проекта

| № | Что снять | Файл / подпись |
|---|-----------|----------------|
| 1 | Папка проекта **AI Content Factory 2026** открыта в Cursor | `01_cursor_project_root.png` |
| 2 | Структура файлов: `src/`, `scripts/`, `examples/`, `output/`, `00_docs/` | `02_file_structure.png` |
| 3 | **`.env.example`** — все переменные видны, **без реальных секретов** | `03_env_example.png` |
| 4 | **`requirements.txt`** — python-dotenv, tavily-python, moviepy, imageio-ffmpeg и др. | `04_requirements.png` |
| 5 | **`00_docs/HOMEWORK_REPORT.md`** — заполненный отчёт | `05_homework_report.png` |

## Запуск полного pipeline

| № | Что снять | Файл / подпись |
|---|-----------|----------------|
| 6 | Запуск **`make_news_video.py`** с темой в терминале | `06_make_news_video_run.png` |
| 7 | **`output\latest_run\sources.json`** (≥ 3 источника) | `07_sources_json.png` |
| 8 | **`output\latest_run\content_package.json`** (scenes, metadata.model) | `08_content_package_json.png` |
| 9 | **`output\latest_run\report.md`** | `09_report_md.png` |
| 10 | Папка **`output\latest_run\frames\`** с `scene_01.png` … | `10_frames_folder.png` |

## Готовое видео и проверка

| № | Что снять | Файл / подпись |
|---|-----------|----------------|
| 11 | **`output\latest_run\video.mp4`** в проводнике или дереве Cursor | `11_video_mp4_in_folder.png` |
| 12 | **`video.mp4`** открыт в видеоплеере (VLC / Media Player) | `12_video_playback.png` |
| 13 | Успешный вывод **`validate_output.py`**: `OK: full MVP video validation passed` | `13_validate_output_ok.png` |

## Рекомендации

- Разрешение: Full HD или окно редактора на весь экран — текст должен читаться.
- **Не** включать в кадр реальный `.env` с `TAVILY_API_KEY`.
- На скриншоте видеоплеера должны быть видны кадры с **русским текстом**.
- Скриншоты можно сохранить в `00_docs/screenshots/` (не обязательно коммитить).

## Проверка перед отправкой

- [ ] Все 13 пунктов отмечены (или минимум 6–13 для финальной сдачи MVP)
- [ ] На скриншотах нет секретов (API keys, токены)
- [ ] `video.mp4` воспроизводится и содержит все сцены
- [ ] `ollama list` показывает модель `kimi-k2.6:cloud`
