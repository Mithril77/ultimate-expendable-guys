"""Builds the models of the Cloud Turrets, Farm and Wizard Tower maps, and the lobby, and the textures of Frostfall Surf and Downtown Dash, into content/maps: python tools/build_maps.py [name ...]

Uses the masonry and wood painting from build_props.py, so everything matches the props.
Walkable tops are left to the Stone Floor prop, 0.1 m above y = 0, so built floors sit flush with them.
"""
import sys
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from build_props import DENSITY, HERE, LAID, PLAIN, PROPS, STANDING, STONE, Board, Loft, Masonry, arch, build, level, rgb

OUT = PROPS.parent / "maps/cloud_turrets"
CLASH = PROPS.parent / "maps/cloud_clash"
CLASH_MODELS = {"twin_keep": 4096, "flag_blue": 1024}
WIDE = 6.0  # From the middle of a turret to each of its eight sides.
SIDE = WIDE * np.tan(np.pi / 8)  # Half the length of a side.
BODY = 5.6  # The same distance for the tower below the overhang.
FOOT = -26.0  # Well inside the clouds.

box = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def facing(degrees):
    a = np.radians(degrees)
    return np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])


def masonry(seed, half, height):
    return Masonry(np.random.default_rng(seed), (-half - .2, half + .2), (0, height), (.28, .42), (.4, .85))


