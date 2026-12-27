"""Builds the faces: makeup, scars and face paint, as textures that hold only the paint, laid out like the body's own.

Run after changing a body: python tools/build_faces.py
Saves <id>.png, then <id>_1.png and so on for other colours, and def.tres, in content/cosmetics/<id> for his and content/cosmetics_female/<id> for hers.
"""
from pathlib import Path

import numpy as np
from PIL import Image

import build_character as body
import paint_character as male

CONTENT = Path(__file__).resolve().parent.parent / "content"
# Hers.
# Each map is a face in the texture's own pixels. The number is the row that it starts at: the eyes are rows 200 to 196,
# the mouth 190 and 189. A map of 10 columns is the right half, from the centre line out. One of 19 is a whole face.
# After it can come flicks from the corner of the eye: their row, and from where to where they go from back to front, and a letter if not w.
# Letters are colours, and how much each covers. As the eyes keep the colour that the player chose, maps leave irises alone:
# Lipstick is a wide upper lip (M) over a small lower one (q). e keeps the eyes clear of "all", the colour of a whole painted face.
MAKEUP = (201, """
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
..........
MMM.......
qq........
""")
FRECKLES = (196, """
.f.......g.......f.
..g.f..f...f.g..f..
.f..g.f..g..f..g.f.
...f...g...g..f....
""")
PORCELAIN = (203, """
...hhhh...
...tttthh.
...ssssss.
...llllll.
...eeeeel.
...eeeee..
...ttttt..
..........
......cccc
.....cbbbb
.....cbbbb
......cbbc
.......cc.
MMM.......
qq........
""")
FLUSHED = (196, """
cccccccccc
ccccbbbbbb
cccbbdddbb
ccbbdddddb
..cbbdddb.
....cbbbc.
MMM..cc...
qq........
""")
DARK_FEMME = (201, """
...tssssss
...lllllll
........l.
........l.
...uuuuu..
..........
..........
..........
..........
..........
..........
MMM.......
qq........
""", ((200, .034, .080),))
E_GIRL = (201, """
...sssss..
...lllllll
........l.
........ll
........l.
ccc....lll
cccfcbfbbf
cccbfbbbbb
..cfbbfbbb
..ccbfbbfb
....cbbbc.
MMM.......
qq........
""", ((200, .034, .080), (198, .044, .080)))
RUNNY_MASCARA = (202, """
.llllll.....llllll.
.ssssss.....ssssss.
.llllll.....llllll.
.l...............l.
.l...............l.
.l...............l.
.slllll.....llllls.
...asa.......assa..
...a.a.......a..a..
...a.b.......a..b..
...a.c.......a..b..
....b.........b.c..
....b.........b....
....c.........b....
..............b....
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
aaaaaaaaaaaaaaaaaaa
baaaaaaaaaaaaaaaaab
bab............bbab
.b..............b..
""", ((203, 0.042, .080), (203, 0.026, 0.042, "b"), (202, 0.016, .080), (202, 0.000, 0.016, "b"), (201, 0.030, .080), (201, 0.020, 0.030, "b"), (200, 0.002, .080), (200, -0.016, 0.002, "b"), (199, 0.014, .080), (199, 0.002, 0.014, "b"), (198, -0.006, .080), (198, -0.020, -0.006, "b"), (197, 0.020, .080), (197, 0.000, 0.020, "b"), (196, 0.010, .080), (196, -0.004, 0.010, "b"), (195, 0.032, .080), (195, 0.014, 0.032, "b")))
VALKYRIE_PAINT = (198, """
aa.....aaaaa.....aa
aa.....aaaaa.....aa
aaaaaaaaaaaaaaaaaaa
aaaaaaab...baaaaaaa
a.aa.ab.....aa.a.aa
b.a..a......a..a.ab
..a..b......a..a.b.
..b.........a..b...
............b......
""", ((198, 0.010, .080), (197, 0.028, .080)))
RED, ROSE = ("b3141f", "860f18", "8a5638", "b8463a"), ("c9486a", "9c3350", "c98088", "d4606a")
PALETTES = {
    "makeup": [{"q": (lip, 1), "M": (mouth, 1), "s": (shadow, .75), "t": (shadow, .4), "l": ("2a1a1a", 1), "b": (blush, .35)} for lip, mouth, shadow, blush in (ROSE, RED)],
    "porcelain": [{"all": ("e8dad7", .9), "e": ("", 0), "s": ("d99db0", .95), "t": ("e6c2ca", .95), "c": ("e8b9c4", .95), "b": ("e093a7", .95), "l": ("2a1518", 1), "h": (brow, .85), "q": (lip, 1), "M": (mouth, 1)} for lip, mouth, brow in (("980f22", "650a16", "a83350"), ("2b262e", "110f13", "3b2a33"))],
    "flushed": [{"c": ("d6424f", .20), "b": ("d6424f", .36), "d": ("d6424f", .50), "q": ("b5413c", 1), "M": ("8a2e2c", 1)}],
    "dark_femme": [{"s": ("4a2c30", .80), "t": ("4a2c30", .42), "u": ("bf896c", 1), "l": ("120d10", 1), "w": ("120d10", 1), "q": ("75101b", 1), "M": ("4a0910", 1)}],
    "e_girl": [{"s": (shadow, cover), "l": ("120d10", 1), "w": ("120d10", 1), "c": ("dd5468", .22), "b": ("dd5468", .38), "f": ("93402f", .62), "q": ("c4606a", .9), "M": ("9a4651", 1)}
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
    "e_girl": (E_GIRL, "E-Girl", 1, "s", ["brow = Color(0.071, 0.055, 0.063, 1)"]),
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
        p = female.upright(p)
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
            result[(top - down == level) & (np.abs(p[:, 0]) > .04) & (n[:, 1] > -.1) & (n[:, 1] < .35) & (p[:, 1] > back) & (p[:, 1] < front)] = shade(*key or "w")
        return result

    return paint


def save(content, name, title, rarity, main, extra, palettes, draw):
    folder = CONTENT / content / name
    folder.mkdir(parents=True, exist_ok=True)
    for number, palette in enumerate(palettes):
        sheet, cover = (draw(palette, alpha) for alpha in (False, True))
        Image.fromarray(np.dstack([sheet, cover[:, :, 0]])[::-1]).save(folder / (f"{name}_{number}.png" if number else f"{name}.png"))
    files = [("skin", f"{name}.png")] + [(f"color_{i}", f"{name}_{i}.png") for i in range(1, len(palettes))]
    lines = ['[gd_resource type="Resource" script_class="CosmeticDef" format=3]', "", '[ext_resource type="Script" path="res://core/content/cosmetic_def.gd" id="script"]']
    lines += [f'[ext_resource type="Texture2D" path="res://content/{content}/{name}/{file}" id="{key}"]' for key, file in files]
    lines += ["", "[resource]", 'script = ExtResource("script")', f'display_name = "{title}"', 'slot = &"face"'] + ["rarity = 1"] * rarity + ['bone = &""', 'skin = ExtResource("skin")'] + extra
    if len(palettes) > 1:
        lines.append("colors = Array[Texture2D]([" + ", ".join(f'ExtResource("{key}")' for key, _ in files[1:]) + "])")
    colors = [[int(palette[main][0][k:k + 2], 16) / 255 for k in (0, 2, 4)] for palette in palettes]
    lines.append("swatches = Array[Color]([" + ", ".join("Color({:.3f}, {:.3f}, {:.3f}, 1)".format(*color) for color in colors) + "])")
    (folder / "def.tres").write_text("\n".join(lines) + "\n")


# His. Maps are like hers, but every one goes from his left to his right, starting at the column given, and wraps round the
# sides of the head: a column is a pixel along the skin. His lashes are row 216, the eyes 215 and 214, from column 3 to 7, and the mouth is 205.
EYE_SCAR = (222, -9, """
...sh....
...sh....
...sh....
....sh...
....sh...
....sh...
.........
.........
.........
....sh...
...sh....
...sh....
...sh....
..sh.....
..s......
""")
NOSE_SCAR = (213, -5, """
....ssss...
.sss.hh.ss.
s.hh.....hs
""")
HUNTER_EYES = (217, 0, """
.BBBBBuuuL.
.BBLLLLLL..
..u........
...SSSSS...
...tttt....
""")
SLEEPLESS = (217, 0, """
...ppppp...
.pr.....p..
.rR.....rp.
.rRR...wrp.
..rRRRRrp..
...rrrrrp..
...bbbbb...
""")
# Strokes of a finger, for paint and mud: from and to, as pixels along the skin from the centre line and a row, how far the middle
# bends up, and half the width. The first list is for his right, the second for his left if it isn't the same.
EAGLE_PAINT = ([((-1, 215.5), (17, 225), -1.0, 1.7), ((0, 214), (19, 220.5), -.6, 1.6), ((0, 212.5), (17, 216), .2, 1.6), ((1, 211), (14, 211.5), 1.0, 1.5), ((2, 210.5), (10, 206.5), 1.0, 1.4)],)
HUNTER_SMEAR = ([((2.5, 212.8), (15, 208.6), .5, 1.25), ((2, 210), (12, 204.6), .9, .95), ((5.5, 206.4), (11, 202.4), .2, 1.2)],
                [((3, 212.6), (13, 209.6), .9, .95), ((2.5, 210.4), (16, 204.2), .3, 1.3), ((4.5, 206), (9.5, 202.8), .6, .85)])
SCAR = {"s": ("7e3a33", .80), "h": ("dba590", .55)}
MUD = {"a": ("4a3320", .90), "b": ("5a4129", .86), "c": ("33220f", .92), "d": ("4a3320", .62), "e": ("4a3320", .34)}
WOAD = [{"a": (color, .93), "b": (light, .93), "c": (dark, .93), "d": (color, .86), "e": (color, .62)} for color, light, dark in (("3a5272", "3f5878", "354b69"), ("7c2526", "832b2a", "712022"))]
HIS_FACES = {
    "highland_paint": ("highland", "Highland Paint", 1, "a", [], WOAD),
    "eagle_paint": (EAGLE_PAINT, "Eagle Paint", 1, "a", ["painted_lids = true"], WOAD),
    "hunter_eyes": (HUNTER_EYES, "Hunter Eyes", 0, "u", ["lid = Color(0.353, 0.220, 0.165, 1)"], [{"B": ("5a2d12", 1), "S": ("bf896c", 1), "W": ("d0c4bd", 1), "L": ("0d090a", 1), "u": ("3a2019", .62), "t": ("3a2019", .32)}]),  # B turns into the colour of the hair, and S into that of the skin: see skin.gdshaderinc.
    "sleepless": (SLEEPLESS, "Sleepless", 0, "r", [], [{"R": ("86302c", .50), "r": ("8a3a34", .32), "p": ("8a3a34", .15), "b": ("5a2a34", .24), "w": ("cf958a", .8)}]),
    "hunter_smear": (HUNTER_SMEAR, "Hunter Smear", 0, "a", [], [MUD]),
    "eye_scar": (EYE_SCAR, "Eye Scar", 0, "s", [], [SCAR]),
    "nose_scar": (NOSE_SCAR, "Nose Scar", 0, "s", [], [SCAR]),
}


def chance(*seeds):
    return np.modf(np.abs(np.sin(sum(seed * by for seed, by in zip(seeds, (12.9898, 78.233, 37.719)))) * 43758.5453))[0]


def highland(x, forward, z, row, ahead):
    """One half of the face, and a strip down the far side of the other, both dragged down onto the neck by hand."""
    lane = np.where(ahead, np.floor(x * male.DENSITY + .5), np.floor(forward * male.DENSITY + .5) + 40)
    uneven = (chance(np.floor(row / 2), 5) - .5) * .008
    half = x - uneven - np.interp(z, (1.60, 1.63, 1.645, 1.69, 1.71, 1.75), (.000, .000, .012, .010, .006, .010))
    strip = -x + uneven - np.interp(z, (1.50, 1.575, 1.61, 1.65, 1.685, 1.75), (.020, .020, .038, .060, .064, .056))
    inside = np.maximum(half, strip)
    end = 1.485 + .055 * chance(np.floor(x * male.DENSITY + .5), 2)
    worn = (inside > 0) & (z > end) & (z < 1.80) & (forward > np.interp(z, (1.50, 1.60, 1.66), (.010, .016, .024)))
    # Streaks down the skin: some thick, some so thin that it shows.
    streak = chance(lane, np.floor((row + 9 * chance(lane, 3)) / 9))
    keys = np.select([streak > .96, streak > .88, streak > .72], ["e", "d", "b"], "a")
    keys = np.where((streak < .10), "c", keys)
    keys = np.where((inside < .009) & (chance(row, lane, 4) > .75) | (z < end + .016), "d", keys)
    return np.where(worn, keys, ".")


def strokes(fingers, around, row, right, ragged):
    """Smears that start out thick and run dry in streaks."""
    keys = np.full(len(row), ".")
    row = row + ragged * .7 * np.sin(around * .55 + right * 2)  # No finger goes quite straight.
    t = np.linspace(0, 1, 80)
    for number, (start, end, bend, wide) in enumerate(fingers):
        line = np.stack([start[k] + (end[k] - start[k]) * t + (bend * 4 * t * (1 - t) if k else 0) for k in (0, 1)], 1)
        gap = np.stack([around, row], 1)[:, None] - line
        far = np.linalg.norm(gap, axis=2)
        near = far.argmin(1)
        along, lane = near / 79, np.floor((gap[np.arange(len(row)), near, 1] + 8) * 1.4)
        seed = number * 7 + right * 3
        dry = 1 - ragged * chance(lane, seed, 1)
        on = (far.min(1) < wide * np.interp(along, (0, .15, 1), (.8, 1, .8))) & (along < dry)
        tone = chance(lane, seed, 2)
        key = np.select([along > dry - .13, along > dry - .32, tone > .72, tone < .22], ["e", "d", "b", "c"], "a")
        keys = np.where(on & ((keys == ".") | (keys == "e") | (keys == "d")), key, keys)
    return keys


def his_painter(face, palette, alpha):
    def paint(p, n, soft, _):
        x, forward, z = p.T
        row, column = (np.floor(v * male.DENSITY + .5).astype(int) for v in (z, x))
        ahead = n[:, 1] > .35
        around = np.where(ahead, np.abs(x) * male.DENSITY, (np.abs(x) + np.maximum(.095 - forward, 0)) * male.DENSITY)
        if face == "highland":
            keys = highland(x, forward, z, row, ahead)
        elif isinstance(face[0], list):
            ragged = .16 if face is EAGLE_PAINT else .45
            keys = np.where(forward > .018, np.where(x > -.004, strokes(face[0], around, z * male.DENSITY, 1, ragged), strokes(face[-1], around, z * male.DENSITY, 0, ragged)), ".")
        else:
            top, left, text = face
            rows = text.split()
            around = np.floor(around + .5).astype(int)
            around = around if left == 0 else around * np.where(x < 0, -1, 1) - left
            down = top - row
            on = (down >= 0) & (down < len(rows)) & (around >= 0) & (around < len(rows[0])) & (forward > .018)
            keys = np.array([rows[d][a] if a < len(rows[d]) else "." for d, a in zip(np.where(on, down, 0), np.where(on, around, 0))])
            keys = np.where(on, keys, ".")
        if not isinstance(face[0], int):  # Paint keeps clear of the eyes and the mouth.
            side = np.abs(column)
            keys = np.where((forward > .08) & ((row >= 214) & (row <= 216) & (side >= 3) & (side <= 7) | (row == 205) & (side <= 3)), ".", keys)
        result = np.zeros((len(p), 3))
        for key, (color, cover) in palette.items():
            result[keys == key] = cover * 255 if alpha else [int(color[k:k + 2], 16) for k in (0, 2, 4)]
        return result

    return paint


layout = []
unwrap = male.unwrap
body.unwrap = lambda *given: layout.extend(given[:3]) or unwrap(*given)
body.build()
for name, (face, *about, palettes) in HIS_FACES.items():
    save("cosmetics", name, *about, palettes, lambda palette, alpha: unwrap(*layout, his_painter(face, palette, alpha))[0])

import build_character_female as female  # Only now: it reshapes the body.

layout = []
cups = [i % len(body.faces) in female.cups for i in range(len(body.faces) * 2)]
body.eye_marks = female.eye_marks
body.unwrap = lambda corners, polygons, _: layout.extend((corners, polygons, cups)) or female.unwrap(corners, polygons, cups, female.paint)
body.build()
for name, (face, *about) in FACES.items():
    save("cosmetics_female", name, *about, PALETTES[name], lambda palette, alpha: female.unwrap(*layout, painter(face, palette, alpha))[0])
