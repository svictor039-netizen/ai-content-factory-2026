"""Отрисовка вертикальных PNG-кадров из content_package.json."""

from __future__ import annotations

import json
import warnings
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from PIL import Image, ImageDraw, ImageFont

from .settings import Settings, get_settings, resolve_avatar_file

# Системные шрифты Windows с поддержкой кириллицы
FONT_CANDIDATES = (
    Path(r"C:\Windows\Fonts\arial.ttf"),
    Path(r"C:\Windows\Fonts\segoeui.ttf"),
)

# Эталонный макет 720x1280 — масштабируется пропорционально для 1080x1920 и др.
REFERENCE_WIDTH = 720
REFERENCE_HEIGHT = 1280
DEFAULT_WIDTH = 1080
DEFAULT_HEIGHT = 1920

MAX_BODY_CHARS = 320
DISCLAIMER_TEXT = "На основе открытых источников"

# Базовые размеры при REFERENCE_WIDTH (масштабируются в __init__)
_BASE_PADDING = 48
_BASE_SCENE_TOP = 20
_BASE_SCENE_GAP = 50
_BASE_HEADLINE_LINE = 62
_BASE_BODY_GAP = 24
_BASE_BODY_LINE = 44
_BASE_DISCLAIMER_LINE = 36
_BASE_DISCLAIMER_GAP = 16
_BASE_SOURCE_OFFSET = 30

_BASE_FONT_SCENE = 28
_BASE_FONT_HEADLINE = 52
_BASE_FONT_BODY = 34
_BASE_FONT_SOURCE = 24
_BASE_FONT_DISCLAIMER = 26

# Цвета кадра
COLOR_BG_TOP = (22, 33, 62)
COLOR_BG_BOTTOM = (15, 52, 96)
COLOR_HEADLINE = (255, 255, 255)
COLOR_BODY = (230, 235, 245)
COLOR_MUTED = (160, 175, 195)
COLOR_ACCENT = (100, 181, 246)
COLOR_WATERMARK = (180, 195, 215)


