"""Unwraps and paints the character for build_character.py, in the style of build_props.py.

Every polygon is projected straight along the axis it faces most, so pixels line up across the body
and sit level in the rest pose. Paint depends only on the spot in 3D, so seams don't show.
Axes are Blender's: x to the character's right, y forward, z up, in metres.
"""
import numpy as np

DENSITY = 64  # Pixels per metre, the same for everything in the game.
PAD = 2  # Spare painted pixels round each piece, so neighbours don't bleed in at a distance.
SHEET = 256
# Dark to light. Mud is from the wood's palette, so characters and props sit together.
SKIN = ["4d2e27", "6c4336", "8f5d49", "ab755b", "c28c6e", "cf9d7e", "dbae8f"]
FLUSH = ["4b2a24", "6b3e33", "8e5546", "a96a55", "c07f66", "cc9076", "d8a288"]
CLOTH = ["1b100c", "2b1a13", "3d251a", "523323", "68432e", "7d553c"]
MUD = ["271c19", "3a2a24", "4e3a30", "654c3c", "7d604a", "96775b", "96775b"]
SKIN_TONE, CLOTH_TONE = 4.5, 3.4  # Where on the palette a plain, lit patch lands.


def noise(cells, seed):
    """A fixed random number from 0 to 1 for each whole-numbered spot."""
    return np.modf(np.abs(np.sin(cells @ [12.9898, 78.233, 37.719] + seed * 9.17) * 43758.5453))[0]


def blotches(spots, size, seed):
    """Smooth noise from 0 to 1, in patches about this many pixels across."""
    low, part = np.floor(spots / size), np.modf(spots / size)[0]
    part = np.where(part < 0, part + 1, part)
    part = part * part * (3 - 2 * part)
    total = 0
    for corner in np.ndindex(2, 2, 2):
        share = np.prod(np.where(corner, part, 1 - part), -1)
        total = total + share * noise(low + corner, seed)
    return total