def shaft():
    """The body of a turret below its overhang: 4 m courses between string courses, some with an arrow slit."""
    parts, half = [], BODY * np.tan(np.pi / 8)
    courses = [masonry(seed, half, 4) for seed in (61, 62, 63)]
    for k in range(8):
        for i in range(6):
            at, look = np.array([0, -5.3 - 4.1 * i, 0]), (k + 2 * i + i // 3) % 3
            boards = [Board(box(-half, half, 0, 4), BODY - .3, BODY, stamp=f"course{look}", keep=(0,), stone=courses[look]),
                Board(box(-half - .05, half + .05, -.2, .12), BODY - .3, BODY + .13, .06, stamp="string", keep=(0, 2, 4), stone="stack")]
            if (k + i) % 4 == 1:
                boards += [Board(box(-.07, .07, 1.5, 2.7), BODY - .1, BODY + .012, -.5, stamp="slit", keep=(0,), stone="block")]
                boards += [Board(box(*x, 1.35, 2.85), BODY - .1, BODY + .06, .06, stamp="jamb", stone="block") for x in ((-.25, -.07), (.07, .25))]
                boards += [Board(box(-.36, .36, *y), BODY - .1, BODY + .09, .12, stamp="lintel", stone="block") for y in ((1.17, 1.35), (2.85, 3.03))]
            parts.append((boards, [], facing(k * 45), at))
    return parts


def overhang():
    """One side of the overhang a deck stands on, on corbels."""
    half = BODY * np.tan(np.pi / 8)
    boards = [Board(box(-half, half, -1.4, -.5), BODY - .3, BODY, -.12, stamp="under", keep=(0,), stone="stack"),
        Board(box(-SIDE, SIDE, -.62, .1), WIDE - .7, WIDE, .03, stamp="lip", keep=(0, 2, 4), stone="stack")]
    for x in np.linspace(-SIDE + .4, SIDE - .4, 5):
        boards.append(Board(box(x - .17, x + .17, -1.0, -.62), WIDE - .7, WIDE - .06, .06, stamp="corbel", stone="block"))
        boards.append(Board(box(x - .15, x + .15, -1.34, -1.0), WIDE - .7, WIDE - .24, -.04, stamp="corbel2", stone="block"))
    return boards


def battlement():
    """One side of the wall round a deck."""
    boards = [Board(box(-SIDE, SIDE, 0, .8), WIDE - .45, WIDE - .02, stamp="parapet", keep=(0, 1), stone=masonry(64, SIDE, .8)),
        Board(box(-SIDE, SIDE, .76, .88), WIDE - .5, WIDE + .04, .1, stamp="coping", keep=(0, 1, 2, 4), stone="stack")]
    for x in (-.85, .85):
        boards.append(Board(box(x - .45, x + .45, .86, 1.62), WIDE - .43, WIDE - .04, stamp="merlon", stone="stack"))
        boards.append(Board(box(x - .5, x + .5, 1.6, 1.74), WIDE - .49, WIDE + .02, .12, stamp="cap", stone="block"))
    return boards


def corner_post(k, tall=1.95):
    """The post between sides k and k + 1, as its boards, turn and place."""
    boards = [Board(box(-.36, .36, -.75, tall), -.36, .36, stamp=f"post{tall}", stone="stack"),
        Board(box(-.44, .44, tall - .02, tall + .16), -.44, .44, .12, stamp="postcap", stone="block"),
        Board([(-.3, tall + .16), (.3, tall + .16), (.03, tall + .52), (-.03, tall + .52)], -.3, .3, .06, taper=.0, keep=(0, 1, 3, 5), stamp="tip", stone="block")]
    corner = facing(k * 45 + 22.5)
    return boards, corner, corner @ np.array([0, 0, WIDE / np.cos(np.pi / 8) - .32])


def turret():
    """An octagonal tower top, 12 m across, with a crenellated wall on every side but +Z."""
    parts = shaft()
    for k in range(8):
        parts.append((overhang() + (battlement() if k else []), [], facing(k * 45), HERE))
        # The two posts beside the bridge are taller.
        boards, corner, at = corner_post(k, 3.3 if k in (0, 7) else 1.95)
        parts.append((boards, [], corner, at))
    # Flagstones in the corners, where no whole tile fits.
    flags = Masonry(np.random.default_rng(65), (-6.2, 6.2), (-6.2, 6.2), (.45, .72), (.5, 1.05))
    cut = SIDE
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        for quad in ([(2, 2), (6, 2), (6, cut), (cut, 6)], [(2, 2), (cut, 6), (2.2, 6), (2, 6)]):
            outline = [(x * sx, y * sy) for x, y in (quad if sx * sy > 0 else quad[::-1])]
            parts.append(([Board(outline, -.1, .088, keep=(0,), stone=flags)], [], LAID, HERE))
    return parts


def column(x, z, height, seed):
    """Four sides of a square column hanging down from y = 0, `x` and `z` its half sizes."""
    parts = []
    for side, (half, out) in enumerate(((x, z), (z, x)) * 2):
        stones = [masonry(seed + i + 10 * (side % 2), half, 4) for i in (0, 1)]
        for i in range(int(np.ceil(height / 4.1))):
            boards = [Board(box(-half, half, 0, 4), out - .3, out, stamp=f"{seed}{side % 2}{(i + side // 2) % 2}", keep=(0,), stone=stones[(i + side // 2) % 2]),
                Board(box(-half - .1, half + .1, -.2, .12), out - .3, out + .1, .06, stamp=f"string{side % 2}", keep=(0, 2, 4), stone="stack")]
            parts.append((boards, [], facing(side * 90), np.array([0, -4.1 * (i + 1), 0])))
    return parts


def springer(start, end, drop, wide, seed):
    """Half of a broken arch under a deck, reaching out along +Z from `start` to `end`. `wide` is half its width."""
    a = np.linspace(0, np.pi / 2, 6)
    curve = np.stack([start + (end - start) * (1 - np.cos(a)), -drop + (drop - .5) * np.sin(a)], 1)
    fill = Masonry(np.random.default_rng(seed), (start - .3, end + .3), (-drop, 0), (.3, .42), (.4, .8))
    boards = []
    for (p, q), (r, s) in zip(curve, curve[1:]):
        boards.append(Board([(p, q), (r, s), (r, -.06), (p, -.06)], -wide, wide, keep=(0, 1), stone=fill))
        # A ring of dressed stones along the curve.
        boards.append(Board([(p, q - .12), (r, s - .12), (r, s + .14), (p, q + .14)], -wide - .06, wide + .06, len(boards) % 4 * .06, stone="stack"))
    boards.append(Board(box(end - .04, end, -.62, -.06), -wide, wide, -.05, keep=(0, 1, 3), stone="stack"))
    return boards, [], facing(-90), HERE


def stub():
    """What is left of the bridge where it meets a turret, reaching out along +Z over one tile. Origin under its middle."""
    boards, nails, turn, _ = springer(-2, 1.8, 3.4, 1.7, 71)
    return [(boards, nails, turn, HERE)]


def pier():
    """The middle of the bridge: two tiles of deck on a column, with the start of an arch either way."""
    parts = column(1.6, 1.9, 26, 72)
    for turn in (0, 180):
        boards, nails, way, _ = springer(1.85, 3.8, 3.6, 1.55, 73)
        parts.append((boards, nails, facing(turn) @ way, HERE))
    rng = np.random.default_rng(74)
    for x0, z0, long, tall in RUINS:  # Broken pieces of its side walls.
        stones = masonry(75, 2, 2)
        steps = np.linspace(0, long, max(2, round(long / .5)) + 1)
        for i, (a, b) in enumerate(zip(steps, steps[1:])):
            top = tall * (1 - .5 * i / len(steps)) - rng.uniform(0, .12)
            parts.append(([Board(box(a, b, .05, top), -.17, .17, rng.choice([0, .06]), stone=stones)], [], facing(-90), np.array([x0, 0, z0])))
    return parts


# x, z, length along Z and height of the walls left on the pier. The scene's collision matches.
RUINS = [(-1.75, -3.4, 2.4, 1.3), (1.75, .6, 2.9, 1.1)]


def pillar():
    """A lone column under a single tile of deck."""
    parts = column(1.15, 1.15, 25, 81)
    for k in range(4):
        boards = [Board(box(-out, out, y0, y1), out - .5, out, tone, stamp=f"ledge{out}", keep=(0, 2, 4), stone="stack")
            for out, y0, y1, tone in ((1.8, -.5, -.05, .06), (1.5, -.9, -.5, 0), (1.3, -1.3, -.9, -.06))]
        parts.append((boards, [], facing(k * 90), HERE))
    return parts


def lookout():
    """A little tower: a stouter column than the pillar's, with a stump of wall at each corner of its single tile."""
    parts = column(1.6, 1.6, 25, 82)
    for k in range(4):
        boards = [Board(box(-out, out, y0, y1), out - .5, out, tone, stamp=f"ledge{out}", keep=(0, 2, 4), stone="stack")
            for out, y0, y1, tone in ((2.35, -.5, -.05, .06), (2.05, -.9, -.5, 0), (1.8, -1.3, -.9, -.06))]
        parts.append((boards, [], facing(k * 90), HERE))
        stump = [Board(box(-.27, .27, -.05, .95), -.27, .27, stamp="stump", stone="stack"), Board(box(-.33, .33, .95, 1.1), -.33, .33, .12, stamp="stumpcap", stone="block")]
        parts.append((stump, [], STANDING, facing(k * 90) @ np.array([2.05, 0, 2.05])))
    return parts


def roof():
    """A steep plank roof for the turrets in the distance."""
    parts, low, high = [], 6.7, 11.0
    lean = np.arctan2(low, high)
    c, s = np.cos(lean), np.sin(lean)
    for k in range(8):
        foot, slope = low * np.tan(np.pi / 8), np.hypot(low, high)
        boards = []
        for i in range(4):
            a, b = i / 4, (i + 1) / 4
            boards.append(Board([(-foot * (1 - a), slope * a), (foot * (1 - a), slope * a), (foot * (1 - b) + .01, slope * b), (-foot * (1 - b) - .01, slope * b)],
                -.1, .12 - .03 * i, -.12 - .05 * (i % 2), stamp=f"shingle{i}", keep=(0, 2)))
        parts.append((boards, [], facing(k * 45) @ np.array([[1, 0, 0], [0, c, s], [0, -s, c]]), facing(k * 45) @ np.array([0, 1.7, low])))
    return parts


def flag(color):
    """A cloth that hangs flat against a wall, its top at the origin."""
    rod = Board(box(-.68, .68, -.04, .04), .0, .08, .05)
    cloth = [Board([(-.55, -2.05), (0, -1.75), (0, 0), (-.55, 0)], .03, .05, stone=color),
        Board([(0, -1.75), (.55, -2.05), (.55, 0), (0, 0)], .03, .05, stone=color)]
    return [([rod, *cloth], [], STANDING, HERE)]


def puff():
    """A low-poly ball. cloud_sea.gd piles these up, and the shader colours them."""
    g = (1 + 5 ** .5) / 2
    ico = np.array([(0, a, b * g) for a in (-1, 1) for b in (-1, 1)] + [(a, b * g, 0) for a in (-1, 1) for b in (-1, 1)] + [(b * g, 0, a) for a in (-1, 1) for b in (-1, 1)], float)
    ico /= np.linalg.norm(ico[0])
    near = 1.06
    faces = [f for f in ((i, j, k) for i in range(12) for j in range(i) for k in range(j)) if all(np.linalg.norm(ico[a] - ico[b]) < near for a, b in ((f[0], f[1]), (f[1], f[2]), (f[0], f[2])))]
    triangles = []
    for f in faces:
        a, b, c = ico[list(f)]
        if np.cross(b - a, c - a) @ a < 0:
            b, c = c, b
        ab, bc, ca = [(p + q) / np.linalg.norm(p + q) for p, q in ((a, b), (b, c), (c, a))]
        triangles += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
    lines = ["v %.4f %.4f %.4f" % tuple(p) for triangle in triangles for p in triangle]
    polygons = ["f %d %d %d" % (i, i + 1, i + 2) for i in range(1, len(lines), 3)]
    (OUT / "puff.obj").write_text("\n".join(lines + polygons) + "\n", newline="\n")
    print(f"puff: {len(polygons)} triangles")


# --- Farm ------------------------------------------------------------------------------
FARM = PROPS.parent / "maps/farm"
PLAIN.update({"white": ["3f3f3c", "5d5c55", "7f7c70", "a09b8a", "bdb7a3", "d0cab6", "e0dbc9", "eeeadb"],
    "barn": ["1f0e0c", "331612", "4a1f19", "612a21", "77362a", "8a4535", "9d5846", "b0705c"],
    "shutter": ["0f1a1c", "17282a", "20383a", "2b494a", "385b5a", "486e6b", "5c827d", "759791"],
    "glass": ["0d1419", "141f27", "1c2c37", "263b48", "33505e", "476a78", "668b96", "93b2b8"],
    "clay": ["2c1410", "47211a", "643024", "81402d", "9b5137", "b16444", "c47b57", "d49a78"],
    "plaster": ["3a3226", "5a4e3b", "7d6e55", "9d8c6f", "b8a787", "c9b999", "d6c8aa", "e3d7bd"],
    "blade": ["1a240d", "26340f", "334416", "42561d", "526927", "647c33", "7a9142", "93a657"],
    "hay": ["3a2a12", "5a421c", "7a5b28", "977436", "b08c47", "c5a35b", "d6b974", "e6cf93"]})
PLAIN["barn_blue"] = ["0c141f", "121f33", "19304a", "213f61", "2a4f77", "35618a", "46759d", "5c8bb0"]
FIGHT = PROPS.parent / "maps/farm_fight"
FIGHT_MODELS = {"red_shed": 4096, "blue_shed": 4096}
FARM_MODELS = {"farmhouse": 4096, "shed": 1024, "bale": 1024, "fence": 512, "wheat": 256, "grass": 256, "trunk": 512}  # And how wide their textures are.
framed = lambda x0, x1, y0, y1, r: [box(x0 - r, x1 + r, y1, y1 + r), box(x0 - r, x1 + r, y0 - r, y0), box(x0 - r, x0, y0, y1), box(x1, x1 + r, y0, y1)]


def pane(x, y, wide, tall, wall, shutters=True):
    """A window on a wall that stands `wall` from the middle, its middle at (x, y)."""
    x0, x1, y0, y1 = x - wide / 2, x + wide / 2, y - tall / 2, y + tall / 2
    boards = [Board(box(x0, x1, y0, y1), wall - .05, wall + .03, keep=(0,), stamp="glass", stone="glass")]
    boards += [Board(o, wall - .05, wall + .1, .1, stamp="frame", stone="white") for o in framed(x0, x1, y0, y1, .12)]
    boards += [Board(o, wall - .05, wall + .06, .1, stamp="bar", stone="white") for o in (box(x - .03, x + .03, y0, y1), box(x0, x1, y - .03, y + .03))]
    if shutters:
        for a in (x0 - .72, x1 + .17):
            boards.append(Board(box(a, a + .55, y0 - .05, y1 + .05), wall - .05, wall + .07, -.1, stamp="shutter", stone="shutter"))
            boards += [Board(box(a + .07, a + .48, b, b + .1), wall, wall + .1, .05, stamp="slat", stone="shutter") for b in np.arange(y0 + .08, y1 - .1, .24)]
    return boards


ROCK = Masonry(np.random.default_rng(1), (-.6, 12.6), (0, 11.7), (.24, .36), (.34, .8))


class House:
    """Collects the parts of a building, and the collision to go with them, so the two always match."""

    def __init__(self):
        self.parts, self.shapes = [], []

    def put(self, boards, at=HERE, turn=STANDING, solid=False):
        at = np.array(at, float)
        for b in boards:  # Pieces of the same stuff and size share their painting.
            b.stamp = b.stamp or f"any{b.stone if isinstance(b.stone, str) else 'wood'}"
        self.parts.append((boards, [], turn, at))
        for b in boards if solid else []:
            self.hull([turn @ np.array([x, y, z]) + at for x, y in b.outline for z in (b.back, b.front)])

    def hull(self, points):
        self.shapes.append(("ConvexPolygonShape3D", "points = PackedVector3Array(%s)" % ", ".join("%.3f" % v for p in points for v in p), HERE))

    def slab(self, x0, x1, y0, y1, z0, z1):
        """A level box. Only these count as floors that things can be placed on."""
        self.shapes.append(("BoxShape3D", "size = Vector3(%.3f, %.3f, %.3f)" % (x1 - x0, y1 - y0, z1 - z0), np.array([x0 + x1, y0 + y1, z0 + z1]) / 2))

    def planks(self, x0, x1, y, z0, z1):
        """A plank floor with its top 0.1 m above y, on beams."""
        rows = np.linspace(z0, z1, round((z1 - z0) / .42) + 1)
        for i, (a, b) in enumerate(zip(rows, rows[1:])):
            ends = np.unique(np.clip(np.arange(x0 - (i * 1.3) % 3, x1 + 3, 3), x0, x1))
            self.put([Board(box(p, q, -b, -a), -.05, .1 - .006 * ((i + j) % 3), .05 * ((i * 2 + j) % 4) - .1, stamp=f"plank{(i * 2 + j) % 5}")
                for j, (p, q) in enumerate(zip(ends, ends[1:])) if q - p > .05], (0, y, 0), LAID)
        for x in np.linspace(x0 + .3, x1 - .3, max(2, round((x1 - x0) / 2) + 1)):
            self.put([Board(box(z0, z1, -.32, -.05), -.12, .12, -.08, stamp="joist")], (x, y, 0), facing(-90))
        self.slab(x0, x1, y - .1, y + .1, z0, z1)

    def wall(self, start, end, y, height, holes=(), stone=True, seed=1, solid=True, thick=.2):
        """A wall from start to end (x, z), facing left of that way. Holes are (middle, width, bottom, top, "door" or "window")."""
        (x0, z0), (x1, z1) = start, end
        long, turn, at = np.hypot(x1 - x0, z1 - z0), facing(np.degrees(np.arctan2(z0 - z1, x1 - x0))), (x0, y, z0)
        shift = seed * .37 % 1
        look = dict(stone=ROCK, swatch=("rock", 12, 11.5, (12 - long) * shift, (11.5 - height) * shift)) if stone else dict(stone="plaster", swatch=("plaster", 12, 4, (12 - long) * shift, 0))
        fill = dict(look, keep=(0, 1, 2, 4))
        t = thick if stone else .1
        boards, edge = [], 0
        for c, w, low, high, kind in sorted(holes):
            l, r = c - w / 2, c + w / 2
            boards += [Board(box(edge, l, 0, height), -t, t, **fill), Board(box(l, r, high, height), -t, t, **fill)]
            if low > 0:
                boards.append(Board(box(l, r, 0, low), -t, t, **fill))
            edge = r
            if stone:
                spring = high - w * .4
                inner, outer = arch((l, r, low, high), spring, 0), arch((l, r, low, high), spring, .26)
                for i in range(len(inner) - 1):
                    (a, p), (b, q) = inner[i:i + 2]
                    boards.append(Board([(a, p), (b, q), (b, high + .001), (a, high + .001)], -t, t, **look))
                    boards.append(Board([inner[i], inner[i + 1], outer[i + 1], outer[i]], -t - .06, t + .06, .125 * (i % 2), stone="block"))
                rows = np.linspace(low, spring, max(2, round((spring - low) / .36)) + 1)
                for i, (a, b) in enumerate(zip(rows, rows[1:])):
                    far = .2 if i % 2 else .34
                    boards += [Board(box(*x, a, b), -t - .06, t + .06, .125 * (i % 3 == 0), stamp=f"dress{i % 3}", stone="block") for x in ((l - far, l), (r, r + far))]
                if low > 0:
                    boards.append(Board(box(l - .35, r + .35, low - .16, low), -t - .1, t + .1, .1, stamp="sill", stone="block"))
            else:
                boards += [Board(o, -.17, .17, .03, stamp="woodframe") for o in framed(l, r, low, high, .13)[0 if low else 0:4] if low or o[2][1] > .05]
            if kind == "window":
                metal = dict(stone="iron") if stone else {}
                boards += [Board(box(x - .025, x + .025, low, high), -.025, .025, stamp="bar", **metal) for x in np.linspace(l, r, round(w / .24) + 1)[1:-1]]
                boards += [Board(box(l, r, v, v + .05), -.03, .03, stamp="crossbar", **metal) for v in np.linspace(low, high, round((high - low) / .5) + 1)[1:-1]]
        boards.append(Board(box(edge, long, 0, height), -t, t, **fill))
        if stone:
            boards += [Board(box(x - .27, x + .27, 0, height), -.27, .27, stamp="quoin", stone="stack") for x in (0, long)]
        else:  # Timbers: plates, posts, a rail and braces, kept clear of the holes.
            clear = lambda a, b: all(b < c - w / 2 - .12 or a > c + w / 2 + .12 for c, w, *_ in holes)
            boards += [Board(box(0, long, *v), -.16, .16, -.05, stamp="plate", keep=(0, 1, 2, 4)) for v in ((0, .22), (height - .22, height))]
            boards += [Board(box(x - .15, x + .15, 0, height), -.18, .18, stamp="cornerpost") for x in (0, long)]
            posts = np.linspace(0, long, max(1, round(long / 1.5)) + 1)
            boards += [Board(box(x - .09, x + .09, .22, height - .22), -.15, .15, .04, stamp="stud", keep=(0, 1, 3, 5)) for x in posts[1:-1] if clear(x - .09, x + .09)]
            for i, (a, b) in enumerate(zip(posts, posts[1:])):
                if clear(a + .1, b - .1):
                    boards.append(Board(box(a + .09, b - .09, height * .48, height * .48 + .16), -.14, .14, stamp="rail", keep=(0, 1, 2, 4)))
                    if i in (0, len(posts) - 2):
                        p, q = (a, b) if i else (b, a)
                        foot, top = [(p, .22), (q, height * .48)][::1 if p < q else -1]
                        boards.append(Board([(foot[0], foot[1]), (top[0], top[1]), (top[0], top[1] + .2), (foot[0], foot[1] + .2)], -.13, .13, -.05))
        self.put(boards, at, turn)
        edge, blocks = 0, []
        for c, w, low, high, kind in sorted(holes):
            if kind == "door":
                blocks += [box(edge, c - w / 2, 0, height), box(c - w / 2, c + w / 2, high, height)]
                edge = c + w / 2
        for outline in blocks + [box(edge, long, 0, height)]:
            if solid:
                self.hull([turn @ np.array([x, v, z]) + at for x, v in outline for z in (-t, t)])

    def gable(self, start, end, y, rise):
        """The timbered triangle on top of an end wall."""
        (x0, z0), (x1, z1) = start, end
        long, turn = np.hypot(x1 - x0, z1 - z0), facing(np.degrees(np.arctan2(z0 - z1, x1 - x0)))
        h, up = long / 2, lambda x: rise * (1 - abs(x) / (long / 2))
        self.put([Board([(-h, 0), (h, 0), (.02, rise), (-.02, rise)], -.1, .1, stone="plaster", swatch=("plaster", 12, 4, h, 0), keep=(0, 1))], ((x0 + x1) / 2, y, (z0 + z1) / 2), turn, True)
        boards = [Board(box(-h, h, 0, .2), -.16, .16, -.05), Board(box(-.1, .1, .2, rise - .1), -.15, .15)]
        boards += [Board(box(x - .08, x + .08, .2, up(x) - .05), -.14, .14, .04) for x in (-h * .5, h * .5)]
        boards.append(Board(box(-h * .55, h * .55, rise * .42, rise * .42 + .17), -.145, .145))
        self.put(boards, ((x0 + x1) / 2, y, (z0 + z1) / 2), turn)

    def roof(self, name, at, angle, half, y, rise, ends, flush=None, over=.45):
        """A tiled gable roof, open below. Its ridge runs along x before turning. `ends` has for both slopes, the one
        towards +Z first, where they start and stop along the ridge: at the eave, then at the top. `flush` has no overhang."""
        long = np.hypot(half, rise)
        c, s = rise / long, half / long
        for side, (a0, a1, b0, b1) in enumerate(ends):
            if side:
                a0, a1, b0, b1 = -b0, -b1, -a0, -a1
            slope = facing(angle + 180 * side) @ np.array([[1, 0, 0], [0, c, s], [0, -s, c]])
            foot = np.array([at[0], y, at[1]]) + facing(angle + 180 * side) @ np.array([0, 0, half])
            tiled = lambda image, p, seed=0: clay_rows(image, (p[..., 1] - y) / c, seed)
            self.hull([slope @ np.array([u, v, z]) + foot for u, v in ((a0, 0), (b0, 0), (b1, long), (a1, long)) for z in (-.18, .06)])
            self.put([Board([(a0, 0), (b0, 0), (b1, long), (a1, long)], -.16, 0, -.1, swatch=("rafters", 17, 5.6, -min(a0, a1), 0), keep=(1,))], foot, slope)
            for i, u in enumerate(np.arange(min(a0, a1), max(b0, b1), .25)):
                m, low, high = u + .125, 0 if flush and not side and flush[0] < u < flush[1] else -over, long
                for e0, e1, way in ((a0, a1, 1), (b0, b1, -1)):
                    if e0 != e1:
                        cut = (m - e0) / (e1 - e0) * long
                        if (e1 - e0) * way < 0:
                            low = max(low, cut)
                        else:
                            high = min(high, cut)
                    elif (m - e0) * way < 0:
                        high = low
                if high - low > .15:
                    paints = [lambda image, p, seed=j: tiled(image, p, seed) for j in range(5)]
                    k = i * 3 % 5
                    self.put([Board(box(u, u + .25, low, high), -.02, .02, -.25, stamp=f"{name}gutter{k}", keep=(0, 1, 2), stone="clay", decal=paints[k]),
                        Board(box(u + .03, u + .2, low - .04, high), .02, .1, stamp=f"{name}tile{k}", keep=(0, 2, 3, 5), stone="clay", decal=paints[k])], foot, slope)
                    if i % 4 == 0 and low < 0:
                        self.put([Board(box(m - .07, m + .07, -over + .06, .4), -.2, -.03, -.1, stamp="rafter", keep=(0, 1, 2, 3, 5))], foot, slope)
            for e0, e1, way in ((a0, a1, 1), (b0, b1, -1)):  # A board along each free end.
                if e0 == e1:
                    self.put([Board(box(e0 - .07, e0 + .07, -over - .05, long), -.28, .13, -.05, stamp=f"{name}verge")], foot, slope)
        a, b = ends[0][1], ends[0][3]
        for i, u in enumerate(np.arange(a, b - .1, .5)):
            self.put([Board([(u, -.1), (min(u + .5, b), -.1), (min(u + .5, b), .13), (u, .1)], -.17, .17, .1 * (i % 2), stamp=f"ridge{i % 2}", stone="clay")], (at[0], y + rise, at[1]), facing(angle))

    def table(self, x, y, z):
        """A table with a bench along either side."""
        self.put([Board(box(-1.52, 1.52, .84, .96), -.52, .52, .05)] + [Board(box(a - .08, a + .08, 0, .84), b - .08, b + .08, stamp="tableleg") for a in (-1.3, 1.3) for b in (-.36, .36)]
            + [Board(box(-1.4, 1.4, .46, .54), b - .17, b + .17, stamp="bench") for b in (-.95, .95)] + [Board(box(a - .05, a + .05, 0, .46), b - .12, b + .12, stamp="benchleg") for a in (-1.1, 1.1) for b in (-.95, .95)], (x, y, z))
        self.slab(x - 1.52, x + 1.52, y, y + .96, z - .52, z + .52)  # Three grid spaces, if it lines up with them.

    def scene(self, name, lights, folder=FARM):
        """Writes the model's scene, with everything collected here as its collision."""
        text = f"""[gd_scene format=3]

[ext_resource type="ArrayMesh" path="res://content/maps/{folder.name}/{name}.obj" id="mesh"]
[ext_resource type="Texture2D" path="res://content/maps/{folder.name}/{name}.png" id="png"]

[sub_resource type="StandardMaterial3D" id="mat"]
albedo_texture = ExtResource("png")
metallic_specular = 0.1
texture_filter = 2

"""
        for i, (kind, size, _) in enumerate(self.shapes):
            text += f'[sub_resource type="{kind}" id="shape{i + 1}"]\n{size}\n\n'
        text += f'[node name="{name.capitalize()}" type="StaticBody3D"]\ncollision_layer = 1\ncollision_mask = 0\n\n[node name="Mesh" type="MeshInstance3D" parent="."]\nmesh = ExtResource("mesh")\nsurface_material_override/0 = SubResource("mat")\n\n'
        for i, (_, _, at) in enumerate(self.shapes):
            text += f'[node name="Shape{i + 1}" type="CollisionShape3D" parent="."]\nposition = Vector3({at[0]:.3f}, {at[1]:.3f}, {at[2]:.3f})\nshape = SubResource("shape{i + 1}")\n\n'
        for i, (x, y, z, energy, reach) in enumerate(lights):
            text += f'[node name="Light{i + 1}" type="OmniLight3D" parent="."]\nposition = Vector3({x}, {y}, {z})\nlight_color = Color(1, 0.72, 0.42, 1)\nlight_energy = {energy}\nomni_range = {reach}\n\n'
        (folder / f"{name}.tscn").write_text(text.rstrip() + "\n", newline="\n")


def clay_rows(image, down, seed):
    """Paints rows of clay tiles, each in its own tone, with a shadow where the next one overlaps. `down` is metres up the slope."""
    ramp = np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in PLAIN["clay"]])
    row = np.floor(down / .4)
    into = down / .4 - row
    tone = image.mean(-1) / 32 - .6 + 2.4 * (np.sin(row * 12.9898 + seed * 78.233) * 43758.5453 % 1) - 2.4 * (into > .88) + .9 * (into < .1)
    image[:] = ramp[np.clip(tone, 0, 7).astype(int)]


def farmhouse():
    """A rambling medieval farmhouse: a tall hall, a front wing whose upper floor juts out, a round stair tower, a stable
    set at an angle and a lookout on the ridge. The straight walls stand on the map's 4 m gridlines, which are at every
    fourth metre from (2, 2) here, as the house's origin is at (2, 0, -22). Also writes farmhouse.tscn, with the matching collision."""
    h = House()

    # The hall: stone below, timber above. x -10 to 6, z -6 to 2.
    h.wall((-10, 2), (-2, 2), 0, 4, [(2, .9, 1.2, 2.6, "window"), (6, 1.8, 0, 2.7, "door")], seed=1)
    h.wall((-2, 2), (6, 2), 0, 4, [(4, 2.4, 0, 3, "door")], seed=10)
    h.wall((6, 2), (6, -6), 0, 4, [(3.2, 1.5, 0, 2.6, "door"), (6.6, .9, 1.2, 2.6, "window")], seed=2)
    h.wall((6, -6), (-2, -6), 0, 4, [(1.4, .9, 1.2, 2.6, "window"), (7, .9, 1.2, 2.6, "window")], seed=3)
    h.wall((-2, -6), (-10, -6), 0, 4, [(4, .9, 1.2, 2.6, "window")], seed=11)
    h.wall((-10, -6), (-10, 2), 0, 4, [(1.6, .9, 1.2, 2.6, "window"), (4.5, 1.4, 0, 2.7, "door")], seed=4)
    h.wall((-10, 2), (-2, 2), 4, 3, [(2, 1, 1, 2.2, "window"), (6, 1.4, 0, 2.4, "door")], False)
    h.wall((-2, 2), (6, 2), 4, 3, [(4, 1.8, 0, 2.4, "door")], False)
    h.wall((6, 2), (6, -6), 4, 3, [(4, 1.2, 1, 2.2, "window")], False)
    h.wall((6, -6), (-2, -6), 4, 3, [(1.4, 1, 1, 2.2, "window"), (7, 1, 1, 2.2, "window")], False)
    h.wall((-2, -6), (-10, -6), 4, 3, [(4, 1, 1, 2.2, "window")], False)
    h.wall((-10, -6), (-10, 2), 4, 3, [(1.6, 1, 1, 2.2, "window"), (4.5, 1.4, 0, 2.4, "door")], False)
    h.gable((6, 2), (6, -6), 7, 3.6)
    h.gable((-10, -6), (-10, 2), 7, 3.6)
    h.roof("hall", (0, -2), 0, 4, 7, 3.6, [(-10.4, -10.4, 6.45, 6.45)] * 2, (-2.2, 6.1))
    flags = Masonry(np.random.default_rng(65), (-1.5, 1.5), (-1.5, 1.5), (.45, .72), (.5, 1.05))
    for x0, x1, z0, z1 in ((-10, 6, -6, 2), (-2, 6, 2, 10)):
        xs, zs = np.linspace(x0, x1, round((x1 - x0) / 2.9) + 1), np.linspace(z0, z1, round((z1 - z0) / 2.9) + 1)
        for a, b in zip(xs, xs[1:]):
            for c, d in zip(zs, zs[1:]):
                h.put([Board(box((a - b) / 2, (b - a) / 2, (c - d) / 2, (d - c) / 2), 0, .1, stamp="flags", keep=(0,), stone=flags)], ((a + b) / 2, 0, (c + d) / 2), LAID)
        h.slab(x0, x1, -.1, .1, z0, z1)
    h.planks(-10, 6, 4, -6, 2)
    for x in (-7, -2, 3):  # Tie beams and king posts under the open roof.
        h.put([Board(box(-4, 4, 0, .26), -.13, .13, -.05, stamp="tie"), Board(box(-.1, .1, .26, 3.4), -.1, .1, stamp="king")], (x, 6.85, -2), facing(90))

    # The front wing, its upper floor jutting out at the front. Its roof runs back into the hall's.
    h.wall((-2, 2), (-2, 10), 0, 4, [(5.5, .9, 1.2, 2.6, "window")], seed=5)
    h.wall((-2, 10), (6, 10), 0, 4, [(4, 1.8, 1.1, 2.8, "window")], seed=6)
    h.wall((6, 10), (6, 2), 0, 4, [(2.2, .9, 1.2, 2.6, "window"), (5.6, .9, 1.2, 2.6, "window")], seed=7)
    h.wall((-2, 2), (-2, 10.7), 4, 2.4, [(6.2, 1.1, .9, 1.9, "window")], False)
    h.wall((-2, 10.7), (6, 10.7), 4, 2.4, [(4, 2.2, .8, 2, "window")], False)
    h.wall((6, 10.7), (6, 2), 4, 2.4, [(4.35, 1.1, .9, 1.9, "window")], False)
    h.gable((-2, 10.7), (6, 10.7), 6.4, 3.3)
    h.gable((-2, 2.1), (6, 2.1), 6.4, 3.3)
    h.roof("wing", (2, 0), -90, 4, 6.4, 3.3, [(2.35, -.85, 11.1, 11.1)] * 2)
    h.planks(-2, 6, 4, 2, 10.7)
    for x in (-1.4, .8, 3.2, 5.4):  # Brackets under the overhang.
        h.put([Board([(10.1, 2.7), (10.25, 2.7), (10.75, 3.7), (10.1, 3.7)], -.09, .09, stamp="bracket")], (x, 0, 0), facing(-90))
    for x in (-2, 6):  # Buttresses.
        h.put([Board([(9.9, 0), (10.95, 0), (10.35, 2.3), (9.9, 2.6)], -.35, .35, .03, stone="stack")], (x, 0, 0), facing(-90), True)

    # The stair tower, eight-sided, against the hall's left end. The stairs go once round from door to door.
    out, tall, middle = 2.3, 11.2, np.array([-12.3, 0, -1.5])
    side = out * np.tan(np.pi / 8)
    for k in range(8):
        turn, low = facing(k * 45), 6.9 if k == 2 else 0
        a, b = [middle + turn @ np.array([x, 0, out]) for x in (-side, side)]
        y = (2.2, 5.2, 0, 7.8, 3.4, 9, 2.8, 6.4)[k]
        slits = [(side, .4, y, y + 1.1, "window")] if y else []
        h.wall((a[0], a[2]), (b[0], b[2]), low, tall - low, slits, seed=70 + k)
        h.put([Board(box(-side - .08, side + .08, tall - .3, tall), out - .1, out + .34, .06, stamp="towerlip", stone="stack")], middle, turn)
        lean = np.hypot(2.75, 5.2)  # The pointed roof.
        slope = turn @ np.array([[1, 0, 0], [0, 5.2 / lean, 2.75 / lean], [0, -2.75 / lean, 5.2 / lean]])
        rows = np.linspace(0, 1, 15)
        for i, (p, q) in enumerate(zip(rows, rows[1:])):
            w = 2.8 * np.tan(np.pi / 8)
            h.put([Board([(-w * (1 - p), lean * p), (w * (1 - p), lean * p), (w * (1 - q) + .01, lean * q), (-w * (1 - q) - .01, lean * q)], -.1, .03 + .035 * (i % 2), .06 * ((i * 5 + k * 3) % 4) - .1,
                stamp=f"spire{i}{(i * 5 + k * 3) % 4}", keep=(0, 1, 2), stone="clay")], middle + turn @ np.array([0, tall, 2.75]), slope)
    r = 2.75 / np.cos(np.pi / 8)
    ring = [middle + np.array([r * np.cos(t), tall, r * np.sin(t)]) for t in (np.arange(8) + .5) * np.pi / 4]
    h.hull(ring + [middle + [0, tall + 5.2, 0]])
    spot = lambda r, t: (r * np.cos(t), r * np.sin(t))
    for i in range(-1, 14):  # Step -1 stands for the two landings.
        a, b = [np.pi / 8 * (n + 1) for n in ((-2, 0) if i < 0 else (i, i + 1))]
        quad = [spot(.22, a), spot(2.45, a), spot(2.45, b), spot(.22, b)]
        for low, high in ((-.1, .1), (3.8, 4.1)) if i < 0 else [(.1 + i * 4 / 14 - .12, .1 + (i + 1) * 4 / 14)]:
            h.put([Board(quad, low, high - .06, stamp="stair", stone="block"), Board(quad, high - .06, high, .05 * (i % 2), stamp=f"tread{i % 3}")], middle, LAID, i < 0)
        if i >= 0:
            # A smooth ramp under the steps. A wedge twists, so it is as steep as its inner edge all over: hence the rings.
            for near, far in ((.4, .9), (.9, 1.3), (1.3, 1.8), (1.8, 2.5)):
                h.hull([middle + [x, .1 + (i + e) * 4 / 14 - d, -y] for e, t in ((0, a), (1, b)) for x, y in (spot(near, t), spot(far, t)) for d in (0, .3)])
    for turn in (0, 45):  # Thick enough to keep people off the steep inner end of the steps.
        h.put([Board(box(-.5, .5, 0, 5.3), -.5, .5, stamp="newel", stone="stack")], middle, facing(turn), True)
    h.put([Board(box(.45, 2.2, v, v + .1), -.05, .05, stamp="towerrail") for v in (4.6, 5.05)], middle, facing(22.5), True)
    floor = [spot(2.4 / np.cos(np.pi / 8), t) for t in (np.arange(8) + .5) * np.pi / 4]
    for quad in ([floor[i] for i in q] for q in ((0, 1, 2, 3), (0, 3, 4, 7), (4, 5, 6, 7))):
        h.put([Board(quad, 0, .04, -.1, keep=(1,))], middle + [0, tall - .05, 0], LAID)
        h.put([Board(quad, 0, .06, keep=(0,), stone="block")], middle, LAID)
    h.slab(middle[0] - 1.65, middle[0] + 1.65, -.1, .06, middle[2] - 1.65, middle[2] + 1.65)

    # The balcony over the front door.
    h.planks(-6, -2, 4, 2, 6)
    for x in (-5.75, -2.4):
        h.put([Board(box(-.15, .15, .3, 3.7), -.15, .15, stamp="post"), Board(box(-.25, .25, 0, .32), -.25, .25, stamp="postbase", stone="block")], (x, 0, 5.75), solid=True)
        way = 1 if x < -4 else -1
        h.put([Board([(way * .1 - .08, 2.6), (way * .1 + .08, 2.6), (way * .95 + .08, 3.6), (way * .95 - .08, 3.6)], -.07, .07, .05)], (x, 0, 5.75))
    h.put([Board(box(-6, -2, 3.5, 3.72), -.13, .13, -.05)], (0, 0, 5.75))

    # The stable, turned towards the yard and open along its front.
    base, turn = np.array([9.9, 0, -3.5]), facing(-20)
    place = lambda u, w: tuple((base + turn @ np.array([u, 0, w]))[[0, 2]])
    h.wall(place(4.2, -2.8), place(-4.7, -2.8), 0, 2.6, [(2.6, .8, 1.1, 2, "window")], seed=8)
    h.wall(place(4.2, 2.8), place(4.2, -2.8), 0, 2.6, seed=9)
    h.gable(place(4.2, 2.8), place(4.2, -2.8), 2.6, 2.1)
    h.roof("stable", (9.9, -3.5), -20, 2.8, 2.6, 2.1, [(-2.75, -3.8, 4.6, 4.6), (-4.8, -3.8, 4.6, 4.6)])
    for u in (-2.4, .8, 4):
        h.put([Board(box(-.15, .15, 0, 2.5), -.15, .15, stamp="stablepost")], base + turn @ np.array([u, 0, 2.7]), turn, True)
    h.put([Board(box(-2.8, 4.3, 2.38, 2.62), -.13, .13, -.05)], base + turn @ np.array([0, 0, 2.7]), turn)
    h.put([Board(box(-2.7, 4.1, -2.5, 2.7), 0, .03, -.15, keep=(0,), stone="hay")], base, turn @ LAID)
    h.put([Board(box(2.4, 3.9, 0, 1), -2.5, -1.4, stamp="hay1", stone="hay"), Board(box(2.6, 3.8, 1, 1.7), -2.4, -1.5, .06, stamp="hay2", stone="hay"),
        Board(box(-1.6, .9, .35, .75), -2.5, -1.8, stamp="trough")], base, turn, True)

    # A broad chimney up the back, narrowing at the shoulders, with the hearth inside.
    for y0, y1, w0, w1, deep in ((0, 4.4, 1.35, 1.35, .85), (4.4, 5.6, 1.35, .7, .85), (5.6, 12.4, .7, .65, .62)):
        h.put([Board([(-w0, y0), (w0, y0), (w1, y1), (-w1, y1)], -deep, deep, stone="stack")], (1.5, 0, -6.95), solid=True)
    h.put([Board(box(-.85, .85, 12.3, 12.55), -.82, .82, .1, stone="stack")] + [Board(box(x - .13, x + .13, 12.55, 13.1), z - .13, z + .13, stamp="leg", stone="block") for x in (-.6, .6) for z in (-.55, .55)], (1.5, 0, -6.95))
    for k in range(4):
        h.put([Board([(-.95, 13.1), (.95, 13.1), (.05, 13.65), (-.05, 13.65)], 0, .9, .1 * (k % 2), taper=0, stamp="cowl", stone="clay")], (1.5, 0, -6.95), facing(k * 90))
    h.put([Board(box(*x, 0, 1.5), -.3, .5, stamp="jamb", stone="stack") for x in ((-1.45, -.85), (.85, 1.45))]
        + [Board(box(-1.55, 1.55, 1.5, 1.96), -.3, .6, .05, stone="block"), Board(box(-.85, .85, 0, 1.5), -.3, -.1, -.35, stone="block")]
        + [Board(box(-.5, .5, .05 + .15 * i, .2 + .15 * i), .02, .28 - .05 * i, -.12, stamp="log") for i in range(2)], (1.5, .1, -5.5), solid=True)
    h.slab(-.05, 3.05, 1.6, 2.06, -6, -4.9)  # The mantelpiece carries small props on three grid spaces.

    # The lookout on the ridge, where the finish is, and a dormer below it.
    h.planks(-6, -2, 11, -4, 0)
    for x in (-5.7, -2.3):
        for z in (-3.7, -.3):
            h.put([Board(box(-.12, .12, 8.8, 10.75), -.12, .12, stamp="deckpost")], (x, 0, z), solid=True)
    h.put([Board(box(-.8, .8, 7.3, 8.7), -1.4, .2, stone="plaster"), Board([(-.8, 8.7), (.8, 8.7), (.02, 9.5), (-.02, 9.5)], -2.3, .2, stone="plaster")], (-8, 0, 1), solid=True)
    h.put([Board(o, .15, .28, stamp="dormer") for o in framed(-.4, .4, 7.8, 8.5, .1)] + [Board(box(-.4, .4, 7.8, 8.5), .1, .22, stamp="dark", stone="iron")]
        + [Board(box(x - .08, x + .08, 7.3, 8.7), 0, .26, stamp="dormerpost") for x in (-.75, .75)], (-8, 0, 1))
    for way in (-1, 1):
        h.put([Board([(0, 9.5), (way * 1.05, 8.45), (way * 1.05, 8.6), (0, 9.65)][::-way], -2.6, .45, .05, stone="clay")], (-8, 0, 1))

    # A table and benches in the hall, and two beds up in the wing.
    h.table(-6.5, .1, -2.5)
    for x in (-.6, 4.6):
        h.put([Board(box(-.6, .6, .1, .4), -1.1, 1.1, stamp="bedframe"), Board(box(-.62, .62, 0, 1.1), 1.05, 1.17, stamp="headboard"), Board(box(-.62, .62, 0, .65), -1.17, -1.05, stamp="footboard"),
            Board(box(-.56, .56, .4, .56), -1.05, .45, stamp="blanket", stone="padding"), Board(box(-.54, .54, .4, .52), .45, 1.05, stamp="sheet", stone="white"), Board(box(-.4, .4, .52, .64), .6, .98, .1, stamp="pillow", stone="white")], (x, 4.1, 9))
        h.slab(x - .6, x + .6, 4.1, 4.66, 7.9, 10.1)
    h.scene("farmhouse", [(1.5, .9, -4.4, 2.5, 9.0), (-6, 3.0, -1.5, 1.8, 9.0), (2, 3.0, 6, 1.6, 9.0), (-6, 6.5, -2, 1.6, 10.0), (2, 6.5, -2, 1.4, 9.0), (2, 6.2, 7, 1.5, 9.0), (-12.3, 5.6, -1.5, 1.2, 6.0)])
    return h.parts


def twin_keep():
    return keep(True)


def keep(twin=False):
    """The big tower beside the bridge: a turret with two rooms and a deck stacked on it. Stairs follow the wall round its
    -X side, the upper flight right above the lower one. Doors on +Z, +X and -Z, and one upstairs over the +X landing.
    Its middle is the middle of a tile. Also writes keep.tscn, with the matching collision.
    The twin has stairs on both sides and doors on +Z and -Z only, so it's the same after half a turn."""
    h = House()
    h.parts += shaft()
    turns = (1, -1) if twin else (1,)
    ring, well, bottom, top, gap = 5.48, 3.9, 208, 328, 244  # The walls, the stairs' inner edge, where they start and end, and where the floor above opens.
    slope = lambda t: 1 / np.cos(np.radians((t + 22.5) % 45 - 22.5))
    spot = lambda r, t: np.array([np.sin(np.radians(t)), np.cos(np.radians(t))]) * r * slope(t)
    side = ring * np.tan(np.pi / 8)
    reach = lambda r, z: min(r, r * 2 ** .5 - abs(z))

    def west(r, z, open_):
        if not open_:
            return -reach(r, z)
        inner = -reach(well, z) if abs(z) < well else np.inf
        return min(inner, max(-reach(r, z), z * np.tan(np.radians(gap if z < 0 else top))))

    def east(r, z, open_):
        return -west(r, -z, open_) if twin else reach(r, z)

    def strips(r, wide, open_):
        """Cuts an octagon into strips along X, leaving out the stairwell."""
        rows = np.linspace(-r, r, round(2 * r / wide) + 1)
        return [[(west(r, b, open_), -b), (east(r, b, open_), -b), (east(r, a, open_), -a), (west(r, a, open_), -a)] for a, b in zip(rows, rows[1:])]

    def floor(y, r, open_):
        for quad in strips(r, .8, open_):
            h.hull([(x, y + v, -z) for x, z in quad for v in (-.1, .1)])
        # Only level boxes count as floors that things can be placed on.
        split = ((-2, 2, 5.45), (-3.85, 3.85, 1.6), (-2.7, 2.7, 2.8), (-1.6, 1.6, 3.8))
        for x0, x1, z in split if twin and open_ else ((-2, 2.2, 5.45), (-3.9, 5.45, 1.6), (-2.7, 3.8, 2.8), (-1.6, 3.8, 3.8)) if open_ else ((-2.2, 2.2, 5.45), (-5.45, 5.45, 2.2), (-3.8, 3.8, 3.8)):
            h.slab(x0, x1, y - .1, y + .1, -z, z)

    def paved(y, r, open_):
        for quad in strips(r, .8, open_):
            h.put([Board(quad, 0, .09, keep=(0,), stone=flags, swatch=("flags", 12, 12, 6, 6))], (0, y, 0), LAID)

    def planked(y):
        for i, quad in enumerate(strips(ring, .42, True)):
            (a, v), (b, _), (c, w), (d, _) = quad
            cut = -1 + 1.3 * (i % 3)
            for j, piece in enumerate(([(a, v), (cut, v), (cut, w), (d, w)], [(cut, v), (b, v), (c, w), (cut, w)])):
                h.put([Board(piece, -.05, .09 - .006 * ((i + j) % 3), .05 * ((i * 2 + j) % 4) - .1, stamp=f"plank{(i * 2 + j) % 5}")], (0, y, 0), LAID)
        for x in (-1.5, 0, 1.5) if twin else (-1.5, .5, 2.5, 4.4):
            z = reach(ring, x)
            h.put([Board(box(-z, z, -.34, -.05), -.13, .13, -.08, stamp=f"joist{x}")], (x, y, 0), facing(-90))

    flags = Masonry(np.random.default_rng(65), (0, 12), (0, 12), (.45, .72), (.5, 1.05))
    h.slab(-5, 5, -25, 0, -2.2, 2.2)
    h.slab(-2.2, 2.2, -25, 0, -5, 5)
    h.hull([(x, y, z) for k in range(8) for x, z in [spot(WIDE, k * 45 + 22.5)] for y in (-25, .1)])
    floor(0, WIDE, False)
    paved(0, 5.6, False)
    floor(4, ring, True)
    planked(4)
    floor(8, WIDE, True)
    planked(7.95)
    paved(8, 5.56, True)

    big, slit = lambda y: (side, .9, y, y + 1.4, "window"), lambda y: (side, .45, y, y + 1, "window")
    door = (side, 2.2, 0, 3, "door")
    below = (door, big(1.2), door, big(1.2), door, slit(1.7), slit(2.7), None)
    above = (big(1.2), big(1.2), (side, 1.8, 0, 2.7, "door"), big(1.2), big(1.2), slit(1.7), slit(2.7), None)
    if twin:
        below, above = (door, slit(1.7), slit(2.7), None) * 2, (big(1.2), slit(1.7), slit(2.7), None) * 2
    for k in range(8):
        turn = facing(k * 45)
        a, b = [turn @ np.array([x, 0, ring]) for x in (-side, side)]
        for y, hole in ((0, below[k]), (4, above[k])):
            h.wall((a[0], a[2]), (b[0], b[2]), y, 4, [hole] if hole else [], seed=20 + k + y)
        h.put([Board(box(-side - .1, side + .1, 3.85, 4.12), ring, ring + .32, .06, stamp="belt", stone="stack")], turn=turn)
        h.put(overhang(), turn=turn)
        h.put(overhang(), (0, 8, 0), turn)
        wall = battlement()
        h.put(wall[:1] + wall[2::2], (0, 8, 0), turn, True)
        h.put(wall[1:2] + wall[3::2], (0, 8, 0), turn)
        boards, corner, at = corner_post(k)
        h.put(boards[:1], at + [0, 8, 0], corner, True)
        h.put(boards[1:], at + [0, 8, 0], corner)

    # Two flights, with a smooth ramp under the steps. Rings keep the outer part of it as gentle as it looks.
    steps = np.linspace(bottom, top, 21)
    for y, way in [(y, way) for y in (0, 4) for way in turns]:
        height = lambda t: y + .1 + 4 * (t - bottom) / (top - bottom)
        for i, (a, b) in enumerate(zip(steps, steps[1:])):
            quad = [spot(r, t) * [way, -way] for r, t in ((well, a), (5.4, a), (5.4, b), (well, b))]
            high = height(b)
            h.put([Board(quad, high - .34, high - .07, stamp="stair", stone="block"), Board(quad, high - .07, high, .06 * (i % 3), stamp=f"tread{i % 3}", stone="block")], turn=LAID)
        for a, b in zip(steps[::2], steps[2::2]):
            for near, far in ((well, 4.4), (4.4, 4.9), (4.9, 5.4)):
                h.hull([(x * way, height(t) - d, z * way) for r in (near, far) for t in (a, b) for x, z in [spot(r, t)] for d in (0, .3)])
        # A rail round the opening above.
        half = well * np.tan(np.pi / 8)
        for k, x0, x1 in ((6, -half, half), (7, -half, .9)):
            h.put([Board(box(x0, x1, v, v + .1), well - .15, well - .05, stamp=f"rail{k}") for v in (.55, 1)]
                + [Board(box(x - .07, x + .07, 0, 1.1), well - .17, well - .03, stamp="railpost") for x in (x0 + .1, (x0 + x1) / 2, x1 - .07)], (0, y + 4.08, 0), facing(k * 45 + 90 - 90 * way), True)

    if twin:
        h.table(0, .1, 0)
        h.table(0, 4.1, 0)
        h.scene("twin_keep", [(x, y, 1.7 * x, 1.8, 9.0) for y in (3.1, 7.1) for x in (-1.5, 1.5)], CLASH)
        return h.parts
    h.table(1.5, .1, .5)
    h.table(1.5, 4.1, -2.5)
    h.scene("keep", [(3, 3.1, 2.5, 1.8, 9.0), (-1.5, 3.1, -2.5, 1.6, 9.0), (3, 7.1, 2, 1.8, 9.0), (-1.5, 7.1, -2.5, 1.5, 9.0)], OUT)
    return h.parts


def shed():
    """A red plank shed, 8 m square and 4 m high, with its doors towards -Z. Its flat roof is four Wood Floors."""
    parts = []
    for k in range(4):
        turn, rng = facing(k * 90), np.random.default_rng(94 + k)
        boards = [Board(box(x - 4, x - 3.6, 0, 3.92), 3.7, 3.96 + rng.uniform(0, .04), rng.uniform(-.1, .06), stamp=f"plank{rng.integers(5)}", keep=(0, 3, 5), stone="barn") for x in np.arange(0, 8, .4)]
        trim = [Board(box(-4, 4, 3.64, 3.92), 3.8, 4.08, .05, stamp="fascia", keep=(0, 2, 4), stone="white"), Board(box(3.82, 4.08, 0, 3.92), 3.82, 4.08, .05, stamp="post", stone="white")]
        if k == 2:
            for x in (-1.55, .05):
                trim += [Board(box(x + a, x + a + .3, .08, 2.9), 3.8, 4.05, -.12 + .06 * (i % 2), stamp=f"leaf{i % 3}", stone="barn") for i, a in enumerate(np.arange(0, 1.5, .3))]
                trim += [Board(o, 3.8, 4.1, .05, stamp="doortrim", stone="white") for o in framed(x + .12, x + 1.38, .2, 2.78, .12)]
                for a, b in ((.2, 2.78), (2.78, .2)):
                    trim.append(Board([(x + .12, a - .1), (x + 1.38, b - .1), (x + 1.38, b + .1), (x + .12, a + .1)], 3.8, 4.09, .03, stamp="cross", stone="white"))
        else:
            trim += pane(0, 2.1, 1.3, 1.1, 4.0, False)
        parts += [(boards, [], turn, HERE), (trim, [], turn, HERE)]
    return parts


def team_shed(name, color):
    """An open shed for a team to start in, 8 m square, its gable and big door towards +X, and a door in either side.
    Its walls stand just inside the gridlines, so that props can go on them. Also writes its scene, with the matching collision."""
    h = House()
    tall = 3.6
    for k, holes in enumerate([[(4, 1.6, 2.6)], [(4, 2.4, 2.8)], [(4, 1.6, 2.6)], []]):  # +Z, +X, -Z, -X: middle, width and height of the doors.
        turn, rng = facing(k * 90), np.random.default_rng(140 + k)
        boards = []
        for x in np.arange(0, 7.99, .4):
            low = max([high for c, w, high in holes if abs(x + .2 - c) < w / 2], default=0)
            boards.append(Board(box(x - 4, x - 3.6, low, tall), 3.78, 3.94 + rng.uniform(0, .04), rng.uniform(-.1, .06), stamp=f"plank{rng.integers(5)}{'short' if low else ''}", stone=color))
        boards += [Board(box(-4, 4, a, a + .2), 3.7, 3.8, .02, stamp="rail", keep=(1, 2, 3, 4, 5)) for a in ((.15, 1.7, tall - .25) if not holes else (tall - .25,))]
        boards += [Board(box(-4, 4, tall - .26, tall), 3.9, 4.06, .05, stamp="fascia", stone="white"), Board(box(3.8, 4.06, 0, tall), 3.8, 4.06, .05, stamp="post", stone="white"), Board(box(-3.84, -3.6, 0, tall), 3.6, 3.84, .05, stamp="innerpost")]
        solid, edge = [], -4
        for c, w, high in holes:
            l, r = c - 4 - w / 2, c - 4 + w / 2
            boards += [Board(o, 3.74, 4.05, .06, stamp="doorframe", stone="white") for o in (box(l - .18, l, 0, high + .18), box(r, r + .18, 0, high + .18), box(l, r, high, high + .18))]
            solid += [box(edge, l, 0, tall), box(l, r, high, tall)]
            edge = r
        if not holes:
            boards += pane(0, 2.1, 1.3, 1.1, 3.96, False)
        h.put(boards, turn=turn)
        for outline in solid + [box(edge, 4, 0, tall)]:
            h.hull([turn @ np.array([x, y, z]) for x, y in outline for z in (3.75, 3.98)])
    h.gable((4, 4), (4, -4), tall, 2.2)
    h.gable((-4, -4), (-4, 4), tall, 2.2)
    h.roof(name, (0, 0), 0, 4, tall, 2.2, [(-4.4, -4.4, 4.4, 4.4)] * 2)
    h.planks(-3.8, 3.8, 0, -3.8, 3.8)
    for x in (-2, 2):
        h.put([Board(box(-4, 4, 0, .24), -.12, .12, -.05, stamp="tie"), Board(box(-.1, .1, .24, 2), -.1, .1, stamp="king")], (x, tall - .1, 0), facing(90))
    for z in (-2.9, 2.9):  # A team flag on either side of the big door, and hay in the back corners.
        h.put([Board(box(-.55, .55, 1.05, 2.9), .0, .03, .05, stamp="flag", stone=color), Board(box(-.65, .65, 2.9, 2.98), -.02, .08, stamp="rod")], (4.08, .2, z), facing(90))
        h.put([Board(box(-.7, .7, 0, .9), -.7, .7, stamp="hay", stone="hay")], (-2.95, .1, z), solid=True)
    h.scene(name, [(0, 3.0, 0, 1.6, 8.0)], FIGHT)
    return h.parts


def red_shed():
    return team_shed("red_shed", "barn")


def blue_shed():
    return team_shed("blue_shed", "barn_blue")


def bale():
    """A block of hay, 2 m each way, tied with rope."""
    parts, rng = [], np.random.default_rng(97)
    for k in range(4):
        turn = facing(k * 90)
        boards = [Board(box(-1, 1, y / 4, y / 4 + .25), .8, .95 + rng.uniform(0, .05), rng.uniform(-.1, .1), stamp=f"straw{rng.integers(4)}", keep=(0, 2, 4), stone="hay") for y in range(8)]
        if k % 2 == 0:
            boards += [Board(box(x - .04, x + .04, 0, 2.02), .9, 1.02, -.1, stamp="rope", keep=(0, 3, 5), stone="rope") for x in (-.5, .5)]
        parts.append((boards, [], turn, HERE))
    top = [Board(box(-1 + i / 4, -.75 + i / 4, -1, 1), 1.9, 2 - rng.uniform(0, .03), rng.uniform(-.08, .1), stamp=f"top{i % 3}", keep=(0, 3, 5), stone="hay") for i in range(8)]
    top += [Board(box(x - .04, x + .04, -1.02, 1.02), 1.9, 2.02, -.1, stamp="toprope", stone="rope") for x in (-.5, .5)]
    return parts + [(top, [], LAID, HERE)]


def fence():
    """Four metres of rail fence, with its post at the left end."""
    boards = [Board(box(-2.1, -1.9, 0, 1.35), -.1, .1, -.05)] + [Board(level(-2.1, 2.1, y, y + d, .09), .08, .15, t) for y, d, t in ((.55, .05, .05), (1.08, -.04, .1))]
    return [(boards, [], STANDING, HERE)]


def tufts(seed, count, spread, tall, stone, ear):
    """Loose stalks of wheat or grass."""
    rng, parts = np.random.default_rng(seed), []
    for i in range(count):
        high = tall * rng.uniform(.75, 1.1)
        boards = [Board([(-.03, 0), (.03, 0), (.012, high), (-.012, high)], -.004, .004, -.1, keep=(0, 1), stamp=f"stalk{i % 3}", stone=stone)]
        if ear:
            boards.append(Board([(-.03, high - .05), (.03, high - .05), (.05, high + .2), (-.05, high + .2)], -.03, .03, .08, keep=(0, 1, 3, 5), stamp="ear", stone=stone))
        lean = rng.uniform(-.16, .16)
        tilt = np.array([[np.cos(lean), -np.sin(lean), 0], [np.sin(lean), np.cos(lean), 0], [0, 0, 1]])
        parts.append((boards, [], facing(rng.uniform(0, 360)) @ tilt, np.array([*rng.uniform(-spread, spread, 2), 0])[[0, 2, 1]]))
    return parts


def wheat():
    return tufts(98, 12, .75, 1.05, "hay", True)


def grass():
    return tufts(99, 6, .16, .3, "blade", False)


def trunk():
    """A tree trunk with two boughs. The field script adds the leaves."""
    def limb(low, high, thick):
        return [Board([(-thick, 0), (thick, 0), (thick * .6, high), (-thick * .6, high)], -thick, thick, -.12, taper=.4 * thick / high, keep=(0, 1, 3, 5))]
    lean = lambda a: np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    return [(limb(0, 4.5, .28), [], STANDING, HERE), (limb(0, 2, .13), [], lean(.8), np.array([0, 2.4, 0])), (limb(0, 2, .13), [], facing(70) @ lean(-.8), np.array([0, 2.8, 0]))]


# --- Wizard Tower ----------------------------------------------------------------------
TOWER = PROPS.parent / "maps/wizard_tower"
PLAIN.update({"royal": ["120e24", "1c1638", "29204f", "382c68", "493a80", "5c4c96", "7767ae", "9a8cc8"],
    "gold": ["3a230d", "5c3a13", "81551b", "a87425", "c99433", "e0b04a", "f0ca6e", "fbe5a3"],
    "glow": ["a8500f", "cc6d18", "e88c28", "fba83c", "ffc057", "ffd47a", "ffe6a3", "fff6d2"],
    "brew": ["1f5a2a", "2c7a35", "3c9a40", "55b84c", "78d05c", "9ce472", "c2f293", "e6fbc4"],
    "bloom_white": ["8d8a99", "a9a6b4", "c3c0cc", "d6d4dd", "e6e4ea", "f1f0f4", "f8f7fa", "ffffff"],
    "bloom_violet": ["3a2257", "4c2f70", "603d8a", "754ea2", "8b63b8", "a17bca", "b996da", "d2b6e8"],
    "bloom_gold": ["7a4a0c", "9a6412", "ba801a", "d49b25", "e8b436", "f4c952", "fadb7a", "ffeeb0"]})
TOWER_MODELS = {"tower": 4096, "tower_glow": 512, "spire": 4096, "bloom_white": 256, "bloom_violet": 256, "bloom_gold": 256}
TOP = 60  # How high the deck is: fifteen tiles.
EAVE = 64.6
HEAD = 52  # From here up it is a tile wider all round, on a flare that starts a tile lower.
ROOM = 28  # The floor of the room halfway up, two tiles high, with a doorway in the front and one in the back.
TOWER_ROCK = Masonry(np.random.default_rng(301), (-.6, 12.6), (0, 8.4), (.3, .45), (.45, .95))
# The platforms, in the order they are climbed: side, where they start and stop along it going round, and height.
# Sides count round from the door's. The straight ones, which are even, are two tiles wide and stand on gridlines.
# The odd ones cut a corner off a tile, and a platform there fills what is left of it. Each is 8 m above the last, which
# nobody can jump, so every one of them needs something placed on the way, such as a floor on the straight wall between.
# The two at the room's doorways are level: the way up leads in at the back and out at the front.
STEPS = [(0, 0, 2, 4), (1, 0, 0, 12), (3, 0, 0, 20), (4, 2, 6, ROOM), (0, 2, 6, ROOM), (7, 0, 0, 36), (5, 0, 0, 44), (4, 0, 2, HEAD)]


def tower_side(k, y=0):
    """How far one of the tower's eight sides is from its middle at a height, and half its length."""
    if y >= HEAD:
        return (16 / 2 ** .5, 32 ** .5) if k % 2 else (12.0, 4.0)
    return (12 / 2 ** .5, 8 ** .5) if k % 2 else (8.0, 4.0)


def tower_ring(y, wide=8):
    """The corners of the tower at a height, going round from the front's left one."""
    return [np.array([x, y, z], float) for x, z in ((-4, wide), (4, wide), (wide, 4), (wide, -4), (4, -wide), (-4, -wide), (-wide, -4), (-wide, 4))]


def flat_frame(a, b, d):
    """A turn whose x runs from a to b, with y towards d."""
    across = (b - a) / np.linalg.norm(b - a)
    up = d - a - ((d - a) @ across) * across
    up /= np.linalg.norm(up)
    return np.stack([across, up, np.cross(across, up)], 1)


def flagstones(h, y, wide):
    """The floor of the tower at a height, cut from one painting. Laid out seen from above, with y pointing to -Z."""
    flags = Masonry(np.random.default_rng(65), (-.3, 8.3), (-.3, 8.3), (.45, .72), (.5, 1.05))
    w = wide
    for outline in (box(-4, 4, -4, 4), box(-w, -4, -4, 4), box(4, w, -4, 4), box(-4, 4, 4, w), box(-4, 4, -w, -4), [(4, 4), (w, 4), (4.01, w), (4, w)],
            [(-w, 4), (-4, 4), (-4, w), (-4.01, w)], [(4, -w), (4.01, -w), (w, -4), (4, -4)], [(-4.01, -w), (-4, -w), (-4, -4), (-w, -4)]):
        h.put([Board(outline, -.1, .1, keep=(0,), stone=flags, swatch=("deckflags", 8, 8, *-np.min(outline, 0)))], (0, y, 0), LAID)


def ceiling(rim, size):
    """Planks overhead between these corners, on beams from the middle out to them. `size` is of their painting."""
    parts, y = [], np.array([0, rim[0][1], 0])
    for a, b in zip(rim, rim[1:] + rim[:1]):
        wide, out = np.linalg.norm(b - a), (a + b) / 2 - y
        deep = np.linalg.norm(out)
        turn = np.stack([(a - b) / wide, -out / deep, [0, -1, 0]], 1)
        parts.append(([Board([(-wide / 2, 0), (wide / 2, 0), (.01, deep), (-.01, deep)], -.05, 0, -.12, keep=(0,), stamp="planks", swatch=("ceiling", *size, size[0] / 2, 0))], [], turn, (a + b) / 2))
        far = np.linalg.norm(a - y)
        parts.append(([Board(box(0, far - .1, -.3, 0), -.13, .13, -.05, stamp="rafter", keep=(0, 1, 2, 3))], [], facing(np.degrees(np.arctan2(-a[2], a[0]))), y))
    return parts


def star(x, y, size, back, front, stone="gold"):
    """A five-pointed star, out of a kite for each point."""
    at = lambda i, r: (x + r * np.sin(i * np.pi / 5), y + r * np.cos(i * np.pi / 5))
    return [Board([(x, y), at(i + 1, size * .45), at(i, size), at(i - 1, size * .45)], back, front, .12 * (i % 4 == 0), stamp=f"star{size}{i}", stone=stone) for i in range(0, 10, 2)]


def lantern(x, y, wall):
    """An iron lantern on a bracket, as its boards and its light's."""
    z = wall + .34
    cage = [Board(box(x - .03, x + .03, y + .42, y + .48), wall - .05, z + .06, stamp="bracket", stone="iron"), Board(box(x - .015, x + .015, y + .3, y + .42), z - .015, z + .015, stamp="hook", stone="iron"),
        Board(box(x - .15, x + .15, y + .24, y + .3), z - .15, z + .15, stamp="lid", stone="iron"), Board(box(x - .13, x + .13, y - .18, y - .13), z - .13, z + .13, stamp="tray", stone="iron")]
    cage += [Board(box(x + a - .02, x + a + .02, y - .13, y + .24), z + b - .02, z + b + .02, stamp="cage", stone="iron") for a in (-.11, .11) for b in (-.11, .11)]
    return cage, [Board(box(x - .08, x + .08, y - .13, y + .2), z - .08, z + .08, stamp="flame", stone="glow")]


def lit_window(x, y, wide, tall, wall):
    """A tall arched window with light behind it, its foot at (x, y), as its boards and its light's."""
    l, r, spring = x - wide / 2, x + wide / 2, y + tall - wide * .62
    hole = (l, r, y, y + tall)
    inner, outer = arch(hole, spring, 0, 6), arch(hole, spring, .24, 6)
    panes = [Board(box(l, r, y, spring), wall - .05, wall + .02, keep=(0,), stamp="pane", stone="glow")]
    panes += [Board([(a, spring), (b, spring), (b, q + .01), (a, p + .01)], wall - .05, wall + .02, .1, keep=(0,), stamp=f"pane{i}", stone="glow") for i, ((a, p), (b, q)) in enumerate(zip(inner, inner[1:]))]
    boards = [Board([inner[i], inner[i + 1], outer[i + 1], outer[i]], wall - .05, wall + .1, .1 * (i % 2) + .06, stamp=f"voussoir{i}", stone="block") for i in range(6)]
    rows = np.linspace(y, spring, max(2, round((spring - y) / .4)) + 1)
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        far = .2 if i % 2 else .32
        boards += [Board(box(*e, a, b), wall - .05, wall + .1, .06, stamp=f"jamb{i % 2}", stone="block") for e in ((l - far, l), (r, r + far))]
    boards.append(Board(box(l - .38, r + .38, y - .18, y), wall - .05, wall + .17, .12, stamp="windowsill", stone="block"))
    boards.append(Board(box(x - .035, x + .035, y, y + tall - .03), wall, wall + .06, stamp="mullion", stone="iron"))
    boards += [Board(box(l, r, v - .025, v + .025), wall, wall + .055, stamp="lead", stone="iron") for v in np.arange(y + .45, spring + .1, .45)]
    return boards, panes


def step_corners(k, start, stop, y):
    """The outline of a platform, as (x, z) on the map."""
    wall, half = tower_side(k, y)
    points = [(-half, wall), (half, wall), (0, wall + half)] if k % 2 else [(start - 4, wall), (stop - 4, wall), (stop - 4, wall + 2), (start - 4, wall + 2)]
    return [(facing(k * 45) @ np.array([x, 0, z]))[[0, 2]] for x, z in points]


def platform(h, k, start, stop, y):
    """A small platform of planks on two braces. Straight ones lie along the wall, 2 m deep."""
    (wall, half), turn, up = tower_side(k, y), facing(k * 45), np.array([0, y, 0])
    deep, rng = half if k % 2 else 2, np.random.default_rng(y * 10 + k)
    left, right = (-half, half) if k % 2 else (start - 4, stop - 4)
    rows = np.linspace(0, deep, 7 if k % 2 else 6)
    boards = []
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        cut = (a, b) if k % 2 else (0, 0)  # Corner ones come to a point.
        low, high = [np.array([left + c, right - c]) + (0 if k % 2 else rng.uniform(-.05, .05, 2)) for c in cut]
        boards.append(Board([(high[0], -wall - b), (high[1] + .01, -wall - b), (low[1], -wall - a), (low[0], -wall - a)], -.06, .1 - .012 * (i % 3), .06 * (i * 2 % 4) - .1))
    h.put(boards, up, turn @ LAID)
    braces = (-1.15, 1.15) if k % 2 else (left + .35, right - .35)
    for x in braces:
        reach = deep - (abs(x) if k % 2 else 0) - .12
        beam = [Board(box(wall - .1, wall + reach, -.27, -.05), -.1, .1, -.06, stamp=f"beam{reach:.1f}"),
            Board([(wall - .05, -1.65), (wall + .12, -1.65), (wall + reach - .1, -.27), (wall + reach - .32, -.27)], -.075, .075, -.02),
            Board(box(wall - .1, wall + .1, -1.85, -.27), -.13, .13, -.12, stamp="wallpost")]
        if y >= HEAD:  # There is no wall under this one, so it hangs from iron stays.
            beam[1:] = [Board([(wall - .05, 1.8), (wall + reach - .12, .05), (wall + reach - .05, .05), (wall - .05, 1.87)], -.03, .03, stone="iron"), Board(box(wall - .05, wall + .08, 1.65, 2), -.12, .12, stamp="stay", stone="iron")]
        h.put(beam, up + turn @ np.array([x, 0, 0]), turn @ facing(-90))
    corners = step_corners(k, start, stop, y)
    if k % 2:
        h.hull([(x, y + v, z) for x, z in corners for v in (-.1, .1)])
        (x0, z0) = np.sign(corners[2]) * 6  # The whole square of the grid in it, which things can stand on.
        x1, z1 = np.sign(corners[2]) * 8
    else:
        x0, z0 = np.min(corners, 0)
        x1, z1 = np.max(corners, 0)
    h.slab(min(x0, x1), max(x0, x1), y - .1, y + .1, min(z0, z1), max(z0, z1))


def bookcase(h, x, y, wall, turn, rng, half=1.1, rows=5, bare=()):
    """A full bookcase with its back to a wall inside the tower. `wall` is how far that is from the middle. `bare` rows get no books."""
    z, top = -wall, .1 + .6 * rows
    boards = [Board(box(-half, half, 0, top), z, z + .06, -.2, stamp="caseback", keep=(0,))]
    boards += [Board(box(a - .05, a + .05, 0, top), z, z + .46, -.05, stamp="caseside") for a in (.05 - half, half - .05)] + [Board(box(-half - .06, half + .06, top, top + .12), z, z + .52, .06, stamp="casetop")]
    for i in range(rows):
        boards.append(Board(box(.1 - half, half - .1, .08 + .6 * i, .14 + .6 * i), z, z + .44, stamp="shelf"))
        at = .12 - half if i not in bare else half
        while at < half - .3:
            wide, tall = rng.choice([.07, .09, .12]), rng.choice([.32, .38, .44])
            stuff = rng.choice(["royal", "barn", "shutter", "blade", "gold"])
            if rng.random() < .88:
                boards.append(Board(box(at, at + wide - .008, .14 + .6 * i, .14 + .6 * i + tall), z + .1, z + .36 + rng.choice([0, .04]), stamp=f"book{stuff}{wide}{tall}", keep=(0, 2, 3, 4, 5), stone=str(stuff)))
            at += wide
    place = turn @ np.array([x, 0, 0]) + [0, y, 0]
    h.put(boards, place, turn)
    h.hull([turn @ np.array([a, b, c]) + place for a in (-half, half) for b in (0, top + .1) for c in (z, z + .46)])


def magic_circle(image, p):
    """Paints a star in two rings on the floor of the tower's room."""
    x, z = np.floor(p[..., 0] / .05) * .05 + .025, np.floor(p[..., 2] / .05) * .05 + .025
    far = np.hypot(x, z)
    on = (abs(far - 2.3) < .06) | (abs(far - 1.85) < .04)
    tips = [(1.85 * np.sin(i * np.pi * .4), -1.85 * np.cos(i * np.pi * .4)) for i in range(5)]
    for i in range(5):
        (a, b), (c, d) = tips[i], tips[(i + 2) % 5]
        t = np.clip(((x - a) * (c - a) + (z - b) * (d - b)) / ((c - a) ** 2 + (d - b) ** 2), 0, 1)
        on |= np.hypot(x - a - t * (c - a), z - b - t * (d - b)) < .04
    worn = np.sin(np.floor(x * 7) * 12.9 + np.floor(z * 7) * 78.2) * 43758.5 % 1
    for low, code in ((0, "9a8cc8"), (.45, "7767ae"), (.9, "5c4c96")):
        image[on & (worn >= low)] = [int(code[i:i + 2], 16) for i in (0, 2, 4)]


def tower():
    """A wizard's tower, 60 m up to its deck, with a room halfway and a wider head. Its straight walls stand on gridlines, two
    tiles wide, joined by slanted ones that cut the corner off a tile. The scene's collision and the glowing parts come from
    here too: see tower_glow()."""
    h, light = House(), House()
    rng = np.random.default_rng(302)
    taken = lambda k, x0, x1, y0, y1: any(k == s and (s % 2 or x0 < b - 3.8 and x1 > a - 4.2) and y0 < y + .3 and y1 > y - 2 for s, a, b, y in STEPS)
    gate = (-1.2, 1.2, 0, 3.2)  # The room's doorways.
    inner, outer = arch(gate, 2.1, 0, 8), arch(gate, 2.1, .36, 8)
    low_ring, high_ring = tower_ring(HEAD - 4), tower_ring(HEAD, 12)
    for k in range(8):
        turn = facing(k * 45)
        for i in range(TOP // 4):
            y = 4 * i
            (wall, half), inside = tower_side(k, y), y in (ROOM, ROOM + 4)
            swatch = dict(stone=TOWER_ROCK, swatch=("towerrock", 12, 8.4, half + rng.uniform(0, 12 - 2 * half), rng.choice([0, 4.3])))
            if y == HEAD - 4:  # The flare, on ribs.
                a, b, d = low_ring[k], low_ring[(k + 1) % 8], high_ring[k]
                way = flat_frame(a, b, d)
                shape = [((p - a) @ way)[:2] - [half, 0] for p in (a, b, high_ring[(k + 1) % 8], d)]
                top_half = tower_side(k, HEAD)[1]
                swatch["swatch"] = ("towerrock", 12, 8.4, 6, rng.uniform(0, 2))
                h.put([Board(shape, -.3, 0, -.08, keep=(0,), **swatch)], a + way @ np.array([half, 0, 0]), way)
                out = tower_side(k, HEAD)[0]
                for x in ((-1.9, 0, 1.9) if k % 2 else (-3, -1, 1, 3)):
                    h.put([Board([(wall - .1, -.9), (wall + .22, -.9), (out + .05, 3.75), (out - .5, 3.75)], -.17, .17, .1, stamp=f"rib{k % 2}", stone="stack"),
                        Board(box(wall - .1, wall + .3, -1.15, -.88), -.22, .22, .14, stamp="ribfoot", stone="block")], turn @ np.array([x, 0, 0]) + [0, y, 0], turn @ facing(-90))
                h.put([Board(box(-half - .06, half + .06, -.16, .1), wall - .3, wall + .08, .08, stamp="courseFalse", keep=(0, 2, 4), stone="stack")], (0, y, 0), turn)
                continue
            back = wall - (.5 if inside else .3)
            if y == ROOM and k in (0, 4):
                x0, x1, _, tall = gate
                boards = [Board(box(*x, 0, 4), back, wall, keep=(0, 1), **swatch) for x in ((-half, x0), (x1, half))] + [Board(box(x0, x1, tall, 4), back, wall, keep=(0, 1), **swatch)]
                for j, ((a, p), (b, q)) in enumerate(zip(inner, inner[1:])):
                    boards.append(Board([(a, p), (b, q), (b, tall + .01), (a, tall + .01)], back, wall, keep=(0, 1), **swatch))
                    boards.append(Board([inner[j], inner[j + 1], outer[j + 1], outer[j]], back - .1, wall + .12, .12 * (j % 2) + .04, stamp=f"gatearch{j}", stone="block"))
                boards += [Board(box(*x, a, a + .42), back - .1, wall + .12, .1 * (j % 2), stamp=f"gatejamb{j % 2}{x[1] - x[0]:.2f}", stone="block") for j, a in enumerate(np.arange(0, 2.05, .42))
                    for x in ((x0 - (.36 if j % 2 else .5), x0), (x1, x1 + (.36 if j % 2 else .5)))]
            else:
                boards = [Board(box(-half, half, 0, 4), back, wall, keep=(0, 1) if inside else (0,), **swatch)]
            if i:  # A course on every gridline, and a heavier one every third.
                big = y == HEAD or i % 3 == 0
                boards.append(Board(box(-half - .06, half + .06, -.16 - .1 * big, .1), wall - .3, wall + .08 + .08 * big, .08, stamp=f"course{big}", keep=(0, 2, 4), stone="stack"))
                if big and y < HEAD:
                    boards += [Board(box(x - .14, x + .14, -.5, -.26), wall - .2, wall + .12, stamp="dentil", stone="block") for x in np.linspace(-half + .5, half - .5, round(half * 2))]
            if k % 2 == 0 and i and not (y == ROOM and k in (0, 4)):  # The seam between the two tiles.
                boards.append(Board(box(-.2, .2, .1, 3.84), wall - .2, wall + .05, -.03, stamp="seam", keep=(0, 3, 5), stone="stack"))
            h.put(boards, (0, y, 0), turn)
            for x in ((-2, 2) if k % 2 == 0 else (0,)):
                spot = k * 3 // 2 + (x > 0)
                in_room = y == ROOM and k in (2, 6)  # These can be seen from inside as well.
                if y == ROOM and k in (0, 4) or k % 2 and y == TOP - 4:
                    continue
                if in_room or i and (spot + i * 2) % 5 == 0 and not taken(k, x - .9, x + .9, y + .7, y + 3.6):
                    frame, panes = lit_window(x, .85, 1.0, 2.3, wall)
                    h.put(frame, (0, y, 0), turn)
                    light.put(panes, (0, y, 0), turn)
                if in_room:
                    frame, panes = lit_window(x, .85, 1.0, 2.3, .5 - wall)
                    h.put(frame, (0, y, 0), facing(k * 45 + 180))
                    light.put(panes, (0, y, 0), facing(k * 45 + 180))
        # A foot of bigger stones, and the lip of the deck on corbels.
        wall, half = tower_side(k)
        spans = [(-half, -1.75), (1.75, half)] if k == 0 else [(-half, half)]
        for a, b in spans:
            h.put([Board(box(a - .07, b + .07, 0, .75), wall - .2, wall + .14, -.05, keep=(0, 2, 3, 4, 5), stone=masonry(303, half + .2, .75)),
                Board(box(a - .07, b + .07, .75, .92), wall - .2, wall + .18, .1, keep=(0, 2, 3, 4, 5), stone="stack")], HERE, turn)
        wall, half = tower_side(k, TOP)
        lip = [Board(box(-half - .13, half + .13, -.55, .1), wall - .6, wall + .3, .04, stamp="lip", keep=(0, 2, 4), stone="stack")]
        for x in np.linspace(-half + .35, half - .35, round(half * 2.4)):
            lip.append(Board(box(x - .16, x + .16, -.95, -.55), wall - .2, wall + .24, .06, stamp="corbel", stone="block"))
        h.put(lip, (0, TOP, 0), turn)
        # The deck's wall. Each straight side has one tile of it open.
        a, b = (-half + .25, half - .25) if k % 2 else (-half + .25, 0)
        h.put([Board(box(a, b, .05, .85), wall - .42, wall - .04, stamp="parapet", keep=(0, 1, 3, 5), stone="stack"), Board(box(a, b, .82, .96), wall - .48, wall + .02, .1, stamp="coping", stone="stack")]
            + [Board(box(x - .4, x + .4, .96, 1.55), wall - .4, wall - .06, .02, stamp="merlon", stone="block") for x in ((-4.2, -2.1, 0, 2.1, 4.2) if k % 2 else (-2.6, -1))], (0, TOP, 0), turn, True)
        # Posts on the corners, up to the roof, and quoins all the way below them.
        for wide, levels in ((8, range(0, HEAD - 4, 4)), (12, range(HEAD, TOP, 4))):
            foot = tower_ring(0, wide)[(k + 1) % 8]
            far = np.linalg.norm(foot)
            corner = facing(np.degrees(np.arctan2(foot[0], foot[2])))
            for y in levels:
                h.put([Board(box(-.3, .3, 0, 4), -.3, .3, .07, stamp=f"quoin{(y // 4 + k) % 3}", keep=(0, 1, 3, 5), stone="stack")], foot * (1 - .25 / far) + [0, y, 0], corner)
        post = foot * (1 - .5 / far) + [0, TOP, 0]
        h.put([Board(box(-.27, .27, .05, EAVE - TOP), -.27, .27, stamp="deckpost", keep=(0, 1, 3, 5), stone="stack")], post, corner, True)
        h.put([Board(box(-.36, .36, *v), -.36, .36, .1, stamp=f"postring{v[0]}", stone="block") for v in ((.05, .4), (EAVE - TOP - .5, EAVE - TOP - .2))], post, corner)
        if k % 2:  # A banner on each slanted side, just under the deck.
            h.put([Board(box(-.85, .85, -.05, .05), wall, wall + .2, stamp="pole"), Board([(-.72, -4.3), (0, -3.8), (0, 0), (-.72, 0)], wall + .08, wall + .12, stamp="clothl", stone="royal"),
                Board([(0, -3.8), (.72, -4.3), (.72, 0), (0, 0)], wall + .08, wall + .12, stamp="clothr", stone="royal"), Board(box(-.72, .72, -.3, -.2), wall + .1, wall + .135, stamp="trim", stone="gold"), *star(0, -1.6, .5, wall + .1, wall + .14)], (0, 58.6, 0), turn)

    # The door at the foot: shut, under an arch, with a lantern either side.
    hole = (-1.25, 1.25, 0, 3.1)
    inner, outer = arch(hole, 1.9, 0, 10), arch(hole, 1.9, .42, 10)
    top = lambda x: float(np.interp(x, inner[:, 0], inner[:, 1]))
    seams = np.linspace(-1.25, 1.25, 9)
    door = [Board([(a, .04), (b, .04), (b, top(b)), (a, top(a))], 7.9, 8.05 + .01 * (i % 2), [-.08, .02, -.03, .06][i % 4]) for i, (a, b) in enumerate(zip(seams, seams[1:]))]
    door += [Board(box(*x, y, y + .13), 8, 8.09, stamp="strap", stone="iron") for y in (.5, 1.75) for x in ((-1.25, -.12), (.12, 1.25))]
    door += [Board(box(x - .05, x + .05, 1.05, 1.3), 8, 8.13, .1, stamp="handle", stone="iron") for x in (-.2, .2)]
    door += [Board([inner[i], inner[i + 1], outer[i + 1], outer[i]], 7.8, 8.16, .12 * (i % 2) + .04, stamp=f"doorarch{i}", stone="block") for i in range(10)]
    door += [Board(box(*x, a, a + .475), 7.8, 8.16, .1 * (i % 2), stamp=f"doorjamb{i % 2}", stone="block") for i, a in enumerate(np.arange(0, 1.8, .475)) for x in ((-1.72, -1.25), (1.25, 1.72))]
    door.append(Board(box(-1.75, 1.75, 0, .05), 7.9, 9.0, .1, stone="block"))
    h.put(door)
    lamps = [(0, x, y) for x in (-2, 2) for y in (2.3, ROOM + 2.3)] + [(4, x, ROOM + 2.3) for x in (-2, 2)]
    lamps += [(k, 1.7 if k % 2 else (start + stop) / 2 - 4, y + 2.7) for k, start, stop, y in STEPS if y not in (4, ROOM)]
    for k, x, y in lamps:
        cage, flame = lantern(x, 0, tower_side(k, y)[0])
        h.put(cage, (0, y, 0), facing(k * 45))
        light.put(flame, (0, y, 0), facing(k * 45))
    for step in STEPS:
        platform(h, *step)

    # The room: bookcases along the slanted walls, a table, a cauldron, and a circle on the floor.
    flagstones(h, ROOM, 8)
    h.put([Board(box(-2.5, 2.5, -2.5, 2.5), 0, .108, stone=Masonry(np.random.default_rng(66), (-2.6, 2.6), (-2.6, 2.6), (.8, 1), (.9, 1.3)), keep=(0,), decal=magic_circle)], (0, ROOM, 0), LAID)
    h.parts += ceiling(tower_ring(ROOM + 7.9), (8.2, 8.6))
    for k in (1, 3, 5, 7):
        for x in (-1.15, 1.15):
            bookcase(h, x, ROOM + .1, tower_side(k)[0] - .5, facing(k * 45 + 180), rng)
    h.table(-5.5, ROOM + .1, .5)  # Lined up with three spaces of the 1 m grid.
    h.put([Board(box(-.2, .2, 0, .06), -.15, .15, stamp="tome", stone="royal"), Board(box(-.17, .17, .06, .09), -.13, .13, stamp="page", stone="rope")], (-6.3, ROOM + 1.06, .4))
    for x in (-5.4, -4.6):
        h.put([Board(box(-.04, .04, 0, .22), -.04, .04, .1, stamp="candle", stone="rope")], (x, ROOM + 1.06, .7))
        light.put([Board(box(-.025, .025, .22, .32), -.025, .025, stamp="wick", stone="glow")], (x, ROOM + 1.06, .7))
    pot = np.array([5.5, ROOM + .1, 0])
    h.parts.append(([Loft([(v, 0, 0, w) for v, w in ((.12, .3), (.3, .62), (.62, .74), (.92, .62), (1.0, .7), (1.08, .7))], .05, "black")], [], LAID, pot))
    for a in (30, 150, 270):
        h.put([Board(box(-.05, .05, 0, .35), .38, .5, stamp="potfoot", stone="iron")], pot, facing(a))
    light.put([Board([(-.62, -.26), (.62, -.26), (.62, .26), (-.62, .26)], 1.0, 1.085, stamp="brew", keep=(0,), stone="brew"), Board([(-.26, -.62), (.26, -.62), (.26, .62), (-.26, .62)], 1.0, 1.087, stamp="brew2", keep=(0,), stone="brew"),
        Board(box(-.45, .45, -.45, .45), 1.0, 1.089, stamp="brew3", keep=(0,), stone="brew")], pot, LAID)
    h.hull([pot + [w * np.cos(a), v, w * np.sin(a)] for a in np.arange(8) * np.pi / 4 for v, w in ((0, .5), (1.08, .7))])

    # Collision: solid below the room, walls round it, and solid above it. Things can only go on what is made of boxes.
    flagstones(h, TOP, 12)
    for low, high, wide in ((0, ROOM + .1, 8), (ROOM + 7.9, HEAD, 8), (HEAD, TOP + .1, 12)):
        h.hull([p for y in (low, high) for p in tower_ring(y, wide)])
        for x in range(4, wide + 1, 2):
            h.slab(-x, x, low, high, x - wide - 4, wide + 4 - x)
    h.hull(low_ring + high_ring)
    low, high = ROOM, ROOM + 8
    for side in (-1, 1):
        z0, z1 = sorted((side * 7.5, side * 8))
        h.slab(z0, z1, low, high, -4, 4)
        for x0, x1, y0 in ((-4, -1.2, low), (1.2, 4, low), (-1.2, 1.2, low + 3.2)):
            h.slab(x0, x1, y0, high, z0, z1)
    for k in (1, 3, 5, 7):
        wall, half = tower_side(k)
        h.hull([facing(k * 45) @ np.array([x, y, z]) for x in (-half, half) for y in (low, high) for z in (wall - .5, wall)])
    h.scene("tower", [(0, 2.6, 9.6, 1.2, 7), (0, ROOM + 5, 0, 2.2, 13), (0, 63.6, 0, 1.8, 18)], TOWER)
    tower_glow.parts = light.parts
    return h.parts


def tower_glow():
    """The windows and lanterns of the tower, a model of their own so that their material can glow."""
    if not hasattr(tower_glow, "parts"):
        tower()
    return tower_glow.parts


# Its rings from the eaves up: height, and how far out its corners are.
ROOF = [(EAVE - .35, 16.2), (66.6, 12.9), (93, .1)]


def spire():
    """The tower's roof: a tall point of purple shingles with wide eaves, open below over the deck."""
    parts = []
    ring = lambda y, size: [p * [size / 160 ** .5, 1, size / 160 ** .5] for p in tower_ring(y, 12)]
    ramp = np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in PLAIN["royal"]])

    def shingled(foot, across, up, seed):
        def paint(image, p):
            a, b = (p - foot) @ across, (p - foot) @ up
            row = np.floor(b / .42)
            into, side = b / .42 - row, a / .46 + row * .5
            tab = np.floor(side)
            edge = abs(side - tab - .5) * 2
            tone = image.mean(-1) / 45 + .9 + 2.2 * (np.sin(row * 12.99 + tab * 78.23 + seed) * 43758.5453 % 1)
            tone -= 2.2 * (into > .86) + 1.6 * (edge > .92) + 1.6 * (into + .35 * edge ** 2 < .2) - .8 * ((into > .22) & (into < .32))
            image[:] = ramp[np.clip(tone, 0, 7).astype(int)]
        return paint

    for j, (low, high) in enumerate(zip(ROOF, ROOF[1:])):
        count = round(np.hypot(high[0] - low[0], high[1] - low[1]) / 1.26)
        for i in range(count):  # Bands that overlap the one above.
            (y0, r0), (y1, r1) = [[p + (q - p) * t for p, q in zip(low, high)] for t in (i / count, (i + 1) / count)]
            foot, head = ring(y0 - .05, r0 + min(.16, r0 * .12)), ring(y1, r1)
            for k in range(8):
                a, b, c, d = foot[k], foot[(k + 1) % 8], head[(k + 1) % 8], head[k]
                turn = flat_frame(a, b, d)
                parts.append(([Board([((p - a) @ turn)[:2] for p in (a, b, c, d)], -.12, 0, -.05, stamp=f"band{j}.{i}.{k % 2}", keep=(0, 2), stone="royal", decal=shingled(a, turn[:, 0], turn[:, 1], j * 50 + i * 9 + k))], [], turn, a))
    parts += ceiling(ring(EAVE - .38, 16.33), (14.8, 15.6))
    h = House()  # Its collision, for spire.tscn.
    for low, high in zip(ROOF, ROOF[1:]):
        h.hull(ring(*low) + ring(*high))
    h.scene("spire", [], TOWER)
    return parts


def bloom(seed, stone):
    """A few flowers on their stalks."""
    rng, parts = np.random.default_rng(seed), tufts(seed, 5, .22, .3, "blade", False)
    for i in range(4):
        x, z, high = *rng.uniform(-.25, .25, 2), rng.uniform(.28, .46)
        parts.append(([Board(box(-.012, .012, 0, high), -.012, .012, -.1, stamp="stem", stone="blade")], [], facing(rng.uniform(0, 90)), np.array([x, 0, z])))
        petals = [Board(box(*b), -.02, .02, .05, stamp="petal", stone=stone) for b in ((-.08, .08, -.03, .03), (-.03, .03, -.08, .08))]
        parts.append((petals + [Board(box(-.025, .025, -.025, .025), .0, .035, stamp="eye", stone="gold")], [], facing(rng.uniform(0, 360)) @ LAID, np.array([x, high, z])))
    return parts


bloom_white, bloom_violet, bloom_gold = (lambda: bloom(311, "bloom_white")), (lambda: bloom(312, "bloom_violet")), (lambda: bloom(313, "bloom_gold"))


# --- Lobby -----------------------------------------------------------------------------
LOBBY = PROPS.parent / "maps/lobby"
LOBBY_MODELS = {"room": 4096, "room_glow": 512, "decor": 2048, "decor_glow": 512, "arcade": 1024, "tape_player": 512, "tapes": 256, "parkour": 4096, "parkour_button": 256}
PLAIN.update({"sofa": ["12181d", "1b242b", "26323b", "33424d", "42545f", "546873", "6a7f89", "8699a1"],
    "soda red": ["3d0a0c", "5c0f12", "801619", "a51f20", "c22b28", "d6443a", "e3695a", "f0998a"],
    "bone": ["3a3326", "5a5140", "7d725b", "9f9378", "bbb095", "d0c6ac", "e0d8c2", "eee8d8"],
    "trash": ["08090b", "101215", "191c20", "23272c", "2f343a", "3e444b", "535a62", "6e767f"],
    "card": ["2e2013", "48331e", "644829", "7f5e37", "987346", "ad8757", "c09b6b", "d3b286"],
    "crisps": ["5a2a06", "8a430a", "b55f10", "d87c1a", "ec962a", "f6ae46", "fbc66e", "fddf9f"]})


def room():
    """The lobby: one big eight-sided room high up in a tower, with barred windows and a balcony on -Z. The laptop's desk is on
    the side to the right of that. Its screen is in lobby.tscn.
    Also writes room.tscn, with the matching collision."""
    h, far, high = House(), 9.0, 8
    half = far * np.tan(np.pi / 8)
    rim = [facing(k * 45) @ np.array([-half, 0, far]) for k in range(8)]
    for low, top in ((-1, .1), (high, high + .5)):
        h.hull([(x, y, z) for x, _, z in rim for y in (low, top)])

    # Each quarter of the floor is cut from the same painting.
    flags = Masonry(np.random.default_rng(65), (-.3, 9.5), (-.3, 9.5), (.45, .72), (.5, 1.05))
    e, r = half, far
    for sx in (1, -1):
        for sy in (1, -1):
            for outline in ([(0, 0), (e, 0), (e, r), (0, r)], [(e, 0), (r, 0), (r, e), (e, e)], [(e, e), (r, e), (e + .01, r), (e, r)]):
                points = [(x * sx, y * sy) for x, y in outline]
                points = points if sx * sy > 0 else points[1::-1] + points[:1:-1]
                shift = [0 if s > 0 else 9.1 for s in (sx, sy)]
                for y in (0, high + .3):  # The upper one is the roof, which keeps the sun out.
                    h.put([Board(points, -.1, .1, keep=(0,), stone=flags, swatch=("roomflags", 9.2, 9.2, *shift))], (0, y, 0), LAID)
    h.put([Board(box(-1.3, 1.3, -6, 8.7), .05, .115, keep=(0, 2, 4), stone="red")] + [Board(box(x - .05, x + .05, -6, 8.7), .05, .125, keep=(0,), stone="gold", stamp="hem") for x in (-1.15, 1.15)], turn=LAID)
    h.parts += [(boards, nails, turn, np.array(at, float)) for boards, nails, turn, at in ceiling([p + [0, high, 0] for p in rim], (7.6, 9.1))]

    windows = [(c, 1.2, 1.7, 4.1, "window") for c in (half - 1.9, half + 1.9)]
    flames = []
    for k in range(8):
        turn, inward = facing(k * 45), facing(k * 45 + 180)
        a, b = [turn @ np.array([x, 0, far]) for x in (-half, half)]
        h.wall((a[0], a[2]), (b[0], b[2]), 0, high, [(half, 3, 0, 4, "door")] if k == 4 else [] if k in (3, 5) else windows, seed=40 + k)
        for y in (-11.5, -23):
            h.put([Board(box(-half - .09, half + .09, y, y + 11.5), far - .3, far + .2, keep=(0,), stone=ROCK, swatch=("rock", 12, 11.5, half + .1 + .5 * k, -y))], turn=turn)
        h.put([Board(box(-half - .2, half + .2, high - .1, high + .9), far - .1, far + .5, stamp="crown", stone="stack")]
            + [Board(box(x - .5, x + .5, high + .9, high + 1.8), far, far + .45, stamp="crownmerlon", stone="stack") for x in (-2.7, -.9, .9, 2.7)], turn=turn)
        for x in (-2.2, 2.2) if k in (3, 4, 5) else (0,):
            cage, flame = lantern(x, 3, .2 - far)
            h.put(cage, turn=inward)
            flames.append((flame, [], inward, np.zeros(3)))
        for x in (-3, 3) if k in (3, 4, 5) else ():
            h.put([Board(box(x - .42, x + .42, 4.4, 7.2), .2 - far, .26 - far, stone="red", stamp="banner"), Board(box(x - .52, x + .52, 7.2, 7.3), .2 - far, .32 - far, stamp="bannerpole")], turn=inward)

    # The balcony, with a wall low enough to jump.
    out, wide = far + 4, 3.4
    h.put([Board(box(-wide, wide, far, out), -.4, .1, keep=(0, 1), stone=flags, swatch=("roomflags", 9.2, 9.2, wide, -far))], turn=LAID)
    h.slab(-wide, wide, -.4, .1, -out, .2 - far)
    back = facing(180)
    h.put([Board(box(-wide - .1, wide + .1, -.45, .04), out - .02, out + .1, stamp="lip", stone="stack")], turn=back)
    for side in (-1, 1):
        h.put([Board(box(far, out + .1, -.45, .04), wide - .02, wide + .1, stamp="sidelip", stone="stack")], turn=facing(90 * side))
    h.put([Board(box(-wide, wide, .1, .95), out - .34, out - .04, stamp="balustrade", stone="stack"), Board(box(-wide - .04, wide + .04, .95, 1.07), out - .4, out + .02, .1, stamp="railcap", stone="block")], turn=back, solid=True)
    for x in (-wide + .19, wide - .19):
        h.put([Board(box(-(out - .34), -(far + .2), .1, .95), -.15, .15, stamp="balustrade2", stone="stack"), Board(box(-(out - .36), -(far + .2), .95, 1.07), -.21, .21, .1, stamp="railcap2", stone="block")], (x, 0, 0), facing(-90), True)
        h.put([Board(box(-.27, .27, .1, 1.35), -.27, .27, stamp="balconypost", stone="stack"), Board(box(-.33, .33, 1.35, 1.48), -.33, .33, .12, stamp="balconycap", stone="block")], (x, 0, .19 - out), solid=True)
    for x in (-2.6, 0, 2.6):  # What holds it up.
        for i, deep in enumerate((3.2, 2.1, 1.1)):
            h.put([Board(box(-(far + deep), -far, -.9 - .5 * i, -.4 - .5 * i), -.22, .22, .05 * i, stamp=f"corbel{i}", stone="block")], (x, 0, 0), facing(-90))

    # The desk with the laptop.
    turn, z = facing(135), 7.7
    h.put([Board(box(-1.1, 1.1, .9, 1.0), z - .45, z + .45, .05)] + [Board(box(x - .07, x + .07, .1, .9), z + b - .07, z + b + .07, stamp="deskleg") for x in (-.95, .95) for b in (-.33, .33)], turn=turn, solid=True)
    h.put([Board(box(-.32, .32, 1, 1.035), z - .28, z + .16, stone="dark iron"), Board(box(-.27, .27, 1.035, 1.045), z - .12, z + .12, stone="black")], turn=turn)
    lean = np.radians(14)
    h.put([Board(box(-.32, .32, 0, .44), 0, .03, stone="dark iron")], turn @ np.array([0, 1.03, z + .14]), turn @ np.array([[1, 0, 0], [0, np.cos(lean), -np.sin(lean)], [0, np.sin(lean), np.cos(lean)]]))

    h.table(-4.2, .1, 4)
    h.scene("room", [(3.9, 3.4, -5.2, 1.7, 9.0), (-3.9, 3.4, -5.2, 1.7, 9.0), (5.2, 3.4, 4.6, 1.7, 9.0), (-5.2, 3.4, 4.6, 1.7, 9.0)], LOBBY)
    room.flames = flames
    return h.parts


def room_glow():
    """The flames of its lanterns, a model of their own so that their material can glow."""
    if not hasattr(room, "flames"):
        room()
    return room.flames


def parkour():
    """The parkour path off the lobby's balcony: floating stone bricks, and now and then something else, that weave out over the clouds and
    slowly climb, getting harder, to a platform with the red button. Also writes parkour.tscn, with the matching collision."""
    h, rng, count = House(), np.random.default_rng(23), 68
    placing = lambda at, facing_: lambda boards, turn=STANDING: h.put(boards, at, facing_ @ turn)

    def solid(x, y, z, turn, wide, long, deep):
        """What can be stood on: a box with its top at y."""
        h.hull([turn @ np.array([a, b, c]) + [x, y, z] for a in (-wide / 2, wide / 2) for b in (-deep, 0) for c in (-long / 2, long / 2)])

    def bricks(wide, long, low, high, tone=0.0, shift=0):
        """A course of stone bricks, laid flat in a running bond, from height low to high."""
        course, rows = [], max(2, round(long / .55))
        for j in range(rows):
            z0, z1 = -long / 2 + long * j / rows, -long / 2 + long * (j + 1) / rows
            ends = np.linspace(-wide / 2, wide / 2, max(1, round(wide / .8)) + 1)
            if (j + shift) % 2 and len(ends) > 1:  # Half a brick along.
                ends = np.concatenate(([ends[0]], (ends[1:] + ends[:-1]) / 2, [ends[-1]]))
            for i, (a, b) in enumerate(zip(ends, ends[1:])):
                k = (i * 3 + j * 2 + shift) % 4
                course.append(Board(box(a + .012, b - .012, -z1 + .012, -z0 - .012), low, high - .012 * (k % 2), tone + .07 * k - .1,
                    stamp=f"pk{b - a:.2f}x{z1 - z0:.2f}v{k}t{tone}", stone="block"))
        return course

    def brick(put, w, l):
        put(bricks(w, l, -.3, 0), LAID)
        put(bricks(w * .8, l * .8, -.6, -.3, -.12, 1), LAID)
        return w, l, .6

    def crate(put):
        put([Board(box(-.55, .55, -1.1, -.02), -.55, .55, -.12, stamp="cratebody")]
            + [Board(box(-.62, .62, y, y + .12), -.62, .62, .04, stamp="craterim") for y in (-1.15, -.12)]
            + [Board(box(x - .07, x + .07, -1.1, 0), z - .07, z + .07, stamp="cratepost") for x in (-.55, .55) for z in (-.55, .55)])
        return 1.24, 1.24, 1.15

    def can(put):
        tube = lambda a, b, r, stone, tone=0.0: Loft([(a, 0, 0, r), (b, 0, 0, r)], tone, stone)
        for a, b, r, stone in ((-1.9, -1.78, .6, "steel"), (-1.78, -.1, .65, "soda red"), (-1.1, -.65, .67, "white"), (-.1, 0, .6, "steel")):
            put([tube(a, b, r, stone)], LAID)
        return 1.2, 1.2, 1.9

    def table(put):
        put([Board(box(-.65, .65, -.14, 0), -1.1, 1.1, .05, stamp="pktable")]
            + [Board(box(x - .07, x + .07, -1.0, -.14), z - .07, z + .07, stamp="pkleg") for x in (-.5, .5) for z in (-.95, .95)])
        return 1.3, 2.2, .14

    def couch(put):
        put([Board(box(-1.2, 1.2, -.55, -.08), -.55, .55, -.1, stone="sofa", stamp="pkcouch")]
            + [Board(box(a + .02, a + .78, -.1, 0), -.25, .53, .06, stone="sofa", stamp="pkcushion") for a in (-1.2, -.4, .4)]
            + [Board(box(-1.2, 1.2, -.08, .7), -.55, -.3, stone="sofa", stamp="pkback")]
            + [Board(box(x - .06, x + .06, -.65, -.55), z - .06, z + .06, stamp="pkfoot") for x in (-1.05, 1.05) for z in (-.4, .4)])
        return 2.4, 1.1, .55

    def book(put):
        put([Board(box(-.75, .75, -.08, 0), -1.0, 1.0, stone="barn", stamp="pkcover"), Board(box(-.75, .75, -.5, -.42), -1.0, 1.0, stone="barn", stamp="pkcover"),
            Board(box(-.68, .7, -.42, -.08), -.94, .94, stone="bone", stamp="pkpages"), Board(box(-.78, -.68, -.5, 0), -1.0, 1.0, .06, stone="barn", stamp="pkspine"),
            Board(box(-.3, .3, 0, .008), -.5, .5, stone="gold", stamp="pklabel")])
        return 1.5, 2.0, .5

    def die(put):
        put([Board(box(-.6, .6, -1.2, 0), -.6, .6, stone="white", stamp="pkdie")]
            + [Board(box(x - .1, x + .1, 0, .006), z - .1, z + .1, stone="black", stamp="pkpip") for x, z in ((-.32, -.32), (0, 0), (.32, .32), (-.32, .32), (.32, -.32))]
            + [Board(box(x - .1, x + .1, y - .1, y + .1), s * .6, s * .606, stone="black", stamp="pkpip") for s in (-1, 1) for x, y in ((-.28, -.9), (.28, -.32))])
        return 1.2, 1.2, 1.2

    def beam(put):
        put([Board(box(-.22, .22, -.35, 0), -1.9, 1.9, .03, stamp="pkbeam")] + [Board(box(-.25, .25, -.37, .005), z - .07, z + .07, stone="iron", stamp="pkband") for z in (-1.5, 1.5)])
        return .44, 3.8, .35

    # What stands in for a brick, by step. Beams only come late.
    extras = {5: crate, 10: table, 15: couch, 21: can, 26: book, 31: die, 36: crate, 40: beam, 45: can, 49: table, 54: beam, 58: die, 61: crate, 65: beam}
    climbs = {43, 56, 63}  # Too high to jump: grab the edge.
    tilted = lambda yaw, most: facing(yaw) @ np.array([[1, 0, 0], [0, np.cos(most[0]), -np.sin(most[0])], [0, np.sin(most[0]), np.cos(most[0])]]) @ np.array(
        [[np.cos(most[1]), -np.sin(most[1]), 0], [np.sin(most[1]), np.cos(most[1]), 0], [0, 0, 1]])
    half = lambda turn, way, wide, long: abs(way @ turn[[0, 2], 0]) * wide / 2 + abs(way @ turn[[0, 2], 2]) * long / 2  # How far it reaches that way.
    placed = [(np.array([0, -11.0]), .1, 3.4)]  # Where, how high and how wide: the balcony first.

    def next_spot(turn_of, wide, long, gap, y, heading):
        """Somewhere a jump of `gap` away, roughly onwards, clear of the tower and of everything before."""
        here, last_turn, last_wide, last_long = last
        for attempt in range(600):
            bend = rng.normal(0, .65 + attempt / 300)
            angle = heading + bend
            way = np.array([np.sin(angle), -np.cos(angle)])
            yaw_turn = turn_of(angle)
            at = here + way * (half(last_turn, way, last_wide, last_long) + gap + half(yaw_turn, way, wide, long))
            far, size = np.linalg.norm(at), max(wide, long) / 2
            if not 16 < far < 130:
                continue
            if all(np.linalg.norm(at - p) > size + w + 1.6 or abs(y - q) > 6 for p, q, w in placed[:-1]):
                return at, angle, yaw_turn
        raise RuntimeError(f"No room for step {len(placed)}")

    top, heading = .6, 0.0
    last = (np.array([0, -13.0]), STANDING, 6.8, 0.0)
    for i in range(count):
        t = i / (count - 1)
        thing = extras.get(i)
        size = (2.4, 2.2, 2.0, 1.8, 1.7, 1.5, 1.4, 1.2, 1.1, 1.0)[min(int(t * 10), 9)]
        h2, h.parts = h.parts, []  # Measure it before placing it.
        wide, long, deep = thing(placing((0, 0, 0), STANDING)) if thing else (size, size, .6)
        h.parts = h2
        gap = 3.6 + 1.5 * t + rng.uniform(-.25, .25)
        rise = rng.uniform(.1, .5) + .55 * t
        if i == 0:
            gap, rise = 3.4, 0.0
        if i in climbs:
            gap, rise = 2.4, 1.95
        top += rise
        if i:
            drift = i * .065 - .3  # Out from the balcony at first, then round in one long open curve.
            trend = drift + 1.15 * np.sin(i * .5) + .5 * np.sin(i * 1.3) + rng.normal(0, .2)
            heading += np.angle(np.exp(1j * (trend - heading))) * .8
        spin = 0 if thing is beam else rng.uniform(-40, 40)
        tilt = (0, 0) if thing else tuple(np.radians(rng.uniform(-5, 5, 2)))
        turn_of = lambda angle: tilted(90 - np.degrees(angle) + spin if thing is beam else -np.degrees(angle) + spin, tilt)
        if i:
            at, heading, turn = next_spot(turn_of, wide, long, gap, top, heading)
        else:
            turn = turn_of(0)
            at = np.array([rng.uniform(-1, 1), -13 - gap - half(turn, np.array([0, -1]), wide, long)])
            heading = 0.0
        put = placing((at[0], top, at[1]), turn)
        if thing:
            thing(put)
        else:
            brick(put, size, size)
        solid(at[0], top, at[1], turn, wide, long, deep)
        if thing is couch:  # Its back stands up behind the seat.
            h.hull([turn @ np.array([a, b, c]) + [at[0], top, at[1]] for a in (-1.2, 1.2) for b in (0, .7) for c in (-.55, -.3)])
        last = (at, turn, wide, long)
        placed.append((at, top, max(wide, long) / 2))

    # The end: a wide platform, with a pedestal for the button in the middle.
    top += .6
    at, heading, turn = next_spot(lambda angle: facing(-np.degrees(angle)), 6, 6, 4.6, top, heading)
    (x, z), yaw = at, -np.degrees(heading)
    for wide, low, high, tone in ((6, -.4, 0, 0.0), (4.6, -.85, -.4, -.08), (2.8, -1.3, -.85, -.15)):
        h.put(bricks(wide, wide, low, high, tone, int(wide)), (x, top, z), facing(yaw) @ LAID)
    h.put([Board(box(a - .3, a + .3, 0, .7), b - .3, b + .3, stamp="pkmerlon", stone="stack") for a in (-2.7, 2.7) for b in (-2.7, 2.7)]
        + [Board(box(-.4, .4, 0, .85), -.4, .4, stamp="pkpedestal", stone="stack"), Board(box(-.52, .52, .85, 1.0), -.52, .52, .1, stamp="pkcap", stone="block")], (x, top, z), facing(yaw))
    solid(x, top, z, facing(yaw), 6, 6, 1.3)
    solid(x, top + 1.0, z, facing(yaw), 1.04, 1.04, 1.0)
    for a in (-2.7, 2.7):
        for b in (-2.7, 2.7):
            solid(*(facing(yaw) @ np.array([a, .7, b]) + [x, top, z]), facing(yaw), .6, .6, .7)
    print("ParkourButton position = Vector3(%.3f, %.3f, %.3f)" % (x, top + 1.0, z))

    h.scene("parkour", [], LOBBY)
    return h.parts


def parkour_button():
    """The red button, a model of its own so that it gets an outline. Its origin is on top of the pedestal."""
    h = House()
    h.put([Loft([(0, 0, 0, .36), (.08, 0, 0, .34)], 0, "iron"), Loft([(.08, 0, 0, .25), (.22, 0, 0, .25), (.27, 0, 0, .19)], .1, "soda red")], turn=LAID)
    return h.parts


def poster(name):
    """The picture of an imaginary band's poster, in two or three flat colours: 1 m wide and 1.375 m tall."""
    w, h = 128, 176
    paper, ink, spot = {"GOOSEFIST": ("e8b436", "17120f", "f4ead0"), "SIR MILDEW": ("17243d", "e6dcc0", "58b39a"), "VOID CASSEROLE": ("4b2a6e", "120c1c", "f08a3c"),
        "RAT TRIBUNAL": ("151212", "d9482b", "efe3c8"), "WIZARD TAX": ("ddd2b4", "b3262b", "1c1a22")}[name]
    paper, ink, spot = ("#" + c for c in (paper, ink, spot))
    image = Image.new("RGB", (w, h), paper)
    d = ImageDraw.Draw(image)
    d.fontmode = "1"
    dot = lambda x, y, r, c: d.ellipse((x - r, y - r, x + r, y + r), c)
    ray = lambda x, y, a, b, r0, r1, c: d.polygon([(x + r * np.cos(t), y + r * np.sin(t)) for t, r in ((a, r0), (a, r1), (b, r1), (b, r0))], c)
    if name == "GOOSEFIST":
        dot(64, 72, 50, spot)
        d.ellipse((26, 76, 98, 124), ink)  # Body, tail, neck, head and bill.
        d.polygon([(92, 92), (116, 72), (98, 112)], ink)
        d.polygon([(30, 100), (34, 44), (50, 40), (54, 92)], ink)
        dot(44, 40, 13, ink)
        d.polygon([(34, 36), (10, 42), (34, 50)], ink)
        dot(41, 37, 3, spot)
        d.polygon([(50, 90), (88, 86), (72, 112)], paper)
    elif name == "SIR MILDEW":
        dot(64, 62, 46, ink)
        dot(82, 52, 40, paper)
        for x, y, r in ((40, 122, 20), (82, 114, 28), (108, 128, 14)):
            d.rectangle((x - r // 4, y - 2, x + r // 4, 142), ink)
            d.pieslice((x - r, y - r, x + r, y + r), 180, 360, spot)
            dot(x - r // 3, y - r // 2, r // 7 + 1, ink)
            dot(x + r // 3, y - r // 3, r // 7 + 1, ink)
    elif name == "VOID CASSEROLE":
        for i in range(12):
            ray(64, 74, i * np.pi / 6, i * np.pi / 6 + .22, 0, 120, spot)
        dot(64, 74, 46, ink)
        d.polygon([(26, 74), (64, 50), (102, 74), (64, 98)], spot)
        dot(64, 74, 16, ink)
        dot(64, 74, 6, paper)
        d.rectangle((0, 134, w, h), paper)
    elif name == "RAT TRIBUNAL":
        for x in (24, 64, 104):
            y = 84 if x == 64 else 98
            d.polygon([(x - 20, 140), (x - 13, y), (x + 13, y), (x + 20, 140)], ink)
            for a in (-11, 11):
                dot(x + a, y - 15, 8, ink)
            d.polygon([(x - 14, y - 12), (x + 14, y - 12), (x, y + 16)], ink)
            for a in (-5, 5):
                dot(x + a, y - 6, 2, spot)
        d.polygon([(46, 56), (46, 36), (55, 46), (64, 32), (73, 46), (82, 36), (82, 56)], spot)
    else:
        d.polygon([(64, 10), (98, 78), (30, 78)], ink)
        d.ellipse((14, 70, 114, 90), ink)
        d.polygon([(38, 90), (90, 90), (64, 138)], spot)
        for x in (52, 76):
            dot(x, 96, 4, paper)
        dot(66, 48, 10, paper)
        d.rectangle((65, 40, 67, 56), ink)
    size, face = 46, PROPS.parents[1] / "core/ui/theme/fonts" / "jersey_15.ttf"
    while d.textlength(name, font=ImageFont.truetype(face, size)) > w - 12:
        size -= 1
    d.text((64, 158), name, spot if name != "WIZARD TAX" else ink, ImageFont.truetype(face, size), "mm")
    if name == "GOOSEFIST":
        d.text((64, 158), name, ink, ImageFont.truetype(face, size), "mm")
    return np.array(image)


def decor():
    """What furnishes the lobby, half medieval and half modern. Also writes decor.tscn, with the collision of the big things."""
    h, rng, flames = House(), np.random.default_rng(77), []
    inward = lambda k: facing(k * 45 + 180)
    spot = lambda k, x, y, z: inward(k) @ np.array([x, 0, z]) + [0, y, 0]  # On side k, with z = -8.8 at its wall.
    tube = lambda rings, stone, tone=0.0, wide=1.0: Loft([(z, 0, 0, r) for z, r in rings], tone, stone, wide=wide)

    def rounds(at, turn, *tubes):
        h.put(tubes, at, turn @ LAID)

    def skull(at, yaw, size=1.25):
        turn = facing(yaw)
        rounds(at, turn, Loft([(z * size, 0, y * size, r * size) for z, y, r in ((0, -.02, .05), (.05, -.025, .062), (.075, .0, .085), (.12, .01, .1), (.17, .015, .095), (.21, .02, .055))], 0, "bone", wide=.92))
        holes = [box(a * .044 - .02, a * .044 + .02, .095, .135) for a in (-1, 1)] + [box(-.01, .01, .07, .09)] + [box(a - .003, a + .003, .01, .045) for a in (-.018, 0, .018)]
        h.put([Board(np.array(o) * size, 0, z * size, stone="black", stamp="socket") for o, z in zip(holes, (.092, .092, .09, .076, .076, .076))], at, turn)

    def candles(at, count, spread=.13):
        for i in range(count):
            a, tall, wide = i * 2.4, rng.uniform(.1, .32), rng.uniform(.028, .045)
            foot = np.array(at) + np.array([np.cos(a), 0, np.sin(a)]) * spread * (i > 0)
            rounds(foot, facing(rng.uniform(0, 90)), tube([(0, wide * 1.7), (.015, wide * 1.4), (.02, wide), (tall, wide)], "bone", .08), tube([(tall, .005), (tall + .03, .005)], "black"))
            flames.append(([tube([(0, .008), (.025, .02), (.05, .013), (.085, .002)], "glow", .1)], [], LAID, foot + [0, tall + .012, 0]))

    def potion(at, kind, stone, size=1.0):
        glass = [[(0, .05), (.03, .085), (.09, .092), (.14, .06), (.17, .028), (.24, .026), (.25, .034), (.265, .034)], [(0, .05), (.17, .052), (.2, .024), (.27, .022), (.28, .03), (.295, .03)], [(0, .085), (.02, .09), (.16, .03), (.23, .026), (.24, .034), (.255, .034)]][kind]
        body = tube([(z * size, r * size) for z, r in glass], stone, .05)
        if stone in ("brew", "glow"):
            flames.append(([body], [], facing(20) @ LAID, np.array(at, float)))
        else:
            rounds(at, facing(20), body)
        top = glass[-1][0] * size
        rounds(at, facing(20), tube([(top - .01, .02 * size), (top + .035, .024 * size)], "rope", -.1))

    def can(at, stone, yaw=0, tipped=False):
        turn = facing(yaw) @ (LAID if tipped else STANDING)
        rounds(np.array(at) + [0, .05 if tipped else 0, 0], turn, tube([(0, .04), (.012, .05)], "steel"), tube([(.012, .05), (.15, .05)], stone, .05), tube([(.06, .0525), (.095, .0525)], "white", .1), tube([(.15, .05), (.168, .04)], "steel", .1))

    def bag(at, stone, yaw=0, flat=True):
        turn = facing(yaw) @ (LAID if flat else STANDING)
        at = np.array(at) + [0, .07 if flat else 0, 0]
        for way in (STANDING, np.diag([1., -1., -1.])):  # Puffed up in the middle, flat at both ends.
            h.put([Board(box(-.16, .16, 0, .17), -.07, .07, .03, .36, stone=stone, stamp=f"bag{stone}"), Board(box(-.17, .17, .165, .205), -.014, .014, .22, stone=stone, stamp=f"crimp{stone}")], np.array(at) + turn @ np.array([0, .19, 0]), turn @ way)
        h.put([Board([(-.09, .19), (0, .1), (.09, .19), (0, .28)], .03, .074, .1, stone="white", stamp="crest"), Board(box(-.035, .035, .165, .215), .03, .08, stone="soda red", stamp="crestdot")], at, turn)

    def couch(at, yaw, wide):
        w, n, part = wide / 2, round((wide - .5) / .85), []
        part += [Board(box(-w + .05, w - .05, .08, .3), -.45, .42, -.12, stone="sofa", stamp="couchbase"), Board(box(-w + .1, w - .1, .3, .92), -.48, -.24, -.02, stone="sofa", stamp="couchback")]
        part += [Board(box(a - .13, a + .13, .08, .66), -.48, .46, .04, stone="sofa", stamp="coucharm") for a in (.13 - w, w - .13)]
        edges = np.linspace(.26 - w, w - .26, n + 1)
        part += [Board(box(a + .008, b - .008, .3, .47), -.26, .45, .08, stone="sofa", stamp="cushion") for a, b in zip(edges, edges[1:])]
        h.put(part, at, facing(yaw), True)
        h.put([Board(box(a + .02, b - .02, .5, .97), -.26, -.12, .05, stone="sofa", stamp="backcushion") for a, b in zip(edges, edges[1:])]
            + [Board(box(x - .05, x + .05, 0, .08), z - .05, z + .05, stamp="couchfoot") for x in (.15 - w, w - .15) for z in (-.35, .35)], at, facing(yaw))
        for x, stone, lean in ((.5 - w, "gold", 14), (w - .5, "soda red", -12)):
            a = np.radians(lean)
            h.put([Board(box(-.2, .2, 0, .4), -.06, .06, stone=stone, stamp=f"pillow{stone}")], np.array(at) + facing(yaw) @ np.array([x, .48, -.03]), facing(yaw) @ np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]))

    # Bookcases between the windows of three sides, with a shelf each for other things.
    for k in (0, 1, 7):
        bookcase(h, 0, .1, 8.78, inward(k), rng, .86, 4, (2,))
        shelf, top = lambda x: spot(k, x, .1 + 1.34, -8.52), lambda x: spot(k, x, .1 + 2.62, -8.52)
        skull(shelf((-.45, .1, .5)[k % 3]), k * 45 + 180 + 12, 1.15)
        for i, x in enumerate(x for x in (-.6, -.35, -.1, .15, .4, .62) if abs(x - (-.45, .1, .5)[k % 3]) > .2):
            potion(shelf(x), (i + k) % 3, ("potion", "brew", "balloon", "ice", "gold")[(i * 2 + k) % 5])
        candles(top(-.55), 3, .1)
        if k != 1:
            skull(top(.55), k * 45 + 165)
        else:
            can(top(.5), "ice")
            can(top(.63), "soda red")

    # The alchemist's bench, and a cauldron beside it.
    h.put([Board(box(-1.35, 1.35, .86, .96), -8.72, -7.86, stamp="benchtop"), Board(box(-1.2, 1.2, .3, .37), -8.65, -7.95, -.1, stamp="benchshelf")]
        + [Board(box(x - .07, x + .07, 0, .86), z - .07, z + .07, stamp="deskleg") for x in (-1.22, 1.22) for z in (-8.6, -7.98)], (0, .1, 0), inward(6), True)
    for i, (x, z) in enumerate(((-1.2, -8.5), (-.95, -8.55), (-.7, -8.5), (-.45, -8.56), (-1.05, -8.25), (-.72, -8.22), (.95, -8.55), (1.17, -8.45))):
        potion(spot(6, x, 1.06, z), i % 3, ("brew", "potion", "gold", "ice", "balloon", "brew", "potion", "brew")[i], 1.15)
    for x in (-.9, -.3, .1, .7):
        potion(spot(6, x, .47, -8.4), 1 if x < 0 else 2, "balloon" if x < 0 else "potion", 1.3)
    h.put([Board(box(-.26 if a < 0 else 0, 0 if a < 0 else .26, -.19, .19), 0, .035, .1, stone="bone", stamp="page") for a in (-1, 1)] + [Board(box(-.28, .28, -.21, .21), -.005, .01, stone="barn", stamp="cover")], spot(6, .1, 1.065, -8.2), inward(6) @ facing(8) @ LAID)
    skull(spot(6, .55, 1.06, -8.45), 90 - 15)
    candles(spot(6, .15, 1.06, -8.55), 3, .12)
    can(spot(6, .95, 1.06, -8.12), "brew")
    pot = spot(6, 2.35, .1, -7.95)
    rounds(pot, STANDING, tube([(.1, .2), (.2, .36), (.4, .42), (.6, .36), (.66, .34), (.7, .4), (.74, .4)], "cast iron", .05))
    h.put([Board(box(x - .04, x + .04, 0, .22), z - .04, z + .04, stone="iron", stamp="potfoot") for x, z in ((-.2, -.15), (.2, -.15), (0, .22))], pot)
    flames.append(([tube([(.74, .35), (.755, .35)], "brew", .08), *(Loft([(.75, x, y, r), (.75 + r * .7, x, y, r * .6)], .15, "brew") for x, y, r in ((.1, .12, .07), (-.14, .02, .05), (.03, -.18, .06)))], [], LAID, pot))
    h.hull([pot + [x, y, z] for x in (-.36, .36) for y in (0, .72) for z in (-.36, .36)])

    # The television on its console, and the couches round it.
    h.put([Board(box(-1.3, 1.3, .06, .48), -8.72, -8.22, .1, stone="enamel", stamp="console"), Board(box(-1.24, 1.24, 0, .06), -8.66, -8.28, stone="black", stamp="consolefoot")], (0, .1, 0), inward(2), True)
    h.put([Board(box(a, a + .8, .11, .43), -8.3, -8.2, -.05, stone="enamel", stamp="drawer") for a in (-1.24, -.4, .44)] + [Board(box(a + .3, a + .5, .36, .385), -8.3, -8.185, stone="black", stamp="pull") for a in (-1.24, -.4, .44)], (0, .1, 0), inward(2))
    h.put([Board(box(-.86, .86, .58, 1.55), -8.56, -8.5, .05, stone="black", stamp="tv")], (0, .1, 0), inward(2), True)
    h.put([Board(box(-.83, .83, .625, 1.52), -8.52, -8.495, -.12, stone="dark iron", stamp="tvscreen"), Board(box(-.3, .3, .48, .5), -8.64, -8.42, stone="black", stamp="tvfoot"), Board(box(-.05, .05, .48, .6), -8.58, -8.52, stone="black", stamp="tvneck"),
        Board(box(.62, .98, .48, .55), -8.45, -8.25, stone="black", stamp="gamebox"), Board(box(.66, .7, .505, .52), -8.3, -8.245, stone="soda red", stamp="gamelight")], (0, .1, 0), inward(2))
    candles(spot(2, -1.1, .58, -8.45), 3, .1)
    skull(spot(2, 1.12, .58, -8.42), -70)
    h.put([Board(box(4.3, 8, -1.95, 2.05), .05, .108, keep=(0,), stone="royal", stamp="rug")] + [Board(o, .05, .114, keep=(0,), stone="gold", stamp="rughem") for o in framed(4.5, 7.8, -1.75, 1.85, .07)], turn=LAID)
    couch((4.45, .1, 0), 90, 2.7)
    couch((6.5, .1, 2.75), 180, 2.0)
    h.put([Board(box(-.42, .42, .36, .43), -.72, .72, .05, stamp="coffeetop")] + [Board(box(x - .03, x + .03, 0, .36), z - .03, z + .03, stone="black", stamp="coffeeleg") for x in (-.36, .36) for z in (-.64, .64)], (6.3, .1, 0), solid=True)
    can((6.1, .53, -.35), "soda red"), can((6.02, .53, -.2), "ice"), can((6.5, .53, .5), "brew", 65, True)
    bag((6.42, .53, -.35), "crisps", 65), bag((6.15, .53, .55), "royal", -30)
    candles((6.38, .53, .12), 4, .12)

    # The long table, the laptop's desk and the floor.
    skull((-4.7, 1.06, 4.1), 150), candles((-4.2, 1.06, 4.0), 5, .15)
    can((-5.3, 1.06, 4.25), "ice", 20, True)
    bag((-3.75, 1.06, 4.3), "soda red", 160), bag((-5.35, 1.06, 3.75), "crisps", 200)
    potion((-4.95, 1.06, 3.8), 0, "potion", 1.2)  # The near end is the tape player's, which is in lobby.tscn.
    desk = lambda x, z: facing(135) @ np.array([x, 0, z]) + [0, 1, 0]
    can(desk(-.62, 7.75), "brew"), can(desk(-.78, 7.9), "soda red"), bag(desk(.72, 7.55), "crisps", 350), candles(desk(.8, 8), 2, .1), skull(desk(-.85, 7.45), 330, 1.1)
    can((5.2, .1, -1.75), "ice", 40, True), can((-2.2, .1, 5.3), "soda red", 110, True), can((7.5, .1, 4.3), "crisps"), bag((5.0, .1, 1.95), "blade", 130), bag((-6.9, .1, 1.8), "crisps", 30)
    for x, z, n in ((-6.9, -3.0, 5), (6.6, -3.1, 4), (-2.3, 7.7, 6), (2.5, 7.8, 5), (-7.0, 3.1, 4)):
        candles((x, .1, z), n, .2)
    skull((-6.95, .1, -2.45), 100), skull((2.0, .1, 8.0), 195)

    # Candle stands on both sides of the way to the balcony.
    for x in (-1.95, 1.95):
        at = (x, .1, -7.3)
        h.put([Board(box(-.03, .03, .04, 1.4), -.03, .03, stone="iron", stamp="standpole"), Board(box(-.2, .2, 0, .05), -.2, .2, stone="iron", stamp="standfoot")], at, solid=True)
        h.put([Board(box(-.36, .36, 1.2, 1.24), -.02, .02, stone="iron", stamp="standarm")] + [Board(box(a - .02, a + .02, 1.2, 1.36), -.02, .02, stone="iron", stamp="standtip") for a in (-.34, .34)] + [Board(box(a - .07, a + .07, y, y + .025), -.07, .07, stone="iron", stamp="standcup") for a, y in ((-.34, 1.35), (0, 1.4), (.34, 1.35))], at)
        for a, y in ((-.34, 1.375), (0, 1.425), (.34, 1.375)):
            candles((x + a, .1 + y, -7.3), 1)

    # Posters on the two sides without windows.
    for name, k, x, y, lean in (("GOOSEFIST", 5, -1.38, 2.35, 2), ("SIR MILDEW", 5, 1.38, 2.3, -2.5), ("RAT TRIBUNAL", 3, -1.32, 3.0, -2), ("VOID CASSEROLE", 3, 0, 3.15, 1.5), ("WIZARD TAX", 3, 1.32, 2.95, 3)):
        a, picture = np.radians(lean), poster(name)
        turn, at = inward(k) @ np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]), spot(k, x, y, -8.8)

        def show(image, where, turn=turn, at=at, picture=picture):
            local = (where - at) @ turn
            image[:] = picture[np.clip(((.6875 - local[..., 1]) * 128).astype(int), 0, 175), np.clip(((local[..., 0] + .5) * 128).astype(int), 0, 127)]
        h.put([Board(box(-.5, .5, -.6875, .6875), 0, .015, keep=(0,), stone="bone", stamp=name, decal=show)] + [Board(box(b - .035, b + .035, c - .035, c + .035), 0, .02, keep=(0,), stone="enamel", stamp="tape", tone=.1) for b in (-.47, .47) for c in (-.66, .66)], at, turn)

    # Junk piled up against the walls. A corner is named by the side before it, and has its walls behind it at z = -9.5.
    corner = lambda j: facing(j * 45 + 202.5)

    def set_down(boards, frame, x, y, z, yaw=0, solid=True):
        turn = frame @ facing(yaw)
        at = frame @ np.array([x, 0, z]) + [0, .1 + y, 0]
        h.put(boards, at, turn, solid)
        return turn, at

    def crate(frame, x, y, z, size=.8, yaw=0):
        a = size / 2
        set_down([Board(box(-a + .03, a - .03, .03, size - .03), -a + .03, a - .03, -.14, stamp=f"cratebody{size}")], frame, x, y, z, yaw)
        for side in range(4):
            rail = [Board(box(-a, a, v, v + .11), a - .05, a + .005, .04, stamp=f"craterail{size}") for v in (0, size - .11)] + [Board(box(b, b + .1, .1, size - .1), a - .05, a, .0, stamp=f"cratepost{size}") for b in (-a, a - .1)]
            c = size - .22
            rail.append(Board([(-c / 2, .11), (-c / 2 + .13, .11), (c / 2, size - .11), (c / 2 - .13, size - .11)], a - .05, a - .008, .08, stamp=f"cratebrace{size}"))
            h.put(rail, frame @ np.array([x, 0, z]) + [0, .1 + y, 0], frame @ facing(yaw + 90 * side))

    def carton(frame, x, y, z, wide=.6, tall=.45, deep=.45, yaw=0, open_=False):
        w, d = wide / 2, deep / 2
        turn, at = set_down([Board(box(-w, w, 0, tall), -d, d, stone="card", stamp=f"carton{wide}{tall}{deep}")], frame, x, y, z, yaw)
        h.put([Board(box(-.04, .04, tall - .12, tall + .004), -d - .004, d + .004, .15, stone="bone", stamp=f"tape{tall}")] if not open_ else [Board(box(-w + .02, w - .02, tall - .01, tall + .003), -d + .02, d - .02, -.5, stone="card", stamp="inside")], at, turn)
        if open_:
            for side, (half, reach) in enumerate(((w, d), (d, w), (w, d), (d, w))):
                a = np.radians(35 + 12 * (side % 3))
                h.put([Board(box(-half, half, 0, .2), -.008, .008, .06, stone="card", stamp=f"flap{half}")], at + turn @ facing(90 * side) @ np.array([0, tall, reach]), turn @ facing(90 * side) @ np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]))

    def trash(frame, x, y, z, size=1.0, yaw=0):
        at, turn = frame @ np.array([x, 0, z]) + [0, .1 + y, 0], frame @ facing(yaw)
        rings = [(0, 0, 0, .26), (.07, 0, 0, .35), (.24, .02, .01, .37), (.4, .01, .02, .27), (.5, 0, .01, .1), (.54, 0, 0, .05), (.6, .015, 0, .09), (.66, .03, 0, .1)]
        rounds(at, turn, Loft([(a * size, b * size, c * size, q * size) for a, b, c, q in rings], .06, "trash"), Loft([(.52 * size, 0, 0, .062 * size), (.555 * size, 0, 0, .062 * size)], 0, "soda red"))
        h.hull([turn @ np.array([a, b, c]) * size + at for a in (-.27, .27) for b in (0, .45) for c in (-.27, .27)])

    def cask(frame, x, y, z):
        at = frame @ np.array([x, 0, z]) + [0, .1 + y, 0]
        h.put([Loft([(a, 0, 0, b) for a, b in ((0, .3), (.2, .355), (.45, .375), (.7, .355), (.9, .3))], -.04, None), Loft([(.87, 0, 0, .255), (.905, 0, 0, .255)], -.15, None)], at, frame @ LAID)
        h.put([Loft([(a, 0, 0, b + .012), (a + .06, 0, 0, b + .02 * c + .012)], 0, "dark iron") for a, b, c in ((.03, .31, .7), (.27, .362, .3), (.57, .372, -.3), (.81, .326, -.7))], at, frame @ LAID)
        h.hull([frame @ np.array([a, b, c]) + at for a in (-.3, .3) for b in (0, .9) for c in (-.3, .3)])

    def speaker(frame, x, y, z, tall=1.1, yaw=0):
        cones = [(.3, .2), (.74, .15), (.97, .06)] if tall > 1 else [(.32, .23)]
        turn, at = set_down([Board(box(-.29, .29, 0, tall), -.24, .22, .04, stone="black", stamp=f"speaker{tall}")], frame, x, y, z, yaw)
        for v, q in cones:
            h.put([Loft([(.2, 0, v, q), (.238, 0, v, q)], .1, "dark iron"), Loft([(.225, 0, v, q * .84), (.242, 0, v, q * .84)], -.1, "black"), Loft([(.235, 0, v, q * .36), (.255, 0, v, q * .28)], .2, "dark iron")], at, turn)

    def books(frame, x, y, z, count, yaw=0):
        for i in range(count):
            stone, a = ("royal", "barn", "shutter", "blade", "gold")[(i * 3 + count) % 5], rng.uniform(-14, 14)
            set_down([Board(box(-.17, .17, 0, .062), -.12, .12, stone=stone, stamp=f"flatbook{stone}"), Board(box(-.155, .175, .012, .05), -.11, .125, .05, stone="bone", stamp="pages")], frame, x + rng.uniform(-.02, .02), y + .064 * i, z, yaw + a, False)

    def pizza(frame, x, y, z, count):
        for i in range(count):
            set_down([Board(box(-.24, .24, 0, .05), -.24, .24, .04 * (i % 2), stone="card", stamp=f"pizza{i % 2}"), Board(box(-.12, .12, .045, .053), -.12, .12, stone="soda red", stamp="pizzamark")], frame, x + rng.uniform(-.03, .03), y + .052 * i, z, rng.uniform(-20, 20), False)

    on = lambda frame, x, y, z: frame @ np.array([x, 0, z]) + [0, .1 + y, 0]

    c = corner(0)  # Crates.
    crate(c, -.1, 0, -8.75, .85, 6), crate(c, .95, 0, -8.35, .75, -20), crate(c, .1, .85, -8.8, .62, -14), crate(c, -1.0, 0, -8.4, .62, 28), trash(c, .35, 0, -7.9, .85)
    skull(on(c, .1, 1.47, -8.75), 200), can(on(c, 1.05, .75, -8.3), "ice"), can(on(c, .9, .75, -8.2), "soda red"), candles(on(c, -1.0, .62, -8.4), 3, .1)
    c = corner(7)  # Trash.
    trash(c, -.35, 0, -8.7, 1.15), trash(c, .5, 0, -8.6, 1.05, 40), trash(c, .05, 0, -7.95, .95, 80), trash(c, .1, .46, -8.55, .9, 20), trash(c, -1.15, 0, -8.2, 1, 10)
    pizza(c, 1.15, 0, -8.05, 5), can(on(c, 1.2, .26, -8.05), "brew"), bag(on(c, .75, 0, -7.6), "royal", 200), can(on(c, -.6, 0, -7.6), "crisps", 30, True)
    c = corner(1)  # Casks behind the lamp.
    cask(c, -.35, 0, -8.7), cask(c, .5, 0, -8.6), cask(c, .08, .9, -8.75), carton(c, 1.2, 0, -8.15, .62, .5, .5, -25, True), books(c, -1.1, 0, -8.2, 7), candles(on(c, .55, .9, -8.5), 3, .1)
    c = corner(2)  # Cartons.
    carton(c, -.15, 0, -8.75, .8, .6, .6, 8), carton(c, .75, 0, -8.45, .7, .55, .55, -20), carton(c, .1, .6, -8.7, .62, .45, .48, -12, True), carton(c, -1.0, 0, -8.3, .6, .4, .5, 30), carton(c, .85, .55, -8.4, .45, .3, .35, 5)
    trash(c, .2, 0, -7.95, .8), books(c, -1.0, .4, -8.3, 4, 20), skull(on(c, .85, .85, -8.4), 270)
    c = corner(3)  # The loot chests, which are items in lobby.tscn, on crates with spilled coins.
    crate(c, -.75, 0, -8.5, .7, 14), crate(c, .72, 0, -8.5, .62, -16), trash(c, 1.35, 0, -8.1, .75)
    set_down([Board(box(-.6, .6, 0, .16), -.36, .36, stamp="chestbase")], c, 0, 0, -8.35)
    for i in range(34):
        a, q = rng.uniform(0, 6.3), rng.uniform(.45, .95) * (1 if i % 3 else .8)
        set_down([Board(box(-.035, .035, 0, .014), -.035, .035, .1 * (i % 3), stone="gold", stamp=f"coin{i % 3}")], c, q * np.cos(a) * 1.1, 0, -7.95 + abs(np.sin(a)) * q * .7, rng.uniform(0, 90), False)
    set_down([Board(box(-.95, .95, 1.75, 2.2), -.05, .05, .05, stamp="chestsign")] + [Board(box(x - .05, x + .05, 0, 2.3), -.09, -.02, stamp="signpost") for x in (-.8, .8)], c, 0, 0, -9.0, 0, False)
    c = corner(4)  # The wardrobe, with one door open.
    set_down([Board(box(-.75, .75, .08, 2.25), -.32, -.27, -.3, stamp="wardrobeback")] + [Board(box(x - .04, x + .04, 0, 2.25), -.32, .3, stamp="wardrobeside") for x in (-.73, 0, .73)]
        + [Board(box(-.8, .8, a, b), -.35, .36, .06, stamp=f"wardrobe{a}") for a, b in ((.04, .14), (2.25, 2.33))], c, 0, 0, -8.8)
    set_down([Board(box(-.8, .8, 2.33, 2.72), .2, .27, .05, stamp="wardrobesign"), Board(box(.04, .7, .14, 2.25), .28, .33, .1, stamp="wardrobedoor"), Board(box(.12, .62, .4, 2.1), .32, .345, .1, stone="ice", stamp="mirror"), Board(box(.05, .09, 1.05, 1.25), .33, .37, stone="gold", stamp="doorpull")]
        + [Board(o, .32, .36, .0, stone="gold", stamp="mirrorframe") for o in framed(.12, .62, .4, 2.1, .04)] + [Board(box(-.7, 0, 1.95, 1.98), -.02, .02, stone="iron", stamp="rail")], c, 0, 0, -8.8, 0, False)
    for i, (x, stone, long) in enumerate(((-.62, "soda red", .85), (-.5, "shutter", 1.1), (-.38, "bone", .75), (-.26, "royal", 1.2), (-.14, "gold", .8))):
        set_down([Board([(-.2, 1.88 - long), (.2, 1.88 - long), (.13, 1.88), (-.13, 1.88)], -.035, .035, stone=stone, stamp=f"clothes{stone}"), Board(box(-.012, .012, 1.88, 1.97), -.012, .012, stone="iron", stamp="hook")], c, x, 0, -8.8, 90, False)
    set_down([Board(box(-.68, 0, .14, 2.25), -.02, .03, .1, stamp="wardrobedoor2"), Board(box(-.62, -.58, 1.05, 1.25), .03, .07, stone="gold", stamp="doorpull")], c, -.75, 0, -8.5, 68, False)
    h.put([Board(box(x - .06, x + .06, 0, .1), -.14, .12, stone="barn", stamp="boot") for x in (-.09, .09)] , on(c, -.38, .14, -8.7), c)
    crate(c, 1.3, 0, -8.1, .62, -18), can(on(c, 1.3, .62, -8.1), "ice")
    c = corner(5)
    trash(c, -.2, 0, -8.7, 1), trash(c, .55, 0, -8.55, 1.1, 30), books(c, -.75, 0, -8.35, 6)
    c = corner(6)
    crate(c, -.35, 0, -8.6, .8, 10), crate(c, .65, 0, -8.5, .7, -16), carton(c, -.3, .8, -8.6, .6, .4, .45, -10, True), books(c, .65, .7, -8.5, 5), trash(c, 1.3, 0, -8.05, .8), cask(c, -1.2, 0, -8.15), potion(on(c, -1.15, .9, -8.1), 0, "brew", 1.3)

    # More along the walls: speakers round the television, a band's corner and a fridge.
    for x in (-1.72, 1.72):
        speaker(inward(2), x, 0, -8.5, 1.1, -8 if x > 0 else 8)
    skull(spot(2, -1.72, 1.2, -8.5), -90)
    f = inward(5)
    speaker(f, 1.75, 0, -8.5), speaker(f, -1.57, .66, -8.5, .62, 5)
    turn, at = set_down([Board(box(-.36, .36, 0, .62), -.2, .18, .02, stone="trash", stamp="amp")], f, -1.55, 0, -8.5, 8)
    h.put([Board(box(-.32, .32, .04, .46), .17, .19, .0, stone="card", stamp="ampcloth"), Board(box(-.32, .32, .49, .58), .17, .19, .0, stone="gold", stamp="amppanel")] + [Board(box(x - .017, x + .017, .518, .552), .18, .21, stone="black", stamp="knob") for x in np.linspace(-.25, .25, 6)] + [Board(box(-.1, .1, .62, .66), -.02, .02, stone="black", stamp="amphandle")], at, turn)
    lean = np.radians(16)
    h.put([Board([(-.17, 0), (.15, 0), (.12, .24), (-.12, .24)], -.03, .03, stone="soda red", stamp="guitar"), Board([(-.11, .22), (.11, .22), (.2, .42), (-.15, .39)], -.03, .03, stone="soda red", stamp="guitarhorns"), Board(box(-.07, .07, .08, .3), .025, .036, stone="white", stamp="pickguard"),
        Board(box(-.026, .026, .2, 1.0), .0, .042, stone="barn", stamp="neck"), Board([(-.035, 1.0), (.035, 1.0), (.06, 1.16), (-.03, 1.16)], .0, .03, stone="black", stamp="headstock"), Board(box(-.05, .05, .1, .13), .036, .046, stone="steel", stamp="bridge")],
        on(f, -.95, .02, -8.35), f @ facing(-6) @ np.array([[1, 0, 0], [0, np.cos(lean), np.sin(lean)], [0, -np.sin(lean), np.cos(lean)]]))
    f = inward(7)
    turn, at = set_down([Board(box(-.34, .34, .03, 1.12), -.32, .28, .12, stone="enamel", stamp="fridge")], f, 1.45, 0, -8.42)
    h.put([Board(box(-.335, .335, .78, 1.1), .28, .33, .16, stone="enamel", stamp="freezer"), Board(box(-.335, .335, .06, .755), .28, .33, .16, stone="enamel", stamp="fridgedoor")] + [Board(box(.24, .27, a, b), .33, .365, stone="steel", stamp="handle") for a, b in ((.82, .98), (.48, .72))]
        + [Board(box(a, a + w, b, b + t), .325, .336, stone=k, stamp=f"sticker{k}") for a, b, w, t, k in ((-.24, .9, .1, .1, "soda red"), (-.1, .84, .08, .06, "gold"), (-.22, .55, .13, .16, "bone"), (-.02, .38, .09, .09, "royal"))], at, turn)
    pizza(f, 1.42, 1.12, -8.42, 3), can(on(f, 1.4, 1.28, -8.4), "soda red"), can(on(f, 1.54, 1.28, -8.45), "ice")
    crate(f, -1.45, 0, -8.42, .62, 9), books(f, -1.45, .62, -8.42, 5)
    f = inward(0)
    carton(f, 1.4, 0, -8.45, .6, .4, .5, 10), pizza(f, 1.4, .4, -8.45, 4), books(f, -1.25, 0, -8.5, 9), books(f, -1.6, 0, -8.42, 5)
    f = inward(1)
    carton(f, -1.45, 0, -8.42, .65, .5, .5, -8, True), cask(f, 1.4, 0, -8.42)
    for x, lean, turn_ in ((-.1, 12, 10), (.08, -9, 60), (0, 4, 120)):  # Swords in the cask.
        a = np.radians(lean)
        h.put([Board(box(-.028, .028, .1, .75), -.008, .008, stone="steel", stamp="blade_"), Board(box(-.12, .12, .75, .79), -.02, .02, stone="gold", stamp="guard"), Board(box(-.018, .018, .79, .95), -.018, .018, stone="barn", stamp="hilt"), Board(box(-.03, .03, .95, 1.0), -.03, .03, stone="gold", stamp="pommel")],
            on(f, x + 1.4, .62, -8.42), f @ facing(turn_) @ np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]))
    f = inward(3)
    pizza(f, 1.6, 0, -8.4, 6), carton(f, -1.65, 0, -8.42, .6, .45, .5, 12), trash(f, -2.2, 0, -8.25, .8)
    crate(inward(6), -1.85, 0, -8.42, .62, -7), potion(spot(6, -1.75, .72, -8.4), 0, "balloon", 1.3), potion(spot(6, -2.0, .72, -8.45), 2, "gold", 1.2)

    # Beanbags, and a lamp by the couch.
    for x, z, stone in ((5.75, -2.45, "soda red"), (-2.6, 1.1, "gold")):
        rounds((x, .1, z), facing(25), Loft([(0, 0, 0, .4), (.1, 0, 0, .5), (.28, 0, .03, .48), (.42, 0, .1, .36), (.56, 0, .2, .2), (.62, 0, .23, .08)], 0, stone))
        h.hull([(x + a, y, z + b) for a in (-.36, .36) for y in (.1, .4) for b in (-.36, .36)])
    lamp = np.array([7.85, .1, 2.9])
    rounds(lamp, STANDING, tube([(0, .17), (.03, .15)], "black"), tube([(.02, .018), (1.5, .018)], "black"))
    flames.append(([tube([(1.42, .24), (1.75, .15)], "glow", -.1)], [], LAID, lamp))
    h.hull([lamp + [a, y, b] for a in (-.12, .12) for y in (0, 1.6) for b in (-.12, .12)])

    # Strings of little lights right round the room.
    for k in range(8):
        half, turn = 8.6 * np.tan(np.pi / 8), inward(k)
        xs = np.linspace(-half, half, 25)
        ys = 5.25 - .55 * (1 - (2 * (np.mod((xs + half) / half, 1.0001)) - 1) ** 2)
        for i, (x, y) in enumerate(zip(xs, ys)):
            if i:
                a, b = np.array([xs[i - 1], ys[i - 1]]), np.array([x, y])
                h.put([Board([a + [0, -.009], b + [0, -.009], b + [0, .009], a + [0, .009]], -.009, .009, stone="black", stamp="wire", keep=(0, 1, 2, 4))], turn @ np.array([0, 0, -8.6]), turn)
            if i % 2:
                flames.append(([Board(box(-.028, .028, -.085, -.01), -.028, .028, .15, stone="glow", stamp="bulb")], [], turn, turn @ np.array([x, y, -8.6])))

    h.scene("decor", [], LOBBY)
    decor.flames = flames
    return h.parts


