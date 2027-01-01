"""Builds the skin colours and the undergarments: two layers of textures for the whole body, for the male and the female.

Run after changing a body or its paint: python tools/build_undergarments.py
Saves the skin colours as content/cosmetics/<id>/<id>.png and <id>_her.png. Undergarments are only the cloth, see-through elsewhere:
content/cosmetics/<id>/<id>.png and content/cosmetics_female/<id>/<id>.png, then <id>_1.png and so on for other colours.
Every texture is laid out like the body's own, so that they can be swapped.
Pass --female-one-piece, --bikini, --wolf or --robot at the end to rebuild just that one, including both layers.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import build_character as body
import paint_character as male
import robot_plates
import tattoos

CONTENT = Path(__file__).resolve().parent.parent / "content"
# Dark to light, by id.
SKINS = {"skin": male.SKIN[:], "bronze": ["54301f", "784a2f", "98633f", "b27b50", "c28e62"], "ginger": ["6b3d36", "90594c", "b27d6c", "cb9a86", "d6a996"], "tattooed": ["6f473d", "966251", "b98370", "d0a086", "dcb298"], "robot": robot_plates.STEEL}
FRECKLES = {"ginger": "9c5638"}  # The skins that have them, and their colour.
# Dark to light. The first is each one's own colour.
LINEN = ["6d6353", "948873", "b7ab95", "d0c6b1", "e4dbc9"]
GREIGE = ["574f48", "776e65", "958a7f", "b0a599", "c8beb2"]
UMBER = ["2e2119", "443226", "5d4636", "745a47", "8b705a"]
BOXERS = [male.CLOTH, ["0f0f12", "19191d", "25252b", "34343b", "44444c"], ["2f3033", "46484c", "606368", "797c81", "93969a"], ["111826", "1a2538", "26354f", "354868", "475c80"]]  # Brown, black, grey, navy.
UNDERWEAR = [["32121a", "4d1c27", "6b2a36", "8a3f49", "b06a6c"], ["0d0c10", "17161b", "232128", "35323c", "5b5664"], ["7d7466", "a1978a", "c4bbac", "ddd5c7", "f0ebe0"], ["10221c", "19342a", "264a3c", "3a6451", "638a75"]]  # Wine, black, ivory, forest.

ONE_PIECE = [["8b898f", "b1afb4", "cfcdd0", "e5e3e4", "f6f4f2"], ["0b0b0e", "15151a", "202027", "2e2e37", "42424d"]]  # White, black.

RED = ["4a0c13", "76141d", "a01e28", "c22f38", "de5a5c"]
# The harness, then the cloth under it: black, olive, brown.
TACTICAL = [(["0c0b0b", "1a1919", "2b2a2b", "434244", "646366"], ["08080c", "101017", "191922", "262633", "3d3d50"]), (["1c1f13", "2e321f", "444a2f", "5f6643", "7f875d"], ["0f110c", "191c14", "25291e", "343a2b", "4c543f"]), (["27160c", "422614", "633b20", "865432", "a97249"], ["120d0a", "1e1611", "2c211a", "3f3027", "59463a"])]
SATIN = [["a08a60", "c6b387", "e3d4ab", "f3e9cb", "fdf8e8"], ["5d506f", "817299", "a596ba", "c5b8d4", "e3daec"], ["94506a", "c07893", "e2a3b7", "f2c8d4", "fce8ed"]]  # Cream, lilac, pink.
BLACK = ["08080c", "121219", "1e1e28", "2d2d3a", "464658"]
PINK = ["c04a86", "ee7fb4", "f9b3d3"]
# The cloth, then the stitching.
KITTY = [(BLACK, PINK), (["9c97a0", "c2bdc6", "dfdbe1", "efedf0", "fbfafb"], PINK), (["a8486f", "d0709a", "ec9dbd", "f7c0d5", "fde2ec"], ["ecd3de", "ffffff", "ffffff"])]  # Black, white, pink.
BIKINI = [BLACK, RED, ["0d4b52", "14707a", "1e97a0", "42bcc0", "86dcd8"], ["9c6a12", "cc9320", "efba3a", "f9d468", "fdeaa4"]]  # Black, red, teal, yellow.

def one_piece(p, n, soft, _):
    """A ribbed tank top and briefs in one, with bound edges."""
    result = male.color(p, n, soft, np.zeros(len(p), bool))
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    pixel, ahead = 1 / male.DENSITY, forward > 0
    on = lambda distance: np.abs(distance) < pixel * .55
    neck = np.where(ahead, 1.378, 1.424) + .11 * (side / .102) ** 3.4
    arm = np.interp(z, (1.300, 1.335, 1.390, 1.480), (.206, .184, .164, .154))
    leg = .806 + np.maximum(side - .032, 0) * np.interp(forward, (-.070, .040), (.42, .84))
    worn = (z > leg) & (z < neck) & (side < arm) & (z < 1.56)
    worn &= (side < .17) | (z < 1.2) | (n[:, 0] * np.sign(p[:, 0]) > -.2)  # Not the inside of the arms.
    weave = 2.6 + .8 * soft[:, 2]
    # The body shows through: under the chest, down the middle, and pulled a little at the waist.
    weave -= ahead & on(z - 1.306 - 1.6 * (side - .085) ** 2) & (side > .024) & (side < .155)
    weave -= ahead & on(side) & (z > 1.330) & (z < 1.372)
    weave -= ~ahead & on(side) & (z > 1.010) & (z < 1.390)
    for start, slope, near, far in ((1.062, .30, .070, .150), (1.026, .22, .090, .160), (1.120, -.20, .096, .150)):
        weave -= on(z - start - (side - near) * slope) & (side > near) & (side < far)
    # The briefs: a waist seam, and the two seams that meet in front.
    weave -= on(z - .966)
    weave -= ahead & (z < .960) & (on(side - np.interp(z, (.836, .960), (.022, .062))) | (on(side) & (z < .900)))
    weave -= ~ahead & (z < .960) & on(side)
    weave -= (z < leg + pixel * 1.1) | (z > neck - pixel * 1.1) | (side > arm - pixel * 1.1) & (z > 1.312)
    return np.where(worn[:, None], pick(CLOTH, weave), result)


# The cloth, then the gold: black, white, blue.
DESIGNER = [(ONE_PIECE[1], ["7d5a1c", "c9982f", "f0c95f"]), (ONE_PIECE[0], ["8f6618", "b9841f", "d9a93c"]), (["0c1a45", "142c70", "1f459f", "3767c6", "6a92e2"], ["7d5a1c", "c9982f", "f0c95f"])]


def designer(p, n, soft, _):
    """Smooth briefs with a wide waistband: a chain of gold diamonds, and a gold skull in front."""
    result = male.color(p, n, soft, np.zeros(len(p), bool))
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    pixel, ahead = 1 / male.DENSITY, forward > 0
    on = lambda distance: np.abs(distance) < pixel * .55
    row, across = np.floor(z * male.DENSITY + .5).astype(int), np.floor(side * male.DENSITY + .5).astype(int)
    leg = .806 + np.maximum(side - .034, 0) * np.interp(forward, (-.070, .040), (.46, 1.04))
    band = (row >= 121) & (row <= 127) & (side < .25)
    worn = (z > leg) & (row <= 127) & (side < .25) | band
    weave = 2.3 + .9 * soft[:, 2]
    # A panel in front between two seams, one seam behind, bound legs, and a few folds pulled from the hips.
    weave -= ahead & on(side - np.interp(z, (.820, .940), (.030, .062)))
    weave -= ~ahead & on(side)
    weave -= z < leg + pixel * 1.1
    for start, slope, near, far in ((.868, .34, .070, .120), (.900, .24, .076, .140)):
        weave -= .8 * (ahead & on(z - start - (side - near) * slope) & (side > near) & (side < far))
    weave += .8 * (ahead & on(z - .893 - (side - .070) * .3) & (side > .074) & (side < .130))
    weave -= 1.2 * (row == 120)  # The shade under the waistband.
    weave = np.where(band, 1.4 + .5 * soft[:, 2] + .8 * np.isin(row, (121, 127)), weave)
    result = np.where(worn[:, None], pick(CLOTH, weave), result)
    along = round_waist(p, n)
    CHAIN = """
