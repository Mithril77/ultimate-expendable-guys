"""Builds the Cloud Turrets models into content/maps/cloud_turrets: python tools/build_maps.py [name ...]

Uses the masonry and wood painting from build_props.py, so everything matches the props.
Walkable tops are left to the Stone Floor prop, 0.1 m above y = 0, so built floors sit flush with them.
"""
import sys

import numpy as np

from build_props import HERE, LAID, PROPS, STANDING, Board, Masonry, build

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


def turret():
    """An octagonal tower top, 12 m across, with a crenellated wall on every side but +Z."""
    parts, half = [], BODY * np.tan(np.pi / 8)
    courses = [masonry(seed, half, 4) for seed in (61, 62, 63)]
    for k in range(8):
        turn = facing(k * 45)
        # The tower: 4 m courses between string courses, some with an arrow slit.
        for i in range(6):
            at, look = np.array([0, -5.3 - 4.1 * i, 0]), (k + 2 * i + i // 3) % 3
            boards = [Board(box(-half, half, 0, 4), BODY - .3, BODY, stamp=f"course{look}", keep=(0,), stone=courses[look]),
                Board(box(-half - .05, half + .05, -.2, .12), BODY - .3, BODY + .13, .06, stamp="string", keep=(0, 2, 4), stone="stack")]
            if (k + i) % 4 == 1:
                boards += [Board(box(-.07, .07, 1.5, 2.7), BODY - .1, BODY + .012, -.5, stamp="slit", keep=(0,), stone="block")]
                boards += [Board(box(*x, 1.35, 2.85), BODY - .1, BODY + .06, .06, stamp="jamb", stone="block") for x in ((-.25, -.07), (.07, .25))]
                boards += [Board(box(-.36, .36, *y), BODY - .1, BODY + .09, .12, stamp="lintel", stone="block") for y in ((1.17, 1.35), (2.85, 3.03))]
            parts.append((boards, [], turn, at))
        # The overhang the deck stands on, on corbels.
        boards = [Board(box(-half, half, -1.4, -.5), BODY - .3, BODY, -.12, stamp="under", keep=(0,), stone="stack"),
            Board(box(-SIDE, SIDE, -.62, .1), WIDE - .7, WIDE, .03, stamp="lip", keep=(0, 2, 4), stone="stack")]
        for x in np.linspace(-SIDE + .4, SIDE - .4, 5):
            boards.append(Board(box(x - .17, x + .17, -1.0, -.62), WIDE - .7, WIDE - .06, .06, stamp="corbel", stone="block"))
            boards.append(Board(box(x - .15, x + .15, -1.34, -1.0), WIDE - .7, WIDE - .24, -.04, stamp="corbel2", stone="block"))
        # The wall round the deck, open towards the bridge.
        if k:
            low = masonry(64, SIDE, .8)
            boards.append(Board(box(-SIDE, SIDE, 0, .8), WIDE - .45, WIDE - .02, stamp="parapet", keep=(0, 1), stone=low))
            boards.append(Board(box(-SIDE, SIDE, .76, .88), WIDE - .5, WIDE + .04, .1, stamp="coping", keep=(0, 1, 2, 4), stone="stack"))
            for x in (-.85, .85):
                boards.append(Board(box(x - .45, x + .45, .86, 1.62), WIDE - .43, WIDE - .04, stamp="merlon", stone="stack"))
                boards.append(Board(box(x - .5, x + .5, 1.6, 1.74), WIDE - .49, WIDE + .02, .12, stamp="cap", stone="block"))
        parts.append((boards, [], turn, HERE))
        # Corner posts. The two beside the bridge are taller.
        tall = 3.3 if k in (0, 7) else 1.95
        post = [Board(box(-.36, .36, -.75, tall), -.36, .36, stamp=f"post{tall}", stone="stack"),
            Board(box(-.44, .44, tall - .02, tall + .16), -.44, .44, .12, stamp="postcap", stone="block"),
            Board([(-.3, tall + .16), (.3, tall + .16), (.03, tall + .52), (-.03, tall + .52)], -.3, .3, .06, taper=.0, keep=(0, 1, 3, 5), stamp="tip", stone="block")]
        corner = facing(k * 45 + 22.5)
        parts.append((post, [], corner, corner @ np.array([0, 0, WIDE / np.cos(np.pi / 8) - .32])))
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


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name in sys.argv[1:] or ["turret", "stub", "pier", "pillar", "roof", "flag_green", "flag_red", "puff"]:
        if name == "puff":
            puff()
        else:
            parts = flag(name[5:]) if name.startswith("flag_") else globals()[name]()
            build(name, parts, False, OUT, 1024 if name.startswith("flag_") else 2048)