def decor_glow():
    """The flames and the potions that shine."""
    if not hasattr(decor, "flames"):
        decor()
    return decor.flames


def arcade():
    """The arcade machine: 76 cm wide, with its back at z = 0 and its front towards +z. Also writes arcade.tscn, with its collision, and
    the lit sign above its screen. The screen and the sign are in lobby.tscn."""
    h, w = House(), .36

    def striped(image, at):
        v = at[..., 1] + at[..., 2] * .9
        for low, high, stone in ((.72, .84, "gold"), (.88, .92, "bone"), (2.02, 2.1, "gold")):
            image[(v > low) & (v < high)] = rgb(PLAIN[stone][5])

    # The sides, from profiles of (depth, height).
    for i, side in enumerate(([(0, 0), (.68, 0), (.68, .84), (0, .84)], [(0, .84), (.84, .84), (.84, .96), (0, 1.08)], [(0, 1.06), (.6, .985), (.46, 1.6), (0, 1.6)], [(0, 1.6), (.64, 1.6), (.6, 1.92), (0, 1.92)])):
        h.put([Board([(-side[j][0], side[j][1]) for j in (1, 0, 3, 2)], w, w + .03, stone="soda red", stamp=f"right{i}", decal=striped)], turn=facing(90))
        h.put([Board(side, w, w + .03, stone="soda red", stamp=f"left{i}", decal=striped)], turn=facing(-90))
    h.put([Board(box(-w, w, .0, .1), .02, .6, stone="black", stamp="kick"), Board(box(-w, w, .1, .85), .02, .64, stone="dark iron", stamp="belly"), Board(box(-w, w, .85, .93), .02, .8, stone="dark iron", stamp="lip"),
        Board(box(-w, w, .93, 1.9), .0, .06, stone="black", stamp="back"), Board(box(-w, w, 1.6, 1.9), .06, .58, stone="black", stamp="head"), Board(box(-w - .03, w + .03, 1.9, 1.94), 0, .62, stone="black", stamp="lid")])
    h.put([Board(box(-.17, .17, .25, .62), .64, .66, stone="steel", stamp="coindoor")] + [Board(box(x - .045, x + .045, .44, .55), .66, .675, stone="black", stamp="coinslot") for x in (-.08, .08)]
        + [Board(box(x - .006, x + .006, .47, .52), .675, .682, stone="gold", stamp="slotlight") for x in (-.08, .08)] + [Board(box(-.07, .07, .3, .38), .66, .67, stone="black", stamp="coinreturn")])
    tilt = lambda degrees: np.array([[1, 0, 0], [0, np.cos(np.radians(degrees)), -np.sin(np.radians(degrees))], [0, np.sin(np.radians(degrees)), np.cos(np.radians(degrees))]])
    dot = lambda x, y, r, stone: [Loft([(0, x, y, r * 1.35), (.008, x, y, r * 1.35)], -.1, "black"), Loft([(.008, x, y, r), (.02, x, y, r * .9)], .1, stone)]
    deck = [Board(box(-w, w, -.18, .18), -.03, 0, stone="black", stamp="deck"), Loft([(0, -.2, 0, .045), (.01, -.2, 0, .04)], .1, "dark iron"), Loft([(.01, -.2, 0, .01), (.09, -.2, 0, .01)], .1, "steel"),
        Loft([(.08, -.2, 0, .012), (.09, -.2, 0, .024), (.108, -.2, 0, .03), (.126, -.2, 0, .024), (.136, -.2, 0, .01)], .1, "soda red")]
    for x, y, stone in ((.02, -.03, "gold"), (.12, .0, "soda red"), (.22, .0, "ice"), (.02, .07, "ice"), (.12, .1, "gold"), (.22, .1, "soda red")):
        deck += dot(x, y, .022, stone)
    h.put(deck, (0, .965, .655), tilt(10) @ LAID)
    h.put([Board(box(-w, w, 0, .62), -.04, -.012, stone="black", stamp="bezel")] + [Board(o, -.02, .0, stone="dark iron", stamp="bezelrim") for o in framed(-.33, .33, .1, .5, .03)], (0, 1.0, .55), tilt(-13))
    h.hull([(x, y, z) for x in (-.39, .39) for y in (0, 1.94) for z in (0, .8)])
    h.scene("arcade", [], LOBBY)

    sign = Image.new("RGB", (92, 34), "#B02A22")
    d = ImageDraw.Draw(sign)
    d.fontmode = "1"
    d.rectangle((1, 1, 90, 32), outline="#FFD959")
    d.text((46, 17), "ARCADE", "#FFD959", ImageFont.truetype(PROPS.parents[1] / "core/ui/theme/fonts/jersey_15.ttf", 30), "mm")
    sign.save(LOBBY / "arcade_sign.png")
    return h.parts