..#...
.#.#..
#.#.##
.#.#..
..#...
"""
    # The right half.
    SKULL = """
###.
####
#..#
#..#
.###
###.
#.#.
"""
    chain, skull = CHAIN.split(), SKULL.split()
    front = ahead & (n[:, 1] > .3) & (across < 4)
    gold = np.array([chain[126 - d][(a - 6) % 6] == "#" if 122 <= d <= 126 else False for d, a in zip(row, along)]) & band & ~(ahead & (across < 6) & (n[:, 1] > .3))
    gold |= np.array([skull[127 - d][c] == "#" if f and 121 <= d <= 127 else False for d, c, f in zip(row, across, front)])
    return np.where(gold[:, None], pick(GOLD, 1.3 + soft[:, 2] + .5 * (row > 124)), result)


def round_waist(p, n):
    """How many pixels round the waist a pixel is, from the middle of the front."""
    side, forward = np.abs(p[:, 0]), p[:, 1]
    face = np.where(np.abs(n[:, 0]) > .75, .215 - forward, np.where(forward > 0, side, .465 - side))
    return np.floor(face * male.DENSITY + .5).astype(int)


PLAID = [("c4262c", "1d1210", "e8b45c"), ("31558c", "17302b", "c4d0dc"), ("2b2a2d", "0e0d0f", "c9c6c4")]  # The cloth, the wide stripes and the thin lines: red, blue, black.


def plaid(p, n, soft, _):
    """Loose boxer shorts, woven in wide stripes and thin lines, with a gathered waist and a fly."""
    result = male.color(p, n, soft, np.zeros(len(p), bool))
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    pixel, ahead = 1 / male.DENSITY, forward > 0
    on = lambda distance: np.abs(distance) < pixel * .55
    row, along = np.floor(z * male.DENSITY + .5).astype(int), round_waist(p, n)
    worn = (row >= 89) & (row <= 126) & (side < .25)
    cloth, stripe, line = [np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float) for c in CLOTH]
    across, up = (along + 1) % 10, row % 10
    dark = ((across < 4).astype(int) + (up < 4)) / 2
    woven = cloth * (1 - dark[:, None]) + stripe * dark[:, None]
    lines = np.minimum(.62 * (across == 6) + .62 * (up == 6), .95)[:, None]
    woven = woven * (1 - lines) + line * lines
    # Shade in steps: the body's form, folds from the waist and the crotch, the fly, the side seams and the hem.
    shade = np.round(1.2 * soft[:, 2])
    shade += np.where(row >= 123, np.where(along % 3 == 0, -1, .6), 0)
    shade -= (row == 122) | (row == 90)
    shade -= (row >= 117) & (row < 122) & (along % 5 == 2)
    shade -= ahead & (on(side) & (z < .955) | on(side - .024) & (z < .940) & (z > .850))
    shade -= ~ahead & on(side)
    shade -= (np.abs(n[:, 0]) > .75) & on(forward) & (side > .14)
    for start, slope, near, far in ((.842, .50, .045, .120), (.812, .34, .070, .150)):
        shade -= on(z - start - (side - near) * slope) & (side > near) & (side < far)
    woven = np.clip(woven * (1 + .16 * np.clip(shade, -2, 1))[:, None], 0, 255)
    return np.where(worn[:, None], np.round(woven).astype(int), result)


# The faces that can be printed on the boxer briefs: the cloth, the colours of the print, then its right half, from the middle out.
BEASTS = [
    (["4b4c4f", "68696c", "808184", "929396", "a3a4a7"], {"K": "141013", "N": "4b464e", "D": "2c2625", "B": "433a38", "G": "625a55", "H": "8f847b", "R": "6b5344", "T": "a67f5f", "L": "c9a884", "V": "cdc4b6", "W": "f0ebe1", "O": "c97a1c", "Y": "ffc93c"}, """
