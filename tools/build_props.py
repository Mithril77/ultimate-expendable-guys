"""Builds prop models and their pixel textures: content/props/<id>/<id>.obj and .png.

Run after editing: pip install pillow numpy && python tools/build_props.py [id ...]
A prop is just a list of boards and nails. Unwrapping, painting, grime and shadows are automatic,
so a new wooden prop only needs a new function at the bottom.
Axes are Godot's, in metres: x right, y up, z towards the viewer.
"""
import sys
import tempfile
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
STONE = ["131316", "232429", "35363b", "49494d", "5f5e5f", "76736f", "8e8981", "a8a196"]
OLD_STONE = ["0d0d0f", "17181a", "222326", "2d2e32", "3a3b3f", "48494d", "58595d", "6a6b6f"]
OLD_MOSS = ["10170d", "1a2614", "26361b", "354a23", "47602c", "5b7536", "728a43", "8ca056"]
STEEL = ["16161a", "25272c", "383b41", "4d5157", "656a70", "81868b", "a0a4a8", "c0c3c6"]
RUSTY = ["18110f", "271a16", "38241c", "4a2f23", "5d3b2a", "704935", "836050", "9c8072"]
CLOTH = {"green": ["0c1a12", "12291b", "193a25", "214c30", "2b5f3c", "397349", "4e8a5b", "6ba274"],
    "red": ["1f0b0b", "331010", "4a1616", "631d1c", "7c2724", "95352f", "ab4a40", "c06a5c"]}
CREAM = ["2a241b", "473d2d", "665842", "857459", "a28f70", "bba888", "cfbea0", "dfd1b7"]
ROTTEN = ["12100e", "1f1c18", "2f2a24", "403a31", "524a3e", "655c4d", "7a705e", "92866f"]
# Smooth stuff, painted in a few flat tones by paint_plain.
PLAIN = {"ice": ["1d3a4d", "2c5a73", "3f7c97", "5a9db5", "7bbccd", "9dd4de", "c2e8ec", "e6f7f6"], "padding": CLOTH["red"],
    "enamel": ["2b2c2b", "4a4b48", "6b6c67", "8b8c85", "a7a79f", "bfbeb4", "d3d1c7", "e6e3d8"],
    "black": ["0a0a0b", "0e0e10", "131316", "19191c", "202024", "29292d", "343438", "414145"],
    "rope": CREAM, "steel": STEEL, "ember": ["5a1a0e", "8a2a12", "b8341a", "d9521c", "f0701e", "f88f2c", "ffb43c", "ffe9a0"],
    "pig": ["3a1d1c", "5c302d", "824944", "a5645c", "c07f74", "d3988b", "e3b0a2", "f0c8ba"],
    "mud": ["1a110c", "2a1c13", "3b281b", "4c3524", "5e432e", "70523a", "846448", "9a7a5b"]}
PLAIN["balloon"] = ["2a1412", "3f1d1a", "552824", "6a332e", "7c403a", "8e5048", "a0655a", "b58173"]
PLAIN["cast iron"] = ["060607", "0b0b0c", "111112", "18181a", "202022", "2a2a2c", "373739", "4c4c4e"]
PLAIN["dark iron"] = ["0b0c0f", "14161a", "1e2126", "2a2d34", "383c45", "494e58", "5f6570", "7c838e"]
PLAIN["polished steel"] = ["7c838c", "a0a8b2", "c0c7cf", "d4dce4", "e4e9ef", "eff3f7", "f8fafc", "ffffff"]
PLAIN["potion"] = ["160d1e", "24142f", "341e43", "472a59", "5b3970", "714c86", "8b659d", "ab8aba"]
PLAIN["red potion"] = ["220a0c", "3a0f12", "551619", "731d20", "932629", "ad3835", "c55a50", "da8a7a"]
PLAIN["green potion"] = ["0e1c0c", "183013", "24481b", "326225", "427d30", "579840", "78b45c", "a2d088"]
PLAIN["bile potion"] = ["12120a", "201f10", "323017", "47431f", "5f5829", "7b7137", "9b904e", "c2b87c"]
PLAIN["gold potion"] = ["2e1d08", "4c310c", "6e4911", "926417", "b5811f", "d19d33", "e4ba5a", "f2d58c"]
PLAIN["steel potion"] = ["14181e", "20272f", "2f3943", "414d59", "566470", "6f7e8b", "8d9ba7", "b3bfc8"]
PLAIN["hockey blue"] = ["0a1430", "0f1f49", "152c64", "1c3b80", "264c9b", "3a62b2", "5b80c6", "88a5da"]
PLAIN["hockey yellow"] = ["3a2c08", "5e470c", "866612", "ab8419", "cda024", "e2b93c", "eecd63", "f7e094"]
PLAIN["glass"] = ["26302f", "384644", "4c5e5b", "647975", "7f9590", "9cb0aa", "bccbc6", "dfe8e4"]
PLAIN["tan"] = ["2c2318", "463826", "624f36", "7d6748", "96805c", "ab9570", "c0ab86", "d5c3a0"]
PLAIN["sniper green"] = ["12190f", "1d2918", "2a3b22", "384e2d", "486239", "5a7748", "6f8d5b", "8aa575"]
PLAIN["olive"] = ["12140e", "1d2116", "2a301f", "394029", "495134", "5b6440", "71794f", "8c9267"]
PLAIN["pony"] = ["24140c", "3a2315", "523420", "6e452c", "8a5a3a", "a2704c", "b98a62", "d0a980"]
PLAIN["rat"] = ["171311", "241d1a", "332a25", "443932", "564941", "695a50", "7e6d61", "978577"]
PLAIN["mane"] = ["0d0a09", "15100e", "1e1713", "281f19", "32271f", "3d3027", "4a3b30", "594839"]
PLAIN["tack"] = ["1a100b", "271810", "352116", "442b1c", "543724", "66452e", "7a563b", "8f694b"]
PLAIN["wolf"] = ["121214", "1d1d20", "2a2a2d", "39383a", "4a4748", "5e5957", "78716b", "9a9186"]
PLAIN["raw meat"] = ["1f0708", "360c0d", "4f1313", "6b1c1a", "852823", "9c3a31", "b35547", "cc8270"]
PLAIN["rat skin"] = ["3d1f1e", "5c3230", "7a4744", "965d58", "b0756e", "c48d84", "d5a69c", "e4c0b6"]
PLAIN["firecracker"] = ["1f0606", "300909", "430d0c", "56110f", "6a1613", "7d1f1a", "922e26", "a84538"]
PLAIN["duct tape"] = ["3c4a57", "4c5c6b", "5d6f7f", "6e8292", "8095a5", "90a4b3", "a3b7c5", "bccdd8"]
PLAIN["cardboard"] = ["2e2013", "46321e", "5f462c", "785a3a", "8f6d48", "a58058", "b9946b", "ccab83"]
PLAIN["hay"] = ["382a10", "574219", "785c23", "98762e", "b5903c", "cda94e", "e0c168", "eed788"]
PLAIN["grave stone"] = ["141614", "20231f", "2d312b", "3b4039", "4a5047", "5b6156", "6e7467", "848a7b"]
PLAIN["grave grass"] = ["090d08", "0e150c", "141d10", "1b2714", "233119", "2c3d1f", "384a28", "475a33"]
PLAIN["ash mud"] = ["0e0e0f", "171718", "212122", "2c2c2c", "393938", "484746", "595856", "6c6a67"]
PLAIN["plague grass"] = ["0e0f07", "17190b", "21240f", "2f3315", "3c411a", "4c5220", "5e652a", "747b38"]
PLAIN["dead flesh"] = ["24281f", "373b31", "4b5041", "626852", "787f67", "90967b"]
PLAIN["grave mud"] = ["0f0b08", "17110d", "201812", "2a2018", "35291f", "433528", "534334", "655342"]
RUST = ["1c100c", "2f1b12", "442819", "5a3722", "6e462d", "81573b", "946c50", "a88770"]  # Brighter than RUSTY, for "rusty".
MOSS = ["11140f", "1e2317", "2d3420", "40472b", "565d37", "6d7345", "858a56", "9fa06b"]

rgb = lambda code: [int(code[i:i + 2], 16) for i in (0, 2, 4)]


