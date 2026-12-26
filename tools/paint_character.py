"""Unwraps and paints the character for build_character.py, in the style of build_props.py.

Every polygon is projected straight along the axis it faces most, so pixels line up across the body
and sit level in the rest pose. Paint depends only on the spot in 3D and the body's form, so seams don't show.
Axes are Blender's: x to the character's right, y forward, z up, in metres.
"""
import numpy as np

DENSITY = 128  # Pixels per metre. Twice the props' density, so that a face has room for small features.
PAD = 2  # Spare painted pixels round each piece, so neighbours don't bleed in at a distance.
SHEET = 512
# Dark to light. Painting uses steps of a third between these, so that shading stays soft.
SKIN = ["5c382d", "754a3b", "8a5a47", "9b6852", "a9745c", "b57f65", "c0896d", "c99376", "d19c7f", "d9a789", "e0b294"]
CLOTH = ["1b100c", "2b1a13", "372117", "432a1d", "4f3122", "5b3a28", "68432e"]
BLOOD = np.array([176, 84, 66])  # Tints the knees, elbows, knuckles, nose and ears.
# The right half of the face, pixel by pixel, from the centre line out. The top row is FACE_TOP pixels up.
FACE = """
.....ccc.
...cbbbbc
.........
.........
....lllll
....vppv.
.....ii..
.........
.........
.........
.........
.........
.........
.........
.........
.........
mmmn.....
oo.......
"""
FACE_TOP = 221
FACE_COLORS = {"b": "5a3a2b", "c": "8f6250", "l": "56352a", "v": "d6c4b3", "p": "2e1c16", "i": "6e4a30",
    "m": "8a5245", "n": "a8705c", "o": "c08470"}  # Brow, lid, white, pupil, iris, lips.
SKIN_TONE, CLOTH_TONE = 7.0, 3.6  # Where on the palette a plain, upright patch lands.


