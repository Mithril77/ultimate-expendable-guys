"""Unwraps and paints the character for build_character.py, in the style of build_props.py.

Every polygon is projected straight along the axis it faces most, so pixels line up across the body
and sit level in the rest pose. Paint depends only on the spot in 3D and the body's form, so seams don't show.
Axes are Blender's: x to the character's right, y forward, z up, in metres.
"""
import numpy as np

DENSITY = 128  # Pixels per metre, the same for everything in the game.
PAD = 2  # Spare painted pixels round each piece, so neighbours don't bleed in at a distance.
SHEET = 512
# Dark to light. Few and flat, so that shading has hard edges.
SKIN = ["633a31", "865545", "a77158", "bf896c", "cd9b7c"]
CLOTH = ["1b100c", "2d1c15", "432a1e", "5a3a28", "744c34"]
BLOOD = np.array([176, 84, 66])  # Tints the knees, knuckles and nose.
# The right half of the face, pixel by pixel, from the centre line out. The top row is FACE_TOP pixels up.
FACE = """
...ddddd.
...wkpkw.
....iiiw.
.........
.........
.........
.........
.........
.........
.........
.........
mmmn.....
"""
FACE_TOP = 216
FACE_COLORS = {"d": "33201d", "w": "d0c4bd", "k": "2c5575", "p": "16202e", "i": "467c9c", "m": "6e3b3a", "n": "935a4c"}  # Lashes, white, iris in shade, pupil, iris, mouth.
SKIN_TONE, CLOTH_TONE = 3.5, 2.5  # Where on the palette a plain, upright patch lands.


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

    def shape(u, v, *corners):
        """True inside a flat outline."""
        inside = np.zeros(len(u), bool)
        for (a, b), (c, d) in zip(corners, corners[1:] + corners[:1]):
            crosses = (b > v) != (d > v)
            inside ^= crosses & (u < (c - a) * (v - b) / (d - b if d != b else 1) + a)
        return inside

    def stroke(u, v, width, *path):
        """True along a line, widest in the middle."""
        near = np.zeros(len(u), bool)
        for i, (a, b) in enumerate(zip(path, path[1:])):
            a, b = np.array(a), np.array(b)
            t = np.clip(((u - a[0]) * (b - a)[0] + (v - a[1]) * (b - a)[1]) / ((b - a) @ (b - a)), 0, 1)
            done = (i + t) / (len(path) - 1)
            near |= np.hypot(u - a[0] - t * (b - a)[0], v - a[1] - t * (b - a)[1]) < width * (.55 + .45 * np.sin(np.pi * done)) / 2
        return near

    def limb(start, end):
        """How far down a limb a pixel is, 0 to 1, and how far round it: towards the front and the outside."""
        start, end = np.array(start), np.array(end)
        t = (at - start) @ (end - start) / ((end - start) @ (end - start))
        out = at - start - t[:, None] * (end - start)
        away = np.linalg.norm(out, axis=1)
        return np.where(away < .125, t, 9), out[:, 1] / away, out[:, 0] / away

    # Light and dark each move a pixel one step along the palette, whatever overlaps.
    light, dark = (soft[:, 2] > .55) & (z < 1.56), (soft[:, 2] < -.5) & (z < 1.5)
    trunk = (side < .21) & (z < 1.5) & (z > .96)
    front, back = soft[:, 1] > .25, soft[:, 1] < -.25

    # Chest: collarbones, the upper chest catching light, the groove beside the shoulder, shade below.
    here = trunk & front
    light |= here & shape(side, z, (.022, 1.462), (.13, 1.484), (.135, 1.474), (.024, 1.450))
    light |= here & shape(side, z, (.014, 1.372), (.030, 1.408), (.090, 1.428), (.135, 1.412), (.128, 1.385), (.070, 1.366))
    dark |= here & (stroke(side, z, .013, (.150, 1.462), (.168, 1.425), (.178, 1.375), (.165, 1.335)) | stroke(side, z, .014, (0, 1.425), (0, 1.335)))
    dark |= here & shape(side, z, (0, 1.334), (.130, 1.326), (.172, 1.316), (.150, 1.290), (.080, 1.300), (.020, 1.306), (0, 1.296))
    # Stomach: the arch of the ribs, the abs as lit blocks, the muscles over the ribs, the hip lines.
    dark |= here & stroke(side, z, .012, (.022, 1.288), (.066, 1.256), (.088, 1.200), (.090, 1.150))
    dark |= here & stroke(side, z, .011, (0, 1.290), (0, 1.045))
    for low, high, wide in ((1.190, 1.246, .056), (1.128, 1.180, .066), (1.050, 1.118, .062)):
        light |= here & shape(side, z, (.012, high - .004), (wide - .012, high), (wide, high - .014), (wide - .004, low + .010), (wide - .018, low), (.012, low + .004))
    for row in (1.262, 1.228):
        dark |= here & stroke(side, z, .014, (.158, row + .012), (.120, row - .010))
    dark |= here & (stroke(side, z, .013, (.142, 1.045), (.112, 1.005), (.072, .965)))
    navel = here & (np.hypot(side, z - 1.066) < .011)
    dark, light = dark | navel, light & ~navel

    # Back: the spine, shoulder blades, the V of the back muscles and the columns beside the spine.
    here = trunk & back
    dark |= here & (stroke(side, z, .016, (0, 1.47), (0, 1.0)) | stroke(side, z, .013, (.062, 1.440), (.070, 1.380), (.092, 1.335), (.140, 1.318)))
    dark |= here & (stroke(side, z, .013, (.150, 1.235), (.118, 1.165), (.070, 1.100)))
    light |= here & shape(side, z, (.082, 1.425), (.130, 1.420), (.142, 1.370), (.105, 1.348), (.084, 1.380))
    light |= here & shape(side, z, (.070, 1.300), (.135, 1.292), (.138, 1.245), (.108, 1.190), (.078, 1.235))
    light |= here & shape(side, z, (.016, 1.130), (.034, 1.120), (.040, 1.030), (.018, 1.010))

    # Arms: the shoulder's cap ends in a point on the outside; biceps in front, triceps behind.
    t, f, o = limb((.236, -.022, 1.408), (.316, -.030, 1.166))
    cap = .52 - .30 * np.abs(f)
    dark |= (o > -.2) & (t > cap) & (t < cap + .055)
    light |= (o > -.3) & (t > -.35) & (t < cap - .20)
    light |= (f > .45) & (t > .50) & (t < .80) & (np.abs(o - .1) < .45)
    light |= (f < -.45) & (t > .36) & (t < .68) & (o > -.3)
    t, f, o = limb((.316, -.030, 1.166), (.425, .049, .933))
    light |= (o > .1) & (f > -.25) & (t > .06) & (t < .44 - .15 * np.abs(f - .3))

    # Thighs: a long muscle down the middle, a teardrop each side of the knee, higher on the outside.
    t, f, o = limb((.110, .004, .860), (.141, .004, .505))
    here = (f > .15) & (z < .80)
    light |= here & shape(o, t, (-.30, .20), (.30, .20), (.34, .45), (.12, .68), (-.10, .68), (-.34, .45))
    light |= here & (shape(o, t, (-.80, .66), (-.50, .64), (-.32, .80), (-.42, .90), (-.72, .86)) | shape(o, t, (.52, .58), (.80, .58), (.72, .78), (.42, .82)))
    dark |= (f < -.1) & (z < .80) & shape(o, t, (.05, .74), (.40, .98), (.05, 1.06), (-.35, .98))
    # The kneecap, with shade under it.
    light |= (forward > .03) & shape(side, z, (.126, .545), (.158, .545), (.160, .520), (.142, .508), (.126, .520))
    dark |= (forward > .02) & shape(side, z, (.122, .508), (.142, .500), (.164, .508), (.156, .482), (.130, .482))
    # Calves: two heads ending unevenly, the shin's edge, and the tendon above the heel.
    t, f, o = limb((.141, .004, .505), (.172, -.050, .110))
    behind = f < -.15
    light |= behind & (shape(o, t, (-.70, .10), (-.12, .08), (-.10, .36), (-.40, .42), (-.72, .34)) | shape(o, t, (.12, .08), (.70, .10), (.70, .28), (.38, .36), (.10, .30)))
    dark |= behind & (stroke(o, t, .07, (-.80, .38), (-.42, .47), (-.06, .40), (.06, .35), (.42, .41), (.80, .32)))
    light |= behind & (np.abs(o) < .22) & (t > .62) & (t < .95)
    light |= (f > .2) & (np.abs(o + .22) < .13) & (t > .12) & (t < .85)
    light |= np.linalg.norm(at - [.213, -.06, .118], axis=1) < .014
    for toe in (.166, .187, .207, .227):
        dark |= (np.abs(side - toe) < .006) & (soft[:, 2] > .2) & (z < .075) & (forward > .165)

    # The head: shade between brow and nose, and under the lip, nose and chin. FACE goes on top.
    here = (z > 1.56) & (n[:, 1] > .35)
    dark |= here & (shape(side, z, (.012, 1.700), (.024, 1.700), (.018, 1.684), (.014, 1.676)) | (side < .014) & (np.abs(z - 1.584) < .005))
    dark |= (n[:, 2] < -.6) & (z > 1.45)
    # The hollow of the ear, inside its rim.
    dark |= (side > .085) & (n[:, 0] * np.sign(p[:, 0]) > .5) & shape(forward, z, (.004, 1.684), (-.010, 1.693), (-.021, 1.684), (-.018, 1.668), (-.008, 1.655), (.002, 1.662))
    skin = 1.0 * light - 1.0 * dark - 1.0 * (dark & (n[:, 2] < -.6))

    # Boxers: a stitched waistband and hem, seams down the front and sides, soft folds from the hips.
    front, back = fade(soft[:, 1], .1, .6), fade(-soft[:, 1], .1, .6)
    stitch = np.mod(np.floor(at * DENSITY + .5).sum(1), 3) > 0
    on = lambda distance: np.abs(distance) < pixel / 2
    weave = .8 * soft[:, 2] + 1.0 * (z > .930) - 1.2 * on(z - .926) - .9 * (on(z - .944) & ~stitch)
    weave -= 1.0 * (on(z - .800) & stitch) + .8 * (z < .785)
    weave -= (z < .926) * (.9 * front * on(side) + .9 * (on(forward) & (side > .14)))
    for low, slope in ((.848, .35), (.876, .25)):
        weave -= front * .8 * mark(z - low - side * slope, .007) * within(side, .04, .13, .03)
    weave -= back * 1.0 * mark(side, .012) * (z < .92)

    tone = np.where(cloth, CLOTH_TONE + .8 * weave, SKIN_TONE + skin)
    pick = lambda ramp: np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in ramp])[np.clip(tone, 0, len(ramp) - 1).astype(int)]
    blood = np.max([spot(.142, .08, .53, .035), spot(.47, .09, .82, .03), spot(0, .12, 1.641, .018)], 0)
    nipple = (soft[:, 1] > .25) & (np.hypot(side - .122, z - 1.365) < .0155)
    blood = np.where(nipple, .36, (blood > .45) * .22)[:, None]
    result = np.where(cloth[:, None], pick(CLOTH), pick(SKIN) * (1 - blood) + BLOOD * blood)
    column, row = np.floor(side * DENSITY + .5), np.floor(z * DENSITY + .5)
    for down, line in enumerate(FACE.split()):
        for across, key in enumerate(line):
            if key != ".":
                here = (n[:, 1] > .35) & (column == across) & (row == FACE_TOP - down)
                result[here] = [int(FACE_COLORS[key][i:i + 2], 16) for i in (0, 2, 4)]
    return result