class Board:
    """A plank: a four-cornered outline (x, y), counter-clockwise from bottom left, from z `back` to `front`.

    `taper` is how much thinner each side gets per metre of height. Boards with the same `stamp`
    share one painted texture, on all four sides. `spin` makes that texture look the same after a
    half turn (2) or quarter turn (4), for boards that land in the same spot as a neighbour's.
    `stone` makes it masonry: a Masonry to cut its front and back from, "stack" for a pile of single
    blocks, or "block" for one stone. "iron" makes it metal, "rusty" old metal, "green" or "red" banner cloth, "rotten" old wood, and a name from PLAIN that.
    `decal` paints on top of it: a function that gets the picture and where each pixel is in the finished prop.
    `swatch` is (name, width, height, x, y): the front and back are cut from one shared painting of that size in metres,
    starting x and y into it, so big walls and roofs don't each need their own.
    `keep` lists the faces to build: front, back, then the outline's sides from the bottom round.
    Set `old` on stone to make it darker and overgrown, with bigger blocks in its stacks.
    """
    old = False

    def __init__(self, outline, back, front, tone=0.0, taper=0.0, stamp="", spin=1, keep=range(6), stone=None, decal=None, swatch=None):
        self.outline = np.array(outline, float)
        self.back, self.front, self.tone, self.stamp, self.spin, self.stone = back, front, tone, stamp, spin, stone
        self.decal, self.swatch = decal, swatch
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

    tone -= shadows(world, normal, board, boards)

    # Mud splashed up from the ground, with a ragged top.
    if ground:
        height = np.kron(rng.uniform(.25, .6, w // 7 + 1), np.ones(7))[:w]
        tone -= np.clip(height - ground(world), 0, .5) * .5

    ramp = np.array([rgb(c) for c in (ROTTEN if board.stone == "rotten" else WOOD)])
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
            dot(0, -drip, RUST[2])
            if drip < 6:
                dot(1, -drip, RUST[2])
        for dx, dy in np.ndindex(6, 6):  # A square head, lit from the top left.
            if not (dx in (0, 5) and dy in (0, 5)):
                dot(dx - 2, dy - 3, IRON[0 if dy < 2 or dx > 3 else 2 if dy > 3 and dx < 3 else 1])
    return spun(image, board.spin)


def shadows(world, normal, board, boards):
    """How much darker each pixel is, under and beside whatever sits on top of this face."""
    dark = np.zeros(world.shape[:2])
    for other in boards:
        if other is not board:
            for drop, amount in ((.035, .16), (.085, .12)):
                dark[other.contains(world + normal * .012 + [-drop * .5, drop, 0])] += amount
    return dark


def spun(image, spin):
    """Makes a texture look the same after a half or quarter turn."""
    h, w = image.shape[:2]
    if spin == 4 and w == h:
        for y, x in np.ndindex(h, w):
            image[y, x] = image[min((y, x), (x, h - 1 - y), (h - 1 - y, w - 1 - x), (w - 1 - x, y))]
    elif spin > 1:
        image[h - h // 2:] = image[:h // 2][::-1, ::-1]
        if h % 2:
            image[h // 2, w - w // 2:] = image[h // 2, :w // 2][::-1]
    return image


class Masonry:
    """Rows of uneven stones covering x[0] to x[1] and y[0] to y[1]."""

    def __init__(self, rng, x, y, rows, lengths):
        def split(low, high, sizes):
            edges = [low]
            while edges[-1] < high - sizes[0]:
                edges.append(edges[-1] + rng.uniform(*sizes))
            return np.array(edges[:-1] + [high]) if high - edges[-1] < sizes[0] else np.array(edges + [high])
        self.rows = split(*y, rows)
        self.joints = [split(x[0] - rng.uniform(0, lengths[0]), x[1], lengths) for _ in self.rows[1:]]

    def find(self, a, b):
        """The stone at each point, and the distances to its left, right, bottom and top."""
        row = np.clip(np.searchsorted(self.rows, b) - 1, 0, len(self.joints) - 1)
        stone, left, right = np.zeros(a.shape, int), np.zeros(a.shape), np.zeros(a.shape)
        for i, joints in enumerate(self.joints):
            here = row == i
            j = np.clip(np.searchsorted(joints, a[here]) - 1, 0, len(joints) - 2)
            stone[here], left[here], right[here] = i * 100 + j, a[here] - joints[j], joints[j + 1] - a[here]
        return stone, left, right, b - self.rows[row], self.rows[row + 1] - b


def grow_moss(rng, cracks, patches, hang):
    """Cushions of moss as rows of (x, y, radius, tone), in metres. Each patch starts in a crack, creeps
    along the ones near it, swells over the stone in between and, on a wall, trails down."""
    tufts = []
    for _ in range(rng.poisson(patches) if len(cracks) else 0):
        root, reach, tone = cracks[rng.integers(len(cracks))], rng.uniform(.16, .5), rng.choice([3, 3, 4])
        near = cracks[np.hypot(*(cracks - root).T) < reach]
        for x, y in near[rng.integers(0, len(near), int(40 * reach))]:
            close = 1 - np.hypot(x - root[0], y - root[1]) / reach
            tufts.append((x, y, .03 + .065 * close * rng.uniform(.6, 1.2), tone))
            if hang and rng.random() < .3:
                size, sway = .03 + .025 * close, rng.uniform(-.2, .2)
                for step in np.arange(0, rng.uniform(.06, .12 + .2 * close), .018):
                    tufts.append((x + sway * step, y - step, max(size - step * .08, .016), tone))
        for x, y in root + rng.normal(0, reach * .2, (int(16 * reach), 2)) * [1.3, .8]:
            tufts.append((x, y, rng.uniform(.05, .095), tone))
    return np.array(tufts).reshape(-1, 4)


def paint_moss(image, middles, sizes, tones, shade, chunk=4):
    """Paints tufts as angular clumps in flat tones and big square pixels, lit from the upper left, with a
    shadow on the stone below."""
    h, w = image.shape[:2]
    across, up = np.meshgrid(np.arange(w // chunk + 1) + .5, np.arange(h // chunk + 1) + .5)
    moss = np.full(across.shape, -1)
    corners = lambda x, y: np.maximum(np.maximum(abs(x), abs(y)), .72 * (abs(x) + abs(y)))  # An eight-sided distance.
    for i in np.argsort(middles[:, 1]):  # The upper ones overlap those below, like shingles.
        (x, y), size = middles[i] / chunk, sizes[i] / chunk
        if -size < x < w / chunk + size and -size < y < h / chunk + size:
            inside = corners(across - x, up - y) < size
            level = tones[i] - (corners(across - x + 1, up - y - 1) >= size).astype(int)
            level += corners(across - x + size * .35, up - y - size * .4) < size * .45
            moss[inside] = level[inside]
    grown = moss >= 0
    shadow = np.zeros_like(grown)
    shadow[:-1] = grown[1:]
    shadow &= ~grown
    moss, grown, shadow = [layer.repeat(chunk, 0).repeat(chunk, 1)[:h, :w] for layer in (moss, grown, shadow)]
    image[shadow] = shade[shadow]
    image[grown] = np.array([rgb(c) for c in OLD_MOSS])[moss[grown]]


class Fieldstone(Masonry):
    """Masonry of angular, uneven stones, roughly in rows."""

    def __init__(self, rng, x, y, rows, lengths):
        super().__init__(rng, x, y, rows, lengths)
        self.middles = np.array([((a + b) / 2 + rng.uniform(-.2, .2) * (b - a), (low + high) / 2 + rng.uniform(-.3, .3) * (high - low))
            for low, high, joints in zip(self.rows, self.rows[1:], self.joints) for a, b in zip(joints, joints[1:])])

    def tufts(self, front, hang):
        """The moss on one side. Always the same, so that it carries on from board to board."""
        rng = np.random.default_rng([len(self.middles), int(front), int(self.rows[-2] * 1000)])
        low, high = self.middles.min(0), self.middles.max(0)
        spots = rng.uniform(low, high, (9000, 2))
        _, left, right, below, above = self.find(*spots.T)
        cracks = spots[(above < .05) | (np.minimum(np.minimum(left, right), below) < .015)]  # Mostly on ledges.
        return grow_moss(rng, cracks, np.prod(high - low) * .75, hang)

    def find(self, a, b):
        # Every point belongs to the nearest middle, counting height for more so that stones lie flat.
        squash = np.array([1, 1.7])
        away = np.stack([(a - x) ** 2 + (squash[1] * (b - y)) ** 2 for x, y in self.middles])
        stone = away.argmin(0)
        nearest, sides = away.min(0), np.full((4, *a.shape), 9.)
        for i, middle in enumerate(self.middles):
            way = middle - self.middles[stone]
            steep = np.hypot(way[..., 0], way[..., 1] * squash[1] ** 2)
            gap = (away[i] - nearest) / np.maximum(2 * steep, 1e-6)
            level = abs(way[..., 0]) > abs(way[..., 1]) * squash[1] ** 2
            side = np.where(level, way[..., 0] > 0, 2 + (way[..., 1] > 0))
            for k in range(4):
                here = (side == k) & (stone != i)
                sides[k][here] = np.minimum(sides[k], gap)[here]
        return stone, *sides


def paint_stone(rng, corners, normal, u, v, origin, size, board, sawn, boards, nails, ground):
    """Paints one face of stonework, in the same few flat tones as the wood."""
    w, h = size
    X, Y = np.meshgrid(np.arange(w), np.arange(h))
    world = origin + ((X[..., None] + .5 - PAD) * u + (Y[..., None] + .5 - PAD) * v) / DENSITY
    stone, lit, dim, joint = np.zeros((h, w), int), np.full((h, w), 99.), np.full((h, w), 99.), np.zeros((h, w), bool)
    # Edges wander by a pixel or so, so the stones look hewn.
    rough = rng.choice([-1, 0, 0, 1], (3, w + h))[:, (X + Y) // 7]
    masonry, sheer = board.stone, not isinstance(board.stone, Masonry) or abs(normal[2]) < .9
    if sheer:
        centre = corners.mean(0)
        for a, b in zip(corners, np.roll(corners, -1, 0)):
            out = np.cross(b - a, normal)
            out /= np.linalg.norm(out)
            out *= np.sign((a - centre) @ out)
            depth = (a - world) @ out * DENSITY + rough[0]
            if out[1] > .5 or out[0] < -.5:
                lit = np.minimum(lit, depth)
            else:
                dim = np.minimum(dim, depth)
        if masonry == "stack":
            along = corners @ v
            masonry = Masonry(rng, (-50, 50), (along.min(), along.max()), (.5, .7) if board.old else (.3, .44), (90, 91))
    if isinstance(masonry, Masonry) and (not sheer or board.stone == "stack"):
        a, b = (world @ u, world @ v) if sheer else (world[..., 0], world[..., 1])
        stone, left, right, low, high = masonry.find(a, b)
        left, right, low, high = [d * DENSITY + r for d, r in zip((left, right, low, high), rough[[1, 2, 1, 2]])]
        lit, dim = np.minimum(lit, np.minimum(left, high)), np.minimum(dim, np.minimum(right, low))
        side, end = np.minimum(left, right), np.minimum(low, high)
        joint = (np.minimum(side, end) < 2) | (side + end < 7)

    # Each stone is one flat tone. Light and dark marks move a pixel one palette step, whatever overlaps.
    tones = dict((i, rng.choice([-.125, 0, 0, 0, .125])) for i in np.unique(stone))
    tone = .56 + board.tone + np.vectorize(tones.get)(stone)
    ragged = np.kron(rng.uniform(-.55, .55, (h // 3 + 1, w // 3 + 1)), np.ones((3, 3)))[:h, :w]

    def patches(count, wide, tall):
        """Worn or stained areas, each kept to a single stone."""
        on = np.zeros((h, w), bool)
        for _ in range(rng.poisson(count)):
            x, y = rng.integers(0, w), rng.integers(0, h)
            on |= (stone == stone[y, x]) & (((X - x) / rng.uniform(*wide)) ** 2 + ((Y - y) / rng.uniform(*tall)) ** 2 < 1 + ragged)
        return on

    light = (lit < 4) | patches(w * h / 5500, (6, 18), (4, 10))
    dark = (dim < 5) | patches(w * h / 4000, (6, 20), (4, 12)) | patches(w * h / 2500, (1.5, 3), (1.5, 2.5))
    tone += .125 * light - .125 * dark
    for _ in range(rng.poisson(w * h / 14000)):  # Cracks.
        x, y, way = rng.integers(0, w), rng.integers(0, h), rng.choice([-1, 1])
        home = stone[y, x]
        for _ in range(rng.integers(14, 44)):
            if not (0 <= y < h - 1 and 0 <= x < w - 1) or stone[y, x] != home:
                break
            tone[y, x:x + 2] -= .25
            x, y = x + way * (rng.random() < .45), y + (rng.random() < .8)
    tone[joint] = .2
    tone -= shadows(world, normal, board, boards)
    index = lambda: np.clip(tone * len(STONE), 0, len(STONE) - 1).astype(int)
    palette = np.array([rgb(c) for c in (OLD_STONE if board.old else STONE)])
    image = palette[index()]
    if ground:
        # Damp near the ground, with moss creeping out of the joints.
        height = np.kron(rng.uniform(.2, .5, w // 7 + 1), np.ones(7))[:w]
        tone -= np.clip(height - ground(world), 0, .5) * .4
        image = palette[index()]
        patch = np.kron(rng.random((h // 12 + 1, w // 12 + 1)), np.ones((12, 12)))[:h, :w]
        moss = (not board.old) & (np.minimum(lit, dim) < 5 + 5 * ragged) & (patch > .45 + ground(world) * .7)
        image[moss] = np.array([rgb(c) for c in MOSS])[index()][moss]
    if board.old:
        hang = bool(ground) and v[1] > .7
        if isinstance(board.stone, Fieldstone) and not sheer:  # The same growth on every board cut from these stones.
            tufts = board.stone.tufts(normal[2] > 0, hang)
            middles = np.stack([(tufts[:, :2] - origin[:2]) @ way[:2] for way in (u, v)], 1)
        else:
            y, x = np.nonzero(joint | (lit < 3))
            tufts = grow_moss(rng, np.stack([x - PAD, y - PAD], 1) / DENSITY, w * h / DENSITY ** 2 * (1.6 if normal[1] > .5 else .8), hang)
            middles = tufts[:, :2]
        paint_moss(image, middles * DENSITY + PAD, tufts[:, 2] * DENSITY, tufts[:, 3], palette[np.maximum(index() - 2, 0)])
    return spun(image, board.spin)


def paint_iron(rng, corners, normal, u, v, origin, size, board, sawn, boards, nails, ground):
    """Paints one face of forged iron: worn edges, a few hammer marks, and rust creeping up from its foot."""
    w, h = size
    X, Y = np.meshgrid(np.arange(w), np.arange(h))
    world = origin + ((X[..., None] + .5 - PAD) * u + (Y[..., None] + .5 - PAD) * v) / DENSITY
    tone = np.full((h, w), .5 + board.tone)
    centre = corners.mean(0)
    for a, b in zip(corners, np.roll(corners, -1, 0)):
        out = np.cross(b - a, normal)
        out /= np.linalg.norm(out)
        out *= np.sign((a - centre) @ out)
        near = (a - world) @ out * DENSITY < 2.5
        tone[near] += .125 if (a - centre) @ out > 0 and (out @ [-1, 1, 0] > 0) else -.125
    up = Y / h
    if board.stone == "iron":
        tone[up > .8] += .125  # Sharpened tips stay bright.
    ragged = np.repeat(rng.uniform(-.06, .06, w // 3 + 1), 3)[:w]
    rust = (up < .1 + ragged) & board.upright
    for _ in range(rng.poisson(w * h / 4500)):
        x, y, wide, tall = rng.integers(0, w), h * rng.beta(1, 2.5), rng.uniform(2, 5), rng.uniform(4, 13)
        rust |= ((X - x) / wide) ** 2 + ((Y - y) / tall) ** 2 < 1
    for _ in range(rng.poisson(w * h / 1500)):
        x, y = rng.integers(0, w), rng.integers(0, h)
        tone[y:y + rng.integers(2, 6), x:x + rng.integers(2, 5)] -= .125
    old = board.stone == "rusty"
    if old:  # Eaten away in big ragged patches, with darker pits, and streaks that ran down from them.
        tone -= .125
        for _ in range(rng.poisson(w * h / 1300)):
            x, y, wide, tall = rng.integers(0, w), rng.integers(0, h), rng.uniform(3, 8), rng.uniform(5, 13)
            rust |= ((X - x) / wide) ** 2 + ((Y - y) / tall) ** 2 < rng.uniform(.5, 1.1, (h, w))
        for _ in range(rng.poisson(w * h / 900)):
            x, y = rng.integers(0, w), rng.integers(0, h)
            tone[y:y + rng.integers(2, 7), x:x + rng.integers(1, 4)] -= .125
        rust = rust[::3, ::3].repeat(3, 0).repeat(3, 1)[:h, :w]  # As coarse as the hammer marks.
    index = np.clip(tone * len(STEEL), 0, len(STEEL) - 1).astype(int)
    image = np.array([rgb(c) for c in STEEL])[index]
    image[rust] = np.array([rgb(c) for c in (RUST if old else RUSTY)])[index][rust]
    return image


def paint_plain(rng, corners, normal, u, v, origin, size, board, sawn, boards, nails, ground):
    """Paints one face of something smooth: lit and shaded edges and a few patches, plus cracks in ice."""
    w, h = size
    X, Y = np.meshgrid(np.arange(w), np.arange(h))
    world = origin + ((X[..., None] + .5 - PAD) * u + (Y[..., None] + .5 - PAD) * v) / DENSITY
    tone = np.full((h, w), .56 + board.tone)
    centre = corners.mean(0)
    for _ in range(rng.poisson(w * h / 3500)):
        x, y, wide, tall = rng.integers(0, w), rng.integers(0, h), rng.uniform(5, 26), rng.uniform(3, 10)
        tone[abs(X - x) / wide + abs(Y - y) / tall < 1] += rng.choice([-.125, .125])
    if board.stone == "ice":
        for _ in range(rng.poisson(w * h / 6000)):
            x, y, way = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0, 2 * np.pi)
            for _ in range(rng.integers(20, 70)):
                if 0 <= x < w and 0 <= y < h:
                    tone[int(y), int(x)] = .95
                way += rng.uniform(-.35, .35)
                x, y = x + np.cos(way), y + np.sin(way)
    if isinstance(board, Loft):  # Outlining every facet would make it look quilted.
        corners = corners[:0]
    for a, b in zip(corners, np.roll(corners, -1, 0)):
        if np.linalg.norm(b - a) < 1e-6:
            continue
        out = np.cross(b - a, normal)
        out /= np.linalg.norm(out)
        out *= np.sign((a - centre) @ out)
        near = (a - world) @ out * DENSITY < 3
        tone[near] += .2 if out[1] > .5 or out[0] < -.5 else -.2
    ramp = np.array([rgb(c) for c in PLAIN[board.stone]])
    return ramp[np.clip(tone * len(ramp), 0, len(ramp) - 1).astype(int)]


def paint_cloth(rng, corners, normal, u, v, origin, size, board, sawn, boards, nails, ground):
    """Paints one face of a hanging banner. Drawn flat, so its pattern runs on across every fold.

    Green carries two chevrons and red a crown, in cream, inside a stitched border."""
    w, h = size
    X, Y = np.meshgrid(np.arange(w), np.arange(h))
    world = origin + ((X[..., None] + .5 - PAD) * u + (Y[..., None] + .5 - PAD) * v) / DENSITY
    x, y = world[..., 0], world[..., 1]
    side, foot = abs(x), y + 2.05 + .3 * (1 - abs(x) / .55)  # Distances from the middle and the forked end.
    # Soft upright folds, one tone each way.
    fold = np.sin(x * 15 + .6 * np.sin(y * 2.3)) + .35 * np.sin(x * 34 + y * 1.7)
    tone = .56 + .125 * (fold > .75) - .125 * (fold < -.7)
    tone[(side > .51) | (foot < .05)] -= .125
    tone[foot < .16 + .06 * np.sin(np.floor(x * 24) * 7.3)] -= .125  # A grubby hem.
    mark = ((side > .455) & (side < .485)) | (abs(foot - .11) < .015)
    mark &= np.mod(np.floor(y * 14) + np.floor(x * 14), 3) > 0  # Stitches.
    if board.stone == "green":
        for top in (-.62, -.98):
            mark |= (abs(y - top + side * .75) < .085) & (side < .34)
    else:
        peaks = .06 + .27 * abs(2 * np.mod((x + .33) / .33, 1) - 1)
        mark |= (side < .33) & (y > -1.22) & (y < -1.1)
        mark |= (side < .33) & (y > -1.065) & (y < -1.065 + peaks)
    index = np.clip(tone * 8, 0, 7).astype(int)
    image = np.array([rgb(c) for c in CLOTH[board.stone]])[index]
    image[mark] = np.array([rgb(c) for c in CREAM])[np.clip(index + 1, 0, 7)][mark]
    return image


def build(name, parts, muddy=True, folder=None, SHEET=SHEET):
    """Each part is (boards, nails, turn, offset): drawn standing up, then turned and moved into place."""
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    islands, stamps = [], {}
    for boards, nails, turn, offset, board in [(*part, board) for part in parts for board in part[0]]:
        for corners, sawn in board.faces:
            normal = np.cross(corners[1] - corners[0], corners[3] - corners[0])
            normal /= np.linalg.norm(normal)
            if board.swatch and abs(normal[2]) > .9:
                key, wide, tall, x, y = board.swatch
                if key not in stamps:
                    whole = Board([(0, 0), (wide, 0), (wide, tall), (0, tall)], -.1, .1, board.tone, stone=board.stone)
                    painter = paint_plain if isinstance(board.stone, str) else paint_stone if board.stone else paint
                    stamps[key] = len(islands), painter(np.random.default_rng(zlib.crc32(key.encode())), whole.faces[0][0], np.array([0, 0, 1.0]), np.array([1.0, 0, 0]),
                        np.array([0, 1.0, 0]), np.array([0, 0, .1]), (int(wide * DENSITY) + 2 * PAD, int(tall * DENSITY) + 2 * PAD), whole, False, [whole], [], None)
                islands.append((*stamps[key], corners @ turn.T + offset, turn @ normal, (corners[:, :2] + [x, y]) * DENSITY + PAD))
                continue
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
                stamps[key] = len(islands), (paint_cloth if board.stone in CLOTH else paint_plain if isinstance(board.stone, str) and board.stone in PLAIN else paint_iron if board.stone in ("iron", "rusty") else paint_stone if board.stone and board.stone != "rotten" else paint)(brush, corners, normal, u, v, origin, size, board, sawn, boards, nails, ground)
                if board.decal:
                    X, Y = np.meshgrid(np.arange(size[0]) + .5 - PAD, np.arange(size[1]) + .5 - PAD)
                    board.decal(stamps[key][1], (origin + (X[..., None] * u + Y[..., None] * v) / DENSITY) @ turn.T + offset)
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
    folder = folder or PROPS.parent / ("banners" if name.endswith("_banner") else "tray" if name == "dice_tray" else "props") / name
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


def decking(rng, x, y, joists, count=8):
    """Planks running up from y[0] to y[1], nailed to joists behind them. Their tops are at .085 to .1."""
    boards, nails = [], []
    seams = lanes(rng, *x, count, .2)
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
    return [(boards + floor_frame(2), nails, LAID, HERE)], False


def floor_frame(wide, stone=None):
    """Beams round a floor 4 m long and twice `wide` across."""
    boards, mark = [], stone or ""
    # Whole pixels, so the matching boards of two floors line up exactly.
    half, end = 18 / DENSITY, 18 / DENSITY
    for s in (-1, 1):
        x, y = wide - end, s * 2
        boards.append(Board([(-x, y - half), (x, y - half), (x, y + half), (-x, y + half)],
            -.1, 28 / DENSITY - .1, -.05, stamp=mark + "beam", spin=2, stone=stone))
        x, y = s * wide, 2 - end
        boards.append(Board([(x - half, -y), (x + half, -y), (x + half, y), (x - half, y)],
            -.1, 28 / DENSITY - .1, -.05, stamp=mark + "beam", spin=2, stone=stone))
        for t in (-2, 2):
            boards.append(Board([(x - half, t - half), (x + half, t - half), (x + half, t + half), (x - half, t + half)],
                -.105, 32 / DENSITY - .105, 0, stamp=mark + "corner", spin=4, stone=stone))
    return boards


def narrow_floor():
    """Narrow Wood Floor: half a Wood Floor, 2 by 4 m. Its origin is in the middle of one of its two cells."""
    boards, nails = decking(np.random.default_rng(4), (-.9, .9), (-1.9, 1.9), [-.95, 0, .95], 4)
    return [(boards + floor_frame(1), nails, LAID, np.array([0, 0, 1]))], False


def rotten_floor():
    """Rotten Floor: shrunken, snapped planks with holes between them, on the Wood Floor's frame."""
    rng = np.random.default_rng(71)
    seams = lanes(rng, -1.9, 1.9, 8, .2)
    boards, nails = [Board(level(-1.9, 1.9, j, j + rng.uniform(-.05, .05), .1), -.09, -.03, 0, stone="rotten") for j in (-.95, 0, .95)], []
    for i, (a, b) in enumerate(zip(seams, seams[1:])):
        a, b = a + rng.uniform(.02, .07), b - rng.uniform(.02, .07)
        gap = {1: (-.7, .1), 3: (.5, 1.2), 4: (-1.5, -.85), 6: (.1, .75)}.get(i)
        for low, high in [(-1.9, gap[0]), (gap[1], 1.9)] if gap else [(-1.9, 1.9)]:
            ends = [y + rng.uniform(-.16, .16) * (abs(y) < 1.9) for y in (low, low, high, high)]
            top = rng.uniform(.07, .1)
            boards.append(Board([(a, ends[0]), (b, ends[1]), (b, ends[2]), (a, ends[3])], -.03, top, rng.uniform(-.12, .1), stone="rotten"))
            nails += [(np.array([(a + b) / 2, j, top]), np.array([0, 0, 1])) for j in (-.95, 0, .95) if low + .2 < j < high - .2]
    return [(boards + floor_frame(2, "rotten"), nails, LAID, HERE)], False


def rotten_wall():
    """Rotten Wall: like the Wood Wall, but its planks have shrunk apart and some have snapped."""
    rng = np.random.default_rng(72)
    seams = lanes(rng, -1.95, 1.95, 9, .2)
    boards, nails = [], []
    for i, (a, b) in enumerate(zip(seams, seams[1:])):
        a, b = a + rng.uniform(.02, .08), b - rng.uniform(.02, .08)
        lean = rng.uniform(-.03, .03)
        pieces = {1: [(0, 2.5)], 3: [(0, 1.15), (1.9, 4)], 5: [(.75, 4)], 7: [(0, 3.2)]}.get(i, [(0, 4)])
        for low, high in pieces:
            ends = [y + (rng.uniform(-.2, .2) if 0 < y < 4 else rng.uniform(.01, .06) * (y > 0)) for y in (low, low, high, high)]
            boards.append(Board([(a, ends[0]), (b, ends[1]), (b + lean, ends[2]), (a + lean, ends[3])],
                -rng.uniform(.045, .06), rng.uniform(.045, .06), rng.uniform(-.12, .1), stone="rotten"))
    for x in (-2, 2):
        boards.append(Board([(x - .145, 0), (x + .145, 0), (x + .125, 4.12), (x - .125, 4.12)], -.145, .145, -.05, .02 / 4.12, "rotten post", stone="rotten"))
    for side in (1, -1):
        for a, b, x0, x1 in ((.78, .7, -2, 2), (3.0, 3.18, -2, 2)) + (((2.3, 1.7, -1.3, .9),) if side > 0 else ()):
            boards.append(Board(level(x0, x1, a, b, .13), *((.03, .09) if side > 0 else (-.09, -.03)), .03, stone="rotten"))
            nails += [(np.array([x, a + (b - a) * (x - x0) / (x1 - x0), side * .09]), np.array([0, 0, side])) for x in np.arange(x0 + .25, x1, .5)]
    return [(boards, nails, STANDING, HERE)],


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
    """Wood Box: a 1 m crate. Six framed panels, built without the faces hidden inside."""
    rng = np.random.default_rng(9)
    parts = []
    quarter = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]])
    for turn in (STANDING, quarter, quarter @ quarter, quarter.T, LAID, LAID.T):
        seams = lanes(rng, -.44, .44, 4, .2)
        boards = [Board([(a, -.44), (b, -.44), (b, .44), (a, .44)], .4, rng.uniform(.448, .456), rng.uniform(-.11, .1),
            keep=(0, 3, 5)) for a, b in zip(seams, seams[1:])]
        way = rng.choice([-1, 1])
        boards.append(Board(level(-.42, .42, -.34 * way, .34 * way, .075), .44, .478, .03, keep=(0, 2, 4)))
        for s, inner in ((-1, 4), (1, 2)):
            boards.append(Board(level(-.38, .38, s * .44, s * .44, .06), .44, .493, .08, keep=(0, inner)))
        for s, inner in ((-1, 3), (1, 5)):
            boards.append(Board([(s * .44 - .06, -.5), (s * .44 + .06, -.5), (s * .44 + .06, .5), (s * .44 - .06, .5)],
                .44, .5, .05, keep=(0, inner)))
        out = np.array([0, 0, 1])
        nails = [(np.array([x, y, .5]), out) for x in (-.44, .44) for y in (-.44, .44)]
        nails += [(np.array([(a + b) / 2, y, .493]), out) for a, b in zip(seams[1:-1], seams[2:]) for y in (-.44, .44)]
        parts.append((boards, nails, turn, np.array([0, .5, 0])))
    return parts,


def barrel():
    """Barrel: a 1 m cask of twelve staves and four iron hoops, bulging in the middle."""
    parts, n, wide, thin, tall = [], 12, .48, .41, .5
    bulge = (wide - thin) / tall
    half = lambda r: r * np.tan(np.pi / n)
    wood = lambda y0, y1, out, **more: Board([(-half(wide + out - bulge * y0), y0), (half(wide + out - bulge * y0), y0),
        (half(wide + out - bulge * y1), y1), (-half(wide + out - bulge * y1), y1)], wide + out - .06, wide + out, taper=bulge, **more)
    for i in range(n):
        way = 2 * np.pi * i / n
        turn = np.array([[np.cos(way), 0, np.sin(way)], [0, 1, 0], [-np.sin(way), 0, np.cos(way)]])
        for up in (STANDING, np.diag([1., -1., -1.])):  # Upside down also turns a half to the back.
            boards = [wood(0, tall, 0, tone=(-.1, .02, -.03, .08)[i % 4], keep=(0, 1, 4))]
            boards += [wood(y, y + .06, .009, stone="iron", keep=(0, 2, 4)) for y in (.14, .39)]
            parts.append((boards, [], turn @ up, np.array([0, tall, 0])))
    # The lids, sunk a little inside the staves.
    r = (thin - .03) / np.cos(np.pi / n)
    rim = [(r * np.cos(np.pi * (2 * i + 1) / n), r * np.sin(np.pi * (2 * i + 1) / n)) for i in range(n)]
    for way in (LAID, LAID.T):
        for i in range(0, n, 2):
            lid = Board([(0, 0), rim[i], rim[(i + 1) % n], rim[(i + 2) % n]], 0, tall - .035, (-.08, .02, -.02)[i // 2 % 3], keep=(0,))
            parts.append(([lid], [], way, np.array([0, tall, 0])))
    return parts,


def arch(hole, spring, gap, steps=7):
    """Points along an opening's arched top, from left to right, `gap` outside it."""
    x0, x1, _, y1 = hole
    turn = np.pi * (1 - np.arange(steps + 1) / steps)
    return np.stack([(x0 + x1) / 2 + ((x1 - x0) / 2 + gap) * np.cos(turn), spring + (y1 - spring + gap) * np.sin(turn)], 1)


OLD_BLOCKS = (.42, .74), (.55, 1.35)  # The heights and lengths of Old Stone's big blocks.


def aged(boards):
    """Turns stone into Old Stone."""
    for board in boards:
        board.old = True
    return boards


def stonework(seed, height=4.0, foot=.175, hole=None, spring=0, old=False):
    """A wall of uneven stones between two pillars, on a footing. `hole` is an opening (x0, x1, y0, y1)
    whose arch starts at `spring`. Overhangs, tapers and stacks like the wooden walls, but is a little
    thicker, so stone covers wood where the two meet."""
    rng = np.random.default_rng(seed)
    kind = Fieldstone if old else Masonry
    stones = kind(rng, (-2.2, 2.2), (.34, height + .4), *(OLD_BLOCKS if old else ((.24, .36), (.34, .72))))
    footing = kind(rng, (-2.2, 2.2), (0, .34), (.34, .35), (.5, .9))
    thick = dict(taper=.004, stone=stones)
    square = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    boards = []
    # The top row is separate stones, for an uneven edge.
    full = height == 4
    row = np.searchsorted(stones.rows, height - .12) - 1 if full else 0
    top = stones.rows[row] if full else height - .1
    if full:
        joints = np.clip(stones.joints[row], -2, 2)
        for a, b in zip(joints, joints[1:]):
            if b > a:
                boards.append(Board(square(a, b, top, rng.uniform(4.02, 4.08)), -.1, .1, **thick))
    if hole:
        x0, x1, y0, y1 = hole
        g = .03
        for outline in [(-2, x0 - g, 0, top), (x1 + g, 2, 0, top), (x0 - g, x1 + g, y1 + g, top)] + [(x0 - g, x1 + g, 0, y0 - g)] * (y0 > 0):
            boards.append(Board(square(*outline), -.1, .1, **thick))
        curve = arch(hole, spring, g)
        for (a, c), (b, d) in zip(curve, curve[1:]):
            if min(c, d) < y1 + g - .001:
                boards.append(Board([(a, c), (b, d), (b, y1 + g + .001), (a, y1 + g + .001)], -.1, .1, **thick))
        # Dressed stones round the opening: jambs, a ring with a keystone, and a sill.
        for side, x in ((-1, x0), (1, x1)):
            edges = np.linspace(y0, spring, round((spring - y0) / (.5 if old else .33)) + 1)
            for i, (a, b) in enumerate(zip(edges, edges[1:])):
                far = x + side * (.2 if i % 2 else .32)
                boards.append(Board(square(min(x, far), max(x, far), a, b), -.135, .135, rng.choice([0, .125]), stone="block"))
        inner, outer, key = arch(hole, spring, 0), arch(hole, spring, .22), arch(hole, spring, .3)
        for i in range(len(inner) - 1):
            middle = i == len(inner) // 2 - 1
            far, z = (key, .155) if middle else (outer, .135)
            boards.append(Board([inner[i], inner[i + 1], far[i + 1], far[i]], -z, z, .125 if middle or i % 2 else 0, stone="block"))
        if y0 > 0:
            boards.append(Board(square(x0 - .3, x1 + .3, y0 - .16, y0), -.155, .155, .1, stone="block"))
    else:
        boards.append(Board(square(-2, 2, 0, top), -.1, .1, **thick))

    # A few stones stand proud of the rest.
    for side in () if old else (-1, 1):
        for i in rng.permutation(len(stones.rows) - 2)[:8]:
            j = rng.integers(1, len(stones.joints[i]) - 2)
            (a, b), (c, d) = stones.joints[i][j:j + 2] + [.015, -.015], stones.rows[i:i + 2] + [.015, -.015]
            clear = not hole or b < x0 - .34 or a > x1 + .34 or c > y1 + .32 or d < y0 - .18
            if -1.8 < a and b < 1.8 and d < top and clear:
                boards.append(Board(square(a, b, c, d), *((.05, .12) if side > 0 else (-.12, -.05)), stone=stones))
    for a, b in [(-2, 2)] if not hole or y0 > 0 else [(-2, x0 - .1), (x1 + .1, 2)]:
        boards.append(Board(square(a, b, 0, .34), -.13, .13, -.06, stone=footing))
    if not full:
        coping = Masonry(rng, (-2.2, 2.2), (top, height), (.1, .2), (.5, .8)).joints[0]
        for a, b in zip(np.clip(coping, -2, 2), np.clip(coping[1:], -2, 2)):
            if b > a:
                boards.append(Board(square(a, b, top - .03, height - rng.uniform(0, .012)), -.155, .155, rng.choice([.06, .125]), stone="block"))
    tall = height + (.12 if full else .08)
    head = foot - .02 * tall / 4.12
    for x in (-2, 2):
        boards.append(Board([(x - foot, 0), (x + foot, 0), (x + head, tall), (x - head, tall)],
            -foot, foot, 0, .02 / 4.12, "pillar", stone="stack"))
        boards.append(Board([(x - .195, 0), (x + .195, 0), (x + .19, .36), (x - .19, .36)],
            -.195, .195, -.06, .005 / .36, "base", stone="block"))
    return [(aged(boards) if old else boards, [], STANDING, HERE)],


def stone_wall():
    return stonework(21)


def stone_half_wall():
    return stonework(22, 2.0, .18)


def stone_window():
    """An empty arched window. Keep it in step with the scene's collision."""
    return stonework(23, hole=(-.8, .8, 1.2, 2.7), spring=2.1)


def stone_door():
    """An empty arched doorway. Keep it in step with the scene's collision."""
    return stonework(24, hole=(-.75, .75, 0, 2.7), spring=2.0)


def stone_floor(wide=2, seed=25, at=HERE, old=False):
    """Stone Floor: uneven flagstones inside a border like the Wood Floor's, slightly larger to cover it."""
    rng = np.random.default_rng(seed)
    flags = (Fieldstone if old else Masonry)(rng, (.1 - wide, wide - .1), (-1.9, 1.9), *(((.6, 1.1), (.6, 1.5)) if old else ((.45, .72), (.5, 1.05))))
    square = lambda x, y, r: [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]
    x, y = wide - .12, 1.88
    boards = [Board([(-x, -y), (x, -y), (x, y), (-x, y)], -.08, .088, stone=flags)]
    for i in range(0 if old else len(flags.joints)):  # One raised flag in most rows.
        j = rng.integers(0, len(flags.joints[i]) - 1)
        (a, b), (c, d) = flags.joints[i][j:j + 2] + [.015, -.015], flags.rows[i:i + 2] + [.015, -.015]
        if a > .2 - wide and b < wide - .2:
            boards.append(Board([(a, c), (b, c), (b, d), (a, d)], .05, .102, stone=flags))
    half = 21 / DENSITY
    for side in (-1, 1):
        s, x, y = side * wide, wide - half, 2 - half
        for outline in ([(-x, side * 2 - half), (x, side * 2 - half), (x, side * 2 + half), (-x, side * 2 + half)],
                [(s - half, -y), (s + half, -y), (s + half, y), (s - half, y)]):
            boards.append(Board(outline, -.11, 30 / DENSITY - .11, 0, stamp="border", spin=2, stone="stack"))
        for t in (-2, 2):
            boards.append(Board(square(s, t, half), -.115, 34 / DENSITY - .115, .06, stamp="cornerstone", spin=4, stone="block"))
    return [(aged(boards) if old else boards, [], LAID, at)], False


def stone_ramp():
    """Stone Ramp: Stone Floor flagstones on a slope, the same size and shape as the Wood Ramp."""
    rng = np.random.default_rng(27)
    long = 4 * 2 ** .5
    x = 2 - 42 / DENSITY
    flags = Masonry(rng, (-1.9, 1.9), (0, long), (.45, .72), (.5, 1.05))
    boards = [Board([(-x, 0), (x, 0), (x, long), (-x, long)], -.1, .088, stone=flags)]
    for i, (low, high) in enumerate(zip(flags.rows, flags.rows[1:])):  # Every other row stands a little higher, for grip.
        if i % 2:
            boards.append(Board([(-x, low + .015), (x, low + .015), (x, high - .015), (-x, high - .015)], .05, .108, stone=flags))
    for s in (-1, 1):
        a, b = sorted((s * 2, s * x))
        boards.append(Board([(a, 0), (b, 0), (b, long), (a, long)], -.11, 30 / DENSITY - .11, 0, stamp="border", spin=2, stone="stack"))
    slope = np.array([[1, 0, 0], [0, .5 ** .5, .5 ** .5], [0, -.5 ** .5, .5 ** .5]])
    return [(boards, [], slope, np.array([0, .1, 2]) - slope @ [0, 0, .1])], False


RUNES = ["10010 10100 11001 10010 11100 10000 10000", "11000 10100 10010 10010 10010 10010 10010", "11100 10010 10010 11100 10100 10010 10010",
    "00010 00100 01000 10000 01000 00100 00010", "10001 10001 11001 10101 10011 10001 10001", "10001 11011 10101 11011 10001 10001 10001",
    "10000 11000 10100 11000 10100 11000 10000", "10000 11000 10100 10010 10000 10000 10000", "10001 01010 01010 00100 01010 01010 10001"]
RUNE_GLOW = ["2f8fb5", "5cc8dd"]
GREEN_GLOW = ["3a9c3c", "78e05c"]


def rune_ring(glow):
    """Paints a ring of runes cut into a floor, above and below."""
    cell, n = .045, 90
    spots = (np.arange(n) + .5 - n / 2) * cell
    x, y = np.meshgrid(spots, spots)
    far = np.hypot(x, y)
    cut = (abs(far - .72) < .045) | (abs(far - 1.62) < .045)
    for i, rune in enumerate(RUNES):
        shape = np.array([[c == "1" for c in row] for row in rune.split()])
        big = 3 if i == 8 else 2  # The last one goes in the middle.
        shape = shape.repeat(big, 0).repeat(big, 1)
        way, out = np.pi * (i + .5) / 4, 0 if i == 8 else 1.18
        left, top = [int(round(n / 2 + out * f / cell - size / 2)) for f, size in ((np.sin(way), shape.shape[1]), (-np.cos(way), shape.shape[0]))]
        cut[top:top + shape.shape[0], left:left + shape.shape[1]] |= shape
    rng = np.random.default_rng(27)
    worn = rng.random((n, n)) < .3
    edge = (np.roll(cut, 1, 0) | np.roll(cut, 1, 1) | np.roll(cut, -1, 0) | np.roll(cut, -1, 1)) & ~cut

    def runes(image, at):
        i, j = [np.clip((at[..., axis] / cell + n / 2).astype(int), 0, n - 1) for axis in (2, 0)]
        flat = abs(at[..., 1]) > .075
        image[edge[i, j] & flat] = rgb(STONE[1])
        for tone, code in enumerate(glow):
            image[cut[i, j] & (worn[i, j] != tone) & flat] = rgb(code)

    return runes


def magic_floor():
    """Magic Floor: a thick slab in a border of big blocks, level with other floors on top, with a ring of runes cut into it,
    above and below. Their glow is a picture of its own."""
    runes = rune_ring(RUNE_GLOW)

    flags = Masonry(np.random.default_rng(28), (-1.9, 1.9), (-1.9, 1.9), (.85, 1.1), (.9, 1.4))
    square = lambda x, y, wide, tall: [(x - wide, y - tall), (x + wide, y - tall), (x + wide, y + tall), (x - wide, y + tall)]
    boards = [Board(square(0, 0, 1.88, 1.88), -.36, .088, stone=flags, decal=runes)]
    # The blocks look the same from either end, for the next floor's in the same spot.
    half, long = 21 / DENSITY, 3.66 / 6
    for side in (-2, 2):
        for i in (-1, 0, 1):
            low, high = (-.4, .13) if i else (-.43, .145)
            boards.append(Board(square(i * 2 * long, side, long, half), low, high, 0, stamp=f"block {abs(i)}", spin=2, stone="block"))
            boards.append(Board(square(side, i * 2 * long, half, long), low, high, 0, stamp=f"block {abs(i)}", spin=2, stone="block"))
        for t in (-2, 2):
            boards.append(Board(square(side, t, half + .02, half + .02), -.46, .16, .06, stamp="big corner", spin=4, stone="block"))
    return [(boards, [], LAID, HERE)], False


def magic_platform():
    """Magic Flying Platform: an eight-sided Magic Floor, with green runes."""
    flags = Masonry(np.random.default_rng(31), (-1.9, 1.9), (-1.9, 1.9), (.85, 1.1), (.9, 1.4))
    runes = rune_ring(GREEN_GLOW)
    far, half = 1.88, 21 / DENSITY
    side = far * np.tan(np.pi / 8)
    parts = [([Board([(-a, y), (a, y), (b, top), (-b, top)], -.36, .088, stone=flags, decal=runes)
        for a, y, b, top in ((side, -far, far, -side), (far, -side, far, side), (far, side, side, far))], [], LAID, HERE)]
    middle = 2.0 - half + .05
    long = middle * np.tan(np.pi / 8)
    square = lambda x, y, wide, tall: [(x - wide, y - tall), (x + wide, y - tall), (x + wide, y + tall), (x - wide, y + tall)]
    for k in range(8):
        blocks = []
        for way, board in ((np.pi * k / 4, Board(square(0, middle, long, half), *((-.4, .13) if k % 2 else (-.43, .145)), 0, stamp=f"side {k % 2}", spin=2, stone="block")),
                (np.pi * (k + .5) / 4, Board(square(0, middle / np.cos(np.pi / 8) - .03, half + .02, half + .02), -.46, .16, .06, stamp="big corner", spin=4, stone="block"))):
            turn = np.array([[np.cos(way), 0, np.sin(way)], [0, 1, 0], [-np.sin(way), 0, np.cos(way)]])
            blocks.append(([board], [], turn @ LAID, HERE))
        parts += blocks
    return parts, False


def balloon_rope():
    """What stands on the Balloon Floor: an iron eye on a plate, with a rope tied to it."""
    parts = [limb((0, .09, 0), (0, .125, 0), .17, .17, -.1, "iron", stamp="plate")]
    for x, z in ((-.12, -.12), (.12, -.12), (.12, .12), (-.12, .12)):
        parts.append(limb((x, .12, z), (x, .145, z), .022, .022, .15, "iron", stamp="bolt"))
    turn = lambda k: np.array([.1 * np.sin(np.pi * k / 4), .245 - .1 * np.cos(np.pi * k / 4), 0])
    parts += [limb(turn(k), turn(k + 1), .026, .026, .05, "iron", stamp="eye") for k in range(8)]
    for y in (.325, .37):  # The knot.
        parts.append(limb((0, y - .02, 0), (0, y + .025, 0), .05 if y < .35 else .036, .045, -.05, "rope"))
    parts.append(limb((0, .36, 0), (0, 3.43, 0), .018, .018, 0, "rope"))  # Pulled dead straight.
    parts.append(limb((0, 3.37, 0), (0, 3.43, 0), .034, .034, -.05, "rope"))
    return parts, False, PROPS / "balloon_floor", 256


def balloon():
    """The balloon over it, big and faded red, down to its knot: panels of cloth sewn together, with a few patches on.
    Drawn at a smaller size and then blown up, more so in height."""
    big, tall, foot = 1.19, 1.52, 3.55
    # Which way each patch faces, in degrees, its height, its size, and its colours.
    patches = [(103, 4.62, .56, .5, "8a6d42", "75592f"), (52, 5.18, .42, .46, "5d6660", "4c5550"), (148, 5.3, .4, .36, "6f5340", "5c4232"),
        (212, 4.8, .5, .56, "5d6660", "4c5550"), (272, 5.1, .54, .44, "8a6d42", "75592f"), (318, 4.55, .42, .5, "6f5340", "5c4232")]
    thread, dark = rgb("cdbb93"), rgb(PLAIN["balloon"][1])
    chunk = .032
    speckle = np.random.default_rng(91).random((256, 256)) < .16

    def sewn(image, at):
        far = np.hypot(at[..., 0], at[..., 2])
        turn = np.degrees(np.arctan2(at[..., 2], at[..., 0])) % 360
        up = np.floor(at[..., 1] / chunk)
        # Seams between the panels, with stitches across them.
        off = np.round(np.radians((turn % 45) - 22.5) * far / chunk)
        image[off == 0] = dark
        image[(abs(off) <= 2) & (up % 5 == 0) & (far > .3)] = thread
        for way, high, wide, height, light, shade in patches:
            x = np.round(np.radians((turn - way + 180) % 360 - 180) * far / chunk)
            y = up - np.floor(high / chunk)
            half, top = round(wide / 2 / chunk), round(height / 2 / chunk)
            on = (abs(x) <= half) & (abs(y) <= top)
            image[(abs(x) <= half + 1) & (abs(y) <= top + 1) & ~on] = dark
            image[on] = rgb(light)
            image[on & (speckle[(up % 256).astype(int), (x % 256).astype(int)] | (y == -top) | (x == half))] = rgb(shade)
            # Stitches over its edges.
            image[(abs(abs(x) - half) <= 1) & (abs(y) < top) & (y % 4 == 0)] = thread
            image[(abs(abs(y) - top) <= 1) & (abs(x) < half) & (x % 4 == 0)] = thread

    rings = [(1.94, .07), (2.02, .2), (2.2, .46), (2.45, .68), (2.75, .8), (3.05, .78), (3.3, .62), (3.48, .36), (3.55, .12)]
    parts = [([Loft([(y, 0, 0, r) for y, r in [(foot + (y - 1.94) * tall, r * big) for y, r in rings]], .05, "balloon", sewn)], [], LAID, HERE)]
    parts.append(([Loft([(3.39, 0, 0, .13), (3.46, 0, 0, .06), (3.56, 0, 0, .08)], -.1, "balloon")], [], LAID, HERE))
    return parts, False, PROPS / "balloon_floor"


FRONT = ["111 110 111 101 111", "100 101 101 111 010", "110 110 101 111 010", "100 101 101 111 010", "100 101 111 101 010"]


def claymore():
    """The Claymore's mine: three plates bent round towards whoever comes (-Z), so that nobody mistakes the front."""
    def words(image, at):
        rows = np.array([[c == "1" for c in row.replace(" ", "0")] for row in FRONT])
        x, y = np.floor(-at[..., 0] / .03 + 9.5).astype(int), np.floor((.49 - at[..., 1]) / .03).astype(int)
        on = (x >= 0) & (x < 19) & (y >= 0) & (y < 5) & (at[..., 2] < -.0)
        on &= rows[np.clip(y, 0, 4), np.clip(x, 0, 18)]
        image[on] = rgb(PLAIN["olive"][7])

    parts = []
    for s in (-1, 0, 1):
        x, z, ahead = s * .25, .055 * abs(s) - .02, (s * np.sin(np.radians(25)), 0, -np.cos(np.radians(25 * s)))
        parts.append(limb((x, .22, z), (x, .62, z), .137, .07, 0, "olive", ahead, decal=words))
        for y in (.2, .6):  # Rims.
            parts.append(limb((x, y, z), (x, y + .045, z), .146, .082, -.12, "olive", ahead, stamp="rim"))
    for x in (-.13, .13):  # Detonators.
        parts.append(limb((x, .64, 0), (x, .73, 0), .026, .026, 0, "iron", stamp="cap"))
    parts.append(limb((-.13, .715, 0), (.13, .715, 0), .012, .012, .1, "rope"))
    return parts, False, PROPS / "claymore", 256


def claymore_legs():
    """What the Claymore stands on, and all that is left of it once it has gone off."""
    parts = [limb((-.3, .2, .03), (.3, .2, .03), .03, .03, -.1, "iron")]
    for x in (-.22, .22):
        for z in (-.2, .24):
            parts.append(limb((x, .22, .03), (x * 1.25, 0, z), (.022, .012), .014, 0, "iron", (1, 0, 0), stamp="leg"))
    return parts, False, PROPS / "claymore", 256


DAGAZ = "1000001 1100011 1010101 1001001 1010101 1100011 1000001"


LEAN = np.array([[1, 0, 0], [0, -.5 ** .5, .5 ** .5], [0, -.5 ** .5, -.5 ** .5]])  # Cannons are built 45 degrees up and forwards (-Z). Their own z runs out of the mouth.


def short_barrel(pivot, stone, wide, bands, paint):
    """A short fat barrel for a cannon. wide: how wide, next to the Magic Cannon's. bands: (where along it, radius)."""
    tube = lambda rings, tone: ([Loft([(z, 0, 0, r * wide) for z, r in rings], tone, stone, paint)], [], LEAN, pivot)
    parts = [tube([(-.60, .16), (-.55, .33), (-.46, .43), (-.05, .43), (.10, .40), (.50, .39)], 0)]
    for z, r in bands:
        parts.append(tube([(z - .05, r - .03), (z - .03, r), (z + .03, r), (z + .05, r - .03)], .1))
    parts.append(tube([(-.76, .05), (-.72, .09), (-.67, .09), (-.58, .05)], .05))  # The knob.
    for k in range(8):  # The lip round its mouth, which leaves the end sunk in.
        a, b = [np.array([.41 * wide * np.cos(t) / np.cos(np.pi / 8), .41 * wide * np.sin(t) / np.cos(np.pi / 8), .55]) for t in np.radians([45 * k - 22.5, 45 * k + 22.5])]
        out = (a + b) / 2 * [1, 1, 0]
        boards, nails, turn, at = limb(a, b, .085, .05 * wide, .12, stone, out / np.linalg.norm(out), stamp="lip")
        parts.append((boards, nails, LEAN @ turn, LEAN @ at + pivot))
    return parts


def magic_cannon_barrel():
    """The Magic Cannon: a black cast iron barrel with a ring of glowing runes carved round it. Keep it in step with the scene's
    collision and muzzle."""
    pivot, cell = np.array([0, 1, 0]), .044
    ring = [DAGAZ] + [RUNES[i] for i in (4, 0, 8, 2, 6, 5, 7)]  # Clockwise from its back, one on each side.

    def carved(image, at):
        x, y, z = np.moveaxis((at - pivot) @ LEAN, -1, 0)
        facing = np.round(np.arctan2(x, -y) / (np.pi / 4)).astype(int) % 8
        for k, rune in enumerate(ring):
            glyph = np.pad(np.array([[c == "1" for c in row] for row in rune.split()]), 1)
            edge = np.any([np.roll(glyph, step, axis) for axis in (0, 1) for step in (-1, 1)], 0) & ~glyph
            tall, broad = glyph.shape
            across = x * np.cos(np.pi * k / 4) + y * np.sin(np.pi * k / 4)
            i, j = np.floor(across / cell + broad / 2).astype(int), np.floor((.02 - z) / cell).astype(int)
            on = (facing == k) & (np.hypot(x, y) > .3) & (i >= 0) & (i < broad) & (j >= 0) & (j < tall)
            i, j = np.clip(i, 0, broad - 1), np.clip(j, 0, tall - 1)
            image[on & edge[j, i]] = rgb(PLAIN["cast iron"][0])
            image[on & glyph[j, i]] = rgb(RUNE_GLOW[1])
        image[(z > .49) & (np.hypot(x, y) < .37)] = rgb(PLAIN["cast iron"][0])  # Down the barrel.

    return short_barrel(pivot, "cast iron", 1.0, ((-.44, .455), (.08, .435)), carved), False, PROPS / "magic_cannon"


def pig_cannon_barrel():
    """The Pig Cannon's iron barrel, just wide enough for a pig. Keep it in step with the scene's collision and muzzle, and with
    item_at in its def.tres."""
    pivot, wide = np.array([0, .95, 0]), .81

    def dark(image, at):
        x, y, z = np.moveaxis((at - pivot) @ LEAN, -1, 0)
        image[(z > .49) & (np.hypot(x, y) < .37 * wide)] = rgb(PLAIN["cast iron"][0])  # Down the barrel.

    parts = short_barrel(pivot, "dark iron", wide, ((-.36, .455), (.02, .445)), dark)
    parts.append(limb((-.62, .95, 0), (.62, .95, 0), .075, .075, .05, "iron", stamp="trunnion"))
    return parts, False, PROPS / "pig_cannon"


def octagon(high):
    """The base of props that turn by 45 degrees: spaced planks in a frame, `high` at its top. Looks the same after every such turn."""
    parts = []
    far = .90  # From the middle to each side.
    half = far * np.tan(np.pi / 8)
    wide = lambda z: far - max(abs(z) - half, 0)
    planks, nails, cuts = [], [], (-far, -.64, -half, -.125, .125, half, .64, far)
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        a, b = a + .025 * (i > 0), b - .025 * (i < 6)  # Gaps between them.
        top = high - .025 + .008 * (i % 2)
        planks.append(Board([(-wide(a), a), (wide(a), a), (wide(b), b), (-wide(b), b)], high - .15, top, (-.05, .07, -.1, .03, .1, -.04, .06)[i]))
        z = (a + b) / 2
        nails += [(np.array([x * (wide(z) - .08), z, top]), np.array([0, 0, 1])) for x in (-1, 1)]
    parts.append((planks, nails, LAID, HERE))
    for k in range(8):  # The beams round it.
        way = np.pi * k / 4
        turn = np.array([[np.cos(way), 0, np.sin(way)], [0, 1, 0], [-np.sin(way), 0, np.cos(way)]])
        inner, outer = (far - .03) * np.tan(np.pi / 8), (far + .07) * np.tan(np.pi / 8)
        beam = Board([(-outer, 0), (outer, 0), (outer, high), (-outer, high)], far - .03, far + .07, (-.1, .02)[k % 2])
        parts.append(([beam], [(np.array([x, high / 2, far + .07]), np.array([0, 0, 1])) for x in (-.24, .24)], turn, HERE))
    return parts


def pig_cannon():
    """The Pig Cannon's wooden carriage: a frame of boards on either side, on an octagon."""
    parts = []
    side = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]])
    for s in (-1, 1):
        def board(outline, inner, outer, tone, nails):
            low, high = sorted((s * inner, s * outer))
            parts.append(([Board(outline, low, high, tone)], [(np.array([z, y, high if s > 0 else low]), np.array([0, 0, s])) for z, y in nails], side, HERE))

        for way, tone in ((-1, -.05), (1, .04)):  # Two legs, leaning together.
            foot, top = sorted((way * .64, way * .46)), sorted((way * .23, way * .06))
            board([(foot[0], .24), (foot[1], .24), (top[1], .95), (top[0], .95)], .43, .53, tone, [])
        board([(-.60, .36), (.60, .36), (.57, .50), (-.57, .50)], .51, .58, .07, [(-.47, .43), (.47, .43)])
        board([(-.42, .62), (.42, .62), (.39, .74), (-.39, .74)], .51, .58, -.08, [(-.30, .68), (.30, .68)])
        board([(-.27, .85), (.27, .85), (.23, 1.08), (-.23, 1.08)], .42, .59, .03, [(-.17, .96), (.17, .96)])
    return parts + octagon(.27), False


def rune_glow(name, folder):
    """Only the runes of a prop, on black, for its material's emission."""
    image = np.array(Image.open(PROPS / f"{folder}/{name}.png").convert("RGB"))
    lit = np.any([(image == rgb(code)).all(-1) for code in RUNE_GLOW + GREEN_GLOW], 0)
    Image.fromarray(image * lit[..., None]).save(PROPS / f"{folder}/{name}_glow.png")


def stone_narrow_floor():
    """Narrow Stone Floor: half a Stone Floor, laid out like the Narrow Wood Floor."""
    return stone_floor(1, 26, np.array([0, 0, 1]))


def old_stone_wall():
    return stonework(81, old=True)


def old_stone_door():
    """The Stone Door's opening. Keep it in step with the scene's collision."""
    return stonework(82, hole=(-.75, .75, 0, 2.7), spring=2.0, old=True)


def old_stone_floor():
    return stone_floor(2, 83, old=True)


def old_stone_broken_wall():
    """Broken Old Stone Wall: crumbled along a diagonal, from the top of its left pillar to a stump on the right.

    The scene has a collision box for the footing and for each row of blocks. Keep them in step.
    """
    rng = np.random.default_rng(84)
    stones = Fieldstone(rng, (-2.2, 2.2), (.34, 4.02), *OLD_BLOCKS)
    footing = Fieldstone(rng, (-2.2, 2.2), (0, .34), (.34, .35), (.5, .9))
    boards, ends = [Board([(-2, 0), (2, 0), (2, .34), (-2, .34)], -.13, .13, -.06, stone=footing)], [2]
    for joints, low, high in zip(stones.joints, stones.rows, stones.rows[1:]):
        x = 2.35 - (low + high) / 2 + rng.uniform(-.12, .12)
        joint = joints[np.argmin(abs(joints - x))]
        ends.append(min(joint if abs(joint - x) < .25 else x, ends[-1] - .1))  # Whole blocks where it can, or else snapped ones.
    for low, high, below, x, above in zip(stones.rows, stones.rows[1:], ends, ends[1:], ends[2:] + [-1.8]):
        # Level under the next row, so no light shows between them, and worn down where it is bare.
        for outline in ([(-2, low), (above, low), (above, high), (-2, high)],
                [(above, low), (x + rng.uniform(0, .14), low), (x - rng.uniform(.02, .2), high - rng.uniform(.06, .24)), (above, high)]):
            boards.append(Board(outline, -.1, .1, taper=.004, stone=stones, keep=(0, 1, 3, 4)))
        if below - x > .56:  # A loose lump on the step below.
            size, at = rng.uniform(.09, .15), rng.uniform(x + .16, below - .38)
            boards.append(Board([(at - size, low - .16), (at + size, low - .16), (at + size * .6, low + size * .8), (at - size * .8, low + size)],
                -.085, .08, rng.choice([-.1, .05]), stone="block"))
    for x, tall, slip in ((-2, 4.12, 0), (2, .8, .2)):
        head = .175 - .02 * tall / 4.12
        boards.append(Board([(x - .175, 0), (x + .175, 0), (x + head, tall), (x - head, tall - slip)], -.175, .175, 0, .02 / 4.12, stone="stack"))
        boards.append(Board([(x - .195, 0), (x + .195, 0), (x + .19, .36), (x - .19, .36)], -.195, .195, -.06, .005 / .36, "base", stone="block"))
    return [(aged(boards), [], STANDING, HERE)],


def rubble():
    """Rubble Pile: a heap of broken stones and two snapped planks, about the size of a box."""
    rng = np.random.default_rng(31)
    parts = []

    def lay(board, spin, tilt, lean, at):
        """Turns a board every which way and sets its middle down at a point, within the metre."""
        (a, b), (c, d), (e, f) = [(np.cos(t), np.sin(t)) for t in (spin, tilt, lean)]
        turn = np.array([[a, 0, b], [0, 1, 0], [-b, 0, a]]) @ [[1, 0, 0], [0, c, -d], [0, d, c]] @ np.array([[e, -f, 0], [f, e, 0], [0, 0, 1]])
        corners = np.concatenate([face for face, _ in board.faces]) @ turn.T
        low, high = corners.min(0), corners.max(0)
        offset = np.array(at) - (low + high) / 2
        offset[[0, 2]] = np.clip(offset[[0, 2]], -.5 - low[[0, 2]], .5 - high[[0, 2]])
        offset[1] = max(offset[1], -.04 - low[1])
        parts.append(([board], [], turn, offset))

    def lump(size, tone):
        x, y, z = size * np.array([1.2, .68, .85]) * rng.uniform(.8, 1.15, 3) / 2
        outline = np.array([(-x, -y), (x, -y), (x, y), (-x, y)]) * rng.uniform(.84, 1.06, (4, 2))
        return Board(outline, -z, z, tone, taper=rng.uniform(0, .12), stone="block")

    # A dark heart, so no light shows between the stones.
    lay(Board([(-.36, 0), (.36, 0), (.2, .28), (-.2, .28)], -.36, .36, -.3, taper=.57, stone="block"), .4, 0, 0, (0, .13, 0))
    for count, ring, height, size in ((7, .33, .1, .34), (5, .2, .27, .34), (2, .09, .43, .34), (9, .45, .03, .12)):
        start = rng.uniform(0, 6)
        for i in range(count):
            way = start + 2 * np.pi * (i + rng.uniform(-.2, .2)) / count
            lay(lump(size, rng.choice([-.2, -.1, 0, .1])), rng.uniform(0, 6), rng.uniform(-.35, .35), rng.uniform(-.35, .35),
                (ring * np.cos(way), height + rng.uniform(-.04, .04), ring * np.sin(way)))
    for spin, lean, at in ((.5, .55, (.16, .34, .14)), (2.6, .3, (-.12, .3, .24))):
        lay(Board([(-.38, -.06), (.36, -.06), (.41, .06), (-.33, .06)], -.022, .022, rng.uniform(-.05, .05)), spin, .2, lean, at)
    return parts, False


def banner(color):
    """A cloth banner on a wooden stand, 3.6 m tall, seen from both sides."""
    rng = np.random.default_rng(51)
    post = lambda x, y0, y1, half: [(x - half, y0), (x + half, y0), (x + half, y1), (x - half, y1)]
    stand = [Board(post(0, 0, 3.42, .055), -.055, .055, -.05), Board(level(-.68, .68, 3.2, 3.2, .04), -.04, .04, .05)]
    stand += [Board(level(x - .035, x + .035, 3.2, 3.2, .055), -.055, .055, 0, stone="iron") for x in (-.64, .64)]
    tip = Board([(-.06, 0), (.06, 0), (.004, .24), (-.004, .24)], -.06, .06, .1, taper=.233, stone="iron")
    parts = [(stand, [], STANDING, HERE), ([tip], [], STANDING, np.array([0, 3.4, 0]))]
    for turn in (STANDING, np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]])):  # Crossed feet.
        parts.append(([Board(level(-.5, .5, .05, .05, .05 - .004 * (turn[0, 0] == 0)), -.06, .06, -.08)], [], turn, HERE))
    # The cloth hangs from the bar in strips that lean back and forth, each starting where the last ended.
    hang = np.array([0, 3.17, .075])
    edges = np.linspace(0, -1.75, 8)
    for i, (high, low) in enumerate(zip(edges, edges[1:])):
        lean = -.2 * np.sin(i * 1.1 + .4)  # Forward first, clear of the pole.
        turn = np.array([[1, 0, 0], [0, np.cos(lean), -np.sin(lean)], [0, np.sin(lean), np.cos(lean)]])
        outlines = [post(0, low, high, .55)]
        if i == len(edges) - 2:  # Forked end.
            outlines = [[(-.55, -2.05), (0, low), (0, high), (-.55, high)], [(0, low), (.55, -2.05), (.55, high), (0, high)]]
        strips = [Board(outline, -.008, .008, stone=color) for outline in outlines]
        parts.append((strips, [], turn, hang - turn @ [0, high, 0]))
        hang = hang + turn @ [0, low - high, 0]
    return parts, False


def start_banner():
    return banner("green")


def finish_banner():
    return banner("red")


def dice_tray():
    """The rim of the tray props are picked from: 9 x 5.5 m inside. Drawn flat, as seen from above."""
    rng = np.random.default_rng(77)
    boards, nails = [], []
    def side(ends, middle, along):
        for a, b in zip(ends, ends[1:]):
            low, high = ((a, middle - .25), (b, middle + .25)) if along else ((middle - .25, a), (middle + .25, b))
            boards.append(Board([low, (high[0], low[1]), high, (low[0], high[1])], -.2, rng.uniform(.57, .6), rng.uniform(-.1, .04)))
            for end in (a + .12, b - .12):
                for off in (-.13, .13):
                    spot = [end, middle + off] if along else [middle + off, end]
                    nails.append((np.array([*spot, boards[-1].front]), np.array([0, 0, 1])))
    side([-5, -2.6, .1, 2.4, 5], 3, True)
    side([-5, -2.3, -.2, 2.7, 5], -3, True)
    side([-2.75, .2, 2.75], -4.75, False)
    side([-2.75, -.3, 2.75], 4.75, False)
    return [(boards, nails, LAID, HERE)], False


def iron_points(rng, stray):
    """Sixteen forged points, 1 m tall, each up to `stray` out of line."""
    parts = []
    for x, z in np.ndindex(4, 4):
        tall = rng.uniform(.78, .9)
        foot, tip = .085, .004
        point = Board([(-foot, 0), (foot, 0), (tip, tall), (-tip, tall)], -foot, foot, rng.choice([-.06, 0, .06]),
            taper=(foot - tip) / tall, keep=(0, 1, 3, 5), stone="iron")
        spin, lean = rng.uniform(-.5, .5), rng.uniform(-.09, .09)
        turn = np.array([[np.cos(spin), 0, np.sin(spin)], [0, 1, 0], [-np.sin(spin), 0, np.cos(spin)]]) @ [
            [np.cos(lean), -np.sin(lean), 0], [np.sin(lean), np.cos(lean), 0], [0, 0, 1]]
        at = np.array([x * .48 - .72, .08, z * .48 - .72]) + rng.uniform(-stray, stray, 3) * [1, 0, 1]
        parts.append(([point], [], turn, at))
    return parts


def spike_trap():
    """Spike Trap: planks in an iron frame, 2 m square and 0.1 m tall, with sixteen holes. The points are apart, so they can move."""
    rng = np.random.default_rng(43)
    square = lambda x, y, r: [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]
    seams = lanes(rng, -.9, .9, 5, .15)
    base = [Board([(a, -.9), (b, -.9), (b, .9), (a, .9)], 0, rng.uniform(.07, .08), rng.uniform(-.2, -.04)) for a, b in zip(seams, seams[1:])]
    base += [Board(level(-1, 1, y, y, .06), 0, .1, -.04, stone="iron") for y in (-.94, .94)]
    base += [Board([(x - .06, -.88), (x + .06, -.88), (x + .06, .88), (x - .06, .88)], 0, .1, -.04, stone="iron") for x in (-.94, .94)]
    for x, y in np.ndindex(4, 4):
        x, y = x * .48 - .72, y * .48 - .72
        base += [Board(square(x, y, .13), .07, .09, -.12, stone="iron"), Board(square(x, y, .095), .085, .093, 0, stone="black")]
    return [(base, [], LAID, HERE)], False


def spinning_blade():
    """The Spinning Blade's pillar: eight-sided stone, 0.6 m wide and 2 m tall, with a slit all round its middle between two iron lips."""
    tube = lambda rings, tone, stone: ([Loft([(y, 0, 0, r) for y, r in rings], tone, stone)], [], LAID, HERE)
    parts = [tube([(low, .3), (low + .44, .3)], tone, "block") for low, tone in ((0, -.05), (.44, .08), (1.12, .04), (1.56, -.06))]
    parts += [tube([(low, .33), (low + .08, .33)], 0, "iron") for low in (.86, 1.06)]
    parts += [tube([(0, .36), (.12, .36), (.16, .3)], 0, "block"), tube([(1.84, .3), (1.88, .36), (2, .36)], 0, "block")]  # Its foot and head.
    return parts + [tube([(.93, .22), (1.07, .22)], 0, "black")], False


def spinning_blade_edge():
    """Its blade, 4 m long from the middle of the pillar, lying flat and pointing to -Z, sharpened on the side it turns to."""
    parts = [([
        Board([(-.12, .1), (.16, .1), (.16, 3.6), (-.12, 3.9)], -.022, .022, -.05, stone="steel"),
        Board([(-.2, .1), (-.11, .1), (-.11, 3.89), (-.2, 4)], -.011, .011, .3, stone="steel"),
        Board([(.05, .1), (.1, .1), (.1, 3.45), (.05, 3.5)], -.028, .028, -.2, stone="steel"),
    ], [], LAID, HERE)]
    return parts, False, PROPS / "spinning_blade"


def axe_trap():
    """A recessed stone pillar with an iron hinge across its foot."""
    def block(x0, x1, y0, y1, back, front, tone, material="block"):
        return Board([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], back, front, tone, stone=material)

    boards = [
        block(-.49, .49, 0, .15, -.49, .49, -.04),
        block(-.43, .43, .15, .27, -.045, .46, .09),
        block(-.25, .25, .27, 2.70, -.035, .36, -.10),
        block(-.45, .45, 2.70, 2.81, -.48, .43, .06),
        block(-.495, .495, 2.81, 2.92, -.50, .47, -.03),
    ]
    for side in (-1, 1):
        x0, x1 = sorted((side * .16, side * .43))
        boards.append(block(x0, x1, .15, .27, -.46, -.045, .09))
        for low, high, width, face, tone in ((.27, .78, .40, -.39, .01), (.78, 1.38, .39, -.39, -.09),
                                             (1.38, 1.98, .395, -.43, .03), (1.98, 2.70, .41, -.47, -.02)):
            x0, x1 = sorted((side * .16, side * width))
            boards.append(block(x0, x1, low + .007, high - .007, face, .38, tone))
        x0, x1 = sorted((side * .14, side * .33))
        boards.append(block(x0, x1, .17, .52, -.425, -.32, -.05, "dark iron"))
        x0, x1 = sorted((side * .135, side * .255))
        boards.append(block(x0, x1, .24, .44, -.405, -.23, -.08, "iron"))
        for y in (.20, .47):
            x0, x1 = sorted((side * .21, side * .26))
            boards.append(block(x0, x1, y - .02, y + .02, -.439, -.417, .15, "steel"))
    across = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]])
    axle = Loft([(x, 0, 0, radius) for x, radius in ((-.44, .079), (-.415, .105), (.415, .105), (.44, .079))], .02, "steel")
    return [(boards, [], STANDING, HERE), ([axle], [], across, (0, .34, -.29))], True


def axe_trap_outline():
    """The head of the Axe Trap from the side, as rows across it from the bottom horn to the top one: (how far along, back, edge).
    BladeProfile in axe_trap.tscn goes round the same points."""
    rows = []
    for t in np.sin(np.linspace(-np.pi / 2, np.pi / 2, 15)):
        s, up = abs(t), 1 if t > 0 else -1
        edge = np.array([1.21 - .53 * s ** 2.3, 1.93 + t * (.87 if t > 0 else .98)])
        if s <= .3:  # The neck, where it meets the haft.
            back = np.array([.06, 1.93 + t / .3 * .2])
        else:  # From there it sweeps out to the horn in one hollow curve.
            u = ((s - .3) / .7) ** .8
            neck, bow, horn = np.array([.06, 1.93 + up * .2]), np.array([.66, 1.93 + up * .16]), np.array([.68, 2.80 if up > 0 else .95])
            back = (1 - u) ** 2 * neck + 2 * u * (1 - u) * bow + u ** 2 * horn
        rows.append((t, back, edge))
    return rows


def axe_trap_blade():
    """A great bearded axe, standing upright with the bottom of its haft on the hinge."""
    haft = Loft([(y, 0, ahead, radius) for y, ahead, radius in (
        (.05, 0, .105), (.20, -.019, .089), (.55, -.035, .064), (1.0, -.028, .060),
        (1.48, .011, .069), (1.81, .02, .082), (2.23, .01, .095), (2.34, .01, .078),
    )], .08, None, wide=.82)
    eye = Loft([(x, 0, 0, radius) for x, radius in ((-.136, .092), (-.112, .128), (.112, .128), (.136, .092))], -.09, "dark iron")
    socket = Loft([(1.66, 0, .012, .118), (1.72, 0, .018, .128), (2.14, 0, .016, .134), (2.20, 0, .01, .122)], -.02, "dark iron", wide=.9)
    bands = [Loft([(y, 0, .016, r - .012), (y + .012, 0, .016, r), (y + .058, 0, .016, r), (y + .07, 0, .016, r - .012)], .1, "steel", wide=.92)
        for y, r in ((1.66, .146), (2.13, .148))]

    # Every row runs from the back over the thick of the blade to where it was ground, and thins out to the edge.
    rows, columns = axe_trap_outline(), []
    for t, back, edge in rows:
        long = np.linalg.norm(edge - back)
        ground = edge + (back - edge) * min(.19, .5 * long) / max(long, 1e-6)
        thin = 1 - .72 * abs(t) ** 1.5
        columns.append([(back, .078 * thin), ((back + ground) / 2, .066 * thin), (ground, .05 * thin), (edge, .005)])
    lines = [np.array([row[k][0] for row in columns]) for k in (0, 2, 3)]

    def far(at, line):
        """How far each spot is from a line through these points."""
        spot, gap = np.stack([-at[..., 2], at[..., 1]], -1), np.full(at.shape[:-1], 9.0)
        for a, b in zip(line, line[1:]):
            along = np.clip((spot - a) @ (b - a) / max((b - a) @ (b - a), 1e-9), 0, 1)
            gap = np.minimum(gap, np.linalg.norm(spot - a - along[..., None] * (b - a), axis=-1))
        return gap

    noise = lambda a, b: np.modf(np.abs(np.sin(np.floor(a) * 12.9898 + np.floor(b) * 78.233) * 43758.5453))[0]

    def forged(image, at):
        """Dark hammered iron, with a groove that follows the edge and a bright worn back."""
        z, y = -at[..., 2] * DENSITY, at[..., 1] * DENSITY
        tone = 4 - (noise(z / 9 + np.floor(y / 5) * .5, y / 5) > .86) + (noise(z / 6, y / 4 + 40) > .93)
        groove = far(at, lines[1])
        tone = np.where((groove > .045) & (groove < .062), 1, np.where((groove >= .062) & (groove < .072), 5, tone))
        tone = np.where(groove < .010, 1, tone)
        tone = np.where(far(at, lines[0]) < .014, 5, tone)
        image[:] = np.array([rgb(c) for c in PLAIN["dark iron"]])[tone]
        rust = (noise(z / 3, y / 4 + 9) > .93) & (z < .4 * DENSITY)
        image[rust] = np.array([rgb(c) for c in RUSTY])[tone - 1][rust]

    def ground(image, at):
        """The bevel: bright steel, brightest at the edge, with scratches from the whetstone and a few chips."""
        z, y = -at[..., 2] * DENSITY, at[..., 1] * DENSITY
        rim = far(at, lines[2])
        tone = 5 + (rim < .085) - (noise((z + y) / 2, (y - z * .3) / 14) > .86) + (noise((z + y) / 2 + 60, (y - z * .3) / 18) > .92)
        tone = np.where(rim < .016, 7, tone)
        tone = np.where((rim < .035) & (noise(3, y / 5) > .90), 3, tone)
        tone = np.where(far(at, lines[1]) < .010, 7, tone)
        image[:] = np.array([rgb(c) for c in STEEL])[np.clip(tone, 0, 7)]

    def metal(quads, paint):
        plate = Loft([(0, 0, 0, 1), (1, 0, 0, 1)], 0, "steel", paint)
        plate.faces = [(np.array(quad), False) for quad in quads]
        return [plate], [], STANDING, HERE

    place = lambda spot, side: np.array([side * spot[1], spot[0][1], -spot[0][0]])
    body, bevel = [], []
    for low, high in zip(columns, columns[1:]):
        for k in range(3):
            for side in (1, -1):
                quad = [place(low[k], side), place(low[k + 1], side), place(high[k + 1], side), place(high[k], side)]
                spread = np.linalg.norm(np.cross(quad[2] - quad[0], quad[3] - quad[1]))
                if spread > 1e-6:
                    (bevel if k == 2 else body).append(tidy(quad[::side]))
        body.append(tidy([place(low[0], 1), place(high[0], 1), place(high[0], -1), place(low[0], -1)]))
        bevel.append(tidy([place(low[3], -1), place(high[3], -1), place(high[3], 1), place(low[3], 1)]))
    parts = [([haft, socket, *bands], [], LAID, HERE), ([eye], [], np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]]), HERE), metal(body, forged), metal(bevel, ground)]

    parts.append(limb((0, 1.93, .10), (0, 1.93, .20), (.07, .085), .11, -.05, "dark iron", (0, 1, 0)))  # The hammer at the back.
    parts.append(limb((0, 1.93, .195), (0, 1.93, .225), .092, .122, .05, "steel", (0, 1, 0)))
    for side in (-1, 1):  # Iron straps down the haft.
        parts.append(limb((side * .056, 1.18, .018), (side * .072, 1.68, -.012), (.022, .034), .012, .02, "dark iron", (side, 0, 0)))
        for y in (1.26, 1.44, 1.60):
            x = np.interp(y, (1.18, 1.68), (.056, .072)) + .012
            z = np.interp(y, (1.18, 1.68), (.018, -.012))
            parts.append(limb((side * x, y - .013, z), (side * x, y + .013, z), .013, .009, .2, "steel", (side, 0, 0)))
    return parts, False, PROPS / "axe_trap"


def tidy(quad):
    """The same quad, turned so that its first two sides aren't in line: the painter measures a face by them."""
    quad = [np.array(p, float) for p in quad]
    size = lambda q: np.linalg.norm(np.cross(q[1] - q[0], q[3] - q[0]))
    return max((quad[i:] + quad[:i] for i in range(4)), key=size)


def spike_trap_points():
    """The points of the Spike Trap."""
    return iron_points(np.random.default_rng(44), 0), False, PROPS / "spike_trap", 512


def bear_trap():
    """Bear Trap: the base, 1 m across, with a pan in the middle and a spring at each end. The jaws are apart, so they can snap."""
    up = (0, 1, 0)
    parts = [limb((-.47, .02, 0), (.47, .02, 0), .045, .02, -.1, "iron", up), limb((0, .02, -.3), (0, .02, .3), .035, .018, -.14, "iron", up)]
    for s in (-1, 1):
        parts.append(limb((s * .3, .035, 0), (s * .48, .1, 0), (.03, .06), .012, .05, "iron", up, stamp="spring"))
        parts.append(limb((s * .43, .02, 0), (s * .43, .09, 0), .022, .05, -.05, "iron", (0, 0, 1), stamp="post"))
    for i in range(3):  # Three crossed plates make a round pan.
        way = np.array([np.cos(i * np.pi / 3), 0, np.sin(i * np.pi / 3)]) * .15
        parts.append(limb(way + [0, .065 + i * .001, 0], -way + [0, .065 + i * .001, 0], .15 * np.tan(np.pi / 6), .01, .1, "iron", up, stamp="pan"))
    return parts, False


def bear_trap_jaw():
    """One jaw of the Bear Trap, lying open towards -Z with its hinge along x through the origin."""
    up, parts = (0, 1, 0), []
    spot = lambda i, n: np.array([np.cos(np.pi * i / n), 0, -np.sin(np.pi * i / n)]) * [.42, 1, .43]
    for i in range(7):
        parts.append(limb(spot(i, 7), spot(i + 1, 7), .026, .015, (-.05, .04)[i % 2], "iron", up, stamp="jaw%d" % i))
    for i in range(1, 8):
        foot = spot(i, 8)
        parts.append(limb(foot, foot + [0, .12, 0], (.034, .003), .012, .15, "steel", foot, stamp="tooth"))
    return parts, False, PROPS / "bear_trap", 512


def spikes():
    """Spikes: sixteen forged iron points in a 2 m plank base, 1 m tall."""
    rng = np.random.default_rng(41)
    seams = lanes(rng, -1, 1, 5, .15)
    base = [Board([(a, -1), (b, -1), (b, 1), (a, 1)], 0, rng.uniform(.075, .09), rng.uniform(-.14, 0), keep=(0, 2, 3, 4, 5))
        for a, b in zip(seams, seams[1:])]
    nails = []
    for y in (-.48, .48):
        base.append(Board(level(-1, 1, y, y, .08), .06, .105, -.06, stone="iron"))
    for a, b in zip(seams, seams[1:]):
        nails += [(np.array([(a + b) / 2, y, face.front]), np.array([0, 0, 1])) for face in base[:5] if face.outline[0][0] == a for y in (-.9, .9)]
    parts = [(base, nails, LAID, HERE)]
    return parts + iron_points(rng, .05), False


def loot_chest():
    """The stand under the Loot Chest: a low pallet, 1 m square."""
    rng = np.random.default_rng(61)
    seams = lanes(rng, -.46, .46, 4, .15)
    deck = [Board([(a, -.46), (b, -.46), (b, .46), (a, .46)], .09, rng.uniform(.135, .14), rng.uniform(-.14, 0)) for a, b in zip(seams, seams[1:])]
    nails = [(np.array([(a + b) / 2, y, .14]), np.array([0, 0, 1])) for a, b in zip(seams, seams[1:]) for y in (-.36, .36)]
    runners = [Board(level(-.44, .44, y, y, .06), 0, .09, -.1) for y in (-.36, .36)]
    return [(deck + runners, nails, LAID, HERE)],


def common_loot_chest_item():
    """The Common Loot Chest: the same chest gone rotten, with a lid that no longer fits, most of its iron
    gone and a plank nailed over the hole."""
    parts, muddy, _ = loot_chest_item("rotten")
    tilt = np.radians(5)
    turn = np.array([[np.cos(tilt), -np.sin(tilt), 0], [np.sin(tilt), np.cos(tilt), 0], [0, 0, 1]])
    for i in range(5, len(parts)):  # The lid.
        boards, nails, way, at = parts[i]
        parts[i] = boards, nails, turn @ way, at + [.02, .02, .012]
    patch = Board(level(-.3, .24, .1, .24, .05), .22, .252, .12)
    parts.append(([patch], [(np.array([x, .1 + .26 * (x + .3), .252]), np.array([0, 0, 1])) for x in (-.24, .18)], STANDING, HERE))
    return parts, muddy, PROPS.parent / "items/common_loot_chest"


def rare_loot_chest_item():
    """The Rare Loot Chest: the same chest made of steel plates, bound and edged in riveted dark iron."""
    parts, muddy, _ = loot_chest_item("steel", "dark iron")
    trim = []
    for s in (-1, 1):
        for t in (-1, 1):  # Corner posts.
            x, z = s * .372, t * .222
            trim.append(limb((x, .0, z), (x, .324, z), .03, .03, -.05, "dark iron", stamp="post"))
        trim.append(limb((-.4, .324, s * .232), (.4, .324, s * .232), .022, .022, .08, "dark iron", stamp="rim"))
        trim.append(limb((s * .385, .324, -.23), (s * .385, .324, .23), .022, .02, .08, "dark iron", (0, 1, 0), stamp="side rim"))
        trim.append(limb((-.36, .03, s * .232), (.36, .03, s * .232), .022, .014, 0, "dark iron", stamp="base"))
        # Bands round both ends of the lid.
        for i in range(5):
            u, v = [np.radians(18 + 36 * k) for k in (i - .5, i + .5)]
            r = .247
            trim.append(limb((s * .375, .324 + r * np.sin(u), r * np.cos(u)), (s * .375, .324 + r * np.sin(v), r * np.cos(v)), .026, .012, .05, "dark iron",
                (0, np.sin((u + v) / 2), np.cos((u + v) / 2)), stamp="hoop"))
        trim.append(limb((s * .39, .15, -.09), (s * .39, .15, .09), .022, .025, .1, "dark iron", (1, 0, 0), stamp="handle"))
        for x in (-.25, .25):  # Studs on the straps.
            for y in (.09, .23):
                trim.append(limb((x, y - .017, s * .245), (x, y + .017, s * .245), .017, .013, .15, "steel", stamp="stud"))
    trim.append(limb((0, .215, .262), (0, .39, .262), .078, .012, .02, "dark iron"))  # The lock, and its keyhole.
    trim.append(limb((0, .3, .27), (0, .33, .27), .015, .006, -.5, "black"))
    trim.append(limb((0, .262, .27), (0, .305, .27), (.013, .007), .006, -.5, "black"))
    for x in (-.058, .058):
        for y in (.235, .37):
            trim.append(limb((x, y - .01, .27), (x, y + .01, .27), .01, .01, .2, "steel", stamp="rivet"))
    return parts + trim, muddy, PROPS.parent / "items/rare_loot_chest"


def loot_chest_item(wood=None, metal="iron"):
    """The Loot Chest itself: planks under a round lid, bound in iron. 0.8 m wide, standing on its origin."""
    rng = np.random.default_rng(62)
    straps = (-.25,) if wood == "rotten" else (-.25, .25)
    quarter = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]])
    parts = []
    for turn, half, front in ((STANDING, .38, .23), (quarter @ quarter, .38, .23), (quarter, .2, .37), (quarter.T, .2, .37)):
        boards = [Board(level(-half, half, y, y, .054), front - .03, front, rng.uniform(-.1, .06), stone=wood) for y in (.054, .162, .27)]
        if half > .3:
            boards += [Board([(x - .04, 0), (x + .04, 0), (x + .04, .324), (x - .04, .324)], front - .03, front + .014, -.12, stone=metal) for x in straps]
        if turn is STANDING and wood != "rotten":
            boards.append(Board([(-.065, .23), (.065, .23), (.065, .38), (-.065, .38)], front, front + .035, .06, stone=metal))
        parts.append((boards, [], turn, HERE))
    parts.append(([Board(level(-.36, .36, 0, 0, .2), 0, .02, -.15, stone=wood)], [], LAID, HERE))
    lid = np.array([0, .324, 0])
    for angle in np.radians([18, 54, 90, 126, 162]):  # Slats round the lid, front to back.
        c, s = np.cos(angle), np.sin(angle)
        slat = [Board(level(-.39, .39, 0, 0, .0765), .205, .235, rng.uniform(-.06, .1), stone=wood)]
        slat += [Board([(x - .04, -.08), (x + .04, -.08), (x + .04, .08), (x - .04, .08)], .205, .249, -.08, stone=metal) for x in straps]
        parts.append((slat, [], np.array([[1, 0, 0], [0, c, s], [0, -s, c]]), lid))
    ends = [[(-.236, 0), (.236, 0), (.191, .139), (-.191, .139)], [(-.191, .139), (.191, .139), (.073, .225), (-.073, .225)]]
    parts.append(([Board(outline, -.37, .37, -.12, keep=(0, 1), stone=wood) for outline in ends], [], quarter, lid))
    return parts, False, PROPS.parent / "items/loot_chest"