def color(p, n, soft, cloth):
    """Paints pixels at p, on polygons facing n; soft is the same direction smoothed over the body.

    Works in palette steps, then rounds down. Everything here follows the body's form, and uses the
    distance from the centre line instead of x, so both sides match.
    """
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    at = np.stack([side, forward, z], 1)
    pixel = 1 / DENSITY
    fade = lambda x, low, high: np.clip((x - low) / (high - low), 0, 1)
    # A soft mark: strongest at distance 0, gone at about twice the width.
    mark = lambda distance, width: np.exp(-(distance / width)**2)
    within = lambda x, low, high, edge=.02: fade(x, low - edge, low + edge) * (1 - fade(x, high - edge, high + edge))
    spot = lambda x, y, height, size: mark(np.linalg.norm(at - [x, y, height], axis=1), size)
    front, back = fade(soft[:, 1], .1, .6), fade(-soft[:, 1], .1, .6)

    def along(start, end):
        """How far down a limb a pixel is, from 0 to 1, or far outside that when it's not on the limb."""
        start, end = np.array(start), np.array(end)
        t = (at - start) @ (end - start) / ((end - start) @ (end - start))
        away = np.linalg.norm(at - start - t[:, None] * (end - start), axis=1)
        return np.where(away < .12, t, 9)

    skin = 1.5 * soft[:, 2]  # Light from above.

    # Chest and stomach.
    trunk = front * (side < .2) * (z < 1.5)
    collar = z - 1.455 - .15 * side
    skin += trunk * within(side, .03, .14) * (.9 * mark(collar, .014) - .9 * mark(collar + .036, .018))
    skin += trunk * .8 * mark(np.hypot((side - .085) / 1.7, z - 1.375), .04)
    skin -= trunk * 1.5 * mark(side, .012) * within(z, 1.345, 1.43)
    skin -= trunk * 1.4 * mark(side, .010) * within(z, 1.0, 1.27)
    for low, high in ((1.10, 1.175), (1.175, 1.245)):
        skin -= trunk * 1.0 * mark(z - low - 2 * side**2, .009) * within(side, 0, .062, .012)
        skin += trunk * .6 * mark(np.hypot(side - .038, z - (low + high) / 2), .026)
    skin -= trunk * 1.0 * mark(z - 1.245 - 2 * side**2, .009) * within(side, 0, .062, .012)
    skin -= trunk * 1.0 * mark(side - .088 + 2.5 * (z - 1.17)**2, .014) * within(z, 1.03, 1.26)
    skin -= trunk * .9 * mark(z - .985 - (side - .08) * .9, .016) * within(side, .07, .135, .03)
    skin -= 3.0 * spot(0, .14, 1.06, .012)

    # Back.
    trunk = back * (side < .2) * (z < 1.5)
    blade = np.hypot((side - .085) / .055, (z - 1.375) / .075)
    skin -= trunk * 1.6 * mark(side, .012) * within(z, 1.0, 1.46)
    skin += trunk * .7 * mark(side - .035, .014) * within(z, 1.0, 1.22)
    skin += trunk * .7 * mark(blade, .7) - trunk * .9 * mark(blade - 1, .28) * fade(1.42 - z, 0, .06)
    skin -= trunk * .8 * mark(side - .06 - (z - 1.08) * .45, .022) * within(z, 1.08, 1.27)
    skin -= 1.6 * spot(.045, -.075, .995, .012)

    # Arms: under the shoulder muscle, over the biceps and triceps, inside the elbow, over the forearm.
    upper, lower = along((.236, -.022, 1.408), (.316, -.030, 1.166)), along((.316, -.030, 1.166), (.425, .049, .933))
    skin += .8 * mark(upper - .1, .22) - .9 * mark(upper - .45, .09)
    skin += (front + back) * .7 * mark(upper - .68, .13) - front * 1.0 * mark(upper - .98, .06)
    skin += .7 * mark(lower - .28, .16) - .6 * mark(lower - .9, .12)

    # Legs: thigh muscles above the kneecap, hollow of the knee, calves, shin and ankle.
    skin += front * (1.0 * spot(.112, .08, .605, .035) + .9 * spot(.172, .05, .62, .035))
    skin -= front * .8 * mark(side - .142, .010) * within(z, .60, .74, .04) * (z > .56)
    skin += 1.2 * spot(.142, .085, .535, .022) - 1.2 * spot(.142, .07, .485, .022) - .7 * spot(.142, .08, .575, .018)
    skin -= back * (.8 * mark(side - .115, .010) * within(z, .58, .74, .04) + 1.0 * spot(.147, -.075, .53, .03))
    skin += back * .7 * mark(np.abs(side - .152) - .028, .018) * within(z, .37, .46, .03)
    skin -= back * (.9 * mark(side - .152, .009) * within(z, .37, .47, .03) + .8 * mark(z - .325, .02) * (side > .05) * (side < .3))
    skin += front * .8 * mark(side - .155 - (.45 - z) * .06, .010) * within(z, .16, .43, .03)
    skin += .9 * spot(.213, -.06, .118, .016)
    for toe in (.166, .187, .207, .227):
        skin -= 1.6 * mark(side - toe, .007) * (soft[:, 2] > .2) * (z < .075) * fade(forward, .15, .175)

    # The face: shaded sockets, a lit brow, nose and cheekbones. FACE goes on top.
    face = (z > 1.56) * 1.0
    skin -= face * 1.0 * ((n[:, 2] < -.15) & (n[:, 1] > .35) & (z > 1.64))
    skin += face * front * (.7 * mark(z - 1.715, .012) + .8 * mark(side, .012) * within(z, 1.65, 1.70, .008))
    skin += face * front * .6 * spot(.055, .07, 1.645, .02)
    skin -= 1.2 * (n[:, 2] < -.6) * (z > 1.45) + 1.6 * spot(.094, -.003, 1.667, .013)

    # Boxers: a stitched waistband and hem, seams down the front and sides, soft folds from the hips.
    stitch = np.mod(np.floor(at * DENSITY + .5).sum(1), 3) > 0
    on = lambda distance: np.abs(distance) < pixel / 2
    weave = .8 * soft[:, 2] + 1.0 * (z > .930) - 1.2 * on(z - .926) - .9 * (on(z - .944) & ~stitch)
    weave -= 1.0 * (on(z - .800) & stitch) + .8 * (z < .785)
    weave -= (z < .926) * (.9 * front * on(side) + .9 * (on(forward) & (side > .14)))
    for low, slope in ((.848, .35), (.876, .25)):
        weave -= front * .8 * mark(z - low - side * slope, .007) * within(side, .04, .13, .03)
    weave -= back * 1.0 * mark(side, .012) * (z < .92)

    tone = np.where(cloth, CLOTH_TONE + weave, SKIN_TONE + 1.35 * skin)
    tone = np.floor(tone * 3) / 3

    def pick(ramp):
        colors = np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in ramp])
        return np.stack([np.interp(tone, np.arange(len(ramp)), colors[:, i]) for i in range(3)], 1).round()

    blood = np.max([spot(.142, .08, .53, .035), .8 * spot(.32, -.07, 1.165, .035), spot(.47, .09, .82, .03), spot(0, .12, 1.65, .018),
        face * (side > .0895) * (z < 1.72), 1.6 * front * spot(.10, .135, 1.365, .014)], 0)
    blood = (np.floor(np.clip(blood, 0, 1) * 4) / 4 * .3)[:, None]
    result = np.where(cloth[:, None], pick(CLOTH), pick(SKIN) * (1 - blood) + BLOOD * blood)
    column, row = np.floor(side * DENSITY + .5), np.floor(z * DENSITY + .5)
    for down, line in enumerate(FACE.split()):
        for across, key in enumerate(line):
            if key != ".":
                here = (n[:, 1] > .35) & (column == across) & (row == FACE_TOP - down)
                result[here] = [int(FACE_COLORS[key][i:i + 2], 16) for i in (0, 2, 4)]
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
    soft = np.zeros_like(points)
    for f, n in zip(polygons, normals):
        soft[list(f)] += n
    soft /= np.linalg.norm(soft, axis=1, keepdims=True)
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
        spot, way, smooth, stuff = np.zeros((w * h, 3)), np.zeros((w * h, 3)), np.zeros((w * h, 3)), np.zeros(w * h, bool)
        nearest = np.full(w * h, np.inf)
        for i in piece:
            corners = points[list(polygons[i])]
            for k in range(1, len(corners) - 1):
                weights, far = closest(pixels, *flat[i][[0, k, k + 1]])
                closer = far < nearest
                nearest[closer] = far[closer]
                spot[closer] = weights[closer] @ corners[[0, k, k + 1]]
                smooth[closer] = weights[closer] @ soft[list(polygons[i])][[0, k, k + 1]]
                way[closer], stuff[closer] = normals[i], cloth[i]
        painted.append((piece, flat, low, color(spot, way, smooth, stuff).reshape(h, w, 3)))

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