def tape_player():
    """A little black radio with a tape deck and a CD lid: 58 cm wide, standing on y = 0 with its front towards +z. Also writes
    tape_player.tscn, with its collision. What its display shows is in tape_deck.tscn."""
    h = House()
    dot = lambda x, y, r, back, front, stone, tone=0.0: Loft([(back, x, y, r), (front, x, y, r * .92)], tone, stone)
    h.put([Board(box(-.27, .27, .012, .262), -.1, .09, stone="black", stamp="radio", tone=.05), Board(box(-.29, .29, .03, .245), -.085, .075, stone="black", stamp="radioside")]
        + [Board(box(x - .03, x + .03, 0, .014), -.07, .06, stone="black", stamp="radiofoot") for x in (-.21, .21)])
    # The display's window across the top, with a steel rim.
    h.put([Board(box(-.25, .25, .182, .25), .09, .094, stone="black", stamp="window")] + [Board(o, .09, .1, stone="steel", stamp="windowrim") for o in framed(-.244, .244, .188, .244, .007)])
    for x in (-.182, .182):  # Speakers.
        h.put([dot(x, .097, .078, .088, .1, "dark iron", .05), dot(x, .097, .066, .096, .102, "black"), dot(x, .097, .046, .1, .105, "trash", .05), dot(x, .097, .02, .102, .112, "dark iron", .1)])
    # The tape deck's door, with a tape behind its window.
    h.put([Board(box(-.092, .092, .045, .165), .09, .102, stone="trash", stamp="door"), Board(box(-.072, .072, .07, .145), .1, .105, stone="black", stamp="doorwindow"), Board(box(-.058, .058, .08, .135), .104, .108, stone="bone", stamp="tape"),
        Board(box(-.03, .03, .096, .116), .107, .11, stone="black", stamp="tapewindow"), Board(box(-.05, .05, .122, .13), .107, .11, stone="soda red", stamp="tapestripe")] + [dot(x, .106, .012, .108, .113, "steel", .1) for x in (-.034, .034)])
    # Knobs under the door, and the row of keys along the top.
    h.put([dot(x, .028, .011, .088, .106, "steel", .05) for x in (-.06, 0, .06)])
    h.put([Board(box(-.13 + .044 * i, -.092 + .044 * i, .255, .276), .045, .085, stone="soda red" if i == 0 else "steel", stamp=f"radiokey{i == 0}") for i in range(6)])
    # The CD lid, and the handle folded up at the back with the aerial beside it.
    h.put([Loft([(.255, 0, .025, .098), (.27, 0, .025, .092)], .12, "trash"), Loft([(.268, 0, .025, .03), (.275, 0, .025, .026)], .1, "dark iron")], turn=LAID)
    h.put([Board(box(x - .014, x + .014, .225, .335), -.096, -.07, stone="trash", stamp="handlearm") for x in (-.235, .235)] + [Board(box(-.249, .249, .328, .356), -.1, -.066, stone="trash", stamp="handle")])
    lean = np.radians(-24)
    h.put([Board(box(-.005, .005, 0, .34), -.005, .005, stone="steel", stamp="aerial"), Board(box(-.009, .009, .335, .353), -.009, .009, stone="steel", stamp="aerialtip")], (.262, .25, -.05), np.array([[np.cos(lean), -np.sin(lean), 0], [np.sin(lean), np.cos(lean), 0], [0, 0, 1]]))
    h.hull([(x, y, z) for x in (-.29, .29) for y in (0, .3) for z in (-.1, .1)])
    h.scene("tape_player", [], LOBBY)
    return h.parts