def limb(a, b, half, thick, tone=0.0, stone="block", ahead=(0, 0, 1), **more):
    """A part with one straight board from a to b, `half` its width to either side, its flat front facing `ahead`."""
    a, b = np.array(a, float), np.array(b, float)
    long = np.linalg.norm(b - a)
    y = (b - a) / long
    z = np.array(ahead) - (np.array(ahead) @ y) * y
    z /= np.linalg.norm(z)
    ends = half if isinstance(half, tuple) else (half, half)
    board = Board([(-ends[0], 0), (ends[0], 0), (ends[1], long), (-ends[1], long)], -thick, thick, tone, stone=stone, **more)
    return [board], [], np.stack([np.cross(y, z), y, z], 1), a


def coil(point, count, half, tone=0.0):
    """Wire through point(0), point(1)... point(count), in straight pieces."""
    spots = [np.array(point(i), float) for i in range(count + 1)]
    middle = np.mean(spots, 0)
    return [limb(a, b, half, half, tone, "iron", (a + b) / 2 - middle + [.001, 0, 0], keep=(0, 1, 3, 5), stamp="wire") for a, b in zip(spots, spots[1:])]


def barbed_wire():
    """Barbed Wire: a roll 1 m across and 2 m long, lying on two skids."""
    rng = np.random.default_rng(81)
    ring = lambda i: (.4 * np.cos(i * np.pi / 4), .5 + .4 * np.sin(i * np.pi / 4), -.44 + 1.88 * i / 64)
    parts = coil(ring, 64, .011)
    for i in range(0, 64):
        at, way = (np.array(ring(i)) + ring(i + 1)) / 2, rng.normal(size=3)
        way *= .075 / np.linalg.norm(way)
        low, high = np.maximum(at - way, [-.5, 0, -.5]), np.minimum(at + way, [.5, 1, 1.5])
        parts.append(limb(low, high, (.014, .003), .003, .2, "iron", rng.normal(size=3), keep=(0, 1), stamp="barb"))
    for x in (-.26, .26):
        parts.append(limb((x, .035, -.5), (x, .035, 1.5), .07, .035, -.1, None, (0, 1, 0)))
    return parts, False


def ice_floor():
    """Ice Floor: a tile of cracked ice under snow, which hides the floor below it. Its rim is lower, so that it slips under the next tile's top."""
    rng = np.random.default_rng(82)
    square = lambda half: [(-half, -half), (half, -half), (half, half), (-half, half)]
    boards = [Board(square(2.175), -.165, .154, -.12, stone="ice"), Board(square(2), -.185, .157, stone="ice")]
    return [(boards, [], LAID, HERE)], False


def bouncy_pad():
    """Bouncy Pad: a padded board on a fat iron spring. 2 m square and 1 m tall."""
    rng = np.random.default_rng(83)
    square = lambda r: [(-r, -r), (r, -r), (r, r), (-r, r)]
    seams = lanes(rng, -.9, .9, 5, .15)
    base = [Board([(a, -.9), (b, -.9), (b, .9), (a, .9)], 0, rng.uniform(.08, .1), rng.uniform(-.14, 0)) for a, b in zip(seams, seams[1:])]
    base += [Board(level(-.92, .92, y, y, .07), .07, .13, -.05) for y in (-.6, .6)]
    top = [Board(square(.95), .8, .88, -.05), Board(square(.88), .88, .96, stone="padding"), Board(square(.6), .96, 1.0, .12, stone="padding")]
    nails = [(np.array([x, y, .13]), np.array([0, 0, 1])) for x in (-.7, 0, .7) for y in (-.6, .6)]
    spring = coil(lambda i: (.5 * np.cos(i * np.pi / 5), .13 + .68 * i / 35, .5 * np.sin(i * np.pi / 5)), 35, .045, .1)
    return [(base + top, nails, LAID, HERE)] + spring, False


def fire_trap():
    """Fire Trap: an iron plate, 2 m square and 0.1 m tall, with nine nozzles glowing inside."""
    square = lambda x, y, r: [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]
    plate = [Board(square(0, 0, .97), 0, .05, -.38, stone="iron")]
    plate += [Board(square(x, y, .3), .05, .08, tone, stone="iron") for (x, y), tone in zip(
        [(x, y) for x in (-.62, 0, .62) for y in (-.62, 0, .62)], (-.1, -.2, -.06, -.16, -.24, -.12, -.05, -.18, -.1))]
    plate += [Board(level(-1, 1, y, y, .06), 0, .1, -.02, stone="iron") for y in (-.94, .94)]
    plate += [Board([(x - .06, -.88), (x + .06, -.88), (x + .06, .88), (x - .06, .88)], 0, .1, -.02, stone="iron") for x in (-.94, .94)]
    for x in (-.62, 0, .62):
        for y in (-.62, 0, .62):
            plate += [Board(square(x, y, .11), .08, .13, -.28, stone="iron"), Board(square(x, y, .06), .13, .135, .1, stone="ember")]
    nails = [(np.array([x, y, .1]), np.array([0, 0, 1])) for x in (-.94, .94) for y in (-.94, 0, .94)]
    return [(plate, nails, LAID, HERE)], False


def pyro_turret():
    """Pyro Turret: a propane tank feeding a perforated flamethrower barrel on a wooden stand, towards -Z.
    2 m square and 1.5 m tall. The fire comes out 1.1 m up."""
    up, high = np.array([0, 1, 0]), 1.1
    wide, angles = np.tan(np.pi / 8), np.arange(8) * np.pi / 4 + np.pi / 8
    barrel = np.array([0, high, 0]), np.array([0, 0, -1]), [np.array([np.cos(a), np.sin(a), 0]) for a in angles]
    tank = np.array([0, 0, .52]), up, [np.array([np.cos(a), 0, np.sin(a)]) for a in angles]
    parts = []

    def ring(of, r0, d0, r1, d1, thick, tone, stone, **more):
        """Eight sides round `of`, from `d0` along it to `d1`."""
        base, along, ways = of
        for out in ways:
            parts.append(limb(base + along * d0 + out * r0, base + along * d1 + out * r1, (r0 * wide, r1 * wide), thick, tone, stone, out, **more))

    for s in (-1, 1):
        for z, top in ((-.52, -.3), (.1, -.14)):
            parts.append(limb((s * .56, .12, z), (s * .07, .98, top), .06, .05, .02, None, (0, 0, 1)))
    # The tank: a foot ring, rounded ends, a red band, and a collar round the valve.
    ring(tank, .22, .24, .22, .36, .015, -.1, "enamel", stamp="foot")
    for n, (r0, d0, r1, d1) in enumerate(((.21, .32, .3, .42), (.3, .42, .3, 1.12), (.3, 1.12, .23, 1.25), (.23, 1.25, .05, 1.32))):
        ring(tank, r0, d0, r1, d1, .015, (-.12, 0, .08, .14)[n], "enamel", stamp="tank%d" % n)
    ring(tank, .306, .7, .306, .84, .015, .05, "red", stamp="band")
    ring(tank, .15, 1.28, .15, 1.44, .012, -.02, "enamel", stamp="collar")
    parts.append(limb((0, 1.3, .52), (0, 1.45, .52), .04, .04, .05, "iron"))
    parts.append(limb((0, 1.45, .52), (0, 1.5, .52), .075, .075, .1, "red"))
    hose = [(0, 1.4, .5), (0, 1.47, .34), (0, 1.4, .22), (0, 1.22, .17), (0, 1.12, .12)]
    for a, b in zip(hose, hose[1:]):
        parts.append(limb(a, b, .024, .024, .15, "black", (1, 0, 0), stamp="hose"))
    # The barrel: a jacket full of holes round a glowing pipe.
    parts.append(limb((0, high, .16), (0, high, -.02), .085, .085, -.12, "iron", up))
    parts.append(limb((-.14, .97, -.22), (.14, .97, -.22), .08, .025, -.1, "iron", up))
    ring(barrel, .115, 0, .115, .8, .014, .02, "steel", stamp="jacket")
    ring(barrel, .135, .77, .135, .83, .014, -.1, "steel", stamp="mouth")
    for out in barrel[2]:
        parts.append(limb((0, high, -.72), out * .115 + [0, high, -.72], (.005, .115 * wide), .01, .1, "ember", (0, 0, 1), stamp="glow"))
    for n, out in enumerate(barrel[2]):
        for k in range(6):
            z = -.1 - .11 * k - .055 * (n % 2)
            parts.append(limb(out * .129 + [0, high, z + .028], out * .129 + [0, high, z - .028], .027, .002, 0, "black", out, keep=(0,), stamp="hole"))
    return parts + octagon(.27), False


def arrow_parts(tip=HERE):
    """One arrow, 0.8 m long, flying towards -Z with its tip at `tip`."""
    tip = np.array(tip, float)
    parts = [limb(tip + [0, 0, .8], tip + [0, 0, .1], .016, .016, .12, None, (0, 1, 0), stamp="shaft")]
    for way in ((0, 1, 0), (1, 0, 0)):
        parts.append(limb(tip + [0, 0, .14], tip, (.045, .004), .008, .15, "iron", way, stamp="arrowhead"))
        parts.append(limb(tip + [0, 0, .78], tip + [0, 0, .58], (.065, .03), .005, .1, "red", way, stamp="feather"))
    return parts


def arrow():
    """What the Autocrossbow shoots."""
    return arrow_parts(), False, PROPS / "autocrossbow", 256


def shortsword():
    """The Shortsword item, pointing up +Y with its grip at the origin and its edges towards x."""
    parts = [
        limb((0, .1, 0), (0, .48, 0), (.034, .03), .008, .2, "steel"),  # The blade.
        limb((0, .48, 0), (0, .62, 0), (.03, .002), .008, .2, "steel"),
        limb((0, .1, 0), (0, .42, 0), (.009, .006), .0095, -.1, "steel"),
        limb((-.09, .1, 0), (.09, .1, 0), .016, .018, -.12, "iron"),  # The guard.
        limb((0, -.075, 0), (0, .09, 0), .017, .015, -.12, None),
        limb((0, -.115, 0), (0, -.07, 0), (.02, .027), .02, -.08, "iron"),
    ]
    return parts, False, PROPS.parent / "items/shortsword", 256


def throwing_knife():
    """The Throwing Knife item, pointing up +Y with its grip at the origin and its edges towards x: one flat leaf of steel, wrapped with cord."""
    parts = [
        limb((0, .055, 0), (0, .15, 0), (.017, .034), .008, .2, "steel"),  # The blade.
        limb((0, .15, 0), (0, .27, 0), (.034, .002), .008, .2, "steel"),
        limb((0, .055, 0), (0, .2, 0), (.007, .004), .0095, -.1, "steel"),
        limb((0, -.05, 0), (0, .06, 0), .015, .012, -.1, "rope"),
        limb((0, -.09, 0), (0, -.045, 0), (.024, .018), .009, -.05, "steel"),
    ]
    return parts, False, PROPS.parent / "items/throwing_knife", 256


def dart():
    """One of the Darts, pointing up +Y with its grip at the origin."""
    parts = [
        limb((0, .06, 0), (0, .16, 0), (.009, .001), .007, .1, "steel"),
        limb((0, -.045, 0), (0, .065, 0), .015, .015, .1, None),
        limb((0, -.15, 0), (0, -.04, 0), .006, .006, -.1, None),
    ]
    parts += [limb((0, -.155, 0), (0, -.065, 0), (.042, .012), .004, .1, "red", way, stamp="feather") for way in ((0, 0, 1), (1, 0, 0))]
    return parts, False, PROPS.parent / "items/darts", 256


