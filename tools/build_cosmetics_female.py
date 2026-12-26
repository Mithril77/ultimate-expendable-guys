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
cosmetics.COLORS = {"bob": ("HAIR", OTHER_HAIR)}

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


if __name__ == "__main__":
    for name in sys.argv[1:] or ["bob"]:
        (cosmetics.COSMETICS / name).mkdir(parents=True, exist_ok=True)
        cosmetics.build(name, *globals()[name]())
