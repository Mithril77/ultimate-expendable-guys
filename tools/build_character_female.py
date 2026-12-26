"""Builds core/player/model/character_female.glb: the female base body. Nothing in the game uses it yet.

Run after editing: pip install bpy && python tools/build_character_female.py
It reshapes the body in build_character.py, so both share their bones, animations and mesh layout.
The top of the skull is the same too, so hair and hats fit.
"""
import re
from functools import partial

import numpy as np

import build_character as base
from mathutils import Vector  # Only exists once bpy is loaded.
from paint_character import BLOOD, DENSITY, FACE_COLORS, SKIN, SKIN_TONE, eye_marks as original_marks, unwrap

base.OUT = base.OUT.with_name("character_female.glb")
points, verts = base.points, base.verts

# --- Shape ---------------------------------------------------------------------------
SHOULDER_IN = Vector((-.071, 0, -.014))  # How far the arms move in and down.
ARM = {"0": .64, "1": .64, "2": .64, "3": .62, "4": .66, "5": .56, "6": .64}  # Thickness of each arm ring.
HAND, FOOT = .72, .76
KNEE_X, ANKLE_X = .105, .085  # The legs stand closer together than his.
SEAM = {"arm0t", "arm1p", "arm1t", "arm2p", "arm2t", "arm2v"}  # Shoulder points that belong to the chest.
# Ring -> width, depth, the y it is squeezed towards, and how far it moves up.
TORSO = {
    "neck": (.76, .80, -.01, 0), "base": (.76, .80, -.01, -.004), "clav": (.72, .82, 0, -.008), "trap": (.72, .84, -.02, -.016),
    "blade": (.72, .82, 0, -.004), "sternum": (1, .80, 0, 0), "pec": (.76, .80, 0, 0), "under": (.74, .78, 0, -.018), "rib": (.71, .76, .01, 0),
    "waist": (.67, .76, .020, .015), "navel": (1.06, .92, .02, -.006), "band": (1.12, .90, .02, 0), "side": (1.19, 1.04, 0, 0),
    "groin": (1.18, .92, 0, 0), "glute": (1.33, 1.24, 0, -.012),
}
# Ring -> width, depth in front and depth behind, from the middle of the leg.
LEGS = {"top": (1.35, .98, 1.56), "hem": (1.30, 1, 1.32), "mid": (1.17, 1, 1.12), "cap": (.98, .92, .95), "knee": (.86, .88, .88), "knee_": (.88, .88, .90),
        "calf": (.79, .88, .82), "shin": (.68, .84, .72), "bend": (.72, .84, .74), "low": (.74, .76, .76), "cuff": (.74, .76, .76)}
FEET = {"step", "toe", "edge", "sole"}
FINGERS = {"palm", "index", "middle", "ring", "little", "thumb"}


def leg_shift(z):
    """How far the leg moves sideways at this height."""
    return np.interp(z, [base.ANKLE[2], base.KNEE[2], base.HIP[2]], [ANKLE_X - base.ANKLE[0], KNEE_X - base.KNEE[0], 0])


def on_axis(p, *joints):
    """The point level with p on a chain of joints."""
    joints = [Vector(j) for j in joints]
    a, b = next(((a, b) for a, b in zip(joints, joints[1:]) if p.z >= b.z), joints[-2:])
    return a.lerp(b, (p - a).dot(b - a) / (b - a).length_squared)


wrist = Vector(base.WRIST)
for name, i in points.items():
    p, kind = verts[i], re.match(r"knee_|cap(?=[a-g])|(?:hem|top|mid|calf|shin|low|cuff)(?=[a-g]$)|palm|[a-z]+", name)[0]
    if kind in TORSO or name in SEAM:
        wide, deep, middle, up = TORSO["blade" if name in SEAM else kind]
        verts[i] = Vector((p.x * wide, middle + (p.y - middle) * deep, p.z + up))
    elif kind == "arm":
        axis = on_axis(p, base.SHOULDER, base.ELBOW, base.WRIST)
        verts[i] = axis + (p - axis) * ARM[name[3]] + SHOULDER_IN
    elif kind in FINGERS:
        verts[i] = wrist + (p - wrist) * HAND + SHOULDER_IN
    elif kind in LEGS and not (kind == "cap" and name[3:].isdigit()):
        axis = on_axis(p, base.HIP, base.KNEE, base.ANKLE)
        wide, ahead, behind = LEGS[kind]
        x = axis.x + (p.x - axis.x) * wide + leg_shift(p.z)
        verts[i] = Vector((max(x, .008), axis.y + (p.y - axis.y) * (ahead if p.y > axis.y else behind), p.z))
    elif kind in FEET:
        verts[i] = Vector((ANKLE_X + (p.x - .172) * FOOT, -.05 + (p.y + .05) * FOOT, p.z))