GGHVHGGGHHGBBDD
GGHVWVVWVGGBDDD
GHVWVDDVVGBDDDB
GHVVKKKDDBDDDB
THHKOYKKDVBBB
LTBBKKDVVHBG
LTTBDDVVHBG
WLTRBDHVBBG
WLTTRBHBDG
WLLTRRBDWV
WLLTRRDWW
LLLTRRWWV
LLTTRVWW
NNNRVWV
NHNKVV
KKKKV
KKKK
KKK
"""),  # Wolf.
    (["6b3212", "8c4519", "a95a25", "bd6c33", "cd7f46"], {"K": "17110f", "A": "dd7a26", "S": "ad531b", "L": "f2a04c", "W": "f3ede2", "V": "cfc4b4", "P": "dd8a84", "Q": "a04c4a", "Y": "e9d24a"}, """
KAAKKKAAKKAAKAA
AAKAAAKKAAKKAAA
KKAAWWWWAAAKKAK
AAAWWWWWWAKAAKK
LAAKKKKKWWAAKK
LAKKYYKKWAKKA
LASKKKKWWAAAK
LASSKWWWAKKK
LLASAWWAAAAK
LLASAAAKKKAW
LLAASAWAAKKW
LLAASWWWWKW
PPPSWWKWWWV
PPPQWWWWKV
QPQWWKWWV
KQWWWWWV
KWWWWKV
KKKWWV
"""),  # Tiger.
    (["7d6136", "9c7d49", "b8975d", "c9aa70", "d8bc86"], {"K": "17110f", "M": "4f2a16", "R": "754120", "O": "a2602a", "D": "b47c38", "T": "d79f50", "L": "efc680", "W": "f5e8cf", "P": "9a5a50", "Q": "6b3934", "Y": "ffc93c"}, """