# The shell, label and stripe of each band's cassette in its poster's colours, the ink, and the band's mark.
TAPES = {"VOID CASSEROLE": ("4b2a6e", "cfbea0", "f08a3c", "120c1c", ["....#....", ".#..#..#.", "..#####..", ".##...##.", "##..#..##", ".##...##.", "..#####..", ".#..#..#.", "....#...."]),
    "RAT TRIBUNAL": ("4a1a1c", "c4b8a2", "b9402c", "1b181a", ["##.....##", "###...###", ".#######.", ".#.###.#.", ".#######.", "..#####..", "...###...", "....#....", "........."]),
    "GOOSEFIST": ("2a241c", "f4ead0", "e8b436", "17120f", ["..###....", ".##.##...", "####.#...", "...##....", "...##..##", "..######.", "..#####..", "...###...", "...#.#..."]),
    "SIR MILDEW": ("24406a", "e6dcc0", "58b39a", "17243d", ["..#####..", ".#######.", ".#######.", ".#.....#.", ".###.###.", ".###.###.", ".###.###.", "..##.##..", "..##.##.."]),
    "WIZARD TAX": ("6a2a30", "e6dcc0", "c08060", "17110f", ["....##...", "...###...", "...####..", "..#####..", "..#####..", ".#######.", ".#######.", "#########", "........."])}


def tapes():
    """A cassette for each of the posters' bands, 25 cm wide so that they can be told apart, lying in front of the tape player: x and z
    are the lobby's, and the table is at y = 0. Also writes tapes.tscn, with the bands' names."""
    h, names = House(), ""
    for i, ((name, (shell, paper, spot, ink, mark)), (x, z, yaw)) in enumerate(zip(TAPES.items(), ((-2.84, 3.66, 88), (-2.82, 3.99, 74), (-2.85, 4.32, 97), (-3.12, 3.8, 66), (-3.13, 4.17, 101)))):
        w, t = 32, 20
        picture = Image.new("RGB", (w, t), "#" + shell)
        d = ImageDraw.Draw(picture)
        d.line((0, 0, w, 0), "#" + "".join("%02x" % min(255, int(c * 1.5)) for c in rgb(shell)))
        d.rectangle((2, 2, w - 3, 15), "#" + paper)
        d.rectangle((2, 6, w - 3, 15), "#" + spot)
        d.rectangle((14, 8, 27, 13), "#0b0b0d")
        for a in (16, 23):
            d.rectangle((a, 9, a + 2, 12), "#dfd1b7")
            d.point((a + 1, 10), "#0b0b0d"), d.point((a + 1, 11), "#0b0b0d")
        d.rectangle((9, 17, 22, 19), "#" + "".join("%02x" % int(c * .6) for c in rgb(shell)))
        for v, row in enumerate(mark):
            for u, dot in enumerate(row):
                if dot == "#":
                    d.point((3 + u, 6 + v), "#" + ink)
        picture, turn, at = np.array(picture), facing(yaw) @ LAID, np.array([x, 0, z])

        def show(image, where, turn=turn, at=at, picture=picture, shell=shell):
            local = (where - at) @ turn
            top = local[..., 2] > .0245
            image[:] = np.array(rgb(shell)) * .7
            image[top] = picture[np.clip(((.078 - local[..., 1]) * 128).astype(int), 0, t - 1), np.clip(((local[..., 0] + .125) * 128).astype(int), 0, w - 1)][top]
        h.put([Board(box(-.125, .125, -.078, .078), 0, .026, stone="black", stamp=name, decal=show)], at, turn)
        spot_ = at + turn @ np.array([0, .047, .0268])
        rows = ", ".join("%.5f" % v for v in (*turn.reshape(-1), *spot_))
        names += f'[node name="Name{i + 1}" type="Label3D" parent="."]\ntransform = Transform3D({rows})\npixel_size = 0.0011\nmodulate = Color(0.09, 0.07, 0.06, 1)\ntext = "{name}"\nfont = ExtResource("font")\nfont_size = 30\noutline_size = 0\n\n'
    h.scene("tapes", [], LOBBY)
    file = LOBBY / "tapes.tscn"
    text = file.read_text().replace('id="png"]\n', 'id="png"]\n[ext_resource type="FontFile" path="res://core/ui/theme/fonts/jersey_15.ttf" id="font"]\n', 1)
    file.write_text(text.rstrip() + "\n\n" + names.rstrip() + "\n", newline="\n")
    return h.parts


# --- Character screen ------------------------------------------------------------------
DRESSING = PROPS.parents[1] / "core/ui/dressing_room"
VAULT = PROPS.parents[1] / "core/ui/vault"


def cabin(east, west, north=2.2, south=-5.2):
    """An empty room of planks, open towards -Z, as its parts and ways to add to them and to make a board."""
    rng, parts, high = np.random.default_rng(41), [], 2.85
    put = lambda boards, at=HERE, turn=STANDING: parts.append((boards, [], turn, np.array(at, float)))
    wood = lambda outline, back, front, kind, tone=0.0, **more: Board(outline, back, front, tone, stamp=kind, **more)

    # Walls of upright planks, with a skirting, a rail and a plate, and a post in each corner.
    walls = ((facing(180), ((east + west) / 2, 0, north), east - west), (facing(-90), (east, 0, (north + south) / 2), north - south), (facing(90), (west, 0, (north + south) / 2), north - south))
    for turn, at, long in walls:
        x, i = -long / 2, 0
        while x < long / 2 - .01:
            wide = min(rng.choice([.2, .24, .28]), long / 2 - x)
            put([wood(box(x + .004, x + wide - .004, 0, high), -.06, rng.choice([0, .008, .014]), f"wallplank{i % 4}{wide:.2f}", (-.12, -.05, -.16, -.08)[i % 4], keep=(0, 3, 5))], at, turn)
            x, i = x + wide, i + 1
        put([wood(box(-long / 2, long / 2, a, b), 0, c, f"trim{a}", .02, keep=(0, 2, 4)) for a, b, c in ((0, .16, .045), (.98, 1.07, .05), (high - .16, high, .07))], at, turn)
    for x in (east, west):
        put([wood(box(-.09, .09, 0, high), -.09, .09, "cornerpost", -.02)], (x, 0, north))
    rows = np.linspace(west, east, 23)
    for i, (a, b) in enumerate(zip(rows, rows[1:])):  # Floorboards run towards the camera.
        cut = south + 2 + 1.7 * (i * 5 % 3)
        put([wood(box(a + .003, b - .003, p, q), -.05, -.004 * ((i + j) % 3), f"floor{(i * 2 + j) % 4}", .05 * ((i + 2 * j) % 3) - .06, keep=(0,)) for j, (p, q) in enumerate(((-north, -cut), (-cut, -south)))], turn=LAID)
    put([wood(box(west, east, south, north), 0, .03, "roofing", -.2, keep=(0,))], (0, high + .03, 0), LAID.T)
    for z in (-3.4, -1.6, .2, 1.7):
        put([wood(box(west, east, high - .18, high + .02), -.08, .08, "beam", 0)], (0, 0, z))
    return parts, put, wood


def dressing_room():
    """The little wooden room behind the character screen. The character stands at the origin facing -Z, where it is open for the camera."""
    east, north = 1.95, 2.2
    parts, put, wood = cabin(east, -4.4)
    back, side = facing(180), facing(-90)
    wall = lambda x, y, z=0: (x, y, north - .02 - z)
    # A tall mirror on its stand.
    put([wood(o, 0, .05, "mirrorframe", .08) for o in framed(-.3, .3, .3, 1.78, .06)] + [Board(box(-.3, .3, .3, 1.78), 0, .025, .05, stone="steel", keep=(0,))]
        + [wood(box(x - .04, x + .04, 0, 1.9), -.05, .03, "mirrorpost") for x in (-.42, .42)] + [wood(box(x - .05, x + .05, 0, .06), -.2, .22, "mirrorfoot") for x in (-.42, .42)], wall(-.55, 0, .35), back @ facing(-14))
    # Pegs with things to wear, over a trunk with more of them.
    put([wood(box(-.62, .62, 1.86, 1.98), 0, .04, "pegrail", .06)] + [wood(box(x - .015, x + .015, 1.88, 1.91), .03, .14, "peg", .1) for x in (-.48, -.16, .16, .48)], wall(1.28, 0), back)
    for x, stone, long, wide in ((-.46, "green", .95, .17), (-.13, "padding", .7, .15), (.2, "royal", 1.05, .17)):
        put([Board([(x - wide, 1.88 - long), (x + wide, 1.88 - long), (x + .05, 1.89), (x - .05, 1.89)], .05, .12, stone=stone), Board([(x - wide * .55, 1.9 - long), (x + wide * .3, 1.9 - long), (x + .03, 1.86), (x - .03, 1.86)], .1, .15, .12, stone=stone)], wall(1.28, 0), back)
    put([Board(box(.4, .56, 1.5, 1.88), .06, .1, stone="barn"), Board(box(.43, .53, 1.46, 1.52), .05, .12, stone="gold")], wall(1.28, 0), back)
    put([wood(box(-.45, .45, .03, .4), -.27, .27, "trunk", -.03), wood(box(-.47, .47, .38, .46), -.29, .29, "trunklid", .05)] + [Board(box(x - .035, x + .035, .02, .47), -.3, .3, stone="iron", stamp="band") for x in (-.32, .32)] + [Board(box(-.05, .05, .27, .38), .28, .31, stone="gold")], (1.3, 0, 1.72), facing(172))
    put([Board(box(-.17, .17, .46 + a, .51 + a), -.13, .13, stone=stone) for a, stone in ((0, "rope"), (.05, "shutter"), (.1, "barn"))], (1.45, 0, 1.75), facing(160))
    # A shelf on the side wall, with candles, a book and a potted plant, and boots below.
    at = (east - .02, 0, .5)
    put([wood(box(-.7, .7, 1.42, 1.47), 0, .24, "shelf", .05)] + [wood([(x - .02, 1.22), (x + .02, 1.22), (x + .02, 1.42), (x - .02, 1.42)], 0, .18, "bracket") for x in (-.55, .55)], at, side)
    for x, tall in ((-.5, .2), (-.38, .13), (.55, .17)):
        put([Board(box(x - .028, x + .028, 1.47, 1.47 + tall), .09, .146, .1, stone="bone", stamp=f"candle{tall}"), Board(box(x - .05, x + .05, 1.47, 1.482), .068, .168, stone="bone", stamp="wax"), Board([(x - .014, 1.48 + tall), (x + .014, 1.48 + tall), (x + .003, 1.56 + tall), (x - .003, 1.56 + tall)], .105, .131, .2, stone="glow", stamp="flame")], at, side)
    put([Board(box(x, x + .05, 1.47, 1.47 + t), .04, .2, stone=stone) for x, t, stone in ((-.16, .27, "royal"), (-.105, .24, "barn"), (-.05, .28, "gold"), (.005, .23, "blade"))] + [Board([(.2, 1.47), (.34, 1.47), (.37, 1.61), (.17, 1.61)], .05, .19, stone="clay")]
        + [Board([(.265 + a, 1.6), (.285 + a, 1.6), (.29 + b, 1.86 - abs(b) * .6), (.26 + b, 1.8 - abs(b) * .6)], .1 + c, .115 + c, .1, stone="blade") for a, b, c in ((0, 0, 0), (.01, .13, .02), (-.01, -.14, -.01), (.0, .06, -.04), (0, -.06, .05))], at, side)
    for x in (.3, .46):
        put([Board(box(x - .055, x + .055, 0, .3), .08, .2, stone="barn", stamp="shaft"), Board(box(x - .06, x + .06, 0, .1), .2, .36, stone="barn", stamp="toe")], at, side)
    cage, flame = lantern(0, 2.32, 0)
    put(cage + flame, wall(1.0, 0), back)
    put([Board(box(-1.0, .95, -.85, .95), 0, .012, keep=(0,), stone="padding"), Board(box(-.86, .81, -.71, .81), 0, .017, .1, keep=(0,), stone="rope"), Board(box(-.8, .75, -.65, .75), 0, .021, -.05, keep=(0,), stone="padding")], turn=LAID)
    return parts


