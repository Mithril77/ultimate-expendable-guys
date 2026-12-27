"""Builds cosmetics for the female base body: content/cosmetics_female/<id>/<id>.glb, with their textures.

Run after editing, or after changing her body: python tools/build_cosmetics_female.py [id ...]
A set of its own, apart from the male's. Works like build_cosmetics.py.
"""
import math
import sys

import build_character_female as female  # First: it reshapes the body that build_cosmetics.py works on.
import build_cosmetics as cosmetics
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

body = female.base
body.verts = female.upright_verts  # Everything here is laid out on the upright body, and moved with her head at the end.
PLACE = Vector((0, female.FORWARD, female.LONGER))
cosmetics.COSMETICS = cosmetics.COSMETICS.with_name("cosmetics_female")
# Dark to light: chestnut, then black, blonde and red.
cosmetics.HAIR = ["321c15", "48291d", "613a29", "7c4f38"]
OTHER_HAIR = [["131014", "1e1a20", "2b262e", "3d3741"], ["6b4f30", "8d6e43", "ae8d59", "c9ab76"], ["451611", "651f18", "872f22", "a6452f"]]
cosmetics.COLORS = {name: ("HAIR", OTHER_HAIR) for name in ("shaved", "bob", "half_up", "braided_bun", "viking_braids")}
# Clothes: the cloth, then the leather or felt over it, then the sash. The skirt and the bodice match in every colour.
CREAM, MOSS, RUSSET = ["5f5444", "80735e", "a09480", "b9ad95", "c8bda5", "d6ccb6"], ["2d2b1f", "3e3c2a", "4f4c36", "5b583e", "67644a", "747154"], ["301f17", "422b20", "543729", "653f2e", "744a38", "845844"]
cosmetics.SKIRT = CREAM
cosmetics.BODICE = CREAM + ["1d1614", "2a201d", "382b27", "473832", "5a4841"] + ["131a10", "1f2a18", "2e3d22", "40522e", "8a5a2c"]
cosmetics.COLORS |= {
    "ragged_skirt": ("SKIRT", [MOSS, RUSSET]),
    "laced_bodice": ("BODICE", [MOSS + ["19110c", "271a12", "38261a", "4a3323", "604430"] + ["2a100c", "431a13", "5e271b", "783625", "b08a4a"],
                                RUSSET + ["0f0e10", "18171a", "232226", "302e33", "424046"] + ["3a2a10", "574019", "765925", "937234", "4a1f16"]]),
}
# The shirt, then its print. The pants, then the sneakers from dark to light, then their soles.
cosmetics.TEE = ["6f6854", "8b836c", "a19982", "b0a890", "bcb59e", "c9c3ae"] + ["1f1d1c"]
cosmetics.CARGOS = ["4a3d27", "655537", "806d49", "927e57", "a08c63", "b09d75"] + ["0d0d0f", "19191c", "26262a", "38383e", "55555c"] + ["1a1a1d", "2c2c30", "3f3f45"]
cosmetics.COLORS |= {
    "baby_tee": ("TEE", [["0e0e10", "161619", "1f1f23", "28282d", "313137", "3d3d44"] + ["b9b3a4"], ["5c3335", "774547", "905859", "a06868", "ad7877", "bb8a87"] + ["ded2c2"]]),  # Black, dusty rose.
    "baggy_cargos": ("CARGOS", [["131316", "1d1d21", "29292e", "34343a", "3e3e45", "4c4c54"] + ["6b675e", "8f8a7e", "aca698", "c2bcad", "d8d2c4"] + ["8a857a", "bdb7a9", "d5cfc1"],
                                ["23271a", "333925", "444b32", "50583b", "5b6445", "6b7453"] + ["2b1d15", "3f2c20", "543c2c", "6b4f3b", "87684f"] + ["8f8468", "b9ad8d", "cdc2a3"]]),  # Charcoal with pale sneakers, olive with brown ones.
}
BOOTS = ["120d0c", "1f1816", "2d2421", "3c312d", "524540"]
CLOTHES = ["laced_bodice", "ragged_skirt", "baby_tee", "baggy_cargos"]  # Laid out on her finished body instead of the upright one.
SILVER = ["5d626c", "959aa3", "cfd2d5"]

HANG = 1000  # Added to a height, to tell it from an angle.
MIDDLE = Vector((0, -.044, 1.585))  # Of the skull.
ears = {i for name, i in body.points.items() if name.startswith("ear")}
skull = BVHTree.FromPolygons(body.verts, [f for f in body.faces if all(set(body.weights[v]) == {"head"} for v in f) and not ears & set(f)])


def sheet(columns, locks, loose=.088):
    """Hair as one sheet from the crown down the outside, round the ends and back up underneath.

    columns: degrees round the head, 90 at the front to -90 at the back. locks: for each, its points from
    the crown to the inside, as (degrees above level, thickness), or (HANG + height, thickness) for the parts below the ears,
    which hang at least this far from the middle.
    """
    def spot(turn, down, thick):
        round_ = Vector((math.cos(math.radians(turn)) if abs(turn) != 90 else 0, math.sin(math.radians(turn)), 0))
        beside = Vector((1e-4, 0, 0))  # Only her right half is here, and a ray along the edge would miss.
        if down < HANG / 2:
            way = (round_ * math.cos(math.radians(down)) + Vector((0, 0, math.sin(math.radians(down))))).normalized() if down < 90 else Vector((0, 0, 1))
            return MIDDLE + way * (skull.ray_cast(MIDDLE + beside, way)[3] + thick)
        start = Vector((0, MIDDLE.y, down - HANG))
        far = skull.ray_cast(start + beside, round_)[3] or 0
        return start + round_ * (max(far, loose) + thick)  # Below the ears it hangs, and doesn't follow the neck.

    points, grid = [], []
    for row in zip(*locks):
        line = []
        for turn, (down, thick) in zip(columns, row):
            if down == 90 and line:
                line.append(line[0])
                continue
            line.append(len(points))
            points.append(spot(turn, down, thick))
        grid.append(line)
    polygons = []
    for high, low in zip(grid, grid[1:]):
        for a in range(len(columns) - 1):
            f = list(dict.fromkeys((high[a], high[a + 1], low[a + 1], low[a])))
            if len(f) == 4:  # Split so that it bulges. Dents would make it look crumpled.
                q = [points[v] for v in f]
                f = f[1:] + f[:1] if ((q[0] + q[2]) / 2 - MIDDLE).length < ((q[1] + q[3]) / 2 - MIDDLE).length else f
                polygons += [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
            else:
                polygons.append(tuple(f))
    return points, polygons


def tube(points, polygons, rings, cap=False):
    """Joins rings of points, and returns the middles of the new polygons. A ring that starts on her middle line is only
    its right half."""
    rows = [[points.append(Vector(p)) or len(points) - 1 for p in ring] for ring in rings]
    closed = abs(rings[0][0][0]) > 1e-6 or abs(rings[-1][0][0]) > 1e-6 or len({round(p[0], 6) for p in rings[0]}) == 1
    faces = [((high[k], high[(k + 1) % len(high)], low[(k + 1) % len(low)], low[k]), high + low)
             for high, low in zip(rows, rows[1:]) for k in range(len(high) - (not closed))]
    if cap:
        faces.append((tuple(rows[-1]), rows[-2] + rows[-1]))
    middles = []
    for f, inside in faces:
        q, core = [points[v] for v in f], sum((points[v] for v in inside), Vector()) / len(inside)
        if not closed:
            core.x = 0
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector())
        middles.append(sum(q, Vector()) / len(q))
        polygons.append(f if normal.dot(middles[-1] - core) > 0 else f[::-1])
    return middles


def under_hat(points):
    """Where the points of any thick hair go under a hat. Presses it between her head and the inside of the bucket, which is
    the tightest hat there is, and keeps what lies on top on top. Below the rim it comes out again."""
    SIZE, OFF = female.HEAD, Vector((0, -.035, .001)) - PLACE  # From his head, which hats are made for, to hers. As TO_HER_HEAD in cosmetic_def.gd.
    rim, tip = Vector((0, .012, 1.664)) * SIZE + OFF, math.radians(7)
    up = Vector((0, math.sin(tip), math.cos(tip)))
    beside = Vector((1e-4, 0, 0))
    press = lambda t: t / (1 + t ** 1.5) ** (1 / 1.5)  # Never quite gets to 1.
    top, lid = skull.ray_cast(rim + beside, up)[3], .163 * SIZE
    pressed = []
    for p in points:
        p = Vector(p)
        height = (p - rim).dot(up)
        out = p - rim - up * height
        if height > top:
            height = top + (lid - top) * press((height - top) / (lid - top))
        h = height / SIZE
        room = ((.1335 - .0912 * max(h, 0)) * .966 - .006 + max(-.015 - h, 0) * 1.2) * SIZE
        if out.length > 1e-6 and h > -.12:
            way = Vector((abs(out.x), out.y, out.z)).normalized()
            skin = min(skull.ray_cast(rim + up * height + beside, way)[3] or 0, room - .004)
            if out.length > skin:
                out *= (skin + (room - skin) * press((out.length - skin) / (room - skin))) / out.length
        pressed.append(rim + up * height + out)
    return pressed


# --- Cosmetics -----------------------------------------------------------------------