LTTTTTDDORMRMMR
TTDTTDTDDORRMRM
LTDTLLLTDORMRRM
TTDLLWLLTDORMRR
LTDKKKKKLDORRMR
LTTKYYKKLTDORM
LLTDKKKWLTDORR
LLTDDWWLTDORMR
LLTTDLLTTDORM
LLTTDTTTDORRM
LLTTDTLLDORM
LTTTDLWWDORM
PPPPLWWWORM
PQPPWWWWORM
QPPKWDWWRM
KPKWWWDWRM
KKWDWWORM
KKKWWORM
"""),  # Lion.
    (["4d3a2d", "6a5140", "846854", "977a65", "a98c77"], {"K": "141013", "N": "4b464e", "D": "3f2415", "B": "5f3a22", "M": "7b4e2e", "L": "a07044", "T": "c39664", "C": "dab686", "E": "c97a1c"}, """
MBMBBMBBDBBDBDD
BMBMBBMBBDBBDBD
MBBMMMBBMBDBBDB
MMBMLLMBBMBDBD
LMMBKKKDBBMBBD
LMBDKEKDMBBDB
LMMBDKDMBMBBD
LLMMBBMMBBDB
LLMMBMMBMBBD
CLLMMBBMBBD
CCLLMMBBMBD
CCTTLMMBBBD
NNNTTLMBBD
NCNKTTLMBD
KNKKKTTLMD
KKKKKTTLB
KKKKTTLD
DKTTTLD
"""),  # Bear.
]


def wolf(p, n, soft, _):
    """Snug boxer briefs in flecked cloth, with a beast's face printed in front, cut off by the waistband and the legs."""
    result = male.color(p, n, soft, np.zeros(len(p), bool))
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    pixel, ahead = 1 / male.DENSITY, forward > 0
    on = lambda distance: np.abs(distance) < pixel * .55
    row, along = np.floor(z * male.DENSITY + .5).astype(int), round_waist(p, n)
    worn = (row >= 96) & (row <= 127) & (side < .25)
    weave = 2.5 + .8 * soft[:, 2]
    weave -= ~ahead & on(side)
    weave -= (np.abs(n[:, 0]) > .75) & on(forward) & (side > .14)
    weave -= (row == 97) + 1.2 * (row == 124)  # The hem, and the shade under the waistband.
    weave = np.where(row >= 125, 3.2, weave)
    flecks = np.modf(np.abs(np.sin(along * 12.9898 + row * 78.233 + ahead * 37.7) * 43758.5453))[0]
    cloth = np.clip(pick(CLOTH, weave) + np.round((flecks - .5) * 14)[:, None], 0, 255)
    result = np.where(worn[:, None], cloth, result)
    face, column = FACE.split(), np.floor(side * male.DENSITY + .5).astype(int)
    print_ = [face[123 - r][c] if f and 0 <= 123 - r < len(face) and c < len(face[123 - r]) else "." for r, c, f in zip(row, column, ahead & (n[:, 1] > .3))]
    fur = np.array([[int(FUR.get(mark, "000000")[i:i + 2], 16) for i in (0, 2, 4)] for mark in print_])
    return np.where((np.array(print_) != ".")[:, None], fur, result)