def dartboard():
    """The Dartboard: a round of planks, 1 m across, with an iron hoop and a painted target on top."""
    n = 16
    corner = lambda i, r: (r * np.cos(np.pi * (2 * i + 1) / n), r * np.sin(np.pi * (2 * i + 1) / n))

    def target(image, at):
        far = np.hypot(at[..., 0], at[..., 2])
        slice_ = np.floor(np.degrees(np.arctan2(at[..., 0], -at[..., 2])) / 30 + .5).astype(int) % 2
        shade = (np.floor(at[..., 0] * 9) % 2 == 0).astype(int)  # The planks show through the paint.
        tones = lambda name, k: np.array([rgb(PLAIN[name][k]), rgb(PLAIN[name][k - 1])])[shade]
        dark, light = tones("black", 5), tones("rope", 5)
        red, green = (np.array([rgb(a), rgb(b)])[shade] for a, b in (("8a2f2a", "7c2925"), ("3f5a35", "384f2f")))
        paint = np.where((slice_ == 0)[..., None], dark, light)
        paint = np.where((((far > .335) & (far < .385)) | ((far > .19) & (far < .235)))[..., None], np.where((slice_ == 0)[..., None], red, green), paint)
        paint = np.where((far < .088)[..., None], green, paint)
        paint = np.where((far < .044)[..., None], red, paint)
        on = (at[..., 1] > .085) & (far < .385)
        image[on] = paint[on]

    parts = []
    for i in range(0, n, 2):
        rim = [corner(i + k, .455) for k in range(3)]
        parts.append(([Board([(0, 0), *rim], 0, .09, (-.06, .03, -.02, .05)[i // 2 % 4], keep=(0,), decal=target)], [], LAID, HERE))
    for i in range(n):  # The hoop.
        way = 2 * np.pi * (i + 1) / n
        half = lambda r: r * np.tan(np.pi / n)
        turn = np.array([[np.cos(way), 0, np.sin(way)], [0, 1, 0], [-np.sin(way), 0, np.cos(way)]])
        parts.append(([Board([(-half(.485), 0), (half(.485), 0), (half(.485), .1), (-half(.485), .1)], .445, .485, (-.05, .05)[i % 2], stone="iron", keep=(0, 1, 4))], [], turn, HERE))
    return parts, False


def sledgehammer():
    """The Sledgehammer item, pointing up +Y with its grip at the origin and the faces of its head towards x."""
    parts = [
        limb((0, -.3, 0), (0, .66, 0), .019, .016, -.04, None),
        limb((0, -.32, 0), (0, -.27, 0), .024, .021, -.1, "iron"),
        limb((0, .47, 0), (0, .53, 0), .024, .021, -.1, "iron"),  # A collar under the head.
        limb((-.1, .6, 0), (.1, .6, 0), .058, .058, -.12, "steel"),
    ]
    for s in (-1, 1):  # Wider faces, bevelled at the end.
        parts.append(limb((s * .1, .6, 0), (s * .155, .6, 0), .07, .07, .02, "steel"))
        parts.append(limb((s * .155, .6, 0), (s * .175, .6, 0), (.07, .052), .06, .14, "steel"))
    return parts, False, PROPS.parent / "items/sledgehammer", 256


def skateboard():
    """The Skateboard item, pointing up +Y with its grip at the origin, on one edge near its tail, and the top of its deck towards +z:
    three planks on iron axles, with wooden wheels in iron rims. The other hand holds the opposite edge."""
    grip = np.array([.112, -.1, 0])

    def emblem(image, at):  # Two worn red chevrons under the deck.
        at = at - grip
        way = at[..., 1] - .36 + abs(at[..., 0]) * .8
        on = (at[..., 2] < -.0115) & ((abs(way) < .035) | (abs(way + .11) < .035)) & (np.sin(at[..., 0] * 90) + np.sin(at[..., 1] * 71) < 1.35)
        image[on] = np.array([rgb(CLOTH["red"][4]), rgb(CLOTH["red"][5])])[(np.floor(at[..., 1] * 40) % 3 == 0).astype(int)][on]

    parts = []
    for x, tone in ((-.082, -.03), (0, .05), (.082, -.07)):
        side = np.sign(x)
        parts.append(limb((x, 0, 0), (x, .68, 0), .041, .012, tone, None, decal=emblem))
        parts.append(limb((x, .68, 0), (x - side * .014, .81, .042), (.041, .027), .012, tone, None))  # The turned-up ends.
        parts.append(limb((x, 0, 0), (x - side * .014, -.13, .042), (.041, .027), .012, tone, None))
    for y in (.03, .65):  # Iron bands over the joins.
        parts.append(limb((-.125, y, 0), (.125, y, 0), .016, .0155, -.05, "iron"))
    parts.append(limb((0, .16, .0125), (0, .52, .0125), .085, .003, -.12, "mud"))  # A leather pad for the feet.
    corner = lambda i, r: (r * np.cos(np.pi * (2 * i + 1) / 8), r * np.sin(np.pi * (2 * i + 1) / 8))
    across = np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]])  # Turns what is drawn round z to go round x.
    for y in (.11, .57):
        parts.append(limb((0, y, -.05), (0, y, -.01), (.022, .04), .035, -.05, "iron", (0, 1, 0)))
        parts.append(limb((-.135, y, -.068), (.135, y, -.068), .011, .011, .1, "steel"))
        for x in (-.098, .098):
            for four in ((0, 1, 2, 3), (0, 3, 4, 7), (4, 5, 6, 7)):
                parts.append(([Board([corner(i, .044) for i in four], -.021, .021, -.12, stone="iron")], [], across, np.array([x, y, -.068])))
                parts.append(([Board([corner(i, .03) for i in four], -.025, .025, .12)], [], across, np.array([x, y, -.068])))
    parts = [(boards, nails, turn, offset + grip) for boards, nails, turn, offset in parts]
    return parts, False, PROPS.parent / "items/skateboard", 512


def boxing_glove_parts(side=1, offset=HERE, lean=STANDING):
    """A padded glove with its fingers up +Y and the back of the hand towards +z. `side` is 1 for the right one, -1 for the left."""
    rng = np.random.default_rng(31)
    scuffs = [(rng.uniform(-.09, .09), rng.uniform(-.02, .11), rng.uniform(.008, .016)) for _ in range(7)]
    worn = rgb(PLAIN["black"][6])

    def scuffed(image, at):
        a = np.floor((at - offset) @ lean * 128) / 128
        on = np.zeros(a.shape[:-1], bool)
        for x, y, r in scuffs:
            on |= (abs(a[..., 0] - x) < r) & (abs(a[..., 1] - y) < r * .5)
        image[on] = worn

    def laced(image, at):
        """Two bands round the cuff, and crossed laces on the palm side."""
        a = np.floor((at - offset) @ lean * 128) / 128
        image[abs(a[..., 1] + .155) < .008] = rgb(CREAM[4])
        way = np.mod(a[..., 1] * 32, 2)
        image[(a[..., 2] < -.03) & (abs(abs(a[..., 0]) - abs(way - 1) * .03) < .008)] = rgb(CREAM[4])

    back, foot = (0, 0, 1), (0, -.175, 0)
    parts = [
        # The forearm is 3.4 cm behind the middle of the fist. The cuff goes round that, with room for the widest sleeve.
        sweep(foot, (0, 0, 0), [(0, 0, .034, .098), (.008, 0, .034, .105), (.06, 0, .034, .103), (.085, 0, .034, .093), (.115, 0, .03, .082), (.14, 0, .02, .07)], 0, "cast iron", back, decal=laced),
        sweep(foot, (0, 0, 0), [(.07, 0, 0, .05), (.095, 0, .002, .074), (.15, 0, .006, .09), (.215, 0, .004, .094), (.262, 0, -.006, .078), (.285, 0, -.016, .046)], .02, "black", back, decal=scuffed),
        # The fingers, curled over into the palm.
        sweep((-.085, .05, -.055), (.085, .05, -.055), [(0, 0, 0, .026), (.02, 0, 0, .046), (.15, 0, 0, .046), (.17, 0, 0, .026)], -.1, "black", back),
        sweep((-side * .07, -.065, -.02), (-side * .098, .065, -.05), [(0, 0, 0, .022), (.025, 0, 0, .035), (.1, 0, 0, .038), (.13, 0, 0, .022)], .1, "black", back),
    ]
    return [(boards, nails, lean @ turn, lean @ np.array(at) + offset) for boards, nails, turn, at in parts]


def iron_glove_parts(side=1, offset=HERE, lean=STANDING):
    """A great iron glove, clenched, with a flared cuff. It faces like boxing_glove_parts."""
    rng = np.random.default_rng(37)
    dents = [(*rng.uniform((-.11, -.1, -.13), (.11, .13, .1)), rng.uniform(.008, .018)) for _ in range(26)]

    def battered(image, at):
        """Rust in the low spots, and bare metal where it has hit things."""
        a = np.floor((at - offset) @ lean * 128) / 128
        for k, (x, y, z, size) in enumerate(dents):
            on = abs(a[..., 0] - x) + abs(a[..., 1] - y) + abs(a[..., 2] - z) * .5 < size * 1.6
            image[on] = rgb(RUSTY[4] if k % 3 == 0 else STEEL[5])

    iron, back = "dark iron", (0, 0, 1)
    parts = [
        # The cuff widens towards the elbow, with a rolled rim. Like the boxing glove's, it goes round the forearm and any sleeve.
        sweep((0, -.205, 0), (0, -.02, 0), [(0, 0, .034, .112), (.006, 0, .034, .12), (.02, 0, .034, .12), (.027, 0, .034, .112), (.06, 0, .034, .106), (.1, 0, .034, .1), (.13, 0, .034, .089), (.16, 0, .026, .08), (.18, 0, .016, .076)], -.06, iron, back, decal=battered),
        sweep((0, -.1, 0), (0, -.07, 0), [(0, 0, .034, .099), (.004, 0, .034, .104), (.02, 0, .034, .1), (.026, 0, .034, .092)], .1, "steel", back),
        # The palm.
        sweep((0, -.1, 0), (0, .09, 0), [(0, 0, 0, .066), (.016, 0, 0, .07), (.03, 0, 0, .07), (.06, 0, 0, .088), (.15, 0, 0, .094), (.185, 0, -.002, .08)], 0, iron, back, decal=battered, wide=1.12),
    ]
    for k, x in enumerate((-.078, -.026, .026, .078)):
        x *= side
        short = .012 * (k == 3)  # The little finger.
        parts.append(limb((x, .098 - short, .072), (x, .112 - short, -.07), .0235, .03, .04 * (-1) ** k, iron, (0, 1, 0), decal=battered))
        parts.append(limb((x, .125 - short, -.088), (x, .012 + short, -.1), (.0235, .021), .026, .04 * (-1) ** k - .05, iron, (0, 0, -1), decal=battered))
        # Studded knuckles.
        parts.append(sweep((x, .09 - short, .05), (x, .135 - short, .1), [(0, 0, 0, .023), (.046, 0, 0, .022), (.06, 0, 0, .01)], 0, "steel", back))
    # The thumb, across the fingers.
    parts.append(limb((-side * .1, -.05, -.02), (-side * .1, .035, -.1), .024, .027, .05, iron, (-side, 0, 0), decal=battered))
    parts.append(limb((-side * .112, .03, -.132), (side * .01, .05, -.136), (.026, .021), .021, .08, iron, (0, 0, -1), decal=battered))
    # A riveted plate on the back of the hand.
    parts.append(limb((0, -.05, .09), (0, .06, .1), (.058, .08), .011, .1, "steel", back))
    for x, y in ((-.045, -.035), (.045, -.035), (-.06, .04), (.06, .04)):
        parts.append(sweep((x, y, .095), (x, y, .118), [(0, 0, 0, .009), (.02, 0, 0, .007)], 0, "steel", (0, 1, 0)))
    return [(boards, nails, lean @ turn, lean @ np.array(at) + offset) for boards, nails, turn, at in parts]


def glove_pair(name, glove, cuff, apart, tied=True):
    """Both gloves, knotted together by their laces. Upside down, that is how they hang on a back, one a little lower."""
    knot = np.array([0, -.36, -.11])
    parts = [sweep(knot - [0, .024, 0], knot + [0, .024, 0], [(0, 0, 0, .012), (.012, 0, 0, .022), (.036, 0, 0, .022), (.048, 0, 0, .012)], 0, "rope", (0, 0, 1))]
    for side in (-1, 1):
        a = np.radians(-5 * side)
        lean = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        offset = np.array([side * apart, side * .03 * tied, 0])
        parts += glove(side, offset, lean)
        if not tied:
            continue
        for x in (-.035, .035):
            parts.append(limb(lean @ [x, cuff, -.045] + offset, knot, .008, .008, 0, "rope"))
        parts.append(limb(knot, knot + [side * .05, .075, .02], .007, .007, .1, "rope"))  # A loose end.
    return parts if tied else parts[1:], False, PROPS.parent / "items" / name, 512


def boxing_gloves(tied=True):
    return glove_pair("boxing_gloves", boxing_glove_parts, -.16, .13, tied)


def boxing_glove():
    return boxing_glove_parts(), False, PROPS.parent / "items/boxing_gloves", 256


def super_punch_gloves(tied=True):
    return glove_pair("super_punch_gloves", iron_glove_parts, -.19, .145, tied)


def super_punch_glove():
    return iron_glove_parts(), False, PROPS.parent / "items/super_punch_gloves", 256


def item_icon(name, turn, scale, middle, model=None, item=None):
    """Draws a finished item as its 64x64 icon: its model seen from the front after `turn`, lit from the upper left.
    `model` is the folder of another model to draw instead, and `item` the item if its name is another one."""
    folder = PROPS.parent / "items" / (item or name)
    model = model or folder
    rows = [line.split() for line in (model / f"{name}.obj").read_text().splitlines()]
    points = np.array([r[1:] for r in rows if r[0] == "v"], float)
    spots = np.array([r[1:] for r in rows if r[0] == "vt"], float)
    image = np.array(Image.open(model / f"{name}.png").convert("RGB"))
    n, fine = 64, 4
    seen = (points - middle) @ turn.T * scale * fine
    depth, picture = np.full((n * fine,) * 2, -1e9), np.zeros((n * fine, n * fine, 4))
    Y, X = np.mgrid[0:n * fine, 0:n * fine] + .5
    X, Y = X - n * fine / 2, n * fine / 2 - Y
    for i in range(0, len(points), 4):
        for three in ((0, 1, 2), (0, 2, 3)):
            a, b, c = seen[[i + k for k in three]]
            area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if area < 1e-6:
                continue
            v = ((X - a[0]) * (c[1] - a[1]) - (Y - a[1]) * (c[0] - a[0])) / area
            w = ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) / area
            z = a[2] + v * (b[2] - a[2]) + w * (c[2] - a[2])
            on = (v >= 0) & (w >= 0) & (v + w <= 1) & (z > depth)
            s, t, r = spots[[i + k for k in three]]
            at = s + v[..., None] * (t - s) + w[..., None] * (r - s)
            normal = np.cross(b - a, c - a) / np.linalg.norm(np.cross(b - a, c - a))
            light = .75 + .55 * max(0, normal @ np.array([-.5, .6, .62]))
            texel = image[np.clip(((1 - at[on][:, 1]) * image.shape[0]).astype(int), 0, image.shape[0] - 1), np.clip((at[on][:, 0] * image.shape[1]).astype(int), 0, image.shape[1] - 1)]
            depth[on] = z[on]
            picture[on] = np.append(np.clip(texel * light, 0, 255), np.full((len(texel), 1), 255), 1)
    small = picture.reshape(n, fine, n, fine, 4).swapaxes(1, 2).reshape(n, n, -1, 4)
    covered = small[..., 3].sum(-1)
    icon = np.zeros((n, n, 4), np.uint8)
    inside = covered > 255 * fine * fine / 2
    icon[inside] = np.append(small[..., :3].sum(2) / np.maximum(covered, 1)[..., None] * 255, np.full((n, n, 1), 255), 2)[inside]
    near = np.zeros_like(inside)
    for axis, step in np.ndindex(2, 2):
        near |= np.roll(inside, 2 * step - 1, axis)
    icon[near & ~inside] = [*rgb(WOOD[0]), 255]
    Image.fromarray(icon).save(folder / "icon.png")


def greatsword():
    """The Greatsword item, pointing up +Y with its grip at the origin and its edges towards x."""
    parts = [
        limb((0, .2, 0), (0, 1.08, 0), (.058, .046), .011, .2, "steel"),  # The blade.
        limb((0, 1.08, 0), (0, 1.27, 0), (.046, .003), .011, .2, "steel"),
        limb((0, .2, 0), (0, .95, 0), (.016, .009), .0135, -.12, "steel"),
        limb((0, .1, 0), (0, .2, 0), .03, .015, -.05, "steel"),
        limb((-.17, .1, 0), (.17, .1, 0), .02, .022, -.12, "iron"),  # The guard, with turned-up ends.
        limb((0, -.29, 0), (0, .09, 0), .02, .017, -.12, None),
        limb((0, -.11, 0), (0, -.085, 0), .024, .021, -.1, "iron"),
        limb((0, -.345, 0), (0, -.285, 0), (.024, .036), .026, -.08, "iron"),
    ]
    for s in (-1, 1):
        parts.append(limb((s * .16, .1, 0), (s * .2, .145, 0), (.018, .012), .018, -.05, "iron"))
        parts.append(limb((s * .025, .2, 0), (s * .075, .235, 0), (.016, .004), .011, 0, "steel"))
    return parts, False, PROPS.parent / "items/greatsword"


def mystery_potion(name="mystery_potion", liquid="potion", sign="01110 10001 00001 00110 00100 00000 00100"):
    """The Mystery Potion item: a corked flask of murky violet, pointing up +Y with its grip at the middle of the glass."""
    def murk(image, at):
        x, y, z = np.floor(at[..., 0] / .0115), np.floor(at[..., 1] / .0115), at[..., 2]
        mark = np.array([[c == "1" for c in row] for row in sign.split()])
        i, j = (np.where(z > 0, x, -1 - x) + 2).astype(int), (2 - y).astype(int)
        on = (abs(z) > .03) & (i >= 0) & (i < 5) & (j >= 0) & (j < 7)
        on &= mark[np.clip(j, 0, 6), np.clip(i, 0, 4)]
        image[at[..., 1] > .048] = rgb(PLAIN["glass"][5])
        image[on] = rgb(CREAM[6])

    parts = [([Loft([(-.075, 0, 0, .05), (-.06, 0, 0, .072), (-.02, 0, 0, .084), (.02, 0, 0, .076), (.055, 0, 0, .045), (.075, 0, 0, .026), (.12, 0, 0, .024)], 0, liquid, murk)], [], LAID, HERE)]
    parts.append(([Loft([(.112, 0, 0, .033), (.128, 0, 0, .033)], .1, "glass")], [], LAID, HERE))
    parts.append(limb((0, .12, 0), (0, .165, 0), (.019, .023), .02, .1, None))
    return parts, False, PROPS.parent / f"items/{name}", 256


def health_potion():
    """The same flask, but red and with a cross on it."""
    return mystery_potion("health_potion", "red potion", "00000 00100 00100 11111 00100 00100 00000")


def poison_potion():
    """The same flask, but green and with a skull on it."""
    return mystery_potion("poison_potion", "green potion", "01110 11111 10101 11111 01110 01010 00000")


def infection_potion():
    """The same flask, but full of murky bile and with a clawing hand on it."""
    return mystery_potion("infection_potion", "bile potion", "01010 11010 11011 11111 01110 01110 00100")


def speed_potion():
    """The same flask, but yellow and with a lightning bolt on it."""
    return mystery_potion("speed_potion", "gold potion", "00011 00110 01100 11111 00110 01100 11000")


def ironskin_potion():
    """The same flask, but steel grey and with a shield on it."""
    return mystery_potion("ironskin_potion", "steel potion", "11111 11011 10001 11011 11111 01110 00100")


def crossbow(loaded=True):
    """The Crossbow item, shooting towards +Y with its top towards +X and its handle on the origin."""
    top, front = (1, 0, 0), (0, 1, 0)
    parts = [
        limb((.09, -.3, 0), (.09, .43, 0), (.036, .03), .036, .04, None, top),  # The stock.
        limb((.045, -.36, 0), (.075, -.14, 0), (.032, .03), .06, -.02, None, top),
        limb((-.1, -.045, 0), (.07, .015, 0), .02, .026, -.08, None, front),  # The handle.
        limb((.065, .1, 0), (.01, .075, 0), .007, .007, 0, "iron", front),
        limb((.09, .36, 0), (.09, .4, 0), .042, .042, -.1, "iron", top),
    ]
    for s in (-1, 1):
        parts.append(limb((.13, -.08, s * .02), (.13, .43, s * .02), .009, .009, .1, None, top))  # The groove.
        parts.append(limb((.1, .42, 0), (.1, .39, s * .19), (.03, .027), .012, .05, "iron", front))
        parts.append(limb((.1, .393, s * .185), (.1, .27, s * .34), (.027, .015), .01, .1, "iron", front))
        parts.append(limb((.1, .275, s * .33), (.14, -.09, 0) if loaded else (.14, .27, 0), .006, .006, .1, "rope", top))
    if loaded:
        turn = np.array([[0, 1, 0], [0, 0, -1], [-1, 0, 0]])
        parts += [(boards, nails, turn @ way, turn @ at + [.155, .56, 0]) for boards, nails, way, at in arrow_parts()]
    return parts, False, PROPS.parent / "items/crossbow", 512


def empty_crossbow():
    """The same one without its arrow, its string let go."""
    return crossbow(False)


def flintlock(loaded=True):
    """The Flintlock pistol, shooting towards +Y with its top towards +X and its grip on the origin."""
    top, front, side = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    parts = [
        # Curved wooden pistol grip with a brass pommel cap.
        limb((-.095, -.085, 0), (-.03, -.03, 0), (.022, .026), .024, -.06, None, front),
        limb((-.035, -.035, 0), (.05, .02, 0), (.024, .026), .024, -.04, None, front),
        limb((-.112, -.102, 0), (-.088, -.08, 0), (.027, .029), .028, .08, "gold potion", front),
        # Wooden forestock under the barrel.
        limb((.056, .005, 0), (.056, .335, 0), (.024, .02), .023, -.02, None, top),
        # Heavy dark-iron barrel, thicker at the breech, with a flared muzzle ring.
        limb((.092, .005, 0), (.092, .115, 0), (.026, .024), .025, -.04, "dark iron", top),
        limb((.092, .105, 0), (.092, .415, 0), (.022, .02), .021, .02, "dark iron", top),
        limb((.092, .385, 0), (.092, .418, 0), .026, .026, .08, "dark iron", top),
        limb((.092, .416, 0), (.092, .421, 0), .012, .012, 0, "black", top),
        # Brass barrel bands and ramrod under the forestock.
        limb((.074, .185, 0), (.074, .203, 0), .027, .034, .08, "gold potion", top),
        limb((.074, .305, 0), (.074, .323, 0), .026, .032, .08, "gold potion", top),
        limb((.032, .14, 0), (.032, .375, 0), .007, .007, .06, "rope", top),
        # Brass trigger guard and iron trigger.
        limb((.045, .025, 0), (.012, .042, 0), .007, .007, .08, "gold potion", front),
        limb((.012, .04, 0), (.012, .095, 0), .007, .007, .08, "gold potion", top),
        limb((.012, .095, 0), (.045, .108, 0), .007, .007, .08, "gold potion", front),
        limb((.048, .068, 0), (.022, .058, 0), .006, .006, 0, "iron", front),
        # Flintlock plate and brass flash pan on the right side.
        limb((.07, .028, .021), (.07, .122, .021), .007, .022, .05, "steel", side),
        limb((.086, .086, .024), (.086, .112, .024), .012, .011, .08, "gold potion", side),
    ]
    if loaded:
        # Cocked hammer holding a flint, and upright frizzen.
        parts += [
            limb((.076, .062, .027), (.118, .036, .027), .008, .011, .05, "steel", side),
            limb((.116, .036, .027), (.126, .058, .027), .009, .01, .1, "dark iron", side),
            limb((.09, .108, .026), (.122, .118, .026), .009, .008, .08, "steel", side),
        ]
    else:
        # Hammer struck forward into the pan, frizzen knocked forward.
        parts += [
            limb((.076, .066, .027), (.11, .095, .027), .008, .011, .05, "steel", side),
            limb((.108, .095, .027), (.114, .11, .027), .009, .01, .1, "dark iron", side),
            limb((.09, .112, .026), (.102, .144, .026), .009, .008, .08, "steel", side),
        ]
    shift = np.array([0.035, 0.035, 0.0])
    parts = [(boards, nails, way, at + shift) for boards, nails, way, at in parts]
    return parts, False, PROPS.parent / "items/flintlock", 256


def empty_flintlock():
    """The same pistol after firing, its hammer forward and frizzen open."""
    return flintlock(False)


def glock(loaded=True):
    """The Glock pistol, shooting towards +Y with its top towards +X and its grip on the origin."""
    top, front, side = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    slide_shift = 0.0 if loaded else -0.048
    parts = [
        # Squared matte-black polymer grip and magazine baseplate.
        limb((-.095, -.045, 0), (.045, .022, 0), (.02, .022), .024, -.04, "black", front),
        limb((-.106, -.05, 0), (-.092, -.042, 0), .023, .027, .06, "dark iron", front),
        # Polymer lower frame / dust cover under the slide.
        limb((.05, -.005, 0), (.05, .218, 0), .02, .016, -.02, "black", top),
        # Squared polymer trigger guard and trigger.
        limb((.045, .028, 0), (.008, .036, 0), .007, .007, .04, "black", front),
        limb((.008, .036, 0), (.008, .105, 0), .007, .007, .04, "black", top),
        limb((.008, .105, 0), (.045, .105, 0), .007, .007, .04, "black", front),
        limb((.044, .065, 0), (.02, .056, 0), .005, .006, 0, "dark iron", front),
        # Blocky flat-topped dark-iron slide (locks back when empty).
        limb((.084, -.018 + slide_shift, 0), (.084, .232 + slide_shift, 0), .021, .021, .04, "dark iron", top),
        # Ejection port accent on the right/top of the slide.
        limb((.092, .072 + slide_shift, .01), (.092, .118 + slide_shift, .01), .012, .013, .08, "steel", top),
        # Rear sight and bright front sight dot.
        limb((.106, -.008 + slide_shift, -.011), (.106, .006 + slide_shift, -.011), .006, .006, .06, "black", top),
        limb((.106, -.008 + slide_shift, .011), (.106, .006 + slide_shift, .011), .006, .006, .06, "black", top),
        limb((.107, .212 + slide_shift, 0), (.107, .225 + slide_shift, 0), .005, .006, .1, "enamel", top),
    ]
    if loaded:
        # Dark bore at the front of the slide.
        parts.append(limb((.084, .231, 0), (.084, .236, 0), .01, .01, 0, "black", top))
    else:
        # Exposed steel barrel when the slide is locked back.
        parts.append(limb((.084, .16, 0), (.084, .232, 0), .012, .012, .08, "steel", top))
        parts.append(limb((.084, .231, 0), (.084, .236, 0), .008, .008, 0, "black", top))
    shift = np.array([0.028, 0.014, 0.0])
    parts = [(boards, nails, way, at + shift) for boards, nails, way, at in parts]
    return parts, False, PROPS.parent / "items/glock", 256


def empty_glock():
    """The same Glock with its slide locked back after the last round."""
    return glock(False)


def uzi(loaded=True):
    """The Uzi submachine gun, shooting towards +Y with its top towards +X and its grip on the origin, which the magazine runs through."""
    top, front = (1, 0, 0), (0, 1, 0)
    parts = [
        # Long boxy receiver, and the lid on top of it.
        limb((.078, -.13, 0), (.078, .185, 0), .025, .03, -.02, "dark iron", top),
        limb((.11, -.122, 0), (.11, .178, 0), .019, .005, .1, "dark iron", top),
        limb((.078, -.137, 0), (.078, -.13, 0), .021, .025, .15, "steel", top),
        # Barrel nut, barrel and its dark bore.
        limb((.082, .185, 0), (.082, .208, 0), .02, .02, .05, "steel", top),
        limb((.082, .208, 0), (.082, .262, 0), .011, .011, 0, "dark iron", top),
        limb((.082, .261, 0), (.082, .265, 0), .006, .006, 0, "black", top),
        # Chunky handguard under the front.
        limb((.042, .078, 0), (.042, .172, 0), .029, .02, .02, "black", top),
        # Pistol grip, with the collar for the magazine.
        limb((-.088, -.022, 0), (.05, -.006, 0), .021, .03, -.02, "black", front),
        limb((-.094, -.023, 0), (-.08, -.021, 0), .024, .033, .08, "dark iron", front),
        # Trigger guard and trigger.
        limb((.05, .078, 0), (-.002, .072, 0), .007, .005, .06, "dark iron", front),
        limb((-.002, .02, 0), (-.002, .077, 0), .007, .005, .06, "dark iron", top),
        limb((.048, .046, 0), (.014, .04, 0), .005, .006, .1, "steel", front),
        # Cocking knob in its slot.
        limb((.113, -.03, 0), (.113, .15, 0), .006, .0035, -.1, "black", top),
        limb((.114, .09 if loaded else .005, 0), (.134, .09 if loaded else .005, 0), .012, .012, .1, "steel", front),
        # Sights between their ears.
        *[limb((.112, y, z), (.14, y, z), (.011, .006), .004, .05, "dark iron", (0, 0, 1)) for y in (-.105, .165) for z in (-.014, .014)],
        limb((.112, .165, 0), (.132, .165, 0), .003, .003, .1, "enamel", front),
        # Folded stock: two struts along the bottom, and the butt plate against the grip's back.
        *[limb((.036, -.128, z), (.036, -.04, z), .005, .007, .1, "steel", top) for z in (-.02, .02)],
        limb((.02, -.128, 0), (.052, -.128, 0), .026, .007, .1, "steel", front),
    ]
    # Ribs pressed into both sides, and the ejection port on the right.
    for z in (-.026, .026):
        parts += [limb((x, -.11, z), (x, .03 if z > 0 else .15, z), .005, .003, .12, "dark iron", (0, 0, z)) for x in (.064, .084)]
    parts.append(limb((.086, .05, .0255), (.086, .115, .0255), .012, .002, .1, "steel", (0, 0, 1)))
    if loaded:
        parts += [
            limb((-.205, -.036, 0), (-.085, -.022, 0), .0145, .021, .05, "steel", front),
            limb((-.215, -.037, 0), (-.203, -.036, 0), .018, .025, 0, "dark iron", front),
        ]
    shift = np.array([.028, .014, 0])
    return [(boards, nails, way, at + shift) for boards, nails, way, at in parts], False, PROPS.parent / "items/uzi", 256


def empty_uzi():
    """The same Uzi without its magazine, and its bolt open."""
    return uzi(False)


def jetpack():
    """Cobbled-together medieval-steampunk boiler jetpack, standing on its nozzles at y=0, backplate at -z."""
    parts = []
    # Rough wooden plank backplate with iron nail-plates and rope shoulder harness (-z).
    parts.append(limb((-.062, .12, -.072), (-.056, .46, -.072), .054, .016, -.08, None, (0, 0, 1)))
    parts.append(limb((.06, .13, -.072), (.064, .445, -.072), .054, .016, -.12, "rotten", (0, 0, 1)))
    parts.append(limb((-.145, .37, -.058), (.145, .382, -.058), .022, .014, -.06, "rusty", (0, 1, 0)))
    parts.append(limb((-.145, .185, -.058), (.145, .175, -.058), .022, .014, -.04, "rusty", (0, 1, 0)))
    # Frays of rope lashing the boiler tanks to the timber frame + worn leather/rope shoulder loops.
    for side in (-1, 1):
        parts.append(limb((side * .092, .43, -.078), (side * .085, .495, -.05), .02, .014, -.05, "mud", (0, 0, 1)))
    parts.append(limb((-.165, .355, .01), (.165, .368, .01), .016, .062, .02, "rope", (0, 1, 0)))
    parts.append(limb((-.165, .205, .01), (.165, .192, .01), .016, .062, -.04, "rope", (0, 1, 0)))
    # Central iron boiler manifold, crooked brass steam pipe, and brass pressure-gauge valve.
    parts.append(limb((0, .22, .018), (0, .35, .018), .032, .03, -.05, "cast iron", (0, 0, 1)))
    parts.append(limb((-.095, .31, .022), (.095, .285, .022), .016, .016, .04, "gold potion", (0, 1, 0)))
    parts.append(limb((-.085, .41, -.01), (.02, .455, .025), .014, .014, .02, "gold potion", (0, 0, 1)))
    parts.append(limb((.02, .35, .025), (.02, .465, .025), .016, .016, .06, "gold potion", (0, 0, 1)))
    # Valve wheel crossbar at top of central pipe.
    parts.append(limb((-.022, .468, .025), (.062, .468, .025), .011, .011, .08, "rusty", (0, 1, 0)))
    parts.append(limb((.02, .468, -.015), (.02, .468, .065), .011, .011, .08, "rusty", (1, 0, 0)))
    # Twin mismatched riveted boiler tanks (left slightly taller rusty iron, right patched dark iron).
    tanks = [
        (-1, -.102, .465, "rusty", "cast iron", .01),
        (1, .102, .435, "dark iron", "rusty", -.012),
    ]
    for side, cx, top_y, body_mat, band_mat, tilt in tanks:
        # Main boiler drum, slightly canted for a scrap-built look.
        parts.append(limb((cx, .115, .015), (cx + tilt, top_y, .015), .064, .062, -.02, body_mat, (0, 0, 1)))
        # Riveted iron/brass barrel hoops (unevenly placed).
        parts.append(limb((cx + tilt * .7, top_y - .08, .015), (cx + tilt * .8, top_y - .04, .015), .07, .068, .03, band_mat, (0, 0, 1)))
        parts.append(limb((cx + tilt * .2, .17, .015), (cx + tilt * .3, .21, .015), .07, .068, .04, "gold potion" if side == 1 else band_mat, (0, 0, 1)))
        # Hammered dome cap & brass steam stack / pressure plug.
        parts.append(limb((cx + tilt, top_y, .015), (cx + tilt, top_y + .042, .015), (.064, .034), .05, .02, "rusty" if side == 1 else "cast iron", (0, 0, 1)))
        parts.append(limb((cx + tilt, top_y + .042, .015), (cx + tilt, top_y + .078, .015), .018, .018, .06, "gold potion", (0, 0, 1)))
        # Scrap brass patch plate bolted onto the outside of each tank.
        parts.append(limb((cx + side * .058, .25, .02), (cx + side * .058, .33, .02), .014, .034, .02, "gold potion" if side == -1 else "rusty", (1, 0, 0)))
        # Ragged flared cast-iron furnace funnels at the bottom, glowing with coals/embers inside.
        parts.append(limb((cx, .072, .015), (cx, .115, .015), (.032, .054), .044, -.06, "rusty", (0, 0, 1)))
        parts.append(limb((cx, .004, .015), (cx, .072, .015), (.058, .03), .046, -.08, "cast iron", (0, 0, 1)))
        parts.append(limb((cx, .002, .015), (cx, .014, .015), .042, .042, .12, "ember", (0, 0, 1)))
    folder = PROPS.parent / "items/jetpack"
    folder.mkdir(parents=True, exist_ok=True)
    _jetpack_icon(folder / "icon.png")
    return parts, False, folder, 256


def _jetpack_icon(path):
    """64x64 pixel-art icon matching the dark-iron, rust-patched steampunk jetpack model."""
    n = 64
    img = np.zeros((n, n, 4), np.uint8)
    def rect(x0, y0, x1, y1, color):
        img[max(0, y0):min(n, y1), max(0, x0):min(n, x1)] = [*rgb(color), 255]
    # Dark weathered timber backplate peeking behind the boilers.
    rect(21, 14, 43, 40, "271c19")
    rect(23, 15, 31, 39, "3a2a24")
    # Center cast-iron manifold + brass steam pipe + rusty valve wheel.
    rect(27, 23, 37, 35, "18181a")
    rect(22, 26, 42, 30, "926417")
    rect(31, 13, 35, 25, "b5811f")
    rect(27, 11, 39, 14, "4a2f23")
    # Left boiler tank (taller, dark iron with rust patches) and right boiler tank (dark iron).
    for cx, top_y, base, hi, sh, top_band, bot_band in (
        (19, 11, "2a2d34", "3d414a", "18191e", "18181a", "18181a"),
        (45, 13, "2a2d34", "494e58", "14161a", "202022", "b5811f"),
    ):
        rect(cx - 7, top_y + 2, cx + 7, 42, base)
        rect(cx - 6, top_y, cx + 6, top_y + 3, hi)
        rect(cx - 5, top_y + 3, cx - 2, 41, hi)
        rect(cx + 3, top_y + 3, cx + 6, 41, sh)
        # Brass chimney/valve plug on top.
        rect(cx - 2, top_y - 4, cx + 2, top_y, "b5811f")
        rect(cx - 2, top_y - 4, cx, top_y, "e4ba5a")
        # Iron & brass hoops + pale rope lashing.
        rect(cx - 8, 19, cx + 8, 22, top_band)
        rect(cx - 8, 22, cx + 8, 24, "857459")
        rect(cx - 8, 33, cx + 8, 36, bot_band)
        rect(cx - 8, 36, cx + 8, 38, "665842")
        # Flared cast-iron furnace nozzle.
        rect(cx - 4, 42, cx + 4, 45, "202022")
        rect(cx - 6, 45, cx + 6, 50, "14161a")
        rect(cx - 4, 46, cx - 1, 49, "373739")
        # Flame puff under nozzle.
        rect(cx - 4, 50, cx + 4, 54, "f0701e")
        rect(cx - 2, 51, cx + 2, 57, "ffb43c")
        rect(cx - 1, 51, cx + 1, 54, "ffe9a0")
    # Rust blotches on the left tank and brass patch on its outer edge (matching the 3D model).
    rect(15, 25, 22, 31, "5a3722")
    rect(17, 26, 20, 29, "6e462d")
    rect(14, 38, 23, 41, "4a2f23")
    rect(11, 25, 14, 32, "b5811f")
    rect(11, 25, 12, 31, "e4ba5a")
    # Subtle rust patch on the right tank's outer edge.
    rect(50, 25, 53, 32, "4a2f23")
    # Dark 1px outline around non-empty pixels.
    filled = img[..., 3] > 0
    edge = np.zeros_like(filled)
    for axis, step in np.ndindex(2, 2):
        edge |= np.roll(filled, 2 * step - 1, axis)
    img[edge & ~filled] = [*rgb("120f10"), 255]
    Image.fromarray(img).save(path)


def propane_jetpack():
    """Single weathered propane tank strapped to a scrap board with sketchy brass piping and one nozzle."""
    parts = []
    # Rough scrap-wood backplate & worn leather shoulder loops (-z).
    parts.append(limb((-.045, .13, -.08), (-.04, .45, -.08), .055, .016, -.1, "rotten", (0, 0, 1)))
    parts.append(limb((.048, .14, -.08), (.052, .44, -.08), .05, .016, -.06, None, (0, 0, 1)))
    for side in (-1, 1):
        parts.append(limb((side * .085, .42, -.085), (side * .078, .485, -.055), .018, .013, -.06, "mud", (0, 0, 1)))
    # Chunky single cream/off-white propane cylinder slightly canted, with rusty grime bands and foot ring.
    parts.append(limb((0, .14, .018), (.008, .43, .018), .105, .095, -.04, "enamel", (0, 0, 1)))
    # Rounded top & bottom domes of the propane tank.
    parts.append(limb((.008, .43, .018), (.008, .475, .018), (.105, .062), .078, -.02, "enamel", (0, 0, 1)))
    parts.append(limb((0, .105, .018), (0, .14, .018), (.068, .105), .078, -.08, "enamel", (0, 0, 1)))
    # Welded middle seam & rusty lower scuff band.
    parts.append(limb((.004, .275, .018), (.004, .295, .018), .108, .098, -.05, "rusty", (0, 0, 1)))
    # Rope lashings & crooked rusty iron clamp tying the tank to the plank.
    parts.append(limb((-.12, .35, .0), (.12, .365, .0), .018, .085, .02, "rope", (0, 1, 0)))
    parts.append(limb((-.12, .20, .0), (.12, .185, .0), .018, .085, -.04, "rope", (0, 1, 0)))
    parts.append(limb((-.118, .325, -.01), (.118, .335, -.01), .015, .072, -.06, "rusty", (0, 1, 0)))
    # Iconic propane protective top collar / carry ring.
    parts.append(limb((-.052, .465, .018), (-.052, .53, .018), .014, .048, -.04, "enamel", (1, 0, 0)))
    parts.append(limb((.068, .465, .018), (.068, .53, .018), .014, .048, -.04, "enamel", (1, 0, 0)))
    parts.append(limb((-.056, .522, -.02), (.072, .522, -.02), .016, .014, -.04, "enamel", (0, 1, 0)))
    # Brass shutoff valve + crooked valve wheel inside collar.
    parts.append(limb((.008, .475, .018), (.008, .525, .018), .018, .018, .06, "gold potion", (0, 0, 1)))
    parts.append(limb((-.022, .528, .018), (.038, .528, .018), .011, .011, .05, "rusty", (0, 1, 0)))
    # Sketchy external brass feed pipe looping out of the top valve down the right side into the bottom burner!
    parts.append(limb((.015, .505, .03), (.115, .485, .045), .014, .014, .04, "gold potion", (0, 1, 0)))
    parts.append(limb((.115, .485, .045), (.128, .12, .045), .014, .014, .02, "gold potion", (0, 0, 1)))
    parts.append(limb((.128, .12, .045), (.025, .078, .022), .014, .014, .04, "gold potion", (0, 1, 0)))
    # Crooked pressure gauge / scrap regulator box bolted to the pipe.
    parts.append(limb((.122, .31, .052), (.122, .375, .052), .028, .022, -.04, "cast iron", (0, 0, 1)))
    parts.append(limb((.122, .33, .065), (.122, .358, .065), .018, .01, .08, "gold potion", (0, 0, 1)))
    # Single makeshift flared cast-iron thruster nozzle at the bottom + ember glow.
    parts.append(limb((0, .068, .018), (0, .108, .018), (.038, .062), .05, -.06, "rusty", (0, 0, 1)))
    parts.append(limb((0, .004, .018), (0, .068, .018), (.068, .036), .052, -.08, "cast iron", (0, 0, 1)))
    parts.append(limb((0, .002, .018), (0, .014, .018), .05, .05, .12, "ember", (0, 0, 1)))
    folder = PROPS.parent / "items/propane_jetpack"
    folder.mkdir(parents=True, exist_ok=True)
    _propane_jetpack_icon(folder / "icon.png")
    return parts, False, folder, 256


def _propane_jetpack_icon(path):
    """64x64 pixel-art icon for the sketchy single-tank propane jetpack."""
    n = 64
    img = np.zeros((n, n, 4), np.uint8)
    def rect(x0, y0, x1, y1, color):
        img[max(0, y0):min(n, y1), max(0, x0):min(n, x1)] = [*rgb(color), 255]
    # Scrap timber board peeking behind the tank.
    rect(19, 16, 44, 41, "3a2a24")
    rect(20, 17, 25, 40, "4e3a30")
    # Propane top protective collar + brass valve.
    rect(23, 8, 41, 15, "8b8c85")
    rect(25, 10, 39, 14, "202022")
    rect(29, 9, 35, 15, "b5811f")
    rect(27, 8, 37, 10, "5a3722")
    # Single chunky weathered cream/off-white propane cylinder.
    rect(21, 16, 43, 42, "a7a79f")
    rect(23, 14, 41, 17, "bfbeb4")
    rect(23, 17, 28, 41, "d3d1c7")
    rect(38, 17, 42, 41, "6b6c67")
    # Rusty seam & dirt blotch.
    rect(21, 27, 43, 30, "5a3722")
    rect(24, 38, 32, 41, "4a2f23")
    # Rope lashings across the tank.
    rect(20, 21, 44, 24, "857459")
    rect(20, 34, 44, 37, "665842")
    # Sketchy brass feed pipe + regulator box on the right side.
    rect(38, 12, 47, 15, "b5811f")
    rect(45, 12, 48, 45, "d19d33")
    rect(36, 43, 48, 46, "b5811f")
    rect(43, 25, 50, 32, "202022")
    rect(45, 27, 48, 30, "e4ba5a")
    # Single flared cast-iron thruster nozzle + sputtering orange flame.
    rect(27, 42, 37, 45, "442819")
    rect(24, 45, 40, 50, "18181a")
    rect(26, 46, 30, 49, "373739")
    rect(27, 50, 37, 55, "f0701e")
    rect(29, 51, 35, 58, "ffb43c")
    rect(31, 51, 33, 55, "ffe9a0")
    # Dark 1px outline around non-empty pixels.
    filled = img[..., 3] > 0
    edge = np.zeros_like(filled)
    for axis, step in np.ndindex(2, 2):
        edge |= np.roll(filled, 2 * step - 1, axis)
    img[edge & ~filled] = [*rgb("120f10"), 255]
    Image.fromarray(img).save(path)


def grapple_prongs(at=HERE):
    """The three-pronged steel hook of the Grapple Hook, pointing up +Y, with the foot of its shaft 0.235 m over `at`."""
    parts = [([Loft([(.235, 0, 0, .026), (.43, 0, 0, .026)], -.1, "steel")], [], LAID, at),
        ([Loft([(.36, 0, 0, .034), (.41, 0, 0, .034)], 0, "red potion")], [], LAID, at),
        ([Loft([(.42, 0, 0, .036), (.45, 0, 0, .05), (.53, 0, 0, .05), (.566, 0, 0, .024)], -.05, "steel")], [], LAID, at)]
    bend = [(.03, .52), (.125, .535), (.195, .475), (.222, .385)]  # How far out and how high.
    for k in range(3):
        turn = np.radians(20 + 120 * k)
        out = np.array([np.cos(turn), 0, np.sin(turn)])
        aside = np.array([-out[2], 0, out[0]])
        spot = lambda reach, high: out * reach + [0, high, 0] + at
        for i, (a, b) in enumerate(zip(bend, bend[1:])):
            parts.append(limb(spot(*a), spot(*b), (.024 - .003 * i, .021 - .003 * i), .019, .05 - .06 * i, "steel", aside))
        parts.append(limb(spot(.226, .40), spot(.232, .30), (.042, .003), .013, .2, "steel", aside))  # The barbed point.
    return parts


def hook():
    """What the Grapple Hook shoots."""
    return grapple_prongs(), False, PROPS.parent / "items/grapple_hook", 256


def held_grappler():
    """The Grapple Hook item, shooting towards +Y with its handle on the origin: a small cask with the hook sticking out of it."""
    cask = np.array([.19, 0, 0])
    parts = grapple_prongs(cask + [0, .025, 0])
    around = [np.pi * k / 4 for k in range(8)]
    rows = [(-.085, .083), (.02, .1), (.15, .1), (.255, .083)]
    for (low, thin), (high, wide) in zip(rows, rows[1:]):  # Eight staves, bulging in the middle.
        for k, turn in enumerate(around):
            out = np.array([np.cos(turn), 0, np.sin(turn)])
            half = np.tan(np.pi / 8)
            parts.append(limb(cask + out * (thin - .012) + [0, low, 0], cask + out * (wide - .012) + [0, high, 0], (thin * half, wide * half), .012,
                (-.06, .05, 0, .1)[k % 4], None, out, keep=(0, 1, 2, 4)))
    parts.append(([Loft([(-.08, 0, 0, .075), (.215, 0, 0, .075)], -.35, "black")], [], LAID, cask))  # Dark inside.
    for y, wide in ((-.075, .092), (.225, .094)):
        parts.append(([Loft([(y, 0, 0, wide), (y + .03, 0, 0, wide + (.004 if y < 0 else -.004))], .05, "dark iron")], [], LAID, cask))
    parts.append(([Loft([(.055, 0, 0, .108), (.115, 0, 0, .108)], 0, "rope")], [], LAID, cask))
    top, front = (1, 0, 0), (0, 1, 0)
    parts.append(limb((-.1, -.045, 0), (.1, .015, 0), .022, .024, -.08, None, front))  # The handle.
    parts.append(limb((-.075, -.0375, 0), (.02, -.009, 0), .026, .028, 0, "red", front))
    parts.append(limb((-.12, -.051, 0), (-.09, -.042, 0), .027, .029, 0, "iron", front))
    parts.append(limb((.03, .085, 0), (.095, .1, 0), .008, .008, 0, "iron", front))  # The trigger guard.
    parts.append(limb((.03, .005, 0), (.03, .092, 0), .008, .008, 0, "iron", top))
    return parts, False, PROPS.parent / "items/grapple_hook", 512


def spring():
    """The Double Jump Spring item: a bare steel coil round the hand, along +Y with its grip at the origin."""
    turns, sides, radius, half = 3, 10, .1, .015
    count = turns * sides
    low, high = -.045, .178
    rings = []
    for i in range(count + 1):
        turn = 2 * np.pi * i / sides
        out = np.array([np.cos(turn), 0, np.sin(turn)])
        middle = out * radius + [0, low + (high - low) * i / count, 0]
        rings.append([middle + out * a * half + np.array([0, b * half, 0]) for a, b in ((1, .45), (.45, 1), (-.45, 1), (-1, .45), (-1, -.45), (-.45, -1), (.45, -1), (1, -.45))])

    def worn(image, at):
        """Shiny along the outside of the wire and dark along the inside, with nicks, as on the other steel."""
        steel, out = np.array([rgb(c) for c in STEEL]), np.hypot(at[..., 0], at[..., 2]) - radius
        nicks = np.sin(np.floor(at[..., 0] * DENSITY) * 12.99 + np.floor(at[..., 1] * DENSITY) * 78.23 + np.floor(at[..., 2] * DENSITY) * 37.72) > .93
        tone = np.where(out > .011, 6, np.where(out > .002, 5, np.where(out > -.01, 4, 2))) - nicks
        image[:] = steel[tone]

    parts = []
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        bit = Loft([(0, 0, 0, 1), (1, 0, 0, 1)], 0, "steel", worn)
        bit.faces = [(np.array([a[k], a[(k + 1) % 8], b[(k + 1) % 8], b[k]]), False) for k in range(8)]
        if i in (0, count - 1):  # The cut ends.
            ring, way = (a, -1) if i == 0 else (b, 1)
            bit.faces += [(np.array([ring[k] for k in quad][::way]), False) for quad in ([0, 1, 2, 3], [7, 0, 3, 4], [4, 5, 6, 7])]
        parts.append(([bit], [], STANDING, HERE))
    return parts, False, PROPS.parent / "items/double_jump_spring", 256


def hunting_rifle():
    """The Hunting Rifle, shooting towards +Y with its top towards +X and its grip on the origin."""
    top, front, side = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    parts = [
        # Wooden buttstock with rubber buttpad: tall vertically (X), narrow side-to-side (Z).
        limb((.022, -.30, 0), (.046, .055, 0), (.044, .02), .018, -.04, None, side),
        limb((.022, -.32, 0), (.022, -.296, 0), .046, .019, 0, "black", side),
        # Grip neck at origin and long wooden forestock.
        limb((-.018, -.035, 0), (.052, .055, 0), (.017, .019), .022, -.06, None, front),
        limb((.056, .035, 0), (.056, .46, 0), (.019, .015), .022, -.02, None, top),
        # Dark-iron receiver and long slender rifle barrel.
        limb((.086, .04, 0), (.086, .24, 0), .023, .022, -.02, "dark iron", top),
        limb((.09, .23, 0), (.09, .76, 0), (.017, .013), .015, .02, "dark iron", top),
        limb((.09, .758, 0), (.09, .765, 0), .008, .008, 0, "black", top),
        # Front barrel band and iron trigger guard + trigger.
        limb((.072, .41, 0), (.072, .428, 0), .022, .028, .06, "dark iron", top),
        limb((.045, .03, 0), (.012, .042, 0), .006, .006, 0, "dark iron", front),
        limb((.012, .042, 0), (.012, .10, 0), .006, .006, 0, "dark iron", top),
        limb((.012, .10, 0), (.045, .112, 0), .006, .006, 0, "dark iron", front),
        limb((.046, .07, 0), (.02, .06, 0), .005, .005, 0, "steel", front),
        # Steel bolt handle sticking out on the right side.
        limb((.088, .085, .02), (.084, .085, .052), .007, .007, .08, "steel", side),
        limb((.084, .085, .048), (.078, .082, .064), .011, .011, .1, "steel", side),
        # Scope mounts and matte-black telescopic scope with glass lenses.
        limb((.106, .095, 0), (.132, .095, 0), .011, .012, .04, "dark iron", front),
        limb((.106, .225, 0), (.132, .225, 0), .011, .012, .04, "dark iron", front),
        limb((.142, .045, 0), (.142, .31, 0), .015, .015, .02, "black", top),
        limb((.142, .01, 0), (.142, .055, 0), (.021, .016), .02, .05, "black", top),
        limb((.142, .295, 0), (.142, .355, 0), (.016, .024), .023, .05, "black", top),
        limb((.142, .006, 0), (.142, .012, 0), .016, .016, .08, "glass", top),
        limb((.142, .353, 0), (.142, .36, 0), .019, .019, .08, "glass", top),
        # Top adjustment turret on the scope.
        limb((.156, .155, 0), (.166, .155, 0), .01, .01, .08, "dark iron", front),
    ]
    shift = np.array([-0.018, -0.01, 0.0])
    parts = [(boards, nails, way, at + shift) for boards, nails, way, at in parts]
    return parts, False, PROPS.parent / "items/hunting_rifle", 256


def fal(loaded=True):
    """The FAL, a long battle rifle with wooden furniture and iron sights, shooting towards +Y with its top towards +X and its grip on the origin."""
    top, front, side = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    parts = [
        # Wooden buttstock, deeper towards its rubber pad.
        limb((.03, -.315, 0), (.062, -.055, 0), (.056, .03), .019, -.04, None, side),
        limb((.027, -.333, 0), (.027, -.311, 0), .059, .021, 0, "black", side),
        # Pistol grip, leaning back.
        limb((-.1, -.036, 0), (.04, .004, 0), (.023, .019), .025, .02, "black", front),
        # Lower receiver, upper receiver and the lid on top.
        limb((.046, -.065, 0), (.046, .205, 0), .022, .02, .04, "dark iron", top),
        limb((.086, -.06, 0), (.086, .225, 0), .025, .025, -.04, "dark iron", top),
        limb((.113, -.05, 0), (.113, .2, 0), .016, .005, .1, "dark iron", top),
        # Trigger guard and trigger.
        limb((.028, .03, 0), (-.008, .036, 0), .007, .005, .06, "dark iron", front),
        limb((-.008, .032, 0), (-.008, .105, 0), .007, .005, .06, "dark iron", top),
        limb((-.008, .1, 0), (.03, .108, 0), .007, .005, .06, "dark iron", front),
        limb((.03, .07, 0), (.002, .06, 0), .005, .006, .1, "steel", front),
        # Collar for the magazine.
        limb((.016, .166, 0), (.05, .162, 0), .021, .038, .1, "dark iron", front),
        # Long wooden handguard, its iron caps and the vents in its sides.
        limb((.078, .225, 0), (.078, .465, 0), (.027, .023), .03, .04, None, top),
        limb((.078, .218, 0), (.078, .232, 0), .029, .034, .1, "dark iron", top),
        limb((.078, .458, 0), (.078, .474, 0), .026, .033, .1, "dark iron", top),
        *[limb((.09, y, z), (.09, y + .034, z), .006, .002, 0, "black", (0, 0, z)) for z in (-.0262, .0262) for y in (.262, .322, .382)],
        # Barrel, the gas tube over it, and the slotted flash hider.
        limb((.08, .47, 0), (.08, .7, 0), .012, .012, 0, "dark iron", top),
        limb((.108, .47, 0), (.108, .57, 0), .009, .009, .1, "steel", top),
        limb((.07, .56, 0), (.124, .56, 0), .015, .013, .05, "dark iron", front),
        limb((.08, .69, 0), (.08, .77, 0), .017, .017, .06, "dark iron", top),
        *[limb((.08, .71, z), (.08, .755, z), .004, .002, 0, "black", (0, 0, z)) for z in (-.0165, .0165)],
        limb((.08, .768, 0), (.08, .773, 0), .009, .009, 0, "black", top),
        # Iron sights: a post between two ears in front, a notched plate at the back.
        *[limb((.118, .56, z), (.16, .56, z), (.01, .006), .003, .05, "dark iron", side) for z in (-.013, .013)],
        limb((.118, .56, 0), (.15, .56, 0), .003, .003, .1, "enamel", front),
        *[limb((.114, -.03, z), (.147, -.03, z), (.014, .008), .004, .05, "dark iron", side) for z in (-.011, .011)],
        # Ejection port on the right, cocking handle on the left, and pins through the receiver.
        limb((.094, .09, .0255), (.094, .165, .0255), .011, .002, .1, "steel", side),
        limb((.092, .195, -.02), (.092, .195, -.052), .008, .008, .1, "steel", front),
        *[limb((.046, y - .006, z), (.046, y + .006, z), .006, .002, .15, "steel", (0, 0, z)) for z in (-.0225, .0225) for y in (-.03, .125)],
    ]
    if loaded:
        # Steel magazine, leaning forward a little more towards the bottom, with a rib down each side.
        parts += [
            limb((-.055, .172, 0), (.03, .163, 0), .016, .033, .02, "steel", front),
            limb((-.125, .188, 0), (-.05, .1725, 0), .016, .033, -.06, "steel", front),
            limb((-.136, .19, 0), (-.123, .1875, 0), .02, .037, .05, "dark iron", front),
            *[limb((-.115, .186, z), (.01, .166, z), .006, .002, .15, "steel", (0, 0, z)) for z in (-.0165, .0165)],
        ]
    shift = np.array([.012, .008, 0])
    return [(boards, nails, way, at + shift) for boards, nails, way, at in parts], False, PROPS.parent / "items/fal", 256


def empty_fal():
    """The same FAL without its magazine."""
    return fal(False)


def m16(loaded=True):
    """The M16, an all-black assault rifle with a carry handle, shooting towards +Y with its top towards +X and its grip on the origin."""
    top, front, side = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    parts = [
        # Straight-backed plastic stock, deeper towards its pad, on the tube that holds the recoil spring.
        limb((.04, -.3, 0), (.066, -.085, 0), (.056, .026), .018, .1, "black", side),
        limb((.04, -.314, 0), (.04, -.297, 0), .058, .02, .1, "dark iron", side),
        limb((.084, -.1, 0), (.084, -.055, 0), .018, .018, .1, "dark iron", top),
        # Pistol grip, leaning back.
        limb((-.1, -.04, 0), (.04, .0, 0), (.022, .018), .023, .08, "black", front),
        # Lower and upper receiver.
        limb((.046, -.06, 0), (.046, .17, 0), .02, .022, .02, "dark iron", top),
        limb((.086, -.06, 0), (.086, .185, 0), .022, .02, .1, "dark iron", top),
        # Collar for the magazine.
        limb((.002, .128, 0), (.05, .124, 0), .022, .037, .06, "dark iron", front),
        # Trigger guard and trigger.
        limb((-.006, .02, 0), (-.006, .096, 0), .007, .005, .06, "dark iron", top),
        limb((.028, .022, 0), (-.01, .026, 0), .007, .005, .06, "dark iron", front),
        limb((.03, .062, 0), (.002, .052, 0), .005, .006, .1, "steel", front),
        # Carry handle on two legs, with the back sight in it.
        limb((.1, -.045, 0), (.146, -.03, 0), .011, .016, .06, "dark iron", front),
        limb((.1, .135, 0), (.146, .115, 0), .011, .013, .06, "dark iron", front),
        limb((.15, -.05, 0), (.15, .13, 0), .012, .008, .14, "dark iron", top),
        *[limb((.155, -.04, z), (.172, -.04, z), .01, .003, .1, "dark iron", side) for z in (-.009, .009)],
        # Ribbed handguard, wide at the back, between two rings.
        limb((.078, .195, 0), (.078, .425, 0), (.031, .024), .033, .08, "black", top),
        *[limb((.078, y, 0), (.078, y + .012, 0), .0325 - (y - .195) * .03, .0355, .2, "black", top) for y in (.225, .262, .299, .336, .373)],
        limb((.078, .182, 0), (.078, .2, 0), .034, .037, .1, "dark iron", top),
        limb((.078, .42, 0), (.078, .432, 0), .026, .035, .1, "dark iron", top),
        # Barrel, and the front sight on its two slanted legs.
        limb((.08, .43, 0), (.08, .64, 0), .011, .011, .05, "dark iron", top),
        limb((.08, .445, 0), (.155, .486, 0), .009, .006, .08, "dark iron", front),
        limb((.08, .505, 0), (.155, .492, 0), .009, .006, .08, "dark iron", front),
        limb((.08, .44, 0), (.08, .512, 0), .016, .016, .08, "dark iron", top),
        limb((.15, .489, 0), (.17, .489, 0), .003, .003, .1, "enamel", front),
        # Flash hider with slots, and the dark bore.
        limb((.08, .632, 0), (.08, .692, 0), .016, .016, .12, "dark iron", top),
        *[limb((.08, .648, z), (.08, .684, z), .004, .002, 0, "black", (0, 0, z)) for z in (-.0155, .0155)],
        limb((.08, .69, 0), (.08, .695, 0), .009, .009, 0, "black", top),
        # Ejection port and the button behind it on the right, and pins through the receiver.
        limb((.088, .06, .0225), (.088, .135, .0225), .01, .002, .1, "steel", side),
        limb((.092, .012, .02), (.086, -.002, .04), .008, .008, .15, "dark iron", front),
        *[limb((.046, y - .006, z), (.046, y + .006, z), .006, .002, .1, "steel", (0, 0, z)) for z in (-.0205, .0205) for y in (-.03, .08)],
        # Cocking handle at the back.
        limb((.109, -.066, 0), (.109, -.052, 0), .026, .005, .15, "dark iron", top),
    ]
    if loaded:
        # Long magazine that bends forward halfway down.
        parts += [
            limb((-.06, .132, 0), (.01, .126, 0), .015, .031, .1, "cast iron", front),
            limb((-.14, .152, 0), (-.055, .1315, 0), .015, .031, .2, "cast iron", front),
            limb((-.15, .1545, 0), (-.137, .1513, 0), .019, .035, .1, "dark iron", front),
            *[limb((-.13, .149 + y, z), (-.06, .132 + y, z), .004, .002, .1, "dark iron", (0, 0, z)) for z in (-.0155, .0155) for y in (-.012, .012)],
        ]
    shift = np.array([.012, .01, 0])
    return [(boards, nails, way, at + shift) for boards, nails, way, at in parts], False, PROPS.parent / "items/m16", 256


def empty_m16():
    """The same M16 without its magazine."""
    return m16(False)


def double_barrel(loaded=True):
    """The Double Barrel, a short side-by-side shotgun, shooting towards +Y with its top towards +X and its grip on the origin.
    Empty, it hangs open at the hinge."""
    top, front, side = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    parts = [
        # Wooden buttstock and its steel plate, then the slim wrist at the hand.
        limb((-.012, -.29, 0), (.036, -.05, 0), (.056, .028), .02, -.02, None, side),
        limb((-.014, -.303, 0), (-.012, -.287, 0), .059, .022, .05, "dark iron", side),
        limb((.018, -.075, 0), (.056, .065, 0), (.026, .03), .019, -.05, None, side),
        # Steel action with its side plates and the lever that opens it.
        limb((.062, .05, 0), (.062, .155, 0), .032, .032, .02, "steel", top),
        *[limb((.062, .03, z), (.062, .125, z), .02, .004, .12, "steel", (0, 0, z)) for z in (-.031, .031)],
        limb((.096, .035, .004), (.096, .09, 0), (.007, .01), .005, .1, "dark iron", top),
        # Two hammers.
        *[limb((.088, .05, z), (.122, .026 if loaded else .066, z), (.008, .006), .006, .05, "dark iron", side) for z in (-.02, .02)],
        # Trigger guard with two triggers.
        limb((.032, .035, 0), (-.006, .046, 0), .007, .005, .05, "dark iron", front),
        limb((-.006, .042, 0), (-.006, .118, 0), .007, .005, .05, "dark iron", top),
        limb((-.006, .113, 0), (.034, .125, 0), .007, .005, .05, "dark iron", front),
        *[limb((.034, y, z), (.006, y - .008, z), .004, .005, .12, "steel", front) for y, z in ((.07, -.006), (.094, .006))],
    ]
    # What swings down: the barrels, the rib between them, a band, and the wooden forestock.
    barrels = [
        *[limb((.072, .157, z), (.072, .54, z), (.0225, .0195), .021, -.02, "dark iron", top) for z in (-.021, .021)],
        limb((.095, .16, 0), (.095, .535, 0), .006, .004, .14, "steel", top),
        limb((.101, .522, 0), (.101, .532, 0), .005, .005, .1, "enamel", top),
        limb((.072, .43, 0), (.072, .445, 0), .044, .024, .1, "steel", top),
        *[limb((.072, .538, z), (.072, .543, z), .0135, .0135, 0, "black", top) for z in (-.021, .021)],
        limb((.045, .165, 0), (.05, .375, 0), (.034, .026), .02, 0, None, top),
    ]
    if not loaded:
        barrels += [limb((.072, .153, z), (.072, .158, z), .0135, .0135, 0, "black", top) for z in (-.021, .021)]
        a, hinge = np.radians(-32), np.array([.04, .155, 0])
        # Top is +X and front +Y, so the muzzles drop towards -X.
        drop = np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]])
        barrels = [(boards, nails, drop @ way, drop @ (at - hinge) + hinge) for boards, nails, way, at in barrels]
    shift = np.array([-.03, 0, 0])
    return [(boards, nails, way, at + shift) for boards, nails, way, at in parts + barrels], False, PROPS.parent / "items/double_barrel", 256


