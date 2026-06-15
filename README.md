# AI Content Factory 2026

Автоматическая подготовка короткого **вертикального новостного видео** (1080×1920, 9:16) по заданной теме.

## Проблема

Ручная подготовка короткого вертикального ролика занимает много времени: поиск источников, сценарий, оформление кадров, сборка видео и озвучка. Проект автоматизирует этот путь от темы до готового `video.mp4`.

## Для кого

Авторы контента, предприниматели, маркетологи, SMM-специалисты и начинающие AI-разработчики, которым нужен быстрый черновик вертикального видео на русском языке.

## Ключевые возможности

* поиск свежих источников через **Tavily API**;
* сценарий на основе источников через **Ollama** / **kimi-k2.6:cloud** (без выдуманных новостей);
* вертикальные PNG-кадры **1080×1920** с русскими титрами;
* сборка **MP4** через MoviePy + ffmpeg;
* мужская русская озвучка **edge-tts** (`ru-RU-DmitryNeural`);
* опциональный статический **аватар / watermark** (`assets/avatar.png`);
* проверка артефактов через `validate_output.py`.

## Пример результата

После запуска в `output/latest_run/`:

```
output/latest_run/
├── video.mp4              # готовое видео 1080×1920 с озвучкой
├── sources.json           # найденные источники Tavily
├── content_package.json   # сценарий и метаданные
├── report.md              # человекочитаемый отчёт
├── script.txt             # текст озвучки
├── audio/voiceover.mp3    # озвучка edge-tts
└── frames/
    ├── scene_01.png
    ├── scene_02.png
    └── ...
```

## Быстрый старт

### 1. Установка

```powershell
pip install -r requirements.txt
```

### 2. Настройка `.env`

```powershell
copy .env.example .env
```

В `.env` укажите `TAVILY_API_KEY`. Остальные параметры можно оставить по умолчанию.

> **Важно:** файл `.env` не коммитится в git. API-ключи не храните в коде.

### 3. Ollama

```powershell
ollama list
```

Должна быть доступна модель `kimi-k2.6:cloud`.

### 4. Запуск

```powershell
python scripts\make_news_video.py --topic "искусственный интеллект и рынок труда"
```

### 5. Проверка

```powershell
python scripts\validate_output.py output\latest_run
```

Ожидаемый результат:

```
OK: full MVP video validation passed (1080x1920, 9:16, audio, avatar)
```

## Локальный аватар

1. Положите изображение в `assets/avatar.png`.
2. По умолчанию `ENABLE_AVATAR=true` в `.env.example`.
3. Аватар накладывается на PNG-кадры (круглый оверлей, правый нижний угол).
4. Если файла нет — pipeline **не падает**, видео создаётся без аватара.

### Конфиденциальность

Файл **`assets/avatar.png` игнорируется git** (см. `.gitignore`). Личное фото не попадёт в репозиторий без явного `git add`.

## Что не входит в MVP

* фоновая музыка;
* talking avatar / lip-sync;
* автопубликация в Telegram, YouTube, VK;
* web-интерфейс;
* платные TTS API (кроме бесплатного edge-tts без ключей).

## Дорожная карта

* шаблоны оформления кадров;
* фоновая музыка;
* экспорт под Telegram / VK / Shorts;
* web-интерфейс;
* talking avatar как экспериментальный режим.

## Структура проекта

```
src/ai_content_factory/   — модули pipeline
scripts/                  — CLI: make_news_video, validate_output, test_tts_voice
assets/                   — опциональный avatar.png (не коммитится)
examples/                 — примеры тем
output/                   — результаты запусков (не коммитятся)
00_docs/                  — документация и отчёты для ДЗ
```

## Требования

* Python 3.10+
* Ollama с моделью `kimi-k2.6:cloud`
* Ключ Tavily API
* Интернет для Tavily и edge-tts

## Дополнительные настройки

Подробности по озвучке, разрешению и аватару — в `.env.example`:

| Параметр | По умолчанию | Назначение |
|----------|--------------|------------|
| `DEFAULT_VIDEO_WIDTH` / `HEIGHT` | 1080 / 1920 | Разрешение видео |
| `ENABLE_AUDIO` | true | Озвучка |
| `TTS_PROVIDER` | edge_tts | TTS-провайдер |
| `TTS_VOICE` | ru-RU-DmitryNeural | Мужской русский голос |
| `ENABLE_AVATAR` | true | Оверлей аватара |
| `AVATAR_PATH` | assets/avatar.png | Путь к изображению |

Тест голоса:

```powershell
python scripts\test_tts_voice.py
```

## Скриншоты

Скриншоты работы проекта будут добавлены в папку `images/` перед публикацией финального репозитория.

Planned screenshots:

* запуск генерации;
* успешная валидация;
* `output/latest_run`;
* `video.mp4` в плеере;
* `content_package.json`;
* `report.md`;
* Claude skill.

См. также:

* `00_docs/SCREENSHOTS_CHECKLIST.md` — полный список для сдачи ДЗ;
* `00_docs/GITHUB_PUBLICATION_CHECKLIST.md` — чеклист перед GitHub.

## Claude Skill

В проекте есть skill для Claude Code:

`.claude/skills/ai-content-factory/SKILL.md`

Он описывает, как запускать pipeline, проверять результат, работать с настройками и готовить репозиторий к финальной сдаче ДЗ.

## Документация

* `00_docs/PROJECT_DESCRIPTION.md` — описание проекта для ДЗ
* `00_docs/HOMEWORK_REPORT.md` — отчёт по домашнему заданию
* `00_docs/REAL_STEPS.md` — журнал этапов разработки