def update_package_avatar_metadata(
    package_path: Path,
    *,
    has_avatar: bool,
    avatar_path: str | None,
    watermark_text: str | None,
) -> None:
    """Дополняет video_format полями аватара и водяного знака."""
    data = json.loads(package_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("content_package.json: ожидается JSON-объект")

    video_format = data.get("video_format")
    if not isinstance(video_format, dict):
        video_format = {}
        data["video_format"] = video_format

    video_format["has_avatar"] = has_avatar
    video_format["avatar_path"] = avatar_path
    video_format["watermark_text"] = watermark_text

    package_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


class FrameRenderer:
    """Создаёт вертикальные PNG-кадры через Pillow (по умолчанию 1080x1920)."""

    def __init__(
        self,
        width: int = DEFAULT_WIDTH,
        height: int = DEFAULT_HEIGHT,
        settings: Settings | None = None,
    ) -> None:
        self.width = width
        self.height = height
        self.settings = settings or get_settings()
        self._scale = width / REFERENCE_WIDTH
        self._padding = int(_BASE_PADDING * self._scale)
        self._layout = {
            "scene_top": int(_BASE_SCENE_TOP * self._scale),
            "scene_gap": int(_BASE_SCENE_GAP * self._scale),
            "headline_line": int(_BASE_HEADLINE_LINE * self._scale),
            "body_gap": int(_BASE_BODY_GAP * self._scale),
            "body_line": int(_BASE_BODY_LINE * self._scale),
            "disclaimer_line": int(_BASE_DISCLAIMER_LINE * self._scale),
            "disclaimer_gap": int(_BASE_DISCLAIMER_GAP * self._scale),
            "source_offset": int(_BASE_SOURCE_OFFSET * self._scale),
        }
        self._fonts: dict[str, ImageFont.FreeTypeFont | ImageFont.ImageFont] | None = None
        self._font_warning: str | None = None
        self._avatar_warning: str | None = None
        self._avatar_image: Image.Image | None = None
        self._avatar_applied = False
        self._prepare_avatar()

    def render_frames(
        self,
        package: dict[str, Any],
        output_dir: Path,
    ) -> list[Path]:
        """
        Рендерит по одному PNG на каждую сцену в output_dir.

        Имена файлов: scene_01.png, scene_02.png, ...
        """
        scenes = package.get("scenes") or []
        if not isinstance(scenes, list) or not scenes:
            raise ValueError("content_package.json: отсутствуют сцены для рендера")

        output_dir.mkdir(parents=True, exist_ok=True)
        # Удаляем кадры прошлого запуска, если число сцен изменилось
        for old_frame in output_dir.glob("scene_*.png"):
            old_frame.unlink(missing_ok=True)
        self._ensure_fonts()

        saved: list[Path] = []
        total = len(scenes)

        for index, scene in enumerate(scenes, start=1):
            if not isinstance(scene, dict):
                continue
            is_last = index == total
            frame_path = output_dir / f"scene_{index:02d}.png"
            self._render_single_frame(scene, index, is_last, frame_path)
            saved.append(frame_path)

        return saved

    def render_from_package_file(
        self,
        package_path: Path,
        output_dir: Path | None = None,
    ) -> list[Path]:
        """Читает content_package.json и создаёт кадры."""
        import json

        package = json.loads(package_path.read_text(encoding="utf-8"))
        if not isinstance(package, dict):
            raise ValueError("content_package.json: ожидается JSON-объект")

        frames_dir = output_dir or (package_path.parent / "frames")
        return self.render_frames(package, frames_dir)

    def _ensure_fonts(self) -> None:
        """Загружает шрифты: Arial → Segoe UI → fallback PIL."""
        if self._fonts is not None:
            return

        font_path: Path | None = None
        for candidate in FONT_CANDIDATES:
            if candidate.is_file():
                font_path = candidate
                break

        if font_path is None:
            self._font_warning = (
                "Системные шрифты Arial/Segoe UI не найдены. "
                "Используется fallback PIL (кириллица может отображаться некорректно)."
            )
            warnings.warn(self._font_warning, stacklevel=2)
            fallback = ImageFont.load_default()
            self._fonts = {
                "scene": fallback,
                "headline": fallback,
                "body": fallback,
                "source": fallback,
                "disclaimer": fallback,
            }
            return

        def _size(base: int) -> int:
            return max(12, int(base * self._scale))

        self._fonts = {
            "scene": ImageFont.truetype(str(font_path), _size(_BASE_FONT_SCENE)),
            "headline": ImageFont.truetype(str(font_path), _size(_BASE_FONT_HEADLINE)),
            "body": ImageFont.truetype(str(font_path), _size(_BASE_FONT_BODY)),
            "source": ImageFont.truetype(str(font_path), _size(_BASE_FONT_SOURCE)),
            "disclaimer": ImageFont.truetype(str(font_path), _size(_BASE_FONT_DISCLAIMER)),
        }

    @property
    def font_warning(self) -> str | None:
        """Предупреждение, если использован fallback-шрифт."""
        return self._font_warning

    @property
    def avatar_warning(self) -> str | None:
        """Предупреждение, если аватар включён, но не загружен."""
        return self._avatar_warning

    @property
    def avatar_applied(self) -> bool:
        """True, если аватар реально наложен на кадры."""
        return self._avatar_applied

    def _prepare_avatar(self) -> None:
        """Загружает и подготавливает изображение аватара для оверлея."""
        if not self.settings.enable_avatar:
            return

        avatar_file = resolve_avatar_file(self.settings)
        if avatar_file is None:
            self._avatar_warning = (
                f"ENABLE_AVATAR=true, но файл аватара не найден: "
                f"{self.settings.avatar_path}. Кадры без аватара."
            )
            return

        try:
            raw = Image.open(avatar_file).convert("RGBA")
        except Exception as exc:
            self._avatar_warning = (
                f"Не удалось открыть аватар {avatar_file}: {exc}. Кадры без аватара."
            )
            return

        target_w = max(24, int(self.width * self.settings.avatar_size_ratio))
        ratio = target_w / max(raw.width, 1)
        target_h = max(24, int(raw.height * ratio))
        raw = raw.resize((target_w, target_h), Image.Resampling.LANCZOS)
        self._avatar_image = self._make_circular_avatar(raw, self.settings.avatar_opacity)
        self._avatar_applied = True

    def _render_single_frame(
        self,
        scene: dict[str, Any],
        scene_index: int,
        is_last: bool,
        output_path: Path,
    ) -> None:
        """Рисует один кадр и сохраняет PNG."""
        assert self._fonts is not None
        layout = self._layout

        image = Image.new("RGB", (self.width, self.height), COLOR_BG_TOP)
        draw = ImageDraw.Draw(image)
        self._draw_gradient_background(draw)

        headline = str(scene.get("headline") or "").strip()
        body = self._truncate_body(str(scene.get("body") or "").strip())
        source_url = str(scene.get("source_url") or "").strip()
        source_label = self._source_label(source_url)

        max_text_width = self.width - 2 * self._padding
        y = self._padding + layout["scene_top"]

        scene_label = f"Сцена {scene_index}"
        draw.text((self._padding, y), scene_label, font=self._fonts["scene"], fill=COLOR_ACCENT)
        y += layout["scene_gap"]

        for line in self._wrap_text(headline, self._fonts["headline"], max_text_width, draw):
            draw.text((self._padding, y), line, font=self._fonts["headline"], fill=COLOR_HEADLINE)
            y += layout["headline_line"]

        y += layout["body_gap"]
        for line in self._wrap_text(body, self._fonts["body"], max_text_width, draw):
            draw.text((self._padding, y), line, font=self._fonts["body"], fill=COLOR_BODY)
            y += layout["body_line"]

        footer_y = self.height - self._padding
        if is_last:
            disc_lines = self._wrap_text(
                DISCLAIMER_TEXT, self._fonts["disclaimer"], max_text_width, draw
            )
            for line in reversed(disc_lines):
                footer_y -= layout["disclaimer_line"]
                draw.text(
                    (self._padding, footer_y), line,
                    font=self._fonts["disclaimer"], fill=COLOR_MUTED,
                )
            footer_y -= layout["disclaimer_gap"]

        if source_label:
            draw.text(
                (self._padding, footer_y - layout["source_offset"]),
                source_label,
                font=self._fonts["source"],
                fill=COLOR_MUTED,
            )

        image = self._apply_avatar_overlay(image)
        image.save(output_path, format="PNG")

    def _apply_avatar_overlay(self, image: Image.Image) -> Image.Image:
        """Накладывает круглый аватар и водяной знак в угол кадра."""
        if self._avatar_image is None:
            return image

        avatar = self._avatar_image
        margin = int(self.width * self.settings.avatar_margin_ratio)
        aw, ah = avatar.size
        ax, ay = self._avatar_coords(aw, ah, margin)

        base = image.convert("RGBA")
        base.paste(avatar, (ax, ay), avatar)

        watermark = (self.settings.watermark_text or "").strip()
        if watermark:
            self._draw_watermark(base, watermark, ax, ay, aw)

        return base.convert("RGB")

    def _avatar_coords(self, avatar_w: int, avatar_h: int, margin: int) -> tuple[int, int]:
        """Координаты аватара по AVATAR_POSITION."""
        pos = (self.settings.avatar_position or "bottom_right").lower()
        if pos == "top_right":
            return self.width - margin - avatar_w, margin
        if pos == "top_left":
            return margin, margin
        if pos == "bottom_left":
            return margin, self.height - margin - avatar_h
        return self.width - margin - avatar_w, self.height - margin - avatar_h

    def _draw_watermark(
        self,
        image: Image.Image,
        text: str,
        avatar_x: int,
        avatar_y: int,
        avatar_w: int,
    ) -> None:
        """Рисует небольшой водяной знак над аватаром."""
        assert self._fonts is not None
        draw = ImageDraw.Draw(image)
        font = self._fonts["source"]
        bbox = draw.textbbox((0, 0), text, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
        gap = max(4, int(8 * self._scale))
        text_x = avatar_x + max(0, (avatar_w - text_w) // 2)
        text_y = max(self._padding, avatar_y - text_h - gap)
        draw.text((text_x, text_y), text, font=font, fill=COLOR_WATERMARK)

    @staticmethod
    def _make_circular_avatar(image: Image.Image, opacity: float) -> Image.Image:
        """Делает аватар круглым и применяет прозрачность."""
        img = image.convert("RGBA")
        w, h = img.size
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, w - 1, h - 1), fill=255)
        img.putalpha(mask)

        opacity = min(max(opacity, 0.0), 1.0)
        if opacity < 1.0:
            r, g, b, a = img.split()
            a = a.point(lambda p: int(p * opacity))
            img = Image.merge("RGBA", (r, g, b, a))
        return img

    def _draw_gradient_background(self, draw: ImageDraw.ImageDraw) -> None:
        """Простой вертикальный градиент фона."""
        for y in range(self.height):
            ratio = y / max(self.height - 1, 1)
            r = int(COLOR_BG_TOP[0] + (COLOR_BG_BOTTOM[0] - COLOR_BG_TOP[0]) * ratio)
            g = int(COLOR_BG_TOP[1] + (COLOR_BG_BOTTOM[1] - COLOR_BG_TOP[1]) * ratio)
            b = int(COLOR_BG_TOP[2] + (COLOR_BG_BOTTOM[2] - COLOR_BG_TOP[2]) * ratio)
            draw.line([(0, y), (self.width, y)], fill=(r, g, b))

    @staticmethod
    def _truncate_body(text: str) -> str:
        """Сокращает слишком длинный body для читаемости на кадре."""
        if len(text) <= MAX_BODY_CHARS:
            return text
        shortened = text[:MAX_BODY_CHARS].rsplit(" ", 1)[0]
        return shortened.rstrip(".,;:") + "..."

    @staticmethod
    def _source_label(source_url: str) -> str:
        """Короткая подпись источника из URL."""
        if not source_url:
            return ""
        netloc = urlparse(source_url).netloc.removeprefix("www.")
        if netloc:
            return f"Источник: {netloc}"
        return "Источник: открытые данные"

    @staticmethod
    def _wrap_text(
        text: str,
        font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
        max_width: int,
        draw: ImageDraw.ImageDraw,
    ) -> list[str]:
        """Перенос текста по словам с учётом ширины кадра."""
        if not text:
            return [""]

        words = text.split()
        lines: list[str] = []
        current = ""

        for word in words:
            candidate = f"{current} {word}".strip()
            bbox = draw.textbbox((0, 0), candidate, font=font)
            if bbox[2] - bbox[0] <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word

        if current:
            lines.append(current)
        return lines or [""]
