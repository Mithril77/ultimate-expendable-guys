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


if __name__ == "__main__":
    for name in sys.argv[1:] or ["shaved", "bob", "half_up", "braided_bun", "viking_braids"]:
        (cosmetics.COSMETICS / name).mkdir(parents=True, exist_ok=True)
        points, polygons, paint, *rest = globals()[name]()
        rest += [None] * (3 - len(rest))
        if name != "shaved":  # Too thin to need it.
            rest[2] = [p + PLACE for p in under_hat(points)]
        moved = lambda *args, paint=paint: paint(args[0] - np.array(PLACE), *args[1:])
        if len(rest) > 3 and rest[3]:
            rest[3] = [(part, lambda here, belongs=belongs: belongs(here - PLACE), at + PLACE, parent) for part, belongs, at, parent in rest[3]]
        cosmetics.build(name, [Vector(p) + PLACE for p in points], polygons, moved, *rest)
