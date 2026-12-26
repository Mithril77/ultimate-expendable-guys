"""Paints the menu theme's pixel textures into core/ui/theme: python tools/build_ui.py"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "core/ui/theme"
SCALE = 3  # Screen pixels per painted pixel at 720p. The margins in menu_theme.tres count on it.
rgb = lambda text: tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))
# The same ramps as tools/build_props.py.
WOOD = [rgb(c) for c in ["17110f", "271c19", "3a2a24", "4e3a30", "654c3c", "7d604a", "96775b", "b09371"]]
STEEL = [rgb(c) for c in ["16161a", "25272c", "383b41", "4d5157", "656a70", "81868b"]]
CREAM = [rgb(c) for c in ["2a241b", "473d2d", "665842", "857459", "a28f70", "bba888", "cfbea0", "dfd1b7"]]


def write(name, image):
    Image.fromarray(image.repeat(SCALE, 0).repeat(SCALE, 1)).save(OUT / f"{name}.png")


def save_pixels(tones, ramp, extra=()):
    """`tones` index the ramp; -1 is see-through. `extra` holds (x, y, colour)."""
    height, width = tones.shape
    image = np.zeros((height, width, 4), np.uint8)
    for y, x in np.ndindex(height, width):
        if tones[y, x] >= 0:
            image[y, x] = (*ramp[tones[y, x]], 255)
    for x, y, color in extra:
        image[y, x] = (*color, 255)
    return image


def save(name, tones, ramp, extra=()):
    write(name, save_pixels(tones, ramp, extra))


def plank(name, width, base, pressed=False):
    """A nailed board, 16 pixels high, with a chipped outline."""
    rng = np.random.default_rng(width)
    tones = np.full((16, width), base)
    for y in range(3, 13, 3):  # Grain, only broken near the ends as the middle gets stretched.
        tones[y + rng.integers(0, 2), 2:-2] = base - 1
    tones[2, 1:-1] = base - 2 if pressed else base + 2
    tones[12, 1:-1] = base - 1
    tones[13:15, 1:-1] = base + 1 if pressed else base - 2
    if width > 16:
        tones[rng.integers(5, 11), 3:7] = tones[rng.integers(5, 11), -7:-3] = base + 1
    tones[1] = tones[15] = tones[:, 0] = tones[:, -1] = 0
    tones[0] = -1
    for y, x in ((1, 0), (1, -1), (15, 0), (15, -1)):
        tones[y, x] = -1
    if pressed:  # Sunk by a pixel.
        tones[1:] = tones[:-1].copy()
        tones[:2] = -1
    nails = []
    if width > 16:
        for x in (3, width - 5):
            y = 8 if pressed else 7
            nails += [(x, y, STEEL[5]), (x + 1, y, STEEL[4]), (x, y + 1, STEEL[3]), (x + 1, y + 1, STEEL[1])]
    save(name, np.clip(tones, -1, 7), WOOD, nails)


def field():
    tones = np.full((16, 32), 6)
    tones[1:-1, 1:-1][0] = 4
    tones[1:-1, 1] = 5
    tones[-2, 1:-1] = 7
    tones[0] = tones[-1] = tones[:, 0] = tones[:, -1] = 0
    save("field", tones, CREAM)


def panel():
    """A dark board in a wooden frame with iron corners."""
    n = 40
    edge = np.minimum.reduce([*np.meshgrid(np.arange(n), np.arange(n)), *np.meshgrid(np.arange(n)[::-1], np.arange(n)[::-1])])
    tones = np.array([0, 5, 4, 4, 3, 0])[np.minimum(edge, 5)]
    tones[edge > 5] = 1
    iron = []
    for y, x in np.ndindex(n, n):
        across, down = min(x, n - 1 - x), min(y, n - 1 - y)
        if edge[y, x] < 5 and across + down < 12:
            tone = 0 if edge[y, x] == 0 or across + down == 11 else 4 if edge[y, x] == 1 else 2 if edge[y, x] == 4 else 3
            iron.append((x, y, STEEL[5] if (across, down) == (3, 3) else STEEL[tone]))
    save("panel", tones, WOOD, iron)


def logo(lines, size=33, step=30):
    """The game's name, painted at the same pixel size as the rest of the menu."""
    font = ImageFont.truetype(str(OUT / "fonts/pirata_one.ttf"), size)
    mask = Image.new("1", (180, step * len(lines) + 16))
    draw = ImageDraw.Draw(mask)
    draw.fontmode = "1"
    for i, line in enumerate(lines):
        draw.text((3, i * step), line, font=font, fill=1)
    ink = np.array(mask)
    rows, columns = np.where(ink.any(1))[0], np.where(ink.any(0))[0]
    ink = np.pad(ink[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1], ((2, 4), (2, 2)))
    outline = np.zeros_like(ink)
    for y, x in np.ndindex(5, 3):  # Thicker below, as a shadow.
        outline |= np.roll(ink, (y - 1, x - 1), (0, 1))
    tones = np.where(outline, 0, -1)
    tones[ink] = 6
    tones[ink & ~np.roll(ink, 1, 0)] = 7
    tones[ink & ~np.roll(ink, -1, 0)] = 4
    save("logo", tones, CREAM)


