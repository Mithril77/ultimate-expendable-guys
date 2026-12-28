"""Builds the Princess, content/items/princess: her body, a fuller version of the female one with a face of its own, her gown and her hat.

Run after editing, or after changing the female body: python tools/build_princess.py [body] [gown] [hat] [dyes]
Her hair is one of the female cosmetics. PrincessModel puts it all together.
"""
import math
import sys

import build_cosmetics_female as hers  # First: it reshapes the body, and brings the rest.
import numpy as np
from PIL import Image
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d

cosmetics, female, body = hers.cosmetics, hers.female, hers.body
Cloth = hers.Cloth
OUT = cosmetics.COSMETICS.parent / "items" / "princess"
cosmetics.COSMETICS = OUT
DENSITY = cosmetics.DENSITY
body.OUT = OUT / "princess.glb"  # Even the clothes build the body, which saves its eyes next to this.

# --- Body ----------------------------------------------------------------------------
for name, i in body.points.items():
    if name.startswith("bust") and name != "bust_top":
        x, y, z = female.upright_verts[i]
        ring = 3 if name == "bust_middle" else int(name[4])
        grow = (.05, .19, .22, .22)[ring]
        away = max(y - .062, 0)
        move = Vector((max((x - .060) * grow, .004 - x), away * (.05, .29, .35, .37)[ring], (z - 1.254) * grow - (.002, .005, .007, .007)[ring]))
        for verts in (female.upright_verts, female.verts):
            verts[i] = verts[i] + move

# As in build_character_female.py. Big empty eyes, worried eyebrows, a small unhappy mouth and a lot of blush.
female.FACE_TOP = 205
female.FACE = """
...hh.....
.....hh...
.......h..
....sss...
...slllss.
...lkkkll.
...wkpkw..
...wiiiw..
....www...
.....BBBB.
....BBbbBB
....BBbbBB
.....BBBB.
..........
MM........
QQM.......
"""
female.COLORS = female.COLORS | {"h": "7a5230", "s": "c98a94", "l": "2a1a18", "b": "d46a68", "B": "cf7c70", "M": "c04a66", "Q": "dd6f88"}


def shift(result, p, n, soft, cloth):
    """A linen shift under the gown, so nothing shows if a hard bend opens it."""
    side, z = np.abs(p[:, 0]), p[:, 2]
    linen = (z > .80) & (z < 1.245)
    return np.where(linen[:, None], female.garment_pick(CREAM[:3], 1 + soft[:, 2]), result)


def build_body():
    body.verts = female.verts
    female.GARMENT = shift
    whole = female.paint

    def paint(p, n, soft, cloth):
        result = whole(p, n, soft, cloth)
        q = female.upright(p)
        column, row = np.floor(q[:, 0] * DENSITY + .5), np.floor(q[:, 2] * DENSITY + .5)
        result[(n[:, 1] > .25) & (column == 5) & (row == 191)] = (66, 36, 30)  # A beauty spot.
        return result

    female.paint = paint
    female.use_her_paint()
    body.CLIPS = {name: clip for name, clip in body.CLIPS.items() if name in ("idle", "run", "fall")}
    body.export()


# --- Clothes -------------------------------------------------------------------------
PINK = ["4a1f2c", "6b3041", "8a4456", "a35a6b", "b56f7d", "c78792"]
CREAM = ["7b7160", "a0957f", "b9ad95", "cdc2aa"]
GOLD = ["5d4119", "94692a", "bf9348", "d6b066"]
PALETTE = PINK + CREAM + GOLD
DYES = {  # What else her gown and hat come in, instead of PINK. PrincessModel picks one.
    "blue": ["1f2c4a", "2f4468", "405d86", "55759e", "6c8bb0", "88a3c0"],
    "green": ["1e3324", "2e4c35", "406647", "547d5a", "6a9270", "88a888"],
    "violet": ["2f2148", "463266", "5e4684", "765d9c", "8c74ae", "a48fbf"],
    "red": ["4a1414", "6b1f1c", "8c2c26", "a63e33", "b85547", "c87463"],
    "yellow": ["4f3612", "76531d", "9a7029", "b58a3a", "c79f52", "d6b572"],
}
COLUMNS = 30


