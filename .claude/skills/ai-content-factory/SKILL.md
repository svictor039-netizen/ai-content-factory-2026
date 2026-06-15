---
name: ai-content-factory
description: >-
  Локальный MVP AI Content Factory 2026: генерация вертикального видео 1080x1920
  из темы (Tavily, Ollama, edge-tts, аватар). Запуск, валидация, документация и
  подготовка к сдаче ДЗ. Использовать при работе с этим репозиторием.
---

# AI Content Factory 2026 Skill

## Назначение проекта

**AI Content Factory 2026** — локальный Python MVP, который по заданной теме создаёт полный вертикальный новостной ролик:

* ищет источники через **Tavily**;
* формирует сценарий и content package через **Ollama** / **kimi-k2.6:cloud**;
* создаёт JSON и Markdown-отчёты;
* рендерит PNG-кадры **1080×1920** с русскими титрами;
* собирает **MP4**-видео (9:16);
* добавляет мужскую русскую озвучку через **edge-tts** (`ru-RU-DmitryNeural`);
* опционально накладывает локальный **аватар / watermark** (`assets/avatar.png`).

Модель **не должна придумывать новости** — сценарий строится только на материалах Tavily.

## Главный сценарий запуска

```powershell
python scripts\make_news_video.py --topic "искусственный интеллект и рынок труда"
```

Требования перед запуском:

* `.env` с `TAVILY_API_KEY` (не печатать и не коммитить);
* запущен **Ollama** с моделью `kimi-k2.6:cloud`;
* установлены зависимости: `pip install -r requirements.txt`.

## Проверка результата

```powershell
python scripts\validate_output.py output\latest_run
```

Ожидаемый успех:

```
OK: full MVP video validation passed (1080x1920, 9:16, audio, avatar)
```

Без аватара допустимо: `..., audio)` без `avatar`.

## Основные артефакты

Папка `output/latest_run/`:

| Файл | Назначение |
|------|------------|
| `video.mp4` | Готовое вертикальное видео 1080×1920 с озвучкой |
| `sources.json` | Найденные источники Tavily |
| `content_package.json` | Сценарий, сцены, метаданные |
| `report.md` | Человекочитаемый отчёт |
| `script.txt` | Текст озвучки |
| `audio/voiceover.mp3` | Озвучка edge-tts (или `.wav` при pyttsx3) |
| `frames/*.png` | PNG-кадры по сценам |

## Структура проекта

```
src/ai_content_factory/   — модули pipeline
scripts/                    — CLI: make_news_video, validate_output, test_tts_voice
00_docs/                    — документация и отчёты для ДЗ
assets/                     — опциональный avatar.png (не коммитится)
output/                     — результаты запусков (не коммитятся)
examples/                   — примеры тем
.env.example                — шаблон настроек без секретов
requirements.txt            — зависимости Python
.claude/skills/             — skill для Claude Code
```

## Основные модули

| Модуль | Назначение |
|--------|------------|
| `tavily_client.py` | Поиск новостей через Tavily API |
| `source_normalizer.py` | Нормализация и дедупликация источников |
| `ollama_client.py` | Запросы к локальному Ollama |
| `script_generator.py` | Генерация сценария по источникам |
| `package_builder.py` | Сборка `content_package.json` |
| `markdown_renderer.py` | Создание `report.md` |
| `frame_renderer.py` | PNG-кадры 1080×1920, аватар/watermark |
| `audio_renderer.py` | `script.txt` и озвучка (edge-tts / pyttsx3) |
| `video_renderer.py` | Сборка `video.mp4` через MoviePy |
| `settings.py` | Загрузка конфигурации из `.env` |

## Настройки .env

Важные переменные (значения — в `.env.example`, **секреты не выводить**):

| Переменная | Назначение |
|------------|------------|
| `TAVILY_API_KEY` | Ключ Tavily (секрет) |
| `OLLAMA_BASE_URL` | URL Ollama (по умолчанию localhost:11434) |
| `OLLAMA_MODEL` | `kimi-k2.6:cloud` |
| `DEFAULT_VIDEO_WIDTH` / `DEFAULT_VIDEO_HEIGHT` | 1080 / 1920 |
| `ENABLE_AUDIO` | Включить озвучку |
| `TTS_PROVIDER` | `edge_tts` (рекомендуется) или `pyttsx3` |
| `TTS_VOICE` | `ru-RU-DmitryNeural` |
| `ENABLE_AVATAR` | Включить оверлей аватара |
| `AVATAR_PATH` | `assets/avatar.png` |
| `WATERMARK_TEXT` | Текст водяного знака |

**Не печатать и не коммитить `.env`.**

## Как добавить аватар

1. Положите локальное изображение в `assets/avatar.png`.
2. `assets/avatar.png` **игнорируется git** (см. `.gitignore`).
3. Если файла нет — pipeline **продолжает работу** без аватара (`has_avatar=false`).
4. **Не коммитить** личный аватар без явного одобрения пользователя.

## Что нельзя делать без разрешения пользователя

* не коммитить `.env`;
* не коммитить `output/latest_run`;
* не коммитить сгенерированные медиафайлы (`*.mp4`, `*.mp3`, `*.wav`);
* не коммитить `assets/avatar.png` без одобрения;
* не добавлять автопубликацию в Telegram / YouTube / VK;
* не добавлять музыку без отдельного запроса;
* не добавлять talking avatar / lip-sync без отдельного запроса;
* не создавать GitHub remote без явного запроса;
* не выполнять `git push` без явного одобрения.

## Как оформлять изменения

Безопасный workflow:

1. Изучить затрагиваемые файлы.
2. Внести **небольшое** точечное изменение.
3. При необходимости запустить `make_news_video.py`.
4. Запустить `validate_output.py`.
5. Показать `git status --short`.
6. Показать `git diff --stat`.
7. **Дождаться одобрения** пользователя перед commit / push.

## Финальное ДЗ

Для сдачи домашнего задания требуется:

* рабочий локальный MVP (`make_news_video.py` + `validate_output.py` → OK);
* актуальный **README.md**;
* скриншоты по `00_docs/SCREENSHOTS_CHECKLIST.md`;
* этот **Claude skill** (`.claude/skills/ai-content-factory/SKILL.md`);
* ссылка на **GitHub repository** (после публикации по запросу пользователя).

Дополнительная документация:

* `00_docs/PROJECT_DESCRIPTION.md`
* `00_docs/HOMEWORK_REPORT.md`
* `00_docs/REAL_STEPS.md`
