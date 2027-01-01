"""Paints the pictures of the website on the lobby's laptop into core/ui/website: python tools/build_website.py"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "core/ui/website"
FONT = str(OUT / "fonts/comic_neue_bold.ttf")
rgb = lambda text: np.array([int(text[i:i + 2], 16) for i in (0, 2, 4)], float)
BUTTONS = {"green": "18b818", "pink": "f0289c", "blue": "2468f0", "orange": "f88810", "purple": "8c3cdc", "gray": "c0c0c0"}


def button(name, color, height=48):
    """Three looks of a shiny button with a thick bevel, to be stretched from its middle."""
    for look, light in {"": 1, "_hover": 1.2, "_pressed": .8}.items():
        t = np.linspace(0, 1, height)[:, None, None]
        flat = name == "gray"
        shade = np.ones_like(t) if flat else np.where(t < .5, 1.45 - .7 * t, .85 + .3 * t)
        image = np.repeat(rgb(color) * shade, 32, 1)
        bright, dark = image.min() * 0 + 255, rgb(color) * .4
        if look == "_pressed":
            bright, dark = dark, bright
        for i in range(2 if flat else 4):
            image[i, i:32 - i] = image[i:height - i, i] = bright
            image[height - 1 - i, i:32 - i] = image[i:height - i, 31 - i] = dark
        Image.fromarray(np.clip(image * light, 0, 255).astype(np.uint8)).save(OUT / f"button_{name}{look}.png")


def stars(size=192):
    """The night sky behind every page. It tiles."""
    rng = np.random.default_rng(2)
    image = np.zeros((size, size, 3), np.uint8) + np.array([4, 2, 44], np.uint8)
    for i in range(70):
        x, y = rng.integers(3, size - 3, 2)
        color = [(255, 255, 255), (255, 240, 120), (130, 220, 255), (255, 150, 230)][rng.integers(0, 4)]
        image[y, x] = color
        if i < 9:
            for d in (1, 2):
                image[y - d, x] = image[y + d, x] = image[y, x - d] = image[y, x + d] = np.array(color) // d
    Image.fromarray(image).save(OUT / "stars.png")


def construction(size=48, height=20):
    y, x = np.mgrid[:height, :size]
    Image.fromarray(np.where((((x + y) // 12) % 2 == 0)[..., None], [255, 208, 0], [16, 16, 16]).astype(np.uint8)).save(OUT / "construction.png")


def rainbow(width=512, height=8):
    image = Image.new("HSV", (width, height))
    image.putdata([(x * 256 // width, 230, 255) for _ in range(height) for x in range(width)])
    image.convert("RGB").save(OUT / "rainbow.png")


def burst(size=96):
    """The "NEW!" sticker."""
    image = Image.new("RGBA", (size, size))
    d = ImageDraw.Draw(image)
    d.fontmode = "1"
    a = np.linspace(0, 2 * np.pi, 33)[:-1]
    for grow, color in ((1, "#a00000"), (.9, "#ffee00")):
        r = np.where(np.arange(32) % 2, .34, .49) * size * grow
        d.polygon([(size / 2 + q * np.cos(b), size / 2 + q * np.sin(b)) for q, b in zip(r, a)], fill=color)
    text = Image.new("RGBA", (size, size))
    t = ImageDraw.Draw(text)
    t.fontmode = "1"
    t.text((size / 2, size / 2), "NEW!", "#e00000", ImageFont.truetype(FONT, 27), "mm")
    image.alpha_composite(text.rotate(12))
    image.save(OUT / "new.png")


def title_bar(height=30):
    t = np.linspace(0, 1, height)[:, None, None]
    image = np.repeat(rgb("0a50d8") + (rgb("3c96ff") - rgb("0a50d8")) * np.abs(1 - 2 * t) ** 3, 8, 1)
    Image.fromarray(image.astype(np.uint8)).save(OUT / "title_bar.png")


if __name__ == "__main__":
    for name, color in BUTTONS.items():
        button(name, color)
    stars(), construction(), rainbow(), burst(), title_bar()
