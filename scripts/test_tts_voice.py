#!/usr/bin/env python3
"""
Короткий тест TTS: сохраняет фразу в output/tts_test/voice_test.mp3 (или .wav).
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from ai_content_factory.audio_renderer import (  # noqa: E402
    TEST_PHRASE,
    AudioRenderError,
    AudioRenderer,
    EdgeTtsNotInstalledError,
    Pyttsx3NotInstalledError,
)
from ai_content_factory.settings import get_settings  # noqa: E402


def main() -> int:
    settings = get_settings()
    renderer = AudioRenderer(settings)

    out_dir = settings.output_dir / "tts_test"
    out_dir.mkdir(parents=True, exist_ok=True)
    ext = ".wav" if renderer.provider == "pyttsx3" else ".mp3"
    output_path = out_dir / f"voice_test{ext}"

    voice = settings.tts_voice
    print(f"TTS provider: {settings.tts_provider}")
    print(f"TTS voice: {voice}")

    try:
        renderer.synthesize_text(TEST_PHRASE, output_path)
    except EdgeTtsNotInstalledError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except Pyttsx3NotInstalledError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except AudioRenderError as exc:
        print(f"Ошибка TTS: {exc}", file=sys.stderr)
        return 1

    if renderer.voice_warning:
        print(f"Предупреждение: {renderer.voice_warning}", file=sys.stderr)

    print(f"OK: test audio saved to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