def empty_double_barrel():
    """The same shotgun hanging open after both shots."""
    return double_barrel(False)


def spas_12(loaded=True):
    """The SPAS-12, a black combat shotgun with a skeleton stock, shooting towards +Y with its top towards +X and its grip on the origin.
    Empty, its bolt stays open."""
    top, front, side = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    parts = [
        # Skeleton stock: a strut from the top of the receiver, the butt plate and its hook.
        *[limb((.1, -.27, z), (.1, -.05, z), .005, .008, .1, "steel", top) for z in (-.017, .017)],
        limb((.1, -.17, 0), (.1, -.155, 0), .02, .006, .1, "steel", top),
        limb((-.005, -.285, 0), (.112, -.27, 0), .025, .008, .08, "dark iron", front),
        limb((-.005, -.285, 0), (.012, -.235, 0), .018, .006, .1, "steel", top),
        # Pistol grip, leaning back.
        limb((-.105, -.045, 0), (.035, .0, 0), (.024, .02), .026, .06, "black", front),
        # Big square receiver, its lid, and the back sight.
        limb((.065, -.065, 0), (.065, .185, 0), .027, .043, .02, "dark iron", top),
        limb((.109, -.055, 0), (.109, .18, 0), .019, .005, .12, "dark iron", top),
        *[limb((.11, -.035, z), (.132, -.035, z), .01, .004, .1, "dark iron", side) for z in (-.01, .01)],
        # Trigger guard and trigger.
        limb((.026, .03, 0), (-.012, .038, 0), .008, .005, .08, "dark iron", front),
        limb((-.012, .034, 0), (-.012, .112, 0), .008, .005, .08, "dark iron", top),
        limb((-.012, .107, 0), (.026, .116, 0), .008, .005, .08, "dark iron", front),
        limb((.026, .076, 0), (-.002, .066, 0), .005, .006, .1, "steel", front),
        # Barrel, and the shell tube under it with its cap.
        limb((.082, .185, 0), (.082, .62, 0), .0165, .0165, .02, "dark iron", top),
        limb((.04, .185, 0), (.04, .565, 0), .0165, .0165, .1, "dark iron", top),
        limb((.04, .56, 0), (.04, .585, 0), .02, .02, .15, "steel", top),
        limb((.03, .535, 0), (.098, .535, 0), .021, .01, .06, "dark iron", front),
        limb((.082, .618, 0), (.082, .623, 0), .0115, .0115, 0, "black", top),
        # Heat shield over the barrel, with holes along its top and sides.
        limb((.104, .19, 0), (.104, .5, 0), .021, .006, .1, "black", top),
        *[limb((.094, .19, z), (.094, .5, z), .016, .003, .1, "black", (0, 0, z)) for z in (-.021, .021)],
        *[limb((.11, y, 0), (.11, y + .022, 0), .009, .0015, -.3, "steel", top) for y in (.215, .26, .305, .35, .395, .44)],
        # Chunky forestock, with grooves to hold on to.
        limb((.036, .215, 0), (.036, .425, 0), (.034, .031), .03, .12, "black", top),
        *[limb((.036, y, 0), (.036, y + .014, 0), .037, .033, .24, "black", top) for y in (.24, .278, .316, .354, .392)],
        # Front sight.
        limb((.096, .59, 0), (.125, .598, 0), .004, .01, .1, "dark iron", front),
        limb((.122, .598, 0), (.13, .598, 0), .004, .006, .1, "enamel", front),
        # Ejection port on the right with the bolt in it, whose handle is at the back when it is empty.
        limb((.075, .06, .0275), (.075, .15, .0275), .015, .002, .1 if loaded else 0, "steel" if loaded else "black", side),
        limb((.075, .135 if loaded else .068, .026), (.075, .135 if loaded else .068, .056), .008, .008, .15, "steel", front),
    ]
    # Spare shells along the left side.
    parts.append(limb((.062, .0, -.028), (.062, .15, -.028), .012, .003, .1, "black", (0, 0, -1)))
    for y in (.018, .054, .09, .126):
        parts += [
            limb((.045, y, -.037), (.095, y, -.037), .011, .009, .15, "red", (0, 0, -1)),
            limb((.03, y, -.037), (.045, y, -.037), .0125, .0105, .1, "gold potion", (0, 0, -1)),
        ]
    shift = np.array([.01, .01, 0])
    return [(boards, nails, way, at + shift) for boards, nails, way, at in parts], False, PROPS.parent / "items/spas_12", 256


def empty_spas_12():
    """The same SPAS-12 with its bolt open after the last shell."""
    return spas_12(False)


def scar(loaded=True):
    """The SCAR, a modern assault rifle in tan with a red dot sight, shooting towards +Y with its top towards +X and its grip on the origin."""
    top, front, side = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    parts = [
        # Tan stock with a cheek rest, a hollow and a rubber pad.
        limb((.05, -.285, 0), (.07, -.085, 0), (.05, .036), .02, .05, "tan", side),
        limb((.103, -.25, 0), (.103, -.12, 0), .016, .01, .18, "tan", top),
        limb((.046, -.303, 0), (.046, -.282, 0), .056, .023, .05, "black", side),
        *[limb((.045, -.23, z), (.053, -.15, z), .016, .002, 0, "black", (0, 0, z)) for z in (-.0195, .0195)],
        limb((.07, -.09, 0), (.07, -.055, 0), .019, .03, .1, "black", top),
        # Pistol grip, leaning back.
        limb((-.1, -.042, 0), (.04, .0, 0), (.024, .019), .025, .08, "black", front),
        # Black lower receiver, and the long tan upper that runs on over the barrel.
        limb((.045, -.06, 0), (.045, .17, 0), .021, .022, .1, "black", top),
        limb((.087, -.06, 0), (.087, .41, 0), .025, .026, .06, "tan", top),
        limb((.055, .19, 0), (.055, .405, 0), .023, .012, -.06, "tan", top),
        limb((.046, .168, 0), (.046, .192, 0), .024, .02, .15, "tan", top),
        # Rail along the whole top, and one on either side in front.
        limb((.117, -.05, 0), (.117, .405, 0), .011, .005, .05, "black", top),
        *[limb((.1235, y, 0), (.1235, y + .012, 0), .0125, .0035, .15, "black", top) for y in np.arange(-.045, .4, .0265)],
        *[limb((.082, .25, z), (.082, .39, z), .009, .004, .15, "black", (0, 0, z)) for z in (-.028, .028)],
        # Collar for the magazine.
        limb((-.002, .13, 0), (.05, .126, 0), .0225, .039, .14, "black", front),
        # Trigger guard and trigger.
        limb((-.008, .022, 0), (-.008, .096, 0), .008, .005, .14, "black", top),
        limb((.028, .024, 0), (-.012, .028, 0), .008, .005, .14, "black", front),
        limb((.03, .064, 0), (.001, .054, 0), .005, .006, .1, "steel", front),
        # Barrel, gas block, and a flash hider with slots.
        limb((.08, .41, 0), (.08, .575, 0), .012, .012, .05, "dark iron", top),
        limb((.088, .41, 0), (.088, .455, 0), .018, .024, .1, "dark iron", top),
        limb((.08, .565, 0), (.08, .635, 0), .0175, .0175, .12, "dark iron", top),
        *[limb((.08, y, z), (.08, y + .014, z), .007, .002, 0, "black", (0, 0, z)) for z in (-.017, .017) for y in (.58, .605)],
        limb((.08, .633, 0), (.08, .638, 0), .01, .01, 0, "black", top),
        # Folded front sight, and the red dot sight: a base, a hood and its glass.
        limb((.13, .36, 0), (.13, .392, 0), .009, .006, .15, "black", top),
        limb((.133, .03, 0), (.133, .13, 0), .019, .009, .1, "black", top),
        *[limb((.138, .08, z), (.19, .08, z), (.024, .018), .0035, .14, "black", side) for z in (-.02, .02)],
        limb((.191, .06, 0), (.191, .1, 0), .0235, .004, .14, "black", top),
        limb((.14, .08, 0), (.189, .08, 0), .0175, .002, .2, "glass", front),
        limb((.161, .08, 0), (.168, .08, 0), .0035, .0035, .35, "red", front),
        # Ejection port on the right, cocking handle on the left, and pins through the lower receiver.
        limb((.085, .07, .0255), (.085, .145, .0255), .012, .002, .1, "steel", side),
        limb((.1, .175, -.02), (.1, .175, -.052), .008, .008, .15, "black", front),
        *[limb((.046, y - .006, z), (.046, y + .006, z), .006, .002, .1, "steel", (0, 0, z)) for z in (-.0215, .0215) for y in (-.03, .085)],
    ]
    if loaded:
        # Magazine in tan too, leaning forward, with a dark foot.
        parts += [
            limb((-.07, .137, 0), (.005, .129, 0), .0165, .034, -.05, "tan", front),
            limb((-.135, .15, 0), (-.065, .1365, 0), .0165, .034, .02, "tan", front),
            limb((-.147, .152, 0), (-.133, .1495, 0), .021, .038, .1, "black", front),
            *[limb((-.12, .147 + y, z), (-.02, .132 + y, z), .004, .002, .15, "tan", (0, 0, z)) for z in (-.017, .017) for y in (-.013, .013)],
        ]
    shift = np.array([.01, .01, 0])
    return [(boards, nails, way, at + shift) for boards, nails, way, at in parts], False, PROPS.parent / "items/scar", 256


def empty_scar():
    """The same SCAR without its magazine."""
    return scar(False)


def awp(loaded=True):
    """The AWP, a long bolt-action sniper rifle in a green stock with a big scope, shooting towards +Y with its top towards +X and its grip on the origin.
    Empty, its bolt is drawn back."""
    top, front, side = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    back = 0 if loaded else -.06
    parts = [
        # Green stock with a hole for the thumb: the butt, the bars over and under the hole, and the cheek rest.
        limb((.03, -.325, 0), (.034, -.15, 0), (.062, .054), .022, .04, "sniper green", side),
        limb((.068, -.16, 0), (.062, .03, 0), (.019, .022), .021, .04, "sniper green", side),
        limb((-.012, -.16, 0), (-.05, -.035, 0), (.014, .012), .017, -.04, "sniper green", side),
        limb((.099, -.27, 0), (.099, -.13, 0), .018, .012, .16, "sniper green", top),
        limb((.028, -.347, 0), (.028, -.322, 0), .064, .024, .1, "black", side),
        # Grip, and the long forestock that gets slimmer towards the front.
        limb((-.085, -.04, 0), (.055, .006, 0), (.025, .023), .024, 0, "sniper green", front),
        limb((.045, .02, 0), (.05, .43, 0), (.027, .022), .026, .02, "sniper green", top),
        limb((.018, .15, 0), (.026, .41, 0), (.022, .018), .012, -.08, "sniper green", top),
        # Black action, and the heavy barrel with its muzzle brake.
        limb((.085, -.02, 0), (.085, .225, 0), .022, .021, .04, "dark iron", top),
        limb((.086, .22, 0), (.086, .8, 0), (.0175, .013), .0145, .02, "dark iron", top),
        limb((.086, .795, 0), (.086, .87, 0), .022, .018, .1, "dark iron", top),
        *[limb((.086, y, z), (.086, y + .016, z), .01, .002, 0, "black", (0, 0, z)) for z in (-.0215, .0215) for y in (.81, .838)],
        limb((.086, .869, 0), (.086, .874, 0), .01, .01, 0, "black", top),
        # Trigger guard and trigger.
        limb((.02, .024, 0), (-.014, .032, 0), .007, .005, .06, "dark iron", front),
        limb((-.014, .028, 0), (-.014, .1, 0), .007, .005, .06, "dark iron", top),
        limb((-.014, .096, 0), (.02, .104, 0), .007, .005, .06, "dark iron", front),
        limb((.02, .068, 0), (-.005, .058, 0), .005, .006, .1, "steel", front),
        # Short magazine.
        limb((-.03, .122, 0), (.02, .118, 0), .0165, .036, .08, "black", front),
        # The bolt, and its handle sticking out on the right.
        limb((.09, -.04 + back, 0), (.09, -.018, 0), .013, .013, .12, "steel", top),
        limb((.088, .0 + back, .015), (.076, .0 + back, .058), .007, .007, .1, "steel", front),
        limb((.078, .0 + back, .052), (.07, .0 + back, .074), .0125, .0125, .15, "dark iron", front),
        limb((.09, .05, .0215), (.09, .14, .0215), .012, .002, .1 if loaded else 0, "steel" if loaded else "black", side),
        # Scope rings, and the scope: a wide eyepiece, the tube, its knobs, and a big front lens.
        *[limb((.1, y, 0), (.135, y, 0), .014, .012, .1, "dark iron", front) for y in (.02, .17)],
        limb((.154, -.03, 0), (.154, .235, 0), .0175, .0175, .04, "black", top),
        limb((.154, -.085, 0), (.154, -.02, 0), (.026, .02), .025, .1, "black", top),
        limb((.154, .225, 0), (.154, .28, 0), (.02, .032), .024, .1, "black", top),
        limb((.154, .278, 0), (.154, .34, 0), .032, .031, .1, "black", top),
        limb((.165, .095, 0), (.19, .095, 0), .012, .012, .15, "dark iron", front),
        limb((.154, .095, .012), (.154, .095, .038), .012, .012, .15, "dark iron", front),
        limb((.154, -.088, 0), (.154, -.083, 0), .02, .02, .1, "glass", top),
        limb((.154, .338, 0), (.154, .343, 0), .026, .025, .15, "glass", top),
        # Two-legged stand, folded forward along the barrel.
        limb((.03, .415, 0), (.064, .415, 0), .03, .012, .1, "dark iron", front),
        *[limb((.04, .42, z), (.046, .62, z), .006, .006, .1, "dark iron", top) for z in (-.026, .026)],
        *[limb((.046, .615, z), (.046, .64, z), .009, .009, .1, "black", top) for z in (-.026, .026)],
        # Bolts through the stock.
        *[limb((.045, y - .007, z), (.045, y + .007, z), .007, .002, .1, "steel", (0, 0, z)) for z in (-.0265, .0265) for y in (.07, .19)],
    ]
    shift = np.array([-.005, .01, 0])
    return [(boards, nails, way, at + shift) for boards, nails, way, at in parts], False, PROPS.parent / "items/awp", 256


def empty_awp():
    """The same AWP with its bolt drawn back after the last round."""
    return awp(False)


def desert_eagle(loaded=True):
    """The Desert Eagle, a huge steel pistol with black grips, shooting towards +Y with its top towards +X and its grip on the origin."""
    top, front, side = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    back = 0 if loaded else -.062
    parts = [
        # Wide steel grip with black plates on both sides, and the foot of the magazine.
        limb((-.1088, -.0508, 0), (.05, .0172, 0), (.0315, .0339), .0205, -.06, "steel", side),
        *[limb((-.0928, -.0438, z), (.03, .0072, z), (.0251, .0275), .0054, .1, "black", (0, 0, z)) for z in (-.0205, .0205)],
        *[limb((-.036, -.0208, z), (-.022, -.0148, z), .007, .002, .2, "steel", (0, 0, z)) for z in (-.026, .026)],
        limb((-.1237, -.0573, 0), (-.1068, -.0498, 0), .0237, .0359, .1, "black", front),
        # Deep frame, running on under the barrel.
        limb((.0528, -.0471, 0), (.0528, .2521, 0), .0226, .0181, -.0684, "steel", top),
        limb((.0745, -.077, 0), (.0508, -.0371, 0), .0147, .0103, -.0284, "steel", top),
        # Big squared trigger guard, and a black trigger.
        limb((.045, .0368, 0), (-.0065, .0457, 0), .0103, .0068, -.0168, "steel", front),
        limb((-.0085, .0408, 0), (-.0085, .1296, 0), .0103, .0068, .0116, "steel", top),
        limb((-.0085, .1242, 0), (.045, .1405, 0), .0103, .0068, -.0168, "steel", front),
        limb((.045, .0854, 0), (.0083, .0725, 0), .0068, .0074, .15, "black", front),
        # Very heavy barrel that stays put: flat sides, a narrower top, and a rail in it.
        limb((.0959, .12, 0), (.0959, .2997, 0), .0285, .0282, .0232, "steel", top),
        limb((.1279, .1, 0), (.1279, .2973, 0), .0176, .0093, .1316, "steel", top),
        *[limb((.1375, y, 0), (.1375, y + .0114, 0), .0121, .0017, 0, "black", top) for y in (.1479, .1733, .1987, .2242, .2496)],
        limb((.1019, .2973, 0), (.1019, .3037, 0), .0148, .0148, 0, "black", top),
        limb((.1363, .2752, 0), (.1512, .28, 0), .0048, .0098, .15, "black", front),
        # The slide: a great block at the back and an arm along either side of the barrel.
        limb((.0959, -.0654 + back, 0), (.0959, .055 + back, 0), .0309, .034, .0516, "steel", top),
        *[limb((.0776, .05 + back, z), (.0776, .2063 + back, z), .0151, .0046, .1, "steel", (0, 0, z)) for z in (-.0299, .0299)],
        *[limb((.0754, y + back, z), (.1172, y + .0044 + back, z), .0038, .0017, 0, "black", (0, 0, z)) for z in (-.0315, .0315) for y in (-.0525, -.0397, -.0268, -.014)],
        # Back sight, hammer and safety.
        *[limb((.1279, -.0421 + back, z), (.1466, -.0421 + back, z), .0098, .0058, .1, "black", side) for z in (-.0127, .0127)],
        limb((.0913, -.0665, 0), (.1172, -.089, 0), .0083, .0088, .15, "black", front),
        *[limb((.1027, -.0012 + back, z), (.1081, .0294 + back, z), .0068, .0034, .15, "black", (0, 0, z)) for z in (-.0326, .0326)],
    ]
    if loaded:
        parts.append(limb((.1096, .0552, 0), (.1096, .1208, 0), .0238, .0181, .1, "dark iron", top))
    else:
        parts.append(limb((.0842, -.01, 0), (.0842, .122, 0), .0234, .0137, 0, "black", top))
    shift = np.array([.03, .016, 0])
    return [(boards, nails, way, at + shift) for boards, nails, way, at in parts], False, PROPS.parent / "items/desert_eagle", 256


