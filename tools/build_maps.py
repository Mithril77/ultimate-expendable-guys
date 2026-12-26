"""Builds the models of the Cloud Turrets and Farm maps into content/maps: python tools/build_maps.py [name ...]

Uses the masonry and wood painting from build_props.py, so everything matches the props.
Walkable tops are left to the Stone Floor prop, 0.1 m above y = 0, so built floors sit flush with them.
"""
import sys

import numpy as np

from build_props import HERE, LAID, PLAIN, PROPS, STANDING, Board, Masonry, build, level, stonework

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


# --- Farm ------------------------------------------------------------------------------
FARM = PROPS.parent / "maps/farm"
PLAIN.update({"white": ["3f3f3c", "5d5c55", "7f7c70", "a09b8a", "bdb7a3", "d0cab6", "e0dbc9", "eeeadb"],
    "barn": ["1f0e0c", "331612", "4a1f19", "612a21", "77362a", "8a4535", "9d5846", "b0705c"],
    "shutter": ["0f1a1c", "17282a", "20383a", "2b494a", "385b5a", "486e6b", "5c827d", "759791"],
    "glass": ["0d1419", "141f27", "1c2c37", "263b48", "33505e", "476a78", "668b96", "93b2b8"],
    "clay": ["2c1410", "47211a", "643024", "81402d", "9b5137", "b16444", "c47b57", "d49a78"],
    "blade": ["1a240d", "26340f", "334416", "42561d", "526927", "647c33", "7a9142", "93a657"],
    "hay": ["3a2a12", "5a421c", "7a5b28", "977436", "b08c47", "c5a35b", "d6b974", "e6cf93"]})
FARM_MODELS = {"farmhouse": 2048, "shed": 1024, "bale": 1024, "fence": 512, "wheat": 256, "grass": 256, "trunk": 512}  # And how wide their textures are.
# Which walls of the farmhouse have a doorway: side (quarter turns from +Z), middle along it, height.
FARM_DOORS = [(0, 0, 0), (0, -4, 4), (3, 4, 0)]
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


def tiled(image, at):
    """Paints rows of clay tiles, each a mix of its own tone, with a shadow where the next row overlaps it."""
    ramp = np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in PLAIN["clay"]])
    down = (8.0 - at[..., 1]) * 2.247  # Metres along the slope, from the eave.
    row, column = np.floor(down / .42), np.floor(at[..., 0] / .25 + .25)
    tone = 3.6 + 2.2 * (np.abs(np.sin(row * 12.9898 + column * 78.233) * 43758.5453) % 1) + image.mean(-1) / 90 - 1.3
    into = down / .42 - row
    tone -= 2.6 * (into < .1) - 1.0 * (into > .9)
    image[:] = ramp[np.clip(tone, 0, 7).astype(int)]