def head_point(name, *position):
    position = base.HEAD_BASE + (Vector(position) - base.HEAD_BASE) * base.HEAD_SIZE
    if name in points:
        verts[points[name]] = position
    else:
        base.add(name, position, base.HEAD)


# A softer face: thin arched brows, a small nose, full cheeks and a small round chin.
for row in (
    ("brow0", 0, .0980, 1.6920), ("brow1", .0150, .0965, 1.6930), ("brow_arch", .0400, .0920, 1.6985), ("brow2", .0600, .0835, 1.6915),
    ("ridge0", .0150, .0935, 1.6875), ("ridge_arch", .0400, .0890, 1.6930), ("ridge1", .0600, .0805, 1.6875),
    ("nose0", 0, .1045, 1.6450), ("nose1", .0055, .1032, 1.6445), ("nose2", .0100, .0925, 1.6385), ("nose3", 0, .0945, 1.6380),
    ("cheek0", .0675, .0730, 1.6460), ("cheek1", .0555, .0755, 1.6030), ("chin0", 0, .0910, 1.5640), ("chin1", .0180, .0865, 1.5660),
    ("jaw0", .0640, .0040, 1.5940), ("jaw1", .0480, .0440, 1.5725),
):
    head_point(*row)

# The bust: a ring standing out from the chest, then a smaller one round a flat front.
# Both start at the upper inner corner and go over the top to the outside.
verts[points["pec0"]] = Vector((0, .108, 1.325))
base.add("bust_top", (.068, .090, 1.418), base.CHEST)
for i, (outer, inner) in enumerate((
    ((.018, .136, 1.352), (.046, .184, 1.337)), ((.070, .138, 1.382), (.073, .180, 1.354)), ((.122, .118, 1.352), (.100, .172, 1.337)),
    ((.124, .118, 1.297), (.101, .172, 1.304)), ((.074, .142, 1.267), (.074, .178, 1.287)), ((.020, .138, 1.296), (.046, .184, 1.304)),
)):
    base.add(f"bust{i}", outer, base.CHEST)
    if i == 2:  # This one is an old corner of the chest.
        points["front2"] = points["pec1"]
        verts[points["pec1"]] = Vector(inner)
    else:
        base.add(f"front{i}", inner, base.CHEST)

NEW_FACES = {
    "brow0 brow1 brow2 line1 line0": "brow0 brow1 brow_arch brow2 line1 line0",
    "brow1 brow2 ridge1 ridge0": "brow1 brow_arch ridge_arch ridge0, brow_arch brow2 ridge1 ridge_arch",
    "ridge0 ridge1 cheek0 chin1 nose2": "ridge0 ridge_arch ridge1 cheek0 cheek1 chin1 nose2",
    "cheek0 jaw1 chin1": "cheek0 jaw1 cheek1, cheek1 jaw1 chin1",
    "clav0 sternum pec0 pec1 arm1p clav2 clav1": "clav0 sternum bust_top clav2 clav1, clav2 bust_top arm1p, sternum bust0 bust1 bust_top,"
        "bust_top bust1 bust2, bust_top bust2 arm1p, arm1p bust2 pec2, sternum pec0 bust0, pec0 bust5 bust0, front0 front1 front2 front3 front4 front5,"
        + ",".join(f"bust{i} bust{(i + 1) % 6} front{(i + 1) % 6} front{i}" for i in range(6)),
    "pec1 pec2 arm2p arm1p": "pec2 arm2p arm1p",
    "pec0 under0 under1 pec1": "pec0 under0 bust5, under0 under1 bust4 bust5",
    "pec1 under1 under2 pec2": "under1 bust3 bust4, under1 under2 bust3, under2 pec2 bust3, pec2 bust2 bust3",
}
for old, new in NEW_FACES.items():
    first, *rest = [tuple(points[n] for n in f.split()) for f in new.split(",")]
    base.faces[base.faces.index(tuple(points[n] for n in old.split()))] = first
    base.faces += rest