def vault():
    """The wooden room behind the loot chests: a store for treasure, with the middle left free for the chest that is opened."""
    side_, north, rng = 3.4, 2.2, np.random.default_rng(43)
    parts, put, wood = cabin(side_, -side_)
    back = facing(180)
    tube = lambda rings, stone, tone=0.0: Loft([(z, 0, 0, r) for z, r in rings], tone, stone)

    def crate(x, y, z, size, yaw):
        a = size / 2
        put([wood(box(-a + .03, a - .03, .02, size - .02), -a + .03, a - .03, f"cratebody{size}", -.14)], (x, y, z), facing(yaw))
        for turn in range(4):
            c = size - .2
            put([wood(box(-a, a, v, v + .1), a - .05, a + .005, f"craterail{size}", .05) for v in (0, size - .1)] + [wood(box(b, b + .09, .1, size - .1), a - .05, a, f"cratepost{size}") for b in (-a, a - .09)]
                + [wood([(-c / 2, .1), (-c / 2 + .12, .1), (c / 2, size - .1), (c / 2 - .12, size - .1)], a - .05, a - .008, f"cratebrace{size}", .08)], (x, y, z), facing(yaw + 90 * turn))

    def cask(x, y, z):
        put([tube([(0, .27), (.18, .32), (.4, .34), (.62, .32), (.8, .27)], None, -.04), *(tube([(a, b), (a + .055, b + .005)], "dark iron") for a, b in ((.03, .29), (.24, .337), (.5, .342), (.72, .297)))], (x, y, z), LAID)

    def coins(x, z, count, spread):
        put([tube([(0, spread * .75), (.05, spread * .5), (.1, spread * .2)], "gold")], (x, 0, z), LAID)
        for i in range(count):
            a, r = rng.uniform(0, 6.3), spread * rng.uniform(.3, 1.4)
            put([Board(box(-.035, .035, 0, .014), -.035, .035, .1 * (i % 3), stone="gold", stamp=f"coin{i % 3}")], (x + r * np.cos(a), max(0, .1 - r * .13 / spread), z + r * np.sin(a)), facing(rng.uniform(0, 90)))

    # Shelves on both sides, with loot on them.
    for s in (-1, 1):
        for y in (1.2, 1.78):
            put([wood(box(-.62, .62, y - .05, y), 0, .3, "shelf", .05)] + [wood([(x - .02, y - .22), (x + .02, y - .22), (x + .02, y - .05), (x - .02, y - .05)], 0, .22, "bracket") for x in (-.5, .5)], (2.62 * s, 0, north - .02), back)
        things = ["idol", "books", "goblet", "bars", "flask", "goblet"] if s > 0 else ["bars", "flask", "goblet", "books", "idol", "flask"]
        for i, thing in enumerate(things):
            x, y, z = 2.62 * s + (-.38, 0, .38)[i % 3], (1.78, 1.2)[i // 3], north - .17
            if thing == "idol":
                put([Board(box(-.1, .1, 0, .06), -.08, .08, stone="gold"), Board(box(-.07, .07, .06, .24), -.05, .05, .1, stone="gold"), Board(box(-.09, .09, .24, .38), -.07, .07, stone="gold")] + [Board(box(a - .018, a + .018, .29, .33), .06, .075, stone="black", stamp="idoleye") for a in (-.04, .04)], (x, y, z), back)
            elif thing == "books":
                put([Board(box(a, a + .055, 0, t), -.09, .08, stone=stone) for a, t, stone in ((-.13, .27, "royal"), (-.07, .23, "barn"), (-.01, .29, "shutter"), (.05, .24, "blade"))], (x, y, z), back)
            elif thing == "goblet":
                put([tube([(0, .055), (.015, .05), (.03, .015), (.1, .015), (.13, .055), (.23, .07)], "gold" if i % 2 else "steel", .05)], (x, y, z), LAID)
            elif thing == "bars":
                put([Board([(a - .075, b), (a + .075, b), (a + .055, b + .06), (a - .055, b + .06)], -.1, .1, .05 * (j % 2), stone="gold", stamp=f"ingot{j % 2}") for j, (a, b) in enumerate(((-.08, 0), (.08, 0), (0, .06)))], (x, y, z), back)
            else:
                put([tube([(0, .05), (.03, .08), (.09, .088), (.14, .055), (.17, .027), (.23, .025)], "balloon" if i % 2 else "potion", .05), tube([(.22, .019), (.265, .023)], "rope")], (x, y, z), LAID)
    # Shields and swords between them.
    for x, stone, y in ((-1.35, "royal", 1.7), (1.35, "green", 1.7), (0, "red", 1.95)):
        r = .36 if x else .42
        for lean in (-1, 1):
            a = np.radians(38 * lean)
            put([Board(box(-.028, .028, -.62, .3), .0, .015, .1, stone="steel", stamp="blade_"), Board(box(-.12, .12, .3, .34), -.0, .035, stone="gold", stamp="guard"), Board(box(-.018, .018, .34, .5), .0, .03, stone="barn", stamp="hilt")], (x, y, north - .03), back @ np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]))
        put([tube([(.03, r), (.06, r)], "dark iron", .1), tube([(.05, r * .88), (.085, r * .8)], "gold" if not x else "steel"), tube([(.08, r * .74), (.1, r * .66)], {"royal": "royal", "green": "blade", "red": "soda red"}[stone]), tube([(.09, r * .26), (.15, r * .12)], "gold")], (x, y, north - .02), back)
    # Crates, casks, sacks and spilled gold down the sides.
    crate(2.75, 0, 1.55, .8, 8), crate(2.9, .8, 1.6, .55, -14), crate(-2.85, 0, 1.6, .72, -10), cask(-2.05, 0, 1.75), cask(2.0, 0, 1.75), cask(-2.75, 0, .75), crate(2.85, 0, .55, .58, 24)
    for x, z, size in ((-2.2, .95, 1), (2.25, .95, .9), (-2.8, .72, .7)):
        put([Loft([(a * size, 0, 0, b * size) for a, b in ((0, .2), (.1, .26), (.27, .24), (.38, .11), (.42, .07), (.5, .13))], 0, "rope")], (x, .8 if size == .7 else 0, z), facing(20) @ LAID)
    coins(-1.75, .75, 22, .32), coins(1.7, .6, 26, .36), coins(2.3, .1, 12, .22), coins(-2.4, .1, 14, .24)
    for x in (-1.95, 1.95):
        cage, flame = lantern(0, 2.3, 0)
        put(cage + flame, (x, 0, north - .02), back)
    put([Board(box(-1.25, 1.25, -.95, 1.0), 0, .012, keep=(0,), stone="blade", stamp="rug"), Board(box(-1.12, 1.12, -.82, .87), 0, .017, .1, keep=(0,), stone="gold"), Board(box(-1.07, 1.07, -.77, .82), 0, .021, -.05, keep=(0,), stone="blade")], turn=LAID)
    return parts


def split_chest(name):
    """A loot chest in two, for opening: what stands still, and its lid with the hinge at the origin. Its lock faces +Z."""
    import build_props
    parts, body, lid = getattr(build_props, f"{name}_item")()[0], [], []
    for i, (boards, nails, turn, at) in enumerate(parts):
        middle = np.mean([turn @ v + at for b in boards for face, _ in b.faces for v in face], 0)
        if 5 <= i < 11 or i > 11 and middle[1] > .34 and middle[2] < .26:
            lid.append((boards, nails, turn, np.array(at, float) - HINGE))
        else:
            body.append((boards, nails, turn, at))
    return body, lid


HINGE = np.array([0, .324, -.235])
CHESTS = ["common_loot_chest", "loot_chest", "rare_loot_chest"]
DUNGEON = PROPS.parent / "maps/dungeon"
DUNGEON_MODELS = {"dungeon_hall": 4096, "dungeon_glow": 512, "portcullis": 1024}


def dungeon_hall():
    """Fortified stone gatehouse -> narrow entry chokepoint (8x8 m, 16 m) -> wide, tall grand hall
    (16x12 m, 64 m) with an 8 m deep pit across the middle and a 1-tile (4x4 m) east side tunnel ->
    narrow final chokepoint (8x8 m, 12 m) -> gold-filled Finish treasure vault (16x12 m, 12 m).
    Every wall bay stays <= 12 m wide and <= 11.5 m tall so rock UVs never wrap out of bounds."""
    h = House()
    flames = []
    lights = []
    rng = np.random.default_rng(799)

    def put_lantern(wx, wy, wz, turn):
        """Mounts a wall lantern flush at world (wx, wy, wz), protruding along turn * +Z."""
        cage, flame = lantern(0, 0, 0)
        h.put(cage, (wx, wy, wz), turn)
        flames.append((flame, [], turn, np.array([wx, wy, wz], float)))

    def wall12(start, end, holes=(), seed=700):
        """A 12 m tall stone wall stacked as two 6 m courses so rock UVs stay inside [0, 11.5]."""
        h.wall(start, end, 0.0, 6.0, holes, seed=seed, solid=False, thick=.25)
        h.wall(start, end, 6.0, 6.0, (), seed=seed + 100, solid=False, thick=.25)

    def arch_transition(z, face_sign):
        """Wall at z between a 16x12 m hall and an 8x8 m chokepoint (with an 8x8 m opening)."""
        wz = z + .25 * face_sign
        if face_sign > 0:
            wall12((-8.25, wz), (-4.0, wz), seed=715)
            wall12((4.0, wz), (8.25, wz), seed=716)
            h.wall((-4.25, wz), (4.25, wz), 8.0, 4.0, seed=717, solid=False, thick=.25)
        else:
            wall12((8.25, wz), (4.0, wz), seed=718)
            wall12((-4.0, wz), (-8.25, wz), seed=719)
            h.wall((4.25, wz), (-4.25, wz), 8.0, 4.0, seed=720, solid=False, thick=.25)
        # Dressed stone trim framing the 8 m x 8 m chokepoint opening.
        for sx in (-1, 1):
            x0, x1 = (-4.28, -3.96) if sx < 0 else (3.96, 4.28)
            h.put([Board(box(x0, x1, 0.0, 8.0), z - .32, z + .32, .08, stamp="chokejamb", stone="block")])
        h.put([Board(box(-4.35, 4.35, 7.95, 8.38), z - .34, z + .34, .1, stamp="chokelintel", stone="block")])

    # --- Exact grid-aligned BoxShape3D collision (all aligned to 4 m tiles) ---
    # Floors (top flush at y = 0; open 8 m pit at z = -28..-20 across the grand hall).
    h.slab(-4.6, 4.6, -1.0, 0.0, 8.0, 24.6)         # First chokepoint floor (z = 8..24)
    h.slab(-8.6, 8.6, -1.0, 0.0, -20.0, 8.0)        # Grand hall south floor before pit (z = -20..8)
    h.slab(-8.6, 8.6, -1.0, 0.0, -56.0, -28.0)      # Grand hall north floor past pit (z = -56..-28)
    h.slab(-4.6, 4.6, -1.0, 0.0, -68.0, -56.0)      # Last chokepoint floor (z = -68..-56)
    h.slab(-8.6, 8.6, -1.0, 0.0, -80.6, -68.0)      # Finish treasure vault floor (z = -80..-68)
    h.slab(8.0, 16.6, -1.0, 0.0, -40.6, -7.4)       # Side tunnel floor (z = -40..-8)
    # Pit shaft walls plunging down to y = -14 (below kill_height = -10).
    h.slab(-8.8, -8.0, -14.0, 0.0, -28.6, -19.4)    # Pit west wall
    h.slab(8.0, 8.8, -14.0, 0.0, -28.6, -19.4)      # Pit east wall
    h.slab(-8.6, 8.6, -14.0, 0.0, -20.0, -19.2)     # Pit south wall
    h.slab(-8.6, 8.6, -14.0, 0.0, -28.8, -28.0)     # Pit north wall
    # First chokepoint solid rock flanks & ceiling (z = 8..24, inner room x = -4..4, y = 0..8).
    h.slab(-8.8, -4.0, 0.0, 12.8, 8.0, 24.6)
    h.slab(4.0, 16.8, 0.0, 12.8, 8.0, 24.6)
    h.slab(-4.0, 4.0, 8.0, 12.8, 8.0, 24.6)
    # Grand hall walls & ceiling (z = -56..8, inner room x = -8..8, y = 0..12).
    h.slab(-8.8, -8.0, 0.0, 12.0, -56.0, 8.0)       # West hall wall
    h.slab(-8.8, 8.8, 12.0, 13.0, -56.0, 8.0)       # Grand hall ceiling
    # East hall wall & solid rock around the 1-tile side tunnel (doors at z = -12..-8 and z = -40..-36).
    h.slab(8.0, 16.8, 0.0, 12.8, -8.0, 8.0)         # Rock south of side tunnel
    h.slab(8.0, 12.0, 0.0, 12.8, -36.0, -12.0)      # Central rock pillar between hall and side tunnel
    h.slab(8.0, 16.8, 0.0, 12.8, -56.0, -40.0)      # Rock north of side tunnel
    h.slab(8.0, 16.8, 4.0, 12.8, -40.0, -8.0)       # Solid rock above 4 m tall side tunnel
    h.slab(16.0, 16.8, 0.0, 4.0, -40.0, -8.0)       # Side tunnel outer east wall
    # Last chokepoint solid rock flanks & ceiling (z = -68..-56, inner room x = -4..4, y = 0..8).
    h.slab(-8.8, -4.0, 0.0, 12.8, -68.0, -56.0)
    h.slab(4.0, 16.8, 0.0, 12.8, -68.0, -56.0)
    h.slab(-4.0, 4.0, 8.0, 12.8, -68.0, -56.0)
    # Finish treasure vault walls, ceiling, and back wall (z = -80..-68, inner room x = -8..8, y = 0..12).
    h.slab(-8.8, -8.0, 0.0, 12.0, -80.6, -68.0)
    h.slab(8.0, 16.8, 0.0, 12.8, -80.6, -68.0)
    h.slab(-8.8, 8.8, 12.0, 13.0, -80.6, -68.0)
    h.slab(-8.8, 8.8, 0.0, 12.0, -80.8, -80.0)      # Back finish wall
    # Gatehouse facade at z = +24 with 4 m wide x 4 m tall arched entrance (x = -2..2, y = 0..4).
    h.slab(-5.6, -2.0, 0.0, 10.2, 23.8, 25.2)
    h.slab(2.0, 5.6, 0.0, 10.2, 23.8, 25.2)
    h.slab(-2.0, 2.0, 4.0, 9.2, 23.8, 25.2)
    h.slab(-12.2, -5.6, 0.0, 5.2, 23.8, 25.0)
    h.slab(5.6, 12.2, 0.0, 5.2, 23.8, 25.0)

    flags = Masonry(np.random.default_rng(701), (-.3, 8.5), (-.3, 8.5), (.48, .78), (.55, 1.15))

    def floor_bay(x0, x1, z0, z1, y0=-.2, y1=0.0, keep=(0,), swatch_name="dflags"):
        h.put([Board(box(x0, x1, -z1, -z0), y0, y1, keep=keep, stone=flags, swatch=(swatch_name, 8.2, 8.2, -x0 + .1, z1 + .1))], turn=LAID)

    # --- 1. First Chokepoint (x = -4..4, y = 0..8, z = 8..24) ---
    for z0 in (8, 16):
        z1 = z0 + 8
        floor_bay(-4.05, 4.05, z0, z1)
        floor_bay(-4.05, 4.05, z0, z1, 8.0, 8.4, (1,), "dceil")
        h.wall((-4.25, z0), (-4.25, z1), 0, 8.0, seed=710 + z0, solid=False, thick=.25)
        h.wall((4.25, z1), (4.25, z0), 0, 8.0, seed=712 + z0, solid=False, thick=.25)
    # Stone threshold apron leading out of the portcullis into the clearing.
    h.put([Board(box(-3.2, 3.2, -26.8, -24.0), -.15, 0.02, keep=(0, 2, 3, 4, 5), stone=flags, swatch=("dflags", 8.2, 8.2, 3.3, 26.9))], turn=LAID)
    # Rib arch mid-throat (z = 16) and transition wall into grand hall (z = 8).
    for sx in (-1, 1):
        x0, x1 = (-4.0, -3.76) if sx < 0 else (3.76, 4.0)
        h.put([Board(box(x0, x1, 0.0, 6.6), 15.7, 16.3, .05, stamp="tpil", stone="stack")])
    h.put([Board(box(-4.0, 4.0, 7.62, 8.0), 15.72, 16.28, -.06, stamp="trib", stone="stack")])
    arch_transition(8.0, 1)

    # --- 2. Wide & Tall Grand Hall (x = -8..8, y = 0..12, z = -56..8) ---
    for z0, z1 in ((-56, -48), (-48, -40), (-40, -32), (-32, -28), (-20, -16), (-16, -8), (-8, 0), (0, 8)):
        for x0 in (-8, 0):
            floor_bay(x0 - .04, x0 + 8.04, z0, z1)
    for z0 in range(-56, 8, 8):
        for x0 in (-8, 0):
            floor_bay(x0 - .04, x0 + 8.04, z0, z0 + 8, 12.0, 12.5, (1,), "dceil")
    # Deep pit across the middle (x = -8..8, z = -28..-20, y = -14..0).
    for z_edge in (-20.0, -28.0):
        z_a, z_b = (z_edge, z_edge + .42) if z_edge == -20.0 else (z_edge - .42, z_edge)
        h.put([Board(box(-8.0, 8.0, -z_b, -z_a), -.25, 0.03, .08, stamp="pitrim", stone="block")], turn=LAID)
    for y0 in (-14.0, -7.0):
        h.wall((-8.25, -28), (-8.25, -20), y0, 7.0, seed=721 + int(y0), solid=False, thick=.25)
        h.wall((8.25, -20), (8.25, -28), y0, 7.0, seed=725 + int(y0), solid=False, thick=.25)
        h.wall((-8.25, -19.75), (0.0, -19.75), y0, 7.0, seed=730 + int(y0), solid=False, thick=.25)
        h.wall((0.0, -19.75), (8.25, -19.75), y0, 7.0, seed=731 + int(y0), solid=False, thick=.25)
        h.wall((8.25, -28.25), (0.0, -28.25), y0, 7.0, seed=735 + int(y0), solid=False, thick=.25)
        h.wall((0.0, -28.25), (-8.25, -28.25), y0, 7.0, seed=736 + int(y0), solid=False, thick=.25)
    h.put([Board(box(-8.2, 8.2, 20.0, 28.0), -14.1, -13.9, keep=(0,), stone="black", stamp="pitabyss")], turn=LAID)
    # West grand hall wall (eight 8 m bays, stacked 6 + 6 m).
    for i, z0 in enumerate(range(-56, 8, 8)):
        wall12((-8.25, z0), (-8.25, z0 + 8), seed=740 + i)
    # East grand hall wall (centered 4 m x 4 m doorways at z = -12..-8 and z = -40..-36).
    wall12((8.25, 8), (8.25, -4), seed=760)
    wall12((8.25, -4), (8.25, -16), [(6.0, 4.0, 0.0, 4.0, "door")], seed=761)
    wall12((8.25, -16), (8.25, -24), seed=762)
    wall12((8.25, -24), (8.25, -32), seed=763)
    wall12((8.25, -32), (8.25, -44), [(6.0, 4.0, 0.0, 4.0, "door")], seed=764)
    wall12((8.25, -44), (8.25, -56), seed=765)
    # Vaulted pilasters & overhead rib arches every 8 m along the grand hall.
    for z in range(-48, 8, 8):
        for sx in (-1, 1):
            x0, x1 = (-8.0, -7.74) if sx < 0 else (7.74, 8.0)
            h.put([Board(box(x0, x1, 0.0, 9.8), z - .34, z + .34, .05, stamp="dpilaster", stone="stack"),
                   Board(box(x0 - .05 if sx > 0 else x0, x1 + .05 if sx < 0 else x1, 9.75, 10.05), z - .4, z + .4, .1, stamp="dcap", stone="block")])
        h.put([Board(box(-8.0, 8.0, 11.55, 12.0), z - .32, z + .32, -.06, stamp="drib", stone="stack"),
               Board([(-8.0, 9.9), (-7.74, 9.9), (-5.8, 11.6), (-8.0, 11.6)], z - .28, z + .28, .04, stamp="dhaunch_l", stone="block"),
               Board([(7.74, 9.9), (8.0, 9.9), (8.0, 11.6), (5.8, 11.6)], z - .28, z + .28, .04, stamp="dhaunch_r", stone="block")])

    # --- 3. One-Tile-Wide East Side Tunnel (x = 8..16, y = 0..4, z = -40..-8) ---
    floor_bay(8.0, 12.04, -12, -8)
    floor_bay(8.0, 12.04, -12, -8, 4.0, 4.4, (1,), "dceil")
    floor_bay(8.0, 12.04, -40, -36)
    floor_bay(8.0, 12.04, -40, -36, 4.0, 4.4, (1,), "dceil")
    for z0 in range(-40, -8, 8):
        z1 = z0 + 8
        floor_bay(11.96, 16.05, z0, z1)
        floor_bay(11.96, 16.05, z0, z1, 4.0, 4.4, (1,), "dceil")
        h.wall((16.25, z1), (16.25, z0), 0, 4.0, seed=790 + z0, solid=False, thick=.25)
    for z0 in range(-36, -12, 8):
        h.wall((11.75, z0), (11.75, z0 + 8), 0, 4.0, seed=800 + z0, solid=False, thick=.25)
    h.wall((8.0, -7.75), (16.25, -7.75), 0, 4.0, seed=805, solid=False, thick=.25)
    h.wall((12.0, -12.25), (8.0, -12.25), 0, 4.0, seed=806, solid=False, thick=.25)
    h.wall((8.0, -35.75), (12.0, -35.75), 0, 4.0, seed=807, solid=False, thick=.25)
    h.wall((16.25, -40.25), (8.0, -40.25), 0, 4.0, seed=808, solid=False, thick=.25)
    for z in (-36, -28, -20, -12):
        h.put([Board(box(12.0, 16.0, 3.74, 4.0), z - .18, z + .18, -.05, stamp="srib", stone="stack")])

    # --- 4. Last Chokepoint (x = -4..4, y = 0..8, z = -68..-56) ---
    arch_transition(-56.0, -1)
    for z0, z1 in ((-68, -62), (-62, -56)):
        floor_bay(-4.05, 4.05, z0, z1)
        floor_bay(-4.05, 4.05, z0, z1, 8.0, 8.4, (1,), "dceil")
        h.wall((-4.25, z0), (-4.25, z1), 0, 8.0, seed=810 + z0, solid=False, thick=.25)
        h.wall((4.25, z1), (4.25, z0), 0, 8.0, seed=812 + z0, solid=False, thick=.25)
    for sx in (-1, 1):
        x0, x1 = (-4.0, -3.76) if sx < 0 else (3.76, 4.0)
        h.put([Board(box(x0, x1, 0.0, 6.6), -62.3, -61.7, .05, stamp="tpil", stone="stack")])
    h.put([Board(box(-4.0, 4.0, 7.62, 8.0), -62.28, -61.72, -.06, stamp="trib", stone="stack")])
    arch_transition(-68.0, 1)

    # --- 5. Finish Treasure Vault (x = -8..8, y = 0..12, z = -80..-68) ---
    for z0, z1 in ((-80, -74), (-74, -68)):
        for x0 in (-8, 0):
            floor_bay(x0 - .04, x0 + 8.04, z0, z1)
            floor_bay(x0 - .04, x0 + 8.04, z0, z1, 12.0, 12.5, (1,), "dceil")
    wall12((-8.25, -80), (-8.25, -68), seed=820)
    wall12((8.25, -68), (8.25, -80), seed=821)
    wall12((8.25, -80.25), (0.0, -80.25), seed=822)
    wall12((0.0, -80.25), (-8.25, -80.25), seed=823)
    # Royal red banners on the back vault wall.
    for x in (-4.8, -2.4, 2.4, 4.8):
        h.put([Board(box(x - .54, x + .54, 4.6, 8.8), -79.96, -79.9, stone="red", stamp="dbanner"),
               Board(box(x - .64, x + .64, 8.8, 8.96), -79.96, -79.8, stamp="dbannerpole")])
    # Sculpted low-poly gold coin mounds, scattered coins, gold bars, and tied bags of gold.
    gold_mounds = [
        (-6.2, -78.3, 1.85, 1.25), (-4.4, -78.8, 1.35, 0.82), (-6.7, -75.7, 1.55, 0.95), (-6.4, -73.0, 1.25, 0.68),
        (6.2, -78.3, 1.85, 1.25),  (4.4, -78.8, 1.35, 0.82),  (6.7, -75.7, 1.55, 0.95),  (6.4, -73.0, 1.25, 0.68),
        (-3.2, -79.1, 0.95, 0.45), (3.2, -79.1, 0.95, 0.45),
    ]
    for mx, mz, rad, tall in gold_mounds:
        rings = [(0.0, 0.0, 0.0, rad), (tall * .38, .08 * rad, -.05 * rad, rad * .76),
                 (tall * .74, -.05 * rad, .06 * rad, rad * .44), (tall, 0.0, 0.0, rad * .14)]
        h.put([Loft(rings, .06, "gold")], (mx, 0.0, mz), facing(rng.uniform(0, 360)) @ LAID)
        for _ in range(5):
            a = rng.uniform(0, 2 * np.pi)
            d = rng.uniform(rad * .55, rad * 1.18)
            cx, cz = np.clip(mx + np.cos(a) * d, -7.75, 7.75), np.clip(mz + np.sin(a) * d, -79.75, -70.5)
            cr, ch = rng.uniform(.1, .18), rng.uniform(.04, .11)
            h.put([Loft([(0.0, 0.0, 0.0, cr), (ch, 0.0, 0.0, cr * .95)], .1, "gold")], (cx, 0.0, cz), LAID)
    for bx, bz, ang in ((-5.1, -76.6, 22), (5.2, -76.5, -18), (-5.3, -74.0, -30), (5.0, -74.2, 34)):
        bars = [Board([(a - .16, b), (a + .16, b), (a + .12, b + .12), (a - .12, b + .12)], -.22, .22, .06 * (j % 2), stone="gold", stamp=f"dingot{j % 2}")
                for j, (a, b) in enumerate(((-.18, 0.0), (.18, 0.0), (0.0, .12)))]
        h.put(bars, (bx, 0.0, bz), facing(ang))
    gold_bags = [
        (-4.9, 0.0, -77.4, 1.35, 18),  (-5.6, 0.55, -77.8, 1.1, -25), (-5.5, 0.0, -75.0, 1.25, 42), (-4.7, 0.0, -73.2, 1.05, -15),
        (4.9, 0.0, -77.4, 1.35, -22),  (5.6, 0.55, -77.8, 1.1, 28),   (5.5, 0.0, -75.0, 1.25, -38), (4.7, 0.0, -73.2, 1.05, 15),
        (-3.9, 0.0, -78.1, 1.15, 10),  (3.9, 0.0, -78.1, 1.15, -12),
    ]
    for sx, sy, sz, size, ang in gold_bags:
        bag = [
            Loft([(a * size, 0, 0, b * size) for a, b in ((0, .24), (.12, .32), (.3, .29), (.42, .13), (.47, .085), (.57, .16))], 0.0, "rope"),
            Loft([(.43 * size, 0, 0, .105 * size), (.475 * size, 0, 0, .105 * size)], -.15, "mud"),
            Loft([(.52 * size, 0, 0, .12 * size), (.58 * size, 0, 0, .11 * size)], .12, "gold"),
        ]
        h.put(bag, (sx, sy, sz), facing(ang) @ LAID)

    # --- Wall lanterns bolted flush to every wall section + warm OmniLight3Ds ---
    # First chokepoint (x = +-4, z = 12, 20) and last chokepoint (x = +-4, z = -62).
    for z in (20.0, 12.0, -62.0):
        put_lantern(-3.96, 3.6, z, facing(90))
        put_lantern(3.96, 3.6, z, facing(-90))
        lights.append((0.0, 5.2, z, 2.8, 16.0))
    # Grand hall (x = +-8) and Finish treasure vault (x = +-8, z = -74).
    for z in (2.0, -14.0, -34.0, -48.0, -74.0):
        put_lantern(-7.96, 4.4, z, facing(90))
        put_lantern(7.96, 4.4, z, facing(-90))
        lights.append((0.0, 7.6, z, 4.2 if z == -74.0 else 3.6, 22.0))
    # Side tunnel outer east wall (x = +16).
    for z in (-10.0, -24.0, -38.0):
        put_lantern(15.96, 2.65, z, facing(-90))
        lights.append((14.0, 2.9, z, 2.0, 13.0))

    # --- Monumental stone gatehouse facade at z = +24 facing +Z into the forest clearing ---
    h.wall((-5.4, 24.5), (5.4, 24.5), 0, 8.8, [(5.4, 4.0, 0.0, 4.0, "door")], seed=770, solid=False, thick=.65)
    h.put([Board(box(-2.3, 2.3, 4.0, 4.35), 24.0, 25.25, .08, stamp="darchcap", stone="block")])
    for sx in (-1, 1):
        cx = sx * 3.9
        # Shift X by -cx + 3.0 + sx so BOTH towers land strictly inside [0, 12] of the "rock" swatch (no black UV wrap!).
        h.put([Board(box(cx - 1.7, cx + 1.7, 0.0, 9.6), 23.75, 25.35, stamp=f"dgatetower{sx}", stone=ROCK, swatch=("rock", 12, 11.5, -cx + 3.0 + sx, 0.0)),
               Board(box(cx - 1.85, cx + 1.85, 8.9, 9.2), 23.65, 25.5, .08, stamp="dstring", stone="stack"),
               Board(box(cx - 1.8, cx + 1.8, 9.55, 9.85), 23.7, 25.45, .1, stamp="dcoping", stone="block")])
        for mx in (-1.15, 0.0, 1.15):
            h.put([Board(box(cx + mx - .38, cx + mx + .38, 9.85, 10.6), 24.85, 25.35, .06, stamp="dmerlon", stone="stack")])
    h.put([Board(box(-2.2, 2.2, 8.45, 8.75), 23.75, 25.35, .08, stamp="dmidcoping", stone="stack")]
        + [Board(box(mx - .4, mx + .4, 8.75, 9.45), 24.8, 25.28, .06, stamp="dmidmerlon", stone="stack") for mx in (-1.3, 0.0, 1.3)])
    for x in (-2.9, 2.9):
        put_lantern(x, 3.1, 25.36, STANDING)
    lights.append((0.0, 4.2, 26.8, 2.2, 12.0))
    for sx in (-1, 1):
        a, b = (-12.0, -5.4) if sx < 0 else (5.4, 12.0)
        h.wall((a, 24.4), (b, 24.4), 0, 4.6, seed=780 + sx, solid=False, thick=.55)
        h.put([Board(box(a, b, 4.55, 4.82), 23.75, 25.1, .08, stamp="dcurtcap", stone="stack")]
            + [Board(box(x - .42, x + .42, 4.82, 5.55), 24.5, 25.0, .06, stamp="dcurtmerlon", stone="stack") for x in np.linspace(a + .7, b - .7, 4)])

    h.scene("dungeon_hall", lights, DUNGEON)
    dungeon_hall.flames = flames
    return h.parts


def dungeon_glow():
    """The glowing flames of the dungeon lanterns."""
    if not hasattr(dungeon_hall, "flames"):
        dungeon_hall()
    return dungeon_hall.flames


def portcullis():
    """A heavy forged iron portcullis grate, 4 m wide and 4.15 m tall, with spiked bottom tips."""
    boards = [
        Board(box(-2.06, 2.06, 3.92, 4.18), -.09, .09, .06, stamp="ptop", stone="dark iron"),
        Board(box(-2.06, -1.9, .18, 4.0), -.08, .08, .04, stamp="pframe", stone="dark iron"),
        Board(box(1.9, 2.06, .18, 4.0), -.08, .08, .04, stamp="pframe", stone="dark iron"),
    ]
    xs = np.linspace(-1.62, 1.62, 7)
    ys = [0.42, 1.25, 2.1, 2.95, 3.72]
    for x in xs:
        boards.append(Board(box(x - .055, x + .055, .28, 3.98), -.055, .055, .04, stamp="pbar", stone="dark iron"))
        # Forged iron spike tip at the bottom of every vertical bar.
        boards.append(Board([(x - .06, .28), (x + .06, .28), (x + .008, .0), (x - .008, .0)], -.05, .05, .02, stamp="pspike", stone="iron"))
    for y in ys:
        boards.append(Board(box(-1.98, 1.98, y - .055, y + .055), -.075, .075, .04, stamp="pcross", stone="dark iron"))
        for x in xs:
            boards.append(Board(box(x - .075, x + .075, y - .075, y + .075), -.095, .095, .08, stamp="privet", stone="iron"))
    return [(boards, [], STANDING, HERE)]


SKY = PROPS.parent / "maps/sky_switchback"
SKY_MODELS = {"parapet": 1024}


def parapet():
    """One 4 m side of the battlements on the runners' tower, over a Stone Wall. Keep it in step with parapets.tscn."""
    boards = [Board(box(-2, 2, 0, .9), -.2, .2, keep=(0, 1), stone=masonry(91, 2, .9)),
        Board(box(-2, 2, .86, 1.0), -.26, .26, .1, keep=(0, 1, 2, 4), stone="stack")]
    for x in (-.68, .68):
        boards.append(Board(box(x - .4, x + .4, .98, 1.7), -.2, .2, stamp="skymerlon", stone="stack"))
        boards.append(Board(box(x - .46, x + .46, 1.68, 1.82), -.26, .26, .12, stamp="skycap", stone="block"))
    for x in (-2, 2):
        boards.append(Board(box(x - .3, x + .3, 0, 1.95), -.3, .3, stamp="skypost", stone="stack"))
        boards.append(Board(box(x - .37, x + .37, 1.93, 2.09), -.37, .37, .12, stamp="skypostcap", stone="block"))
    return [(boards, [], STANDING, HERE)]


COURT = PROPS.parent / "maps/dungeon_court"
COURT_MODELS = {"court_hall": 4096, "court_glow": 512}