def empty_desert_eagle():
    """The same pistol with its slide locked back after the last round."""
    return desert_eagle(False)


def longbow():
    """The middle of the Longbow, whose grip is on the origin. It shoots towards +X. See bow_model.gd for the rest."""
    parts = [
        limb((.0, -.13, 0), (.0, .13, 0), .0225, .0165, -.1, None),
        limb((.0, -.062, 0), (.0, .045, 0), .0265, .0205, .02, "red"),
        limb((.0, -.072, 0), (.0, -.058, 0), .028, .022, .1, "rope"),
        limb((.0, .041, 0), (.0, .055, 0), .028, .022, .1, "rope"),
        *[limb((.0, y - .009, 0), (.0, y + .009, 0), .026, .02, .1, "rope") for y in (-.115, .115)],
    ]
    return parts, False, PROPS.parent / "items/longbow", 256


def longbow_limb():
    """One limb of the Longbow, from its middle at the origin up to its tip, where the string is tied."""
    spots = [(0, 0), (-.008, .2), (-.04, .4), (-.095, .56), (-.15, .68)]
    halves = [.0215, .0205, .018, .0145, .009]
    parts = []
    for (x, y), (u, v), a, b in zip(spots, spots[1:], halves, halves[1:]):
        parts.append(limb((x, y, 0), (u, v, 0), (a, b), (a + b) * .36, .05, None))
    parts += [limb((-.136, .645, 0), (-.153, .687, 0), .0135, .0125, .12, "enamel"),
        limb((-.005, .17, 0), (-.0085, .2, 0), .024, .018, .05, "red")]
    return parts, False, PROPS.parent / "items/longbow", 256


def whole_longbow():
    """All of it at rest, for its icon."""
    parts = longbow()[0]
    for s in (1, -1):
        flip = np.diag([1.0, s, s])
        parts += [(boards, nails, flip @ way, flip @ at + [0, s * .1, 0]) for boards, nails, way, at in longbow_limb()[0]]
        parts.append(limb((-.15, 0, 0), (-.15, s * .76, 0), .012, .012, .1, "rope"))
    turn = np.array([[0, 0, -1.0], [0, 1, 0], [1, 0, 0]])
    return parts + [(boards, nails, turn @ way, turn @ at + [.64, .05, 0]) for boards, nails, way, at in arrow_parts()]


def c4():
    """The C4 item: a wrapped brick pointing up +Y with its grip at the origin, 6 cm thick, its works on the side towards +X."""
    front = (1, 0, 0)
    parts = [limb((-.006, -.055, 0), (-.006, .165, 0), .062, .024, .1, "olive", front)]
    for y in (-.025, .125):
        parts.append(limb((-.006, y, 0), (-.006, y + .022, 0), .065, .027, 0, "black", front))
    parts += [
        limb((.018, .02, 0), (.018, .095, 0), .036, .012, .1, "black", front),
        limb((.024, .055, -.008), (.024, .083, -.008), .02, .008, .1, "steel", front),
        limb((.027, .03, .018), (.027, .042, .018), .006, .007, .2, "red", front),
        limb((.022, .09, .022), (.022, .135, .045), .005, .005, .1, "red", front),
        limb((.022, .09, .006), (.022, .14, -.02), .005, .005, .1, "rope", front),
        limb((.018, .09, -.028), (.018, .215, -.028), .004, .004, 0, "steel", front),
    ]
    return parts, False, PROPS.parent / "items/c4", 256


def c4_trigger():
    """The trigger left in the hand once the C4 is thrown, its button on top."""
    front = (1, 0, 0)
    return [
        limb((0, -.075, 0), (0, .075, 0), (.018, .022), .017, .05, "black", front),
        limb((0, .07, 0), (0, .088, 0), .026, .021, 0, "steel", front),
        limb((0, .085, .008), (0, .106, .008), .011, .011, .1, "red", front),
        limb((0, .085, -.018), (0, .19, -.018), .004, .004, .1, "steel", front),
    ], False, PROPS.parent / "items/c4_trigger", 256


def slingshot():
    """The Slingshot item, a forked branch pointing up +Y with its grip at the origin, shooting towards +X."""
    parts = [
        limb((0, -.09, 0), (0, .075, 0), (.016, .019), .017, -.03, None),
        limb((0, -.05, 0), (0, .045, 0), .021, .021, .05, "rope"),
    ]
    for s in (-1, 1):
        parts.append(limb((0, .06, 0), (0, .13, s * .066), (.018, .015), .015, .03, None, (1, 0, 0)))
        parts.append(limb((0, .12, s * .064), (0, .215, s * .08), (.015, .013), .014, .06, None, (1, 0, 0)))
        parts.append(limb((0, .185, s * .076), (0, .2, s * .078), .018, .019, 0, "red", (1, 0, 0)))
        parts.append(limb((0, .193, s * .077), (-.09, .15, s * .02), .007, .004, 0, "red", (0, 1, 0)))
    parts.append(limb((-.09, .15, -.026), (-.09, .15, .026), .017, .005, -.05, "rope", (-1, 0, 0)))  # The pouch.
    return parts, False, PROPS.parent / "items/slingshot", 256


def autocrossbow():
    """Autocrossbow: a steel crossbow on a low wooden stand, with cogs on its side.
    2 m square, 0.9 m tall, and it shoots towards -Z from 0.8 m up, low enough to hit a pig."""
    up, ahead = (0, 1, 0), (0, 0, -1)
    parts = []
    for s in (-1, 1):
        parts.append(limb((s * .56, .12, .62), (s * .16, .6, .4), .07, .06, .02, None, (0, 0, 1)))
        parts.append(limb((s * .56, .12, -.52), (s * .16, .6, -.3), .07, .06, .02, None, (0, 0, 1)))
        parts.append(limb((s * .075, .725, .88), (s * .075, .725, -.78), .035, .035, .08, None, up))  # The groove.
        parts.append(limb((s * .15, .605, .9), (s * .15, .605, -.76), .06, .016, -.05, "iron", (s, 0, 0)))
        # The bow bends back towards its tips.
        parts.append(limb((0, .62, -.74), (s * .5, .64, -.68), (.085, .075), .03, .05, "iron", ahead))
        parts.append(limb((s * .49, .64, -.683), (s * .93, .66, -.42), (.075, .04), .025, .1, "iron", ahead))
        parts.append(limb((s * .9, .67, -.42), (0, .74, .2), .012, .012, .1, "rope", up))
    parts.append(limb((0, .605, .92), (0, .605, -.78), .14, .085, 0, None, up))  # The stock.
    # Two meshing cogs on the right, and a crank on the left.
    side = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]])
    for y, z, r, teeth in ((.55, .42, .24, 10), (.55, -.08, .2, 8)):
        at = np.array([.3, y, z])
        for i in range(teeth):
            way = 2 * np.pi * i / teeth
            out = np.array([0, np.sin(way), np.cos(way)])
            parts.append(limb(at, at + out * r, (.01, r * np.tan(np.pi / teeth)), .03, 0, "iron", (1, 0, 0), stamp="cog%s" % teeth, keep=(0, 1, 4)))
            parts.append(limb(at + out * (r - .01), at + out * (r + .07), (.045, .025), .03, .15, "iron", (1, 0, 0), stamp="cogtooth"))
        parts.append(limb(at - [.2, 0, 0], at + [.07, 0, 0], .035, .035, -.1, "iron", up))
    parts.append(limb((-.12, .55, .42), (-.34, .55, .42), .03, .03, -.1, "iron", up))
    parts.append(limb((-.33, .52, .42), (-.33, .87, .56), .035, .02, 0, "iron", (-1, 0, 0)))
    parts.append(limb((-.33, .84, .55), (-.56, .84, .55), .035, .035, .1, None, up))
    return parts + octagon(.2), False


def puck_parts(at=HERE, tone=0.0):
    """A hockey puck, far bigger than a real one: 0.36 m wide and 0.12 m thick, lying flat with its middle at `at`."""
    angles = np.radians([-75, -45, -15, 15, 45, 75])
    parts = []
    for n, (a, b) in enumerate(zip(angles, angles[1:])):
        (x0, y0), (x1, y1) = [(.186 * np.cos(way), .186 * np.sin(way)) for way in (a, b)]
        sides = (0, 1, 3, 5) + ((2,) if n == 0 else (4,) if n == 4 else ())
        parts.append(([Board([(-x0, y0), (x0, y0), (x1, y1), (-x1, y1)], -.06, .06, tone, stone="black", keep=sides)], [], LAID, np.array(at, float)))
    return parts


def puck():
    """What the Hockey Launcher shoots, towards -Z with the front of its rim at the origin."""
    return puck_parts((0, 0, .18), .1), False, PROPS / "hockey_launcher", 256


def hockey_stick():
    """The Hockey Launcher's stick, which turns round the top of its tower, the origin here. It reaches to -X, and its blade hits towards -Z."""
    ahead = (0, 0, -1)
    parts = [limb((0, -.05, 0), (0, .05, 0), .13, .13, .05, "steel", ahead),
        limb((-.1, 0, 0), (-.25, 0, 0), .045, .045, -.05, "steel", ahead),
        limb((-.19, .07, 0), (-.44, -.63, 0), .035, .024, .1, None, ahead),
        limb((-.33, -.32, 0), (-.405, -.53, 0), .04, .029, .1, "red", ahead),
        limb((-.40, -.605, 0), (-.79, -.605, 0), .055, .02, .15, "black", ahead)]
    return parts, False, PROPS / "hockey_launcher", 256


def hockey_stick_item():
    """The Hockey Stick item, pointing up +Y with its grip at the origin: the launcher's stick, longer and with a taped butt end.
    Its blade hits towards +X and its toe points to -Z."""
    flat = (1, 0, 0)
    bend, toe = np.array([0, .93, 0]), np.array([.0, 1.1, -.3])
    parts = [limb((0, -.34, 0), (0, .95, 0), .024, .017, .1, None, flat),
        limb((0, -.36, 0), (0, -.3, 0), .032, .025, .1, "enamel", flat),
        limb((0, -.3, 0), (0, .05, 0), .027, .02, .15, "black", flat),
        limb((0, .42, 0), (0, .72, 0), .028, .021, .1, "red", flat),
        limb((0, .47, 0), (0, .5, 0), .03, .023, .1, "enamel", flat),
        limb((0, .64, 0), (0, .67, 0), .03, .023, .1, "enamel", flat),
        limb(bend + [0, -.03, .02], bend + (toe - bend) * .55, .042, .016, .1, None, flat),
        limb(bend + (toe - bend) * .35, toe + [.02, 0, 0], .046, .019, .15, "black", flat)]
    return parts, False, PROPS.parent / "items/hockey_stick", 256


def rink(high):
    """A tiny hockey rink, as big as octagon(): ice 0.23 m up with its lines, and boards `high` round it, but for the front (-Z), which is open."""
    parts, far = [], .97
    near = far - .1
    half, cut = far * np.tan(np.pi / 8), near * np.tan(np.pi / 8)
    for a, b in ((-near, -cut), (-cut, cut), (cut, near)):
        wide = [near - max(abs(z) - cut, 0) for z in (a, b)]
        parts.append(([Board([(-wide[0], a), (wide[0], a), (wide[1], b), (-wide[1], b)], .17, .23, .12, stone="ice", keep=(0,))], [], LAID, HERE))
    for z, thick, paint in ((-cut, .03, "hockey blue"), (0, .03, "red"), (cut, .03, "hockey blue")):
        parts.append(limb((-near, .203, z), (near, .203, z), thick, .03, .1, paint, (0, 1, 0)))
    for k in range(8):
        way = np.pi * k / 4
        turn = np.array([[np.cos(way), 0, np.sin(way)], [0, 1, 0], [-np.sin(way), 0, np.cos(way)]])
        top = .24 if k == 4 else high
        for low, up, out, tone, paint in ((0, .07, far, .1, "hockey yellow"), (.07, top - .045, far - .012, .1, "enamel"), (top - .045, top, far, .1, "red")):
            wide = out * np.tan(np.pi / 8)
            parts.append(([Board([(-wide, low), (wide, low), (wide, up), (-wide, up)], near, out, tone, stone=paint)], [], turn, HERE))
    return parts


def hockey_launcher():
    """Hockey Launcher: a tiny rink with a puck on it, and a little white tower beside it that turns a stick, see hockey_stick().
    2 m square and 1.15 m tall. The puck lies flat, 0.3 m up, and flies towards -Z."""
    ahead = (0, 0, -1)
    parts = rink(.36)
    x, z = .6, -.3  # The tower.
    parts.append(limb((x, .17, z), (x, .25, z), .16, .16, -.05, "steel", ahead))
    parts.append(limb((x, .25, z), (x, .85, z), .12, .12, .06, "enamel", ahead))
    for y, tall, paint in ((.36, .05, "hockey blue"), (.7, .07, "red")):
        parts.append(limb((x, y, z), (x, y + tall, z), .124, .124, .1, paint, ahead))
    parts.append(limb((x, .95, z), (x, .99, z), .08, .08, -.05, "steel", ahead))  # The warning light.
    parts.append(limb((x, .99, z), (x, 1.12, z), (.065, .045), .055, .3, "red", ahead))
    for n in range(4):  # Spare pucks.
        parts += puck_parts((-.58, .25 + .13 * n, .3), (.05, .2, .1)[n % 3])
    for a, b in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        parts.append(limb((-.58 + .155 * a, .17, .3 + .155 * b), (-.58 + .155 * a, .82, .3 + .155 * b), .018, .018, .05, "steel", ahead))
    return parts, False


def saw():
    """The track of the Log Saw: two beams 8 m long with a slot between them. Its origin is half a metre in from one end."""
    rng = np.random.default_rng(84)
    boards, nails = [], []
    for s in (-1, 1):
        for low, high in ((-7.5, -3.6), (-3.6, .5)):
            boards.append(Board([(s * .28 - .2, low), (s * .28 + .2, low), (s * .28 + .2, high), (s * .28 - .2, high)], .02, .11, rng.uniform(-.1, .05)))
        boards.append(Board([(s * .1 - .025, -7.5), (s * .1 + .025, -7.5), (s * .1 + .025, .5), (s * .1 - .025, .5)], .04, .135, .05, stone="iron"))
    for y in np.linspace(-7.38, .38, 7):
        boards.append(Board(level(-.5, .5, y, y, .11), 0, .06, -.12))
        nails += [(np.array([x, y, .11]), np.array([0, 0, 1])) for x in (-.36, .36)]
    return [(boards, nails, LAID, HERE)], False


def saw_blade():
    """The Log Saw's blade, facing along x with its middle on the origin."""
    side = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]])
    parts, spoke, rim = [], np.pi / 6, .8
    at = lambda way, r: (r * np.cos(way), r * np.sin(way))
    for i in range(12):
        turn = side @ np.array([[np.cos(i * spoke), -np.sin(i * spoke), 0], [np.sin(i * spoke), np.cos(i * spoke), 0], [0, 0, 1]])
        boards = [Board([at(0, .08), at(0, rim), at(spoke, rim), at(spoke, .08)], -.018, .018, .06, keep=(0, 1), stamp="blade", stone="iron")]
        for k in (0, .5):
            a, b = k * spoke, (k + .5) * spoke
            boards.append(Board([at(a, rim - .03), at(b - .02, .93), at(b, .92), at(b, rim - .03)], -.018, .018, .2, stamp="tooth%s" % k, stone="iron"))
        parts.append((boards, [], turn, HERE))
    return parts, False, PROPS / "saw"


def half_blades(frames=10):
    """Cuts the blade off at its axle, turned a little further in each of `frames` models: blade/0.obj and so on.
    It looks the same every twelfth of a turn, so showing them in a loop makes it spin."""
    source = PROPS / "saw/saw_blade.obj"
    rows = [line.split() for line in source.read_text().splitlines()]
    v, vt, vn = [np.array([row[1:] for row in rows if row[0] == kind], float) for kind in ("v", "vt", "vn")]
    folder = PROPS / "saw/blade"
    folder.mkdir(exist_ok=True)
    for frame in range(frames):
        way = np.pi / 6 * frame / frames
        turn = np.array([[1, 0, 0], [0, np.cos(way), -np.sin(way)], [0, np.sin(way), np.cos(way)]])
        points, uvs, normals, polygons = [], [], [], []
        for row in rows:
            if row[0] != "f":
                continue
            corners = [[int(i) - 1 for i in corner.split("/")] for corner in row[1:]]
            corners = [(turn @ v[a], vt[b]) for a, b, _ in corners]
            kept = []
            for (a, s), (b, t) in zip(corners, corners[1:] + corners[:1]):
                if a[1] >= 0:
                    kept.append((a, s))
                if (a[1] >= 0) != (b[1] >= 0):
                    share = a[1] / (a[1] - b[1])
                    kept.append((a + (b - a) * share, s + (t - s) * share))
            if len(kept) < 3:
                continue
            normals.append("vn %.4f %.4f %.4f" % tuple(turn @ vn[int(row[1].split("/")[2]) - 1]))
            first = len(points) + 1
            points += ["v %.4f %.4f %.4f" % tuple(a) for a, _ in kept]
            uvs += ["vt %.6f %.6f" % tuple(s) for _, s in kept]
            polygons.append("f " + " ".join(f"{first + k}/{first + k}/{len(normals)}" for k in range(len(kept))))
        (folder / f"{frame}.obj").write_text("\n".join(points + uvs + normals + polygons) + "\n", newline="\n")
    source.unlink()


def angel():
    """Angel Statue: hands folded and wings half spread, on a plinth. 2 m tall."""
    rng = np.random.default_rng(85)
    block = lambda x, z, y0, y1, tone=0.0, top=None, **more: Board([(-x, y0), (x, y0), (top or x, y1), (-(top or x), y1)], -z, z, tone, stone="block", **more)
    parts = [([board], [], STANDING, HERE) for board in (block(.46, .46, 0, .16, -.06), block(.39, .39, .16, .26))]
    parts.append(([block(.31, .27, 0, .92, 0, .17, taper=.15)], [], STANDING, np.array([0, .26, 0])))
    for x, tall, tone in ((-.17, .72, -.1), (0, .82, .06), (.17, .7, -.06)):  # Folds of the robe.
        parts.append(limb((x * 1.2, .26, .27), (x * .6, .26 + tall, .165), (.055, .025), .025, tone))
    parts.append(([block(.165, .12, 1.14, 1.52, .04, .2)], [], STANDING, HERE))
    parts.append(([block(.06, .06, 1.5, 1.62)], [], STANDING, HERE))
    nod = np.radians(16)
    bowed = np.array([[1, 0, 0], [0, np.cos(nod), -np.sin(nod)], [0, np.sin(nod), np.cos(nod)]])
    head = [block(.085, .09, 0, .2, .12, .095), Board([(-.115, .02), (.115, .02), (.1, .235), (-.1, .235)], -.12, .03, -.05, stone="block"),
        Board([(-.1, .16), (.1, .16), (.09, .235), (-.09, .235)], .0, .105, -.05, stone="block")]
    parts.append((head, [], bowed, np.array([0, 1.57, 0])))
    for s in (-1, 1):
        parts.append(limb((s * .215, 1.5, 0), (s * .25, 1.2, .08), (.065, .055), .06))
        parts.append(limb((s * .25, 1.2, .07), (s * .03, 1.36, .23), (.06, .035), .05, .06))
        parts.append(limb((s * .02, 1.33, .23), (s * .012, 1.47, .235), (.03, .015), .02, .12, ahead=(1, 0, 0)))
        parts.append(limb((s * .06, 1.36, -.16), (s * .33, 1.9, -.2), (.06, .045), .045, .1))  # The top edge of a wing.
        for i, (a, b) in enumerate((((.1, 1.45), (.15, .62)), ((.16, 1.58), (.25, .7)), ((.22, 1.7), (.335, .86)), ((.28, 1.8), (.4, 1.06)), ((.32, 1.88), (.44, 1.32)))):
            depth = -.17 - .018 * i
            parts.append(limb((s * a[0], a[1], depth), (s * b[0], b[1], depth - .06), (.075, .045), .016, (.06, -.08)[i % 2]))
    return parts,


def bomb():
    """The Bomb item: a small barrel with a skull on it, standing on its origin, and a fuse on top."""
    parts, n, big = [], 10, 1.4
    skull_tone = [np.array(rgb(CREAM[i])) for i in (4, 6)]

    def skull(image, at):
        x, y = (np.floor(at[..., 0] * 64) / 64 + 1 / 128) / big, (np.floor(at[..., 1] * 64) / 64 + 1 / 128) / big - .25
        on = ((x / .115) ** 2 + ((y - .025) / .095) ** 2 < 1) | ((abs(x) < .062) & (y < 0) & (y > -.105))
        on &= ((abs(x) - .048) ** 2 + (y - .015) ** 2 > .028 ** 2) & ~((abs(x) < .012) & (y < -.025) & (y > -.05))
        on &= ~((y < -.07) & (np.mod(np.floor(x * big * 64), 4) == 1))
        on &= at[..., 2] > 0
        image[on] = np.where((x + y < -.03)[..., None], *skull_tone)[on]

    wide, thin, tall, bulge = .21 * big, .165 * big, .24 * big, .045 / .24
    half = lambda r: r * np.tan(np.pi / n)
    flip = np.diag([1., -1., -1.])
    for i in range(n):
        way = 2 * np.pi * i / n
        turn = np.array([[np.cos(way), 0, np.sin(way)], [0, 1, 0], [-np.sin(way), 0, np.cos(way)]])
        for up in (STANDING, flip):
            # Turning a stave upside down also turns it to the back.
            stave = Board([(-half(wide), 0), (half(wide), 0), (half(thin), tall), (-half(thin), tall)], .1, wide, -.16 + .05 * (i % 3), bulge, keep=(0,), decal=skull)
            low, high = .15 * big, .185 * big
            r = [wide + .009 - bulge * y for y in (low, high)]
            band = Board([(-half(r[0]), low), (half(r[0]), low), (half(r[1]), high), (-half(r[1]), high)], .1, wide + .009, 0, bulge, keep=(0, 2, 4), stone="iron")
            parts.append(([stave, band], [], turn @ up, np.array([0, tall, 0])))
    rim = [(.169 * big * np.cos(np.pi * (2 * i + 1) / n), .169 * big * np.sin(np.pi * (2 * i + 1) / n)) for i in range(n)]
    for way in (LAID, LAID.T):
        for i in range(0, n, 2):
            lid = Board([(0, 0), rim[i], rim[(i + 1) % n], rim[(i + 2) % n]], 0, tall - .012, -.1, keep=(0,))
            parts.append(([lid], [], way, np.array([0, tall, 0])))
    for a, b in (((0, .46, 0), (.01, .54, 0)), ((.01, .535, 0), (.05, .59, .01)), ((.048, .585, .01), (.1, .6, .02))):
        parts.append(limb(np.array(a) * big, np.array(b) * big, .017, .017, 0, "rope"))
    return parts, False, PROPS.parent / "items/bomb"


def wrecking_ball():
    """What the Wrecking Ball hangs from: a floating block of stone with a glowing rune on every side, and an iron eye under it."""
    glyph = np.array([[c == "1" for c in row] for row in RUNES[8].split()])
    glyph = np.pad(glyph, 1)
    edge = np.any([np.roll(glyph, step, axis) for axis in (0, 1) for step in (-1, 1)], 0) & ~glyph
    tall, broad = glyph.shape
    cell = .075

    def carved(image, at):
        side = np.where(abs(at[..., 0]) > .40, at[..., 2], at[..., 0])
        i, j = np.floor(side / cell + broad / 2).astype(int), np.floor((1 - at[..., 1]) / cell + tall / 2).astype(int)
        on = (abs(at[..., 1] - 1) < .41) & (i >= 0) & (i < broad) & (j >= 0) & (j < tall)
        i, j = np.clip(i, 0, broad - 1), np.clip(j, 0, tall - 1)
        image[on & edge[j, i]] = rgb(STONE[1])
        image[on & glyph[j, i]] = rgb(RUNE_GLOW[1])

    parts = [([Board([(-.42, -.42), (.42, -.42), (.42, .42), (-.42, .42)], .58, 1.42, 0, stone="block", decal=carved)], [], LAID, HERE)]
    for y in (.56, 1.38):  # Iron round its top and bottom.
        parts.append(limb((0, y, 0), (0, y + .06, 0), .45, .45, 0, "iron"))
    turn = lambda k: np.array([0, .46 - .1 * np.cos(np.pi * k / 4), .1 * np.sin(np.pi * k / 4)])
    parts += [limb(turn(k), turn(k + 1), .03, .03, .05, "iron", (1, 0, 0), stamp="eye") for k in range(8)]
    return parts, False


def wrecking_ball_swing():
    """The ball and its chain, hanging from the origin. Keep it in step with core/content/wrecking_ball.gd."""
    middle = -5.0
    high = np.radians([-90, -66, -42, -20, 20, 42, 66, 90])
    ball = [(middle + np.sin(a) * .97, 0, 0, max(np.cos(a) * .95, .12)) for a in high]
    parts = [([Loft(ball, .1, "dark iron")], [], LAID, HERE)]
    parts.append(([Loft([(middle + z, 0, 0, r) for z, r in ((-.17, .9), (-.13, .96), (.13, .96), (.17, .9))], -.12, "dark iron")], [], LAID, HERE))
    for k in range(8):  # Studs round the belt.
        way = np.array([np.sin(np.pi * k / 4), 0, np.cos(np.pi * k / 4)])
        parts.append(limb(way * .93 + [0, middle, 0], way * 1.0 + [0, middle, 0], .06, .06, .1, "iron", (0, 1, 0), stamp="stud"))
    parts.append(([Loft([(middle + .9, 0, 0, .2), (middle + 1.02, 0, 0, .16)], -.05, "dark iron")], [], LAID, HERE))
    outline = [(-.1, -.13), (-.1, .13), (0, .23), (.1, .13), (.1, -.13), (0, -.23)]
    for i in range(11):
        y = -.13 - .375 * i
        for (a, b), (c, d) in zip(outline, outline[1:] + outline[:1]):
            ends = [np.array([p, y + q, 0] if i % 2 == 0 else [0, y + q, p]) for p, q in ((a, b), (c, d))]
            parts.append(limb(*ends, .035, .035, .05 * (i % 2), "iron", (0, 0, 1) if i % 2 == 0 else (1, 0, 0), stamp=f"link {i % 2}"))
    return parts, False, PROPS / "wrecking_ball"


def grenade():
    """The Frag Grenade item: an iron egg cut into squares, with its middle on the origin, and a short fuse on top."""
    def grooves(image, at):
        turn = np.degrees(np.arctan2(at[..., 2], at[..., 0])) % 45
        across = np.min([abs(at[..., 1] - y) for y in (-.045, -.003, .039)], 0) < .007
        image[(abs(turn - 22.5) < 5) | across] = rgb(PLAIN["olive"][1])

    rings, bands = [], [(-.085, .046, .062), (-.045, .068, .076), (-.003, .078, .074), (.039, .07, .056)]
    for y, low, high in bands:
        rings += [(y, 0, 0, low - .007), (y + .006, 0, 0, low), (y + .034, 0, 0, high), (y + .04, 0, 0, high - .009)]
    parts = [([Loft(rings, 0, "olive", grooves)], [], LAID, HERE)]
    parts.append(limb((0, .07, 0), (0, .1, 0), .032, .032, -.1, "iron"))
    parts.append(limb((0, .1, 0), (0, .115, 0), .02, .02, .05, "iron"))
    parts.append(limb((0, .11, 0), (.012, .15, 0), .008, .008, .1, "rope"))
    parts.append(limb((.011, .147, 0), (.036, .175, 0), .008, .008, .1, "rope"))
    return parts, False, PROPS.parent / "items/grenade", 256


class Loft(Board):
    """A closed eight-sided tube along z, for rounder things. `rings` are (z, x, y, radius), back to front."""
    CORNERS = [(.42, -1), (1, -.42), (1, .42), (.42, 1), (-.42, 1), (-1, .42), (-1, -.42), (-.42, -1)]

    def __init__(self, rings, tone=0.0, stone="pig", decal=None, wide=1.0):
        self.tone, self.stamp, self.spin, self.stone, self.decal, self.swatch = tone, "", 1, stone, decal, None
        self.upright, self.grain = True, np.array([0, .3, 1.0])
        r = [np.array([[x + a * size * wide, y + b * size, z] for a, b in self.CORNERS]) for z, x, y, size in rings]
        self.faces = [(np.array([a[i], a[(i + 1) % 8], b[(i + 1) % 8], b[i]]), False) for a, b in zip(r, r[1:]) for i in range(8)]
        for ring, way in ((r[-1], 1), (r[0], -1)):
            self.faces += [(ring[quad][::way], False) for quad in ([0, 1, 2, 3], [7, 0, 3, 4], [4, 5, 6, 7])]

    def contains(self, p):
        return np.zeros(p.shape[:-1], bool)


def pig_body():
    """The Pig without its head and legs, standing over its origin and facing -z."""
    rng = np.random.default_rng(91)
    mud = [np.array(rgb(PLAIN["mud"][i])) for i in (3, 5)]
    spots = [(rng.uniform(-.3, .3), rng.uniform(.25, .55), rng.uniform(-.2, .4), rng.uniform(.03, .07)) for _ in range(9)]

    def dirty(image, at):
        """Mud up to the belly, and splashes above it."""
        a = np.floor(at * 48) / 48
        on = a[..., 1] < .29 + .035 * np.sin(a[..., 2] * 23) + .025 * np.sin(a[..., 2] * 51 + a[..., 0] * 9)
        for x, y, z, r in spots:
            on |= (a[..., 0] - x) ** 2 + (a[..., 1] - y) ** 2 + (a[..., 2] - z) ** 2 < r ** 2
        image[on] = np.where((np.sin(a[..., 2] * 40 + a[..., 1] * 33) > .4)[..., None], mud[1], mud[0])[on]

    parts = [([Loft([(-.42, 0, .46, .13), (-.33, 0, .43, .235), (-.05, 0, .42, .27), (.2, 0, .43, .25), (.3, 0, .45, .18)], .06, decal=dirty)], [], np.diag([-1., 1., -1.]), HERE)]
    curl = [(0, .5, .41), (.03, .55, .46), (.0, .6, .48), (-.035, .565, .5), (-.01, .52, .52)]
    for a, b in zip(curl, curl[1:]):
        parts.append(limb(a, b, .015, .015, -.04, "pig"))
    return parts, False, PROPS.parent / "items/pig", 512


def pig_head(eyes="open"):
    """The Pig's head, where it sits on pig_body. `eyes` are open, shut or dead."""

    def nostrils(image, at):
        a = np.floor(at * 64) / 64 + 1 / 128
        image[(abs(abs(a[..., 0]) - .035) < .017) & (abs(a[..., 1] - .47) < .03) & (at[..., 2] < -.565)] = rgb(PLAIN["pig"][1])

    def face(image, at):
        """Black dots for eyes, lines when shut, and Xs when dead."""
        for s in (-1, 1):
            out = np.array([s * .57, .57, -.6])
            across = np.cross([0, 1, 0], out) / np.hypot(out[0], out[2])
            p, q = (at - [s * .12, .6, -.45]) @ across, (at - [s * .12, .6, -.45]) @ np.cross(out, across)
            on = {"open": p ** 2 + q ** 2 < .031 ** 2, "shut": (abs(q) < .009) & (abs(p) < .036), "dead": (abs(abs(p) - abs(q)) < .012) & (abs(p) < .032)}[eyes]
            image[on & (np.linalg.norm(at - [s * .12, .6, -.45], axis=-1) < .06)] = rgb("120b0b")

    # Rings go back to front along +z, so everything is built facing +z and turned round.
    round_ = np.diag([-1., 1., -1.])
    parts = [([Loft([(.17, 0, .52, .15), (.26, 0, .53, .185), (.41, 0, .53, .175), (.49, 0, .5, .115)], .12, decal=face)], [], round_, HERE),
        ([Loft([(.47, 0, .47, .085), (.575, 0, .47, .08)], -.1, decal=nostrils)], [], round_, HERE)]
    for s in (-1, 1):
        parts.append(limb((s * .1, .67, -.31), (s * .15, .78, -.36), (.065, .05), .014, -.04, "pig"))
        parts.append(limb((s * .15, .775, -.355), (s * .185, .72, -.43), (.05, .012), .014, -.1, "pig", (0, .5, -1)))
    return parts, False, PROPS.parent / "items/pig", 512


def pig_leg():
    """One of the Pig's legs, hanging from its origin."""
    return [limb((0, -.21, 0), (0, .06, 0), (.05, .07), .058, -.02, "pig"), limb((0, -.24, 0), (0, -.17, 0), .056, .063, -.2, "mud")], False, PROPS.parent / "items/pig", 256


def pig():
    """The Pig's mud pad: a churned-up wallow within 2 m."""
    blobs = [([(0, -.08, .05, .84), (.065, -.08, .05, .77)], .0), ([(0, .42, -.42, .55), (.052, .42, -.42, .49)], -.08), ([(0, -.5, .5, .46), (.05, -.5, .5, .4)], .05),
        ([(.02, -.05, .02, .5), (.076, -.05, .02, .47)], -.22), ([(.02, .5, .45, .24), (.09, .5, .45, .17)], .08), ([(.02, -.6, -.35, .2), (.095, -.6, -.35, .13)], -.04)]
    return [([Loft(rings, tone, "mud")], [], LAID, HERE) for rings, tone in blobs], False


TURNED = np.diag([-1., 1., -1.])


def rat_body():
    """A rat without its head and legs, standing over its origin and facing -z."""
    def belly(image, at):
        a = np.floor(at * 64) / 64
        low = a[..., 1] < .075 + .012 * np.sin(a[..., 2] * 60)
        image[low] = rgb(PLAIN["rat"][6])
        image[(abs(a[..., 0]) < .03) & (a[..., 1] > .2)] = rgb(PLAIN["rat"][1])  # A dark stripe down its back.

    parts = [([Loft([(-.235, 0, .1, .035), (-.19, 0, .118, .082), (-.09, 0, .13, .108), (.03, 0, .13, .1), (.13, 0, .135, .078), (.18, 0, .14, .06)], -.06, "rat", belly)], [], TURNED, HERE)]
    tail = [((0, .1, .22), .02), ((.01, .05, .32), .017), ((.05, .03, .42), .013), ((.04, .045, .51), .009), ((-.01, .085, .57), .005)]
    for (a, thick), (b, thin) in zip(tail, tail[1:]):
        long = float(np.linalg.norm(np.subtract(b, a)))
        parts.append(sweep(a, b, [(0, 0, 0, thick), (long + .006, 0, 0, thin)], -.05, "rat skin"))
    return parts, False, PROPS.parent / "items/rat", 256


def rat_eye(s):
    """Which way the eye on one side of a rat's head looks, what is across it, and its middle."""
    out = np.array([s, .35, -.3]) / np.linalg.norm([s, .35, -.3])
    return out, np.cross([0, 1, 0], out) / np.hypot(out[0], out[2]), np.array([s * .05, .174, -.243])


def rat_eyes():
    """Round beads on rat_head, which only show while it is awake."""
    def look(image, at):
        out, across, middle = rat_eye(np.sign(at[..., 0].mean()))
        p, q = (at - middle) @ across * -np.sign(out[0]), (at - middle) @ np.cross(out, across)  # Ahead, and up.
        image[:] = rgb("a81f16")
        image[np.hypot(p, q) < .0135] = rgb("d8321f")
        image[(abs(p - .006) < .0045) & (abs(q - .006) < .0045)] = rgb("ffe3c4")

    beads = [(out, middle) for out, _, middle in map(rat_eye, (-1, 1))]
    return [sweep(middle, middle + out * .024, [(0, 0, 0, .024), (.016, 0, 0, .023), (.024, 0, 0, .017)], 0, "rat", decal=look) for out, middle in beads], False, PROPS.parent / "items/rat", 128


def rat_head(eyes="open"):
    """A rat's head, where it sits on rat_body. `eyes` are open, shut or dead."""
    def face(image, at):
        """Like the Pig's: lines when shut, and Xs when dead. Open, its eyes are rat_eyes()."""
        for s in (-1, 1):
            out, across, middle = rat_eye(s)
            p, q = (at - middle) @ across, (at - middle) @ np.cross(out, across)
            on = {"open": p > 9, "shut": (abs(q) < .005) & (abs(p) < .021), "dead": (abs(abs(p) - abs(q)) < .0062) & (abs(p) < .019)}[eyes]
            image[on & (at[..., 0] * s > .01) & (np.linalg.norm(at - middle, axis=-1) < .045)] = rgb("120b0b")

    parts = [([Loft([(.14, 0, .145, .055), (.19, 0, .155, .07), (.25, 0, .15, .06), (.31, 0, .133, .037), (.35, 0, .125, .02)], .02, "rat", face)], [], TURNED, HERE),
        ([Loft([(.345, 0, .13, .015), (.368, 0, .13, .011)], .1, "rat skin")], [], TURNED, HERE)]
    for s in (-1, 1):
        parts.append(limb((s * .04, .2, -.19), (s * .075, .262, -.18), (.026, .034), .006, -.05, "rat skin"))
        parts.append(limb((s * .073, .258, -.18), (s * .087, .283, -.177), (.034, .016), .006, -.05, "rat skin"))
        parts.append(limb((s * .007, .112, -.34), (s * .007, .084, -.338), .006, .004, .2, "enamel", (0, 0, -1)))
        for lift in (-.012, .012):  # Whiskers.
            parts.append(limb((s * .02, .13, -.335), (s * .1, .13 + lift * 2, -.315), .0022, .0022, .2, "enamel"))
    return parts, False, PROPS.parent / "items/rat", 256


def rat_leg():
    """One of a rat's legs, hanging from its origin."""
    return [limb((0, -.07, 0), (0, .025, 0), (.014, .03), .026, -.12, "rat"), limb((0, -.074, .014), (0, -.074, -.045), (.015, .021), .008, 0, "rat skin", (0, 1, 0))], False, PROPS.parent / "items/rat", 128