def save_wolf():
    global CLOTH, FUR, FACE
    for number, (CLOTH, FUR, FACE) in enumerate(BEASTS):
        save("cosmetics", "wolf", number, lambda: unwrap(*layout["male"], wolf)[0])


def thrall(p, n, soft, _):
    """A strip of cloth wound low round the hips, gathered into a drawstring, with the end brought up between the legs."""
    result = male.color(p, n, soft, np.zeros(len(p), bool))
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    pixel, ahead = 1 / male.DENSITY, forward > 0
    column, row = np.floor(side * male.DENSITY + .5).astype(int), np.floor(z * male.DENSITY + .5).astype(int)
    out = np.clip(side / .15, 0, 1)
    top = np.where(ahead, .942 + .038 * out, .980)
    hem = np.where(ahead, .806 + .046 * out**2, .808 + .040 * out**2)
    wrap = (z > hem) & (z < top) & (side < .25)
    weave = 2.5 + .8 * soft[:, 2]
    # The end that hangs in front: narrow at the drawstring, widest half way down.
    wide = np.interp(z, (.790, .826, .868, .925), (.044, .060, .070, .034))
    panel = ahead & (soft[:, 1] > -.1) & (side < wide) & (z < top - .012)
    weave -= 1.5 * (panel & (side > wide - pixel * 1.2))
    for share, high in ((.26, .900), (.66, .888)):  # Gathers, running down from the drawstring.
        weave -= panel & (np.abs(side - wide * share) < pixel * .55) & (z > .838) & (z < high)
        weave += panel & (np.abs(side - wide * share - pixel) < pixel * .5) & (z > .846) & (z < high)
    # The rest is pulled in towards it, in long slanting folds.
    for start, slope, near, far in ((.846, .42, .072, .150), (.884, .30, .066, .190)):
        fold = wrap & ahead & ~panel & (side > near) & (side < far)
        weave -= fold & (np.abs(z - start - (side - .05) * slope) < pixel * .6)
        weave += fold & (np.abs(z - start - pixel * 1.1 - (side - .05) * slope) < pixel * .6)
    for start, slope, near, far in ((.862, .26, .020, .150), (.918, -.10, .040, .190)):
        weave -= wrap & ~ahead & (np.abs(z - start - side * slope) < pixel * .6) & (side > near) & (side < far)
    weave -= wrap & ~ahead & (side < pixel * .6) & (z < .93)
    # The gathered band that the drawstring runs through, and the hem.
    band = wrap & (z > top - .022)
    weave = np.where(band, 3.2 - 1.2 * (np.mod(np.round((side + np.abs(forward)) * male.DENSITY), 3) == 0), weave)
    weave -= 1.3 * (wrap & ~band & (z > top - .022 - pixel))
    weave -= 1.0 * (wrap & (z < hem + pixel * 1.1))
    result = np.where(wrap[:, None], pick(CLOTH, weave), result)
    # The bow, its right half.
    BOW = """
..##..
.####.
##.##.
#.....
.#....
.##...
..#...
"""
    rows, down = BOW.split(), 121 - row
    tied = ahead & (n[:, 1] > .3) & np.array([0 <= d < 7 and c < 6 and rows[d][c] == "#" for d, c in zip(down, column)])
    shaded = ahead & (n[:, 1] > .3) & ~tied & np.array([1 <= d < 8 and c < 6 and rows[d - 1][c] == "#" for d, c in zip(down, column)])
    result = np.where(shaded[:, None], pick(CLOTH, np.ones(len(p))), result)
    return np.where(tied[:, None], pick(CLOTH, np.full(len(p), 4)), result)


def pick(ramp, tone):
    return np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in ramp])[np.clip(tone, 0, len(ramp) - 1).astype(int)]


def save(folder, name, number, draw, sheet=None):
    (CONTENT / folder / name).mkdir(parents=True, exist_ok=True)
    if draw:
        sheet = male.see_through(draw, bare[folder])
    Image.fromarray(sheet[::-1]).save(CONTENT / folder / name / (f"{name}_{number}.png" if number else f"{name}.png"))


