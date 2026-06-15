# REAL_STEPS — Этап 1

Документ фиксирует **реально выполненные шаги** при создании каркаса Tavily-first MVP.

## Дата

14 июня 2026

## Цель этапа

Подготовить структуру проекта, базовые файлы и документацию для последующих этапов. **Без реализации полного pipeline.**

## Выполненные шаги

1. Создана папка `src/ai_content_factory/` с модулями pipeline:
   - `settings.py` — загрузка конфигурации из `.env`
   - `tavily_client.py` — заглушка клиента Tavily
   - `source_normalizer.py` — заглушка нормализации источников
   - `ollama_client.py` — заглушка клиента Ollama
   - `prompts.py` — системный промпт и шаблон пользовательского промпта
   - `script_generator.py` — заглушка генератора сценария
   - `package_builder.py` — заглушка сборщика content package
   - `markdown_renderer.py`, `frame_renderer.py`, `video_renderer.py` — заглушки рендеринга
   - `validator.py` — заглушка валидатора output

2. Создана папка `scripts/` с CLI-скриптами:
   - `make_news_video.py` — argparse + заглушка main
   - `validate_output.py` — argparse + заглушка main

3. Создана папка `examples/` с файлом `example_topics.txt` (5 примеров тем).

4. Создана папка `output/` с `.gitkeep` для сохранения структуры в git.

5. Создана папка `00_docs/` с документацией этапов.

6. Обновлён `README.md` под новый сценарий: Tavily → Ollama (kimi-k2.6:cloud) → mp4.

7. Создан `requirements.txt` с зависимостями: python-dotenv, tavily-python, pydantic, requests, Pillow, moviepy.

8. Создан `.env.example` с переменными окружения без секретов.

9. Создан `.gitignore`: `.env`, `output/*` (кроме `.gitkeep`), `__pycache__`, `.venv`, `runtime/`, `logs/`.

## Что сознательно не делалось на Этапе 1

- Реальный поиск через Tavily API
- Запросы к Ollama и генерация сценария
- Сборка JSON content package
- Рендер кадров и mp4
- Установка зависимостей в venv (пользователь сделает при необходимости)

## Следующий этап

**Этап 2:** реализовать `TavilyClient`, `source_normalizer`, `OllamaClient`, `ScriptGenerator` и связать их в `make_news_video.py` для получения сценария по теме.

---

# REAL_STEPS — Этап 2

## Дата

14 июня 2026

## Цель этапа

Реализовать Tavily Search Layer: тема → свежие новости → `sources.json`. Без Ollama, сценария и видео.

## Выполненные шаги

1. **`TavilyClient`** (`src/ai_content_factory/tavily_client.py`):
   - читает `TAVILY_API_KEY` из настроек;
   - при отсутствии ключа — понятная ошибка `TavilyConfigError` (ключ не выводится в консоль);
   - поиск через Tavily SDK: `topic="news"`, `search_depth="basic"`, `time_range`, `max_results`;
   - `include_answer=False`, `include_raw_content=False`, `include_images=False`;
   - возвращает сырой список `response["results"]`.

2. **`normalize_sources`** (`src/ai_content_factory/source_normalizer.py`):
   - приводит результаты к полям: title, url, content, score, source_name, published_date;
   - фильтрует записи без title/url, удаляет дубли по url;
   - обрезает content до 1200 символов;
   - сортирует по score по убыванию;
   - возвращает максимум 5 источников.

3. **`make_news_video.py`** — рабочий режим Этапа 2:
   - параметры: `--topic`, `--time-range`, `--max-results`;
   - создаёт `output/latest_run/`;
   - сохраняет `sources.json`;
   - при < 3 источниках — ошибка с рекомендацией сменить тему или период.

4. **`validate_output.py`** — проверка `sources.json`:
   - папка существует, JSON читается, ≥ 3 источника, у каждого есть title и url;
   - при успехе: `OK: Tavily sources validation passed`.

5. Обновлены `README.md` (раздел «Этап 2») и этот документ.

## Что сознательно не делалось на Этапе 2

- Ollama / kimi-k2.6:cloud
- генерация сценария
- content_package.json, report.md
- PNG-кадры и video.mp4

## Следующий этап

**Этап 3:** подключить Ollama, сгенерировать сценарий по `sources.json` и сохранить content package.

---

# REAL_STEPS — Этап 3

## Дата

14 июня 2026

## Цель этапа

Подключить Ollama + kimi-k2.6:cloud, сгенерировать структурированный сценарий из `sources.json` и сохранить `content_package.json`. Без PNG и mp4.

## Выполненные шаги

1. **`OllamaClient`** (`src/ai_content_factory/ollama_client.py`):
   - читает `OLLAMA_BASE_URL` и `OLLAMA_MODEL` из настроек;
   - по умолчанию модель `kimi-k2.6:cloud` (с двоеточием, не подчёркиванием);
   - запросы через локальный endpoint `/api/chat` и `/api/tags`;
   - проверка доступности модели до генерации;
   - при недоступности модели — ошибка без fallback на шаблон;
   - `format: "json"` для структурированного ответа.