def farmhouse():
    """A medieval stone farmhouse, 20 m square, with two hollow floors, a timber gallery along +Z and a flat walk
    on the ridge. The flags and planks to walk on are Stone and Wood Floors. The scene's collision matches."""
    parts = []

    def put(boards, at=(0, 0, 0), turn=STANDING):
        parts.append((boards, [], turn, np.array(at, float)))

    # Walls, made like the Stone Wall props. Every wall of one kind shares its painting.
    kinds = {"wall": stonework(21)[0][0][0], "door": stonework(24, hole=(-.75, .75, 0, 2.7), spring=2.0)[0][0][0],
        "window": stonework(27, hole=(-.45, .45, 1.2, 2.6), spring=2.15)[0][0][0]}
    for kind, boards in kinds.items():
        for i, board in enumerate(boards):
            board.stamp = board.stamp or f"{kind}{i}"
    kinds["window"] += [Board(box(x - .025, x + .025, 1.2, 2.58), -.025, .025, stamp="bar", keep=(0, 1, 3, 5), stone="iron") for x in (-.22, 0, .22)]
    kinds["window"] += [Board(box(-.45, .45, y, y + .05), -.03, .03, stamp="crossbar", keep=(0, 1, 2, 4), stone="iron") for y in (1.6, 2.05)]
    for k in range(4):
        turn = facing(k * 90)
        for x in (-8, -4, 0, 4, 8):
            for y in (0, 4):
                kind = "door" if (k, x, y) in FARM_DOORS else "wall" if (k, x) in ((1, 4), (2, 0), (2, 4)) else "window"
                put(kinds[kind], turn @ np.array([x, y, 10]), turn)
        if k % 2:  # Gables, with a barred slit.
            stones = Masonry(np.random.default_rng(95), (-10.4, 10.4), (8, 12.2), (.24, .36), (.34, .72))
            put([Board([(-10.1, 8), (0, 8), (0, 12.05), (-2, 12.05)], 9.9, 10.1, stamp="gable1", keep=(0,), stone=stones),
                Board([(0, 8), (10.1, 8), (2, 12.05), (0, 12.05)], 9.9, 10.1, stamp="gable2", keep=(0,), stone=stones),
                Board(box(-.18, .18, 9.3, 10.6), 10, 10.12, stamp="slit", stone="iron")]
                + [Board(o, 10, 10.17, .1, stamp="slitstone", stone="block") for o in framed(-.18, .18, 9.3, 10.6, .2)], turn=turn)
            continue
        # The roof, on the slope the scene's collision has: rounded rows of tiles over a flat bed.
        rise, run = 4.1, 8.15
        long = np.hypot(rise, run)
        c, sn = rise / long, run / long
        slope = turn @ np.array([[1, 0, 0], [0, c, sn], [0, -sn, c]])
        for x in (-8, -4, 0, 4, 8):
            at = turn @ np.array([x, 8, 10.15])
            put([Board(box(-2, 2, -.45, long), -.12, .0, -.25, stamp="bed", keep=(0, 1, 2), stone="clay", decal=tiled)], at, slope)
            for i in range(16):
                a = -2 + i * .25
                put([Board([(a + .03, -.5), (a + .19, -.5), (a + .19, long), (a + .03, long)], 0, .075, .1, stamp=f"tiles{i % 4}", keep=(0, 2, 3, 5), stone="clay", decal=tiled)], at, slope)
            put([Board(box(-2, 2, 7.74, 8.0), 9.95, 10.2, stamp="plate", keep=(0, 1, 2))], turn @ np.array([x, 0, 0]), turn)
            for i in range(4):  # Rafter ends under the eave.
                put([Board(box(-.07, .07, -.4, .5), -.3, -.12, -.1, stamp="rafter", keep=(0, 1, 2, 3, 5))], turn @ np.array([x - 1.5 + i, 8, 10.15]), slope)
        for x in (-10.2, 10.2):
            put([Board(box(-.13, .13, -.5, long), -.3, .12, -.05, stamp="verge")], turn @ np.array([x, 8, 10.15]), slope)

    # The gallery: rough posts with braces, and a rail with a gap in the middle.
    for x in (-9.8, -6, -2, 2, 6, 9.8):
        put([Board(box(-.15, .15, .3, 3.9), -.15, .15, stamp="gallerypost"), Board(box(-.24, .24, 0, .34), -.24, .24, stamp="gallerybase", stone="block")], (x, 0, 13.8))
        for way in (-1, 1):
            if abs(x + way) < 10:
                put([Board([(way * .1 - .08, 2.75), (way * .1 + .08, 2.75), (way * .85 + .08, 3.68), (way * .85 - .08, 3.68)], -.07, .07, .05, stamp=f"brace{way}")], (x, 0, 13.8))
    for x in (-8, -4, 0, 4, 8):
        put([Board(box(-2, 2, 3.64, 3.92), -.12, .12, -.05, stamp="beam")], (x, 0, 13.8))
        for a in (-1, 1):
            put([Board(box(-1.9, 1.9, 3.7, 3.92), -.08, .08, stamp="joist")], (x + a, 0, 12), facing(90))

    # Inside: ceilings, a stair of stone with wooden treads, a rail round the stairwell, and a hearth.
    for x in (-8, -4, 0, 4, 8):
        for z in (-8, -4, 0, 4, 8):
            put([Board(box(-2 + i * .5, -1.5 + i * .5, -2, 2), -.03, .05, .04 * (i % 3) - .1, stamp=f"ceiling{i % 4}", keep=(1,)) for i in range(8)], (x, 8, z), LAID)
            for y in (7.7, 3.64):
                if y > 7 or z != -8 or abs(x + 2) > 2:
                    put([Board(box(-2, 2, y, y + .28), -.13, .13, -.08, stamp="ceilingbeam", keep=(0, 1, 2))], (x, 0, z))
    for i in range(14):
        x, top = -5 + i / 2, .1 + (i + .8) * 4 / 14
        put([Board(box(x, x + .5, 0, top - .07), -9.85, -6.2, stamp=f"step{i}", keep=(0, 5), stone="stack"), Board(box(x - .05, x + .5, top - .07, top), -9.85, -6.14, .05, stamp=f"tread{i % 3}", keep=(0, 4, 5))])
    put([Board(box(1.9, 2.0, 0, 3.9), -9.85, -6.2, stamp="stairback", keep=(0, 3), stone="stack")])
    for x in (-6, -4, -2, 0, 2):
        put([Board(box(-.07, .07, 0, 1.05), -.07, .07, stamp="railpost")], (x, 4.05, -6))
    put([Board(box(-6, 2, y, y + .11), -.05, .05, .05, stamp="rail") for y in (4.55, 5.0)], (0, 0, -6))
    put([Board(box(-1.9, 1.9, y, y + .11), -.05, .05, .05, stamp="siderail") for y in (4.55, 5.0)], (-6, 0, -8), facing(90))
    stones = Masonry(np.random.default_rng(93), (-1, 1), (1.8, 13.9), (.24, .36), (.34, .72))
    for k in range(4):
        put([Board(box(-.7, .7, 1.8, 13.8), .4, .7, stamp="chimney", keep=(0,), stone=stones),
            Board(box(-.82, .82, 13.7, 13.9), 0, .82, .1, stamp="chimneytop", keep=(0, 1, 2, 4), stone="stack"),
            Board(box(.38, .66, 13.9, 14.4), .38, .66, stamp="chimneyleg", stone="block"),
            Board([(-.95, 14.4), (.95, 14.4), (.1, 14.85), (-.1, 14.85)], -.0, .95, taper=0, stamp="cowl", stone="clay")], (9.1, 0, -4), facing(k * 90))
    hearth = [Board(box(*x, 0, 1.4), -.7, .8, stamp="jamb", stone="stack") for x in ((-1.2, -.75), (.75, 1.2))]
    hearth += [Board(box(-1.3, 1.3, 1.4, 1.85), -.7, .9, .05, stamp="mantel", stone="block"), Board(box(-.75, .75, 0, 1.4), -.7, -.3, -.3, keep=(0,), stamp="soot", stone="block"),
        Board(box(-.75, .75, 0, .16), -.7, 1.0, -.1, stamp="hob", stone="block")]
    hearth += [Board(box(-.5, .5, .16 + .13 * i, .29 + .13 * i), .05 - .02 * i, .3 - .05 * i, -.15, stamp="log") for i in range(2)]
    put(hearth, (9.1, .1, -4), facing(-90))

    # A table with benches downstairs, and two beds upstairs.
    put([Board(box(-1.4, 1.4, .78, .88), -.5, .5, .05, stamp="table")] + [Board(box(x - .07, x + .07, 0, .78), z - .07, z + .07, stamp="tableleg") for x in (-1.2, 1.2) for z in (-.35, .35)]
        + [Board(box(-1.3, 1.3, .4, .48), z - .17, z + .17, stamp="bench") for z in (-.95, .95)] + [Board(box(x - .05, x + .05, 0, .4), z - .12, z + .12, stamp="benchleg") for x in (-1, 1) for z in (-.95, .95)], (-5, .1, 3))
    for z in (4, 7):
        put([Board(box(-.6, .6, .1, .4), -1.1, 1.1, stamp="bed_"), Board(box(-.62, .62, 0, 1.1), 1.05, 1.17, stamp="headboard"), Board(box(-.62, .62, 0, .65), -1.17, -1.05, stamp="footboard"),
            Board(box(-.56, .56, .4, .56), -1.05, .45, stamp="blanket", stone="padding"), Board(box(-.54, .54, .4, .52), .45, 1.05, stamp="sheet", stone="white"), Board(box(-.4, .4, .52, .64), .6, .98, .1, stamp="pillow", stone="white")], (8.5, 4.1, z), facing(90))
    return parts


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
    for name in sys.argv[1:] or ["turret", "stub", "pier", "pillar", "roof", "flag_green", "flag_red", "puff", *FARM_MODELS]:
        if name == "puff":
            puff()
        elif name in FARM_MODELS:
            build(name, globals()[name](), False, FARM, FARM_MODELS[name])
        else:
            parts = flag(name[5:]) if name.startswith("flag_") else globals()[name]()
            build(name, parts, False, OUT, 1024 if name.startswith("flag_") else 2048)
