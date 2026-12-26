"""Builds the models of the Cloud Turrets and Farm maps into content/maps: python tools/build_maps.py [name ...]

Uses the masonry and wood painting from build_props.py, so everything matches the props.
Walkable tops are left to the Stone Floor prop, 0.1 m above y = 0, so built floors sit flush with them.
"""
import sys

import numpy as np

from build_props import HERE, LAID, PLAIN, PROPS, STANDING, Board, Masonry, arch, build, level

OUT = PROPS.parent / "maps/cloud_turrets"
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


def keep():
    """The big tower beside the bridge: a turret with two rooms and a deck stacked on it. Stairs follow the wall round its
    -X side, the upper flight right above the lower one. Doors on +Z, +X and -Z, and one upstairs over the +X landing.
    Its middle is the middle of a tile. Also writes keep.tscn, with the matching collision."""
    h = House()
    h.parts += shaft()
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

    def strips(r, wide, open_):
        """Cuts an octagon into strips along X, leaving out the stairwell."""
        rows = np.linspace(-r, r, round(2 * r / wide) + 1)
        return [[(west(r, b, open_), -b), (reach(r, b), -b), (reach(r, a), -a), (west(r, a, open_), -a)] for a, b in zip(rows, rows[1:])]

    def floor(y, r, open_):
        for quad in strips(r, .8, open_):
            h.hull([(x, y + v, -z) for x, z in quad for v in (-.1, .1)])
        # Only level boxes count as floors that things can be placed on.
        for x0, x1, z in ((-2, 2.2, 5.45), (-3.9, 5.45, 1.6), (-2.7, 3.8, 2.8), (-1.6, 3.8, 3.8)) if open_ else ((-2.2, 2.2, 5.45), (-5.45, 5.45, 2.2), (-3.8, 3.8, 3.8)):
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
        for x in (-1.5, .5, 2.5, 4.4):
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
    for y in (0, 4):
        height = lambda t: y + .1 + 4 * (t - bottom) / (top - bottom)
        for i, (a, b) in enumerate(zip(steps, steps[1:])):
            quad = [spot(r, t) * [1, -1] for r, t in ((well, a), (5.4, a), (5.4, b), (well, b))]
            high = height(b)
            h.put([Board(quad, high - .34, high - .07, stamp="stair", stone="block"), Board(quad, high - .07, high, .06 * (i % 3), stamp=f"tread{i % 3}", stone="block")], turn=LAID)
        for a, b in zip(steps[::2], steps[2::2]):
            for near, far in ((well, 4.4), (4.4, 4.9), (4.9, 5.4)):
                h.hull([(x, height(t) - d, z) for r in (near, far) for t in (a, b) for x, z in [spot(r, t)] for d in (0, .3)])
        # A rail round the opening above.
        half = well * np.tan(np.pi / 8)
        for k, x0, x1 in ((6, -half, half), (7, -half, .9)):
            h.put([Board(box(x0, x1, v, v + .1), well - .15, well - .05, stamp=f"rail{k}") for v in (.55, 1)]
                + [Board(box(x - .07, x + .07, 0, 1.1), well - .17, well - .03, stamp="railpost") for x in (x0 + .1, (x0 + x1) / 2, x1 - .07)], (0, y + 4.08, 0), facing(k * 45), True)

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


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    FARM.mkdir(exist_ok=True)
    for name in sys.argv[1:] or ["turret", "stub", "pier", "pillar", "lookout", "keep", "roof", "flag_green", "flag_red", "puff", *FARM_MODELS]:
        if name == "puff":
            puff()
        elif name in FARM_MODELS:
            build(name, globals()[name](), False, FARM, FARM_MODELS[name])
        else:
            parts = flag(name[5:]) if name.startswith("flag_") else globals()[name]()
            build(name, parts, False, OUT, 1024 if name.startswith("flag_") else 4096 if name == "keep" else 2048)