def shaved():
    """The default: stubble where the hair would grow, thinning out along the hairline.
    A thin copy of the skull's own polygons, so that no skin pokes through. Past the hairline it is painted as skin."""
    # How low the hair grows, by degrees round the head as in sheet().
    turns = [-90, -60, -42, -22, -14, 12, 18, 30, 38, 47, 60, 90]
    lows = [1.478, 1.480, 1.492, 1.535, 1.582, 1.584, 1.545, 1.545, 1.578, 1.594, 1.613, 1.627]
    round_ = lambda p: math.degrees(math.atan2(p.y - MIDDLE.y, max(p.x, 0)))
    scalp = [f for f in body.faces if all(set(body.weights[v]) == {"head"} for v in f) and not ears & set(f)
             and any(body.verts[v].z > np.interp(round_(body.verts[v]), turns, lows) - .004 for v in f) and all(body.verts[v].z > 1.45 for v in f)
             and max(body.verts[v].z for v in f) > (1.6 if sum(body.verts[v].y for v in f) / len(f) > .015 else 0)]
    spots = [v.copy() for v in body.verts]

    def cut(f):
        """The part of a polygon of the forehead or temple above a line just below the hairline, so that it covers no face paint."""
        level = lambda v: spots[v].z - np.interp(round_(spots[v]), (30, 47, 60, 90), (1.538, 1.588, 1.607, 1.621))
        if min(round_(spots[v]) for v in f) < -20 or all(level(v) > 0 for v in f):
            return f
        kept = []
        for a, b in zip(f, f[1:] + f[:1]):
            if level(a) > 0:
                kept.append(a)
            if (level(a) > 0) != (level(b) > 0):
                key = frozenset((a, b))
                if key not in cuts:
                    cuts[key] = len(spots)
                    low, high = sorted((a, b), key=level)
                    share = 0, 1
                    for _ in range(20):  # The line bends, so search for where it crosses the edge.
                        spots.append(spots[low].lerp(spots[high], sum(share) / 2))
                        share = (share[0], sum(share) / 2) if level(len(spots) - 1) > 0 else (sum(share) / 2, share[1])
                        place = spots.pop()
                    spots.append(place)
                kept.append(cuts[key])
        return tuple(kept)
    cuts = {}
    scalp = [f for f in map(cut, scalp) if len(f) > 2]
    used = sorted({v for f in scalp for v in f})
    facing, uses, polygons = {v: Vector() for v in used}, {}, []
    for f in scalp:
        q = [spots[v] for v in f]
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
        if normal.dot(sum(q, Vector()) / len(q) - MIDDLE) < 0:
            f, normal = f[::-1], -normal
        polygons.append(tuple(used.index(v) for v in f))
        for a, b in zip(f, f[1:] + f[:1]):
            facing[a] += normal
            uses[frozenset((a, b))] = uses.get(frozenset((a, b)), 0) + 1
    rim = {v for edge, count in uses.items() if count == 1 and any(spots[v].x > 1e-6 for v in edge) for v in edge}
    points = []
    for v in used:  # The rim lies almost on the skin, so there is no step.
        out = Vector((0 if spots[v].x < 1e-6 else facing[v].x, facing[v].y, facing[v].z)).normalized()
        points.append(spots[v] + out * ((.0015 if spots[v].z > 1.52 else 0) if v in rim else .0055))
    # A bent polygon folds in or out as it likes, and not the same on both sides of the head. These always fold out.
    folded = []
    for f in polygons:
        q = [points[v] for v in f]
        heart = sum(q, Vector()) / len(q)
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
        if len(f) == 4:
            f = f[1:] + f[:1] if ((q[0] + q[2]) / 2 - heart).dot(normal) < ((q[1] + q[3]) / 2 - heart).dot(normal) else f
            folded += [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
        elif len(f) > 4:
            points.append(heart + normal * max((p - heart).dot(normal) for p in q))
            folded += [(a, b, len(points) - 1) for a, b in zip(f, f[1:] + f[:1])]
        else:
            folded.append(f)
    polygons = folded

    def paint(p, n, soft, _):
        turn = np.degrees(np.arctan2(p[:, 1] - MIDDLE.y, np.abs(p[:, 0])))
        inside = p[:, 2] - np.interp(turn, turns, lows)
        bare = np.array(cosmetics.rgb(cosmetics.SKIN[3]))
        return np.where((inside < 0)[:, None], bare, cosmetics.stubbled(p, .14 + .32 * np.clip(inside / .022, 0, 1), .9))

    return points, polygons, paint


def bob():
    """A chin-length wavy bob, swept over from a parting on her right, with more hair on her left.
    One sheet like the wolf cut's, but all the way round, as it is not the same on both sides."""
    def around(turn, down, off):
        """A spot off the head: 90 degrees is ahead, 0 her right, 180 her left, -90 or 270 behind. Then as in sheet()."""
        way = Vector((math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0))
        start = MIDDLE.copy()
        if down < HANG / 2:
            way = way * math.cos(math.radians(down)) + Vector((0, 0, math.sin(math.radians(down))))
        else:
            start.z = down - HANG
        far = skull.ray_cast(start + Vector((1e-4, 0, 0)), Vector((abs(way.x), way.y, way.z)))[3] or 0
        return start + way * (max(far, .088 if down > HANG / 2 else 0) + off)

    front, crown = Vector((.024, .098, .045)), Vector((.012, -.034, .120))  # The ends of the parting, from the middle of the head.
    COUNT, ROWS = 27, 10
    grid, points = [], []
    for i in range(-1, COUNT + 1):
        edge = i in (-1, COUNT)  # An extra column at each end turns in to the skin beside the face.
        n = min(max(i, 0), COUNT - 1)
        to = 46 - 268 * n / (COUNT - 1)  # From beside her right eye, round the back, to beside her left.
        left = to < -90
        along = min(1, (COUNT - 1 - n if left else n) / 9)  # The same spots from both sides, so the parting closes.
        root = front.lerp(crown, along)
        ear = Vector((math.cos(math.radians(to)) * .99, math.sin(math.radians(to)) * .99, .14))
        full = 1.16 if left else 1
        # Every other column stands out, some more than others, which makes the locks.
        ridge = (1 if n % 2 else -1) * (.75 + .45 * math.sin(n * 2.4))
        end = 1.446 + .010 * math.sin(n * 1.7) - .009 * ridge + (.016 if n in (0, COUNT - 1) else 0) - (.006 if left else 0)
        line = []
        for row, (share, down, off, stand) in enumerate((
                (0, None, .003 + .019 * min(1, along * 2.5), 0), (.36, None, .032, .002), (.72, None, .038, .004), (1, 8, .034, .005),
                (1, HANG + 1.548, .033, .006), (1, HANG + 1.512, .036, .007), (1, HANG + 1.478, .036, .008), (1, HANG + end, .032, .012),
                (1, HANG + end + .007, .010, .004), (1, HANG + 1.520, -.003, 0))):
            # Waves run down the hair, in and out and from side to side, a little later on each lock.
            swing = min(1, row / 3) * (row < 8)
            wave = math.sin(row * 1.75 + n * .33)
            turn = to
            if down is None:  # Combed straight from the parting to the side.
                fold = max(0, 1 - (COUNT - 1 - n) / 4)  # On her left it crosses the middle and the corner of the forehead, and folds there.
                way = root.normalized().lerp(ear.normalized(), share + (0, -.18, -.27)[row] * fold)
                turn, down = math.degrees(math.atan2(way.y, way.x)), math.degrees(math.asin(way.normalized().z))
            turn += 5.5 * swing * math.cos(row * 1.75 + n * .33)
            away = off * (full if 0 < row < 8 else 1) + stand * ridge + .0075 * wave * swing
            if n in (0, COUNT - 1) and row:  # Beside the forehead it grows out of the skin as a wedge.
                away *= (.22, .28, .45)[row - 1] if row < 4 else .72
            elif n in (1, COUNT - 2) and 0 < row < 4:
                away *= (.62, .68, .82)[row - 1]
            if edge and row:
                turn, away = turn + (-2 if i < 0 else 2), -.012 if row > 3 else -.002
            line.append(len(points))
            points.append(around(turn, down, away))
        grid.append(line)
    polygons = []
    for right, other in zip(grid, grid[1:]):
        for k in range(ROWS - 1):
            f = [right[k], other[k], other[k + 1], right[k + 1]]
            q = [points[v] for v in f]
            f = f[1:] + f[:1] if ((q[0] + q[2]) / 2 - MIDDLE).length < ((q[1] + q[3]) / 2 - MIDDLE).length else f
            for three in ((f[0], f[1], f[2]), (f[0], f[2], f[3])):
                q = [points[v] for v in three]
                if (q[1] - q[0]).cross(q[2] - q[0]).length > 1e-9:
                    polygons.append(three)

    # Where every spot of the sheet lies on it: across, in columns, and down, in rows.
    spread = np.array([[list(points[v]) for v in line] for line in grid])
    STEPS = 5
    places = []
    for c in range((len(grid) - 1) * STEPS + 1):
        for d in range((ROWS - 1) * STEPS + 1):
            u, v = c / STEPS, d / STEPS
            i, k = min(int(u), len(grid) - 2), min(int(v), ROWS - 2)
            x, y = u - i, v - k
            places.append((spread[i, k] * (1 - x) * (1 - y) + spread[i + 1, k] * x * (1 - y) + spread[i, k + 1] * (1 - x) * y + spread[i + 1, k + 1] * x * y, u, v))
    tree = KDTree(len(places))
    for number, (spot, _, _) in enumerate(places):
        tree.insert(spot, number)
    tree.balance()

    def paint(p, n, soft, _):
        # Strands follow the waves down the sheet: dark by the parting and in the dips, shining over the bend, lighter at the tips.
        near = [places[tree.find(spot)[1]] for spot in p]
        u, v = np.array([place[1] for place in near]), np.array([place[2] for place in near])
        chance = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
        strand = np.floor(u * 2.5)
        tone = 1 + (chance(strand, 1) > .64).astype(int) - (chance(strand, 2) > .84)
        tone += (v > 1.7 + .5 * chance(strand, 3)) & (v < 2.7 + .6 * chance(strand, 4)) & (chance(strand, 8) > .2)
        tone += (v > 5.2 + 1.2 * chance(strand, 5)) & (chance(strand, 7) > .35)
        tone -= v < .30 + .35 * chance(strand, 6)
        return cosmetics.dye(cosmetics.HAIR, np.where(v > 7.4, 0, np.clip(tone, 0, 3)))

    return points, polygons, paint, [False] * len(polygons), None, None, None, None, False


def long_locks(add, coil=1, lengths=(1.065, 1.085, 1.130)):
    """Five locks down the back, in two parts each, so that they swing. Returns where each part is hinged."""
    hinges = {}
    for number, (x, end) in enumerate(zip((0, .050, .094), lengths)):
        top, middle = 1.500, 1.300
        for lower in (False, True):
            start, stop = (middle + .012, end) if lower else (top, middle)
            wide = (.036, .040, .034, .015) if lower else (.026, .036, .040, .037)
            rings = []
            for k, w in enumerate(wide):
                z = start + (stop - start) * k / 3
                tucked = number == 2 and not lower and k == 0  # Under the rest, or its top sticks out beside the head.
                w *= .4 if tucked else 1
                turn = z * 32 + number * 2.3  # Each lock coils its own way.
                at = Vector((x * (.55 if tucked else .86 + .5 * (top - z)) + (.017 * coil * math.sin(turn) if number else 0), float(np.interp(z, (1.10, 1.33, 1.44, 1.50), (-.134, -.146, -.126, -.106))) + .010 * coil * math.cos(turn) - (.004 if number == 1 else 0), z))
                if number:
                    rings.append([at + Vector((math.cos(turn * .5 + a) * w, math.sin(turn * .5 + a) * w * .62, 0)) for a in (0, math.pi / 2, math.pi, math.pi * 1.5)])
                else:
                    rings.append([at + Vector((0, w * .6, 0)), at + Vector((w, 0, 0)), at + Vector((0, -w * .6, 0))])
            add(rings, (number, lower), cap=True)
            hinges[number, lower] = Vector((x, -.106 if not lower else -.142, start))
    return hinges


def swinging(owner, spots, hinges):
    """The parts that swing, for build(). owner tells which part a polygon belongs to, and spots where its middle is."""
    centres = np.array(spots)
    part_at = lambda at: owner[int(np.argmin(np.linalg.norm(centres - [abs(at.x), at.y, at.z], axis=1)))]
    dangles = []
    for number in sorted({number for number, _ in hinges}):
        name = f"curl_{number}" if number < 3 else "braid"
        for title, s in (("curl", 0),) if number == 0 else ((name + "_r", 1), (name + "_l", -1)):
            for lower in (False, True):
                if at := hinges.get((number, lower)):
                    dangles.append((title + "_end" * lower, lambda here, own=(number, lower), s=s: part_at(here) == own and here.x * s >= 0,
                                    Vector((at.x * s, at.y, at.z)), title if lower else None))
    return dangles


def half_up():
    """Swept back off the face into a twist from temple to temple, with long loose curls down the back.
    The curls are five locks of two lengths, each hinged at its top so that it swings: see half_up.tscn."""
    columns = [90, 74, 60, 48, 36, 20, 2, -18, -42, -66, -90]
    ends = [1.627, 1.625, 1.611, 1.592, 1.568, 1.526, 1.492, 1.446, 1.452, 1.424, 1.436]
    locks = []
    for i, end in enumerate(ends):
        wave = .002 if i % 2 else -.002
        if end > 1.56:
            low = math.degrees(math.atan2(end - MIDDLE.z, .112))
            angle = lambda share: 62 + (low - 62) * share
            locks.append([(90, .032), (62, .027), (angle(.45), .020 + wave), (angle(.72), .0125 + wave * .5), (angle(.90), .0055), (low, .0024), (low - 1, -.006)])  # It grows out of the skin as a wedge. The edge itself lies just above, as the skin folds differently on each side.
        else:
            locks.append([(90, .032), (62, .031), (34, .030 + wave), (8, .025 - wave * 2), (HANG + (1.560 + end) / 2, .031 + wave * 3), (HANG + end, .032 - wave * 2.5), (HANG + end + .012, .004)])
    points, polygons = sheet(columns, locks)
    loose, owner, spots = [False] * len(polygons), {}, []

    def add(rings, part=None, cap=False):
        middles = tube(points, polygons, rings, cap)
        loose.extend([part is not None] * len(middles))
        if part is not None:
            owner.update({len(spots) + i: part for i in range(len(middles))})
            spots.extend(middles)

    # The twist: a rope lying on the hair, thick and thin by turns, dipping a little to the middle of the back.
    path = []
    for step in range(9):
        turn, height = 34 - 124 * step / 8, 1.618 - .050 * (step / 8) ** 1.5
        round_ = Vector((0 if step == 8 else math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0))
        start = Vector((1e-4, MIDDLE.y, height))
        path.append((Vector((0, MIDDLE.y, height)) + round_ * (skull.ray_cast(start, round_)[3] + .018 + .010 * min(1, step / 3)), round_))
    rings = []
    for step, (at, out) in enumerate(path):
        thick = (.004, .010, .010, .017, .013, .021, .015, .024, .018)[step]
        rings.append([at + out * thick * .7, at + Vector((0, 0, thick)), at - out * thick, at - Vector((0, 0, thick))])
    add(rings)

    # A curl in front of each ear.
    add([[(.078 + .006 * math.sin(k * 1.9) + dx * w, .026 + .006 * math.cos(k * 1.9) + dy * w, 1.606 - .038 * k) for dx, dy in ((1, 0), (-.4, .9), (-.5, -.8))]
          for k, w in enumerate((.004, .009, .010, .009, .002))])

    dangles = swinging(owner, spots, long_locks(add))
    rope = np.array([at for at, _ in path])

    def paint(p, n, soft, swings):
        here = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
        side, ahead, z = here.T
        column, row = np.floor(side * cosmetics.DENSITY + .5), np.floor(z * cosmetics.DENSITY + .5)
        chance = lambda lock, seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
        turn = np.arctan2(ahead - MIDDLE.y, side)
        dip = 1.618 - .050 * np.clip((math.radians(34) - turn) / math.radians(124), 0, 1) ** 1.5
        # Above the twist the strands run back to it.
        lock = np.floor(np.arctan2(z - 1.555, side) * .11 * cosmetics.DENSITY / 1.5)
        tone = 1 + (chance(lock, 1) > .55).astype(int) - (chance(lock, 2) > .74) + ((z > 1.640) & (z < 1.668) & (chance(lock, 3) > .3))
        # The twist: slanting strands.
        near = np.linalg.norm(here[:, None] - rope[None], axis=2).min(1)
        twist = ~swings & (near < .024) & (np.abs(z - dip) < .020) & (np.abs(turn) < 9)
        along = np.floor((-turn * .115 + (z - dip) * .9) * cosmetics.DENSITY)
        tone = np.where(twist, np.choose(np.mod(along, 5).astype(int), [0, 2, 3, 2, 1]), tone)
        # Below it and in the curls: wavy strands, shining where they turn outwards.
        around = np.where(swings, side, (turn + np.pi / 2) * .115)  # From the middle of the back, so the waves run on from the hair above.
        strand = np.floor((around + .013 * np.sin(z * 34 + 2)) * cosmetics.DENSITY / 1.7 + (p[:, 0] < 0) * 40)
        shine = np.sin(z * 34 + 2 + chance(strand, 5) * 1.5) > .55
        falling = 1 + (chance(strand, 6) > .60).astype(int) - (chance(strand, 7) > .72) + (shine & (chance(strand, 8) > .3)) - (swings & (n[:, 1] > .35))
        tone = np.where(swings | (~twist & (z <= dip)), falling, tone)
        out = n[:, 0] * np.sign(p[:, 0]) * np.cos(turn) + n[:, 1] * np.sin(turn) + .6 * n[:, 2]
        return cosmetics.dye(cosmetics.HAIR, np.where(~swings & ~twist & (out < -.1), 0, np.clip(tone, 0, 3)))

    return points, polygons, paint, loose, None, None, dangles


def plait(points, polygons, path, wide, long, strands):
    """A braid along a path of (place, which way is out): strands that slant in to the middle from either side by turns.
    Adds (the two ends of its ridge, way out, how wide) for each strand to strands, for painting."""
    lengths = [0]
    for (a, _), (b, _) in zip(path, path[1:]):
        lengths.append(lengths[-1] + (b - a).length)

    def at(t, over, off):
        """A spot this far along, this far to the side, this far out."""
        t = min(max(t, 0), lengths[-1])
        k = next(k for k in range(len(path) - 1) if t <= lengths[k + 1] + 1e-9)
        share = (t - lengths[k]) / (lengths[k + 1] - lengths[k])
        ahead = (path[k + 1][0] - path[k][0]).normalized()
        out = path[k][1].lerp(path[k + 1][1], share)
        out = (out - ahead * out.dot(ahead)).normalized()
        spot = path[k][0].lerp(path[k + 1][0], share) + ahead.cross(out) * over + out * off
        return Vector((max(spot.x, 0), spot.y, spot.z)), out

    for number in range(-1, max(1, round(lengths[-1] / long * 2 - 1))):
        s, t = 1 if number % 2 else -1, number * long / 2
        if t + .8 * long < 0:
            continue
        # Four corners lying on the head, and a ridge along the middle, so that each is a rounded roll.
        outline = ((-.20, .66, 0), (.42, 1.08, -.1), (1.18, .16, .05), (.46, -.30, .05), (.16, .56, .42), (.76, .22, .46))
        first = len(points)
        points += [at(t + along * long, s * over * wide, off * wide)[0] for along, over, off in outline]
        top, out = at(t + .46 * long, s * .39 * wide, .44 * wide)
        strands.append((points[first + 4], points[first + 5], out, wide))
        for f in ((0, 1, 4), (1, 5, 4), (1, 2, 5), (2, 3, 5), (3, 4, 5), (3, 0, 4)):
            f = tuple(first + k for k in f)
            q = [points[v] for v in f]
            normal = (q[1] - q[0]).cross(q[2] - q[0])
            if normal.length > 1e-9:
                polygons.append(f if normal.dot(out) > 0 else f[::-1])


def braided_bun():
    """Smoothed back, with a braid from each temple running into a low bun of braids at the nape, and a silver pin over it."""
    columns = [90, 74, 60, 47, 30, 10, -12, -32, -56, -90]
    ends = [1.627, 1.625, 1.611, 1.592, 1.584, 1.578, 1.560, 1.505, 1.480, 1.476]
    locks = []
    for i, end in enumerate(ends):
        wave = .0015 if i % 2 else -.0015
        if end > 1.54:
            low = math.degrees(math.atan2(end - MIDDLE.z, .105))
            angle = lambda share: 62 + (low - 62) * share
            locks.append([(90, .028), (62, .024), (angle(.38), .020 + wave), (angle(.68), .0125 + wave * .5), (angle(.88), .0055), (low, .0024), (low - 1, -.006)])
        else:
            locks.append([(90, .028), (62, .026), (34, .025 + wave), (4, .020 + wave), (HANG + 1.535, .015), (HANG + end + .010, .006), (HANG + end, -.003)])
    points, polygons = sheet(columns, locks, 0)
    plain = len(polygons)

    def on_head(turn, height, off):
        round_ = Vector((0 if turn == -90 else math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0))
        start = Vector((0, MIDDLE.y, height))
        return start + round_ * (skull.ray_cast(start + Vector((1e-4, 0, 0)), round_)[3] + off), round_

    # The bun: a dark lump with three braids laid across it, one above the other.
    heart, ring = Vector((0, -.106, 1.500)), []
    for size, back in ((1, -.026), (.80, .036)):
        ring.append([len(points) + k for k in range(5)])
        points += [heart + Vector((math.cos(math.radians(90 - 45 * k)) * .080 * size if k in (1, 2, 3) else 0, -back, math.sin(math.radians(90 - 45 * k)) * .066 * size)) for k in range(5)]
    points.append(heart + Vector((0, -.052, 0)))
    for k in range(4):
        for f in ((ring[0][k], ring[0][k + 1], ring[1][k + 1], ring[1][k]), (ring[1][k], ring[1][k + 1], len(points) - 1)):
            q = [points[v] for v in f]
            polygons.append(f if (q[1] - q[0]).cross(q[2] - q[0]).dot(sum(q, Vector()) / len(q) - heart) > 0 else f[::-1])
    strands = []
    for z, back, wide, up in ((1.546, -.144, .070, .4), (1.503, -.159, .080, 0), (1.460, -.142, .066, -.5)):
        path = [(Vector((x, back + x * x * 7, z + x * x * 1.6)), Vector((x * 8, -1, up)).normalized()) for x in (0, wide / 3, wide * 2 / 3, wide)]
        plait(points, polygons, path, .0250, .056, strands)
    # From the temple, over the ear and down into the bun.
    sides = [on_head(*at) for at in ((46, 1.617, .003), (34, 1.612, .010), (18, 1.606, .017), (0, 1.598, .019), (-18, 1.582, .021), (-36, 1.562, .021), (-52, 1.545, .014))]
    plait(points, polygons, sides, .0165, .044, strands)
    braids = len(polygons)

    # Loose curls: one in front of the ear and one at the nape.
    for x, y, top, size in ((.079, .022, 1.600, .0075), (.068, -.086, 1.500, .0060)):
        tube(points, polygons, [[(x + .010 * math.sin(k * 2.1) + dx * w * size, y + .008 * math.cos(k * 2.1) + dy * w * size, top - (.030 if y > 0 else .020) * k) for dx, dy in ((1, 0), (-.5, .9), (-.5, -.9))]
                                for k, w in enumerate((.6, 1.1, 1.2, 1.1, .9, .2))])
    curls = len(polygons)

    # The pin: a rod through the hair, and a knot of silver loops on it.
    def pinned(x, z, off):
        start = Vector((x, MIDDLE.y, z))
        return Vector((x, start.y - (skull.ray_cast(start + Vector((1e-4, 0, 0)), Vector((0, -1, 0)))[3] + off), z))
    pin = Vector((0, 0, 1.588))
    tube(points, polygons, [[pinned(x, pin.z + .12 * x, .026) + Vector((0, dy, dz)) * w for dy, dz in ((-.003, 0), (.002, .003), (.002, -.003))]
                            for x, w in ((0, 1), (.045, 1), (.074, .5))], cap=True)
    for x, wide, tall, off, around in ((0, .015, .019, .034, (90, 45, 0, -45, -90)), (.023, .018, .012, .031, (180, 120, 60, 0, -60, -120, -180))):
        first = len(points)  # Loops that overlap: half of the one in the middle, and a whole one beside it.
        for turn in around:
            for size in (1, .58):
                across = math.cos(math.radians(turn)) * wide * size
                points.append(pinned(x + (0 if abs(turn) == 90 else across), pin.z + .004 + math.sin(math.radians(turn)) * tall * size, off))
        for k in range(len(around) - 1):
            f = tuple(first + 2 * k + i for i in (0, 2, 3, 1))
            q = [points[v] for v in f]
            polygons.append(f if (q[1] - q[0]).cross(q[2] - q[0]).y < 0 else f[::-1])
    second = [plain <= i < braids or i >= curls for i in range(len(polygons))]
    starts, stops, ways, wides = (np.array(part) for part in zip(*strands))

    def paint(p, n, soft, braided):
        here = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
        side, ahead, z = here.T
        chance = lambda lock, seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
        # Strands run back over the head and down towards the bun.
        lock = np.floor(np.arctan2(z - 1.530, side) * .11 * cosmetics.DENSITY / 1.5)
        tone = 1 + (chance(lock, 1) > .55).astype(int) - (chance(lock, 2) > .74) + ((z > 1.632) & (z < 1.662) & (chance(lock, 3) > .3))
        turn = np.arctan2(ahead - MIDDLE.y, side)
        out = n[:, 0] * np.sign(p[:, 0]) * np.cos(turn) + n[:, 1] * np.sin(turn) + .6 * n[:, 2]
        tone = np.where(~braided & (out < -.1), 0, tone)
        # Braids: each strand shines along its top and darkens to its edges.
        ridge = stops - starts
        t = np.clip(((here[:, None] - starts) * ridge).sum(2) / (ridge * ridge).sum(1), 0, 1)
        off = here[:, None] - starts - t[..., None] * ridge
        gap = np.linalg.norm(off, axis=2) / wides
        own = gap.argmin(1)
        nearest, deep = gap.min(1), -(off[np.arange(len(p)), own] * ways[own]).sum(1)
        strand = 3 - (nearest > .24) - (nearest > .52) - (nearest > .86)
        tone = np.where(braided, np.where(deep > .60 * wides[own], 0, strand), tone)
        result = cosmetics.dye(cosmetics.HAIR, np.clip(tone, 0, 3))
        # The silver pin, brighter above.
        silver = braided & (z > pin.z - .020) & (z < pin.z + .030) & (side < .080) & (ahead < -.134) & (nearest > 1.05)
        return np.where(silver[:, None], cosmetics.dye(SILVER, 1 + (z > pin.z + .001)), result)

    return points, polygons, paint, second


def viking_braids():
    """Five braids over the scalp from the hairline to the back, long loose hair behind, and a thin braid over each shoulder.
    The loose hair and the thin braids swing: see viking_braids.tscn."""
    columns = [90, 74, 60, 48, 36, 20, 2, -18, -42, -66, -90]
    ends = [1.627, 1.625, 1.611, 1.592, 1.568, 1.526, 1.492, 1.440, 1.446, 1.430, 1.436]
    locks = []
    for i, end in enumerate(ends):
        wave = .002 if i % 2 else -.002
        if end > 1.56:
            low = math.degrees(math.atan2(end - MIDDLE.z, .112))
            angle = lambda share: 62 + (low - 62) * share
            locks.append([(90, .0185), (62, .0195), (angle(.5), .0160 + wave * .5), (angle(.75), .0100), (angle(.91), .0045), (low, .0024), (low - 1, -.006)])
        else:
            locks.append([(90, .0185), (62, .0195), (30, .0185 + wave * .5), (4, .019 - wave * 2), (HANG + (1.550 + end) / 2, .027 + wave * 3), (HANG + end, .030 - wave * 2.5), (HANG + end + .012, .004)])
    points, polygons = sheet(columns, locks)
    loose, owner, spots = [False] * len(polygons), {}, []

    def belongs(middles, part):
        loose.extend([part is not None] * len(middles))
        if part is not None:
            owner.update({len(spots) + i: part for i in range(len(middles))})
            spots.extend(middles)

    add = lambda rings, part=None, cap=False: belongs(tube(points, polygons, rings, cap), part)
    strands = []

    def braid(path, wide, long, part=None):
        first = len(polygons)
        plait(points, polygons, path, wide, long, strands)
        belongs([sum((points[v] for v in f), Vector()) / 3 for f in polygons[first:]], part)

    def over(off, *ways):
        """A path over the head, through where these directions from its middle come out."""
        path = []
        for a, b in zip(ways, ways[1:]):
            for share in (0, .5):
                way = Vector(a).lerp(Vector(b), share).normalized()
                path.append((MIDDLE + way * (skull.ray_cast(MIDDLE + Vector((1e-4, 0, 0)), way)[3] + (off if path else .003)), way))
        return path  # It starts and ends in the hair.

    braid(over(.0165, (0, .080, .073), (0, .048, .098), (0, -.008, .115), (0, -.058, .096), (0, -.094, .052), (0, -.105, .004)), .0200, .054)
    braid(over(.0165, (.041, .072, .058), (.046, .044, .076), (.050, -.006, .086), (.048, -.054, .070), (.040, -.088, .034), (.032, -.100, -.008)), .0170, .050)
    braid(over(.0165, (.072, .050, .030), (.082, .032, .042), (.088, -.008, .040), (.082, -.046, .022), (.068, -.080, -.006), (.058, -.092, -.034)), .0165, .050)
    # A wisp in front of each ear.
    add([[(.080 + .005 * math.sin(k * 1.9) + dx * w, .028 + .006 * math.cos(k * 1.9) + dy * w, 1.602 - .036 * k) for dx, dy in ((1, 0), (-.4, .9), (-.5, -.8))]
          for k, w in enumerate((.004, .008, .009, .008, .002))])
    hinges = long_locks(add, .6, (1.090, 1.110, 1.150))
    # Over the shoulder, from behind the ear down to the chest: seen from all sides, so a lumpy rope with the braid painted on.
    hang = np.array([(.080, -.024, 1.530), (.089, -.006, 1.480), (.093, .030, 1.420), (.085, .070, 1.364), (.078, .090, 1.296)])
    rings = []
    for k in range(10):
        at = Vector([float(np.interp(k / 9, np.linspace(0, 1, 5), hang[:, axis])) for axis in range(3)])
        w = (.007, .014, .011, .014, .011, .0135, .0105, .013, .0085, .0095)[k]
        rings.append([at + Vector(spot) * w for spot in ((1, 0, 0), (0, 1, .4), (-1, 0, 0), (0, -1, -.4))])
    add(rings, (3, False), cap=True)
    hinges[3, False] = Vector(hang[0])
    starts, stops, ways, wides = (np.array(part) for part in zip(*strands))

    def paint(p, n, soft, swings):
        here = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
        side, ahead, z = here.T
        chance = lambda lock, seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
        turn = np.arctan2(ahead - MIDDLE.y, side)
        # Between the braids the hair is combed back, and darker.
        lock = np.floor(np.arctan2(z - 1.525, side) * .11 * cosmetics.DENSITY / 1.5)
        tone = 1 - (chance(lock, 2) > .55).astype(int)
        # Loose hair: wavy strands, shining where they turn outwards.
        around = np.where(swings, side, (turn + np.pi / 2) * .115)
        strand = np.floor((around + .011 * np.sin(z * 30 + 2)) * cosmetics.DENSITY / 1.7 + (p[:, 0] < 0) * 40)
        shine = np.sin(z * 30 + 2 + chance(strand, 5) * 1.5) > .60
        falling = 1 + (chance(strand, 6) > .60).astype(int) - (chance(strand, 7) > .70) + (shine & (chance(strand, 8) > .3)) - (swings & (n[:, 1] > .35))
        tone = np.where(swings | (z < 1.560 + .040 * chance(strand, 9)), falling, tone)
        out = n[:, 0] * np.sign(p[:, 0]) * np.cos(turn) + n[:, 1] * np.sin(turn) + .6 * n[:, 2]
        tone = np.where(~swings & (out < -.1), 0, tone)
        # The braids over the shoulders: strands that slant in to the middle from either side by turns.
        rope = swings & (ahead > -.042)
        off = side - np.interp(-z, -hang[::-1, 2][::-1], hang[:, 0])
        slant = np.mod(np.floor(z * cosmetics.DENSITY + np.abs(np.where(np.abs(n[:, 1]) > .5, off, ahead)) * cosmetics.DENSITY + .5 + 2 * (off > 0)), 4).astype(int)
        tone = np.where(rope, np.choose(slant, [0, 2, 3, 2]) - (z < 1.306), tone)
        # Braids: each strand shines along its top and darkens to its edges. Around them lies a little shade.
        ridge = stops - starts
        t = np.clip(((here[:, None] - starts) * ridge).sum(2) / (ridge * ridge).sum(1), 0, 1)
        off = here[:, None] - starts - t[..., None] * ridge
        gap = np.linalg.norm(off, axis=2) / wides
        own = gap.argmin(1)
        nearest, deep = gap.min(1), -(off[np.arange(len(p)), own] * ways[own]).sum(1) / wides[own]
        tone = np.where((nearest < 1.3) & ~swings, 0, tone)
        tone = np.where((nearest < 1.02) & ~swings, np.where(deep > .46, 0, 3 - (nearest > .24).astype(int) - (nearest > .52) - (nearest > .86)), tone)
        return cosmetics.dye(cosmetics.HAIR, np.clip(tone, 0, 3))

    return points, polygons, paint, loose, None, None, swinging(owner, spots, hinges)


class Cloth:
    """Collects the points and polygons of something she wears on her body. Give only her right half, and then mirror() it."""

    def __init__(self):
        self.points, self.weights, self.sway, self.bones, self.polygons, self.stuff = {}, {}, {}, {}, [], []

    def add(self, name, at, weight, sway=0.0):
        assert name not in self.points, f"two points called {name}"
        self.points[name], self.weights[name], self.sway[name] = Vector(at), body.on_side(weight, "_r"), sway

    def face(self, names, stuff, inside, inwards=False):
        """Faces away from the spot `inside`, or towards it."""
        names = names.split() if isinstance(names, str) else list(names)
        q = [self.points[n] for n in names]
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector())
        if (normal.dot(sum(q, Vector()) / len(q) - Vector(inside)) < 0) != inwards:
            names.reverse()
        self.polygons.append(names)
        self.stuff.append(stuff)

    def strip(self, name, joints, holder="hips"):
        """A strip of bones from the top down, that Drape swings from the hips, or from another bone. If that one is on her right,
        end the name with an r, for mirror()."""
        for k, at in enumerate(joints):
            below = joints[k + 1] if k + 1 < len(joints) else at + (at - joints[k - 1]) * .2
            self.bones[f"{name}_{k}"] = (f"{name}_{k - 1}" if k else holder, at, below)

    def clear(self, stuff, low, high, margin=.005):
        """Moves this stuff out until her skin between these heights is this far under it, wherever it covers her."""
        body.build()
        skin = []
        for part in [o for o in female.base.bpy.data.objects if o.type == "MESH"]:
            for polygon in part.data.polygons:
                q = [part.data.vertices[v].co.copy() for v in polygon.vertices]
                if min(p.x for p in q) > -1e-5 and max(p.z for p in q) > low and min(p.z for p in q) < high:
                    middle = sum(q, Vector()) / len(q)
                    skin += [(at, polygon.normal.copy()) for a, b in zip(q, q[1:] + q[:1]) for at in (a.lerp(middle, .02), a.lerp(b, .5).lerp(middle, .02), a.lerp(middle, .5))] + [(middle, polygon.normal.copy())]
        own, deep = [f for f, of in zip(self.polygons, self.stuff) if of == stuff], .025
        order = {n: i for i, n in enumerate(self.points)}
        for _ in range(40):
            tree = BVHTree.FromPolygons(list(self.points.values()), [[order[n] for n in f] for f in own])
            moves = {}
            for at, way in skin:
                _, facing, index, far = tree.ray_cast(at - way * deep, way, deep + margin)
                if index is not None and facing.dot(way) > .2 and far < deep + margin - 1e-4:
                    for n in own[index]:
                        if far < moves.get(n, (9,))[0]:
                            moves[n] = far, way
            for n, (far, way) in moves.items():
                x = self.points[n].x
                self.points[n] += way * (deep + margin - far) * .6
                self.points[n].x = 0 if x == 0 else max(self.points[n].x, .001)
            if not moves:
                return
        print(f"still {len(moves)} points too close to her skin")

    def mirror(self):
        other = {n: n if abs(p.x) < 1e-5 else n + "*" for n, p in self.points.items()}
        left = lambda bone: bone.replace("r_", "l_") if bone in self.bones else bone[:-2] + "_l" if bone.endswith("_r") else bone
        for n, twin in other.items():
            if twin != n:
                x, y, z = self.points[n]
                self.points[twin], self.sway[twin] = Vector((-x, y, z)), self.sway[n]
                self.weights[twin] = {left(bone): w for bone, w in self.weights[n].items()}
        self.polygons += [[other[n] for n in reversed(f)] for f in self.polygons]
        self.stuff += self.stuff
        self.bones |= {left(bone): (left(parent), *(Vector((-x, y, z)) for x, y, z in ends)) for bone, (parent, *ends) in self.bones.items()}

    def result(self, paint):
        """What build() needs. paint also gets what each spot is made of."""
        order = {n: i for i, n in enumerate(self.points)}
        points, polygons = list(self.points.values()), [tuple(order[n] for n in f) for f in self.polygons]
        tree, stuff = BVHTree.FromPolygons(points, polygons), np.array(self.stuff)

        def painted(p, n, soft, _):
            def under(at, way):  # Where polygons cross, the one that faces the right way.
                return min(tree.find_nearest_range(Vector(at), .004) or [tree.find_nearest(Vector(at))], key=lambda hit: (round(1 - hit[1].dot(Vector(way)), 3) > .002, hit[3]))[2]

            return paint(p, n, stuff[[under(at, way) for at, way in zip(p, n)]])

        return points, polygons, painted, [False] * len(polygons), list(self.weights.values()), None, None, None, False, list(self.sway.values()), self.bones


