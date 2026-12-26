"""Builds the faces: makeup, scars and face paint, as textures that hold only the paint, laid out like the body's own.

Run after changing the female's body: python tools/build_faces.py
Saves content/cosmetics_female/<id>/<id>.png, then <id>_1.png and so on for other colours, and def.tres.
"""
from pathlib import Path

import numpy as np
from PIL import Image

import build_character as body
import build_character_female as female

CONTENT = Path(__file__).resolve().parent.parent / "content" / "cosmetics_female"
# Each map is a face in the texture's own pixels. The number is the row that it starts at: the eyes are rows 200 to 196,
# the mouth 190 and 189. A map of 10 columns is the right half, from the centre line out. One of 19 is a whole face.
# Letters are colours, and how much each covers. As the eyes keep the colour that the player chose, maps leave irises alone.
MAKEUP = (202, """
...tttttt.
...ssssssl
.........l
..........
..........
..........
..........
......bbb.
.....bbbb.
......bb..
..........
qq........
MMM.......
qqq.......
""")
GOTH = (202, """
...tttttt.
..sssssssl
..l......l
..l......l
..s.....sl
..s.....s.
...s...ss.
....sss...
.....t....
..........
..........
qq........
MMM.......
qqq.......
""")
FRECKLES = (196, """
.f.......g.......f.
..g.f..f...f.g..f..
.f..g.f..g..f..g.f.
...f...g...g..f....
""")
SCAR = (209, """
............e......
............ce.....
............ce.....
.............ce....
.............ce....
.............ce....
.............ce....
..............ce...
..............ce...
...................
...................
...................
...................
...................
................ce.
................ce.
................cc.
.................ce
......ce.........ce
......ce...........
......ec...........
.......e...........
""")
WAR_PAINT = (202, """
.xx.xxx.xx
xxxxxxxxxx
xxx......x
xxx......x
xxx.....xx
xxx.....xx
xxxx...xxx
xx.xxxxx.x
""")
CAT_EYES = (201, """
.........l
.........l
...y...y..
...y...yl.
..ly.p.y..
.....p....
""")
RED, ROSE, PLUM = ("b3141f", "6f0c14", "8a5638", "b8463a"), ("c9486a", "7a2238", "c98088", "d4606a"), ("7f2b62", "431433", "7a4a8c", "a8466e")
PALETTES = {
    "makeup": [{"q": (lip, 1), "M": (mouth, 1), "s": (shadow, .75), "t": (shadow, .4), "l": ("2a1a1a", 1), "b": (blush, .35)} for lip, mouth, shadow, blush in (ROSE, RED, PLUM)],
    "goth": [{"q": (lip, 1), "M": (mouth, 1), "s": (shadow, .85), "t": (shadow, .45), "l": ("120f14", 1)} for lip, mouth, shadow in (("1d181f", "0c0a0d", "2b2530"), ("5e1019", "2e070c", "5a1b23"), ("3c2660", "1d1130", "46306b"))],
    "freckles": [{"f": ("8a4a30", .55), "g": ("8a4a30", .35)}],
    "scar": [{"c": ("f0c4b0", .9), "e": ("9a4a40", .8)}],
    "war_paint": [{"x": (color, .92)} for color in ("2f5f9e", "a3262a", "1d1b1d", "ddd8cf")],
    "cat_eyes": [{"l": ("33201d", 1), "y": ("d3cf7c", .7), "p": ("16202e", 1)}],
}
# The map, the name, whether it is uncommon, whether it covers the eyelids, and the letter that stands for each colour.
FACES = {
    "makeup": (MAKEUP, "Makeup", 0, False, "q"), "goth": (GOTH, "Goth", 0, True, "s"), "freckles": (FRECKLES, "Freckles", 0, False, "f"),
    "scar": (SCAR, "Scar", 0, False, "e"), "war_paint": (WAR_PAINT, "War Paint", 1, True, "x"), "cat_eyes": (CAT_EYES, "Cat Eyes", 1, False, "y"),
}


def painter(face, palette, alpha):
    top, text = face
    rows = text.split()

    def paint(p, n, soft, _):
        """The colours, or how much they cover."""
        across, down = np.floor(p[:, 0] * female.DENSITY + .5).astype(int), top - np.floor(p[:, 2] * female.DENSITY + .5).astype(int)
        across = across + 9 if len(rows[0]) == 19 else np.abs(across)
        result = np.zeros((len(p), 3))
        for i in np.where((n[:, 1] > .25) & (down >= 0) & (down < len(rows)) & (across >= 0) & (across < len(rows[0])))[0]:
            if (key := rows[down[i]][across[i]]) != ".":
                color, cover = palette[key]
                result[i] = cover * 255 if alpha else [int(color[k:k + 2], 16) for k in (0, 2, 4)]
        return result

    return paint


layout = []
cups = [i % len(body.faces) in female.cups for i in range(len(body.faces) * 2)]
body.eye_marks = female.eye_marks
body.unwrap = lambda corners, polygons, _: layout.extend((corners, polygons, cups)) or female.unwrap(corners, polygons, cups, female.paint)
body.build()
for name, (face, title, rarity, lids, main) in FACES.items():
    folder = CONTENT / name
    folder.mkdir(parents=True, exist_ok=True)
    palettes = PALETTES[name]
    for number, palette in enumerate(palettes):
        sheet, cover = (female.unwrap(*layout, painter(face, palette, alpha))[0] for alpha in (False, True))
        Image.fromarray(np.dstack([sheet, cover[:, :, 0]])[::-1]).save(folder / (f"{name}_{number}.png" if number else f"{name}.png"))
    files = [("skin", f"{name}.png")] + [(f"color_{i}", f"{name}_{i}.png") for i in range(1, len(palettes))]
    lines = ['[gd_resource type="Resource" script_class="CosmeticDef" format=3]', "", '[ext_resource type="Script" path="res://core/content/cosmetic_def.gd" id="script"]']
    lines += [f'[ext_resource type="Texture2D" path="res://content/cosmetics_female/{name}/{file}" id="{key}"]' for key, file in files]
    lines += ["", "[resource]", 'script = ExtResource("script")', f'display_name = "{title}"', 'slot = &"face"'] + ["rarity = 1"] * rarity + ['bone = &""', 'skin = ExtResource("skin")'] + ["painted_lids = true"] * lids
    if len(palettes) > 1:
        lines.append("colors = Array[Texture2D]([" + ", ".join(f'ExtResource("{key}")' for key, _ in files[1:]) + "])")
    colors = [[int(palette[main][0][k:k + 2], 16) / 255 for k in (0, 2, 4)] for palette in palettes]
    lines.append("swatches = Array[Color]([" + ", ".join("Color({:.3f}, {:.3f}, {:.3f}, 1)".format(*color) for color in colors) + "])")
    (folder / "def.tres").write_text("\n".join(lines) + "\n")