def see_through(draw, bare=lambda: SKIN):
    """What draw() paints over the skin, with how much it covers as a fourth channel. bare() draws only the skin.

    Drawn once on black skin and once on white: the more the two differ, the more skin shows."""
    own, runs = (SKIN[:], BLOOD.copy()), []
    for level in (0, 255):
        SKIN[:], BLOOD[:] = [f"{level:02x}" * 3] * len(SKIN), level
        sheet = draw().astype(float)
        runs.append((sheet, np.full_like(sheet, level) if (skin := bare()) is SKIN else skin.astype(float)))
    SKIN[:], BLOOD[:] = own
    (black, black_bare), (white, white_bare) = runs
    range_ = (white_bare - black_bare).mean(2, keepdims=True)
    cover = 1 - (white - black).mean(2, keepdims=True) / np.maximum(range_, 1)
    same = (np.abs(black - black_bare).max(2) < 2) & (np.abs(white - white_bare).max(2) < 2)
    cover = np.where(same[..., None], 0, np.clip(cover, 0, 1))
    color = (black - (1 - cover) * black_bare) / np.maximum(cover, 1e-6)
    return np.round(np.dstack([np.where(cover > 0, np.clip(color, 0, 255), 0), cover * 255])).astype(np.uint8)


def eye_marks(irises):
    """What to paint when the eyes are closed or dead, given which pixels are irises: see skin.gdshaderinc."""
    marks = np.zeros((*irises.shape, 3), np.uint8)
    rows, columns = np.where(irises)
    middle, top = (columns.min() + columns.max()) / 2, rows.min()
    for side in (columns < middle, columns > middle):
        eye = (columns[side].min() + columns[side].max()) // 2
        marks[top - 1:top + 2, eye - 2:eye + 3, 0] = 255
        marks[top + 1, eye - 1:eye + 2, 1] = 255
        marks[top, [eye - 2, eye + 2], 1] = 255
        for down, across in np.ndindex(7, 7):  # Just below the eyebrow.
            if abs(abs(down - 3) - abs(across - 3)) < 2:
                marks[top - 2 + down, eye - 3 + across, 2] = 255
    return marks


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


