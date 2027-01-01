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
GREEN = [rgb(c) for c in ["12280f", "1f4518", "2f6a22", "43902d", "5cb23c", "86d158", "c9f29a"]]
RED = [rgb(c) for c in ["2e0c0c", "541413", "821d1a", "b02a22", "d1402f", "ea6a4c", "ffb592"]]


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


def health_bar():
    """The frame, 86 x 14, and what fills the 80 x 8 inside it: ten notches of 8 pixels, green or, when low, red."""
    tones = np.full((14, 86), 4)
    tones[1, 1:-1], tones[12, 1:-1] = 6, 2
    tones[:, 0] = tones[:, -1] = tones[0] = tones[-1] = 0
    tones[2:12, 2:-2] = 0
    tones[3:11, 3:-3] = 1
    for x in range(10, 83, 8):  # Empty notches still show.
        tones[3:11, x] = 0
    tones[[0, 0, -1, -1], [0, -1, 0, -1]] = -1
    steel = []
    for left in (0, 81):  # A steel cap on each end.
        for y in range(1, 13):
            for x in range(1, 4):
                if x + left < 85 and (y < 3 or y > 10 or (x < 3 if left == 0 else x > 1)):
                    steel.append((x + left, y, STEEL[5 if y == 1 else 1 if y == 12 else 3 if y > 6 else 4]))
    save("health_frame", tones, WOOD, steel)
    fill = np.repeat([4, 5, 3, 3, 3, 2, 2, 1], 80).reshape(8, 80)
    fill[:, 7::8] = np.maximum(fill[:, 7::8] - 2, 0)
    fill[1, 1::8] = 6  # A glint on each notch.
    save("health_fill", fill, GREEN)
    save("health_fill_low", fill, RED)


def score_block(name, color, symbol):
    """Points on the scoreboard, as if inked and coloured in by hand. Side by side: a block for
    its two ends, a middle that repeats to make it wider, and the symbol."""
    edge = tuple(int(c * 0.5) for c in color)
    image = np.zeros((12, 24, 4), np.uint8)
    for y, x in np.ndindex(12, 16):
        dx = min(x, 7 - x) if x < 8 else 8  # From the block's sides; the middle has none.
        dy = min(y, 11 - y)
        if dx + dy < 1:
            continue  # Rounded corners.
        shade = 0.82 if (x + y) % 4 == 0 else 1.12 if y < 4 else 1.0  # Slanted pencil strokes.
        image[y, x] = (*edge, 255) if dx == 0 or dy == 0 or (dx, dy) == (1, 1) else (*(min(255, int(c * shade)) for c in color), 255)
    for y, row in enumerate(symbol):
        for x, dot in enumerate(row):
            if dot == "#":
                image[y + 3, x + 17] = (*(int(c * 0.55) for c in color), 255)
    write("score_" + name, image)