def court_hall():
    """Enclosed castle dungeon basketball court: 5 tiles (20 m) wide x 10 tiles (40 m) long x 4 tiles (16 m) tall.
    Stone walls with iron-grate windows 2 tiles (8 m) up, painted chalk court lines, and two 6 m high hoops."""
    h = House()
    flames = []
    lights = []
    half_x, half_z, high = 10.0, 20.0, 16.0

    def put_lantern(wx, wy, wz, turn):
        cage, flame = lantern(0, 0, 0)
        h.put(cage, (wx, wy, wz), turn)
        flames.append((flame, [], turn, np.array([wx, wy, wz], float)))

    def court_ring(cx, cz, r_in, r_out, segs=32, y=0.018, a_start=0.0, a_end=2 * np.pi):
        """A flat chalk-painted ring or arc on the court floor (y = 0), counter-clockwise so +Y faces up."""
        boards = []
        for i in range(segs):
            a0 = a_start + (a_end - a_start) * i / segs
            a1 = a_start + (a_end - a_start) * (i + 1) / segs
            pts = [
                (cx + r_in * np.cos(a0), -(cz + r_in * np.sin(a0))),
                (cx + r_in * np.cos(a1), -(cz + r_in * np.sin(a1))),
                (cx + r_out * np.cos(a1), -(cz + r_out * np.sin(a1))),
                (cx + r_out * np.cos(a0), -(cz + r_out * np.sin(a0))),
            ]
            boards.append(Board(pts, y - .008, y, keep=(0,), stone="enamel", stamp="courtline"))
        h.put(boards, HERE, LAID)

    # --- Exact collision for floor, 4 walls, and ceiling ---
    h.slab(-half_x - .8, half_x + .8, -1.0, 0.0, -half_z - .8, half_z + .8)
    h.slab(-half_x - .8, -half_x, 0.0, high + .8, -half_z - .8, half_z + .8)
    h.slab(half_x, half_x + .8, 0.0, high + .8, -half_z - .8, half_z + .8)
    h.slab(-half_x - .8, half_x + .8, 0.0, high + .8, -half_z - .8, -half_z)
    h.slab(-half_x - .8, half_x + .8, 0.0, high + .8, half_z, half_z + .8)
    h.slab(-half_x - .8, half_x + .8, high, high + 1.0, -half_z - .8, half_z + .8)

    # --- Flagstone floor & ceiling (tiled in 10x10 m squares so UVs stay crisp) ---
    flags = Masonry(np.random.default_rng(811), (-.2, 10.4), (-.2, 10.4), (.5, .85), (.55, 1.1))
    for ix, x0 in enumerate((-10.0, 0.0)):
        for iz, z0 in enumerate((-20.0, -10.0, 0.0, 10.0)):
            h.put([Board(box(x0, x0 + 10.0, -(z0 + 10.0), -z0), -.1, 0.0, keep=(0,), stone=flags,
                swatch=("courtflags", 10.2, 10.2, -x0, z0 + 10.0))], HERE, LAID)
            h.put([Board(box(x0, x0 + 10.0, -(z0 + 10.0), -z0), high, high + .35, keep=(1,), stone=flags,
                swatch=("courtflags", 10.2, 10.2, -x0, z0 + 10.0))], HERE, LAID)

    # --- Ceiling timber rafters across the 20 m span (split into 10 m halves for atlas packing) ---
    for z in (-15.0, -10.0, -5.0, 0.0, 5.0, 10.0, 15.0):
        for x0 in (-10.0, 0.0):
            h.put([Board(box(x0, x0 + 10.0, high - .55, high + .05), z - .24, z + .24, -.12, stamp="crafter")])

    # --- Painted basketball court lines on the ground ---
    # Halfway line across z = 0, center circle, rings around each hoop, and 3-tile (12 m) 2-point arcs.
    for x0, x1 in ((-9.6, 0.0), (0.0, 9.6)):
        h.put([Board(box(x0, x1, -.13, .13), .010, .018, keep=(0,), stone="enamel", stamp="courtline")], HERE, LAID)
    court_ring(0.0, 0.0, 3.07, 3.33, segs=36)
    two_pt_span = np.arcsin(9.6 / 12.0)  # Meets the sidelines cleanly at x = +-9.6 m.
    for hz in (-17.0, 17.0):
        court_ring(0.0, hz, 2.57, 2.83, segs=32)
        mid_ang = np.pi / 2 if hz < 0 else -np.pi / 2
        court_ring(0.0, hz, 11.87, 12.13, segs=32, a_start=mid_ang - two_pt_span, a_end=mid_ang + two_pt_span)

    # --- Stone dungeon walls: lower course (0..8 m) + upper course (8..16 m) with grate windows 2 tiles up ---
    side_windows = [(2.5, 1.6, 0.2, 3.2, "window"), (7.5, 1.6, 0.2, 3.2, "window")]
    end_windows = [(3.0, 1.6, 0.2, 3.2, "window"), (7.0, 1.6, 0.2, 3.2, "window")]

    # West wall (x = -10.25) and East wall (x = +10.25), four 10 m bays each.
    for i, z0 in enumerate((-20.0, -10.0, 0.0, 10.0)):
        z1 = z0 + 10.0
        h.wall((-half_x - .25, z0), (-half_x - .25, z1), 0.0, 8.0, (), seed=820 + i, solid=False, thick=.25)
        h.wall((-half_x - .25, z0), (-half_x - .25, z1), 8.0, 8.0, side_windows, seed=830 + i, solid=False, thick=.25)
        h.wall((half_x + .25, z1), (half_x + .25, z0), 0.0, 8.0, (), seed=840 + i, solid=False, thick=.25)
        h.wall((half_x + .25, z1), (half_x + .25, z0), 8.0, 8.0, side_windows, seed=850 + i, solid=False, thick=.25)

    # North wall (z = -20.25, Red side) and South wall (z = +20.25, Blue side), two 10 m bays each.
    for i, x0 in enumerate((-10.0, 0.0)):
        x1 = x0 + 10.0
        h.wall((x1, -half_z - .25), (x0, -half_z - .25), 0.0, 8.0, (), seed=860 + i, solid=False, thick=.25)
        h.wall((x1, -half_z - .25), (x0, -half_z - .25), 8.0, 8.0, end_windows, seed=870 + i, solid=False, thick=.25)
        h.wall((x0, half_z + .25), (x1, half_z + .25), 0.0, 8.0, (), seed=880 + i, solid=False, thick=.25)
        h.wall((x0, half_z + .25), (x1, half_z + .25), 8.0, 8.0, end_windows, seed=890 + i, solid=False, thick=.25)

    # Stone pilasters at bay joins + string course ledge at y = 8 m (2 tiles up), in 8-10 m chunks.
    for z in (-10.0, 0.0, 10.0):
        for y0 in (0.0, 8.0):
            h.put([Board(box(-half_x - .1, -half_x + .28, y0, y0 + 8.0), z - .32, z + .32, .06, stamp="cpilaster", stone="stack")])
            h.put([Board(box(half_x - .28, half_x + .1, y0, y0 + 8.0), z - .32, z + .32, .06, stamp="cpilaster", stone="stack")])
    for x in (-half_x + .2, half_x - .2):
        for z0 in (-20.0, -10.0, 0.0, 10.0):
            h.put([Board(box(x - .24, x + .24, 7.82, 8.12), z0, z0 + 10.0, .08, stamp="cstring", stone="block")])
    for z in (-half_z + .2, half_z - .2):
        for x0 in (-10.0, 0.0):
            h.put([Board(box(x0, x0 + 10.0, 7.82, 8.12), z - .24, z + .24, .08, stamp="cstring", stone="block")])

    # --- Basketball Hoops at y = 6.0 m (rim center at z = +-17.0, backboard at z = +-18.15) ---
    PLAIN.setdefault("team_blue", ["0d1a33", "142a4f", "1d3d70", "275291", "346ab0", "4a84cc", "68a0e0", "8ebef0"])
    for sign, team_stone in ((-1, "red"), (1, "team_blue")):
        # sign = -1 is North/Red end (faces +Z); sign = +1 is South/Blue end (faces -Z).
        rim_z = sign * 17.0
        board_z = sign * 18.15
        wall_z = sign * half_z
        z0, z1 = sorted((board_z, wall_z))
        # Iron mounting arms and diagonal braces into the stone end wall.
        for bx in (-1.15, 1.15):
            for by in (5.9, 7.4):
                h.put([Board(box(bx - .08, bx + .08, by - .08, by + .08), z0, z1, .04, stamp="hstrut", stone="dark iron")])
            # Diagonal lower brace.
            pts = [(z0, 5.9), (z1, 4.7), (z1, 4.92), (z0, 6.12)] if sign > 0 else [(z0, 4.7), (z1, 5.9), (z1, 6.12), (z0, 4.92)]
            h.put([Board(pts, bx - .06, bx + .06, .04, stamp="hbrace", stone="dark iron")], HERE, facing(90))
        # Wooden backboard (3.2 m wide x 2.2 m tall, y = 5.6..7.8) with iron rim and team-colored target box.
        h.put([Board(box(-1.6, 1.6, 5.6, 7.8), board_z - .08, board_z + .08, .05, stamp="hboard")])
        h.slab(-1.6, 1.6, 5.6, 7.8, board_z - .1, board_z + .1)
        # Iron border frame around backboard.
        for bx in (-1.62, 1.54):
            h.put([Board(box(bx, bx + .08, 5.56, 7.84), board_z - .11, board_z + .11, .04, stamp="hframe", stone="dark iron")])
        for by in (5.56, 7.76):
            h.put([Board(box(-1.62, 1.62, by, by + .08), board_z - .11, board_z + .11, .04, stamp="hframe", stone="dark iron")])
        # Team-colored inner target square on the front face of the backboard.
        face_z = board_z - sign * .09
        fz0, fz1 = sorted((face_z, face_z - sign * .03))
        h.put([
            Board(box(-.62, .62, 6.02, 6.12), fz0, fz1, .0, stamp=f"htarget_{team_stone}", stone=team_stone),
            Board(box(-.62, .62, 6.98, 7.08), fz0, fz1, .0, stamp=f"htarget_{team_stone}", stone=team_stone),
            Board(box(-.62, -.52, 6.12, 6.98), fz0, fz1, .0, stamp=f"htarget_{team_stone}", stone=team_stone),
            Board(box(.52, .62, 6.12, 6.98), fz0, fz1, .0, stamp=f"htarget_{team_stone}", stone=team_stone),
        ])
        # Rim mounting bracket connecting backboard to rim.
        mz0, mz1 = sorted((board_z - sign * .08, rim_z + sign * .88))
        h.put([Board(box(-.18, .18, 5.93, 6.07), mz0, mz1, .04, stamp="hmount", stone="ember")], solid=True)
        # Octagonal basketball rim at y = 6.0 m (inner radius 0.85 m, outer radius 0.97 m) with solid collision.
        rim_segs = 8
        r_in, r_out = 0.85, 0.97
        for i in range(rim_segs):
            a0, a1 = 2 * np.pi * i / rim_segs + np.pi / rim_segs, 2 * np.pi * (i + 1) / rim_segs + np.pi / rim_segs
            pts = [
                (r_in * np.cos(a0), -(rim_z + r_in * np.sin(a0))),
                (r_in * np.cos(a1), -(rim_z + r_in * np.sin(a1))),
                (r_out * np.cos(a1), -(rim_z + r_out * np.sin(a1))),
                (r_out * np.cos(a0), -(rim_z + r_out * np.sin(a0))),
            ]
            h.put([Board(pts, 5.94, 6.06, .0, stamp="hrim", stone="ember")], HERE, LAID, solid=True)
        # Hanging rope net below the rim (visual only, non-colliding so pigs drop cleanly through).
        r_bot = 0.60
        for i in range(rim_segs):
            a0 = 2 * np.pi * i / rim_segs + np.pi / rim_segs
            a1 = 2 * np.pi * (i + 1) / rim_segs + np.pi / rim_segs
            x0, z_0 = r_in * np.cos(a0), rim_z + r_in * np.sin(a0)
            x1, z_1 = r_bot * np.cos(a0), rim_z + r_bot * np.sin(a0)
            xm, zm = (x0 + x1) / 2, (z_0 + z_1) / 2
            ang = np.degrees(np.arctan2(x0, z_0 - rim_z))
            h.put([Board([(-.03, 0), (.03, 0), (.03, .95), (-.03, .95)], -.03, .03, .0, stamp="hnet", stone="rope")],
                (xm, 5.02, zm), facing(ang))
            # Lower net ring segment.
            bx0, bz0 = r_bot * np.cos(a0), rim_z + r_bot * np.sin(a0)
            bx1, bz1 = r_bot * np.cos(a1), rim_z + r_bot * np.sin(a1)
            mx, mz = (bx0 + bx1) / 2, (bz0 + bz1) / 2
            seg_len = np.hypot(bx1 - bx0, bz1 - bz0)
            seg_ang = np.degrees(np.arctan2(bz0 - bz1, bx1 - bx0))
            h.put([Board(box(-seg_len / 2, seg_len / 2, 5.02, 5.08), -.025, .025, .0, stamp="hnet", stone="rope")],
                (mx, 0.0, mz), facing(seg_ang))
        # Team banners hanging on the end wall flanking the hoop, with pig face emblems.
        bz = wall_z - sign * .14
        bz0, bz1 = sorted((bz, bz - sign * .06))
        front_z = bz - sign * .06
        hz0, hz1 = sorted((front_z, front_z - sign * .025))
        sz0, sz1 = sorted((front_z - sign * .025, front_z - sign * .045))
        ez0, ez1 = sorted((front_z - sign * .025, front_z - sign * .040))
        nz0, nz1 = sorted((front_z - sign * .045, front_z - sign * .058))
        for bx in (-4.8, 4.8):
            h.put([
                Board(box(bx - .75, bx + .75, 2.8, 6.8), bz0, bz1, .0, stamp=f"cbanner_{team_stone}", stone=team_stone),
                Board(box(bx - .9, bx + .9, 6.8, 6.96), bz0 - .04, bz1 + .04, .04, stamp="cbannerpole", stone="dark iron"),
                # Pig head and ears
                Board(box(bx - .44, bx + .44, 4.55, 5.38), hz0, hz1, .0, stamp="bpighead", stone="pig"),
                Board(box(bx - .54, bx - .26, 5.22, 5.56), hz0, hz1, -.14, stamp="bpigear", stone="pig"),
                Board(box(bx + .26, bx + .54, 5.22, 5.56), hz0, hz1, -.14, stamp="bpigear", stone="pig"),
                # Snout
                Board(box(bx - .24, bx + .24, 4.68, 5.00), sz0, sz1, .16, stamp="bpigsnout", stone="pig"),
                # Eyes
                Board(box(bx - .28, bx - .15, 5.08, 5.22), ez0, ez1, .0, stamp="bpigeye", stone="black"),
                Board(box(bx + .15, bx + .28, 5.08, 5.22), ez0, ez1, .0, stamp="bpigeye", stone="black"),
                # Nostrils
                Board(box(bx - .12, bx - .04, 4.76, 4.92), nz0, nz1, .0, stamp="bpignostril", stone="black"),
                Board(box(bx + .04, bx + .12, 4.76, 4.92), nz0, nz1, .0, stamp="bpignostril", stone="black"),
            ])

    # --- Big double-tier medieval iron chandelier hanging over center court (y = 11.2..15.8 m) ---
    # Central iron chain/rod from the center rafter down to the lower hub.
    h.put([
        Board(box(-.12, .12, 10.9, 15.8), -.12, .12, .0, stamp="chandrod", stone="dark iron"),
        Board(box(-.35, .35, 11.0, 11.45), -.35, .35, .04, stamp="chandhub", stone="dark iron"),
        Board(box(-.26, .26, 12.55, 12.9), -.26, .26, .04, stamp="chandhub2", stone="dark iron"),
        Board(box(-.24, .24, 14.1, 14.45), -.24, .24, .04, stamp="chandcollar", stone="dark iron"),
    ])
    for tier_y, r_in, r_out, segs, spokes, n_candles in ((11.2, 3.0, 3.24, 16, 8, 12), (12.7, 1.55, 1.75, 12, 6, 6)):
        # Iron wheel ring
        for i in range(segs):
            a0, a1 = 2 * np.pi * i / segs, 2 * np.pi * (i + 1) / segs
            pts = [
                (r_in * np.cos(a0), -(r_in * np.sin(a0))),
                (r_in * np.cos(a1), -(r_in * np.sin(a1))),
                (r_out * np.cos(a1), -(r_out * np.sin(a1))),
                (r_out * np.cos(a0), -(r_out * np.sin(a0))),
            ]
            h.put([Board(pts, tier_y - .12, tier_y + .14, .0, stamp="chandring", stone="dark iron")], HERE, LAID)
        # Iron spokes from hub to ring
        for i in range(spokes):
            ang = 360.0 * i / spokes
            h.put([Board(box(0.0, r_in, tier_y - .06, tier_y + .06), -.05, .05, .0, stamp="chandspoke", stone="dark iron")], HERE, facing(ang))
        # Diagonal suspension chains from ring inward and up to the central collar (y = 14.25)
        for i in range(4):
            ang = 90.0 * i + 45.0
            rad = np.radians(ang)
            r_mid = (r_in + r_out) / 2
            dx, dy = r_mid, 14.25 - (tier_y + .14)
            length = np.hypot(dx, dy)
            tilt = -np.arctan2(dy, dx)
            rot = facing(ang) @ np.array([[np.cos(tilt), -np.sin(tilt), 0], [np.sin(tilt), np.cos(tilt), 0], [0, 0, 1]])
            h.put([Board(box(-length, 0.0, -.045, .045), -.045, .045, .0, stamp="chandchain", stone="iron")],
                (r_mid * np.cos(rad), tier_y + .14, -r_mid * np.sin(rad)), rot)
        # Candle cups, wax candles, and glowing flames around the ring
        r_c = (r_in + r_out) / 2
        for i in range(n_candles):
            a = 2 * np.pi * i / n_candles
            cx, cz = r_c * np.cos(a), r_c * np.sin(a)
            h.put([
                Board(box(-.13, .13, tier_y + .14, tier_y + .20), -.13, .13, .0, stamp="chandcup", stone="dark iron"),
                Board(box(-.065, .065, tier_y + .20, tier_y + .54), -.065, .065, .0, stamp="chandwax", stone="enamel"),
            ], (cx, 0.0, cz))
            flame = [Board([(-.045, 0), (.045, 0), (.012, .18), (-.012, .18)], -.045, .045, .15, stamp="cflame", stone="ember")]
            flames.append((flame, [], STANDING, np.array([cx, tier_y + .54, cz], float)))

    # --- Band posters from the lobby scattered and clustered around the dungeon walls ---
    court_posters = [
        # West wall (x = -half_x)
        ("GOOSEFIST", -half_x + .03, 2.55, -13.3, 90, 4.5),
        ("SIR MILDEW", -half_x + .03, 3.35, -12.0, 90, -5.0),
        ("WIZARD TAX", -half_x + .03, 1.95, -11.7, 90, 2.2),
        ("VOID CASSEROLE", -half_x + .03, 2.85, -7.2, 90, -3.5),
        ("RAT TRIBUNAL", -half_x + .03, 3.25, -3.4, 90, -4.2),
        ("GOOSEFIST", -half_x + .03, 2.30, -2.1, 90, 5.5),
        ("SIR MILDEW", -half_x + .03, 3.75, -1.9, 90, -1.8),
        ("WIZARD TAX", -half_x + .03, 2.40, 2.3, 90, 3.8),
        ("VOID CASSEROLE", -half_x + .03, 3.55, 3.4, 90, -4.8),
        ("RAT TRIBUNAL", -half_x + .03, 2.75, 7.6, 90, 2.6),
        ("GOOSEFIST", -half_x + .03, 2.15, 8.8, 90, -6.0),
        ("SIR MILDEW", -half_x + .03, 3.00, 12.6, 90, 3.2),
        # East wall (x = +half_x)
        ("VOID CASSEROLE", half_x - .03, 2.95, -13.0, -90, -4.0),
        ("WIZARD TAX", half_x - .03, 2.25, -11.8, -90, 5.2),
        ("SIR MILDEW", half_x - .03, 3.30, -8.3, -90, -2.4),
        ("RAT TRIBUNAL", half_x - .03, 2.15, -7.1, -90, 4.8),
        ("GOOSEFIST", half_x - .03, 3.65, -6.8, -90, -5.5),
        ("WIZARD TAX", half_x - .03, 2.65, -2.3, -90, 2.8),
        ("VOID CASSEROLE", half_x - .03, 3.15, 1.7, -90, -3.6),
        ("GOOSEFIST", half_x - .03, 2.10, 2.9, -90, 4.4),
        ("SIR MILDEW", half_x - .03, 3.60, 3.2, -90, -2.2),
        ("RAT TRIBUNAL", half_x - .03, 2.90, 7.9, -90, -4.5),
        ("WIZARD TAX", half_x - .03, 2.40, 11.9, -90, 3.6),
        ("VOID CASSEROLE", half_x - .03, 3.45, 13.1, -90, -5.2),
        # End wall outer corners (below the lanterns, outside the banners)
        ("RAT TRIBUNAL", -7.7, 2.25, -half_z + .03, 0, -4.0),
        ("GOOSEFIST", 7.8, 2.40, -half_z + .03, 0, 3.5),
        ("SIR MILDEW", -7.8, 2.35, half_z - .03, 180, 4.2),
        ("WIZARD TAX", 7.7, 2.20, half_z - .03, 180, -3.8),
    ]
    for idx, (name, px, py, pz, yaw, lean) in enumerate(court_posters):
        a, picture = np.radians(lean), poster(name)
        turn = facing(yaw) @ np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        at = np.array([px, py, pz], float)

        def show(image, where, turn=turn, at=at, picture=picture):
            local = (where - at) @ turn
            image[:] = picture[np.clip(((.6875 - local[..., 1]) * 128).astype(int), 0, 175), np.clip(((local[..., 0] + .5) * 128).astype(int), 0, 127)]
        h.put(
            [Board(box(-.5, .5, -.6875, .6875), 0, .015, keep=(0,), stone="bone", stamp=f"cposter_{name}_{idx}", decal=show)]
            + [Board(box(b - .035, b + .035, c - .035, c + .035), 0, .02, keep=(0,), stone="enamel", stamp="tape", tone=.1) for b in (-.47, .47) for c in (-.66, .66)],
            at, turn,
        )

    # --- Wall lanterns and warm OmniLight3Ds ---
    for z in (-15.0, -5.0, 5.0, 15.0):
        put_lantern(-half_x + .04, 4.2, z, facing(90))
        put_lantern(half_x - .04, 4.2, z, facing(-90))
        lights.append((-6.0, 6.5, z, 3.2, 20.0))
        lights.append((6.0, 6.5, z, 3.2, 20.0))
    for x in (-7.5, 7.5):
        put_lantern(x, 4.2, -half_z + .04, STANDING)
        put_lantern(x, 4.2, half_z - .04, facing(180))
    lights.append((0.0, 9.0, -15.5, 3.6, 22.0))
    lights.append((0.0, 9.0, 15.5, 3.6, 22.0))
    lights.append((0.0, 10.6, 0.0, 5.0, 30.0))

    h.scene("court_hall", lights, COURT)
    court_hall.flames = flames
    return h.parts


def court_glow():
    """The glowing flames of the dungeon court lanterns."""
    if not hasattr(court_hall, "flames"):
        court_hall()
    return court_hall.flames


FROST = PROPS.parent / "maps/frostfall_surf"
FROST_TEXTURES = ["snow", "ice", "glacier", "rock"]
SNOW = ["5f7284", "76899a", "8c9fae", "a2b3bf", "b6c5ce", "c8d4da", "d8e1e5", "e6ecee"]
GLACIER = ["1c3344", "28475b", "365d73", "47738a", "5a899e", "709fb1", "8ab5c3", "a9cbd4"]


def frost(name):
    """The snow, ice and rock of Frostfall Surf: pictures 4 m wide that repeat, in a few flat tones."""
    n, rng = 4 * DENSITY, np.random.default_rng(zlib.crc32(name.encode()))
    X, Y = np.meshgrid(np.arange(n), np.arange(n))
    gap = lambda a, b: (a - b + n / 2) % n - n / 2  # The short way round, so that the edges meet.
    tone = np.full((n, n), {"snow": 5, "ice": 4, "glacier": 4, "rock": 4}[name])

    def patches(count, wide, tall, step, lean=0.0):
        """Flat chips of another tone, like those on the Ice Floor."""
        for _ in range(count):
            x, y, w, h = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(*wide), rng.uniform(*tall)
            dy = gap(Y, y)
            tone[abs(gap(X, x) - lean * dy) / w + abs(dy) / h < 1] += step

    def cracks(count, long, step, turn, wide=1):
        for _ in range(count):
            x, y, way = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0, 2 * np.pi)
            for _ in range(rng.integers(*long)):
                tone[int(y) % n:int(y) % n + wide, int(x) % n:int(x) % n + wide] = step
                way += rng.uniform(-turn, turn)
                x, y = x + np.cos(way), y + np.sin(way)

    if name == "snow":  # Wind-blown drifts, with a few crumbs on them.
        drift = 9 * np.sin(2 * np.pi * (2 * X / n + .16 * np.sin(4 * np.pi * Y / n))) + 5 * np.sin(2 * np.pi * (3 * X + Y) / n)
        wave = np.mod(np.floor(Y + drift), 64)
        tone[wave < 9] -= 1
        tone[(wave >= 9) & (wave < 13)] += 1
        patches(46, (8, 34), (3, 9), -1)
        patches(30, (6, 24), (3, 7), 1)
        patches(60, (1.5, 3), (1.5, 3), -2)
        ramp = SNOW
    elif name == "ice":
        patches(16, (24, 70), (12, 34), -1)
        patches(14, (10, 40), (6, 20), 1)
        cracks(26, (30, 110), 7, .35)
        ramp = PLAIN["ice"]
    elif name == "glacier":  # Old ice seen from the side: long upright flutes and level seams.
        patches(40, (6, 16), (60, 190), -1, .05)
        patches(34, (4, 11), (50, 170), 1, -.04)
        for y in (70, 215, 330, 460):
            line = np.floor(gap(Y, y + 6 * np.sin(2 * np.pi * X / n * 2 + y) + 3 * np.sin(2 * np.pi * X / n * 7)))
            tone[abs(line) < 2] = 1
            tone[(line >= 2) & (line < 5)] += 1
        cracks(12, (40, 120), 6, .3)
        ramp = GLACIER
    else:  # Bedrock, split into slanting slabs.
        patches(60, (10, 44), (12, 60), -1, .5)
        patches(48, (8, 32), (8, 40), 1, .5)
        cracks(18, (60, 200), 1, .25, 2)
        patches(50, (2, 7), (2, 5), -1)
        ramp = STONE
    image = np.array([rgb(c) for c in ramp], np.uint8)[np.clip(tone, 0, 7)]
    Image.fromarray(image).save(FROST / f"{name}.png")
    print(f"{name}: {n}x{n} texture")


DOWNTOWN = PROPS.parent / "maps/downtown_dash"
STREET_TEXTURES = ["asphalt", "pavement", "flats", "shops", "paint"]
PALE = ["2c2a2b", "4a4748", "6b6766", "8b8683", "a8a29d", "c2bcb5", "d9d4cc", "eeeae3"]  # For what the map tints.
TAR = ["191a1d", "212226", "292b2f", "313338", "3a3c42", "45474d", "53555b", "65676c"]