def gown():
    """A simple gown: a snug bodice off the shoulders with two puffed sleeves, and one full skirt with a cream panel down the front. It swings on ten strips of bones."""
    cloth = Cloth()
    DRESS, LINING, SLEEVE, SHOE, SOLE, STOCKING = range(6)
    arms = {"clavicle", "shoulder", "upper_arm", "elbow", "forearm", "hand", "head"}
    chosen = [f for f in body.faces if not any(arms & set(body.weights[v]) for v in f)]
    count = len(female.verts)
    figure = BVHTree.FromPolygons([Vector(v) for v in female.verts] + [Vector((-v.x, v.y, v.z)) for v in female.verts], chosen + [tuple(v + count for v in reversed(f)) for f in chosen])
    CORE = Vector((0, -.004))
    way = lambda turn: Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn))))
    rims = {}

    def reach(turn, z):
        """How far out cloth is that is stretched round her here, straight across every hollow."""
        level = round(z, 3)
        if level not in rims:
            spots = []
            for k in range(72):
                at = way(k * 5)
                for near in ((-.026, -.013, 0, .013, .026) if level > WAIST + .02 else (0,)):  # Clear of what sticks out just above and below.
                    hit = figure.ray_cast(Vector((*(CORE + at), level + near)), Vector((*-at, 0)))[0]
                    if hit and (hit.xy - CORE).dot(at) > 0:
                        spots.append(hit.xy)
            rims[level] = [spots[i] for i in convex_hull_2d(spots)]
        at, far, rim = way(turn), 0, rims[level]
        for a, b in zip(rim, rim[1:] + rim[:1]):
            edge = b - a
            down = at.x * edge.y - at.y * edge.x
            if abs(down) > 1e-9:
                t, u = ((a - CORE).x * edge.y - (a - CORE).y * edge.x) / down, ((a - CORE).x * at.y - (a - CORE).y * at.x) / down
                if t > 0 and -1e-4 <= u <= 1.0001:
                    far = max(far, t)
        return far

    WAIST = 1.100

    def spot(c, z, out=.009, folded=True):
        turn = c * 360 / COLUMNS
        near = reach(turn, max(z, .900))
        fall = max(0, 1.050 - z)
        flare = float(np.interp(fall, (0, .10, .25, .55, .95), (0, .030, .078, .140, .200)))
        fold = (.5 - c % 2 + .3 * math.sin(c * 2.7)) * float(np.interp(z, (.09, .86, 1.0, 1.06), (.036, .013, .005, 0))) if folded else 0
        at = CORE + way(turn) * (near + out + flare + fold)
        return Vector((at.x, at.y, z))

    JOINTS = (.930, .680, .430, .180)

    def weight(c, z):
        if z > 1.095:
            chest = float(np.interp(z, (1.13, 1.22), (0, 1)))
            return {"chest": chest, "spine": 1 - chest} if 0 < chest < 1 else {"chest": 1} if chest else {"spine": 1}
        spine = float(np.interp(z, (.965, 1.0, 1.025, 1.063, 1.095), (.12, .35, .55, .78, 1)))
        if z > .950:
            return {"hips": 1 - spine, "spine": spine} if spine < 1 else {"spine": 1}
        loose = float(np.interp(z, (.900, .950), (1, 0)))
        held = {"hips": 1 - loose} if loose < 1 else {}
        parts = [1.0, 0.0, 0.0]
        for k in (1, 2):
            past = float(np.interp(z, (JOINTS[k] - .055, JOINTS[k] + .055), (1, 0)))
            parts[k] = parts[k - 1] * past
            parts[k - 1] *= 1 - past
        at = c / 3 % 10
        for strip, share in ((int(at), 1 - at % 1), ((int(at) + 1) % 10, at % 1)):
            for k, part in enumerate(parts):
                if share * part * loose > .001:
                    held[f"skirt{strip}_{k}"] = share * part * loose
        return held

    for c in range(10):
        cloth.strip(f"skirt{c}", [spot(c * 3, z, .010, False) for z in JOINTS])

    # From the neckline, which dips under the arms, down to the waist, and on down to the floor.
    top = lambda c: float(np.interp(min(c, COLUMNS - c), (0, 2, 4, 6, 8, 11, 15), (1.268, 1.291, 1.293, 1.266, 1.256, 1.270, 1.280)))
    SNUG = (0, .12, .24, .36, .48, .60, .72, .86, 1)
    FULL = (1.050, 1.000, .950, .890, .780, .640, .490, .320)
    rows = len(SNUG) + len(FULL) + 1
    for c in range(COLUMNS):
        heights = [top(c) + (WAIST - top(c)) * t for t in SNUG] + list(FULL) + [.085 + .006 * math.sin(c * 1.9)]
        for i, z in enumerate(heights):
            at, sway = spot(c, z, .007 if i == 0 else .009), float(np.interp(z, (.10, .70), (.010, 0)))
            cloth.add(f"g{i}_{c}", at, weight(c, z), sway)
            inside = (Vector((0, -.004, z)) - at).normalized()
            cloth.add(f"g{i}_{c}_in", at + inside * (.024 if i == 0 else .005) - Vector((0, 0, .012 if i == 0 else 0)), weight(c, z), sway)
    for c in range(COLUMNS):
        d = (c + 1) % COLUMNS
        for i in range(rows - 1):
            quad = [f"g{i}_{c}", f"g{i}_{d}", f"g{i + 1}_{d}", f"g{i + 1}_{c}"]
            for suffix, stuff in (("", DRESS), ("_in", LINING)):
                if suffix and i < len(SNUG) + 1:
                    continue  # Never seen.
                q = [n + suffix for n in (quad if c % 2 else quad[1:] + quad[:1])]
                for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    cloth.face(f, stuff, (0, -.004, sum(cloth.points[n].z for n in f) / 3), stuff == LINING)
        cloth.face([f"g0_{c}", f"g0_{d}", f"g0_{d}_in", f"g0_{c}_in"], DRESS, (0, -.004, .5))
        cloth.face([f"g{rows - 1}_{c}", f"g{rows - 1}_{d}", f"g{rows - 1}_{d}_in", f"g{rows - 1}_{c}_in"], DRESS, (0, -.004, 2))
    skirt = cloth

    # Sleeves, slippers and stockings are the same on both sides.
    cloth = Cloth()
    skin = lambda name: female.verts[body.points[name]]
    letters = "pqrstv"

    def ring(name, source, by, towards=None, t=0.0, lift=0.0):
        at = {k: skin(source + k).lerp(skin((towards or source) + k), t) for k in letters}
        core = sum(at.values(), Vector()) / 6
        for k, p in at.items():
            out = (p - core).normalized()
            cloth.add(name + k, p + out * (by * (1 if by < .015 else .70 + .40 * out.x)) + Vector((0, 0, lift)), body.weights[body.points[source + k]])
        return core

    rings = {"lip": ("arm2", .002, None, 0, -.006), "band": ("arm2", .013, None, 0, .008), "puff0": ("arm2", .036, "arm3", .30), "puff1": ("arm3", .046), "puff2": ("arm3", .042, "arm4", .30), "tie": ("arm3", .010, "arm4", .56), "end": ("arm3", .002, "arm4", .60)}
    middles = [ring(name, *spec) for name, spec in rings.items()]
    names = list(rings)
    for i, (high, low) in enumerate(zip(names, names[1:])):
        for a, b in zip(letters, letters[1:] + letters[:1]):
            middle = (middles[i] + middles[i + 1]) / 2
            if high == "lip":
                middle = middles[1] - Vector((0, 0, .1))
            elif low == "end":
                middle = middles[-1] + Vector((0, 0, .1))
            cloth.face(f"{high}{a} {high}{b} {low}{b} {low}{a}", SLEEVE, middle)
    tie = middles[names.index("tie")].z
    band = middles[1].z
    hers.shoe(cloth, {"ankle": (.084, ((.068, .046), (.082, -.016), (.070, -.068), (.046, -.078), (.020, -.068), (.006, -.020), (.026, .048)), body.FOOT),
                      "rim": (.074, ((.060, .036), (.070, -.018), (.060, -.056), (.046, -.062), (.030, -.056), (.018, -.022), (.034, .038)), body.FOOT)}, SHOE, SOLE)
    hers.stockings(cloth, STOCKING, .070)
    cloth.mirror()
    assert not cloth.points.keys() & skirt.points.keys()
    cloth.points |= skirt.points
    cloth.weights |= skirt.weights
    cloth.sway |= skirt.sway
    cloth.polygons += skirt.polygons
    cloth.stuff += skirt.stuff
    cloth.bones = skirt.bones

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows_ = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        round_ = np.mod(np.degrees(np.arctan2(p[:, 0], forward + .004)), 360) / 360 * COLUMNS
        off = np.minimum(round_, COLUMNS - round_)
        chance = lambda lock, seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
        strand = np.floor(round_ * 3)
        ridge = np.abs(np.mod(round_, 2) - 1)  # 1 in a valley.
        # The skirt: lit ridges, dark valleys, gathered at the waist.
        fold = np.where((ridge < .20) & (z < .92), 4, 3)
        fold = np.where((ridge > .76) & (z > .12 + .20 * chance(strand, 3)) & (z < 1.02), 2, fold)
        fold = np.where((ridge > .91) & (z < .98), 1, fold)
        fold = np.where((z < 1.085) & (z > 1.045 - .10 * chance(strand, 9)) & (chance(strand, 5) > .5), 1, fold)
        # The bodice: a seam down each side of the bust, and light on top of it.
        fold = np.where(z > 1.085, 3 + (n[:, 2] > .30) - (n[:, 2] < -.25), fold)
        fold = np.where((z > 1.105) & (np.abs(off - np.interp(z, (1.10, 1.25), (3.4, 4.2))) < .12), 2, fold)
        cloth_ = fold
        # Cream down the front, wider towards the floor, with gold along its edges.
        panel = np.interp(z, (.08, 1.04, 1.10), (4.2, 1.9, 1.5))
        cream = 6 + np.clip(fold - 1, 0, 3)
        cloth_ = np.where((z < 1.085) & (off < panel), cream, cloth_)
        edge = (z < 1.085) & (np.abs(off - panel) * np.interp(z, (.08, 1.04), (.075, .035)) < .0065)
        cloth_ = np.where(edge, 11 + (ridge < .5), cloth_)
        # Gold along the hem, round the neckline, and a belt that dips to a point.
        cloth_ = np.where((z > .112) & (z < .130), 11 + (ridge < .5), cloth_)
        dip = np.interp(off, (0, 2.5, 5), (1.052, 1.082, 1.092))
        cloth_ = np.where((z > dip) & (z < dip + .024), 11 + (z > dip + .009) + (z > dip + .017), cloth_)
        jewel = (off < .42) & (np.abs(z - 1.066) < .013)
        cloth_ = np.where(jewel, 1 + 3 * (z > 1.068), cloth_)
        high = np.array([top(v) for v in np.linspace(0, 15, 61)])
        line = np.interp(off, np.linspace(0, 15, 61), high)
        cloth_ = np.where(z > line - .014, 12, cloth_)
        puff = 3 + (n[:, 2] > .35) - (n[:, 2] < -.35)
        pleat = chance(np.floor((column + deep) / 2), 2)
        puff = np.where((pleat > .62) & (np.abs(z - (band + tie) / 2) > .028), 2, puff)
        puff = np.where((z < tie + .010) | (z > band - .004), 8, puff)
        shoe_ = 3 + (n[:, 2] > .45) - (n[:, 2] < -.3)
        return cosmetics.dye(PALETTE, np.select([stuff == LINING, stuff == SLEEVE, stuff == SHOE, stuff == SOLE, stuff == STOCKING], [np.where(z > .3, 0, 1), puff, shoe_, 10, 8 - (np.mod(column + deep, 3) == 0)], cloth_))

    return cloth.result(paint)