def tape_player():
    """The front of the lobby's tape player for its menu, laid out like the model in tools/build_maps.py. Its displays are left dark;
    TapeMenu knows where they are."""
    wide, high = 420, 232  # The box is the left 400; the rest is for the aerial.
    rng = np.random.default_rng(5)
    image = Image.new("RGBA", (wide, high))
    d = ImageDraw.Draw(image)
    black, *steel = [rgb("0b0b0d"), *STEEL]
    def slab(box, fill, light, dark, cut=1):
        """A block with its corners cut, lit from above."""
        x0, y0, x1, y1 = box
        for i in range(cut + 1):
            d.rectangle((x0 + cut - i, y0 + i, x1 - cut + i, y1 - i), fill=fill)
        d.line((x0 + cut, y0, x1 - cut, y0), fill=light)
        d.line((x0 + cut, y1, x1 - cut, y1), fill=dark)
    d.line((385, 26, 414, 3), fill=steel[3], width=2)  # The aerial.
    d.rectangle((412, 1, 416, 4), fill=steel[4])
    for x in (34, 356):  # The handle.
        slab((x, 4, x + 9, 24), steel[1], steel[2], black)
    slab((26, 0, 373, 9), black, black, black, 2)
    slab((27, 1, 372, 8), steel[1], steel[3], steel[0], 1)
    slab((142, 14, 257, 20), steel[1], steel[2], steel[0], 3)  # The CD lid, behind the row of keys.
    for i in range(6):
        ramp = RED[2:5] if i == 0 else steel[2:5]
        slab((104 + i * 19, 16, 120 + i * 19, 24), ramp[0], ramp[2], black)
    for x in (52, 324):
        d.rectangle((x, 226, x + 24, 231), fill=black)
    slab((0, 26, 399, 222), black, black, black, 2)  # The ends, a step behind the front.
    slab((1, 27, 398, 221), steel[0], steel[1], black, 2)
    slab((7, 21, 392, 227), black, black, black, 2)
    slab((8, 22, 391, 226), steel[0], steel[2], black, 2)
    for _ in range(110):  # Scuffs.
        x, y = rng.integers(12, 384), rng.integers(26, 222)
        d.line((x, y, x + rng.integers(0, 3), y), fill=steel[1])
    def window(x0, y0, x1, y1):
        d.rectangle((x0 - 3, y0 - 3, x1 + 3, y1 + 3), fill=steel[2])
        d.line((x0 - 3, y0 - 3, x1 + 3, y0 - 3), fill=steel[4])
        d.line((x0 - 3, y1 + 3, x1 + 3, y1 + 3), fill=steel[0])
        d.rectangle((x0 - 1, y0 - 1, x1 + 1, y1 + 1), fill=black)
    window(20, 31, 379, 74)
    window(137, 112, 262, 207)
    def ring(x, y, r, fill, light=None):
        """Eight-sided, like the model's. Its upper edges catch the light."""
        points = [(x + a * r, y + b * r) for a, b in ((.42, -1), (1, -.42), (1, .42), (.42, 1), (-.42, 1), (-1, .42), (-1, -.42), (-.42, -1))]
        d.polygon(points, fill=fill)
        if light:
            d.line([points[6], points[7], points[0], points[1]], fill=light)
    for x in (71, 328):  # One big speaker a side.
        ring(x, 153, 58, black)
        ring(x, 153, 56, steel[1], steel[3])
        ring(x, 153, 47, black)
        ring(x, 153, 45, steel[0])
        ring(x, 153, 38, black, steel[1])
        ring(x, 153, 32, steel[0], steel[2])
        ring(x, 153, 16, black)
        ring(x, 153, 14, steel[1], steel[3])
        ring(x, 153, 6, steel[2], steel[4])
        for a, b in ((-.72, -.72), (.72, -.72), (-.72, .72), (.72, .72)):  # Screws.
            d.rectangle((x + a * 51, 153 + b * 51, x + a * 51 + 1, 154 + b * 51), fill=steel[4])
    for x in (172, 200, 228):  # The knobs under the door.
        ring(x, 218, 6, black)
        ring(x, 217, 5, steel[3], steel[5])
    write("tape_player", np.array(image))
    for name, base, sunk in (("tape_key", 2, False), ("tape_key_hover", 3, False), ("tape_key_pressed", 1, True)):
        key = Image.new("RGBA", (12, 12))
        d = ImageDraw.Draw(key)
        d.rectangle((0, 0, 11, 11), fill=black)
        d.rectangle((1, 1, 10, 10 if sunk else 8), fill=steel[base])
        d.line((1, 1, 10, 1), fill=steel[base - 1 if sunk else base + 2])
        if not sunk:
            d.line((1, 9, 10, 9), fill=steel[base - 1])
            d.line((1, 10, 10, 10), fill=steel[0])
        write(name, np.array(key))


for size, suffix in ((48, ""), (16, "_small")):
    plank("button" + suffix, size, 4)
    plank("button_hover" + suffix, size, 5)
    plank("button_pressed" + suffix, size, 3, True)
plank("button_disabled", 48, 2)
field()
panel()
logo(["Ultimate", "Expendable", "Guys"])
scroll()
health_bar()
score_block("finish", rgb("6fa552"), [".##...", ".####.", ".####.", ".##...", ".#....", ".#...."])
score_block("first", rgb("e3ad35"), ["..##..", ".###..", "..##..", "..##..", "..##..", ".####."])
score_block("tricks", rgb("4f9f97"), ["......", "#....#", "######", ".####.", ".#..#.", "......"])
score_block("post_mortem", rgb("9a86b8"), [".####.", "######", "#.##.#", "######", ".####.", ".#..#."])
score_block("kill", rgb("c04c3a"), ["#....#", "##..##", "..##..", "..##..", "##..##", "#....#"])
score_block("win", rgb("5b8fb5"), ["......", "#.##.#", "######", "######", "######", "......"])
score_block("pig", rgb("e39a9c"), ["#....#", ".####.", "######", "#.##.#", "######", ".####."])
score_block("pony", rgb("a8764a"), ["...#..", "..###.", ".##.##", "######", "#..###", "..###."])
score_block("princess", rgb("b5607a"), ["..##..", "..##..", ".####.", ".####.", "######", "######"])
tape_player()
