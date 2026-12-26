"""Builds cosmetics for the female base body: content/cosmetics_female/<id>/<id>.glb, with their textures.

Run after editing, or after changing her body: python tools/build_cosmetics_female.py [id ...]
A set of its own, apart from the male's. The game does not load it yet. Works like build_cosmetics.py.
"""
import math
import sys

import build_character_female as female  # First: it reshapes the body that build_cosmetics.py works on.
import build_cosmetics as cosmetics
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

body = female.base
cosmetics.COSMETICS = cosmetics.COSMETICS.with_name("cosmetics_female")
# Dark to light: chestnut, then black, blonde and red.
cosmetics.HAIR = ["321c15", "48291d", "613a29", "7c4f38"]
OTHER_HAIR = [["131014", "1e1a20", "2b262e", "3d3741"], ["6b4f30", "8d6e43", "ae8d59", "c9ab76"], ["451611", "651f18", "872f22", "a6452f"]]
cosmetics.COLORS = {name: ("HAIR", OTHER_HAIR) for name in ("bob", "half_up")}

HANG = 1000  # Added to a height, to tell it from an angle.
MIDDLE = Vector((0, -.030, 1.585))  # Of the skull.
ears = {i for name, i in body.points.items() if name.startswith("ear")}
skull = BVHTree.FromPolygons(body.verts, [f for f in body.faces if all(set(body.weights[v]) == {"head"} for v in f) and not ears & set(f)])


def sheet(columns, locks):
    """Hair as one sheet from the crown down the outside, round the ends and back up underneath.

    columns: degrees round the head, 90 at the front to -90 at the back. locks: for each, its points from
    the crown to the inside, as (degrees above level, thickness), or (HANG + height, thickness) for the parts below the ears.
    """
    def spot(turn, down, thick):
        round_ = Vector((math.cos(math.radians(turn)) if abs(turn) != 90 else 0, math.sin(math.radians(turn)), 0))
        beside = Vector((1e-4, 0, 0))  # Only her right half is here, and a ray along the edge would miss.
        if down < HANG / 2:
            way = (round_ * math.cos(math.radians(down)) + Vector((0, 0, math.sin(math.radians(down))))).normalized() if down < 90 else Vector((0, 0, 1))
            return MIDDLE + way * (skull.ray_cast(MIDDLE + beside, way)[3] + thick)
        start = Vector((0, MIDDLE.y, down - HANG))
        far = skull.ray_cast(start + beside, round_)[3] or 0
        return start + round_ * (max(far, .088) + thick)  # Below the ears it hangs, and doesn't follow the neck.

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


def paint_hair(p, n, soft, _):
    """Smooth locks running down from the crown, with a band of shine round the head and darker tips."""
    side, ahead, z = np.abs(p[:, 0]), p[:, 1] - MIDDLE.y, p[:, 2]
    turn = np.arctan2(ahead, side)
    lock = np.floor(turn * .11 * cosmetics.DENSITY / 2)
    chance = lambda seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
    out = n[:, 0] * np.sign(p[:, 0]) * np.cos(turn) + n[:, 1] * np.sin(turn) + .6 * n[:, 2]
    crown = z > 1.675  # Too narrow there for locks.
    tone = np.full(len(p), 1)
    tone += (z > 1.632 - .014 * chance(1)) & (z < 1.654 + .012 * chance(2)) & (chance(3) > .15)  # Shine.
    tone += (z > 1.496 + .02 * chance(4)) & (z < 1.556 + .03 * chance(5)) & (chance(6) > .6)
    tone -= ~crown & (chance(7) > .82)
    tone -= z < 1.462 + .010 * chance(8)
    tone -= (side < .006) & (ahead > -.02) & (z > 1.60)  # The parting.
    tone += crown & (side > .006)
    return cosmetics.dye(cosmetics.HAIR, np.where(out < -.1, 0, np.clip(tone, 0, 3)))


# --- Cosmetics -----------------------------------------------------------------------


def bob():
    """The default: chin length and rounded under, a little shorter behind, parted in the middle, with soft bangs swept to the sides."""
    columns = [90, 77, 65, 54, 44, 30, 10, -13, -38, -64, -90]
    # Where each lock ends. The first ones are the bangs, which open round the eyes.
    ends = [1.634, 1.612, 1.596, 1.580, 1.442, 1.422, 1.434, 1.436, 1.450, 1.450, 1.460]
    bangs = 4
    locks = []
    for i, end in enumerate(ends):
        wave = .004 if i % 2 else -.003
        part = .010 if i == 0 else 0  # The parting is a shallow dip.
        if i < bangs:
            low = math.degrees(math.atan2(end - MIDDLE.z, .112))
            angle = lambda share: 62 + (low - 62) * share
            lock = [(90, .027), (62, .029 - part), (angle(.35), .028 - part + wave), (angle(.62), .026 - part + wave), (angle(.82), .021 - part + wave),
                    (angle(.93), .018 - part + wave), (low, .013 - part / 2), (low + 1, -.002), (low + 6, -.005)]
        else:
            nape = max(0, i - 6) / 4  # It is shorter and closer behind.
            lock = [(90, .027), (62, .031), (34, .032 + wave), (8, .032 + wave), (HANG + 1.538, .034 + wave - .002 * nape), (HANG + 1.490, .034 + wave - .012 * nape),
                    (HANG + end, .019 - .014 * nape), (HANG + end + .004, .004), (HANG + 1.520, -.004)]
        locks.append(lock)
    points, polygons = sheet(columns, locks)
    return points, polygons, paint_hair


