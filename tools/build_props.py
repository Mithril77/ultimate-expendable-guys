"""Builds prop models and their pixel textures: content/props/<id>/<id>.obj and .png.

Run after editing: pip install pillow numpy && python tools/build_props.py [id ...]
A prop is just a list of boards and nails. Unwrapping, painting, grime and shadows are automatic,
so a new wooden prop only needs a new function at the bottom.
Axes are Godot's, in metres: x right, y up, z towards the viewer.
"""
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

PROPS = Path(__file__).resolve().parent.parent / "content/props"
DENSITY = 128  # Pixels per metre, the same for everything in the game.
PAD = 4  # Spare painted pixels round each face, so neighbours don't bleed in at a distance.
SHEET = 1024
WOOD = ["17110f", "271c19", "3a2a24", "4e3a30", "654c3c", "7d604a", "96775b", "b09371"]
IRON = ["120f10", "2b2728", "8d8783"]
RUST = "4a2a1c"

rgb = lambda code: [int(code[i:i + 2], 16) for i in (0, 2, 4)]


class Board:
    """A plank: a four-cornered outline (x, y), counter-clockwise from bottom left, from z `back` to `front`.

    `taper` is how much thinner each side gets per metre of height. Boards with the same `stamp`
    share one painted texture, on all four sides. `spin` makes that texture look the same after a
    half turn (2) or quarter turn (4), for boards that land in the same spot as a neighbour's.
    """

    def __init__(self, outline, back, front, tone=0.0, taper=0.0, stamp="", spin=1):
        self.outline = np.array(outline, float)
        self.back, self.front, self.tone, self.stamp, self.spin = back, front, tone, stamp, spin
        at = lambda z: np.array([[x, y, z - np.sign(z) * taper * y] for x, y in outline], float)
        b, f = at(back), at(front)
        across, up = self.outline[1] - self.outline[0], self.outline[3] - self.outline[0]
        self.upright = np.hypot(*up) > np.hypot(*across)
        o = self.outline  # The grain follows the board's centre line.
        self.grain = np.append(o[2] + o[3] - o[0] - o[1] if self.upright else o[1] + o[2] - o[0] - o[3], 0.0)
        self.faces = [(f, False), (b[::-1], False)]
        for i in range(4):
            j = (i + 1) % 4
            # Sides 0 and 2 are the sawn ends of an upright board, 1 and 3 those of a level one.
            self.faces.append((np.array([b[i], b[j], f[j], f[i]]), spin == 4 or (i % 2 == 0) == self.upright))

    def contains(self, p):
        inside = (p[..., 2] > self.back) & (p[..., 2] < self.front)
        for a, b in zip(self.outline, np.roll(self.outline, -1, 0)):
            inside &= (b[0] - a[0]) * (p[..., 1] - a[1]) - (b[1] - a[1]) * (p[..., 0] - a[0]) > 0
        return inside