def color(p, n, cloth):
    """Paints pixels at p, on surfaces facing n. Works in palette steps, then rounds down."""
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    spots = np.floor(p * DENSITY + .5)
    near = lambda x, y, height, size: np.linalg.norm(np.stack([side - x, forward - y, z - height], 1), axis=1) < size
    front, back, pixel = n[:, 1] > .35, n[:, 1] < -.35, 1 / DENSITY
    middle = side < pixel / 2

    # Soft light from above, and a few flat patches one step lighter or darker, with rough edges.
    tone = np.where(cloth, CLOTH_TONE, SKIN_TONE) + .55 * n[:, 2]
    patch = blotches(spots, 9, 2) + .2 * blotches(spots, 3, 4) - .1
    tone += np.where(patch > .72, .55, 0) - np.where(patch < .27, .55, 0)

    on = lambda distance, pixels=1: np.abs(distance) < pixels * pixel / 2
    body = ~cloth & (side < .19)
    collar = z - 1.452 - .15 * side
    rows = np.min([np.abs(z - row - 2 * side**2) for row in (1.10, 1.175, 1.245)], 0)
    blade = side - .105 - (1.42 - z) * .15
    for spot, change in (
            # Front: collarbones, chest, stomach and ribs.
            (front & body & on(collar, 2) & (side > .025) & (side < .14), .7),
            (front & body & on(collar + 2 * pixel, 2) & (side > .025) & (side < .13), -.6),
            (front & middle & (z > 1.35) & (z < 1.44), -1.1),
            (front & on(side, 3) & (z > 1.345) & (z < 1.40), -.5),
            (front & body & (z > 1.275) & (z < 1.315), -.8),
            (front & middle & (z > .98) & (z < 1.29), -1.1),
            (front & (side > pixel) & (side < .068) & (rows < pixel / 2), -.6),
            (front & on(side - .092 + 3 * (z - 1.18)**2) & (z > 1.12) & (z < 1.27), -.6),
            (front & (side > .10) & (side < .145) & (np.mod(z - side * .6, 6 * pixel) < pixel) & (z > 1.15) & (z < 1.26), -.7),
            (front & middle & on(z - 1.06, 3), -1.0),
            # Back: spine, shoulder blades and the two dimples above the boxers.
            (back & middle & (z > .98) & (z < 1.48), -1.1),
            (back & on(side, 3) & (z > 1.05) & (z < 1.20), -.5),
            (back & on(blade) & (z > 1.28) & (z < 1.42), -1.0),
            (back & on(blade + 2 * pixel, 3) & (z > 1.31) & (z < 1.42), .5),
            (back & on(z - 1.275 + (side - .09) * .5) & (side > .06) & (side < .125), -1.0),
            (back & on(side - .045, 2) & on(z - .995, 2), -1.0),
            # Limbs: kneecaps, and gaps between the toes.
            (near(.14, .08, .54, .022), .6),
            (near(.14, .08, .487, .02), -.7),
            ((forward > .165) & (z < .075) & (n[:, 2] > .3) & (np.min([np.abs(side - x) for x in (.166, .187, .207, .227)], 0) < pixel / 2), -1.4)):
        tone[spot & ~cloth] += change

    # The face: shaded sockets with nothing in them, a lit nose and brow, a shadow under the chin.
    face = z > 1.56
    socket = face & front & (n[:, 2] < -.15) & (z > 1.64)
    tone[socket] -= 1.0
    tone[face & front & ~socket & (side < .06) & on(z - 1.712, 2)] += .5
    tone[face & front & (side < .014) & (z > 1.645) & (z < 1.70)] += .5
    tone[(n[:, 2] < -.6) & (z > 1.45)] -= 1.0
    tone[near(.094, -.003, 1.667, .014)] -= 1.0

    # Cloth: a stitched waistband and hem, seams down the front and sides, creases at the hips.
    stitch = np.mod(spots.sum(1), 3) > 0
    tone[cloth & (z > .930)] += .9
    tone[cloth & on(z - .926)] -= 1.1
    tone[cloth & on(z - .944) & ~stitch] -= .8
    tone[cloth & on(z - .800) & stitch] -= 1.0
    tone[cloth & (z < .785)] -= .8
    tone[cloth & (z < .926) & (front & middle | on(forward) & (side > .14))] -= .8
    for low, high in ((.845, .35), (.868, .22)):
        tone[cloth & front & on(z - low - side * high) & (side > .03) & (blotches(spots, 4, 6) > .4)] -= .8

    nipple = front & near(.10, .13, 1.365, .014)
    flush = (near(.14, .08, .53, .042) | near(.32, -.07, 1.165, .045) | near(.47, .09, .82, .04)
             | near(0, .12, 1.65, .02) | (face & (side > .0895) & (z < 1.72)) | nipple) & ~cloth
    tone[nipple & ~cloth] = 3.5

    # Dust on the feet, thinning out in a ragged edge.
    top = .005 + .045 * blotches(spots * [1, 1, 0], 3, 3)
    muddy = (z < top) | (z < top + .03) & (blotches(spots, 2, 7) < .2)

    pick = lambda ramp: np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in ramp])[np.clip(tone, 0, len(ramp) - 1).astype(int)]
    result = pick(SKIN)
    for mask, ramp in ((flush, FLUSH), (muddy, MUD), (cloth, CLOTH)):
        result = np.where(mask[:, None], pick(ramp), result)
    return result


def closest(p, a, b, c):
    """The barycentric weights of the point of each flat triangle nearest to p, and how far it is."""
    ab, ac, ap = b - a, c - a, p - a
    area = ab[0] * ac[1] - ab[1] * ac[0]
    if abs(area) < 1e-12:
        return np.tile([1.0, 0, 0], (len(p), 1)), np.full(len(p), np.inf)
    v = (ap[:, 0] * ac[1] - ap[:, 1] * ac[0]) / area
    w = (ab[0] * ap[:, 1] - ab[1] * ap[:, 0]) / area
    best = np.stack([1 - v - w, v, w], 1)
    outside = (best < 0).any(1)
    far = np.where(outside, np.inf, 0.0)
    for i, (s, e) in enumerate(((a, b), (b, c), (c, a))):
        t = np.clip((p - s) @ (e - s) / max((e - s) @ (e - s), 1e-12), 0, 1)
        distance = np.linalg.norm(s + t[:, None] * (e - s) - p, axis=1)
        closer = outside & (distance < far)
        edge = np.zeros((len(p), 3))
        edge[:, i], edge[:, (i + 1) % 3] = 1 - t, t
        best[closer], far[closer] = edge[closer], distance[closer]
    return best, far


