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
    `keep` lists the faces to build: front, back, then the outline's sides from the bottom round.
    """

    def __init__(self, outline, back, front, tone=0.0, taper=0.0, stamp="", spin=1, keep=range(6)):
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
        self.faces = [self.faces[i] for i in keep]

    def contains(self, p):
        inside = (p[..., 2] > self.back) & (p[..., 2] < self.front)
        for a, b in zip(self.outline, np.roll(self.outline, -1, 0)):
            inside &= (b[0] - a[0]) * (p[..., 1] - a[1]) - (b[1] - a[1]) * (p[..., 0] - a[0]) > 0
        return inside


def paint(rng, corners, normal, u, v, origin, size, board, sawn, boards, nails, ground):
    """Paints one face. Works in brightness, then picks from the palette so the pixels stay chunky."""
    w, h = size
    px, py = np.meshgrid(np.arange(w) + .5 - PAD, np.arange(h) + .5 - PAD)
    world = origin + (px[..., None] * u + py[..., None] * v) / DENSITY
    tone = np.full((h, w), .56 + board.tone)

    # Grain and grit, painted like the character: broad, tapered strokes on flat colour. Light and
    # dark each move a pixel one palette step, whatever overlaps.
    def strokes(count, width, length):
        """Marks along the grain, widest in the middle."""
        on = np.zeros((h, w), bool)
        for _ in range(rng.poisson(count)):
            reach, lean = rng.uniform(*length), rng.uniform(-4, 4)
            t = (py + PAD - rng.uniform(-reach / 2, h)) / reach
            half = rng.uniform(*width) / 2 * np.sin(np.pi * np.clip(t, 0, 1))
            on |= abs(px + PAD - rng.uniform(0, w) - lean * t) < half
        return on

    ragged = lambda low, high: np.repeat(rng.integers(low, high, w // 5 + 1), 5)[:w]
    light = strokes(w * h / 7000, (3, 8), (70, 260))
    dark = strokes(w * h / 4500, (3, 8), (70, 260)) | strokes(w * h / 5000, (3, 5), (14, 40))
    if not sawn:
        dark |= strokes(w * h / 26000, (9, 16), (110, 260))  # Smudges of dirt.
        dark |= (py < ragged(4, 26)) | (py > h - 2 * PAD - ragged(4, 26))  # Grubby ends.
    tone += .125 * light - .125 * dark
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
    if ground:
        height = np.kron(rng.uniform(.25, .6, w // 7 + 1), np.ones(7))[:w]
        tone -= np.clip(height - ground(world), 0, .5) * .5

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


def build(name, parts, muddy=True):
    """Each part is (boards, nails, turn, offset): drawn standing up, then turned and moved into place."""
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    islands, stamps = [], {}
    for boards, nails, turn, offset, board in [(*part, board) for part in parts for board in part[0]]:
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
                # Shared textures come out the same in every prop, so a wall's post matches a door's.
                brush = np.random.default_rng(zlib.crc32(" ".join(map(str, key)).encode())) if board.stamp else rng
                ground = (lambda p: (p @ turn.T + offset)[..., 1]) if muddy and abs((turn @ normal)[1]) < .5 else None
                stamps[key] = len(islands), paint(brush, corners, normal, u, v, origin, size, board, sawn, boards, nails, ground)
            islands.append((*stamps[key], corners @ turn.T + offset, turn @ normal, (spots - low) * DENSITY + PAD))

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
STANDING, LAID = np.eye(3), np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])
HERE = np.zeros(3)


def lanes(rng, low, high, count, uneven):
    """Edges of planks of uneven width, side by side."""
    widths = rng.uniform(1 - uneven, 1 + uneven, count)
    return np.concatenate([[0], np.cumsum(widths / widths.sum())]) * (high - low) + low


def level(x0, x1, y0, y1, half):
    """The outline of a board running from left to right, `half` its width to either side."""
    return [(x0, y0 - half), (x1, y1 - half), (x1, y1 + half), (x0, y0 + half)]


def upright(seed, rails, height=4.0, foot=.145, hole=None):
    """Rough upright planks between two posts, with nailed rails on both sides.

    The posts overhang the tile to cover the seam or corner where walls meet. Everything upright
    pokes past 4 m and is thinner there than at its foot, so it slots into a wall stacked on top.
    Two walls put posts in the same spot, so posts look the same from every side and don't flicker.
    `hole` is an opening (x0, x1, y0, y1), framed on both sides.
    """
    rng = np.random.default_rng(seed)
    boards, nails = [], []
    if hole:
        x0, x1, y0, y1 = hole
        spans = [(-2, x0 - .03, 3), (x0 - .03, x1 + .03, 3), (x1 + .03, 2, 3)]
    else:
        spans = [(-2, 2, 8)]
    middles = []
    for low, high, count in spans:
        seams = lanes(rng, low, high, count, .25)
        middles.extend((seams[1:] + seams[:-1]) / 2)
        # Neighbours share a slightly leaning seam, so nobody can see through a wall that blocks shots.
        lean = np.append(np.insert(rng.uniform(-.045, .045, count - 1), 0, 0), 0)
        for i in range(count):
            left, right = [lambda y, i=i: seams[i] + lean[i] * (1 - 2 * y / height) for i in (i, i + 1)]
            top = height + (rng.uniform(.02, .08, 2) if height == 4 else rng.uniform(-.07, -.04, 2))
            pieces = [(0, *top)]
            if hole and low == x0 - .03:
                pieces = [(0, y0 - .03, y0 - .03)] * (y0 > 0) + [(y1 + .03, *top)]
            for bottom, a, b in pieces:
                boards.append(Board([(left(bottom), bottom), (right(bottom), bottom), (right(b), b), (left(a), a)],
                    -rng.uniform(.055, .065), rng.uniform(.055, .065), rng.uniform(-.11, .1), .005))
    tall = height + (.12 if height == 4 else .08)
    head = foot - .02 * tall / 4.12
    for x in (-2, 2):
        boards.append(Board([(x - foot, 0), (x + foot, 0), (x + head, tall), (x - head, tall)],
            -foot, foot, -.05, .02 / 4.12, "post"))

    for side in (1, -1):
        for x0_, x1_, a, b, half, tone in rails(side):
            near, far = .03, rng.uniform(.088, .1)
            boards.append(Board(level(x0_, x1_, a, b, half), *((near, far) if side > 0 else (-far, -near)), tone))
            for middle in middles:
                if x0_ + .1 < middle < x1_ - .1:
                    y = a + (b - a) * (middle - x0_) / (x1_ - x0_)
                    for dx, dy in ((-.08, .06), (.08, -.06)):
                        nails.append((np.array([middle + dx, y + dy, side * far]), np.array([0, 0, side])))

    if hole:
        bars = [y1 + .085] + [y0 - .085] * (y0 > 0)
        for y in bars:
            boards.append(Board(level(x0 - .24, x1 + .24, y, y, .085), -.13, .13, .08))
        for x in (x0 - .16, x1):
            boards.append(Board([(x, y0), (x + .16, y0), (x + .16, y1), (x, y1)], -.12, .12, .04))
        for side in (1, -1):
            facing = np.array([0, 0, side])
            for x in (x0 - .08, x1 + .08):
                nails.extend((np.array([x, y, side * .13]), facing) for y in bars)
                nails.extend((np.array([x, y, side * .12]), facing) for y in (y0 + .25, y1 - .2))
    return boards, nails


def wall():
    """Wood Wall, with a crooked patch on each side."""
    return [(*upright(7, lambda side: [(-2, 2, .78, .74, .17, .06), (-2, 2, 3.1, 3.16, .17, .03),
        (-side - .85, -side + .85, 1.75, 2.1, .15, .13)]), STANDING, HERE)],


def half_wall():
    """Wood Half-Wall, with a board along the top. Its posts are a hair thicker, to cover a full wall's."""
    boards, nails = upright(11, lambda side: [(-2, 2, .52, .48, .15, .06), (-2, 2, 1.42, 1.46, .15, .03)], 2.0, .149)
    boards.append(Board(level(-2, 2, 1.955, 1.955, .045), -.135, .135, .1))
    return [(boards, nails, STANDING, HERE)],