def save_in_layers(female, name, garment, stuff, colors):
    """Use the shipped body's UVs so repacking islands cannot move the painted cloth."""
    bpy = body.bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(body.OUT))
    indices, points, polygons, uvs = {}, [], [], []
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH' or obj.name not in ('Body', 'Torso', 'Legs'):
            continue
        mesh = obj.data
        uv = mesh.uv_layers[0].data
        vertices = []
        for vertex in mesh.vertices:
            point = tuple(obj.matrix_world @ vertex.co)
            key = tuple(round(axis, 6) for axis in point)
            if key not in indices:
                indices[key] = len(points)
                points.append(point)
            vertices.append(indices[key])
        for face in mesh.polygons:
            polygons.append(tuple(vertices[i] for i in face.vertices))
            uvs.append(np.array([tuple(uv[i].uv) for i in face.loop_indices]))
    with Image.open(CONTENT / 'cosmetics' / 'skin' / 'skin_her.png') as skin:
        atlas = uvs, skin.size
    cloth = [False] * len(polygons)  # These garments paint their own coverage.

    def paint(painter):
        return male.unwrap(points, polygons, cloth, painter, atlas=atlas)[0]

    def draw(garment):
        female.GARMENT = garment
        return paint(female.paint)

    # Overlap by a few texels at the waist so the two mipmapped layers don't reveal a seam.
    def waist(p, *_):
        return 255 * np.stack([p[:, 2] < 1.035, p[:, 2] >= 1.005, p[:, 2] > 0], axis=1)

    layers = paint(waist)
    for number, color in enumerate(colors):
        setattr(female, stuff, color)
        sheet = male.see_through(lambda: draw(garment), lambda: draw(lambda skin, *_: skin))
        file = f'{name}_{number}' if number else name
        for channel, suffix in enumerate(('', '_upper')):
            layer = np.where(layers[..., channel, None] > 0, sheet, 0)
            Image.fromarray(layer[::-1]).save(CONTENT / 'cosmetics_female' / name / f'{file}{suffix}.png')


def save_female_one_piece(female):
    save_in_layers(female, 'one_piece', female.one_piece, 'SUIT', ONE_PIECE)


def save_bikini(female):
    save_in_layers(female, 'bikini', female.bikini, 'CLOTH', BIKINI)


if sys.argv[-1:] in (['--female-one-piece'], ['--bikini']):
    import build_character_female as female

    (save_bikini if sys.argv[-1] == '--bikini' else save_female_one_piece)(female)
    sys.exit()


def freckled(paint):
    """The same paint, with light freckles all over if the skin being drawn has them: most on the face, then the shoulders and arms."""
    def result(p, n, soft, stuff):
        sheet = paint(p, n, soft, stuff)
        if freckle is None:
            return sheet
        cell = np.floor(p * male.DENSITY + .5)
        chance = lambda seed: np.modf(np.abs(np.sin(cell @ [12.9898, 78.233, 37.719] + seed) * 43758.5453))[0]
        side, z = np.abs(p[:, 0]), p[:, 2]
        many = np.where((z > 1.45) & (side < .09), .10, np.where((z > 1.30) | (side > .20) & (z > .85), .07, .045))
        cover = (chance(0) < many) * np.where(chance(5) < .4, .50, .28)
        for colors in (male.FACE_COLORS, female_colors):  # Not on the eyes and mouth.
            for c in colors.values():
                cover[(np.abs(sheet - [int(c[i:i + 2], 16) for i in (0, 2, 4)]) < 1).all(1)] = 0
        return sheet * (1 - cover[:, None]) + np.array([int(freckle[i:i + 2], 16) for i in (0, 2, 4)]) * cover[:, None]
    return result


freckle, female_colors = None, {}


def save_skins(ending, draw, body_layout, tattoo, plates):
    global freckle
    blood, faces = male.BLOOD.copy(), [(colors, dict(colors)) for colors in (male.FACE_COLORS, female_colors)]
    for name, male.SKIN[:] in SKINS.items():
        if name != "robot" and sys.argv[-1:] == ["--robot"]:
            continue
        freckle = FRECKLES.get(name)
        if name == "robot":  # No blood under it, and steel lips.
            male.BLOOD[:] = [int(robot_plates.STEEL[2][i:i + 2], 16) for i in (0, 2, 4)]
            for colors, _ in faces:
                colors.update({key: tone for key, tone in robot_plates.MOUTH.items() if key in colors})
        sheet = draw()
        male.BLOOD[:] = blood
        for colors, own in faces:
            colors.update(own)
        if name == "robot":
            sheet = robot_plates.draw(sheet, unwrap(*body_layout)[1], *body_layout[:2], unwrap, plates)
        if name == "tattooed":
            sheet = tattoos.draw(sheet, unwrap(*body_layout)[1], *body_layout[:2], unwrap, tattoo)
        save("cosmetics", name, ending, None, sheet)
    male.SKIN[:], freckle = SKINS["skin"], None