2. **`prompts.py`** — строгий промпт:
   - только факты из sources.json;
   - запрет выдуманных новостей, чужих источников и дословного копирования;
   - ответ строго JSON без markdown;
   - схема с scenes (6–8), telegram_post, tags и др.

3. **`ScriptGenerator`** (`src/ai_content_factory/script_generator.py`):
   - проверка ≥ 3 источников;
   - вызов Ollama, очистка markdown-обёрток, парсинг JSON;
   - валидация обязательных полей и source_url из sources.json.

4. **`PackageBuilder`** (`src/ai_content_factory/package_builder.py`):
   - сборка и сохранение `content_package.json` с metadata.

5. **`make_news_video.py`** — pipeline Этап 2 + 3:
   - Tavily → sources.json → Ollama → content_package.json;
   - при ошибках Tavily/Ollama — остановка без продолжения.

6. **`validate_output.py`** — проверка sources.json и content_package.json;
   - проверка `metadata.model == "kimi-k2.6:cloud"`;
   - при успехе: `OK: content package validation passed`.

7. Обновлены `README.md` и этот документ.

## Что сознательно не делалось на Этапе 3

- report.md, PNG-кадры, video.mp4
- озвучка, музыка, автопубликация
- Telegram-бот, YouTube API

## Следующий этап

**Этап 4:** рендер PNG-кадров из сценария и сборка вертикального `video.mp4`.

---

# REAL_STEPS — Этап 4

## Дата

14 июня 2026

## Цель этапа

Создать `report.md` и PNG-кадры из `content_package.json`. Без сборки `video.mp4`.

## Выполненные шаги

1. **`MarkdownRenderer`** (`src/ai_content_factory/markdown_renderer.py`):
   - читает `content_package.json`;
   - формирует `report.md` с разделами: тема, сцены, Telegram, источники, дисклеймер;
   - указывает путь к будущему `video.mp4`.

2. **`FrameRenderer`** (`src/ai_content_factory/frame_renderer.py`):
   - PNG 720×1280, один кадр на сцену;
   - имена `scene_01.png`, `scene_02.png`, …;
   - шрифты Windows: Arial → Segoe UI → fallback PIL;
   - перенос текста, сокращение длинного body;
   - дисклеймер «На основе открытых источников» на последнем кадре.

3. **`make_news_video.py`** расширен:
   - после `content_package.json` создаёт `report.md` и `frames/*.png`;
   - вывод: `OK: report and frames generated`.

4. **`validate_output.py`** проверяет:
   - `report.md` (существует, не пустой);
   - папку `frames/`, минимум 6 PNG, соответствие числу scenes;
   - вывод: `OK: report and frames validation passed`.

5. Обновлены `README.md` и этот документ.

## Что сознательно не делалось на Этапе 4

- video.mp4, озвучка, музыка
- автопубликация, Telegram-бот, YouTube API, MAX
- генерация изображений через внешние API

## Следующий этап

**Этап 5:** сборка вертикального `video.mp4` из PNG-кадров через moviepy.

---

# REAL_STEPS — Этап 5

## Дата

14 июня 2026

## Цель этапа

Собрать `video.mp4` из PNG-кадров в `frames/`. Без озвучки, музыки и автопубликации.

## Выполненные шаги

1. **`VideoRenderer`** (`src/ai_content_factory/video_renderer.py`):
   - читает `content_package.json` и `frames/scene_*.png`;
   - длительность каждого кадра из `duration_seconds` (по умолчанию 6 сек);
   - mp4 720×1280, fps 24, codec libx264, без audio;
   - совместимый импорт MoviePy (`moviepy.editor` / `moviepy`);
   - helper для `set_duration` / `with_duration`.

2. **`requirements.txt`** — добавлен `imageio-ffmpeg`.

3. **`make_news_video.py`** — после Этапа 4 создаёт `video.mp4`;
   - вывод: `OK: video.mp4 generated`.

4. **`validate_output.py`** — проверяет `video.mp4` (> 10 KB) и все артефакты MVP;
   - вывод: `OK: full MVP video validation passed`.

5. Обновлены `README.md`, `SCREENSHOTS_CHECKLIST.md` и этот документ.

## Что сознательно не делалось на Этапе 5

- озвучка, музыка, субтитры отдельным файлом
- автопубликация, Telegram-бот, YouTube API, MAX, веб-интерфейс

## Итог MVP

Pipeline выдаёт готовый вертикальный `video.mp4` по теме новости.

## Следующий этап

**Финальная проверка:** запуск полного pipeline, `validate_output`, скриншоты и отчёт для ДЗ (`HOMEWORK_REPORT.md`).

---

# REAL_STEPS — Этап 6

## Дата

14 июня 2026

## Цель этапа

Финальная проверка MVP и подготовка документов для сдачи домашнего задания. Без новых функций.

## Выполненные шаги

1. **Структура проекта** — проверены `README.md`, `requirements.txt`, `.env.example`, `.gitignore`, папки `src/`, `scripts/`, `examples/`, `output/`, `00_docs/`.

2. **`.gitignore`** — `.env` и `output/*` (кроме `.gitkeep`) исключены из git.