def window():
    """Wood Window: a wall with an empty opening. Keep it in step with the scene's collision."""
    return [(*upright(13, lambda side: [(-2, 2, .74, .78, .17, .06), (-2, 2, 3.16, 3.1, .17, .03)],
        hole=(-.8, .8, 1.2, 2.7)), STANDING, HERE)],


def door():
    """Wood Door: a wall with an empty doorway. Keep it in step with the scene's collision."""
    return [(*upright(17, lambda side: [(-2, -.85, .78, .75, .17, .06), (.85, 2, .75, .78, .17, .06),
        (-2, 2, 3.1, 3.16, .17, .03)], hole=(-.75, .75, 0, 2.7)), STANDING, HERE)],


def decking(rng, x, y, joists):
    """Planks running up from y[0] to y[1], nailed to joists behind them. Their tops are at .085 to .1."""
    boards, nails = [], []
    seams = lanes(rng, *x, 8, .2)
    for j in joists:
        boards.append(Board(level(*x, j, j, .15), -.09, -.03, .06))
    last = None
    for a, b in zip(seams, seams[1:]):
        # Most rows are two planks meeting over a joist, never the same one as the row before.
        joint = rng.choice([j for j in [*joists, y[1]] if j != last])
        last = joint
        for low, high in ((y[0], joint), (joint, y[1])):
            if low == high:
                continue
            top = rng.uniform(.085, .1)
            boards.append(Board([(a, low), (b, low), (b, high), (a, high)], -.05, top, rng.uniform(-.11, .1)))
            for j in joists:
                if low <= j <= high:
                    j += .08 * (int(j == low) - int(j == high))
                    for nail in (a + .1, b - .1):
                        nails.append((np.array([nail, j, top]), np.array([0, 0, 1])))
        for j in joists:
            nails.append((np.array([(a + b) / 2, j, -.09]), np.array([0, 0, -1])))
    return boards, nails


