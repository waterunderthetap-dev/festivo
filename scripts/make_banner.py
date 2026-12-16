"""Баннер для бота: рисуется кодом, без внешних сервисов и картинок из интернета.

Запуск:  python -m scripts.make_banner
Результат: assets/banner.png (1280x640, тёмный градиент, золотая линия, крупный заголовок).
"""
from __future__ import annotations

import pathlib

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "banner.png"

W, H = 1280, 640
FONT_DIRS = [
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/truetype/liberation",
    "/usr/share/fonts/dejavu",
]
BG_TOP = (9, 13, 28)
BG_BOTTOM = (23, 32, 74)
GOLD = (240, 199, 108)
BLUE = (10, 132, 255)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    names = ["DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"] if bold else ["DejaVuSans.ttf", "LiberationSans-Regular.ttf"]
    for folder in FONT_DIRS:
        for name in names:
            path = pathlib.Path(folder) / name
            if path.exists():
                return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def gradient() -> Image.Image:
    image = Image.new("RGB", (W, H), BG_TOP)
    draw = ImageDraw.Draw(image)
    for y in range(H):
        k = y / (H - 1)
        # мягкая кривая, чтобы низ не «выцветал» слишком рано
        k = k ** 0.85
        color = tuple(int(BG_TOP[i] + (BG_BOTTOM[i] - BG_TOP[i]) * k) for i in range(3))
        draw.line([(0, y), (W, y)], fill=color)
    return image


def glow(image: Image.Image, center: tuple[int, int], radius: int, color: tuple[int, int, int], strength: int) -> None:
    """Мягкое световое пятно: рисуем отдельный слой и размываем."""
    layer = Image.new("RGB", (W, H), (0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.ellipse(
        [center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius],
        fill=tuple(int(c * strength / 100) for c in color),
    )
    layer = layer.filter(ImageFilter.GaussianBlur(radius // 2))
    image.paste(Image.blend(image, Image.blend(image, layer, 0.55), 0.55))


def main() -> None:
    image = gradient()
    glow(image, (170, 120), 320, BLUE, 85)
    glow(image, (1120, 560), 360, GOLD, 45)

    draw = ImageDraw.Draw(image)

    # тонкая золотая линия и «билетные» насечки по краям
    draw.line([(72, 96), (W - 72, 96)], fill=(255, 255, 255, 40), width=1)
    draw.line([(72, H - 96), (W - 72, H - 96)], fill=(255, 255, 255, 30), width=1)

    title_font = font(104, bold=True)
    sub_font = font(40)
    tag_font = font(30, bold=True)
    small_font = font(26)

    # надзаголовок-таблетка
    chip = "БИЛЕТЫ В TELEGRAM"
    chip_w = int(draw.textlength(chip, font=tag_font))
    draw.rounded_rectangle([72, 140, 72 + chip_w + 52, 194], radius=27, fill=(240, 199, 108))
    draw.text((72 + 26, 152), chip, font=tag_font, fill=(12, 16, 30))

    draw.text((72, 228), "ЗОЛОТАЯ", font=title_font, fill=(255, 255, 255))
    draw.text((72, 336), "МОЛОДЁЖЬ", font=title_font, fill=GOLD)

    draw.text((74, 470), "Фестивали и концерты Ташкента и Самарканда", font=sub_font, fill=(206, 214, 235))

    # нижняя строка: группа и адрес бота
    draw.text((74, H - 74), "@zalatie  ·  t.me/zalatie_bot", font=small_font, fill=(150, 162, 190))

    # аккуратный блик по диагонали, чтобы полотно не выглядело плоским
    sheen = Image.new("RGB", (W, H), (0, 0, 0))
    sdraw = ImageDraw.Draw(sheen)
    sdraw.polygon([(820, 0), (1010, 0), (620, H), (430, H)], fill=(60, 84, 150))
    sheen = sheen.filter(ImageFilter.GaussianBlur(90))
    image.paste(Image.blend(image, sheen, 0.16))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    image.save(OUT, "PNG", optimize=True)
    print(f"готово: {OUT} ({image.width}x{image.height})")


if __name__ == "__main__":
    main()
