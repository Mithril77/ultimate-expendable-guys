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
# After it can come flicks from the corner of the eye: their row, and from where to where they go from back to front, and a letter if not w.
# Letters are colours, and how much each covers. As the eyes keep the colour that the player chose, maps leave irises alone:
# e keeps the eyes clear of "all", the colour of a whole painted face.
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
FRECKLES = (196, """
.f.......g.......f.
..g.f..f...f.g..f..
.f..g.f..g..f..g.f.
...f...g...g..f....
""")
PORCELAIN = (205, """
...hhhh...
.......hh.
....tttt.h
...ssssss.
...ssssss.
...tttttsl
...llllll.
...eeeeel.
...eeeee..
....ttt...
......cccc
.....cbbbb
.....cbbbb
......cbbc
qq.....cc.
MMM.......
gqq.......
qq........
""")
FLUSHED = (196, """
cccccccccc
ccccbbbbbb
cccbbdddbb
ccbbdddddb
..cbbdddb.
qq..cbbbc.
MMM..cc...
gq........
""")
DARK_FEMME = (202, """
......tt..
....tssss.
...sssssll
...llllll.
........l.
........l.
...uuuuu..
..........
..........
..........
..........
qq........
MMM.......
gqq.......
qq........
""", ((200, .064, .080), (201, .058, .066)))
E_GIRL = (202, """
...llllll.
...sssss..
...lllllll
........l.
........ll
........l.
ccc....lll
cccfcbfbbf
cccbfbblbb
..cfbbfllb
..ccbfbbfb
....cbbbc.
MM........
qqq.......
""", ((200, .060, .080), (198, .064, .080)))
RUNNY_MASCARA = (202, """
.llllll.....llllll.
.ssssss.....ssssss.
.llllll.....llllll.
.l...............l.
.l...............l.
.l...............l.
.sl...l.....l...ls.
..sllls.....sllls..
...asa.......assa..
...a.a.......a..a..
...a.b.......a..b..
...a.c.......a..b..
..b...........b.c..
..b...........b....
..c...........b....
..............c....
""")
WAR_PAINT = (204, """
.bb.............b..
abaaaaaaaaaaaaaaaba
aaaaaaaaaaaaaaaaaaa
aaaaaaaaaaaaaaaaaaa
a......aaaaa......a
a......aaaaa......a
aa.....aaaaa.....aa
aa.....aaaaa.....aa
aaa...aaaaaaa...aaa
baaaaaaaaaaaaaaaaab
bab............bbab
.b..............b..
""", ((203, 0.062, .080), (203, 0.046, 0.062, "b"), (202, 0.036, .080), (202, 0.020, 0.036, "b"), (201, 0.050, .080), (201, 0.040, 0.050, "b"), (200, 0.022, .080), (200, 0.004, 0.022, "b"), (199, 0.034, .080), (199, 0.022, 0.034, "b"), (198, 0.014, .080), (198, 0.000, 0.014, "b"), (197, 0.040, .080), (197, 0.020, 0.040, "b"), (196, 0.030, .080), (196, 0.016, 0.030, "b"), (195, 0.052, .080), (195, 0.034, 0.052, "b")))
VALKYRIE_PAINT = (198, """
aa.....aaaaa.....aa
aa.....aaaaa.....aa
aaa...aaaaaaa...aaa
aaaaaaab...baaaaaaa
a.aa.ab.....aa.a.aa
b.a..a......a..a.ab
..a..b......a..a.b.
..b.........a..b...
............b......
""", ((198, .030, .080), (197, .048, .080)))
RED, ROSE = ("b3141f", "6f0c14", "8a5638", "b8463a"), ("c9486a", "7a2238", "c98088", "d4606a")
PALETTES = {
    "makeup": [{"q": (lip, 1), "M": (mouth, 1), "s": (shadow, .75), "t": (shadow, .4), "l": ("2a1a1a", 1), "b": (blush, .35)} for lip, mouth, shadow, blush in (ROSE, RED)],
    "porcelain": [{"all": ("e8dad7", .9), "e": ("", 0), "s": ("d99db0", .95), "t": ("e6c2ca", .95), "c": ("e8b9c4", .95), "b": ("e093a7", .95), "l": ("2a1518", 1), "h": (brow, .85), "q": (lip, 1), "M": (mouth, 1), "g": (gloss, 1)} for lip, mouth, gloss, brow in (("8c0f1f", "3d050d", "cf5468", "a83350"), ("1b181d", "070609", "625c68", "3b2a33"))],
    "flushed": [{"c": ("d6424f", .20), "b": ("d6424f", .36), "d": ("d6424f", .50), "q": ("b5413c", 1), "M": ("742423", 1), "g": ("dc8d82", 1)}],
    "dark_femme": [{"s": ("4a2c30", .80), "t": ("4a2c30", .42), "u": ("a8735e", .96), "l": ("120d10", 1), "w": ("120d10", 1), "q": ("6b0e18", 1), "M": ("2b0408", 1), "g": ("b9535c", 1)}],
    "e_girl": [{"s": (shadow, cover), "l": ("120d10", 1), "w": ("120d10", 1), "c": ("dd5468", .22), "b": ("dd5468", .38), "f": ("93402f", .62), "q": ("c4606a", .9), "M": ("7d343f", 1)}
               for shadow, cover in (("bf896c", 0), ("4fb8a4", .85), ("cf3a3c", .75), ("9a5cb8", .8))],
    "runny_mascara": [{"l": ("120d10", 1), "s": ("1c161c", .45), "a": ("1c161c", .85), "b": ("1c161c", .58), "c": ("1c161c", .3)}],
    "war_paint": [{"a": (color, .94), "w": (color, .94), "b": (color, .5)} for color in ("ab1f2a", "1f4c98")],
    "valkyrie_paint": [{"a": (color, .92), "w": (color, .92), "b": (color, .5)} for color in ("17151a", "9c1f26", "dedad2")],
    "freckles": [{"f": ("8a4a30", .55), "g": ("8a4a30", .35)}],
}
# The map, the name, whether it is uncommon, the letter that stands for each colour, and other lines for def.tres.
FACES = {
    "makeup": (MAKEUP, "Makeup", 0, "q", []),
    "porcelain": (PORCELAIN, "Porcelain", 1, "q", ["lid = Color(0.902, 0.761, 0.792, 1)", "drawn_brows = true"]),
    "flushed": (FLUSHED, "Flushed", 0, "q", []),
    "dark_femme": (DARK_FEMME, "Dark Femme", 1, "q", ["lid = Color(0.478, 0.306, 0.286, 1)", "brow = Color(0.071, 0.055, 0.063, 1)"]),
    "e_girl": (E_GIRL, "E-Girl", 1, "s", ["drawn_brows = true"]),
    "runny_mascara": (RUNNY_MASCARA, "Runny Mascara", 1, "a", ["drawn_brows = true"]),
    "war_paint": (WAR_PAINT, "War Paint", 1, "a", ["painted_lids = true"]),
    "valkyrie_paint": (VALKYRIE_PAINT, "Valkyrie Paint", 1, "a", []),
    "freckles": (FRECKLES, "Freckles", 0, "f", []),
}