def scroll():
    """Worn paper with torn sides, and the rod it rolls up on."""
    rng = np.random.default_rng(7)
    height, width = 192, 340
    y, x = np.mgrid[:height, :width]
    stains = sum(np.sin(x / a + p) * np.sin(y / b + q) for a, b, p, q in ((37, 23, 1, 2), (17, 29, 4, 0), (61, 41, 2, 5)))
    tones = np.where(stains > 1.5, 6, 7)
    left, right = (np.repeat(rng.integers(0, 3, height // 3), 3) for _ in range(2))
    from_edge = np.minimum(x - left[:, None], width - 1 - right[:, None] - x)
    tones[from_edge < 7] = 6
    tones[(from_edge < 4) | ((from_edge < 7) & ((x + y) % 4 == 0))] = 5
    tones[from_edge == 0] = 2
    tones[from_edge < 0] = -1
    for _ in range(90):  # Fibres.
        fy, fx = rng.integers(0, height), rng.integers(12, width - 20)
        tones[fy, fx:fx + rng.integers(2, 7)] = 6
    save("scroll_paper", tones, CREAM)

    n = 368
    rod = np.full((15, n), -1)
    rod[:, 10:-10] = np.array([0, 5, 6, 7, 7, 6, 6, 5, 5, 4, 4, 3, 3, 2, 0])[:, None]
    rod[4, 14:-14:9] = rod[8, 18:-18:13] = 4
    rod[:, [10, -11]] = 0
    paper = save_pixels(rod, CREAM)
    knob = np.full((15, 10), -1)
    knob[3:12, 6:] = np.array([0, 5, 6, 5, 4, 4, 3, 2, 0])[:, None]
    knob[2:13, 1:6] = np.array([0, 5, 6, 6, 5, 4, 4, 3, 3, 2, 0])[:, None]
    knob[3:12, [0, 5]] = 0
    knob[2, 1] = knob[12, 1] = -1
    wood = save_pixels(np.hstack([knob, np.full((15, n - 20), -1), knob[:, ::-1]]), WOOD)
    write("scroll_rod", np.where(wood[..., 3:] > 0, wood, paper))


def score_block(name, color, symbol):
    """A point on the scoreboard, as if inked and coloured in by hand. Two versions, side by side."""
    ink = (42, 29, 23)
    rng = np.random.default_rng(len(name))
    image = np.zeros((12, 16, 4), np.uint8)
    for version in range(2):
        for y, x in np.ndindex(12, 8):
            edge = x in (0, 7) or y in (0, 11)
            if edge and (x in (0, 7)) and (y in (0, 11)):
                continue  # Rounded corners.
            stroke = (x + y + version) % 4 == 0  # Slanted pencil strokes.
            shade = 0.82 if stroke else 1.12 if y < 4 else 1.0
            image[y, x + 8 * version] = (*ink, 255) if edge else (*(min(255, int(c * shade)) for c in color), 255)
        for y, row in enumerate(symbol):
            for x, dot in enumerate(row):
                if dot == "#":
                    image[y + 3 + version % 2, x + 1 + 8 * version] = (*(int(c * 0.55) for c in color), 255)
        gap = rng.integers(2, 9)  # The pen skipped here.
        image[gap, 7 * version + 8 * version, :3] = (102, 88, 66)
    write("score_" + name, image)


for size, suffix in ((48, ""), (16, "_small")):
    plank("button" + suffix, size, 4)
    plank("button_hover" + suffix, size, 5)
    plank("button_pressed" + suffix, size, 3, True)
plank("button_disabled", 48, 2)
field()
panel()
logo(["Ultimate", "Expendable", "Guys"])
scroll()
score_block("finish", rgb("6fa552"), [".##...", ".####.", ".####.", ".##...", ".#....", ".#...."])
score_block("first", rgb("e3ad35"), ["..##..", ".###..", "..##..", "..##..", "..##..", ".####."])
score_block("post_mortem", rgb("9a86b8"), [".####.", "######", "#.##.#", "######", ".####.", ".#..#."])
score_block("kill", rgb("c04c3a"), ["#....#", "##..##", "..##..", "..##..", "##..##", "#....#"])
score_block("win", rgb("5b8fb5"), ["......", "#.##.#", "######", "######", "######", "......"])
score_block("pig", rgb("e39a9c"), ["#....#", ".####.", "######", "#.##.#", "######", ".####."])