# The arm bones move in with the arms, and the leg bones sideways only, so every step still lands.
for bone, (parent, head, tail) in list(base.BONES.items()):
    kind, s = bone[:-2], 1 if bone.endswith("_r") else -1
    if kind in {"thigh", "knee", "shin", "foot"}:
        base.BONES[bone] = (parent, *(Vector((j[0] + s * leg_shift(j[2]), j[1], j[2])) for j in (head, tail)))
        continue
    if kind not in {"clavicle", "upper_arm", "forearm", "hand", "fingers", "tips", "thumb", "shoulder", "elbow"}:
        continue
    moved = []
    for joint in (head, tail):
        p = Vector((joint[0] * s, joint[1], joint[2]))
        if kind in {"hand", "fingers", "tips", "thumb"}:
            p = wrist + (p - wrist) * HAND
        p += SHOULDER_IN
        moved.append(Vector((p.x * s, p.y, p.z)))
    if kind == "clavicle":
        moved[0] = Vector(head)
    base.BONES[bone] = (parent, *moved)

base.TOE *= FOOT

# --- Paint ---------------------------------------------------------------------------
# As in paint_character.py: the right half of the face, from the centre line out.
FACE = """
...dddddd
...wkpkwd
...wkpkw.
...wiiiw.
....iii..
.........
.........
.........
.........
.........
.........
mm.......
nnn......
"""
FACE_TOP = 217
COLORS = FACE_COLORS | {"m": "7d3a3c", "n": "a8594f"}
LINGERIE = ["32121a", "4d1c27", "6b2a36", "8a3f49", "b06a6c"]


def eye_marks(irises):
    """Like eye_marks() in paint_character.py, for her taller eyes."""
    marks = original_marks(irises)
    rows, columns = np.where(irises)
    middle, top = (columns.min() + columns.max()) / 2, rows.min()
    marks[top - 1:top + 4, :, 1] = 0
    for side in (columns < middle, columns > middle):
        eye = (columns[side].min() + columns[side].max()) // 2
        marks[top - 1:top + 4, eye - 2:eye + 3, 0] = 255
        marks[top + 2, eye - 1:eye + 2, 1] = marks[top + 1, [eye - 2, eye + 2], 1] = 255
    return marks