def unwrap(points, polygons, cloth, paint=color, width=SHEET, atlas=None):
    """Paint from the bottom up, packing new UVs or using an exported mesh's UVs and texture size."""
    points = np.array(points)
    by_polygon = getattr(paint, "by_polygon", False)  # paint gets the number of the polygon, and not whether it is cloth.
    fixed, size = atlas if atlas is not None else (None, None)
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
    for edge, pair in at_edge.items():
        if len(pair) != 2:
            continue
        i, j = pair
        if fixed is None:
            joins = facing[i] == facing[j] and cloth[i] == cloth[j]
        else:
            joins = all(np.allclose(fixed[i][polygons[i].index(v)], fixed[j][polygons[j].index(v)]) for v in edge)
        if joins:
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
        if fixed is None:
            flat = {i: points[list(polygons[i])][:, axes] * DENSITY + .5 for i in piece}
        else:
            flat = {i: np.round(fixed[i] * size, 4) for i in piece}
        low = np.floor(np.min([q.min(0) for q in flat.values()], 0)) - PAD
        high = np.ceil(np.max([q.max(0) for q in flat.values()], 0)) + PAD
        if fixed is not None:
            low, high = np.maximum(low, 0), np.minimum(high, size)
        w, h = (high - low).astype(int)
        pixels = np.stack(np.meshgrid(np.arange(w) + .5, np.arange(h) + .5), -1).reshape(-1, 2) + low
        spot, way, smooth, stuff = np.zeros((w * h, 3)), np.zeros((w * h, 3)), np.zeros((w * h, 3)), np.zeros(w * h, int if by_polygon else bool)
        nearest = np.full(w * h, np.inf)
        for i in piece:
            corners = points[list(polygons[i])]
            for k in range(1, len(corners) - 1):
                weights, far = closest(pixels, *flat[i][[0, k, k + 1]])
                closer = far < nearest
                nearest[closer] = far[closer]
                spot[closer] = weights[closer] @ corners[[0, k, k + 1]]
                smooth[closer] = weights[closer] @ soft[list(polygons[i])][[0, k, k + 1]]
                way[closer], stuff[closer] = normals[i], i if by_polygon else cloth[i]
        painted.append((piece, flat, low, paint(spot, way, smooth, stuff).reshape(h, w, 3)))

    if fixed is not None:
        width, tall = size
        sheet = np.zeros((tall, width, 3), np.uint8)
        for _, _, low, image in painted:
            x, y = low.astype(int)
            h, w = image.shape[:2]
            sheet[y:y + h, x:x + w] = image
        return sheet, fixed

    # Pack the pieces in rows, tallest first.
    x = y = row = 0
    spots = []
    painted.sort(key=lambda item: -item[3].shape[0])
    for *_, image in painted:
        h, w = image.shape[:2]
        if x + w > width:
            x, y, row = 0, y + row, 0
        spots.append((x, y))
        x, row = x + w, max(row, h)
    tall = -(-(y + row) // 4) * 4
    sheet, uvs = np.zeros((tall, width, 3), np.uint8), [None] * len(polygons)
    for (piece, flat, low, image), corner in zip(painted, spots):
        sheet[corner[1]:corner[1] + image.shape[0], corner[0]:corner[0] + image.shape[1]] = image
        for i in piece:
            uvs[i] = (flat[i] - low + corner) / [width, tall]
    print(f"texture: {width}x{tall}")
    return sheet, uvs