def fitted(parts, scale, turn, offset):
    """Finished parts made smaller, turned and moved, to put one model in another. Their paint goes along."""
    def along(decal):
        return lambda image, at: decal(image, (at - offset) @ turn / scale)

    result = []
    for boards, nails, was, at in parts:
        for board in boards:
            board.faces = [(corners * scale, sawn) for corners, sawn in board.faces]
            board.decal = board.decal and along(board.decal)
        result.append((boards, nails, turn @ was, turn @ (np.array(at) * scale) + offset))
    return result


def rat_grenade():
    """The Rat Grenade item: a fat firecracker held at the origin, with a rat duct-taped to its front, looking up."""
    parts = [([Loft([(-.06, 0, 0, .042), (-.05, 0, 0, .05), (.26, 0, 0, .05), (.27, 0, 0, .042)], 0, "firecracker")], [], LAID, HERE),
        ([Loft([(.268, 0, 0, .03), (.276, 0, 0, .026)], .1, "enamel")], [], LAID, HERE),
        limb((0, .27, 0), (-.012, .32, -.012), .008, .008, .1, "rope"), limb((-.012, .316, -.012), (-.045, .355, -.03), .008, .008, .1, "rope")]
    rat = rat_body()[0] + rat_head()[0] + rat_eyes()[0]
    for x, z in ((-.072, -.11), (.072, -.11), (-.08, .12), (.08, .12)):
        rat += [(boards, nails, turn, np.array(at) + [x, .082, z]) for boards, nails, turn, at in rat_leg()[0]]
    parts += fitted(rat, .62, np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]]), np.array([0, .16, .03]))
    for y, size, wide, tilt in ((.085, .13, .68, .005), (.215, .121, .66, -.005)):
        band = Loft([(y - .02, 0, -.064 - tilt, size), (y + .02, 0, -.064 + tilt, size)], 0, "duct tape", wide=wide)
        band.faces = band.faces[:8]  # Only the outside.
        parts.append(([band], [], LAID, HERE))
    return parts, False, PROPS.parent / "items/rat_grenade", 256


SCRAWL = ["XXX...X..XXXXX..XXX", "X..X.X.X...X...X...", "X..X.X.X...X...X...", "XXX.XXXXX..X....XX.", "X.X.X...X..X......X", "X..XX...X..X......X", "X..XX...X..X...XXX."]


def rat_box():
    """Rat Box: a filthy cardboard box lying on its side, so that its open top faces -z."""
    wide, high, front, back = .36, .5, -.2, .35
    ramp = np.array([rgb(c) for c in PLAIN["cardboard"]])
    mud = np.array([rgb(c) for c in PLAIN["mud"]])

    def grubby(image, at):
        """Painted by where it is, so that it runs on from one piece to the next."""
        a = np.floor(at * 128) / 128
        x, y, z = np.moveaxis(a, -1, 0)
        spans = np.ptp(at.reshape(-1, 3), 0)
        side, flat = spans[0] < spans[2], spans[1] < .2
        along, up = (-z * np.sign(x.mean()) if side else -x), (z if flat else y)  # Left to right as seen from outside.
        if flat:
            along = -x
        tone = .57 + .03 * np.sin(along * 9 + up * 5) + .03 * np.sin(along * 21 - up * 15)
        image[:] = ramp[np.clip(tone * 8, 0, 7).astype(int)]
        ridge = np.mod(np.floor(along * 128), 6) == 0  # A hint of the corrugation inside.
        image[ridge] = (image[ridge] * .95).astype(np.uint8)
        outside = (abs(at[..., 0]) > wide + .008) & (z > front) & side & ~flat
        u, v = np.floor((along - (-.075 * np.sign(x.mean()) - .225)) / .0235).astype(int), np.floor((.472 - y) / .0235).astype(int)
        for row, line in enumerate(SCRAWL):
            for column, dot in enumerate(line):
                if dot == "X":
                    image[outside & (u == column) & (v == row)] = rgb("1b1410")
        # Packing tape: one strip over the seam, across the top and down the back, and one round the sides and the back.
        on_back, on_side, on_top = at[..., 2] > back + .008, outside, flat & (at[..., 1] > high + .008)
        ragged = .008 * np.sin(x * 260) + .006 * np.sin(x * 610)
        seam = (on_back | on_top) & (z > front - .11 + ragged)
        for taped, p in ((seam, x), ((on_back | on_side) & (z > front + .03), y - .25)):
            taped = taped & (abs(p) < .032)
            image[taped] = (image[taped] * .15 + np.array(rgb("8095a5")) * .85).astype(np.uint8)
            image[taped & (abs(p) > .025)] = rgb("62778a")  # Its edges,
            image[taped & (abs(p - .01) < .004) & (np.sin(along * 31 + up * 31) > -.3)] = rgb("a3b7c5")  # and its shine.
        if not flat:  # Grime creeps up from the ground, thinning out fast.
            line = .03 + .014 * np.sin(along * 15) + .008 * np.sin(along * 41)
            smudge = np.sin(along * 37 + y * 60) + np.sin(along * 83 - y * 47)
            damp = (y < line + .05) | (y < line + .11) & (smudge > .9)
            image[damp] = (image[damp] * .8).astype(np.uint8)
            image[(y < line) | (y < line + .035) & (smudge > .7)] = mud[4]

    parts = []
    def wall(outline, turn, offset):
        parts.append(([Board(outline, -.01, .01, stone="cardboard", decal=grubby)], [], turn, np.array(offset, float)))

    quarter = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]])
    middle, deep = (front + back) / 2, (back - front) / 2
    whole = lambda half, low, tall: [(-half, low), (half, low), (half, tall), (-half, tall)]
    wall(whole(wide, 0, high), STANDING, (0, 0, back))
    wall(whole(deep, 0, high), quarter, (wide, 0, middle))
    wall(whole(deep, 0, high), quarter.T, (-wide, 0, middle))
    wall(whole(wide + .01, -deep, deep), LAID, (0, high, middle))
    wall(whole(wide, -deep, deep), LAID, (0, .011, middle))
    flap = lambda a, b, ends, ahead: parts.append(limb(a, b, ends, .009, 0, "cardboard", ahead, decal=grubby))
    flap((0, .011, front), (.01, .012, front - .22), (wide, wide - .03), (0, 1, 0))  # On the ground.
    flap((0, high, front), (0, high + .07, front - .2), (wide, wide - .04), (0, 1, 0))
    flap((wide, high / 2 + .01, front), (wide + .15, high / 2 + .01, front - .15), (high / 2 - .01, high / 2 - .04), (1, 0, 1))
    flap((-wide, high / 2 - .04, front), (-wide - .19, high / 2 - .07, front - .06), (high / 2 - .05, high / 2 - .12), (-1, 0, 1))  # Half torn off.
    for x, z, r, tone in ((-.14, .17, .16, -.2), (.15, .18, .15, -.1)):  # Their nest, at the back.
        parts.append(([Loft([(.01, x, -z, r), (.06, x, -z, r * .85), (.1, x, -z, r * .45)], tone, "hay")], [], LAID, HERE))
    return parts, False


def box_of_bones():
    """Box of Bones: a low open crate of old slats. The bones in it are made by tools/build_bone_heap.gd."""
    wide, deep, high, thick = .37, .29, .42, .018
    parts = []
    quarter = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]])
    for turn, half, out in ((STANDING, wide, deep), (quarter @ quarter, wide, deep), (quarter, deep - thick, wide), (quarter.T, deep - thick, wide)):
        slats = [Board([(-half, low), (half, low), (half, low + .118), (-half, low + .118)], -thick, 0, tone) for low, tone in ((.02, -.12), (.155, .04), (.29, -.03))]
        parts.append((slats, [(np.array([s * (half - .035), low + .06, 0]), np.array([0, 0, 1])) for s in (-1, 1) for low in (.02, .155, .29)] if half == wide else [], turn, turn @ [0, 0, out]))
    for x in (-1, 1):  # Posts in the corners, a little higher than the slats.
        for z in (-1, 1):
            a, b = x * (wide - thick), x * (wide - thick - .05)
            parts.append(([Board([(min(a, b), 0), (max(a, b), 0), (max(a, b), high), (min(a, b), high)], -.025, .025, .08)], [], STANDING, np.array([0, 0, z * (deep - thick - .025)])))
    parts.append(([Board([(-wide + thick, -deep + thick), (wide - thick, -deep + thick), (wide - thick, deep - thick), (-wide + thick, deep - thick)], -.01, .01, -.3)], [], LAID, np.array([0, .03, 0])))
    return parts, False


GRAVES = [(-1.5, 1.5, "round", (-.07, .05)), (.5, 1.5, "cross", (.05, -.09)), (1.5, -.5, "pointed", (-.1, .07)), (-.5, -1.5, "broken", (.04, .1))]  # x, z, kind, lean
RIP = ["XX..X.XX.", "X.X.X.X.X", "XX..X.XX.", "X.X.X.X..", "X.X.X.X.."]


def haunted_graveyard(graves=GRAVES, plots=3, turf="grave grass", earth="grave mud", seed=666):
    """Haunted Graveyard: a tile of dark mud and grass that hides the floor below it, with four old tombstones.
    The first `plots` of the graves have bare earth in front."""
    rng = np.random.default_rng(seed)
    ramp = lambda name: np.array([rgb(c) for c in PLAIN[name]])
    mud, grass, stone = ramp(earth), ramp(turf), ramp("grave stone")
    table = rng.random((64, 64))

    def noise(x, y, size):
        """Smooth, from 0 to 1, with lumps of `size` metres."""
        x, y = x / size + 100, y / size + 100
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        a, b = x - i, y - j
        a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
        at = lambda p, q: table[(i + p) % 64, (j + q) % 64]
        return (at(0, 0) * (1 - a) + at(1, 0) * a) * (1 - b) + (at(0, 1) * (1 - a) + at(1, 1) * a) * b

    def grassy(x, z):
        bare = 9.
        for gx, gz, kind, _ in graves[:plots]:
            bare = np.minimum(bare, np.hypot((x - gx) / .42, (z - gz + .95) / .75))
        return noise(x, z, .9) * .6 + noise(x + 7, z, .3) * .3 + noise(x, z + 5, .1) * .1 - .6 * np.clip(1.25 - bare, 0, 1)

    column_shift = lambda x: np.floor(x / .047).astype(int) * 3

    def soil(image, at):
        a = np.floor(at * DENSITY / 2) / DENSITY * 2
        x, y, z = np.moveaxis(a, -1, 0)
        wet = noise(x + 3, z + 9, .5) * .55 + noise(x, z + y, .12) * .3 + noise(x + 1, z + y * 2, .04) * .15
        image[:] = mud[np.clip((wet - .2) * 6.5, 0, 4).astype(int)]
        on = (grassy(x, z) > .5) & (y > .05)
        tone = 3 + (noise(x + 2, z + 4, .45) > .62) - (grassy(x, z) < .53)  # Broad, flat shades, darker round the edge.
        column, row = np.floor(x / .047).astype(int), np.floor((z + .04 * np.mod(column_shift(x), 5)) / .19).astype(int)
        blade = (table[column % 64, row % 64] > .86) & (np.mod(x, .047) < .017) & (np.mod(z + .04 * np.mod(column_shift(x), 5), .19) < .075)
        image[on] = grass[tone + blade][on]  # And a few single blades.

    def worn(carved, top):
        def paint(image, at):
            a = np.floor(at * DENSITY) / DENSITY
            x, y, z = np.moveaxis(a, -1, 0)
            spans = np.ptp(at.reshape(-1, 3), 0)
            tone = 3.2 + 2.2 * (noise(x * 1.3 + z, y, .11) - .5) + 1.4 * (noise(x + z, y, .03) - .5)
            tone += 1.2 if spans[1] < .03 else 0 if spans[0] > spans[2] else -.8
            image[:] = stone[np.clip(tone, 0, 7).astype(int)]
            gx, gz = carved[:2]
            if spans[0] > spans[2] and z.mean() < gz:  # Its front.
                column, row = np.floor((gx + .135 - x) / .03).astype(int), np.floor((top - y) / .03).astype(int)
                for i, line in enumerate(RIP):
                    for j, dot in enumerate(line):
                        if dot == "X":
                            image[(row == i) & (column == j)] = stone[0]
                for i, half in enumerate((.11, .07)):  # And worn lines below.
                    image[(row == 7 + 2 * i) & (abs(x - gx) < half) & (noise(x, y, .03) > .35)] = stone[1]
                image[abs(x - gx - .1 - .06 * np.sin(y * 19) + (y - .5) * .3) < .005] = stone[0]  # A crack.
            moss = (noise(x + z, y, .13) > .72 - .35 * np.clip(.45 - y, 0, .45) / .45) & (noise(x + z, y, .025) > .3)
            image[moss] = grass[np.clip(3 + 3 * noise(x + z, y, .04), 3, 6).astype(int)][moss]
        return paint

    half, parts = 2.175, []
    slab = Board([(-half, -half), (half, -half), (half, half), (-half, half)], -.165, .155, stone="mud", decal=soil)
    parts.append(([slab], [], LAID, HERE))
    mound = lambda x, z, size, tall, wide: parts.append(([Loft([(.1, x, -z, size), (.155 + tall * .6, x, -z, size * .86), (.155 + tall, x, -z, size * .5)], 0, "mud", decal=soil, wide=wide)], [], LAID, HERE))
    for x, z, kind, _ in graves[:plots]:
        mound(x, z - .95, .72, .012, .56)  # Barely: feet would sink into it.
    for x, z, size in ((-1.75, -1.1, .3), (.55, -1.75, .26), (-.55, .9, .3), (1.8, 1.7, .22)):
        mound(x, z, size, .015, 1.1)

    for x, z, kind, (roll, pitch) in graves:
        c, s, e, f = np.cos(roll), np.sin(roll), np.cos(pitch), np.sin(pitch)
        turn = np.array([[1, 0, 0], [0, e, -f], [0, f, e]]) @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        slabs = {"round": [(0, .27, .5, .27), (.5, .27, .6, .235), (.6, .235, .68, .16), (.68, .16, .715, .07)],
            "pointed": [(0, .24, .56, .26), (.56, .26, .74, .05)], "broken": [], "cross": [(0, .085, .74, .075)]}[kind]
        boards = [Board([(-a, low), (a, low), (b, high), (-b, high)], -.06, .06, stone="grave stone", decal=worn((x, z), .58 if kind != "cross" else -1)) for low, a, high, b in slabs]
        rough = worn((x, z), -1)
        if kind == "cross":
            boards += [Board(level(-.25, .25, .5, .5, .075), -.055, .055, stone="grave stone", decal=rough), Board([(-.19, 0), (.19, 0), (.16, .13), (-.16, .13)], -.11, .11, stone="grave stone", decal=rough)]
        if kind == "broken":
            boards += [Board([(-.26, 0), (.26, 0), (.26, .2), (-.26, .42)], -.06, .06, stone="grave stone", decal=rough)]
            parts.append(([Board([(-.25, 0), (.2, .05), (.16, .3), (-.2, .26)], -.05, .05, stone="grave stone", decal=rough)], [],
                np.array([[.9, .43, 0], [0, .08, 1], [.43, -.9, .08]]), np.array([x + .1, .18, z - .12])))  # Its top lies in front.
        parts.append((boards, [], turn, np.array([x, .12, z])))

    count = 0
    while count < 75:  # Tufts where the grass is, most of them round the stones.
        if count < 24 and len(graves):
            gx, gz = graves[count % len(graves)][:2]
            x, z = gx + rng.uniform(-.38, .38), gz + rng.choice([-.12, .1]) + rng.uniform(-.04, .04)
        else:
            x, z = rng.uniform(-2.05, 2.05, 2)
            if grassy(x, z) < .5:
                continue
        count += 1
        for _ in range(3):
            way, tall = rng.uniform(0, 2 * np.pi), rng.uniform(.07, .17)
            lean = np.array([np.cos(way), 0, np.sin(way)]) * tall * rng.uniform(.2, .6)
            base = np.array([np.clip(x + rng.uniform(-.04, .04), -2.1, 2.1), .14, np.clip(z + rng.uniform(-.04, .04), -2.1, 2.1)])
            parts.append(limb(base, base + lean + [0, tall, 0], (.016, .003), .004, rng.choice([-.2, -.05, .1]), turf, rng.normal(size=3) * [1, 0, 1], keep=(0, 1), stamp="blade"))
    return parts, False


def scruff(a, b, tall, wide, tone=0.0, stone="wolf"):
    """A tuft of fur: a flat spike from a to b, `wide` at its root to either side."""
    return limb(a, b, (wide, .004), tall, tone, stone, (1, .2, 0), stamp="scruff%.2f" % tone)


def wolf_coat(image, at):
    """Dark along the back, pale below, with jagged borders, like fur."""
    a = np.floor(at * 64) / 64
    x, y, z = np.moveaxis(a, -1, 0)
    jag = .022 * np.sin(z * 47) + .018 * np.sin(z * 103 + x * 20)
    fur = np.array([rgb(c) for c in PLAIN["wolf"]])
    image[y < .37 + jag] = fur[6]
    image[y < .335 + jag] = fur[7]
    image[y > .655 + jag * 1.3] = fur[2]
    image[y > .71 + jag] = fur[1]


def sinew(image, at):
    """Bulging muscles: lit from above, with dark creases between them."""
    a = np.floor(at * 96) / 96
    x, y, z = np.moveaxis(a, -1, 0)
    fur = np.array([rgb(c) for c in PLAIN["wolf"]])
    along = z - np.where(z > 0, .3, -.27)  # How far behind the middle of its thigh or shoulder.
    for lean, off in ((.35, -.035), (.2, .045)):  # Two creases, each with a lit edge above.
        line = along - off - lean * (y - .5) - 1.6 * (y - .5) ** 2
        here = (y > .4) & (y < .66)
        image[here & (line > 0) & (line < .022)] = fur[5]
        image[here & (line <= 0) & (line > -.012 - .03 * np.clip(.56 - y, 0, .1) / .1)] = fur[3]
    image[(y < .42 + .01 * np.sin(z * 80)) & (y > .36)] = fur[3]  # Shade under the bulge.
    image[y > .68 + .02 * np.sin(z * 60)] = fur[3]


def wolf_body():
    """A wolf without its head and legs, standing over its origin and facing -z: a deep chest, heavy shoulders and haunches, a thin waist."""
    def scarred(image, at):
        wolf_coat(image, at)
        a = np.floor(at * 96) / 96
        for lift in (0, .05, .1):  # Claw marks on one flank.
            line = a[..., 1] - (.47 + lift) - (a[..., 2] - .1) * .55
            image[(abs(line) < .007) & (abs(a[..., 2] - .1) < .085 - lift * .3) & (a[..., 0] > .1)] = rgb(PLAIN["raw meat"][4])

    parts = [([Loft([(-.47, 0, .58, .08), (-.4, 0, .575, .15), (-.24, 0, .565, .165), (-.08, 0, .56, .15), (.1, 0, .535, .205), (.26, 0, .53, .24), (.38, 0, .56, .215), (.47, 0, .59, .14)],
        .0, "wolf", scarred, .88)], [], TURNED, HERE),
        # The hump over its shoulders.
        sweep((0, .68, -.4), (0, .64, .08), [(0, 0, 0, .1), (.12, 0, .03, .15), (.26, 0, .02, .14), (.48, 0, 0, .07)], -.1, "wolf", wide=.8, decal=wolf_coat)]
    for s in (-1, 1):
        parts.append(sweep((s * .11, .72, -.2), (s * .2, .36, -.3), [(0, 0, 0, .07), (.1, 0, 0, .125), (.22, 0, 0, .125), (.36, 0, 0, .07)], .06, "wolf", (0, 0, 1), wide=.72, decal=sinew))  # Shoulder,
        parts.append(sweep((s * .09, .65, .3), (s * .165, .33, .3), [(0, 0, 0, .08), (.1, 0, 0, .15), (.2, 0, 0, .145), (.33, 0, 0, .08)], .06, "wolf", (0, 0, 1), wide=.66, decal=sinew))  # and thigh.
        for z, y in ((-.12, .6), (-.02, .53), (.16, .56)):  # Ragged fur on its sides.
            parts.append(scruff((s * .155, y, z), (s * .2, y - .08, z + .13), .012, .045, -.1))
    for k in range(9):  # Hackles, all along its spine.
        z = -.4 + k * .095
        top = np.interp(z, [-.4, -.25, .05, .4], [.79, .83, .7, .71])
        parts.append(scruff((0, top - .05, z), (.012 * (-1) ** k, top + (.085 if k < 5 else .04), z + .11), .018, .055, -.3))
    tail = [(0, .6, .43), (0, .55, .58), (0, .43, .72), (0, .31, .8)]
    parts.append(sweep(tail[0], tail[1], [(0, 0, 0, .05), (.17, 0, 0, .075)], -.15, "wolf"))
    parts.append(sweep(tail[1], tail[2], [(-.01, 0, 0, .075), (.1, 0, 0, .088), (.2, 0, 0, .07)], -.15, "wolf"))
    parts.append(sweep(tail[2], tail[3], [(-.01, 0, 0, .072), (.06, 0, 0, .06), (.17, 0, 0, .014)], -.35, "wolf"))
    return parts, False, PROPS.parent / "items/wolf", 512


def wolf_head(eyes="open"):
    """A wolf's neck and head, low and snarling, where they sit on wolf_body. `eyes` are open, shut or dead."""
    def face(image, at):
        """A pale muzzle and brows, a scar, and slanted amber eyes: lines when shut, and Xs when dead."""
        fur = np.array([rgb(c) for c in PLAIN["wolf"]])
        a = np.floor(at * 96) / 96
        x, y, z = np.moveaxis(a, -1, 0)
        jag = .012 * np.sin(z * 90) + .01 * np.sin(z * 171)
        image[y < .665 + jag] = fur[6]
        image[(y > .785 + jag) | (abs(x) < .022) & (y > .7)] = fur[2]
        for s in (-1, 1):
            middle = np.array([s * .078, .752, -.772])
            out = np.array([s * .62, .35, -.7]) / np.linalg.norm([s * .62, .35, -.7])
            across = np.cross([0, 1, 0], out) / np.hypot(out[0], out[2])
            p, q = ((at - middle) @ across) * s, (at - middle) @ np.cross(out, across)  # Towards its ear, and up.
            slant = q - p * .45
            near = (at[..., 0] * s > .012) & (np.linalg.norm(at - middle, axis=-1) < .07)
            if eyes == "open":
                image[near & (abs(p) < .04) & (slant > -.024) & (slant < .034)] = fur[0]
                image[near & (abs(p) < .028) & (abs(slant) < .016 - abs(p) * .25)] = rgb("f2a81c")
                image[near & (abs(p) < .006) & (abs(slant) < .014)] = rgb("120b0b")
            else:
                image[near & ((abs(q) < .006) & (abs(p) < .03) if eyes == "shut" else (abs(abs(p) - abs(q)) < .0075) & (abs(p) < .024))] = rgb("0a0809")
        image[(abs(x - .02 - (z + .88) * .5) < .006) & (z < -.84) & (y > .69)] = rgb(PLAIN["raw meat"][6])  # An old scar over its snout.

    def lips(image, at):
        face(image, at)
        a = np.floor(at * 96) / 96
        image[a[..., 1] < .652 + .006 * np.sin(a[..., 2] * 120)] = rgb(PLAIN["raw meat"][1])

    def bloody(image, at):
        a = np.floor(at * 96) / 96
        image[a[..., 1] > .602] = rgb(PLAIN["raw meat"][3])
        image[a[..., 2] < -.93 + .015 * np.sin(a[..., 0] * 130)] = rgb(PLAIN["raw meat"][4])

    parts = [
        sweep((0, .59, -.3), (0, .7, -.68), [(0, 0, 0, .19), (.12, 0, .01, .205), (.26, 0, 0, .175), (.38, 0, 0, .13)], -.06, "wolf", wide=.86, decal=wolf_coat),
        ([Loft([(.62, 0, .72, .1), (.68, 0, .725, .132), (.77, 0, .72, .118), (.83, 0, .7, .085)], .05, "wolf", face, 1.05)], [], TURNED, HERE),
        ([Loft([(.8, 0, .692, .066), (.9, 0, .686, .056), (.985, 0, .682, .045), (1.0, 0, .682, .03)], .1, "wolf", lips, .95)], [], TURNED, HERE),
        ([Loft([(.975, 0, .71, .026), (1.012, 0, .708, .022)], -.5, "black")], [], TURNED, HERE),  # Nose.
        sweep((0, .632, -.74), (0, .578, -.94), [(0, 0, 0, .055), (.1, 0, 0, .04), (.2, 0, 0, .026)], .15, "wolf", wide=1.1, decal=bloody),
    ]
    for s in (-1, 1):
        parts.append(limb((s * .078, .8, -.68), (s * .125, .945, -.63), (.052, .006), .016, -.15, "wolf", (s * .35, .1, -1)))
        parts.append(limb((s * .08, .815, -.695), (s * .12, .915, -.655), (.028, .004), .01, .1, "rat skin", (s * .35, .1, -1)))
        parts.append(limb((s * .035, .655, -.965), (s * .034, .598, -.97), (.011, .002), .008, .2, "enamel", (0, 0, -1)))  # Fangs.
        parts.append(limb((s * .024, .592, -.915), (s * .03, .64, -.93), (.009, .002), .007, .2, "enamel", (0, 0, -1)))
        for z in (-.85, -.89, -.925):
            parts.append(limb((s * .047, .652, z), (s * .045, .622, z), (.013, .003), .006, .1, "enamel", (s, 0, 0), stamp="tooth"))
        for z, y, out, drop in ((-.5, .7, .25, -.03), (-.55, .62, .245, -.07), (-.45, .56, .235, -.1), (-.64, .67, .2, -.06), (-.63, .745, .18, .0)):  # Its ruff.
            parts.append(scruff((s * (out - .1), y, z), (s * out, y + drop, z + .15), .016, .06, -.12 if y > .6 else .15))
    for z, y in ((-.34, .8), (-.45, .82), (-.56, .83)):
        parts.append(scruff((0, y - .05, z), (0, y + .07, z + .12), .018, .055, -.3))
    return parts, False, PROPS.parent / "items/wolf", 512


def wolf_leg_upper():
    """The upper half of a wolf's foreleg, from the shoulder at y = 0 down to the knee at y = -.21: mostly muscle."""
    return [sweep((0, .07, .02), (0, -.24, 0), [(0, 0, 0, .07), (.08, 0, 0, .088), (.19, 0, 0, .068), (.31, 0, 0, .05)], .06, "wolf", (0, 0, 1), wide=.85)], False, PROPS.parent / "items/wolf", 256


def wolf_leg_lower():
    """The rest of any of its legs, from the knee at y = 0 down to the ground at y = -.21, with a big paw and claws."""
    def sock(image, at):
        a = np.floor(at * 64) / 64
        image[a[..., 1] < -.09 + .015 * np.sin(a[..., 2] * 150 + a[..., 0] * 90)] = rgb(PLAIN["wolf"][6])

    parts = [sweep((0, .03, 0), (0, -.18, 0), [(0, 0, 0, .05), (.07, 0, 0, .05), (.21, 0, 0, .04)], .04, "wolf", (0, 0, 1), wide=.9, decal=sock),
        sweep((0, -.172, .05), (0, -.178, -.1), [(0, 0, 0, .034), (.07, 0, 0, .04), (.13, 0, -.002, .036), (.15, 0, -.008, .022)], .18, "wolf", wide=1.45)]
    for x in (-.034, 0, .034):
        parts.append(limb((x, -.185, -.085), (x * 1.15, -.204, -.135), (.009, .002), .007, -.3, "black", (0, 1, 0), stamp="claw"))
    return parts, False, PROPS.parent / "items/wolf", 256


def wolf_hind_upper():
    """The upper half of a wolf's hind leg, from the hip at y = 0 back to the hock at (0, -.21, .07)."""
    return [sweep((0, .06, -.01), (0, -.1, -.03), [(0, 0, 0, .08), (.07, 0, 0, .09), (.16, 0, 0, .065)], .06, "wolf", (0, 0, 1), wide=.8),
        sweep((0, -.07, -.035), (0, -.235, .08), [(0, 0, 0, .066), (.1, 0, 0, .05), (.2, 0, 0, .042)], .02, "wolf", (0, 0, 1), wide=.85)], False, PROPS.parent / "items/wolf", 256


WOLF_LEGS = [("upper", -.15, .42, -.28), ("upper", .15, .42, -.28), ("hind", -.14, .42, .28), ("hind", .14, .42, .28)]  # Keep in step with wolf.tscn.


def whole_wolf():
    """For its icon."""
    parts = wolf_body()[0] + wolf_head()[0]
    for kind, x, y, z in WOLF_LEGS:
        upper, knee = (wolf_leg_upper, 0) if kind == "upper" else (wolf_hind_upper, .07)
        parts += [(boards, nails, turn, np.array(at) + [x, y, z]) for boards, nails, turn, at in upper()[0]]
        parts += [(boards, nails, turn, np.array(at) + [x, y - .21, z + knee]) for boards, nails, turn, at in wolf_leg_lower()[0]]
    return parts


def wolf_pack():
    """Wolf Pack: a tile of trampled ground that hides the floor below it, with the skeleton of a deer in the middle. The wolves circle it
    1.45 m out, so nothing else may stick up there."""
    rng = np.random.default_rng(77)
    parts, _ = haunted_graveyard([], 0, "grave grass", "grave mud", 77)
    soil = parts[0][0][0].decal

    def trodden(image, at):
        """A ring of bare earth where the wolves walk."""
        soil(image, at)
        a = np.floor(at * 64) / 64
        x, y, z = np.moveaxis(a, -1, 0)
        way, far = np.arctan2(z, x), np.hypot(x, z)
        earth = np.array([rgb(c) for c in PLAIN["grave mud"]])
        trod = (abs(far - 1.45 - .05 * np.sin(way * 7)) < .2 + .05 * np.sin(way * 13)) & (y > .05)
        image[trod] = earth[np.where(np.sin(way * 31 + far * 23) + np.sin(way * 17 - far * 41) > 1.2, 2, 4)][trod]

    for boards, *_ in parts:
        for board in boards:
            if board.decal is soil:
                board.decal = trodden

    def bone(a, b, half, thick, tone=.1, ahead=(0, 1, 0)):
        parts.append(limb(a, b, half, thick, tone, "rope", ahead))

    # A deer's skeleton on its left side, along x, its back to -z and its head at +x.
    spine = [np.array([x, .31 + .03 * np.sin((x + .5) * 3), -.14 - .05 * np.sin((x + .5) * 3.2)]) for x in np.linspace(-.5, .42, 12)]
    for k, (a, b) in enumerate(zip(spine, spine[1:])):
        bone(a + (b - a) * .08, b - (b - a) * .08, .034, .034, .1 if k % 2 else .02)
        middle = (a + b) / 2
        bone(middle, middle + [-.03, .01, -.1], (.022, .01), .01)
    for k in range(8):  # Ribs, above and below, longest in the middle.
        x, size = -.16 + k * .075, (.78, .9, .98, 1, 1, .95, .85, .7)[k]
        for way in (1, -1):
            arc = [np.array([x - .012 * i, .33 + way * up * size, -.13 + out * size]) for i, (up, out) in enumerate(((.03, 0), (.15, .07), (.185, .2), (.145, .32), (.06, .39)))]
            arc = arc[:3] if (k, way) in ((2, 1), (6, 1)) else arc  # Two are broken off.
            for i, (a, b) in enumerate(zip(arc, arc[1:])):
                bone(a, b, (.0165 - .002 * i, .0145 - .002 * i), .0115, .12 if way > 0 else -.08, (1, 0, 0))
    bone((-.08, .33, .265), (.34, .33, .2), .02, .012, 0)  # Breastbone.
    for y, tone in ((.4, .1), (.22, -.08)):  # Hips and shoulder blades.
        bone((-.42, y, -.16), (-.58, y - .01, .02), (.07, .045), .016, tone)
        bone((.36, y + .03, -.1), (.4, y, .14), (.075, .028), .014, tone)
    neck = [np.array(p) for p in ((.43, .32, -.17), (.52, .32, -.16), (.6, .3, -.12), (.67, .28, -.05), (.72, .26, .03))]
    for a, b in zip(neck, neck[1:]):
        bone(a + (b - a) * .07, b - (b - a) * .07, .036, .034)
    brow, nose = np.array([.72, .26, .03]), np.array([.88, .225, .34])
    parts.append(sweep(brow, nose, [(0, 0, 0, .05), (.05, 0, .005, .075), (.13, 0, .005, .066), (.2, 0, -.005, .04), (.35, 0, -.01, .024)], .1, "rope"))
    bone((.69, .2, .09), (.82, .19, .33), (.03, .014), .014, -.05)  # Its jaw, hanging open.
    parts.append(limb((.775, .318, .115), (.795, .316, .155), .019, .012, -.5, "black", (0, 1, 0)))  # An empty eye.
    parts.append(limb((.872, .243, .315), (.882, .24, .338), .012, .006, -.5, "black", (0, 1, 0)))
    for lift, side in ((.0, .0), (.07, -.05)):  # Antlers.
        beam = [np.array(p) + [0, lift, side] for p in ((.75, .29, .06), (.86, .36, -.07), (.97, .42, -.17), (1.0, .55, -.21))]
        for a, b, thick in zip(beam, beam[1:], (.02, .017, .012)):
            parts.append(limb(a, b, (thick, thick * .8), thick * .8, -.05, "tan", (0, 1, .2)))
        parts += [limb(beam[1], beam[1] + [.06, .15, .02], (.013, .004), .01, .1, "tan", (0, 0, 1)), limb(beam[2], beam[2] + [.1, .06, .07], (.012, .004), .01, .1, "tan", (0, 1, 0))]
    for joints in (((-.55, .38, .02), (-.36, .26, .3), (-.58, .19, .5), (-.72, .18, .74)), ((-.55, .21, .02), (-.56, .18, .32), (-.8, .175, .44), (-.95, .175, .64)),
            ((.4, .38, .14), (.26, .26, .36), (.4, .19, .56), (.36, .18, .78)), ((.4, .21, .14), (.48, .18, .38), (.62, .175, .55), (.66, .175, .76))):
        joints = [np.array(j) for j in joints]
        for a, b, thick in zip(joints, joints[1:], (.024, .02, .016)):
            bone(a, b, thick, thick * .8)
            for end, way in ((a, b - a), (b, a - b)):  # Knobs.
                way = way / np.linalg.norm(way)
                bone(end - way * .012, end + way * .035, thick * 1.7, thick * 1.35, .16)
        tip = joints[3] - joints[2]
        parts.append(limb(joints[3], joints[3] + tip / np.linalg.norm(tip) * .06, (.022, .028), .02, -.3, "black", (0, 1, 0)))
    for x, z, way in ((-1.0, -.72, .5), (.85, -.72, 2.2), (-.3, 1.02, 1.0), (.95, .8, .2)):  # Gnawed bones.
        along = np.array([np.cos(way), 0, np.sin(way)]) * .13
        here = np.array([x, .17, z])
        parts.append(limb(here - along, here + along, .018, .014, .1, "rope", (0, 1, 0)))
        parts += [limb(here + k * along * .9, here + k * along * 1.25, (.036, .03), .019, .16, "rope", (0, 1, 0)) for k in (-1, 1)]
    return parts, False


INFESTED = [(-1.5, 1.5, "cross", (-.1, .06)), (.5, 1.5, "round", (.06, -.07)), (1.5, -1.5, "broken", (.05, .1)),
    (-.5, 1.62, "broken", (.09, -.05)), (1.5, 1.4, "pointed", (-.05, -.08)), (-1.5, -1.45, "pointed", (.11, .06)), (.5, -1.5, "cross", (-.08, .07))]


def infested_graveyard():
    """Infested Graveyard: like the haunted one, with sicklier grass, grey mud, seven stones, and a rotten hand that claws its way out of a grave."""
    parts, _ = haunted_graveyard(INFESTED, 2, "plague grass", "ash mud", 1313)
    rng = np.random.default_rng(4)
    x, z = -1.5, .6
    for i in range(13):  # Clods, thrown up around it.
        way, far, size = i / 13 * 2 * np.pi + rng.uniform(-.2, .2), rng.uniform(.11, .27), rng.uniform(.03, .065)
        at = np.array([x + np.cos(way) * far, .15 + size * .3, z + np.sin(way) * far])
        parts.append(limb(at, at + [0, size, 0], (size, size * .6), size * .8, rng.uniform(-.3, .3), "ash mud", rng.normal(size=3) * [1, 0, 1] + [0, 0, .01]))
    wrist, palm = np.array([x + .04, .42, z - .02]), np.array([x + .03, .53, z - .05])
    parts.append(limb([x, .1, z], wrist, (.05, .034), .034, -.1, "dead flesh"))
    parts.append(limb(wrist, palm, (.036, .05), .019, 0, "dead flesh"))
    for side, tall, out in ((-.037, .075, -.02), (-.012, .09, -.005), (.013, .086, .008), (.037, .068, .026)):  # Fingers, hooked forward.
        root = palm + [side, 0, 0]
        knuckle = root + [out, tall * .75, -.012]
        parts.append(limb(root, knuckle, .0105, .0105, .05, "dead flesh"))
        parts.append(limb(knuckle, knuckle + [out * .3, tall * .22, -tall * .7], (.0105, .006), .009, .15, "dead flesh"))
    thumb = wrist + [.036, .03, 0]
    parts.append(limb(thumb, thumb + [.05, .045, -.02], .012, .011, 0, "dead flesh"))
    parts.append(limb(thumb + [.05, .045, -.02], thumb + [.055, .085, -.05], (.012, .007), .01, .1, "dead flesh"))
    return parts, False


def graveyard_smoke():
    """A wisp of smoke for over the Haunted Graveyard: white, in a few steps of see-through."""
    rng = np.random.default_rng(13)
    wide, tall = 96, 48
    X, Y = np.meshgrid((np.arange(wide) + .5) / wide * 2 - 1, (np.arange(tall) + .5) / tall * 2 - 1)
    thick = np.zeros((tall, wide))
    for _ in range(26):  # Small puffs, heaped along the middle and thinning out to the ends.
        x, y, size = rng.normal(0, .36), rng.normal(.12, .2), rng.uniform(.14, .34)
        thick += .42 * np.exp(-(((X - x) / size) ** 2 + ((Y - y) / size / 1.5) ** 2) * 1.6) * (1 - abs(x) * .6)
    thick *= np.clip((1 - X ** 2 - Y ** 2) * 1.8, 0, 1)
    image = np.full((tall, wide, 4), 255, np.uint8)
    image[..., 3] = np.round(np.clip(thick, 0, 1) * 7) / 7 * 255
    Image.fromarray(image).save(PROPS / "haunted_graveyard/smoke.png")