# The polygons of a top from the neck to under the bust, for points with these names.
CHEST = """
neck0 neck1 top1 top0
neck1 neck2 top2 top1
neck2 top3 top2
neck2 arm1p top3
neck2 neck3 arm1p
neck3 arm0q arm1p
neck3 neck4 arm0r arm0q
neck4 arm0s arm0r
neck4 neck5 arm0t arm0s
neck5 neck6 back7 back6
neck5 back6 arm0t
arm0t back6 arm1t
top0 top1 bust1 bust0
top1 top2 bust2 bust1
top2 top3 bust3 bust2
top3 arm1p arm2p bust3
arm1t back6 blade6 arm2t
back6 back7 blade7 blade6
bust0 bust1 low1 low0
bust1 bust2 low2 low1
bust2 bust3 low3 low2
bust3 arm2p low4 low3
arm2p arm2v low4
arm2v arm2t low5 low4
arm2t blade6 low6 low5
blade6 blade7 low7 low6
"""


def laced_bodice():
    """A blouse with a frilled neck and puffed sleeves, a laced bodice over it, and a sash with a long end."""
    cloth = Cloth()
    BLOUSE, VEST, SASH, RIBBON, LINING = range(5)
    skin = lambda name: female.verts[body.points[name]]
    held = lambda name: body.weights[body.points[name]]
    chest = {"chest": 1}

    # The torso in rings, from the front centre round to the back centre.
    def row(name, z, spots, weight):
        for i, (x, y) in enumerate(spots):
            cloth.add(f"{name}{i}", (x, y, z[i] if isinstance(z, tuple) else z), weight[i] if isinstance(weight, list) else weight)

    row("top", 1.318, ((0, .088), (.036, .100), (.070, .104), (.108, .092)), chest)
    row("bust", 1.262, ((0, .122), (.034, .131), (.068, .136), (.129, .100)), chest)
    row("low", 1.222, ((0, .112), (.036, .122), (.070, .125), (.116, .096), (.122, -.004), (.106, -.056), (.066, -.099), (0, -.090)), {"chest": .85, "spine": .15})
    row("rib", 1.170, ((0, .102), (.036, .103), (.068, .099), (.101, .056), (.111, -.007), (.099, -.050), (.056, -.080), (0, -.070)), {"spine": .5, "chest": .5})
    row("waist", 1.100, ((0, .103), (.030, .102), (.056, .096), (.087, .055), (.097, -.006), (.088, -.041), (.050, -.064), (0, -.057)), {"spine": 1})
    row("navel", 1.050, ((0, .112), (.036, .111), (.072, .104), (.106, .058), (.120, -.005), (.106, -.053), (.060, -.084), (0, -.074)), {"spine": .72, "hips": .28})
    row("hip", .992, ((0, .127), (.045, .126), (.090, .119), (.134, .068), (.158, -.005), (.142, -.072), (.080, -.120), (0, -.108)), {"hips": .7, "spine": .3})
    row("hem", (.950, .893, .880, .918, .898, .916, .884, .902), ((0, .138), (.052, .150), (.104, .142), (.158, .084), (.194, -.005), (.174, -.090), (.094, -.154), (0, -.142)),
        [{"hips": 1 - leg, "thigh": leg} for leg in (0, .12, .15, .15, .15, .12, .08, 0)])
    row("tuck", (.972, .930, .920, .950, .935, .950, .920, .935), ((0, .122), (.048, .128), (.092, .122), (.140, .072), (.172, -.005), (.154, -.078), (.084, -.134), (0, -.122)), {"hips": 1})
    cloth.add("back6", (.080, -.130, 1.316), {"chest": .85, "clavicle": .15})
    cloth.add("back7", (0, -.122, 1.312), chest)
    cloth.add("blade6", (.074, -.120, 1.264), {"chest": .9, "clavicle": .1})
    cloth.add("blade7", (0, -.110, 1.264), chest)

    # The shoulders move exactly like her skin.
    for name, out in {"arm0q": (.004, .012, .010), "arm0r": (.004, 0, .014), "arm0s": (.004, -.008, .017), "arm0t": (.002, -.014, .008), "arm1p": (.006, .018, .002), "arm1q": (.012, .018, .006),
                      "arm1r": (.022, 0, .012), "arm1s": (.016, -.014, .008), "arm1t": (.004, -.018, 0), "arm2p": (.010, .016, 0), "arm2t": (.004, -.016, 0), "arm2v": (.004, 0, -.006)}.items():
        cloth.add(name, skin(name) + Vector(out), held(name))
    for i, (at, weight) in enumerate((((0, .064, 1.338), chest), ((.036, .064, 1.346), chest), ((.068, .050, 1.374), chest), ((.086, .020, 1.401), held("clav2")),
                                      ((.090, -.045, 1.427), {"chest": .7, "clavicle": .3}), ((.070, -.104, 1.418), {"chest": .85, "clavicle": .15}), ((0, -.120, 1.392), chest))):
        cloth.add(f"neck{i}", at, weight)
    middle = (.02, -.010, 1.27)
    for line in CHEST.strip().splitlines():
        cloth.face(line, VEST, middle)
    for high, low in zip(("low", "rib", "waist", "navel", "hip"), ("rib", "waist", "navel", "hip", "hem")):
        for i in range(7):
            cloth.face(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", VEST, (0, 0, cloth.points[low + "3"].z))
    for i in range(7):
        cloth.face(f"hem{i} hem{i + 1} tuck{i + 1} tuck{i}", LINING, (0, 0, .93), True)

    # Sleeves: puffed out, more on the outside than against her body, gathered at the wrist and frilled below.
    letters = "pqrstv"

    def ring(name, source, by, towards=None, t=0.0, weight=None, frill=0.0):
        at = {k: skin(source + k).lerp(skin((towards or source) + k), t) for k in letters}
        core = sum(at.values(), Vector()) / 6
        for i, (k, p) in enumerate(at.items()):
            if name + k not in cloth.points:
                way = (p - core).normalized()
                cloth.add(name + k, p + way * (by * (1 if name in ("tie", "wrist") else .72 + .38 * way.x) + frill * (-1) ** i), weight or held(source + k))
        return core

    spine = [sum((skin("arm1" + k) for k in "pqrst"), Vector()) / 5, ring("arm2", "arm2", .030), ring("arm3", "arm3", .032), ring("arm4", "arm4", .034), ring("arm5", "arm5", .042),
             ring("full", "arm5", .052, "arm6", .45, body.FORE), ring("sag", "arm5", .044, "arm6", .74, body.FORE), ring("tie", "arm5", .008, "arm6", .90, {"forearm": .8, "hand": .2}),
             ring("frill", "arm6", .024, "palm", .14, frill=.006), ring("wrist", "arm6", .001, "palm", .04)]
    for line in ("arm1p arm1q arm0q", "arm0q arm1q arm1r arm0r", "arm0r arm1r arm1s arm0s", "arm0s arm1s arm1t arm0t"):
        cloth.face(line, BLOUSE, spine[0] - Vector((.02, 0, .03)))
    for a, b in zip("pqrs", "qrst"):
        cloth.face(f"arm1{a} arm1{b} arm2{b} arm2{a}", BLOUSE, spine[1])
    rows = ["arm2", "arm3", "arm4", "arm5", "full", "sag", "tie", "frill", "wrist"]
    for i, (high, low) in enumerate(zip(rows, rows[1:]), 1):
        for a, b in zip(letters, letters[1:] + letters[:1]):
            cloth.face(f"{high}{a} {high}{b} {low}{b} {low}{a}", LINING if low == "wrist" else BLOUSE, (spine[i] + spine[i + 1]) / 2, low == "wrist")

    # The frill round the neck.
    edge = []
    for i in range(6):
        a, b = f"neck{i}", f"neck{i + 1}"
        for t in (0, .5):
            edge.append((cloth.points[a].lerp(cloth.points[b], t), cloth.weights[a]))
    edge.append((cloth.points["neck6"], cloth.weights["neck6"]))
    for i, (at, weight) in enumerate(edge):
        away = Vector((at.x, at.y + .030, 0)).normalized()
        cloth.add(f"seam{i}", at + away * .002 - Vector((0, 0, .006)), weight)
        cloth.add(f"ruffle{i}", at + away * (.011 if i % 2 else .024) + Vector((0, 0, .015 if i % 2 else .006)), weight, .001)
        cloth.add(f"skin{i}", at - away * .014 + Vector((0, 0, -.004)), weight)
    for i in range(12):
        cloth.face(f"seam{i} seam{i + 1} ruffle{i + 1} ruffle{i}", BLOUSE, edge[i][0] + Vector((0, 0, .1)))
        cloth.face(f"ruffle{i} ruffle{i + 1} skin{i + 1} skin{i}", BLOUSE, edge[i][0] - Vector((0, 0, .1)))

    # The sash.
    for k, (z, out) in enumerate(((1.112, .001), (1.106, .010), (1.078, .015), (1.050, .012), (1.043, .001))):
        for i in range(8):
            high, low = cloth.points[f"waist{i}"], cloth.points[f"navel{i}"]
            at = high.lerp(low, (1.100 - z) / .050)
            away = Vector((at.x, at.y, 0)).normalized() * out
            cloth.add(f"sash{k}_{i}", (at.x + away.x, at.y + away.y, z), {"spine": .85, "hips": .15})
    for k in range(4):
        for i in range(7):
            cloth.face(f"sash{k}_{i} sash{k}_{i + 1} sash{k + 1}_{i + 1} sash{k + 1}_{i}", SASH, (0, 0, 1.078))

    # Half of the bow at the neck: a loop and an end.
    bow = Vector((0, .097, 1.334))
    for name, x, y, z in (("mid0", 0, .003, .005), ("mid1", 0, .003, -.006), ("loop0", .026, .001, .013), ("loop1", .029, .001, -.007), ("loop2", .016, .010, .002),
                          ("end0", .004, .001, -.003), ("end1", .013, .001, -.003), ("end2", .026, .009, -.044), ("end3", .016, .010, -.048)):
        cloth.add(name, bow + Vector((x, y, z)), chest)
    for line in ("mid0 loop0 loop2", "loop0 loop1 loop2", "loop1 mid1 loop2", "mid1 mid0 loop2", "end0 end1 end2 end3"):
        cloth.face(line, RIBBON, (.015, 0, 1.32))
    cloth.mirror()

    # The knot of the sash, on her left, and the end that hangs from it.
    knot = Vector((-.040, .124, 1.076))
    corners = {"n": (0, .002, .020), "e": (.021, 0, .002), "s": (.002, .002, -.020), "w": (-.021, -.003, -.002), "out": (0, .015, 0)}
    for name, at in corners.items():
        cloth.add("knot_" + name, knot + Vector(at), {"spine": .85, "hips": .15})
    for a, b in zip("nesw", "eswn"):
        cloth.face(f"knot_{a} knot_{b} knot_out", SASH, knot - Vector((0, .02, 0)))
    trail = ((1.066, .014, .128, 0, {"spine": .6, "hips": .4}), (.992, .019, .146, .002, {"hips": 1}), (.900, .021, .170, .005, {"trail_0": .5, "trail_1": .5}), (.800, .024, .181, .010, {"trail_1": 1}))
    cloth.strip("trail", [Vector((-.040 - .006 * i, trail[i][2] - .004, trail[i][0])) for i in (1, 2, 3)])
    for i, (z, wide, y, sway, weight) in enumerate(trail):
        x = -.040 - .006 * i
        for side, dx in (("a", wide), ("b", -wide)):
            slant = .012 if i == 3 and side == "a" else 0
            cloth.add(f"trail{i}{side}", (x + dx, y - (.006 if side == "b" else 0), z - slant), weight, sway)
            cloth.add(f"trail{i}{side}_in", (x + dx * .9, y - .008 - (.006 if side == "b" else 0), z - slant), weight, sway)
    for i in range(3):
        inside = (-.045, trail[i][2] - .004, (trail[i][0] + trail[i + 1][0]) / 2)
        cloth.face(f"trail{i}a trail{i}b trail{i + 1}b trail{i + 1}a", SASH, inside)
        cloth.face(f"trail{i}a_in trail{i}b_in trail{i + 1}b_in trail{i + 1}a_in", SASH, inside)
        for side in "ab":
            cloth.face(f"trail{i}{side} trail{i}{side}_in trail{i + 1}{side}_in trail{i + 1}{side}", SASH, inside)

    tie = spine[7]

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        front = forward > .012
        # The bodice is open down the front, wider at the top, and cut low. Behind it only shows the blouse's collar.
        gap = np.interp(z, (.95, 1.04, 1.11, 1.25, 1.318, 1.345, 1.40), (.026, .010, .011, .024, .038, .062, .074))
        blouse = (stuff == BLOUSE) | (stuff == VEST) & (front & (side < gap) | ~front & (z > 1.368) & (side < .078))
        pleat = np.modf(np.abs(np.sin(np.floor((column + deep) / 2) * 12.9898) * 43758.5453))[0]
        tone = 4 - cosmetics.threads(column, deep, rows)
        tone = np.where((stuff == BLOUSE) & (n[:, 2] > .25), 5, np.where((stuff == BLOUSE) & (n[:, 2] < -.35), 3, tone))
        # Gathers above and below the ties at the wrists, and off the shoulders.
        height = z - tie.z
        gathered = (side > .13) & (stuff == BLOUSE) & ((np.abs(height) < .050) & (pleat > .55) | (z > 1.300) & (pleat > .72))
        tone = np.where(gathered, 2, tone)
        for low, high in ((1.150, 1.168), (1.015, 1.030)):  # Creases round the sleeve.
            tone = np.where((side > .125) & (stuff == BLOUSE) & (z > low) & (z < low + .008) & (pleat > .30), 2, tone)
        frilled = (stuff == BLOUSE) & (side < .13) & (z > 1.32)
        tone = np.where(frilled, 5 - 2 * (pleat > .6), tone)
        tone = np.where((stuff == VEST) & blouse, 3 - (np.mod(column, 3) == 0), tone)
        # The bodice: panels with seams, a stitched edge along the opening.
        felt = 2 + (n[:, 2] > .3) - (n[:, 2] < -.45)
        seam = np.interp(z, (.88, .99, 1.10, 1.26, 1.40), (.100, .086, .054, .070, .100))
        felt = np.where(np.abs(side - seam) < .0042, 1, felt)
        felt = np.where((np.abs(n[:, 0]) > .6) & (deep == -1) & (z < 1.25), 1, felt)
        felt = np.where((~front) & (side < .004), 1, felt)
        felt = np.where(front & (side - gap < .009), 3, felt)
        felt = np.where(front & (side - gap < .009) & (z > 1.12) & (np.mod(rows, 6) < 1.5), 4, felt)  # Eyelets.
        colour = 6 + felt
        # The lacing: a zigzag over the blouse, from one row of eyelets to the other.
        laced = (stuff == VEST) & front & (z > 1.10) & (z < 1.322)
        climb = np.mod(z * cosmetics.DENSITY, 12) / 12
        for way in (1, -1):
            cord = way * (2 * np.abs(2 * climb - 1) - 1) * gap
            colour = np.where(blouse & laced & (np.abs(p[:, 0] - cord) < .0052), 6, np.where(blouse & ~(blouse & laced & (colour == 6)), tone, colour))
        colour = np.where(blouse & ~laced, tone, colour)
        colour = np.where((side > .13) & (stuff == BLOUSE) & (np.abs(height) < .0065), 6, colour)  # The ties at the wrists.
        # The sash: folds along it, and a pattern down the end.
        band = 13 - (np.mod(rows + np.floor((column + deep) / 7), 4) == 0) + (n[:, 2] > .35)
        end = (stuff == SASH) & (p[:, 0] < -.012) & (z < 1.045)
        across = p[:, 0] + .040 + .006 * np.interp(z, (.80, .90, .992, 1.066), (3, 2, 1, 0))
        diamond = np.abs(np.mod(rows, 10) - 5) + np.abs(np.floor(across * cosmetics.DENSITY + .5))
        figure = np.where(diamond < 1.5, 15, np.where(diamond < 3.5, 11, 13))
        band = np.where(end & (np.abs(n[:, 1]) > .5), np.where(np.abs(across) > .0135, 12, figure), band)
        band = np.where(end & (z < .808), 12 + 2 * (np.mod(column, 2) == 0), band)  # Its fringe.
        colour = np.select([stuff == SASH, stuff == RIBBON, stuff == LINING], [band, 6 + (n[:, 2] > .1), np.where(z < .96, 6, 1)], colour)
        return cosmetics.dye(cosmetics.BODICE, colour)

    return cloth.result(paint)


def shoe(cloth, shaft, upper, bottom, thick=.020, lift=0.0):
    """A sole, and an upper from the toe to the ankle, going round from the inside of the toe by the outside.

    shaft: rings from the ankle up, as name -> (height, spots, weight). The last one is the rim, inside the one before.
    """
    sole = ((.006, .150), (.030, .168), (.062, .160), (.090, .136), (.093, .060), (.086, -.015), (.076, -.070), (.046, -.086), (.017, -.074), (.004, -.026), (.003, .060), (.003, .120))
    tops = (.046, .046, .046, .050, .066, .072, .076, .078, .076, .072, .066, .050)
    middle = Vector((.046, .040))
    for i, at in enumerate(sole):
        inwards = (middle - Vector(at)).normalized()
        for name, z, inset in (("ground", -.006, .002), ("welt", thick, 0), ("vamp", thick + .001, .003), ("top", tops[i] + lift, .006)):
            x, y = Vector(at) + inwards * inset
            cloth.add(f"{name}{i}", (max(x, .002), y, z), body.FOOT)
    for name, (z, ring, held) in shaft.items():
        for i, (x, y) in enumerate(ring, 4):
            cloth.add(f"{name}{i}", (x, y, z), held)
    cloth.add("tongue0", (.026, .092, .072 + lift), body.FOOT)
    cloth.add("tongue1", (.066, .088, .072 + lift), body.FOOT)
    inside = (.046, .030, .030)
    for i in range(12):
        k = (i + 1) % 12
        for high, low, stuff in (("welt", "ground", bottom), ("top", "vamp", upper)):
            cloth.face(f"{high}{i} {high}{k} {low}{k} {low}{i}", stuff, inside)
        cloth.face(f"welt{i} welt{k} vamp{k} vamp{i}", bottom, (.046, .040, -1))
    cloth.face([f"ground{i}" for i in range(12)], bottom, inside)
    for line in ("top0 top1 top2 top3 tongue1 tongue0 top11", "top3 top4 tongue1", "top11 tongue0 top10", "tongue0 tongue1 ankle4 ankle10", "top4 ankle4 tongue1", "top10 tongue0 ankle10"):
        cloth.face(line, upper, inside)
    for i in range(4, 10):
        cloth.face(f"top{i} top{i + 1} ankle{i + 1} ankle{i}", upper, (.046, -.010, .060))
    names = list(shaft)
    for low, high in zip(names, names[1:]):
        for i in range(4, 11):
            k = 4 + (i - 3) % 7
            cloth.face(f"{low}{i} {low}{k} {high}{k} {high}{i}", upper, (.048, -.040, .2 if high == "rim" else (shaft[low][0] + shaft[high][0]) / 2))


def ragged_skirt():
    """Two layers of torn skirt over woollen stockings and a pair of tall boots. The skirt swings on ten strips of bones, below the hips."""
    cloth = Cloth()
    OVER, UNDER, LINING, BOOT, STOCKING = range(5)
    COLUMNS = 20
    figure = BVHTree.FromPolygons([Vector(v) for v in female.verts] + [Vector((-v.x, v.y, v.z)) for v in female.verts],
                                  [f for i, f in enumerate(body.faces) if all(set(body.weights[v]) & {"hips", "spine", "thigh"} for v in f)] +
                                  [tuple(v + len(female.verts) for v in reversed(f)) for f in body.faces if all(set(body.weights[v]) & {"hips", "spine", "thigh"} for v in f)])

    def spot(column, z, out):
        """Close to her down to the hips, and wider and in deeper folds the lower it gets."""
        turn = math.radians(90 - column * 360 / COLUMNS)
        way = Vector((math.cos(turn), math.sin(turn), 0))
        high = max(z, .880)
        near = max(((figure.ray_cast(Vector((0, -.004, level)) + way, -way)[0] or Vector()) - Vector((0, -.004, level))).to_2d().length for level in ([high, high - .02] if z < .95 else [high]))
        fall = max(0, .915 - z)
        flare = np.interp(fall, (0, .10, .25, .40, .60), (0, .030, .078, .108, .135))
        fold = (.5 if column % 2 else -.5) * np.interp(fall, (0, .10, .60), (0, .014, .040))
        return Vector((0, -.004, z)) + way * (near + out + flare + fold)

    JOINTS = (.930, .740, .540, .340)

    def weight(column, z):
        spine = float(np.interp(z, (.965, 1.0), (.12, .35)))
        if z > .950:
            return {"hips": 1 - spine, "spine": spine}
        loose = float(np.interp(z, (.900, .950), (1, 0)))
        held = {"hips": 1 - loose} if loose < 1 else {}
        parts = [1.0, 0.0, 0.0]
        for k in (1, 2):  # Bends softly at the joints.
            past = float(np.interp(z, (JOINTS[k] - .045, JOINTS[k] + .045), (1, 0)))
            parts[k] = parts[k - 1] * past
            parts[k - 1] *= 1 - past
        for strip in {column // 2, (column + 1) // 2 % (COLUMNS // 2)}:
            for k, part in enumerate(parts):
                if part * loose > .001:
                    held[f"skirt{strip}_{k}"] = part * loose * (.5 if column % 2 else 1)
        return held

    for c in range(0, COLUMNS, 2):
        cloth.strip(f"skirt{c // 2}", [spot(c, z, .012) for z in JOINTS])

    # How low each column of each layer hangs: torn into points.
    hems = {"over": (.60, .50, .58, .44, .55, .61, .52, .45, .57, .62, .50, .42, .55, .60, .49, .57, .43, .54, .61, .53),
            "under": (.41, .33, .43, .37, .30, .39, .43, .34, .38, .31, .42, .36, .29, .38, .43, .35, .31, .41, .36, .32)}
    layers = {"over": (.940, .020, (.900, .855, .780, .690), OVER), "under": (1.003, .007, (.985, .940, .890, .800, .690, .560), UNDER)}
    for layer, (start, out, levels, stuff) in layers.items():
        rows = [start, *levels, None]
        for i, level in enumerate(rows):
            for c in range(COLUMNS):
                z = hems[layer][c] if level is None else level
                at = spot(c, z, out if i or layer == "under" else .010)
                sway = float(np.interp(z, (.30, .75), (.013, 0)))
                cloth.add(f"{layer}{i}_{c}", at, weight(c, z), sway)
                centre = Vector((0, -.004, z))
                cloth.add(f"{layer}{i}_{c}_in", at + (centre - at).normalized() * .006, weight(c, z), sway)
        for i in range(len(rows) - 1):
            for c in range(COLUMNS):
                d = (c + 1) % COLUMNS
                quad = [f"{layer}{i}_{c}", f"{layer}{i}_{d}", f"{layer}{i + 1}_{d}", f"{layer}{i + 1}_{c}"]
                for suffix, own, inwards in (("", stuff, False), ("_in", LINING, True)):
                    q = [n + suffix for n in quad]
                    q = q if c % 2 else q[1:] + q[:1]  # Along the fold.
                    for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                        middle = sum((cloth.points[n] for n in f), Vector()) / 3
                        cloth.face(f, own, (0, -.004, middle.z), inwards)
        for c in range(COLUMNS):  # Closes the waist, onto her skin.
            d = (c + 1) % COLUMNS
            cloth.face([f"{layer}0_{c}", f"{layer}0_{d}", f"{layer}0_{d}_in", f"{layer}0_{c}_in"], stuff, (0, -.004, start - .5))
    skirt = dict(cloth.points), dict(cloth.weights), dict(cloth.sway), cloth.polygons, cloth.stuff, cloth.bones

    cloth = Cloth()
    shaft = {"ankle": (.108, ((.068, .042), (.083, -.016), (.070, -.066), (.046, -.075), (.021, -.066), (.007, -.020), (.026, .044)), body.FOOT),
             "low": (.165, ((.064, .017), (.080, -.024), (.067, -.062), (.044, -.068), (.022, -.062), (.008, -.028), (.030, .020)), body.SHIN),
             "mid": (.270, ((.072, .012), (.092, -.033), (.076, -.080), (.048, -.087), (.021, -.080), (.004, -.043), (.032, .020)), body.SHIN),
             "calf": (.375, ((.084, .012), (.106, -.040), (.084, -.097), (.052, -.105), (.021, -.098), (.001, -.044), (.032, .024)), body.SHIN),
             "fold": (.398, ((.088, .016), (.111, -.040), (.088, -.101), (.052, -.110), (.019, -.102), (.001, -.044), (.030, .028)), body.SHIN),
             "rim": (.396, ((.074, -.004), (.092, -.041), (.074, -.085), (.052, -.092), (.031, -.087), (.007, -.044), (.036, .007)), body.SHIN)}
    shoe(cloth, shaft, BOOT, BOOT)

    # The stockings are her own legs, in place of the skin. Where a long step pushes one through the skirt, it is only more cloth.
    called = {i: name for name, i in body.points.items()}
    for i, f in enumerate(body.faces):
        if (i in body.boxer_faces or any({"thigh", "shin"} & set(body.weights[v]) for v in f)) and max(body.verts[v].z for v in f) > .400:
            for v in f:
                if "leg_" + called[v] not in cloth.points:
                    cloth.add("leg_" + called[v], body.verts[v], body.weights[v])
            at = sum((body.verts[v] for v in f), Vector()) / len(f)
            level = np.interp(at.z, (.40, .50, .68, .84), (0, 1, 2, 3))
            core = (float(np.interp(level, (0, 1, 2, 3), (.048, .044, .060, .080))), float(np.interp(level, (0, 1, 2, 3), (-.040, -.010, -.002, 0))), at.z)
            cloth.face(["leg_" + called[v] for v in f], STOCKING, core if at.z < .86 else (0, 0, .96))
    cloth.mirror()
    cloth.points |= skirt[0]
    cloth.weights |= skirt[1]
    cloth.sway |= skirt[2]
    cloth.polygons += skirt[3]
    cloth.stuff += skirt[4]
    cloth.bones = skirt[5]

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        round_ = np.mod(90 - np.degrees(np.arctan2(forward + .004, p[:, 0])), 360) / 360 * COLUMNS
        chance = lambda lock, seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
        over = stuff == OVER
        hem = np.where(over, *(np.interp(round_, np.arange(COLUMNS + 1), (*hems[layer], hems[layer][0])) for layer in ("over", "under")))
        # Folds: lit along the ridges, dark in the valleys, which run out towards the waist.
        ridge = np.abs(np.mod(round_, 2) - 1)  # 0 on a ridge, 1 in a valley.
        strand = np.floor(round_ * 5)
        reach = .60 + .28 * chance(strand, 3)
        tone = np.where(over, 4, 3) - cosmetics.threads(column, deep, rows)
        tone = np.where((ridge < .16) & (z < .83), np.where(over, 5, 4), tone)
        tone = np.where((ridge > .80) & (z < reach + .15), np.where(over, 3, 2), tone)
        tone = np.where((ridge > .93) & (z < .80), np.where(over, 2, 1), tone)
        tone = np.where(~over & (z < .70) & (z > np.interp(round_, np.arange(COLUMNS + 1), (*hems["over"], hems["over"][0])) - .035), 1, tone)  # In the shade of the layer above.
        # Frayed at the ends, with a few threads pulled out further up.
        frayed = z - hem < .010 + .016 * chance(np.floor(round_ * 9), 7)
        tone = np.where(frayed, tone - 1, tone)
        tone = np.where(~over & (z > .962), 3 - 2 * (np.mod(column + deep, 4) == 0), tone)  # Gathered at the waistband.
        tone = np.where(stuff == LINING, 1 - (z > .62), tone)
        tone = np.where(stuff == STOCKING, 2 - (np.mod(column + deep, 3) == 0), tone)  # Ribbed.
        # Leather, darker at the sole, with laces up the front and a folded edge at the top.
        hide = 2 + (n[:, 2] > .45) - (n[:, 2] < -.3)
        hide = np.where((z > .030) & (rows == 12) & (forward < .03), 1, hide)
        hide = np.where((np.floor((forward - .110) * cosmetics.DENSITY + .5) == 0) & (z > .024) & (z < .070), 1, hide)
        laces = (n[:, 1] > .35) & (side > .030) & (side < .068) & (z > .075) & (z < .360)
        hide = np.where(laces, 1, hide)
        hide = np.where(laces & (np.mod(rows, 4) == 0), 4, hide)
        hide = np.where((z > .372) & (np.abs(n[:, 2]) < .8), 3, hide)
        hide = np.where((z > .180) & (z < .215) & (chance(np.floor((column + deep) / 3), 5) > .5) & ~laces, 1, hide)  # Creased at the ankle.
        hide = np.where(z < .0205, 0, hide)
        return np.where((stuff == BOOT)[:, None], cosmetics.dye(BOOTS, hide), cosmetics.dye(cosmetics.SKIRT, tone))

    return cloth.result(paint)


def baby_tee():
    """A short, close-fitting T-shirt that ends under the bust. Her skin stays under it, so it leaves her stomach bare."""
    cloth = Cloth()
    SHIRT, LINING = range(2)
    skin = lambda name: female.verts[body.points[name]]
    held = lambda name: body.weights[body.points[name]]
    chest = {"chest": 1}

    def row(name, z, spots, weight):
        for i, (x, y) in enumerate(spots):
            cloth.add(f"{name}{i}", (x, y, z), weight)

    row("top", 1.318, ((0, .080), (.036, .092), (.070, .096), (.108, .086)), chest)
    row("bust", 1.262, ((0, .118), (.034, .127), (.068, .131), (.127, .097)), chest)
    row("low", 1.222, ((0, .119), (.036, .126), (.070, .127), (.118, .095), (.119, -.004), (.103, -.054), (.066, -.095), (0, -.087)), {"chest": .85, "spine": .15})
    row("hem", 1.158, ((0, .114), (.036, .116), (.070, .110), (.108, .062), (.114, -.006), (.102, -.051), (.060, -.083), (0, -.073)), {"spine": .5, "chest": .5})
    row("tuck", 1.166, ((0, .094), (.032, .094), (.060, .088), (.092, .048), (.098, -.007), (.088, -.044), (.052, -.069), (0, -.060)), {"spine": .5, "chest": .5})
    cloth.add("back6", (.080, -.127, 1.316), {"chest": .85, "clavicle": .15})
    cloth.add("back7", (0, -.118, 1.312), chest)
    cloth.add("blade6", (.074, -.117, 1.264), {"chest": .9, "clavicle": .1})
    cloth.add("blade7", (0, -.106, 1.264), chest)
    for name, out in {"arm0q": (.004, .010, .008), "arm0r": (.004, 0, .010), "arm0s": (.004, -.007, .010), "arm0t": (.002, -.011, .006), "arm1p": (.004, .014, .002), "arm1q": (.009, .012, .004),
                      "arm1r": (.013, 0, .007), "arm1s": (.010, -.010, .005), "arm1t": (.003, -.014, 0), "arm2p": (.006, .013, 0), "arm2t": (.003, -.013, 0), "arm2v": (.003, 0, -.005)}.items():
        cloth.add(name, skin(name) + Vector(out), held(name))
    neck = (((0, .046, 1.362), chest), ((.030, .042, 1.371), chest), ((.056, .024, 1.392), chest), ((.070, -.012, 1.412), {"chest": .85, "clavicle": .15}),
            ((.074, -.055, 1.426), {"chest": .8, "clavicle": .2}), ((.050, -.100, 1.420), {"chest": .9, "clavicle": .1}), ((0, -.119, 1.408), chest))
    for i, (at, weight) in enumerate(neck):
        cloth.add(f"neck{i}", at, weight)
    for line in CHEST.strip().splitlines():
        cloth.face(line, SHIRT, (.02, -.010, 1.27))
    for i in range(7):
        cloth.face(f"low{i} low{i + 1} hem{i + 1} hem{i}", SHIRT, (0, 0, 1.19))
        cloth.face(f"hem{i} hem{i + 1} tuck{i + 1} tuck{i}", LINING, (0, 0, 1.3))

    # Short sleeves, a little wider at the end.
    letters = "pqrstv"
    spine = [sum((skin("arm1" + k) for k in "pqrst"), Vector()) / 5]
    for name, t, by in (("arm2", 0, .011), ("sleeve", .84, .013), ("inner", .74, .001)):
        at = {k: skin("arm2" + k).lerp(skin("arm3" + k), t) for k in letters}
        spine.append(sum(at.values(), Vector()) / 6)
        for k, p in at.items():
            if name + k not in cloth.points:
                cloth.add(name + k, p + (p - spine[-1]).normalized() * by, held("arm2" + k) if name == "arm2" else {"upper_arm": 1})
    for line in ("arm1p arm1q arm0q", "arm0q arm1q arm1r arm0r", "arm0r arm1r arm1s arm0s", "arm0s arm1s arm1t arm0t"):
        cloth.face(line, SHIRT, spine[0] - Vector((.02, 0, .03)))
    for a, b in zip("pqrs", "qrst"):
        cloth.face(f"arm1{a} arm1{b} arm2{b} arm2{a}", SHIRT, spine[1])
    for a, b in zip(letters, letters[1:] + letters[:1]):
        cloth.face(f"arm2{a} arm2{b} sleeve{b} sleeve{a}", SHIRT, (spine[1] + spine[2]) / 2)
        cloth.face(f"sleeve{a} sleeve{b} inner{b} inner{a}", LINING, spine[2] + Vector((0, 0, .2)))
    cloth.clear(SHIRT, 1.17, 1.44)
    for i, (_, weight) in enumerate(neck):  # The collar turns in to her neck, so that no gap opens when she moves.
        x, y, z = cloth.points[f"neck{i}"]
        cloth.add(f"collar{i}", (x * .80, y * .80 - .008, z - .012), weight)
    for i in range(6):
        cloth.face(f"neck{i} neck{i + 1} collar{i + 1} collar{i}", LINING, (0, -.03, 1.2))
    hem = np.array([cloth.points["sleeve" + k] for k in "qrs"]).mean(0)
    shoulder = np.array(spine[0])
    down = (np.array(spine[2]) - shoulder) / np.linalg.norm(np.array(spine[2]) - shoulder)
    end = float((hem - shoulder) @ down)
    necks = [tuple(cloth.points[f"neck{i}"]) for i in range(7)]
    cloth.mirror()
    # The print: the initials of the game over a line. Each row from the top, read from the front.
    PRINT = """
#..#.####..###.
#..#.#....#....
#..#.###..#.##.
#..#.#....#..#.
#..#.#....#..#.
.##..####..###.
...............
###############
""".strip().splitlines()

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5).astype(int) for v in (side, forward, z))
        across = np.floor(p[:, 0] * cosmetics.DENSITY + .5).astype(int)
        front = n[:, 1] > .3
        tone = 4 + (n[:, 2] > .55) - (n[:, 2] < -.35)
        sleeve = side > .128
        # Soft folds: pulled from the armpits, and under the bust.
        near = lambda a, b: np.hypot(side - a[0] - (t := np.clip(((side - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / math.dist(a, b)**2, 0, 1)) * (b[0] - a[0]), z - a[1] - t * (b[1] - a[1]))
        for a, b in (((.118, 1.290), (.092, 1.306)), ((.120, 1.268), (.098, 1.272)), ((.098, 1.214), (.070, 1.196)), ((.050, 1.206), (.024, 1.192)), ((.108, 1.190), (.088, 1.178))):
            tone = np.where(front & ~sleeve & (near(a, b) < .0045), 3, tone)
        for a, b in (((.104, 1.290), (.070, 1.272)), ((.090, 1.235), (.040, 1.220)), ((.080, 1.200), (.030, 1.186))):
            tone = np.where((n[:, 1] < -.3) & ~sleeve & (near(a, b) < .0045), 3, tone)
        tone = np.where((np.abs(n[:, 0]) > .6) & (deep == -1) & (z < 1.25) & ~sleeve, 2, tone)  # The side seam.
        # The ribbed collar, and a stitched seam round each hem.
        away = np.min([np.hypot(np.hypot(side - (a[0] + (b[0] - a[0]) * t), forward - (a[1] + (b[1] - a[1]) * t)), z - (a[2] + (b[2] - a[2]) * t))
                       for a, b in zip(necks, necks[1:]) for t in np.linspace(0, 1, 9)], 0)
        tone = np.where(away < .013, 3, tone)
        tone = np.where((z < 1.176) & (z > 1.168) & ~sleeve, 2, tone)
        along = (np.stack([side, forward, z], 1) - shoulder) @ down
        tone = np.where(sleeve & (np.abs(along - end + .014) < .004), 2, tone)
        for line, code in enumerate(PRINT):
            for spot, mark in enumerate(code):
                if mark == "#":
                    tone = np.where(front & (rows == 167 - line) & (across == 7 - spot), 6, tone)
        tone = np.where(stuff == LINING, 1, tone)
        return cosmetics.dye(cosmetics.TEE, tone)

    return cloth.result(paint)


def baggy_cargos():
    """Wide, low-slung cargo pants with sagging side pockets on tie cords, bunched up over a pair of sneakers."""
    cloth = Cloth()
    CLOTH, POCKET, CORD, LINING, SHOE, SOLE = range(6)
    hips = lambda leg: {"hips": 1 - leg, "thigh": leg} if leg else {"hips": 1}

    # The seat, from the front centre round to the back centre.
    seat = {"edge": (.997, ((0, .097), (.058, .094), (.106, .062), (.126, -.005), (.113, -.054), (.064, -.092), (0, -.079)), [{"hips": .65, "spine": .35}] * 7),
            "waist": (1.001, ((0, .112), (.066, .108), (.120, .072), (.143, -.005), (.128, -.064), (.074, -.107), (0, -.093)), [{"hips": .65, "spine": .35}] * 7),
            "band": (.958, ((0, .115), (.074, .111), (.130, .075), (.158, -.006), (.149, -.073), (.085, -.129), (0, -.106)), [{"hips": .85, "spine": .15}] * 7),
            "hip": (.885, ((0, .124), (.085, .125), (.152, .084), (.182, -.006), (.168, -.082), (.096, -.143), (0, -.122)), [hips(leg) for leg in (0, .25, .35, .4, .35, .25, 0)])}
    for name, (z, spots, weights) in seat.items():
        for i, (x, y) in enumerate(spots):
            cloth.add(f"{name}{i}", (x, y, z), weights[i])
    for (high, _), (low, _) in zip(seat.items(), list(seat.items())[1:]):
        for i in range(6):
            cloth.face(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", CLOTH, (0, 0, .5 if high == "edge" else seat[low][0]))
    cloth.add("hip7", (0, -.055, .806), {"hips": 1})
    cloth.add("hip8", (0, .048, .812), {"hips": 1})

    # The legs, in rings that go on round the inside: front, outside, back, inside. Below they fall in folds over the shoes.
    corners = ((-.60, .88), (.06, 1), (.72, .72), (1, 0), (.74, -.72), (.08, -1), (-.60, -.88), (-1, -.36), (-1, .36))
    knee = [body.KNEECAP if k < 3 else body.KNEE_CORNER if k in (3, 7, 8) else body.KNEE_CREASE for k in range(9)]
    rings = {"crotch": (.770, .004, .192, .126, -.132, 0, body.THIGH), "thigh": (.665, .004, .190, .124, -.126, 0, body.THIGH), "over": (.575, .004, .184, .126, -.116, 0, body.THIGH),
             "knee": (.505, .003, .178, .130, -.106, 0, knee), "under": (.445, .003, .178, .114, -.116, .006, body.SHIN), "shin": (.350, .003, .180, .106, -.128, 0, body.SHIN),
             "calf": (.262, .003, .178, .100, -.130, .004, body.SHIN),
             "fold0": (.222, .001, .188, .118, -.146, .014, body.SHIN), "fold1": (.196, .006, .164, .096, -.122, .014, body.SHIN),
             "fold2": (.158, .001, .184, .120, -.144, -.010, body.SHIN), "fold3": (.132, .007, .160, .094, -.120, -.008, body.SHIN),
             "fold4": (.098, .001, .178, .124, -.142, .012, body.SHIN), "fold5": (.066, .003, .164, .110, -.130, .020, body.SHIN),
             "hem": (.044, .006, .150, .100, -.120, .022, body.SHIN), "inner": (.060, .018, .116, .062, -.088, .022, body.SHIN)}
    middles = {}
    for name, (z, near, far, front, back, tilt, weight) in rings.items():
        middle = Vector(((near + far) / 2, (front + back) / 2, z))
        middles[name] = middle
        for k, (u, v) in enumerate(corners):
            lean = .008 * math.sin(k * 2.4 + z * 40) if name.startswith("fold") else 0
            cloth.add(f"{name}{k}", middle + Vector((u * (far - near) / 2, v * (front - back) / 2, tilt * v + lean)), weight[k] if isinstance(weight, list) else weight)
    names = ["hip", *rings]
    for high, low in zip(names, names[1:]):
        for k in range(9):
            m = (k + 1) % 9
            inside = (middles.get(high, middles["crotch"] + Vector((0, 0, .06))) + middles[low]) / 2
            cloth.face(f"{high}{k} {high}{m} {low}{m} {low}{k}", LINING if low == "inner" else CLOTH, inside + Vector((0, 0, .3)) if low == "inner" else inside)

    # The side pockets: bags that sag at the bottom, gathered at the top.
    levels = sorted((z, name) for name, (z, *_) in rings.items() if z > .3)

    def side(turn, z, out):
        """A spot on the outside of the leg: turn goes by the numbers of the corners."""
        k, t = int(turn), turn - int(turn)
        spots = [cloth.points[f"{name}{k}"].lerp(cloth.points[f"{name}{k + 1}"], t) for _, name in levels]
        at = Vector([float(np.interp(z, [level for level, _ in levels], [spot[axis] for spot in spots])) for axis in range(3)])
        way = Vector((at.x - .070, at.y * .75, 0)).normalized()
        return Vector((at.x, at.y, z)) + way * out

    turns, grid = (2.10, 2.28, 3.0, 3.66, 3.84), []
    for i, (z, out) in enumerate(((.722, -.006), (.716, .013), (.692, .018), (.610, .032), (.545, .040), (.522, -.006))):
        grid.append([])
        for j, turn in enumerate(turns):
            edge = j in (0, 4)
            cloth.add(f"bag{i}_{j}", side(turn, z + (.006 if j == 2 and i in (0, 1) else 0) - (.006 if j == 2 and i > 3 else 0), -.006 if edge else out * (1.12 if j == 2 else 1)), body.THIGH)
            grid[-1].append(f"bag{i}_{j}")
    core = Vector((.110, 0, .620))
    for high, low in zip(grid, grid[1:]):
        for j in range(4):
            cloth.face([high[j], high[j + 1], low[j + 1], low[j]], POCKET, core)
    # A cord on either side of each, in a loop with a loose end.
    for name, turn in (("front", 2.20), ("back", 3.74)):
        spots, path = [], ((.706, .016, 0), (.668, .040, .12), (.560, .050, .20), (.462, .040, .30))
        for i, (z, out, more) in enumerate(path):
            at = side(turn + (-more if name == "front" else more), z, out)
            along = Vector((0, 1, 0)) if abs(at.x) > abs(at.y) else Vector((1, .6 if at.y < 0 else -.6, 0)).normalized()
            spots.append(at)
            for end, by in (("a", .007), ("b", -.007)):
                cloth.add(f"{name}{i}{end}", at + along * by, (body.THIGH, body.THIGH, {f"cord{name}r_0": .5, f"cord{name}r_1": .5}, {f"cord{name}r_1": 1})[i])
        cloth.strip(f"cord{name}r", spots[1:], "thigh_r")
        for i in range(len(path) - 1):
            q = f"{name}{i}a {name}{i}b {name}{i + 1}b {name}{i + 1}a"
            cloth.face(q, CORD, core)
            cloth.face(q, CORD, core, True)

    cloth.clear(CLOTH, .945, .999)
    shoe(cloth, {"ankle": (.104, ((.070, .046), (.085, -.016), (.072, -.068), (.046, -.078), (.020, -.068), (.006, -.020), (.024, .048)), body.FOOT),
                 "collar": (.136, ((.068, .030), (.082, -.020), (.070, -.066), (.046, -.074), (.021, -.066), (.007, -.024), (.027, .032)), body.FOOT),
                 "rim": (.132, ((.056, .010), (.064, -.022), (.056, -.050), (.046, -.054), (.034, -.050), (.022, -.024), (.036, .010)), body.FOOT)}, SHOE, SOLE, thick=.034, lift=.012)
    cloth.mirror()

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        across = np.where(p[:, 0] < 0, -1, 1) * n[:, 0]
        front, back, outside = n[:, 1] > .45, n[:, 1] < -.45, across > .6
        within = lambda v, low, high: (v > low) & (v < high)
        near = lambda a, b: np.hypot(side - a[0] - (t := np.clip(((side - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / math.dist(a, b)**2, 0, 1)) * (b[0] - a[0]), z - a[1] - t * (b[1] - a[1]))
        line = lambda where, *ends, width=.0055: where & (near(*ends) < width)
        # Folds: deep in the bunch at the bottom, and hanging from the hips and the knees above.
        light = (n[:, 2] > .2) & (z < .27)
        dark = (n[:, 2] < -.22) & (z < .27)
        crease = dark & False
        for ends in (((.030, .850), (.100, .800)), ((.040, .790), (.090, .735)), ((.150, .860), (.120, .800)), ((.060, .690), (.100, .640)), ((.050, .420), (.120, .385)), ((.150, .400), (.100, .350)), ((.040, .330), (.110, .295))):
            crease |= line(front, *ends)
        for ends in (((.030, .830), (.110, .780)), ((.150, .800), (.090, .740)), ((.040, .540), (.140, .520)), ((.050, .490), (.150, .470)), ((.060, .400), (.140, .360)), ((.040, .320), (.120, .290))):
            crease |= line(back, *ends)
        # Darts at the knees, that make them stand out: a tuck from either side, above and below.
        tucks = [((.006, .548), (.066, .536)), ((.172, .556), (.112, .540)), ((.006, .462), (.070, .474)), ((.172, .452), (.108, .470))]
        for ends in tucks:
            dark |= line(n[:, 1] > .2, *ends, width=.0045)
            light |= line(n[:, 1] > .2, *((x, high + .009) for x, high in ends), width=.0045)
        # Seams: down the outside, the fly, and slanted hip pockets.
        dark |= outside & (deep == 0) & within(z, .27, .950)
        dark |= (column == 0) & within(z, .82, .955) | front & (column == 4) & within(z, .880, .955) | line(front, (.031, .880), (.004, .862), width=.004)
        dark |= line(~back & (z < .955), (.092, .955), (.150, .880), width=.004)
        tone = np.where(dark, 2, np.where(crease, 3, np.where(light, 5, 4)))
        # The coin pocket on her right hip, with a flap, and flat pockets behind.
        coin = front & within(p[:, 0], .052, .106) & within(z, .846, .918)
        tone = np.where(coin, 4, tone)
        tone = np.where(coin & (~within(p[:, 0], .059, .099) | (z < .853)), 2, tone)
        tone = np.where(coin & within(z, .887, .918), 5, tone)
        tone = np.where(coin & within(z, .880, .8875), 1, tone)
        tone = np.where(coin & within(z, .892, .901) & within(p[:, 0], .074, .084), 1, tone)
        seat = back & within(side, .036, .104) & within(z, .846, .925)
        tone = np.where(seat & (~within(side, .043, .097) | (z < .853) | within(z, .895, .902)), 2, tone)
        # The waistband, with loops and two buttons.
        belt = within(z, .957, 1.002)
        tone = np.where(belt, 4, tone)
        tone = np.where(within(z, .955, .963), 2, tone)
        tone = np.where(belt & (np.isin(column, (8, 9)) & (front | back) | outside & (np.abs(deep) < 1.5)), 5, tone)
        tone = np.where(belt & (np.isin(column, (7, 10)) & (front | back) | outside & (np.abs(deep) == 2)), 3, tone)
        tone = np.where(front & (column <= 0) & (np.isin(rows, (126, 119))), 1, tone)
        tone = np.where((n[:, 2] > .8) & (z > .985), 1, tone)
        # The side pockets: gathered under a hem at the top, darker underneath.
        bag = 4 + (n[:, 2] > .35) - (n[:, 2] < -.3) * 2
        bag = np.where(within(z, .694, .702), 2, bag)
        bag = np.where(within(z, .640, .694) & (np.mod(deep, 4) == 0), 3, bag)
        bag = np.where((np.abs(across) < .45) & (n[:, 2] < .6), 2, bag)
        bag = np.where(within(z, .528, .550) & (np.abs(n[:, 2]) < .7), 3, bag)
        tone = np.select([stuff == POCKET, stuff == CORD, stuff == LINING], [bag, np.where(z < .480, 2, 5), 0], tone)
        # Sneakers: a thick sole with a groove, a toe cap, a stripe down the side, and laces.
        canvas = 2 + (n[:, 2] > .5) - (n[:, 2] < -.3)
        canvas = np.where((np.floor((forward - .112) * cosmetics.DENSITY + .5) == 0) & (z > .040), 0, canvas)
        canvas = np.where((forward > .116) & (n[:, 2] > .3), 3, canvas)
        stripe = (np.abs(n[:, 0]) > .5) & (np.abs(z - .058 - (forward - .010) * .30) < .0065) & within(forward, -.030, .070)
        canvas = np.where(stripe, 4, canvas)
        canvas = np.where((np.floor((forward + .052) * cosmetics.DENSITY + .5) == 0) & (z < .100), 0, canvas)
        laces = within(side, .024, .070) & within(forward, .040, .106) & (n[:, 2] > .3)
        canvas = np.where(laces, np.where(np.mod(deep, 3) == 0, 4, 1), canvas)
        rubber = 2 - (np.abs(rows - 2) < .5) - (n[:, 2] < -.7)
        return cosmetics.dye(cosmetics.CARGOS, np.select([stuff == SHOE, stuff == SOLE], [6 + canvas, 11 + rubber], tone))

    return cloth.result(paint)


if __name__ == "__main__":
    for name in sys.argv[1:] or ["shaved", "bob", "half_up", "braided_bun", "viking_braids", *CLOTHES]:
        (cosmetics.COSMETICS / name).mkdir(parents=True, exist_ok=True)
        if name in CLOTHES:
            body.verts = female.verts
            female.use_her_paint()
            points, polygons, paint, *rest = globals()[name]()
            cosmetics.build(name, points, polygons, paint, *rest)
            body.verts = female.upright_verts
            continue
        points, polygons, paint, *rest = globals()[name]()
        rest += [None] * (3 - len(rest))
        if name != "shaved":  # Too thin to need it.
            rest[2] = [p + PLACE for p in under_hat(points)]
        moved = lambda *args, paint=paint: paint(args[0] - np.array(PLACE), *args[1:])
        if len(rest) > 3 and rest[3]:
            rest[3] = [(part, lambda here, belongs=belongs: belongs(here - PLACE), at + PLACE, parent) for part, belongs, at, parent in rest[3]]
        cosmetics.build(name, [Vector(p) + PLACE for p in points], polygons, moved, *rest)