def floor():
    """Wood Floor: planks nailed to three joists, in a frame.

    The frame overhangs the tile and covers the joins with other floors and the tops of walls. Its
    boards look the same from either end, because the next floor puts one in the same spot.
    """
    boards, nails = decking(np.random.default_rng(3), (-1.9, 1.9), (-1.9, 1.9), [-.95, 0, .95])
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
    return [(boards, nails, LAID, HERE)], False


def ramp():
    """Wood Ramp: decking between two beams, with cleats for grip. Climbs a wall's height in one tile.

    Its top runs from .1 above the ground at the front to .1 above the wall behind, level with floors
    there. It stays inside its tile at the sides, so it doesn't poke through walls.
    The scene's collision is about 1 cm low at the foot, or players snag where one ramp meets the next.
    """
    rng = np.random.default_rng(5)
    long = 4 * 2 ** .5
    boards, nails = decking(rng, (-1.76, 1.76), (0, long), np.linspace(.5, long - .5, 5))
    for x in (-2, 1.72):
        boards.append(Board([(x, 0), (x + .28, 0), (x + .28, long), (x, long)], -.1, .115, -.05))
    for i, y in enumerate(np.arange(.95, long - .4, .75)):
        a, b = y + rng.uniform(-.03, .03, 2)
        boards.append(Board(level(-1.72, 1.72, a, b, .06), .05, .13, .1))
        for x in (-1.45, -.5, .5, 1.45):
            nails.append((np.array([x, (a + b) / 2, .13]), np.array([0, 0, 1])))
    slope = np.array([[1, 0, 0], [0, .5 ** .5, .5 ** .5], [0, -.5 ** .5, .5 ** .5]])
    # The planks' tops, .1 in front of the drawing, land on the slope.
    return [(boards, nails, slope, np.array([0, .1, 2]) - slope @ [0, 0, .1])], False


def box():
    """Wood Box: a 2 m crate. Six framed panels, built without the faces hidden inside."""
    rng = np.random.default_rng(9)
    parts = []
    quarter = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]])
    for turn in (STANDING, quarter, quarter @ quarter, quarter.T, LAID, LAID.T):
        seams = lanes(rng, -.9, .9, 5, .2)
        boards = [Board([(a, -.9), (b, -.9), (b, .9), (a, .9)], .8, rng.uniform(.915, .93), rng.uniform(-.11, .1),
            keep=(0, 3, 5)) for a, b in zip(seams, seams[1:])]
        way = rng.choice([-1, 1])
        boards.append(Board(level(-.86, .86, -.7 * way, .7 * way, .13), .9, .965, .03, keep=(0, 2, 4)))
        for s, inner in ((-1, 4), (1, 2)):
            boards.append(Board(level(-.8, .8, s * .9, s * .9, .1), .9, .99, .08, keep=(0, inner)))
        for s, inner in ((-1, 3), (1, 5)):
            boards.append(Board([(s * .9 - .1, -1), (s * .9 + .1, -1), (s * .9 + .1, 1), (s * .9 - .1, 1)], .9, 1, .05, keep=(0, inner)))
        out = np.array([0, 0, 1])
        nails = [(np.array([x, y, 1]), out) for x in (-.9, .9) for y in (-.93, -.86, .86, .93)]
        nails += [(np.array([(a + b) / 2, y, .99]), out) for a, b in zip(seams, seams[1:]) for y in (-.9, .9)]
        parts.append((boards, nails, turn, np.array([0, 1, 0])))
    return parts,


for name in sys.argv[1:] or ["wall", "half_wall", "window", "door", "floor", "ramp", "box"]:
    build(name, *globals()[name]())