3. **Имя модели** — везде `kimi-k2.6:cloud`; старое `kimi-k2.6_cloud` не используется.

4. **Команды** — задокументированы:
   - `pip install -r requirements.txt`
   - `ollama list` (модель `kimi-k2.6:cloud`)
   - `python scripts\make_news_video.py --topic "..."`
   - `python scripts\validate_output.py output\latest_run`

5. **Проверка артефактов** — `validate_output.py` проверяет sources.json, content_package.json, report.md, frames/, video.mp4 (> 10 KB).

6. **`HOMEWORK_REPORT.md`** — заполнен отчёт для сдачи ДЗ.

7. **`SCREENSHOTS_CHECKLIST.md`** — обновлён финальный чеклист скриншотов (13 пунктов).

8. **Восстановлен** `output/.gitkeep` для git.

## Что не делалось на Этапе 6

- озвучка, музыка, автопубликация, Telegram-бот, YouTube API, MAX, веб-интерфейс;
- новые функции pipeline.

---

**MVP AI Content Factory 2026 готов к демонстрации: система создаёт готовый video.mp4 по выбранной теме на основе свежих источников Tavily и сценария от Ollama/kimi-k2.6:cloud.**

---

# REAL_STEPS — Stage V2

## Дата

14 июня 2026

## Цель этапа

Повысить разрешение MVP с 720×1280 до **1080×1920** (9:16) и усилить валидацию.

## Выполненные шаги

1. Обновлены дефолты в `settings.py`, `.env.example` → 1080×1920.
2. `FrameRenderer` — пропорциональное масштабирование макета и шрифтов.
3. `PackageBuilder` — `aspect_ratio: 9:16`, `format: mp4` в `video_format`.
4. `VideoRenderer` — дефолт 1080×1920, PNG используются без принудительного downscale.
5. `validate_output.py` — проверка размеров PNG, metadata, разрешения mp4 через MoviePy.
6. Обновлены `README.md`, `HOMEWORK_REPORT.md`.

## Обратная совместимость

Через `.env` можно вернуть 720×1280 (`DEFAULT_VIDEO_WIDTH` / `DEFAULT_VIDEO_HEIGHT`).

## Следующий этап

**Stage V3:** озвучка (TTS) без изменения разрешения.

---

# REAL_STEPS — Stage V3

## Дата

14 июня 2026

## Цель этапа

Добавить локальную озвучку (pyttsx3) к вертикальному видео 1080×1920 без музыки и аватара.

## Выполненные шаги

1. Настройки аудио в `settings.py` и `.env.example` (`ENABLE_AUDIO`, `TTS_*`).
2. Модуль `audio_renderer.py` — `script.txt` + `audio/voiceover.wav`.
3. `VideoRenderer` — mux озвучки в `video.mp4` (промежуточный `video_silent.mp4`).
4. `make_news_video.py` — этап озвучки перед сборкой видео.
5. `package_builder` — `has_audio`, `audio_provider`, `audio_file` в `video_format`.
6. `validate_output.py` — проверка script, audio file, аудиодорожки в mp4.
7. Обновлены `README.md`, `HOMEWORK_REPORT.md`.

## Что не делалось на Stage V3

- аватар, музыка, Telegram-бот, YouTube API, GitHub remote.

## Следующий этап

**Stage V4:** статический аватар / watermark.

---

# REAL_STEPS — Stage V3R

## Дата

14 июня 2026

## Цель этапа

Улучшить качество озвучки: **edge-tts** + мужской голос **ru-RU-DmitryNeural**; pyttsx3 оставлен как fallback.

## Выполненные шаги

1. Добавлен `edge-tts` в `requirements.txt`.
2. Раздельные настройки `EDGE_TTS_*` и `PYTTSX3_*` в `settings.py` и `.env.example`.
3. `audio_renderer.py` — провайдеры `edge_tts` (MP3) и `pyttsx3` (WAV).
4. Скрипт `scripts/test_tts_voice.py` для быстрой проверки голоса.
5. Обновлены pipeline, валидация и документация.

## Следующий этап

**Stage V4:** статический аватар / watermark.

---

# REAL_STEPS — Stage V4

## Дата

14 июня 2026

## Цель этапа

Опциональный статический аватар / watermark на PNG-кадрах без talking avatar и lip-sync.

## Выполненные шаги

1. Настройки `ENABLE_AVATAR`, `AVATAR_*`, `WATERMARK_TEXT` в `settings.py` и `.env.example`.
2. Папка `assets/` с `.gitkeep`; ожидаемый файл `assets/avatar.png`.
3. `FrameRenderer` — круглый оверлей аватара и водяной знак через Pillow.
4. `PackageBuilder` / `update_package_avatar_metadata` — `has_avatar`, `avatar_path`, `watermark_text`.
5. `validate_output.py` — предупреждение при отсутствии аватара, ошибка при несогласованных metadata.
6. Обновлены `README.md`, `HOMEWORK_REPORT.md`.

## Что не делалось на Stage V4

- talking avatar, lip-sync, музыка, Telegram, YouTube, GitHub remote.