def paint(p, n, soft, cloth):
    """Like color() in paint_character.py, with softer forms, and underwear painted on."""
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    at = np.stack([side, forward, z], 1)

    def shape(u, v, *corners):
        inside = np.zeros(len(u), bool)
        for (a, b), (c, d) in zip(corners, corners[1:] + corners[:1]):
            inside ^= ((b > v) != (d > v)) & (u < (c - a) * (v - b) / (d - b if d != b else 1) + a)
        return inside

    def line(u, v, width, *path):
        near = np.zeros(len(u), bool)
        for a, b in zip(path, path[1:]):
            a, b = np.array(a), np.array(b)
            t = np.clip(((u - a[0]) * (b - a)[0] + (v - a[1]) * (b - a)[1]) / ((b - a) @ (b - a)), 0, 1)
            near |= np.hypot(u - a[0] - t * (b - a)[0], v - a[1] - t * (b - a)[1]) < width / 2
        return near

    def limb(start, end):
        start, end = np.array(start), np.array(end)
        t = (at - start) @ (end - start) / ((end - start) @ (end - start))
        out = at - start - t[:, None] * (end - start)
        away = np.maximum(np.linalg.norm(out, axis=1), 1e-9)
        return np.where(away < .13, t, 9), out[:, 1] / away, out[:, 0] / away

    light, dark = (soft[:, 2] > .55) & (z < 1.56), (soft[:, 2] < -.5) & (z < 1.5)
    trunk = (side < .175) & (z < 1.5) & (z > .96)
    front, back = trunk & (soft[:, 1] > .25), trunk & (soft[:, 1] < -.25)
    # Collarbones, a faint line above the navel, the spine and the dimples above the hips.
    light |= front & shape(side, z, (.018, 1.450), (.092, 1.466), (.094, 1.456), (.020, 1.438))
    dark |= front & line(side, z, .009, (.022, 1.432), (.080, 1.446))
    dark |= front & line(side, z, .008, (0, 1.200), (0, 1.120))
    light |= front & shape(side, z, (0, 1.045), (.046, 1.040), (.056, 1.010), (.030, .985), (0, .980))
    navel = front & (np.hypot(side, z - 1.066) < .010)
    dark, light = dark | navel, light & ~navel
    dark |= back & line(side, z, .011, (0, 1.44), (0, 1.02))
    dark |= back & (np.hypot(side - .042, z - 1.005) < .009)
    # A small round shoulder.
    t, f, o = limb(Vector(base.SHOULDER) + SHOULDER_IN, Vector(base.ELBOW) + SHOULDER_IN)
    light |= (o > -.1) & (t > -.35) & (t < .20 - .12 * np.abs(f))
    # Legs: a long light down the thigh, a small kneecap, a smooth calf and shin.
    joints = [Vector((j[0] + leg_shift(j[2]), j[1], j[2])) for j in (base.HIP, base.KNEE, base.ANKLE)]
    t, f, o = limb(*joints[:2])
    light |= (f > .15) & shape(o, t, (-.10, .24), (.36, .24), (.38, .50), (.20, .74), (.04, .74), (-.10, .50))
    knee = side - KNEE_X
    light |= (forward > .03) & shape(knee, z, (-.012, .540), (.012, .540), (.014, .520), (0, .511), (-.012, .520))
    dark |= (forward > .02) & shape(knee, z, (-.012, .504), (0, .499), (.014, .504), (.008, .491), (-.006, .491))
    t, f, o = limb(*joints[1:])
    light |= (f < -.15) & shape(o, t, (-.40, .14), (.40, .14), (.34, .32), (0, .44), (-.34, .34))
    light |= (f > .2) & (np.abs(o + .10) < .11) & (t > .14) & (t < .80)
    for toe in (.166, .187, .207, .227):
        dark |= (np.abs(side - ANKLE_X - (toe - .172) * FOOT) < .004) & (soft[:, 2] > .2) & (z < .075) & (forward > .112)
    # The head: a little shade under the nose and chin, and in the ear.
    here = (z > 1.56) & (n[:, 1] > .35)
    dark |= (n[:, 2] < -.8) & (z > 1.45)
    dark |= (side > .085) & (n[:, 0] * np.sign(p[:, 0]) > .5) & shape(forward, z, (.004, 1.684), (-.010, 1.693), (-.021, 1.684), (-.018, 1.668), (-.008, 1.655), (.002, 1.662))
    tone = SKIN_TONE + 1.0 * light - 1.0 * dark - 1.0 * (dark & (n[:, 2] < -.6))

    pick = lambda ramp, tone: np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in ramp])[np.clip(tone, 0, len(ramp) - 1).astype(int)]
    spot = lambda x, y, height, size: np.linalg.norm(at - [x, y, height], axis=1) < size
    blood = spot(KNEE_X, .075, .53, .022) | spot(.386, .075, .84, .020) | spot(0, .112, 1.657, .012) 
    blood = blood[:, None] * .22 + (here & (np.hypot(side - .056, (z - 1.640) * 1.5) < .015))[:, None] * .12  # Cheeks.
    result = pick(SKIN, tone) * (1 - blood) + BLOOD * blood

    # Underwear: soft triangle cups on thin straps, and high-cut briefs, all with a lighter trim.
    ahead = forward > 0
    def underwear(grow):
        cup = np.interp(z, [1.262, 1.300, 1.335, 1.412], [.050, .060, .056, .004]) + grow
        cups = ahead & (z > 1.258 - grow) & (z < 1.412) & (np.abs(side - .074) < cup)
        high = np.where(ahead, .944, .952) + .06 * side + grow
        out = np.clip((side - .024) / .17, 0, 1)
        low = np.where(ahead, .826 + .092 * out**.5, .822 + .096 * out**1.2) - grow
        return cups | (z < high) & (z > low) & (side < .28)
    pixel = 1 / DENSITY
    straps = (np.abs(side - .076) < .0065) & (z > np.where(ahead, 1.40, 1.262)) & (z < 1.52)
    straps |= (side < .152) & (np.abs(z - 1.262) < np.where(ahead, .008, .010))
    whole = underwear(0)
    weave = .8 * soft[:, 2] + 1.3 * (whole & ~underwear(-pixel)) - 1.0 * ((n[:, 2] < -.35) & (z > 1.2))
    weave += 1.0 * (straps & ~whole) - .9 * (~ahead & (z < .93) & (side < pixel / 2))
    result = np.where((whole | straps)[:, None], pick(LINGERIE, 2.5 + .8 * weave), result)

    column, row = np.floor(side * DENSITY + .5), np.floor(z * DENSITY + .5)
    for down, text in enumerate(FACE.split()):
        for across, key in enumerate(text):
            if key != ".":
                result[(n[:, 1] > .35) & (column == across) & (row == FACE_TOP - down)] = [int(COLORS[key][i:i + 2], 16) for i in (0, 2, 4)]
    return result


if __name__ == "__main__":
    base.eye_marks = eye_marks
    base.unwrap = partial(unwrap, paint=paint)
    base.export()