def paint(rng, corners, normal, u, v, origin, size, board, sawn, boards, nails, flat):
    """Paints one face. Works in brightness, then picks from the palette so the pixels stay chunky."""
    w, h = size
    px, py = np.meshgrid(np.arange(w) + .5 - PAD, np.arange(h) + .5 - PAD)
    world = origin + (px[..., None] * u + py[..., None] * v) / DENSITY
    tone = np.full((h, w), .56 + board.tone)

    # Grain: flat colour with a few long streaks, one palette step lighter or darker.
    for _ in range(max(1, w // 5)):
        x, y = rng.integers(0, w), rng.integers(-40, h)
        tone[max(y, 0):y + rng.integers(48, 240), x:x + rng.choice([1, 2, 2, 3])] += rng.choice([-.12, -.12, .12])
    # Grit: short flecks, smudges of dirt stretched along the grain, and grubby ends.
    for _ in range(w * h // 700):
        x, y = rng.integers(0, w), rng.integers(0, h)
        tone[y:y + rng.integers(6, 28), x:x + rng.choice([1, 2])] += rng.choice([-.12, -.12, .12])
    ragged = lambda low, high: np.repeat(rng.integers(low, high, w // 3 + 1), 3)[:w]
    if not sawn:
        for _ in range(rng.integers(0, 2 + w * h // 20000)):
            x, y, wide, tall = rng.integers(0, w), rng.integers(0, h), rng.integers(8, 20), rng.integers(24, 68)
            reach = tall * np.sqrt(np.clip(1 - ((np.arange(w) - x) / wide) ** 2, 0, 1)) + ragged(-10, 12)
            tone[(abs(py + PAD - y) < reach) & (abs(px + PAD - x) < wide)] -= .1
        tone[(py < ragged(4, 28)) | (py > h - 2 * PAD - ragged(4, 28))] -= .1
    if sawn:
        tone += .08

    # Splits running in from the ends.
    if not sawn and w > 40 + 2 * PAD:
        for _ in range(rng.integers(1, 4)):
            x, length = rng.integers(PAD + 8, w - PAD - 8), rng.integers(24, 120)
            rows = range(PAD, PAD + length) if rng.random() < .5 else range(h - PAD - length, h - PAD)
            for y in rows:
                if 0 <= y < h:
                    # Widest at the end of the board.
                    tone[y, x:x + 1 + int(3 * (1 - min(y - PAD, h - PAD - y) / length))] -= .27
                if rng.random() < .12:
                    x = int(np.clip(x + rng.choice([-1, 1]), 1, w - 4))
        if rng.random() < .3 and h > 160:  # A knot.
            x, y = rng.integers(PAD + 14, w - PAD - 14), rng.integers(48, h - 48)
            d = np.hypot(px + PAD - x, (py + PAD - y) * .7)
            tone[d < 12.8] += .07
            tone[d < 9.6] -= .22
            tone[(d > 5) & (d < 6.5)] += .13

    # Worn edges: light catches the upper ones, dirt gathers on the rest.
    centre = corners.mean(0)
    for a, b in zip(corners, np.roll(corners, -1, 0)):
        if np.linalg.norm(b - a) < 1e-6:
            continue
        out = np.cross(b - a, normal)
        out /= np.linalg.norm(out)
        out *= np.sign((a - centre) @ out)
        lit = out[1] > .5 or out[0] < -.5 or board.spin > 1
        depth = (a - world) @ out * DENSITY
        # Two pixels deep, with chips along the way.
        worn = depth < rng.choice([1, 2, 2, 3, 4], w + h)[((px + py + 2 * PAD) // 11).astype(int)]
        tone[worn] += .13 if lit else -.26

    # Shadow under and beside whatever sits on top of this face.
    for other in boards:
        if other is not board:
            for drop, dark in ((.035, .16), (.085, .12)):
                tone[other.contains(world + normal * .012 + [-drop * .5, drop, 0])] -= dark

    # Mud splashed up from the ground, with a ragged top.
    height = 0 if flat else np.kron(rng.uniform(.25, .6, w // 7 + 1), np.ones(7))[:w]
    if not flat:
        tone -= np.clip(height - world[..., 1], 0, .5) * .5

    ramp = np.array([rgb(c) for c in WOOD])
    image = ramp[np.clip(tone * len(WOOD), 0, len(WOOD) - 1).astype(int)]

    for point, facing in nails:
        if facing @ normal < .9 or abs((point - corners[0]) @ normal) > .01:
            continue
        x = int(round((point - origin) @ u * DENSITY)) + PAD
        y = int(round((point - origin) @ v * DENSITY)) + PAD
        if not (PAD < x < w - PAD and PAD < y < h - PAD):
            continue
        # Screen directions, whichever way the face was turned to run along the grain.
        dot = lambda dx, dy, c: image.__setitem__((
            np.clip(y + int(round(np.array([dx, dy, 0]) @ v)), 0, h - 1),
            np.clip(x + int(round(np.array([dx, dy, 0]) @ u)), 0, w - 1)), rgb(c))
        for drip in range(3, 6 + rng.integers(2, 14)):
            dot(0, -drip, RUST)
            if drip < 6:
                dot(1, -drip, RUST)
        for dx, dy in np.ndindex(6, 6):  # A square head, lit from the top left.
            if not (dx in (0, 5) and dy in (0, 5)):
                dot(dx - 2, dy - 3, IRON[0 if dy < 2 or dx > 3 else 2 if dy > 3 and dx < 3 else 1])
    if board.spin == 4 and w == h:
        for y, x in np.ndindex(h, w):
            image[y, x] = image[min((y, x), (x, h - 1 - y), (h - 1 - y, w - 1 - x), (w - 1 - x, y))]
    elif board.spin > 1:
        image[h - h // 2:] = image[:h // 2][::-1, ::-1]
        if h % 2:
            image[h // 2, w - w // 2:] = image[h // 2, :w // 2][::-1]
    return image


def build(name, boards, nails, flat=False):
    """`flat` lays the prop down, so that its front faces up."""
    turn = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]]) if flat else np.eye(3)
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    islands, stamps = [], {}
    for board in boards:
        for corners, sawn in board.faces:
            normal = np.cross(corners[1] - corners[0], corners[3] - corners[0])
            normal /= np.linalg.norm(normal)
            along = np.array([0, 0, 1.0]) if sawn else board.grain
            along = along - (along @ normal) * normal
            v = along / np.linalg.norm(along)
            if sawn:
                v = np.cross(normal, v)
            u = np.cross(v, normal)
            spots = np.stack([corners @ u, corners @ v], 1)
            low = spots.min(0)
            size = np.ceil(np.round((spots.max(0) - low) * DENSITY, 3)).astype(int) + 2 * PAD
            origin = u * low[0] + v * low[1] + normal * (corners[0] @ normal)
            key = (board.stamp, *size, sawn) if board.stamp else len(islands)
            if key not in stamps:
                stamps[key] = len(islands), paint(rng, corners, normal, u, v, origin, size, board, sawn, boards, nails, flat)
            islands.append((*stamps[key], corners @ turn.T, turn @ normal, (spots - low) * DENSITY + PAD))

    # Pack the faces in rows, tallest first.
    x = y = row = 0
    spots = {}
    for i, image in sorted(stamps.values(), key=lambda stamp: -stamp[1].shape[0]):
        h, w = image.shape[:2]
        if x + w > SHEET:
            x, y, row = 0, y + row, 0
        spots[i] = (x, y)
        x, row = x + w, max(row, h)
    tall = -(-(y + row) // 4) * 4
    sheet = np.zeros((tall, SHEET, 3), np.uint8)
    lines, uvs, normals, polygons = [], [], [], []
    for i, (first, image, corners, normal, points) in enumerate(islands):
        x, y = spots[first]
        sheet[y:y + image.shape[0], x:x + image.shape[1]] = image
        for corner, (s, t) in zip(corners, points):
            lines.append("v %.4f %.4f %.4f" % tuple(corner))
            uvs.append("vt %.6f %.6f" % ((x + s) / SHEET, 1 - (y + t) / tall))
        normals.append("vn %.4f %.4f %.4f" % tuple(normal))
        polygons.append("f " + " ".join(f"{4 * i + k}/{4 * i + k}/{i + 1}" for k in (1, 2, 3, 4)))
    folder = PROPS / name
    (folder / f"{name}.obj").write_text("\n".join(lines + uvs + normals + polygons) + "\n", newline="\n")
    Image.fromarray(sheet).save(folder / f"{name}.png")
    print(f"{name}: {len(polygons) * 2} triangles, {SHEET}x{tall} texture")


# --- Props ---------------------------------------------------------------------------


def wall():
    """Wood Wall: rough upright planks between two posts, nailed rails on both sides, and a crooked patch.

    The posts overhang the tile to cover the seam or corner where walls meet. Everything upright
    pokes past 4 m and is thinner there than at its foot, so it slots into a wall stacked on top.
    Two walls put posts in the same spot, so posts look the same from every side and don't flicker.
    """
    rng = np.random.default_rng(7)
    boards, nails = [], []
    widths = rng.uniform(.75, 1.25, 8)
    seams = np.concatenate([[0], np.cumsum(widths / widths.sum())]) * 4 - 2
    # Neighbours share a slightly leaning seam, so nobody can see through a wall that blocks shots.
    lean = np.append(np.insert(rng.uniform(-.045, .045, 7), 0, 0), 0)
    for i in range(8):
        left, right = seams[i], seams[i + 1]
        top = rng.uniform(4.02, 4.08, 2)
        boards.append(Board([(left + lean[i], 0), (right + lean[i + 1], 0), (right - lean[i + 1], top[1]),
            (left - lean[i], top[0])], -rng.uniform(.055, .065), rng.uniform(.055, .065), rng.uniform(-.11, .1), .005))
    foot, head = .145, .125
    for x in (-2, 2):
        boards.append(Board([(x - foot, 0), (x + foot, 0), (x + head, 4.12), (x - head, 4.12)],
            -foot, foot, -.05, (foot - head) / 4.12, "post"))

    def rail(x0, x1, y0, y1, half, side, tone):
        near, far = .03, rng.uniform(.088, .1)
        back, front = (near, far) if side > 0 else (-far, -near)
        boards.append(Board([(x0, y0 - half), (x1, y1 - half), (x1, y1 + half), (x0, y0 + half)], back, front, tone))
        for a, b in zip(seams, seams[1:]):
            middle = (a + b) / 2
            if x0 + .1 < middle < x1 - .1:
                y = y0 + (y1 - y0) * (middle - x0) / (x1 - x0)
                for dx, dy in ((-.08, .06), (.08, -.06)):
                    nails.append((np.array([middle + dx, y + dy, side * far]), np.array([0, 0, side])))

    for side in (1, -1):
        rail(-2, 2, .78, .74, .17, side, .06)
        rail(-2, 2, 3.1, 3.16, .17, side, .03)
        rail(-side - .85, -side + .85, 1.75, 2.1, .15, side, .13)
    return boards, nails


def floor():
    """Wood Floor: planks nailed to three joists, in a frame. Drawn standing up, then laid down.

    The frame overhangs the tile and covers the joins with other floors and the tops of walls. Its
    boards look the same from either end, because the next floor puts one in the same spot.
    """
    rng = np.random.default_rng(3)
    boards, nails = [], []
    widths = rng.uniform(.8, 1.2, 8)
    seams = np.concatenate([[0], np.cumsum(widths / widths.sum())]) * 3.8 - 1.9
    joists = [-.95, 0, .95]
    for y in joists:
        boards.append(Board([(-1.9, y - .15), (1.9, y - .15), (1.9, y + .15), (-1.9, y + .15)], -.09, -.03, .06))
    last = None
    for a, b in zip(seams, seams[1:]):
        # Most rows are two planks meeting over a joist, never the same one as the row before.
        joint = rng.choice([j for j in [*joists, 1.9] if j != last])
        last = joint
        for low, high in ((-1.9, joint), (joint, 1.9)):
            if low == high:
                continue
            top = rng.uniform(.085, .1)
            boards.append(Board([(a, low), (b, low), (b, high), (a, high)], -.05, top, rng.uniform(-.11, .1)))
            for y in joists:
                if low <= y <= high:
                    y += .08 * (int(y == low) - int(y == high))
                    for x in (a + .1, b - .1):
                        nails.append((np.array([x, y, top]), np.array([0, 0, 1])))
        for y in joists:
            nails.append((np.array([(a + b) / 2, y, -.09]), np.array([0, 0, -1])))
    # Whole pixels, so the matching boards of two floors line up exactly.
    half, end = 18 / DENSITY, 2 - 18 / DENSITY
    for s in (-2, 2):
        boards.append(Board([(-end, s - half), (end, s - half), (end, s + half), (-end, s + half)],
            -.1, 28 / DENSITY - .1, -.05, stamp="beam", spin=2))
        boards.append(Board([(s - half, -end), (s + half, -end), (s + half, end), (s - half, end)],
            -.1, 28 / DENSITY - .1, -.05, stamp="beam", spin=2))
        for t in (-2, 2):
            boards.append(Board([(s - half, t - half), (s + half, t - half), (s + half, t + half), (s - half, t + half)],
                -.105, 32 / DENSITY - .105, 0, stamp="corner", spin=4))
    return boards, nails, True


for name in sys.argv[1:] or ["wall", "floor"]:
    build(name, *globals()[name]())