def unwrap(points, polygons, cloth):
    """Returns the texture as rows from the bottom up, and each polygon's corners on it from 0 to 1."""
    points = np.array(points)
    normals = []
    for f in polygons:
        q = points[list(f)]
        n = np.cross(q, np.roll(q, -1, 0)).sum(0)
        normals.append(n / np.linalg.norm(n))
    facing = [(int(np.argmax(np.abs(n))), n[np.argmax(np.abs(n))] > 0) for n in normals]

    # Pieces are joined polygons that face the same way and are made of the same stuff.
    at_edge = {}
    for i, f in enumerate(polygons):
        for a, b in zip(f, f[1:] + f[:1]):
            at_edge.setdefault((min(a, b), max(a, b)), []).append(i)
    joined = {i: set() for i in range(len(polygons))}
    for i, j in (pair for pair in at_edge.values() if len(pair) == 2):
        if facing[i] == facing[j] and cloth[i] == cloth[j]:
            joined[i].add(j)
            joined[j].add(i)
    pieces, left = [], set(joined)
    while left:
        piece, queue = [], [left.pop()]
        while queue:
            piece.append(queue.pop())
            queue += joined[piece[-1]] & left
            left -= joined[piece[-1]]
        pieces.append(sorted(piece))

    painted = []
    for piece in pieces:
        axes = [k for k in range(3) if k != facing[piece[0]][0]]
        # Half a pixel over, so the body's centre line runs down the middle of a pixel.
        flat = {i: points[list(polygons[i])][:, axes] * DENSITY + .5 for i in piece}
        low = np.floor(np.min([q.min(0) for q in flat.values()], 0)) - PAD
        w, h = (np.ceil(np.max([q.max(0) for q in flat.values()], 0)) + PAD - low).astype(int)
        pixels = np.stack(np.meshgrid(np.arange(w) + .5, np.arange(h) + .5), -1).reshape(-1, 2) + low
        spot, way, stuff = np.zeros((w * h, 3)), np.zeros((w * h, 3)), np.zeros(w * h, bool)
        nearest = np.full(w * h, np.inf)
        for i in piece:
            corners = points[list(polygons[i])]
            for k in range(1, len(corners) - 1):
                weights, far = closest(pixels, *flat[i][[0, k, k + 1]])
                closer = far < nearest
                nearest[closer] = far[closer]
                spot[closer] = weights[closer] @ corners[[0, k, k + 1]]
                way[closer], stuff[closer] = normals[i], cloth[i]
        painted.append((piece, flat, low, color(spot, way, stuff).reshape(h, w, 3)))

    # Pack the pieces in rows, tallest first.
    x = y = row = 0
    spots = []
    painted.sort(key=lambda item: -item[3].shape[0])
    for *_, image in painted:
        h, w = image.shape[:2]
        if x + w > SHEET:
            x, y, row = 0, y + row, 0
        spots.append((x, y))
        x, row = x + w, max(row, h)
    tall = -(-(y + row) // 4) * 4
    sheet, uvs = np.zeros((tall, SHEET, 3), np.uint8), [None] * len(polygons)
    for (piece, flat, low, image), corner in zip(painted, spots):
        sheet[corner[1]:corner[1] + image.shape[0], corner[0]:corner[0] + image.shape[1]] = image
        for i in piece:
            uvs[i] = (flat[i] - low + corner) / [SHEET, tall]
    print(f"texture: {SHEET}x{tall}")
    return sheet, uvs