def hat():
    """A tall cone, tipped back, with a thin veil that hangs from its point. The veil swings, in three lengths."""
    sides, tip, rim = 12, math.radians(-24), Vector((0, -.052, 1.648))
    TALL, WIDE = .44, .092
    place = lambda x, y, h: rim + Vector((x, y * math.cos(tip) + h * math.sin(tip), h * math.cos(tip) - y * math.sin(tip)))
    outline = [(.050, 0), (.004, WIDE - .008), (0, WIDE + .004), (.030, WIDE + .002), (.032, WIDE - .006), (TALL * .5, WIDE * .50), (TALL, 0)]
    spots, polygons = {}, []
    turns = [math.pi * i / (sides // 2) for i in range(sides // 2 + 1)]

    def face(corners, facing):
        normal = sum((a.cross(b) for a, b in zip(corners, corners[1:] + corners[:1])), Vector())
        numbers = tuple(spots.setdefault(tuple(round(v, 5) for v in c), len(spots)) for c in corners)
        polygons.append(numbers[::1 if normal.dot(facing) > 0 else -1])

    on = lambda h, r, a: place(0 if a in (0, math.pi) else r * math.sin(a), r * math.cos(a), h)
    for (h, r), (h2, r2) in zip(outline, outline[1:]):
        for a, b in zip(turns, turns[1:]):
            middle = (a + b) / 2
            facing = place((h2 - h) * math.sin(middle), (h2 - h) * math.cos(middle), r - r2) - rim
            face([on(h, r, a), on(h, r, b)][:1 if r == 0 else 2] + ([on(h2, 0, 0)] if r2 == 0 else [on(h2, r2, b), on(h2, r2, a)]), facing)
    cone = len(polygons)
    hinge = place(0, 0, TALL - .012)
    path = ((0, .006, 0), (.10, .034, -.012), (.20, .054, -.018), (.36, .074, -.018), (.54, .082, -.004))
    for (d, w, y), (d2, w2, y2) in zip(path, path[1:]):
        for back in (1, -1):
            for x, x2, u, u2 in ((0, 0, .5, .5), (.5, .5, 1, 1)):
                sag = lambda t, wide: -.10 * wide * (1 - t * t) - back * .001
                face([hinge + Vector((x * w, y + sag(x, w), -d)), hinge + Vector((u * w, y + sag(u, w), -d)), hinge + Vector((u2 * w2, y2 + sag(u2, w2), -d2)), hinge + Vector((x2 * w2, y2 + sag(x2, w2), -d2))], Vector((0, -back, 0)))

    def paint(p, n, soft, veil):
        q = p - np.array(rim)
        height = q[:, 2] * math.cos(tip) + q[:, 1] * math.sin(tip)
        ahead = q[:, 1] * math.cos(tip) - q[:, 2] * math.sin(tip)
        turn = np.arctan2(np.abs(q[:, 0]), ahead)
        out = n[:, 0] * q[:, 0] + n[:, 1] * ahead
        wound = np.mod(height * 9 - turn / math.pi, 1)  # A gold cord wound round it.
        tone = np.where(wound < .12, 11, np.where(wound < .22, 2, 3 + (soft[:, 0] * np.sign(p[:, 0]) < .3)))
        tone = np.where(height < .031, 7 + (np.mod(np.floor(turn / math.pi * 24), 2) == 0), tone)
        tone = np.where(height > TALL - .035, 12, tone)
        tone = np.where((out < 0) & (height < .06), 0, tone)
        gauze = 8 - (np.mod(np.floor(np.abs(p[:, 0]) * DENSITY + .5), 3) == 2) + ((hinge.z - p[:, 2]) > .50)
        return cosmetics.dye(PALETTE, np.where(veil, gauze, tone))

    points, start, veil, above = [Vector(s) + hers.PLACE for s in spots], hinge + hers.PLACE, [], None
    for title, top, bottom, y in (("dangle", 0, .20, 0), ("veil_middle", .20, .36, -.018), ("veil_end", .36, 1, -.018)):
        veil.append((title, lambda at, top=top, bottom=bottom: top <= start.z - at.z < bottom, start + Vector((0, y, -top)), above))
        above = title
    moved = lambda *args: paint(args[0] - np.array(hers.PLACE), *args[1:])
    return points, polygons, moved, [i >= cone for i in range(len(polygons))], None, None, veil


def dyes():
    """Copies of the gown's and hat's textures in the other colours, and her shift in all of them, as undergarments are: see-through
    elsewhere. It matches the gown, because it shows under her arms when she raises them."""
    skin = np.array(Image.open(OUT / "princess_texture.png").convert("RGB"))
    for name, tones in ({"rose": PINK} | DYES).items():
        image = np.zeros((*skin.shape[:2], 4), np.uint8)
        for old, new in zip(CREAM, tones[2:5]):
            image[(skin == list(bytes.fromhex(old))).all(-1)] = [*bytes.fromhex(new), 255]
        Image.fromarray(image).save(OUT / "shift" / f"shift_{name}.png")
    for part in ("gown", "hat"):
        own = np.array(Image.open(OUT / part / f"{part}_texture.png").convert("RGB"))
        for name, tones in DYES.items():
            image = own.copy()
            for old, new in zip(PINK, tones):
                image[(own == list(bytes.fromhex(old))).all(-1)] = list(bytes.fromhex(new))
            Image.fromarray(image).save(OUT / part / f"{part}_{name}.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for part in sys.argv[1:] or ["body", "gown", "hat", "dyes"]:
        if part == "dyes":  # After an import, which takes the textures out of the models.
            dyes()
            continue
        if part == "body":
            build_body()
            continue
        body.verts = female.verts if part == "gown" else female.upright_verts
        female.use_her_paint()
        points, polygons, paint, *rest = globals()[part]()
        cosmetics.build(part, points, polygons, paint, *rest)