def painter(face, palette, alpha):
    top, text, *flicks = face
    rows = text.split()

    def paint(p, n, soft, _):
        """The colours, or how much they cover."""
        across, down = np.floor(p[:, 0] * female.DENSITY + .5).astype(int), top - np.floor(p[:, 2] * female.DENSITY + .5).astype(int)
        across = across + 9 if len(rows[0]) == 19 else np.abs(across)
        result = np.zeros((len(p), 3))
        shade = lambda key: palette[key][1] * 255 if alpha else [int(palette[key][0][k:k + 2] or "0", 16) for k in (0, 2, 4)]
        if "all" in palette:  # From the hairline to the jaw, and back to the ears.
            side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
            result[(z < 1.668) & (side < .088) & (z > 1.430) & (forward > np.interp(z, (1.440, 1.520), (.030, .002)))] = shade("all")
        for i in np.where((n[:, 1] > .25) & (p[:, 1] > .015) & (down >= 0) & (down < len(rows)) & (across >= 0) & (across < len(rows[0])))[0]:
            if (key := rows[down[i]][across[i]]) != ".":
                result[i] = shade(key)
        for level, back, front, *key in flicks[0] if flicks else ():  # Eyeliner and lashes that go on round the side of the face, where a map would smear.
            result[(top - down == level) & (n[:, 1] > -.1) & (n[:, 1] < .35) & (p[:, 1] > back) & (p[:, 1] < front)] = shade(*key or "w")
        return result

    return paint


layout = []
cups = [i % len(body.faces) in female.cups for i in range(len(body.faces) * 2)]
body.eye_marks = female.eye_marks
body.unwrap = lambda corners, polygons, _: layout.extend((corners, polygons, cups)) or female.unwrap(corners, polygons, cups, female.paint)
body.build()
for name, (face, title, rarity, main, extra) in FACES.items():
    folder = CONTENT / name
    folder.mkdir(parents=True, exist_ok=True)
    palettes = PALETTES[name]
    for number, palette in enumerate(palettes):
        sheet, cover = (female.unwrap(*layout, painter(face, palette, alpha))[0] for alpha in (False, True))
        Image.fromarray(np.dstack([sheet, cover[:, :, 0]])[::-1]).save(folder / (f"{name}_{number}.png" if number else f"{name}.png"))
    files = [("skin", f"{name}.png")] + [(f"color_{i}", f"{name}_{i}.png") for i in range(1, len(palettes))]
    lines = ['[gd_resource type="Resource" script_class="CosmeticDef" format=3]', "", '[ext_resource type="Script" path="res://core/content/cosmetic_def.gd" id="script"]']
    lines += [f'[ext_resource type="Texture2D" path="res://content/cosmetics_female/{name}/{file}" id="{key}"]' for key, file in files]
    lines += ["", "[resource]", 'script = ExtResource("script")', f'display_name = "{title}"', 'slot = &"face"'] + ["rarity = 1"] * rarity + ['bone = &""', 'skin = ExtResource("skin")'] + extra
    if len(palettes) > 1:
        lines.append("colors = Array[Texture2D]([" + ", ".join(f'ExtResource("{key}")' for key, _ in files[1:]) + "])")
    colors = [[int(palette[main][0][k:k + 2], 16) / 255 for k in (0, 2, 4)] for palette in palettes]
    lines.append("swatches = Array[Color]([" + ", ".join("Color({:.3f}, {:.3f}, {:.3f}, 1)".format(*color) for color in colors) + "])")
    (folder / "def.tres").write_text("\n".join(lines) + "\n")