def street(name):
    """The road, sidewalks and house fronts of Downtown Dash: pictures 4 m wide that repeat, in a few flat tones."""
    n, rng = 4 * DENSITY, np.random.default_rng(zlib.crc32(name.encode()))
    X, Y = np.meshgrid(np.arange(n), np.arange(n))
    gap = lambda a, b: (a - b + n / 2) % n - n / 2
    tone, ramp = np.full((n, n), 5), np.array([rgb(c) for c in (TAR if name == "asphalt" else PALE)], np.uint8)
    colors = {}  # Tone -> a colour of its own.

    def chips(count, wide, tall, step, where=None):
        for _ in range(count):
            x, y, w, h = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(*wide), rng.uniform(*tall)
            on = abs(gap(X, x)) / w + abs(gap(Y, y)) / h < 1
            tone[on if where is None else on & where] += step

    def rect(x0, y0, x1, y1, value):  # In metres from the top left.
        tone[int(y0 * DENSITY):int(y1 * DENSITY), int(x0 * DENSITY):int(x1 * DENSITY)] = value

    def bricks():
        course = Y // 16
        joint = (Y % 16 < 2) | ((X + (course % 2) * 21) % 43 < 2)
        shade = rng.integers(0, 6, (n // 16 + 1, n // 43 + 3))[course, (X + (course % 2) * 21) // 43]
        tone[:] = np.where(joint, 3, np.where(shade == 0, 4, np.where(shade == 5, 6, 5)))

    if name == "asphalt":
        tone[:] = 3
        chips(34, (14, 60), (14, 60), -1)
        chips(300, (1.5, 3.5), (1.5, 3.5), 1)
        chips(160, (1.5, 3), (1.5, 3), -1)
        for _ in range(7):  # Cracks.
            x, y, way = *rng.uniform(0, n, 2), rng.uniform(0, 6.28)
            for _ in range(rng.integers(60, 200)):
                tone[int(y) % n, int(x) % n] = 0
                way += rng.uniform(-.4, .4)
                x, y = x + np.cos(way), y + np.sin(way)
    elif name == "pavement":
        slab = rng.integers(0, 4, (4, 4))[Y // DENSITY, X // DENSITY]
        tone[:] = np.where(slab == 0, 4, 5)
        chips(60, (5, 26), (3, 12), -1)
        chips(90, (1.5, 3), (1.5, 3), -1)
        tone[(X % DENSITY < 3) | (Y % DENSITY < 3)] = 2
        tone[((X % DENSITY >= 3) & (X % DENSITY < 5)) | ((Y % DENSITY >= 3) & (Y % DENSITY < 5))] = 6
    elif name == "flats":  # Two sash windows on each floor.
        bricks()
        chips(18, (16, 50), (8, 24), -1)
        rect(0, 3.8, 4, 4, 6)
        rect(0, 3.94, 4, 4, 3)
        for x in (.42, 2.42):
            rect(x - .12, .62, x + 1.28, .84, 7)
            rect(x - .16, 2.74, x + 1.32, 2.92, 7)
            rect(x - .16, 2.86, x + 1.32, 2.92, 3)
            rect(x, .84, x + 1.16, 2.74, 6)
            for y0, y1 in ((.92, 1.74), (1.84, 2.66)):
                rect(x + .08, y0, x + 1.08, y1, 8)
                pane = (X > (x + .08) * DENSITY) & (X < (x + 1.08) * DENSITY) & (Y > y0 * DENSITY) & (Y < y1 * DENSITY)
                tone[pane & ((X + Y) % 150 < 26)] = 9
            side = x + .08 if x < 1 else x + .74
            rect(side, .92, side + .34, 1.74, 10)  # A curtain.
        colors = {8: "26323f", 9: "3d5161", 10: "b9a98c"}
    elif name == "shops":  # A wide window and a door under a sign.
        bricks()
        rect(0, .3, 4, .95, 2)
        rect(0, .3, 4, .36, 6)
        rect(0, .89, 4, .95, 6)
        for i, x in enumerate(np.arange(.5, 3.4, .3)):  # Letters nobody can read.
            rect(x, .5, x + (.2 if i % 3 else .1), .76, 7)
        rect(.2, 1.15, 2.6, 3.4, 6)
        rect(.3, 1.25, 2.5, 3.3, 8)
        rect(1.36, 1.25, 1.44, 3.3, 6)
        rect(2.8, 1.15, 3.8, 4, 6)
        rect(2.92, 1.27, 3.68, 3.1, 8)
        rect(2.92, 3.1, 3.68, 4, 3)
        glass = tone == 8
        tone[glass & ((X + Y) % 170 < 34)] = 9
        for x in (.4, .75, 1.1, 1.6, 1.95, 2.2):
            rect(x, 2.75 - (x * 7 % 3) * .12, x + .24, 3.3, 10)
        rect(.2, 3.4, 2.6, 4, 3)
        colors = {8: "26323f", 9: "44596a", 10: "9a7a55"}
    else:  # Worn paint, on cars and everything else.
        tone[:] = 7
        chips(26, (10, 60), (3, 14), -1)
        chips(20, (2, 5), (2, 5), -2)
    image = ramp[np.clip(tone, 0, 7)]
    for value, color in colors.items():
        image[tone == value] = rgb(color)
    Image.fromarray(image).save(DOWNTOWN / f"{name}.png")
    print(f"{name}: {n}x{n} texture")


GORGE = PROPS.parent / "maps/powder_run"
GORGE_TEXTURES = ["timber", "masonry"]


def gorge(name):
    """The planks and old walls of Powder Run: pictures 4 m wide that repeat, in the tones of the other wood and stone."""
    n, rng = 4 * DENSITY, np.random.default_rng(zlib.crc32(name.encode()))
    X, Y = np.meshgrid(np.arange(n), np.arange(n))
    tone = np.full((n, n), 4)
    if name == "timber":  # Boards along Y.
        ramp = ["17110f", "271c19", "3a2a24", "4e3a30", "654c3c", "7d604a", "96775b", "b09371"]
        wide = n // 12
        board = np.minimum(X // wide, 11)
        tone = rng.integers(3, 6, 12)[board]
        for _ in range(420):  # Grain.
            x, y, long = rng.integers(0, n), rng.integers(0, n), rng.integers(20, 130)
            tone[(y + np.arange(long)) % n, x] += rng.choice([-1, -1, 1])
        for i in range(12):
            left, joint = i * wide, rng.integers(0, n)
            tone[:, left:left + 3] = 1
            tone[:, left + 3:left + 5] += 1
            for y, value in ((0, 1), (1, 1), (2, 1), (12, 0), (13, 0), (-10, 0), (-11, 0)):
                if value:
                    tone[(joint + y) % n, left:left + wide] = value
                else:
                    for nail in (9, wide - 9):
                        tone[(joint + y) % n, left + nail:left + nail + 2] = 1
    else:
        ramp = STONE
        y = 0
        while y < n:  # Courses of blocks, all but touching.
            tall = min(int(rng.integers(30, 46)), n - y)
            tall = n - y if n - y - tall < 24 else tall
            x = start = int(rng.integers(0, 40))
            while x < start + n:
                long = int(rng.integers(38, 84))
                long = start + n - x if start + n - x - long < 30 else long
                across = np.arange(x, x + long) % n
                block = np.full((tall, long), rng.integers(3, 6))
                for _ in range(3):
                    a, b = rng.integers(0, tall), rng.integers(0, long)
                    block[a:a + 5, b:b + 12] -= 1
                block[:, -5:-2] -= 1
                block[-5:-2] -= 1
                block[:2] += 1
                block[-3:], block[:, -3:] = 1, 1
                tone[y:y + tall, across] = block
                x += long
            y += tall
    image = np.array([rgb(c) for c in ramp], np.uint8)[np.clip(tone, 0, 7)]
    Image.fromarray(image).save(GORGE / f"{name}.png")
    print(f"{name}: {n}x{n} texture")


GULCH = PROPS.parent / "maps/dust_gulch"
GULCH_TEXTURES = ["boards", "sandstone", "signs"]
# Name -> metres long (the same as in town.gd), the old coat of paint or none, the letters, and whether its picture is at both ends.
SIGNS = {"Saloon": (4.6, "7a3327", "d9c08a", True), "Bank": (4.0, None, "2a2320", True), "Sheriff": (4.3, "39434a", "d2c6a2", False), "Hotel": (4.2, "8a6a32", "2b211b", True),
    "Smithy": (4.1, None, "231c19", False), "Undertaker": (5.3, "2c2a2c", "b9b3a4", False), "Barber": (4.4, "b9b09a", "7c3026", False), "General Store": (5.5, "44573f", "d8c795", False),
    "Gunsmith": (4.9, None, "2b1a17", False), "Stables": (4.2, "5b4230", "cdb686", False)}
OLD_BOARD = ["2b231d", "3c3129", "4d4035", "5f5042", "706050", "81705e", "94826e", "a89680"]


def sign_picture(name, size):
    """What a house is for, as a stencil."""
    k = size / 100
    image = Image.new("L", (size, size))
    d = ImageDraw.Draw(image)
    poly = lambda *at, fill=255: d.polygon([(x * k, y * k) for x, y in at], fill=fill)
    rect = lambda *b, fill=255: d.rectangle([v * k for v in b], fill=fill)
    oval = lambda *b, fill=255: d.ellipse([v * k for v in b], fill=fill)
    if name == "Saloon":  # A mug with froth.
        oval(58, 36, 92, 76), oval(67, 45, 83, 67, fill=0), rect(18, 30, 68, 92)
        for x in (12, 30, 48):
            oval(x, 12, x + 26, 38)
        for x in (30, 43, 56):
            rect(x, 46, x + 3, 82, fill=0)
    elif name == "Bank":  # A stack of coins.
        for i, x in enumerate((14, 20, 12, 18)):
            oval(x, 66 - i * 17, x + 66, 92 - i * 17), oval(x + 4, 64 - i * 17, x + 62, 84 - i * 17, fill=0), oval(x + 7, 66 - i * 17, x + 59, 81 - i * 17)
    elif name == "Sheriff":  # His star.
        at = [(50 + r * np.sin(a), 52 - r * np.cos(a)) for i in range(10) for r, a in [((44, 19)[i % 2], i * np.pi / 5)]]
        poly(*at)
        for x, y in at[::2]:
            oval(x - 7, y - 7, x + 7, y + 7)
        oval(39, 41, 61, 63, fill=0)
    elif name == "Hotel":  # A key.
        oval(6, 30, 46, 70), oval(17, 41, 35, 59, fill=0), rect(44, 45, 94, 55), rect(74, 55, 81, 72), rect(86, 55, 94, 68)
    elif name == "Smithy":  # An anvil.
        poly((4, 30), (26, 30), (26, 24), (94, 24), (94, 42), (66, 52), (64, 66), (80, 80), (80, 88), (22, 88), (22, 80), (38, 66), (36, 52), (18, 44))
    elif name == "Undertaker":  # A coffin with a cross.
        poly((36, 4), (64, 4), (80, 32), (64, 96), (36, 96), (20, 32)), rect(47, 18, 53, 66, fill=0), rect(36, 30, 64, 36, fill=0)
    elif name == "Barber":  # Scissors.
        poly((20, 6), (29, 6), (64, 62), (55, 68)), poly((80, 6), (71, 6), (36, 62), (45, 68))
        for x in (16, 54):
            oval(x, 60, x + 30, 92), oval(x + 8, 68, x + 22, 84, fill=0)
    elif name == "General Store":  # A tied sack.
        oval(12, 34, 88, 96), poly((36, 40), (64, 40), (74, 8), (58, 15), (50, 6), (42, 15), (26, 8)), rect(33, 30, 67, 35, fill=0)
    elif name == "Gunsmith":  # A revolver.
        poly((4, 26), (92, 26), (92, 38), (58, 40), (56, 50), (36, 52), (28, 86), (6, 82), (14, 48), (4, 38)), oval(36, 44, 54, 62), oval(40, 48, 50, 58, fill=0), rect(40, 30, 52, 32, fill=0), rect(40, 35, 52, 37, fill=0)
    else:  # A horseshoe.
        oval(12, 6, 88, 92), oval(29, 23, 71, 78, fill=0), poly((36, 60), (64, 60), (72, 100), (28, 100), fill=0)
        for x, y in ((17, 44), (22, 27), (78, 27), (73, 44), (21, 62), (74, 62)):
            rect(x, y, x + 5, y + 6, fill=0)
    return np.array(image) > 127


def signs():
    """The signs of Dust Gulch's houses: lettered by hand on three boards each, long ago. town.gd shows each as one piece. Two columns of five, each in the middle of its cell."""
    wide, tall = int(5.5 * DENSITY), 144
    sheet = np.zeros((tall * 5, wide * 2, 3), np.uint8)
    for i, (name, (long, coat, ink, both)) in enumerate(SIGNS.items()):
        rng = np.random.default_rng(zlib.crc32(name.encode()))
        n = int(long * DENSITY)
        X, Y = np.meshgrid(np.arange(n), np.arange(tall))
        plank = np.minimum(Y // 48, 2)

        def blotches(across, down):  # Smooth noise, longer along the grain.
            rough = rng.random((tall // down + 3, n // across + 3))
            return np.array(Image.fromarray((rough * 255).astype(np.uint8)).resize(((n // across + 3) * across, (tall // down + 3) * down), Image.BICUBIC))[:tall, :n] / 255

        tone = rng.integers(3, 6, 3)[plank]
        for _ in range(int(n * .9)):  # Grain.
            x, y, l = rng.integers(0, n), rng.integers(0, tall), rng.integers(12, 110)
            tone[y, x:x + l] += rng.choice([-1, -1, 1])
        image = np.array([rgb(c) for c in OLD_BOARD], np.uint8)[np.clip(tone, 0, 7)]
        edge = np.minimum(np.minimum(X, n - 1 - X) / 30, np.minimum(Y % 48, 47 - Y % 48) / 9).clip(0, 1)
        wear = blotches(34, 7) * .6 + blotches(9, 2) * .4 + edge * .22  # Low where the weather got to it.

        def paint(where, color, hold):
            shade = np.array([np.array(rgb(color)) * v for v in (.74, .87, 1.0)], np.uint8)
            on = where & (wear > hold)
            image[on] = shade[np.clip(((wear - hold) * 9).astype(int), 0, 2)][on]

        if coat:
            paint(np.ones((tall, n), bool), coat, .5)
        frame = (X > 9) & (X < n - 10) & (Y > 8) & (Y < tall - 9) & ((X < 14) | (X > n - 15) | (Y < 13) | (Y > tall - 14))
        paint(frame, ink, .56)
        stencil = np.zeros((tall, n), bool)
        picture = sign_picture(name, 92)
        for x in [26] + ([n - 118] if both else []):
            stencil[27:119, x:x + 92] |= picture
        # Every letter by hand: none quite level, nor the same size.
        left, right = 132, n - (132 if both else 28)
        size = 130
        while True:
            font = ImageFont.truetype(str(PROPS.parents[1] / "core/ui/theme/fonts/pirata_one.ttf"), size)
            if font.getlength(name) + 2 * len(name) <= right - left:
                break
            size -= 2
        x = left + (right - left - font.getlength(name) - 2 * len(name)) / 2
        base = (tall - font.getbbox("S")[3] - font.getbbox("S")[1]) / 2
        for letter in name:
            one = Image.new("L", (n, tall))
            ImageDraw.Draw(one).text((x, base + rng.integers(-3, 4)), letter, font=font, fill=255)
            one = one.rotate(rng.uniform(-3.5, 3.5), Image.BICUBIC, center=(x + font.getlength(letter) / 2, tall / 2))
            stencil |= np.array(one) > 127
            x += font.getlength(letter) + 2
        paint(stencil, ink, .36)
        for _ in range(5):  # Cracks along the grain.
            x, y = rng.integers(0, n - 60), rng.integers(4, tall - 4)
            for x in range(x, min(n, x + rng.integers(40, 190))):
                image[y, x] = rgb(OLD_BOARD[0])
                y = int(np.clip(y + rng.choice([0, 0, 0, 0, 0, -1, 1]), 0, tall - 1))
        for k in range(3):  # Gaps, and nails that have bled rust.
            image[k * 48:k * 48 + 2] = rgb(OLD_BOARD[0])
            for x in (22, n - 24):
                y = k * 48 + 24
                image[y:y + int(rng.integers(8, 22)), x:x + 2] = rgb("6b3d25")
                image[y - 2:y + 2, x - 1:x + 3] = rgb("1d1816")
        for _ in range(rng.integers(0, 4)):  # Bullet holes.
            x, y = rng.integers(40, n - 40), rng.integers(14, tall - 14)
            away = np.hypot(X - x, Y - y) + rng.uniform(-.8, .8, (tall, n))
            image[away < 5] = rgb(OLD_BOARD[6])
            image[away < 3.2] = rgb("120e0c")
        at = i % 2 * wide + (wide - n) // 2
        sheet[i // 2 * tall:(i // 2 + 1) * tall, at:at + n] = image
    Image.fromarray(sheet).save(GULCH / "signs.png")
    print(f"signs: {wide * 2}x{tall * 5} texture")


def gulch(name):
    """The bleached boards and sandstone of Dust Gulch: pictures 4 m wide that repeat, in a few flat tones, for the map to tint."""
    if name == "signs":
        return signs()
    n, rng = 4 * DENSITY, np.random.default_rng(zlib.crc32(name.encode()))
    X, Y = np.meshgrid(np.arange(n), np.arange(n))
    if name == "boards":  # Along X, each in its shade, with grain, nails and a few knots.
        tall = n // 16
        tone = rng.integers(5, 7, 16)[Y // tall]
        for _ in range(520):
            x, y, long = rng.integers(0, n), rng.integers(0, n), rng.integers(16, 120)
            tone[y, (x + np.arange(long)) % n] += rng.choice([-1, -1, 1])
        for i in range(16):
            top, joint = i * tall, rng.integers(0, n)
            tone[top:top + 3] = 2
            tone[top + 3:top + 5] = 7
            tone[top:top + tall, joint:joint + 2] = 2
            for x in (-9, 9):
                for y in (9, 22):
                    tone[top + y:top + y + 2, (joint + x) % n] = 1
    else:  # Level layers, some softer than others, with cracks down through them.
        wave = np.floor(5 * np.sin(2 * np.pi * X / n) + 3 * np.sin(2 * np.pi * (3 * X / n + .3)))
        tone, y = np.full((n, n), 5), 0
        while y < n:
            tall = min(int(rng.integers(14, 60)), n - y)
            row = (Y + wave) % n
            on = (row >= y) & (row < y + tall)
            tone[on] = rng.integers(4, 7)
            tone[on & (row < y + 3)] += 1
            tone[on & (row >= y + tall - 3)] = 3
            y += tall
        for _ in range(70):
            x, y, w, h = rng.integers(0, n), rng.integers(0, n), rng.uniform(8, 40), rng.uniform(2, 6)
            dx, dy = ((a - b + n / 2) % n - n / 2 for a, b in ((X, x), (Y, y)))
            tone[abs(dx) / w + abs(dy) / h < 1] -= 1
        for _ in range(12):
            x, y = rng.integers(0, n, 2)
            for _ in range(rng.integers(30, 130)):
                tone[y % n, x % n] = 2
                x, y = x + rng.integers(-1, 2), y + 1
    image = np.array([rgb(c) for c in PALE], np.uint8)[np.clip(tone, 0, 7)]
    Image.fromarray(image).save(GULCH / f"{name}.png")
    print(f"{name}: {n}x{n} texture")


FEUD = PROPS.parent / "maps/fast_food_feud"
FEUD_TEXTURES = ["brick", "feud_signs"]


def feud(name):
    """The glazed brick of the restaurants in Fast Food Feud, for the map to tint, and everything there with words on it."""
    if name == "brick":
        n, rng = 4 * DENSITY, np.random.default_rng(zlib.crc32(name.encode()))
        X, Y = np.meshgrid(np.arange(n), np.arange(n))
        wide, tall = 64, 32
        row = Y // tall
        x = (X + row % 2 * wide // 2) % n
        tone = rng.choice([5, 6, 6, 6, 7], (n // tall, n // wide))[row, x // wide]
        tone[(Y % tall >= tall - 3) | (x % wide < 3)] = 4
        tone[(Y % tall < 2) & (x % wide >= 3)] = 7
        image = Image.fromarray(np.array([rgb(c) for c in PALE], np.uint8)[tone])
    else:  # 16 m square, drawn at half size so that the pixels show. FEUD_SIGNS in the map's script has where each is.
        image = Image.new("RGB", (1024, 1024), "#2b2d33")
        draw = ImageDraw.Draw(image)
        draw.fontmode = "1"
        fonts = PROPS.parent.parent / "core/ui/theme/fonts"
        write = lambda at, text, size, color, font="jersey_15": draw.text(at, text, font=ImageFont.truetype(str(fonts / f"{font}.ttf"), size), fill=color, anchor="mm")
        NAVY, SKY, CREAM, RED, WHITE, GOLD = "#1d3f78", "#8fb6dc", "#f3e8cc", "#a52f2b", "#eeeae0", "#e3b23c"

        def burger(x, y, s, square=False):
            bun, seed = ("#d99a4e", "#f6dfae")
            if square:
                draw.rectangle((x - s, y - s * .7, x + s, y - .1 * s), fill=bun)
            else:
                draw.pieslice((x - s, y - s * .9, x + s, y + s * .7), 180, 360, fill=bun)
            for k in (-.5, 0, .5):
                draw.rectangle((x + k * s - 1, y - s * .5, x + k * s + 2, y - s * .5 + 2), fill=seed)
            draw.rectangle((x - s * 1.08, y - s * .1, x + s * 1.08, y + s * .06), fill="#78a044")
            draw.rectangle((x - s, y + s * .06, x + s, y + s * .32), fill="#5c3524")
            draw.polygon([(x - s, y + s * .06), (x + s, y + s * .06), (x + s * .4, y + s * .28)], fill="#f0b432")
            draw.rectangle((x - s * .96, y + s * .32, x + s * .96, y + s * .62), fill=bun)

        def custard(x, y, s):
            draw.polygon([(x - s * .55, y), (x + s * .55, y), (x, y + s * 1.2)], fill="#c98d48")
            for k, w in enumerate((.7, .55, .35)):
                draw.ellipse((x - s * w, y - s * (.3 + k * .36), x + s * w, y + s * (.25 - k * .36)), fill=("#f6ead0", "#fff6e0")[k % 2])

        def castle(x, y, s, color):
            draw.rectangle((x - s, y - s * .4, x + s, y + s * .6), fill=color)
            for k in (-1, 0, 1):
                draw.rectangle((x + k * s * .8 - s * .28, y - s * (.8 if k else 1), x + k * s * .8 + s * .28, y + s * .6), fill=color)
                for j in (-1, 1):
                    draw.rectangle((x + k * s * .8 + j * s * .2 - s * .08, y - s * (.95 if k else 1.15), x + k * s * .8 + j * s * .2 + s * .08, y - s * .5), fill=color)

        # The two big signs, 8 by 4 m.
        draw.rectangle((0, 0, 511, 255), fill=CREAM)
        draw.ellipse((10, 8, 501, 247), fill=NAVY)
        draw.ellipse((22, 18, 489, 237), outline=SKY, width=5)
        write((256, 108), "Colby's", 130, WHITE, "pirata_one")
        write((256, 188), "BUTTERY BURGERS + CUSTARD", 30, SKY)
        draw.rectangle((512, 0, 1023, 255), fill=RED)
        draw.rectangle((522, 10, 1013, 245), outline=WHITE, width=5)
        castle(768, 62, 42, WHITE)
        write((768, 142), "Ivory Keep", 104, WHITE, "pirata_one")
        write((768, 214), "TINY BURGERS BY THE SACK", 32, GOLD)
        # The sides of their trucks, 12 by 3 m.
        draw.rectangle((0, 256, 767, 447), fill=CREAM)
        draw.rectangle((0, 412, 767, 447), fill=NAVY)
        custard(86, 322, 50)
        burger(680, 340, 62)
        write((376, 318), "Colby's", 104, NAVY, "pirata_one")
        write((376, 386), "FRESH. NEVER FEUDAL.", 40, RED)
        draw.rectangle((0, 448, 767, 639), fill=WHITE)
        draw.rectangle((0, 604, 767, 639), fill=RED)
        for x in (70, 134):
            burger(x, 530, 27, True)
        burger(102, 484, 27, True)
        castle(684, 536, 56, RED)
        write((388, 508), "Ivory Keep", 96, RED, "pirata_one")
        write((388, 576), "STORM OUR CASTLE!", 40, NAVY)
        # Menus, 6 by 2 m.
        for left, back, ink, items in ((0, NAVY, WHITE, (("BUTTER BARON", "5.49"), ("CHEESE CURDS", "3.99"), ("CUSTARD CONE", "2.79"))), (384, "#4a1d1b", CREAM, (("SLIDER", ".99"), ("SACK OF TEN", "8.99"), ("MOAT OF FRIES", "2.49")))):
            draw.rectangle((left, 640, left + 383, 767), fill=back)
            draw.rectangle((left + 4, 644, left + 379, 763), outline=GOLD, width=2)
            for k, (what, price) in enumerate(items):
                write((left + 170, 672 + k * 32), f"{what}  {price}", 30, ink)
            burger(left + 340, 700, 26, left > 0)
        # Over the highway, 8 by 3 m.
        draw.rectangle((0, 768, 511, 959), fill="#1f6a45")
        draw.rectangle((6, 774, 505, 953), outline=WHITE, width=4)
        write((256, 812), "EXIT 42", 48, WHITE)
        write((256, 866), "FOOD  BOTH SIDES", 46, WHITE)
        write((256, 920), "CHOOSE WISELY", 46, GOLD)
        image = image.resize((2048, 2048), Image.NEAREST)
    image.save(FEUD / f"{name}.png")
    print(f"{name}: {image.width}x{image.height} texture")


COLISEUM = PROPS.parent / "maps/coliseum"
COLISEUM_MODELS = {"pillar_gallows": 1024, "pillar_tall": 1024, "pillar_short": 1024, "gibbet": 512, "gate": 1024, "cell_0": 1024, "cell_1": 1024, "cell_2": 1024, "cell_3": 1024, "cell_glow": 256}
TRAVERTINE = ["2b2724", "3f3934", "564e47", "6e655b", "85796c", "9a8d7d", "aea08e", "c3b6a2"]


def ashlar():
    """The squared stones that the Coliseum is made of: a picture 4 m wide that repeats, in the same few flat tones as the stone props."""
    n, rng = 4 * DENSITY, np.random.default_rng(93)
    X, Y = np.meshgrid(np.arange(n), np.arange(n))
    tone, rough = np.zeros((n, n), int), rng.choice([-1, 0, 0, 1], 2 * n)[(X + Y) // 7]
    for row in range(8):
        cuts = np.cumsum(rng.uniform(.7, 1.3, 5))
        cuts = np.round(cuts / cuts[-1] * n).astype(int)
        x = (X - rng.integers(0, n)) % n
        for left, right in zip([0, *cuts], cuts):
            here = (Y // 64 == row) & (x >= left) & (x < right)
            side, top = np.minimum(x - left, right - 1 - x), Y % 64
            base = int(rng.choice([4, 5, 5, 5, 6]))
            tone[here] = base
            tone[here & ((top + rough < 4) | (x - left + rough < 4))] = base + 1
            tone[here & ((top + rough > 58) | (right - x + rough < 5))] = base - 1
            tone[here & ((side < 1) | (top < 1) | (top > 62) | (side + np.minimum(top, 63 - top) < 5))] = 2
            for _ in range(rng.integers(2, 6)):  # Worn or stained areas.
                cx, cy, w, h = rng.integers(left, right), rng.integers(8, 56), rng.uniform(4, 18), rng.uniform(3, 9)
                tone[here & (side > 5) & (abs(top - 32) < 26) & (abs(x - cx) / w + abs(top - cy) / h < 1)] = base + int(rng.choice([-1, -1, 1]))
            if rng.random() < .35:  # A crack.
                cx, cy = int(rng.integers(left + 8, right - 8)), 2
                while cy < rng.integers(24, 62):
                    tone[here & (top == cy) & (abs(x - cx) < 1.5)] = base - 2
                    cx, cy = cx + int(rng.integers(-1, 2)), cy + 1
    Image.fromarray(np.array([rgb(c) for c in TRAVERTINE], np.uint8)[np.clip(tone, 0, 7)]).save(COLISEUM / "ashlar.png")
    print(f"ashlar: {n}x{n} texture")


def trap_pillar(high, courses):
    """The Axe Trap's pillar half as big again and taller, with its groove in front and behind."""
    def block(x0, x1, y0, y1, z, tone, stone="block", stamp=""):
        return Board(box(x0, x1, y0, y1), -z, z, tone, stone=stone, stamp=stamp)

    top = high - .33
    boards = [block(-.74, .74, 0, .22, .74, -.04), block(-.65, .65, .22, .4, .69, .09), block(-.67, .67, top, top + .16, .71, .06), block(-.75, .75, top + .16, high, .75, -.03)]
    rows = np.linspace(.4, top, courses + 1)
    for a, b in zip(rows, rows[1:]):  # The stone at the back of the groove.
        boards.append(block(-.26, .26, a, b, .4, -.12, stamp="groove"))
    for s in (-1, 1):
        for i, (a, b) in enumerate(zip(rows, rows[1:])):
            wide, deep, tone = ((.6, .58, .01), (.585, .58, -.09), (.595, .64, .03), (.615, .69, -.02))[(3 if i == courses - 1 else i % 3)]
            boards.append(block(*sorted((s * .24, s * wide)), a + .008, b - .008, deep, tone, stamp=f"side{(i + (s > 0)) % 4}{deep}"))
        boards.append(block(*sorted((s * .2, s * .48)), .3, .8, .63, -.05, "dark iron", "plate"))
        for y in (.36, .7):
            boards.append(block(*sorted((s * .31, s * .38)), y - .03, y + .03, .655, .15, "steel", "bolt"))
    return [(boards, [], STANDING, HERE)]


def pillar_tall():
    return trap_pillar(6.6, 7)


def pillar_gallows():
    return trap_pillar(10.6, 12)


def pillar_short():
    return trap_pillar(3.3, 3)


def gibbet():
    """The beam that holds a hanging cage, sticking out of a gallows pillar along +X. Origin 4 m above the pillar's foot."""
    boards = [Board(box(-.95, 2.35, 6.0, 6.24), -.12, .12), Board([(.5, 4.8), (.72, 4.8), (1.75, 6.02), (1.5, 6.02)], -.08, .08, -.05),
        Board(box(1.9, 2.1, 5.97, 6.27), -.15, .15, stone="iron"), Board(box(.62, .74, 5.94, 6.3), -.16, .16, stone="iron")]
    return [(boards, [], STANDING, HERE)]


def gate():
    """The portcullis of a cell, like the Dungeon's but 3.2 m wide and high."""
    boards = [Board(box(-1.66, 1.66, 3.02, 3.26), -.09, .09, .06, stone="dark iron")]
    boards += [Board(box(*sorted((s * 1.5, s * 1.66)), .14, 3.1), -.08, .08, .04, stamp="gframe", stone="dark iron") for s in (-1, 1)]
    xs = np.linspace(-1.25, 1.25, 6)
    for x in xs:
        boards.append(Board(box(x - .05, x + .05, .26, 3.06), -.05, .05, .04, stamp="gbar", stone="dark iron"))
        boards.append(Board([(x - .055, .26), (x + .055, .26), (x + .008, 0), (x - .008, 0)], -.045, .045, .02, stamp="gspike", stone="iron"))
    for y in (.4, 1.2, 2.0, 2.8):
        boards.append(Board(box(-1.58, 1.58, y - .05, y + .05), -.07, .07, .04, stamp="gcross", stone="dark iron"))
        boards += [Board(box(x - .07, x + .07, y - .07, y + .07), -.09, .09, .08, stamp="grivet", stone="iron") for x in xs]
    return [(boards, [], STANDING, HERE)]


def cell(look):
    """What is in a prisoner's cell, in the space of its piece of wall (see arena.gd): the room is 5.2 m wide and goes from z = 1 to 6. The table on
    the left and the cot on the right are solid and the same in all of them. The rest is only to look at, flat on the floor or against the walls."""
    h, rng = House(), np.random.default_rng(940 + look)
    put = lambda o, back, front, at=HERE, turn=STANDING, tone=0.0, stone=None, stamp="": h.put([Board(o, back, front, tone, stone=stone, stamp=stamp)], at, turn)
    left, right, BACK = facing(90), facing(-90), facing(180)
    # The table, where the weapon is.
    for i in range(3):
        put(box(-.8, .8, -.42 + i * .28, -.15 + i * .28), .82, .9, (-2.16, 0, 3.4), facing(90) @ LAID, .06 * (i - 1))
    for z in (2.72, 4.08):
        put(box(-.4, .36, .68, .82), -.05, .05, (-2.16, 0, z), tone=-.08)
        for x in (-.32, .3):
            put(box(x - .05, x + .05, 0, .7), -.05, .05, (-2.16, 0, z), tone=-.05)
    # The cot, on chains, with straw and a blanket.
    put(box(-1.0, 1.0, .36, .46), -.42, .42, (2.17, 0, 4.7), right)
    put(box(-.94, .94, .46, .56), -.37, .37, (2.17, 0, 4.7), right, stone="hay")
    put(box(-.95, .25, .5, .6), -.4, .4, (2.17, 0, 4.7), right, stone="rope" if look % 2 else "green")
    for z in (3.8, 5.6):
        for i in range(6):
            w = .05 if i % 2 else .02
            put(box(-w, w, 0, .17), -.02 - .03 * (i % 2 == 0), .02 + .03 * (i % 2 == 0), (1.8 + i * .145, .44 + i * .13, z), np.array([[.67, .74, 0], [-.74, .67, 0], [0, 0, 1.0]]), stone="iron", stamp=f"chain{i % 2}")
    # A barred window high up at the back.
    for s in (-1, 1):
        put(box(*sorted((s * .5, s * .68)), 2.1, 2.95), -.06, .1, (0, 0, 5.98), BACK, .08, "block", "jamb")
        put(box(s * .2 - .025, s * .2 + .025, 2.1, 2.95), .02, .07, (0, 0, 5.98), BACK, 0, "iron", "windowbar")
    for y in (1.95, 2.9):
        put(box(-.75, .75, y, y + .17), -.06, .14, (0, 0, 5.98), BACK, .1, "block", "sill")
    h.put([Board(b.outline, b.back, b.front, b.tone, stone=b.stone) for b in lantern(0, 1.95, 0)[0]], (-1.95, 0, 5.98), BACK)
    # Shackles on the back wall.
    for x in ((.95, 1.5) if look % 2 else (1.1, 1.75)):
        put(box(-.07, .07, 1.72, 1.86), 0, .05, (x, 0, 5.98), BACK, stone="iron", stamp="ring")
        for i in range(5):
            w = .035 if i % 2 else .015
            put(box(-w, w, 1.62 - i * .1, 1.74 - i * .1), .02 - .0 * i, .05, (x, 0, 5.98), BACK, .05, "iron", f"link{i % 2}")
        put(box(-.08, .08, 1.08, 1.2), 0, .12, (x, 0, 5.98), BACK, -.05, "rusty", "cuff")
    # Days counted on the walls.
    at = np.array([(-2.58, 0, 5.2), (2.58, 0, 2.6), (2.58, 0, 2.9), (-2.58, 0, 1.9)][look], float)
    for row in range(2 + look % 2):
        for group in range(2 + (look > 1)):
            x, y = -.35 + group * .42, 1.75 - row * .3 + rng.uniform(-.02, .02)
            for i in range(4):
                put([(x + i * .07, y), (x + i * .07 + .02, y), (x + i * .07 + .035, y + .2), (x + i * .07 + .015, y + .2)], 0, .006, at, left if at[0] < 0 else right, .1, "enamel", "tally")
            put([(x - .03, y + .04), (x + .25, y + .14), (x + .25, y + .16), (x - .03, y + .06)], 0, .008, at, left if at[0] < 0 else right, .1, "enamel", "struck")
    # Straw on the floor.
    for x, z in ((1.6, 2.0), (-1.9, 5.3), (.4, 5.5), (-2.1, 1.7)):
        for _ in range(16):
            a, long = rng.uniform(0, np.pi), rng.uniform(.14, .32)
            put(box(-long, long, -.012, .012), .02, .032 + rng.uniform(0, .012), (x + rng.normal(0, .26), 0, min(z + rng.normal(0, .2), 5.85)), facing(np.degrees(a)) @ LAID, rng.choice([-.1, 0, .1]), "hay", f"straw{rng.integers(3)}{long > .23}")
    # And something of their own.
    if look in (0, 2):  # A bucket.
        for k in range(8):
            a = np.radians(k * 45)
            h.put([Board([(-.075, 0), (.075, 0), (.095, .36), (-.095, .36)], .17, .2, .05 * (k % 2), stamp=f"stave{k % 2}")], (-2.25, 0, 5.62), facing(k * 45))
            h.put([Board(box(-.09, .09, .22, .26), .18, .215, stone="iron", stamp="hoop")], (-2.25, 0, 5.62), facing(k * 45))
    if look in (1, 2):  # Bones of whoever was here before.
        for x, z, a in ((-2.2, 5.3, 20), (-2.35, 5.6, 75), (-1.95, 5.65, -30)):
            put(box(-.2, .2, -.022, .022), .03, .07, (x, 0, z), facing(a) @ LAID, stone="enamel", stamp="bone")
            for e in (-.2, .2):
                put(box(e - .035, e + .035, -.045, .045), .025, .08, (x, 0, z), facing(a) @ LAID, .05, "enamel", "knuckle")
    if look in (1, 3):  # A skull on the end of the table, or under the window.
        spot = np.array([-2.3, .9, 2.8] if look == 3 else [-2.3, .05, 5.45])
        put(box(-.09, .09, .07, .23), -.11, .1, spot, left, .05, "enamel")
        put(box(-.065, .065, 0, .09), -.03, .09, spot, left, -.05, "enamel")
        for s in (-1, 1):
            put(box(s * .045 - .022, s * .045 + .022, .1, .15), .09, .104, spot, left, -.4, "black", "socket")
    if look == 0:  # A plate and a cup.
        put(box(-.13, .13, -.1, .1), .9, .925, (-2.3, 0, 2.85), LAID, stone="steel")
        put(box(-.045, .045, .9, 1.02), -.045, .045, (-2.4, 0, 3.05), stone="dark iron")
    if look == 3:  # A ball and chain.
        h.put([Loft([(-.17, 0, 0, .08), (-.1, 0, 0, .16), (.1, 0, 0, .16), (.17, 0, 0, .08)], 0, "cast iron")], (-2.2, .16, 5.5))
        for i in range(6):
            put(box(-.05, .05, -.025, .025), .01, .04, (-2.0 + i * .1, 0, 5.55 + .03 * (i % 3)), facing(i * 25) @ LAID, stone="iron", stamp="drag")
    return h.parts


def cell_0(): return cell(0)
def cell_1(): return cell(1)
def cell_2(): return cell(2)
def cell_3(): return cell(3)


def cell_glow():
    """The lantern's flame and the daylight in the window of a cell."""
    return [(lantern(0, 1.95, 0)[1], [], facing(180), np.array([-1.95, 0, 5.98])), ([Board(box(-.5, .5, 2.1, 2.95), -.02, .01, .1, keep=(0,), stone="glow")], [], facing(180), np.array([0, 0, 5.98]))]


if __name__ == "__main__":
    COLISEUM.mkdir(exist_ok=True)
    CLASH.mkdir(exist_ok=True)
    FEUD.mkdir(exist_ok=True)
    GULCH.mkdir(exist_ok=True)
    DOWNTOWN.mkdir(exist_ok=True)
    FROST.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    FARM.mkdir(exist_ok=True)
    FIGHT.mkdir(exist_ok=True)
    TOWER.mkdir(exist_ok=True)
    LOBBY.mkdir(exist_ok=True)
    DRESSING.mkdir(exist_ok=True)
    VAULT.mkdir(exist_ok=True)
    DUNGEON.mkdir(exist_ok=True)
    COURT.mkdir(exist_ok=True)
    for name in sys.argv[1:] or ["turret", "stub", "pier", "pillar", "lookout", "keep", "roof", "flag_green", "flag_red", "puff", *FARM_MODELS, *FIGHT_MODELS, *TOWER_MODELS, *LOBBY_MODELS, *DUNGEON_MODELS, *SKY_MODELS, *COURT_MODELS, *FROST_TEXTURES, *STREET_TEXTURES, *GORGE_TEXTURES, *GULCH_TEXTURES, *FEUD_TEXTURES, *CLASH_MODELS, "ashlar", *COLISEUM_MODELS, "dressing_room", "vault", *CHESTS]:
        if name == "puff":
            puff()
        elif name in FROST_TEXTURES:
            frost(name)
        elif name in STREET_TEXTURES:
            street(name)
        elif name in GORGE_TEXTURES:
            gorge(name)
        elif name == "ashlar":
            ashlar()
        elif name in COLISEUM_MODELS:
            build(name, globals()[name](), False, COLISEUM, COLISEUM_MODELS[name])
        elif name in GULCH_TEXTURES:
            gulch(name)
        elif name in FEUD_TEXTURES:
            feud(name)
        elif name in CLASH_MODELS:
            build(name, twin_keep() if name == "twin_keep" else flag("barn_blue"), False, CLASH, CLASH_MODELS[name])
        elif name in FARM_MODELS:
            build(name, globals()[name](), False, FARM, FARM_MODELS[name])
        elif name in FIGHT_MODELS:
            build(name, globals()[name](), False, FIGHT, FIGHT_MODELS[name])
        elif name in TOWER_MODELS:
            build(name, globals()[name](), False, TOWER, TOWER_MODELS[name])
        elif name in DUNGEON_MODELS:
            build(name, globals()[name](), False, DUNGEON, DUNGEON_MODELS[name])
        elif name in SKY_MODELS:
            build(name, globals()[name](), False, SKY, SKY_MODELS[name])
        elif name in COURT_MODELS:
            build(name, globals()[name](), False, COURT, COURT_MODELS[name])
        elif name == "dressing_room":
            build(name, dressing_room(), False, DRESSING, 2048)
        elif name == "vault":
            build(name, vault(), False, VAULT, 2048)
        elif name in CHESTS:
            for half, parts in zip(("body", "lid"), split_chest(name)):
                build(f"{name}_{half}", parts, False, VAULT, 512)
        elif name in LOBBY_MODELS:
            build(name, globals()[name](), False, LOBBY, LOBBY_MODELS[name])
        else:
            parts = flag(name[5:]) if name.startswith("flag_") else globals()[name]()
            build(name, parts, False, OUT, 1024 if name.startswith("flag_") else 4096 if name == "keep" else 2048)