def sweep(a, b, rings, tone=0.0, stone="pony", up=(0, 1, 0), **more):
    """A Loft along the line from a to b, for parts that slant. Its rings are (how far along, x, toward `up`, radius)."""
    a, b = np.array(a, float), np.array(b, float)
    z = (b - a) / np.linalg.norm(b - a)
    y = np.array(up) - (np.array(up) @ z) * z
    y /= np.linalg.norm(y)
    return [Loft(rings, tone, stone, **more)], [], np.stack([np.cross(y, z), y, z], 1), a


def pony_coat(image, at):
    """Bay: darker along the back, paler under the belly, with a few lighter hairs lying along it."""
    a = np.floor(at * 64) / 64
    x, y, z = np.moveaxis(a, -1, 0)
    hair = .016 * np.sin(z * 61) + .012 * np.sin(z * 137 + x * 30)
    fur = np.array([rgb(c) for c in PLAIN["pony"]])
    image[y > .875 + hair] = fur[2]
    image[y < .53 + hair] = fur[5]
    image[y < .475 + hair] = fur[6]


def pony_muscle(image, at):
    """The coat over a shoulder or a haunch: a shaded groove behind the muscle, and shade where it ends."""
    a = np.floor(at * 96) / 96
    x, y, z = np.moveaxis(a, -1, 0)
    fur = np.array([rgb(c) for c in PLAIN["pony"]])
    along = z - np.where(z > 0, .36 + .25 * (y - .7), -.27 - .35 * (y - .7))
    groove = along - .055 - 1.2 * (y - .68) ** 2
    image[(abs(groove) < .008) & (y > .55) & (y < .84)] = fur[2]
    image[y > .875 + .012 * np.sin(z * 70)] = fur[2]


def strand(points, wide, tone=0.0):
    """A lock of horsehair through `points`, thinning out to a tip."""
    sizes = np.linspace(1, .25, len(points)) * wide
    return [sweep(a, b, [(0, 0, 0, s), (np.linalg.norm(np.subtract(b, a)) + .008, 0, 0, t)], tone, "mane", (.3, .5, 1), wide=.5) for a, b, s, t in zip(points, points[1:], sizes, sizes[1:])]


def pony_body():
    """The Pony without its head and legs, standing over its origin and facing -z, under a worn saddle. Keep the stirrups in step with
    ride_pose.gd."""
    cloth, hem = [np.array(rgb(c)) for c in (CLOTH["red"][2], CLOTH["red"][1])]

    def girthed(image, at):
        pony_coat(image, at)
        a = np.floor(at * 64) / 64
        x, y, z = np.moveaxis(a, -1, 0)
        image[abs(z + .1) < .032] = rgb(PLAIN["tack"][2])
        blanket = (abs(z - .03) < .25) & (y > .66 + .008 * np.sin(z * 90))
        image[blanket] = cloth
        image[blanket & ((y < .69) | (abs(z - .03) > .225))] = hem

    parts = [
        ([Loft([(-.51, 0, .75, .09), (-.46, 0, .745, .17), (-.35, 0, .735, .215), (-.16, 0, .71, .212), (.06, 0, .69, .232), (.24, 0, .685, .238), (.36, 0, .705, .215), (.46, 0, .72, .14)],
            0, "pony", girthed, .88)], [], TURNED, HERE),
        # Withers, rising into the neck.
        sweep((0, .8, .1), (0, .86, -.34), [(0, 0, 0, .09), (.16, 0, .01, .125), (.3, 0, .01, .135), (.44, 0, 0, .1)], -.04, "pony", wide=.6, decal=pony_coat),
        # The saddle: its seat, and both ends rising up.
        ([Loft([(-.2, 0, .955, .05), (-.175, 0, .945, .085), (-.1, 0, .915, .08), (.06, 0, .915, .075), (.12, 0, .945, .07), (.16, 0, .965, .04)], .0, "tack", wide=1.55)], [], TURNED, HERE),
        limb((0, .97, -.135), (0, 1.045, -.165), (.03, .022), .022, .1, "tack"),
    ]
    for s in (-1, 1):
        parts.append(sweep((s * .075, .88, -.17), (s * .15, .52, -.3), [(0, 0, 0, .07), (.1, 0, 0, .125), (.23, 0, 0, .125), (.38, 0, 0, .075)], .03, "pony", (0, 0, 1), wide=.62, decal=pony_muscle))
        parts.append(sweep((s * .085, .86, .33), (s * .135, .5, .34), [(0, 0, 0, .09), (.1, 0, 0, .165), (.22, 0, 0, .16), (.38, 0, 0, .09)], .03, "pony", (0, 0, 1), wide=.6, decal=pony_muscle))
        parts.append(limb((s * .218, .62, -.0), (s * .168, .92, .0), (.1, .13), .012, -.04, "tack", (s, .2, 0)))  # Its flap,
        parts.append(limb((s * .25, .475, -.05), (s * .2, .8, -.03), .014, .006, .12, "tack", (s, .1, 0)))  # and a stirrup.
        for side in (-.045, .045):
            parts.append(limb((s * .25, .385, -.05 + side), (s * .25, .48, -.05 + side * .3), .007, .012, .1, "iron", (s, 0, 0)))
        parts.append(limb((s * .25, .381, -.1), (s * .25, .381, .0), .035, .007, .1, "iron", (0, 1, 0)))
    # The dock of the tail, and hair down to the hocks.
    parts.append(sweep((0, .87, .46), (0, .74, .6), [(0, 0, 0, .04), (.1, 0, .01, .055), (.2, 0, 0, .05)], -.1, "mane", (0, 0, 1)))
    for k, (x, z, low) in enumerate([(0, 0, .2), (.035, .012, .27), (-.035, .01, .25), (.02, -.03, .33), (-.022, -.032, .3), (0, .035, .24)]):
        parts += strand([(x * .5, .8, .555 + z * .5), (x, .66, .635 + z), (x * 1.25, .46, .65 + z), (x * .7, low, .615 + z * 1.6)], .05, [-.1, .06, -.02, .1, 0, .04][k])
    return parts, False, PROPS.parent / "items/pony", 1024


def pony_head(eyes="open"):
    """The Pony's neck and head, where they sit on pony_body, in a bridle. `eyes` are open, shut or dead."""
    poll, lips = np.array([0, 1.235, -.655]), np.array([0, .955, -1.0])
    down = (lips - poll) / np.linalg.norm(lips - poll)
    brow = np.array([0, -down[2], down[1]])

    def face(image, at):
        """A thin blaze, a dark muzzle, leather straps, and almond eyes: lines when shut, and Xs when dead."""
        fur = np.array([rgb(c) for c in PLAIN["pony"]])
        a = np.floor(at * 96) / 96
        along, high = (a - poll) @ down, (a - poll) @ brow
        x = a[..., 0]
        image[high < -.05 + .012 * np.sin(along * 70)] = fur[3]
        image[(abs(x) < .018 + .006 * np.sin(along * 60)) & (high > .02) & (along > .07) & (along < .36)] = rgb("b9aa98")
        image[along > .345 + .012 * np.sin(x * 90)] = fur[1]
        strap = rgb(PLAIN["tack"][1])
        image[abs(along - .285 - high * .25) < .011] = strap  # Noseband,
        image[(abs(along - .035) < .012) & (high > -.03)] = strap  # browband,
        image[(abs(high + .018 - (along - .1) * .1) < .009) & (along > .0) & (along < .37)] = strap  # and cheekpieces.
        for s in (-1, 1):
            middle = poll + down * .115 + brow * .034 + [s * .082, 0, 0]
            p, q = ((at - middle) @ down), (at - middle) @ brow
            near = (at[..., 0] * s > .03) & (np.linalg.norm(at - middle, axis=-1) < .06)
            if eyes == "open":
                image[near & (abs(p) < .032) & (abs(q) < .022 - abs(p) * .2)] = fur[1]
                image[near & (p ** 2 * .5 + q ** 2 < .0135 ** 2)] = rgb("0c0706")
                image[near & (abs(p + .007) < .0055) & (abs(q - .006) < .0055)] = rgb("a99a8c")
            else:
                image[near & ((abs(q) < .007) & (abs(p) < .03) if eyes == "shut" else (abs(abs(p) - abs(q)) < .009) & (abs(p) < .026))] = rgb("0c0706")
            nose = poll + down * .405 + brow * .016
            image[(((a - nose) @ down) ** 2 + (((a - nose) @ brow) * 1.5) ** 2 < .016 ** 2) & (x * s > .03)] = rgb("0c0706")

    parts = [
        sweep((0, .735, -.3), (0, 1.03, -.535), [(-.03, 0, -.01, .19), (.1, 0, -.005, .185), (.24, 0, 0, .155), (.39, 0, 0, .13)], .0, "pony", wide=.56, decal=pony_coat_neck),
        sweep((0, 1.0, -.515), (0, 1.215, -.645), [(-.01, 0, .0, .136), (.12, 0, .006, .118), (.25, 0, -.005, .095)], .0, "pony", wide=.58, decal=pony_coat_neck),
        sweep(poll, lips, [(-.035, 0, -.01, .055), (.02, 0, -.018, .094), (.1, 0, -.026, .11), (.17, 0, -.02, .1), (.27, 0, -.01, .072), (.36, 0, -.006, .062), (.41, 0, -.01, .058), (.445, 0, -.018, .04)], .03, "pony", (0, 1, -1), wide=.76, decal=face),
    ]
    crest = np.array([(0, .93, -.2), (0, 1.04, -.315), (0, 1.14, -.41), (0, 1.225, -.5), (0, 1.285, -.595), (0, 1.3, -.655)])
    for a, b in zip(crest, crest[1:]):
        parts.append(limb(a - [0, .04, -.02], b - [0, .04, -.02], .022, .05, -.1, "mane", (0, 1, 1), stamp="crest"))
    for k in range(9):  # The mane lies over to one side,
        t = k / 8 * 4.6
        root = crest[int(t)] + (crest[min(int(t) + 1, 5)] - crest[int(t)]) * (t % 1)
        out = .088 + .012 * (k < 4)
        parts += strand([root + [0, .015, .01], root + [out * .75, -.055, .005], root + [out + .01, -.15, .025], root + [out + .012, -.235 - .03 * (k % 3), .05]], .05, [-.08, .08, 0][k % 3])
    for x, tip in ((-.018, -.03), (.014, .02)):  # and the forelock between its eyes.
        parts += strand([(x, 1.29, -.655), (x * 1.3, 1.262, -.745), (tip, 1.175, -.815)], .036, x * 3)
    for s in (-1, 1):
        root, tip = np.array([s * .05, 1.275, -.645]), np.array([s * .07, 1.4, -.665])
        middle = root + (tip - root) * .45 + [s * .008, 0, 0]
        parts.append(limb(root, middle, (.026, .033), .016, -.02, "pony", (s * .5, 0, -1)))
        parts.append(limb(middle, tip, (.033, .005), .012, -.08, "pony", (s * .5, 0, -1)))
        parts.append(limb(root + [s * .006, .02, -.016], middle + [s * .004, .03, -.012], (.014, .016), .006, -.1, "mane", (s * .5, 0, -1)))
        bit = poll + down * .375 - brow * .024
        parts.append(limb(bit + [s * .05, -.01, 0], bit + [s * .05, .01, 0], .01, .004, -.1, "iron", (s, 0, 0)))
    return parts, False, PROPS.parent / "items/pony", 1024


def pony_coat_neck(image, at):
    """Dark under the mane."""
    a = np.floor(at * 64) / 64
    x, y, z = np.moveaxis(a, -1, 0)
    fur = np.array([rgb(c) for c in PLAIN["pony"]])
    rise = (y - .735) * .62 + (z + .3) * .78  # How far towards the crest.
    image[rise > .1 + .015 * np.sin(y * 80)] = fur[2]


def pony_sock(top):
    """Bay ponies have black legs."""
    def sock(image, at):
        a = np.floor(at * 64) / 64
        image[a[..., 1] < top + .018 * np.sin(a[..., 2] * 140 + a[..., 0] * 90)] = rgb(PLAIN["mane"][3])
    return sock


PONY = PROPS.parent / "items/pony"
PONY_LEGS = [("leg", -.115, .555, -.28), ("leg", .115, .555, -.28), ("hind", -.115, .585, .3), ("hind", .115, .585, .3)]  # Keep in step with pony.tscn.


def pony_leg_upper():
    """A Pony's forearm, hanging straight down from the elbow at y = 0 to the knee at y = -.25."""
    return [sweep((0, .1, .01), (0, -.27, 0), [(0, 0, 0, .06), (.08, 0, 0, .088), (.18, 0, 0, .066), (.29, 0, 0, .044), (.34, 0, -.004, .05), (.37, 0, 0, .04)], 0, "pony", (0, 0, 1), wide=.82, decal=pony_sock(-.17))], False, PONY, 256


def pony_leg_lower():
    """The front cannon bone, from the knee at y = 0 down to the fetlock at y = -.2."""
    return [sweep((0, .02, 0), (0, -.215, 0), [(0, 0, 0, .042), (.05, 0, .002, .036), (.15, 0, .004, .032), (.205, 0, .008, .041), (.235, 0, .004, .034)], .05, "mane", (0, 0, 1), wide=.84)], False, PONY, 256


def pony_hind_upper():
    """The gaskin of a hind leg, hanging straight down from the stifle at y = 0 to the hock at y = -.27. The model bends it."""
    return [sweep((0, .1, .0), (0, -.285, 0), [(0, 0, 0, .075), (.08, 0, .004, .108), (.19, 0, .01, .082), (.3, 0, .004, .047), (.35, 0, .01, .052), (.385, 0, .006, .042)], 0, "pony", (0, 0, 1), wide=.74, decal=pony_sock(-.2))], False, PONY, 256


def pony_hind_lower():
    """The hind cannon bone, from the hock at y = 0 down to the fetlock at y = -.24."""
    return [sweep((0, .025, .004), (0, -.255, 0), [(0, 0, 0, .046), (.06, 0, .0, .04), (.18, 0, .002, .034), (.25, 0, .008, .043), (.28, 0, .004, .035)], .05, "mane", (0, 0, 1), wide=.82)], False, PONY, 256


def pony_hoof():
    """A pastern and a hoof, from the fetlock at y = 0 to the ground at y = -.11."""
    return [sweep((0, .01, .006), (0, -.065, -.022), [(0, 0, 0, .035), (.04, 0, 0, .032), (.08, 0, 0, .041)], .02, "mane", (0, 0, 1), wide=.88),
        sweep((0, -.055, -.02), (0, -.11, -.034), [(0, 0, 0, .042), (.02, 0, 0, .048), (.0567, 0, 0, .058)], .1, "tack", (0, 0, 1), wide=.9)], False, PONY, 256


def whole_pony():
    """For its icon."""
    parts = pony_body()[0] + pony_head()[0]
    for kind, x, y, z in PONY_LEGS:
        drop = .25 if kind == "leg" else .27
        for piece, low in ((f"pony_{kind}_upper", 0), (f"pony_{kind}_lower", drop), ("pony_hoof", .45 if kind == "leg" else .475)):
            parts += [(boards, nails, turn, np.array(at) + [x, y - low, z]) for boards, nails, turn, at in globals()[piece]()[0]]
    return parts


def pony():
    """The Pony's straw pad: a scatter of golden hay and a small wooden hitching post within 2 m."""
    blobs = [([(0, -.04, .04, .82), (.055, -.04, .04, .75)], .04), ([(0, .44, -.36, .52), (.048, .44, -.36, .46)], -.06),
        ([(0, -.48, .42, .44), (.045, -.48, .42, .38)], .08), ([(.015, -.02, .02, .48), (.068, -.02, .02, .44)], -.14)]
    parts = [([Loft(rings, tone, "hay")], [], LAID, HERE) for rings, tone in blobs]
    # Short wooden hitching post at the back-left corner so it never blocks the pony.
    parts.append(limb((-.72, 0.0, -.72), (-.72, .72, -.72), .065, .06, -.05, "rotten"))
    parts.append(limb((-.86, .62, -.72), (-.58, .62, -.72), .035, .035, .02, "rotten"))
    return parts, False


def princess():
    """The Princess's cage: rusty iron bars round a red carpet, flat on top and held shut by a padlock. 2 m square and 2.4 m tall.
    Keep it in step with the scene's collision."""
    metal = "rusty"
    parts = [([Board(level(x - .3, x + .3, .055, .055, .035), -.92, .92, tone, stone=metal)], [], np.eye(3), HERE) for x, tone in ((-.62, -.05), (0, .06), (.62, -.12))]
    parts += [([Board(level(-.94, .94, .032, .032, .06), z - .06, z + .06, -.2, stone=metal)], [], np.eye(3), HERE) for z in (-.84, .84)]
    parts.append(([Board(level(-.60, .60, .080, .080, .022), -.78, .78, .05, stone="red")], [], np.eye(3), HERE))
    for x in (-.87, .87):
        for z in (-.87, .87):
            parts.append(limb((x, .05, z), (x, 2.36, z), .06, .06, -.06, metal, ahead=(0, 0, z), stamp="post"))
    for k in range(4):  # The sides, each with two rails and five bars that nobody measured.
        way = np.pi * k / 2
        turn = np.array([[np.cos(way), 0, np.sin(way)], [0, 1, 0], [-np.sin(way), 0, np.cos(way)]])
        out = turn @ [0, 0, 1]
        for y, tone in ((.17, -.10), (2.32, .06)):
            parts.append(limb(turn @ [-.93, y, .90], turn @ [.93, y, .90], .065, .035, tone, metal, ahead=out, stamp="rail%s" % (y > 1)))
        parts.append(limb(turn @ [-.93, 1.19, .925], turn @ [.93, 1.19, .925], .05, .02, .04, metal, ahead=out, stamp="band"))
        for n, x in enumerate((-.58, -.29, 0, .29, .58)):
            lean = .03 * ((n * 3 + k) % 3 - 1)
            parts.append(limb(turn @ [x, .12, .87], turn @ [x + lean, 2.32, .87], .027, .027, .06 * ((n + k) % 3 - 1), metal, ahead=out, stamp="bar%d" % (n % 3)))
    for n, x in enumerate((-.58, -.29, 0, .29, .58)):  # The top.
        parts.append(limb((x, 2.33, -.88), (x, 2.33, .88), .027, .027, .06 * (n % 3 - 1), metal, ahead=(0, 1, 0), stamp="bar%d" % (n % 3)))
    parts.append(limb((-.88, 2.365, 0), (.88, 2.365, 0), .05, .02, .04, metal, ahead=(0, 1, 0), stamp="band_top"))
    parts.append(limb((.145, 1.02, -.985), (.145, 1.22, -.985), .085, .035, .05, "iron", ahead=(0, 0, -1), stamp="lock"))
    for s in (-1, 1):
        parts.append(limb((.145 + s * .05, 1.21, -.985), (.145 + s * .05, 1.33, -.985), .014, .014, .1, "iron", ahead=(0, 0, -1), stamp="shackle"))
    parts.append(limb((.08, 1.33, -.985), (.21, 1.33, -.985), .014, .014, .1, "iron", ahead=(0, 0, -1), stamp="shackle_top"))
    return parts, False


def hanging_cage():
    """Hanging Cage: rusty bars on a floor of old planks, 1.6 m square, on a chain. It fills two cells and hangs in the upper part of them, so
    that people can walk below. Keep it in step with the scene's collision."""
    metal, half = "rusty", .74
    parts = [([Board(level(-.76, .76, .34, .34, .035), z - .145, z + .145, tone, stone="rotten")], [], np.eye(3), HERE) for z, tone in zip((-.6, -.3, 0, .3, .6), (0, .08, -.06, .05, -.03))]
    for x in (-half, half):
        for z in (-half, half):
            parts.append(limb((x, .28, z), (x, 2.46, z), .05, .05, -.06, metal, ahead=(0, 0, z), stamp="post"))
            parts.append(limb((x, 2.42, z), (0, 2.95, 0), .035, .035, .04, metal, ahead=(x, 1, z), stamp="roof"))
    for k in range(4):
        way = np.pi * k / 2
        turn = np.array([[np.cos(way), 0, np.sin(way)], [0, 1, 0], [-np.sin(way), 0, np.cos(way)]])
        out = turn @ [0, 0, 1]
        for y, tone in ((.33, -.1), (1.3, .04), (2.42, .06)):
            parts.append(limb(turn @ [-.79, y, half + .02], turn @ [.79, y, half + .02], .05, .035, tone, metal, ahead=out, stamp="rail%s" % (y > 1)))
        for n, x in enumerate((-.49, -.245, 0, .245, .49)):
            lean = .025 * ((n * 3 + k) % 3 - 1)
            parts.append(limb(turn @ [x, .34, half], turn @ [x + lean, 2.42, half], .022, .022, .06 * ((n + k) % 3 - 1), metal, ahead=out, stamp="bar%d" % (n % 3)))
    parts.append(limb((0, 2.86, 0), (0, 3.06, 0), .09, .09, -.05, "iron", stamp="boss"))
    for i, y in enumerate(np.arange(3.04, 3.98, .13)):  # Links, every other one turned.
        across = np.array([1, 0, 0]) if i % 2 else np.array([0, 0, 1])
        for s in (-1, 1):
            parts.append(limb(across * s * .04 + [0, y, 0], across * s * .04 + [0, min(y + .16, 4), 0], .016, .016, .05, "iron", ahead=across, stamp="link"))
    return parts, False


def testing_block():
    """Testing Block: a 4 m cube of moulded panels, the same on every side. Its bevelled edges make a
    grid when blocks sit together, and its seams and ticks mark every 2 m and 1 m.

    Clean and machine-made, so it's drawn directly instead of being built from boards."""
    tones = np.array([rgb(c) for c in ["17191d", "2f343a", "474d55", "5b636b", "6a727a", "7a838b", "8d969d", "a5adb3"]])
    n = 4 * DENSITY
    X, Y = np.meshgrid(np.arange(n) + .5 - n / 2, np.arange(n) + .5 - n / 2)
    far, near = np.maximum(abs(X), abs(Y)), np.minimum(abs(X), abs(Y))
    edge = n / 2 - far  # Pixels in from the side of the face.
    inset = np.minimum(edge, (n - abs(X) - abs(Y)) / 2 ** .5 - 34) - 40  # The same from the inner panel, corners cut.
    lit = np.where(abs(Y) > abs(X), Y > 0, X < 0)  # Light comes from the top left.
    face = np.full((n, n), 5)
    face[edge < 40] = 4
    face[inset < 0] = 4
    face[(edge >= 11) & (edge < 14)] = np.where(lit, 6, 3)[(edge >= 11) & (edge < 14)]
    face[(inset >= 0) & (inset < 3)] = 1
    rim = (inset >= 3) & (inset < 6)
    face[rim] = np.where(lit, 3, 7)[rim]
    inside = inset >= 6
    for line, after in ((abs(X + 1) < 1, (X > 0) & (X < 2)), (abs(Y - 1) < 1, (Y > -2) & (Y < 0))):  # 2 m seams.
        face[inside & line], face[inside & after] = 2, 7
    a, b = abs(abs(X) - DENSITY), abs(abs(Y) - DENSITY)
    face[(np.minimum(a, b) < 1) & (np.maximum(a, b) < 7)] = 3  # 1 m ticks.
    hub = far
    face[hub < 20], face[hub < 18], face[hub < 5] = 1, 4, 2
    for x in (-1, 1):
        for y in (-1, 1):
            r = np.hypot(X - x * (n / 2 - 34), Y - y * (n / 2 - 34))
            face[r < 10], face[r < 8] = 1, 3
            face[(r < 7) & (X - x * (n / 2 - 34) < Y - y * (n / 2 - 34))] = 6
            face[(r < 5) & (abs(X - x * (n / 2 - 34) + Y - y * (n / 2 - 34)) < 2)] = 1
    face[edge < 11] = 2
    image = tones[face].astype(np.uint8)
    image[(edge >= 23) & (edge < 31) & (near < 30)] = rgb("c0641f")
    image[(edge >= 23) & (edge < 25) & (near < 30)] = rgb("864214")

    bevel = 10 / DENSITY
    lines, uvs, normals, polygons = [], [], [], []

    def polygon(points, normal, spots):
        i = len(lines) + 1
        lines.extend("v %.4f %.4f %.4f" % (x, y + 2, z) for x, y, z in points)
        uvs.extend("vt %.6f %.6f" % tuple(spot) for spot in spots)
        normals.append("vn %.4f %.4f %.4f" % tuple(normal))
        polygons.append("f " + " ".join(f"{i + k}/{i + k}/{len(normals)}" for k in range(len(points))))

    def around(points, normal):
        """Puts corners in counter-clockwise order, seen from outside."""
        middle = np.mean(points, 0)
        side = points[0] - middle
        return sorted(points, key=lambda p: np.arctan2(np.cross(side, p - middle) @ normal, side @ (p - middle)))

    # Every corner of the cube becomes three points, one per face it touches.
    signs = [np.array(s) for s in np.ndindex(2, 2, 2)]
    corner = lambda s, axis: (2 * s - 1) * np.where(np.arange(3) == axis, 2, 2 - bevel)
    for axis in range(3):
        for sign in (0, 1):
            normal = np.eye(3)[axis] * (2 * sign - 1)
            up = np.array([0, 0, -1.]) if axis == 1 else np.array([0, 1., 0])
            points = around([corner(s, axis) for s in signs if s[axis] == sign], normal)
            polygon(points, normal, [((p @ np.cross(up, normal) + 2) / 4, 1 - (p @ up + 2) / 4) for p in points])
        # The bevels between this face and the next one round.
        other = (axis + 1) % 3
        for i, j in np.ndindex(2, 2):
            normal = (np.eye(3)[axis] * (2 * i - 1) + np.eye(3)[other] * (2 * j - 1)) / 2 ** .5
            ends = [s for s in signs if s[axis] == i and s[other] == j]
            polygon(around([corner(s, k) for s in ends for k in (axis, other)], normal), normal, [(.006, .006)] * 4)
    for s in signs:
        normal = (2 * s - 1) / 3 ** .5
        polygon(around([corner(s, k) for k in range(3)], normal), normal, [(.006, .006)] * 3)
    folder = PROPS / "testing_block"
    (folder / "testing_block.obj").write_text("\n".join(lines + uvs + normals + polygons) + "\n", newline="\n")
    # Rows were drawn bottom up, so the light lands on the top edges.
    Image.fromarray(image).save(folder / "testing_block.png")
    print(f"testing_block: {sum(len(p.split()) - 3 for p in polygons)} triangles, {n}x{n} texture")


def bat():
    """The Bat item, an eight-sided club pointing up +Y with its grip at the origin, plus its inventory icon."""
    rng = np.random.default_rng(5)
    rings = np.array([(-.115, .026), (-.105, .036), (-.080, .036), (-.068, .022), (.13, .023), (.34, .036),
        (.54, .056), (.72, .063), (.775, .057), (.795, .038)])  # Height and radius, bottom to top.
    foot, tall, strip, sides = -.13, 120, 8, 8
    index = np.full((tall, strip * sides + 16), 6)  # Rows run bottom up until the end.
    height = (np.arange(tall) + .5) / DENSITY + foot
    for side in range(sides):
        column = index[:, side * strip:(side + 1) * strip]
        column += rng.choice([-1, 0, 0, 1])
        for _ in range(4):  # Grain.
            y, x = rng.integers(30, tall), rng.integers(0, strip)
            column[y:y + rng.integers(10, 34), x:x + rng.integers(1, 3)] += rng.choice([-1, 1])
    for _ in range(7):  # Dents, where it has hit things.
        y, x = rng.integers(82, 112), rng.integers(0, strip * sides - 4)
        index[y:y + rng.integers(2, 5), x:x + rng.integers(2, 5)] -= 2
    index[height > .75] += 1
    index[:, strip * sides:] = 6  # The two ends.
    ash = WOOD[2:4] + ["7d5a3c", "94703f", "b58d55", "cba56a", "dfbf86", "ecd3a2"]  # Paler than the crate it lies on.
    image = np.array([rgb(c) for c in ash], np.uint8)[np.clip(index - 1, 0, 7)]
    X, Y = np.meshgrid(np.arange(strip * sides), np.arange(tall))
    wrap = (height > -.066) & (height < .13)
    leather = np.array([rgb(c) for c in RUSTY], np.uint8)[np.where((X // 2 + Y) % 8 < 2, 1, np.where((X // 2 + Y) % 8 == 7, 4, 3))]
    image[wrap, :strip * sides] = leather[wrap]
    band = (height > .13) & (height < .155)
    image[band, :strip * sides] = rgb(STEEL[3])

    turn = (np.arange(sides + 1) + .5) * 2 * np.pi / sides
    around = np.stack([np.sin(turn), np.cos(turn)], 1) / np.cos(np.pi / sides)
    points, uvs, normals, polygons = [], [], [], []

    def polygon(corners, spots):
        normal = np.cross(corners[1] - corners[0], corners[2] - corners[0])
        i = len(points) + 1
        points.extend("v %.4f %.4f %.4f" % tuple(p) for p in corners)
        uvs.extend("vt %.6f %.6f" % (x / image.shape[1], y / tall) for x, y in spots)
        normals.append("vn %.4f %.4f %.4f" % tuple(normal / np.linalg.norm(normal)))
        polygons.append("f " + " ".join(f"{i + k}/{i + k}/{len(normals)}" for k in range(len(corners))))

    at = lambda ring, k: np.array([around[k, 0] * ring[1], ring[0], around[k, 1] * ring[1]])
    for low, high in zip(rings, rings[1:]):
        for k in range(sides):
            half = lambda ring: ring[1] * np.tan(np.pi / sides) * DENSITY
            middle, spot = (k + .5) * strip, lambda ring: (ring[0] - foot) * DENSITY
            polygon([at(low, k), at(low, k + 1), at(high, k + 1), at(high, k)],
                [(middle - half(low), spot(low)), (middle + half(low), spot(low)), (middle + half(high), spot(high)), (middle - half(high), spot(high))])
    for ring, order in ((rings[-1], range(sides)), (rings[0], range(sides)[::-1])):
        polygon([at(ring, k) for k in order], [(strip * sides + 8 + around[k, 0] * ring[1] * DENSITY, 30 + around[k, 1] * ring[1] * DENSITY) for k in order])
    folder = PROPS.parent / "items/bat"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "bat.obj").write_text("\n".join(points + uvs + normals + polygons) + "\n", newline="\n")
    Image.fromarray(image[::-1]).save(folder / "bat.png")

    # The icon is the same club seen from the side, leaning, and lit from the upper left.
    n = 64
    X, Y = np.meshgrid(np.arange(n) + .5 - n / 2, n / 2 - np.arange(n) - .5)
    along, across = (X + Y) / 2 ** .5 / 82 + .34, (X - Y) / 2 ** .5 / 82
    radius = np.interp(along, rings[:, 0], rings[:, 1] * 1.25, 0, 0)
    inside = abs(across) < radius
    rows = np.clip((along - foot) * DENSITY, 0, tall - 1).astype(int)
    slope = across / np.maximum(radius, 1e-6)
    lit = np.where(slope < -.35, 1.25, np.where(slope > .4, .7, 1.0))[..., None]
    colors = image[rows, np.clip((slope + 1) * 12, 0, 23).astype(int)] * lit
    icon = np.zeros((n, n, 4), np.uint8)
    icon[inside] = np.append(np.clip(colors, 0, 255), np.full((n, n, 1), 255), 2)[inside]
    near = np.zeros_like(inside)
    for axis, step in np.ndindex(2, 2):
        near |= np.roll(inside, 2 * step - 1, axis)
    icon[near & ~inside] = [*rgb(WOOD[0]), 255]
    Image.fromarray(icon).save(folder / "icon.png")
    print(f"bat: {sum(len(p.split()) - 3 for p in polygons)} triangles, {image.shape[1]}x{tall} texture")


if __name__ == "__main__":
    SPECIAL = {"graveyard_smoke": graveyard_smoke, "testing_block": testing_block, "bat": bat}
    for name in SPECIAL:
        if not sys.argv[1:] or name in sys.argv:
            SPECIAL[name]()
    for name in [n for n in sys.argv[1:] if n not in SPECIAL] if sys.argv[1:] else ["wall", "half_wall", "window", "door", "floor", "ramp", "box", "barrel",
            "stone_wall", "stone_half_wall", "stone_window", "stone_door", "stone_floor", "stone_ramp", "magic_floor", "magic_platform", "wrecking_ball", "wrecking_ball_swing", "balloon_rope", "balloon", "claymore", "claymore_legs", "magic_cannon_barrel", "pig_cannon", "pig_cannon_barrel", "old_stone_wall", "old_stone_door", "old_stone_floor", "old_stone_broken_wall", "rubble", "spikes", "loot_chest", "loot_chest_item", "common_loot_chest_item", "rare_loot_chest_item", "narrow_floor", "rotten_floor",
            "rotten_wall", "stone_narrow_floor", "barbed_wire", "ice_floor", "bouncy_pad", "fire_trap", "spike_trap", "spike_trap_points", "spinning_blade", "spinning_blade_edge", "axe_trap", "axe_trap_blade", "bear_trap", "bear_trap_jaw", "pyro_turret", "autocrossbow", "arrow", "hockey_launcher", "hockey_stick", "hockey_stick_item", "puck", "shortsword", "throwing_knife", "dart", "dartboard", "sledgehammer", "greatsword", "skateboard", "boxing_gloves", "boxing_glove", "super_punch_gloves", "super_punch_glove", "mystery_potion", "health_potion", "poison_potion", "infection_potion", "speed_potion", "ironskin_potion", "crossbow", "empty_crossbow", "flintlock", "empty_flintlock", "glock", "empty_glock", "uzi", "empty_uzi", "fal", "empty_fal", "m16", "empty_m16", "double_barrel", "empty_double_barrel", "spas_12", "empty_spas_12", "scar", "empty_scar", "awp", "empty_awp", "desert_eagle", "empty_desert_eagle", "longbow", "longbow_limb", "hunting_rifle", "hook", "held_grappler", "spring", "slingshot", "c4", "c4_trigger", "jetpack", "propane_jetpack", "saw", "saw_blade", "angel", "bomb", "grenade", "pig", "pig_body", "pig_head", "pig_leg", "pony", "pony_body", "pony_head", "pony_leg_upper", "pony_leg_lower", "pony_hind_upper", "pony_hind_lower", "pony_hoof", "rat_body", "rat_head", "rat_eyes", "rat_leg", "rat_box", "box_of_bones", "haunted_graveyard", "infested_graveyard", "wolf_pack", "wolf_body", "wolf_head", "wolf_leg_upper", "wolf_leg_lower", "wolf_hind_upper", "rat_grenade", "princess", "hanging_cage", "start_banner", "finish_banner", "dice_tray"]:
        DENSITY = 256 if name in ("rat_head", "rat_eyes", "wolf_head", "pony_head") else 128  # Its eyes are too small for a round shape or an X otherwise.
        if name in ("pig_head", "pony_head", "rat_head", "wolf_head"):  # The same picture with other eyes.
            animal = name.removesuffix("_head")
            for eyes in ("shut", "dead"):
                build(name, *globals()[name](eyes))
                (PROPS.parent / f"items/{animal}/{name}.png").replace(PROPS.parent / f"items/{animal}/{name}_{eyes}.png")
        build(name, *globals()[name]())
        if name in ("magic_floor", "magic_platform", "wrecking_ball", "magic_cannon_barrel"):
            rune_glow(name, name.removesuffix("_barrel"))
        if name == "skateboard":
            a, b = np.radians(-45), np.radians(145)
            lean = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
            item_icon(name, lean @ np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]]), 62, np.array([.112, .24, -.03]))
        if name in ("boxing_gloves", "super_punch_gloves"):
            with tempfile.TemporaryDirectory() as folder:  # Without the laces.
                parts, muddy, _, sheet = globals()[name](False)
                build(name, parts, muddy, Path(folder), sheet)
                item_icon(name, STANDING, 102, np.array([0, -.035, 0]), Path(folder))
        if name == "hockey_stick_item":
            a = np.radians(-40)
            lean = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
            item_icon(name, lean @ np.array([[0, 0, -1.0], [0, 1, 0], [1, 0, 0]]), 42, np.array([0, .4, -.07]), item="hockey_stick")
        if name in ("uzi", "fal", "m16", "double_barrel", "spas_12", "scar", "awp", "desert_eagle"):
            a = np.radians(-50)
            lean = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
            item_icon(name, lean @ np.array([[-1.0, 0, 0], [0, 1, 0], [0, 0, -1]]), *((142, np.array([.04, .06, 0])) if name == "uzi" else (66, np.array([.04, .225, 0])) if name == "fal" else (72, np.array([.03, .2, 0])) if name == "m16" else (80, np.array([.03, .12, 0])) if name == "double_barrel" else (74, np.array([.03, .17, 0])) if name == "spas_12" else (72, np.array([.03, .17, 0])) if name == "scar" else (57, np.array([.04, .27, 0])) if name == "awp" else (146, np.array([.047, .12, 0]))))
        if name == "rat_grenade":
            a, b = np.radians(-38), np.radians(-50)
            lean = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
            item_icon(name, lean @ np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]]), 92, np.array([0, .125, .06]))
        if name == "longbow":
            a = np.radians(40)
            lean = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
            with tempfile.TemporaryDirectory() as folder:
                build("whole_longbow", whole_longbow(), False, Path(folder), 512)
                item_icon("whole_longbow", lean, 42, np.array([.08, 0, 0]), Path(folder), name)
        if name == "wolf_body":
            b = np.radians(-65)
            with tempfile.TemporaryDirectory() as folder:
                build("whole_wolf", whole_wolf(), False, Path(folder), 1024)
                item_icon("whole_wolf", np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]]), 34, np.array([0, .47, -.08]), Path(folder), "wolf")
        if name == "pony_body":
            b = np.radians(62)
            with tempfile.TemporaryDirectory() as folder:
                build("whole_pony", whole_pony(), False, Path(folder), 2048)
                item_icon("whole_pony", np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]]), 37, np.array([0, .69, -.17]), Path(folder), "pony")
        if name == "infection_potion":
            a = np.radians(-14)
            item_icon(name, np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]), 240, np.array([0, .045, 0]))
        if name == "saw_blade":
            half_blades()
