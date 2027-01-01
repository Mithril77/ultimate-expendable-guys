"""Paints the Zombie's skin, his and hers, and the pictures of the Infected status.

Run after tools/build_undergarments.py: python3 tools/build_zombie.py
The skin is the plain one in rotten greens, with a few broad darker patches and sores, and a bloody mouth.
"""
from pathlib import Path

import numpy as np
from PIL import Image

CONTENT = Path(__file__).resolve().parent.parent / "content"
FLESH = ["373b31", "545a49", "787f67", "90967b"]  # Dark to light, in place of the four tones of skin.
SORE = ["3d1f22", "5d2e2c"]
BRIGHT = [95, 120, 148, 165]  # About how light those four are.
BLOOD = {"d": "2a0808", "b": "520e0f", "r": "701815"}
MOUTH = """
....b.bb...b.
..bbrbbrbbb..
.bbddddddbrb.
.brbrrbrbbbb.
..bbbrbbrb...
..b.brb.bb...
..b..rb..b...
.....b...b...
"""  # The third row is on the lips.
LIPS = {"skin": (472, 142), "skin_her": (471, 235)}  # Where the middle of those is in the texture.
rgb = lambda c: np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)])


def lumps(shape, size, rng):
    """Smooth noise from 0 to 1, in steps of two pixels."""
    small = Image.fromarray((rng.random((shape[0] // size + 2, shape[1] // size + 2)) * 255).astype(np.uint8))
    large = np.asarray(small.resize(((shape[1] // size + 2) * size // 2, (shape[0] // size + 2) * size // 2), Image.BICUBIC)) / 255
    return large.repeat(2, 0).repeat(2, 1)[:shape[0], :shape[1]]


for name, seed in (("skin", 5), ("skin_her", 6)):
    own = np.asarray(Image.open(CONTENT / f"cosmetics/skin/{name}.png").convert("RGB")).astype(int)
    rng = np.random.default_rng(seed)
    light = own.mean(2)
    tone = np.abs(light[..., None] - BRIGHT).argmin(2)
    tone = np.maximum(tone - (lumps(light.shape, 22, rng) > .64), 0)
    image = np.stack([rgb(c) for c in FLESH])[tone]
    sore = lumps(light.shape, 14, rng)
    image[sore > .86] = rgb(SORE[1])
    image[sore > .92] = rgb(SORE[0])
    column, row = LIPS[name]
    for down, line in enumerate(MOUTH.split()):
        for across, key in enumerate(line):
            if key != ".":
                image[row - 2 + down, column - 6 + across] = rgb(BLOOD[key])
    image[light < 4] = 0  # Nothing is there.
    Image.fromarray(image.astype(np.uint8)).save(CONTENT / f"items/zombie/zombie{name.removeprefix('skin')}.png")

INK = {".": (0, 0, 0, 0), "#": (20, 17, 15, 255), "g": (122, 141, 98, 255), "d": (78, 96, 62, 255), "r": (150, 40, 38, 255), "w": (216, 223, 160, 255), "t": (226, 222, 200, 255)}
ICON = """
................
....########....
...#gggggrrg#...
..#ggggggrrrg#..
.#ggggggggrrgg#.
.#gg###ggg##gg#.
.#g#####g####g#.
.#g##w##g#w##g#.
.#g#####gg##gg#.
.#dg###g#ggggd#.
.#dgggg##ggggd#.
..#d########d#..
..#d#t#t##t#d#..
..#dg#r#rr#gd#..
...#ddrddrdd#...
....########....
"""
SPRITE = """
..rr....
.rrrr...
.rrrr.g.
..rr.ggg
......g.
.gg.....
gggg.r..
.gg.....
"""
for name, drawing in (("icon", ICON), ("sprite", SPRITE)):
    image = np.array([[INK[c] for c in line] for line in drawing.split()], np.uint8)
    Image.fromarray(image).save(CONTENT / f"statuses/infected/{name}.png")
