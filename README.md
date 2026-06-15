# AI Content Factory 2026

AI Content Factory 2026 — система для автоматической подготовки короткого **новостного mp4-видео** по заданной теме.

## Как это работает

1. **Поиск новостей** — свежие источники находятся через [Tavily API](https://tavily.com/).
2. **Сценарий ролика** — на основе найденных источников модель **kimi-k2.6:cloud** (через локальный Ollama) формирует сценарий короткого вертикального новостного ролика.
3. **Сборка видео** — из PNG-кадров собирается вертикальный mp4 через MoviePy.

Модель **не должна придумывать новости**: сценарий строится только на материалах, найденных Tavily.

## Ограничения MVP

- озвучка через **edge-tts** (рекомендуется, голос `ru-RU-DmitryNeural`) или **pyttsx3** (офлайн fallback);
- без фоновой музыки;
- без автопубликации в соцсети.

## Этап 2: поиск новостей через Tavily

На этом этапе pipeline выполняет только поиск и сохранение источников.

### Настройка

1. Скопируйте `.env.example` в `.env`.
2. В `.env` укажите ваш ключ: `TAVILY_API_KEY=...`
3. Установите зависимости (если ещё не установлены):

```powershell
pip install -r requirements.txt
```

> Файл `.env` не коммитится в git. API-ключ не храните в коде.

### Запуск поиска

```powershell
python scripts\make_news_video.py --topic "искусственный интеллект и рынок труда"
```

Дополнительные параметры:

```powershell
python scripts\make_news_video.py --topic "искусственный интеллект и рынок труда" --time-range week --max-results 8
```

Результат сохраняется в `output\latest_run\sources.json`.

### Проверка результата

```powershell
python scripts\validate_output.py output\latest_run
```

При успешной проверке (после Этапа 3) выводится: `OK: content package validation passed`.

## Этап 3: генерация сценария через Ollama

После поиска источников pipeline передаёт их в модель **kimi-k2.6:cloud** через локальный **Ollama** и сохраняет `content_package.json`.

### Требования

1. **Ollama** должен быть запущен (по умолчанию `http://localhost:11434`).
2. Модель должна быть доступна как `kimi-k2.6:cloud`.
3. Проверить список моделей:

```powershell
ollama list
```

4. В `.env` (опционально) можно переопределить:
   - `OLLAMA_BASE_URL=http://localhost:11434`
   - `OLLAMA_MODEL=kimi-k2.6:cloud`

### Запуск (Этап 2 + Этап 3)

```powershell
python scripts\make_news_video.py --topic "искусственный интеллект и рынок труда"
```

Pipeline: тема → Tavily → `sources.json` → Ollama/kimi-k2.6:cloud → `content_package.json`.

При успехе выводится: `OK: content package generated`.

### Проверка

```powershell
python scripts\validate_output.py output\latest_run
```

При успешной проверке выводится: `OK: content package validation passed` (Этап 3) или `OK: report and frames validation passed` (Этап 4).

> На **Этапе 3** PNG-кадры и `video.mp4` не создаются.

## Этап 4: Markdown-отчёт и PNG-кадры

После генерации `content_package.json` pipeline создаёт человекочитаемый отчёт и PNG-кадры для будущего видео.

### Запуск

```powershell
python scripts\make_news_video.py --topic "искусственный интеллект и рынок труда"
```

### Результаты в `output\latest_run\`

- `report.md` — Markdown-отчёт по сценарию и источникам
- `frames\scene_01.png`, `scene_02.png`, … — вертикальные кадры **1080×1920** (9:16)

### Проверка

```powershell
python scripts\validate_output.py output\latest_run
```

При успешной проверке выводится: `OK: report and frames validation passed`.

> На **Этапе 4** файл `video.mp4` ещё не создаётся.

## Этап 5: сборка video.mp4

После создания PNG-кадров pipeline собирает вертикальный mp4 через **MoviePy** и **ffmpeg** (без озвучки и музыки).

### Запуск (полный MVP)

```powershell
python scripts\make_news_video.py --topic "искусственный интеллект и рынок труда"
```

### Результаты в `output\latest_run\`

- `sources.json` — найденные источники Tavily
- `content_package.json` — сценарий и метаданные
- `report.md` — человекочитаемый отчёт
- `frames\` — PNG-кадры **1080×1920** (вертикальный 9:16)
- `script.txt` — текст озвучки (при `ENABLE_AUDIO=true`)
- `audio\voiceover.mp3` — озвучка edge-tts (или `voiceover.wav` при pyttsx3)
- `video.mp4` — готовое вертикальное видео **1080×1920** (с озвучкой или без)

### Проверка

```powershell
python scripts\validate_output.py output\latest_run
```

При успешной проверке выводится: `OK: full MVP video validation passed`.

> Требуется `moviepy` и `imageio-ffmpeg` (`pip install -r requirements.txt`).

## Stage V2: разрешение 1080×1920

MVP по умолчанию создаёт вертикальное видео **1080×1920** (соотношение **9:16**).

- Переопределение через `.env`: `DEFAULT_VIDEO_WIDTH=1080`, `DEFAULT_VIDEO_HEIGHT=1920`
- Для старого размера 720×1280 можно указать в `.env`: `DEFAULT_VIDEO_WIDTH=720`, `DEFAULT_VIDEO_HEIGHT=1280`

## Stage V3: озвучка (TTS)

MVP поддерживает озвучку без API-ключей. **Рекомендуемый провайдер — edge-tts** (нейросетевой голос Microsoft).

### Настройки в `.env`

```env
ENABLE_AUDIO=true
TTS_PROVIDER=edge_tts
TTS_LANGUAGE=ru
TTS_VOICE=ru-RU-DmitryNeural
EDGE_TTS_RATE=+0%
EDGE_TTS_VOLUME=+0%
PYTTSX3_RATE=165
PYTTSX3_VOLUME=0.95
```

- **edge-tts** — по умолчанию, мужской русский голос `ru-RU-DmitryNeural`, файл `audio/voiceover.mp3`
- **pyttsx3** — офлайн fallback (`TTS_PROVIDER=pyttsx3`), может звучать роботизированно, файл `audio/voiceover.wav`
- `ENABLE_AUDIO=false` — беззвучный `video.mp4`
- Тест голоса: `python scripts\test_tts_voice.py` → `output/tts_test/voice_test.mp3`
- Аватар — опциональный статический оверлей (Stage V4); музыка и автопубликация не входят в этап

### Pipeline с озвучкой

`sources.json` → `content_package.json` → `report.md` → `frames/` → `script.txt` → `audio/voiceover.mp3` → `video.mp4`

## Stage V4: статический аватар / watermark

Опциональный круглый аватар накладывается на PNG-кадры в правом нижнем углу (по умолчанию).

### Настройки в `.env`

```env
ENABLE_AVATAR=true
AVATAR_PATH=assets/avatar.png
AVATAR_POSITION=bottom_right
AVATAR_SIZE_RATIO=0.13
AVATAR_OPACITY=0.92
AVATAR_MARGIN_RATIO=0.035
WATERMARK_TEXT=AI Content Factory
```

- Положите своё изображение в `assets/avatar.png`
- Если файла нет — pipeline **не падает**, кадры без аватара (`has_avatar=false`)
- `ENABLE_AVATAR=false` — полностью отключает оверлей
- Нет talking avatar, lip-sync, музыки и автопубликации

## Структура проекта

```
src/ai_content_factory/   — основные модули pipeline
scripts/                  — точки входа CLI
assets/                   — опциональный аватар (avatar.png)
examples/                 — примеры тем для тестов
output/                   — результаты запусков (не коммитятся)
00_docs/                  — документация этапов и отчёты
```

## Настройка окружения (полный pipeline)

1. Скопируйте `.env.example` в `.env` и укажите `TAVILY_API_KEY`.
2. На этапах 3+ потребуется Ollama с моделью `kimi-k2.6:cloud`.
3. Установите зависимости: `pip install -r requirements.txt`

## Требования

- Python 3.10+
- Ollama с моделью `kimi-k2.6:cloud`
- Ключ Tavily API
