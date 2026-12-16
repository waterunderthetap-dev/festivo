"""Картинка билета с QR: рисуется ботом сам, без внешних сервисов.

Раскладка идёт сверху вниз потоком: каждая строка занимает свою высоту,
поэтому текст, QR и подписи не наезжают друг на друга ни при каком языке.
"""
from __future__ import annotations

import io
import textwrap
from pathlib import Path

import segno
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
W = 900
PAD = 60
HEADER_H = 460
QR_SIZE = 420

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
    return Image.new("RGB", (1280, 720), "#1c4fd8")


def _wrap(text: str, font, width: int, limit: int) -> list[str]:
    """Перенос по реальной ширине шрифта, а не по числу символов."""
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        probe = f"{current} {word}".strip()
        if _text_width(probe, font) <= width or not current:
            current = probe
        else:
            lines.append(current)
            current = word
        if len(lines) == limit:
            break
    if current and len(lines) < limit:
        lines.append(current)
    if lines and len(lines) == limit and words:
        # обрезаем длинный хвост многоточием, чтобы строка не вылезала за поля
        last = lines[-1]
        while _text_width(f"{last}…", font) > width and len(last) > 1:
            last = last[:-1]
        lines[-1] = f"{last}…" if _text_width(f"{last}…", font) <= width else last
    return lines


def _text_width(text: str, font) -> int:
    probe = Image.new("RGB", (10, 10))
    return int(ImageDraw.Draw(probe).textlength(text, font=font))


def _text_height(font) -> int:
    probe = Image.new("RGB", (10, 10))
    box = ImageDraw.Draw(probe).textbbox((0, 0), "Ай", font=font)
    return box[3] - box[1]


def layout(*, title: str, date_text: str, place: str, qty: int, buyer: str, code: str, qty_label: str, scan_hint: str) -> dict:
    """Считает полосы карточки сверху вниз. Тест проверяет, что они не пересекаются."""
    f_title, f_date, f_place = _font(60, True), _font(30, True), _font(28)
    f_code, f_meta, f_hint = _font(36, True), _font(26), _font(24)

    title_lines = _wrap(title, f_title, W - PAD * 2, 3)
    place_lines = _wrap(place, f_place, W - PAD * 2, 2)
    line_h = _text_height(f_title) + 14

    bands: list[tuple[str, int, int]] = []
    y = HEADER_H
    bands.append(("title", y, y + len(title_lines) * line_h))
    y += len(title_lines) * line_h + 18

    bands.append(("date", y, y + _text_height(f_date) + 10))
    y += _text_height(f_date) + 26

    if place_lines:
        bands.append(("place", y, y + len(place_lines) * (_text_height(f_place) + 8)))
        y += len(place_lines) * (_text_height(f_place) + 8)
    y += 34

    bands.append(("perforation", y, y + 24))
    y += 24 + 34

    meta = f"{qty} {qty_label}  ·  {buyer}"
    meta = meta if _text_width(meta, f_meta) <= W - PAD * 2 else _wrap(meta, f_meta, W - PAD * 2, 1)[0]
    bands.append(("meta", y, y + _text_height(f_meta)))
    y += _text_height(f_meta) + 30

    bands.append(("qr", y, y + QR_SIZE + 40))
    y += QR_SIZE + 40 + 28

    bands.append(("code", y, y + _text_height(f_code)))
    y += _text_height(f_code) + 16

    bands.append(("hint", y, y + _text_height(f_hint)))
    y += _text_height(f_hint) + PAD

    return {
        "height": y,
        "bands": bands,
        "title_lines": title_lines,
        "place_lines": place_lines,
        "meta": meta,
        "fonts": (f_title, f_date, f_place, f_code, f_meta, f_hint),
        "line_h": line_h,
    }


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
    plan = layout(title=title, date_text=date_text, place=place, qty=qty, buyer=buyer,
                  code=code, qty_label=qty_label, scan_hint=scan_hint)
    f_title, f_date, f_place, f_code, f_meta, f_hint = plan["fonts"]
    tops = {name: top for name, top, _ in plan["bands"]}
    H = plan["height"]

    card = Image.new("RGB", (W, H), "#0b0b14")
    draw = ImageDraw.Draw(card)

    # шапка: обложка с плавным затемнением к низу
    cover_img = _cover(cover)
    ratio = W / cover_img.width
    cover_img = cover_img.resize((W, max(1, int(cover_img.height * ratio))))
    top = cover_img.crop((0, 0, W, HEADER_H))
    fade = Image.new("L", (W, HEADER_H))
    fade_px = fade.load()
    for y in range(HEADER_H):
        alpha = int(255 * max(0.0, (y - HEADER_H * 0.5) / (HEADER_H * 0.5))) if y > HEADER_H * 0.5 else 0
        for x in range(W):
            fade_px[x, y] = alpha
    card.paste(Image.composite(Image.new("RGB", (W, HEADER_H), "#0b0b14"), top, fade), (0, 0))

    y = tops["title"]
    for line in plan["title_lines"]:
        draw.text((PAD, y), line, font=f_title, fill="#ffffff")
        y += plan["line_h"]
    draw.text((PAD, tops["date"]), date_text, font=f_date, fill="#4da3ff")
    y = tops["place"] if "place" in tops else tops["date"]
    for line in plan["place_lines"]:
        draw.text((PAD, y), line, font=f_place, fill="#aeb4c4")
        y += _text_height(f_place) + 8

    # перфорация: пунктир по центру полосы
    perf = tops["perforation"] + 12
    for x in range(PAD, W - PAD, 26):
        draw.ellipse((x, perf - 5, x + 10, perf + 5), fill="#1a1b2b")
    draw.ellipse((-34, perf - 30, 26, perf + 30), fill="#000000")
    draw.ellipse((W - 26, perf - 30, W + 34, perf + 30), fill="#000000")

    # подпись «сколько мест и кто» ровно над QR
    meta = plan["meta"]
    draw.text(((W - _text_width(meta, f_meta)) / 2, tops["meta"]), meta, font=f_meta, fill="#aeb4c4")

    # QR на белой плашке, по центру, своей полосой
    qr = segno.make(code, error="m")
    buffer = io.BytesIO()
    qr.save(buffer, kind="png", scale=12, border=0, dark="#0a0a14", light="#ffffff")
    qr_img = Image.open(buffer).convert("RGB").resize((QR_SIZE, QR_SIZE), Image.NEAREST)
    plate = Image.new("RGB", (QR_SIZE + 40, QR_SIZE + 40), "#ffffff")
    plate.paste(qr_img, (20, 20))
    card.paste(plate, ((W - plate.width) // 2, tops["qr"]))

    draw.text(((W - _text_width(code, f_code)) / 2, tops["code"]), code, font=f_code, fill="#ffffff")
    draw.text(((W - _text_width(scan_hint, f_hint)) / 2, tops["hint"]), scan_hint, font=f_hint, fill="#6f7587")

    out = io.BytesIO()
    card.save(out, "PNG", optimize=True)
    return out.getvalue()
