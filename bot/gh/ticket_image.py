"""Картинка билета с QR: рисуется ботом сам, без внешних сервисов."""
from __future__ import annotations

import io
import textwrap
from pathlib import Path

import segno
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
W, H = 900, 1400

FONT_DIRS = [
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/truetype/liberation",
    "/usr/share/fonts/dejavu",
]


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    names = ["DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"] if bold else ["DejaVuSans.ttf", "LiberationSans-Regular.ttf"]
    for folder in FONT_DIRS:
        for name in names:
            path = Path(folder) / name
            if path.exists():
                return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def _cover(path: str | None) -> Image.Image:
    if path:
        file = ROOT / "miniapp" / "public" / path.lstrip("/")
        if file.exists():
            return Image.open(file).convert("RGB")
    base = Image.new("RGB", (1280, 720), "#1c4fd8")
    return base


def render(
    *,
    title: str,
    date_text: str,
    place: str,
    qty: int,
    buyer: str,
    code: str,
    cover: str | None = None,
    qty_label: str = "шт.",
    scan_hint: str = "Покажите QR на входе",
) -> bytes:
    card = Image.new("RGB", (W, H), "#0b0b14")
    draw = ImageDraw.Draw(card)

    # шапка: обложка с затемнением снизу
    cover_img = _cover(cover)
    ratio = W / cover_img.width
    cover_img = cover_img.resize((W, int(cover_img.height * ratio)))
    top = cover_img.crop((0, 0, W, 520))
    fade = Image.new("L", (W, 520))
    fade_px = fade.load()
    for y in range(520):
        alpha = int(255 * max(0.0, (y - 260) / 260)) if y > 260 else 0
        for x in range(W):
            fade_px[x, y] = alpha
    top = Image.composite(Image.new("RGB", (W, 520), "#0b0b14"), top, fade)
    card.paste(top, (0, 0))

    # название и данные
    y = 400
    for line in textwrap.wrap(title, 22)[:2]:
        draw.text((60, y), line, font=_font(60, True), fill="#ffffff")
        y += 72
    y += 14
    draw.text((60, y), date_text, font=_font(30, True), fill="#4da3ff")
    y += 48
    for line in textwrap.wrap(place, 38)[:2]:
        draw.text((60, y), line, font=_font(28), fill="#aeb4c4")
        y += 38

    # перфорация
    perf_y = 800
    for x in range(40, W - 40, 28):
        draw.ellipse((x, perf_y, x + 12, perf_y + 12), fill="#1a1b2b")
    draw.ellipse((-30, perf_y - 18, 30, perf_y + 42), fill="#000000")
    draw.ellipse((W - 30, perf_y - 18, W + 30, perf_y + 42), fill="#000000")

    # QR на белой плашке
    qr = segno.make(code, error="m")
    buffer = io.BytesIO()
    qr.save(buffer, kind="png", scale=12, border=2, dark="#0a0a14", light="#ffffff")
    qr_img = Image.open(buffer).convert("RGB")
    size = 420
    qr_img = qr_img.resize((size, size), Image.NEAREST)
    plate = Image.new("RGB", (size + 40, size + 40), "#ffffff")
    plate.paste(qr_img, (20, 20))
    card.paste(plate, ((W - plate.width) // 2, 850))

    # подпись под QR
    code_font = _font(34, True)
    code_w = draw.textlength(code, font=code_font)
    draw.text(((W - code_w) / 2, 1330 - 40), code, font=code_font, fill="#ffffff")
    meta = f"{qty} {qty_label}  ·  {buyer}"
    meta_font = _font(24)
    meta_w = draw.textlength(meta, font=meta_font)
    draw.text(((W - meta_w) / 2, 800 + 22), meta, font=meta_font, fill="#aeb4c4")
    hint_font = _font(22)
    hint_w = draw.textlength(scan_hint, font=hint_font)
    draw.text(((W - hint_w) / 2, 1370 - 22), scan_hint, font=hint_font, fill="#6f7587")

    out = io.BytesIO()
    card.save(out, "PNG", optimize=True)
    return out.getvalue()