def her_bare():
    own, female.GARMENT = female.GARMENT, lambda skin, *_: skin
    sheet = unwrap(*layout["female"], freckled(female.paint))[0]
    female.GARMENT = own
    return sheet


bare = {"cosmetics": lambda: unwrap(*layout["male"], freckled(lambda p, n, soft, _: male.color(p, n, soft, np.zeros(len(p), bool))))[0], "cosmetics_female": her_bare}
# What build() passes to unwrap() decides the layout.
layout = {}
unwrap = male.unwrap
body.unwrap = lambda *given: layout.update(male=given) or unwrap(*given)
body.build()
if sys.argv[-1:] == ["--wolf"]:
    save_wolf()
    sys.exit()
save_skins(0, bare["cosmetics"], layout["male"], tattoos.tattooed(**tattoos.HIS), robot_plates.plates(tattoos.HIS, robot_plates.his_head()))
if sys.argv[-1:] != ["--robot"]:
    for number, male.CLOTH in enumerate(BOXERS):
        save("cosmetics", "boxers", number, lambda: unwrap(*layout["male"])[0])
    for number, CLOTH in enumerate((LINEN, GREIGE, UMBER)):
        save("cosmetics", "thrall", number, lambda: unwrap(*layout["male"], thrall)[0])
    for number, CLOTH in enumerate(ONE_PIECE):
        save("cosmetics", "one_piece", number, lambda: unwrap(*layout["male"], one_piece)[0])
    for number, (CLOTH, GOLD) in enumerate(DESIGNER):
        save("cosmetics", "designer", number, lambda: unwrap(*layout["male"], designer)[0])
    for number, CLOTH in enumerate(PLAID):
        save("cosmetics", "plaid", number, lambda: unwrap(*layout["male"], plaid)[0])
    save_wolf()

import build_character_female as female  # Only now: it reshapes the body.

body.eye_marks = female.eye_marks
female_colors = female.COLORS
cups = [i % len(body.faces) in female.cups for i in range(len(body.faces) * 2)]
body.unwrap = lambda corners, polygons, _: layout.update(female=(corners, polygons, cups)) or unwrap(corners, polygons, cups, female.paint)
body.build()
HERS = tattoos.HERS | {"on_arm": lambda p: female.on_arm(p) | (p[:, 2] >= 1.22) & (p[:, 2] < 1.37) & (np.abs(p[:, 0]) > .116)}
save_skins("her", her_bare, layout["female"], tattoos.tattooed(**HERS), robot_plates.plates(HERS, robot_plates.her_head(female)))
if sys.argv[-1:] == ["--robot"]:
    sys.exit()
for number, female.LINGERIE in enumerate(UNDERWEAR):
    save("cosmetics_female", "underwear", number, lambda: unwrap(*layout["female"], female.paint)[0])
female.GARMENT = female.thrall
for number, female.THRALL in enumerate((GREIGE, LINEN, UMBER)):
    save("cosmetics_female", "thrall", number, lambda: unwrap(*layout["female"], female.paint)[0])
female.GARMENT = female.lace
for number, female.LACE in enumerate(ONE_PIECE + [RED]):
    save("cosmetics_female", "lace", number, lambda: unwrap(*layout["female"], female.paint)[0])
female.GARMENT = female.tactical
for number, (female.LEATHER, female.FABRIC) in enumerate(TACTICAL):
    save("cosmetics_female", "tactical", number, lambda: unwrap(*layout["female"], female.paint)[0])
female.GARMENT = female.nightgown
for number, female.SATIN in enumerate(SATIN):
    save("cosmetics_female", "nightgown", number, lambda: unwrap(*layout["female"], female.paint)[0])
female.GARMENT = female.kitty
for number, (female.CLOTH, female.STITCH) in enumerate(KITTY):
    save("cosmetics_female", "kitty", number, lambda: unwrap(*layout["female"], female.paint)[0])
save_bikini(female)
save_female_one_piece(female)