def half_up():
    """Swept back off the face into a twist from temple to temple, with long loose curls down the back.
    The curls are five locks of two lengths, each hinged at its top so that it swings: see half_up.tscn."""
    columns = [90, 74, 60, 48, 36, 20, 2, -18, -42, -66, -90]
    ends = [1.640, 1.634, 1.620, 1.600, 1.572, 1.526, 1.492, 1.446, 1.452, 1.424, 1.436]
    locks = []
    for i, end in enumerate(ends):
        wave = .002 if i % 2 else -.002
        if end > 1.56:
            low = math.degrees(math.atan2(end - MIDDLE.z, .112))
            angle = lambda share: 62 + (low - 62) * share
            locks.append([(90, .026), (62, .027), (angle(.45), .023 + wave), (angle(.75), .017 + wave), (angle(.94), .010 + wave), (low, .003), (low + 3, -.004)])
        else:
            locks.append([(90, .026), (62, .031), (34, .030 + wave), (8, .025 - wave * 2), (HANG + (1.560 + end) / 2, .031 + wave * 3), (HANG + end, .032 - wave * 2.5), (HANG + end + .012, .004)])
    points, polygons = sheet(columns, locks)
    loose, owner, spots = [False] * len(polygons), {}, []

    def tube(rings, part=None, cap=False):
        """Joins rings of points. A ring on the middle line is only its right half."""
        rows = [[points.append(Vector(p)) or len(points) - 1 for p in ring] for ring in rings]
        closed = abs(rings[0][0][0]) > 1e-6
        faces = [((high[k], high[(k + 1) % len(high)], low[(k + 1) % len(low)], low[k]), high + low)
                 for high, low in zip(rows, rows[1:]) for k in range(len(high) - (not closed))]
        if cap:
            faces.append((tuple(rows[-1]), rows[-2] + rows[-1]))
        for f, inside in faces:
            q, core = [points[v] for v in f], sum((points[v] for v in inside), Vector()) / len(inside)
            if not closed:
                core.x = 0
            normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector())
            polygons.append(f if normal.dot(sum(q, Vector()) / len(q) - core) > 0 else f[::-1])
            loose.append(part is not None)
            if part is not None:
                spots.append(sum(q, Vector()) / len(q))
                owner[len(spots) - 1] = part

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
    tube(rings)

    # A curl in front of each ear.
    tube([[(.078 + .006 * math.sin(k * 1.9) + dx * w, .040 + .006 * math.cos(k * 1.9) + dy * w, 1.606 - .038 * k) for dx, dy in ((1, 0), (-.4, .9), (-.5, -.8))]
          for k, w in enumerate((.004, .009, .010, .009, .002))])

    hinges = {}
    for number, (x, end) in enumerate(((0, 1.065), (.050, 1.085), (.094, 1.130))):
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
                at = Vector((x * (.55 if tucked else .86 + .5 * (top - z)) + (.017 * math.sin(turn) if number else 0), float(np.interp(z, (1.10, 1.33, 1.44, 1.50), (-.134, -.146, -.126, -.106))) + .010 * math.cos(turn) - (.004 if number == 1 else 0), z))
                if number:
                    rings.append([at + Vector((math.cos(turn * .5 + a) * w, math.sin(turn * .5 + a) * w * .62, 0)) for a in (0, math.pi / 2, math.pi, math.pi * 1.5)])
                else:
                    rings.append([at + Vector((0, w * .6, 0)), at + Vector((w, 0, 0)), at + Vector((0, -w * .6, 0))])
            tube(rings, (number, lower), cap=True)
            hinges[number, lower] = Vector((x, -.106 if not lower else -.142, start))

    centres = np.array(spots)
    part_at = lambda at: owner[int(np.argmin(np.linalg.norm(centres - [abs(at.x), at.y, at.z], axis=1)))]
    dangles = []
    for number in range(3):
        for title, s in (("curl", 0),) if number == 0 else ((f"curl_{number}_r", 1), (f"curl_{number}_l", -1)):
            for lower in (False, True):
                at = hinges[number, lower]
                dangles.append((title + "_end" * lower, lambda here, own=(number, lower), s=s: part_at(here) == own and here.x * s >= 0,
                                Vector((at.x * s, at.y, at.z)), title if lower else None))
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


if __name__ == "__main__":
    for name in sys.argv[1:] or ["bob", "half_up"]:
        (cosmetics.COSMETICS / name).mkdir(parents=True, exist_ok=True)
        cosmetics.build(name, *globals()[name]())
