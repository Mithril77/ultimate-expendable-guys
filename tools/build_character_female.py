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
from paint_character import BLOOD, CLOTH, DENSITY, FACE_COLORS, FACE_TOP, SKIN, SKIN_TONE, color, unwrap

base.OUT = base.OUT.with_name("character_female.glb")
points, verts = base.points, base.verts

# --- Shape ---------------------------------------------------------------------------
SHOULDER_IN = Vector((-.040, 0, -.008))  # How far the arms move in and down.
ARM, HAND, FOOT = .78, .82, .87  # Thickness of the arms, size of the hands and feet.
SEAM = {"arm0t", "arm1p", "arm1t", "arm2p", "arm2t", "arm2v"}  # Shoulder points that belong to the chest.
# Ring -> width, depth, the y it is squeezed towards, and how far it moves up.
TORSO = {
    "neck": (.84, .86, -.01, 0), "base": (.84, .87, -.01, 0), "clav": (.84, .86, 0, -.004), "trap": (.84, .88, -.02, -.010),
    "blade": (.84, .86, 0, 0), "sternum": (1, .80, 0, 0), "pec": (.86, .80, 0, 0), "under": (.84, .82, 0, 0), "rib": (.80, .82, .01, 0),
    "waist": (.79, .84, .025, .010), "navel": (.94, .90, .03, 0), "band": (1.05, .93, .02, 0), "side": (1.10, 1.02, 0, 0),
    "groin": (1.07, .94, 0, 0), "glute": (1.14, 1.07, 0, 0),
}
LEGS = {"top": 1.08, "hem": 1.08, "mid": 1.04, "cap": .95, "knee": .93, "knee_": .93, "calf": .92, "shin": .88, "bend": .88, "low": .84, "cuff": .86}
FEET = {"step", "toe", "edge", "sole"}
FINGERS = {"palm", "index", "middle", "ring", "little", "thumb"}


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
        verts[i] = axis + (p - axis) * ARM + SHOULDER_IN
    elif kind in FINGERS:
        verts[i] = wrist + (p - wrist) * HAND + SHOULDER_IN
    elif kind in LEGS and not (kind == "cap" and name[3:].isdigit()):
        axis = on_axis(p, base.HIP, base.KNEE, base.ANKLE)
        verts[i] = Vector((axis.x + (p.x - axis.x) * LEGS[kind], axis.y + (p.y - axis.y) * LEGS[kind], p.z))
        verts[i].x = max(verts[i].x, min(p.x, .009))  # The thighs don't cross the middle.
        if name in {"topd", "tope"}:
            verts[i].y -= .014  # Carries the seat on into the thigh.
    elif kind in FEET:
        verts[i] = Vector((.172 + (p.x - .172) * FOOT, -.05 + (p.y + .05) * FOOT, p.z))


def head_point(name, *position):
    position = base.HEAD_BASE + (Vector(position) - base.HEAD_BASE) * base.HEAD_SIZE
    if name in points:
        verts[points[name]] = position
    else:
        base.add(name, position, base.HEAD)


# A softer face: a shallow brow, a small nose, full cheeks and a small round chin.
for row in (
    ("brow0", 0, .0990, 1.6900), ("brow1", .012, .0980, 1.6895), ("brow2", .055, .0860, 1.6900),
    ("ridge0", .0120, .0935, 1.6822), ("ridge1", .055, .0815, 1.6835),
    ("nose0", 0, .1080, 1.6440), ("nose1", .0065, .1064, 1.6434), ("nose2", .0120, .0925, 1.6365), ("nose3", 0, .0950, 1.6355),
    ("cheek0", .0660, .0740, 1.6480), ("cheek1", .0540, .0760, 1.6030), ("chin0", 0, .0920, 1.5630), ("chin1", .0190, .0870, 1.5655),
    ("jaw0", .0640, .0040, 1.5930), ("jaw1", .0460, .0450, 1.5760),
):
    head_point(*row)

# The bust: a flat front (pec1 is its upper outer corner), sloping up to the chest and tucking in below.
verts[points["pec0"]] = Vector((0, .122, 1.330))
verts[points["pec1"]] = Vector((.108, .158, 1.346))
base.add("bust_top", (.074, .102, 1.408), base.CHEST)
base.add("bust_in", (.046, .168, 1.350), base.CHEST)
base.add("bust_low_in", (.050, .166, 1.303), base.CHEST)
base.add("bust_low_out", (.106, .155, 1.302), base.CHEST)

NEW_FACES = {
    "ridge0 ridge1 cheek0 chin1 nose2": "ridge0 ridge1 cheek0 cheek1 chin1 nose2",
    "cheek0 jaw1 chin1": "cheek0 jaw1 cheek1, cheek1 jaw1 chin1",
    "clav0 sternum pec0 pec1 arm1p clav2 clav1": "clav0 sternum bust_top clav2 clav1, clav2 bust_top arm1p, sternum bust_in bust_top,"
        "sternum pec0 bust_in, pec0 bust_low_in bust_in, bust_top bust_in pec1, bust_top pec1 pec2 arm1p, bust_in bust_low_in bust_low_out pec1",
    "pec1 pec2 arm2p arm1p": "pec2 arm2p arm1p",
    "pec0 under0 under1 pec1": "pec0 under0 bust_low_in, under0 under1 bust_low_in, bust_low_in under1 bust_low_out",
    "pec1 under1 under2 pec2": "pec1 bust_low_out pec2, bust_low_out under2 pec2, bust_low_out under1 under2",
}
for old, new in NEW_FACES.items():
    first, *rest = [tuple(points[n] for n in f.split()) for f in new.split(",")]
    base.faces[base.faces.index(tuple(points[n] for n in old.split()))] = first
    base.faces += rest

# The arm bones move in with the arms. The legs keep theirs, so every step still lands.
for bone, (parent, head, tail) in list(base.BONES.items()):
    kind, s = bone[:-2], 1 if bone.endswith("_r") else -1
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

# --- Paint ---------------------------------------------------------------------------
# As in paint_character.py: the right half of the face, from the centre line out.
FACE = """
...ddddd.
...wkpkwd
...wiiiw.
.........
.........
.........
.........
.........
.........
.........
mm.......
nnn......
"""
COLORS = FACE_COLORS | {"m": "7d3a3c", "n": "a8594f"}


def paint(p, n, soft, cloth):
    """Like color() in paint_character.py, with softer forms and a top to match the boxers."""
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
    # Collarbones, the ribs' arch, a soft line down the stomach, the waist and the hips.
    light |= front & shape(side, z, (.020, 1.458), (.112, 1.478), (.114, 1.468), (.022, 1.446))
    dark |= front & line(side, z, .010, (.024, 1.440), (.100, 1.458))
    dark |= front & line(side, z, .009, (0, 1.235), (0, 1.100))
    light |= front & shape(side, z, (.014, 1.225), (.046, 1.215), (.054, 1.150), (.046, 1.095), (.014, 1.105))
    light |= front & shape(side, z, (0, 1.048), (.052, 1.044), (.064, 1.010), (.034, .980), (0, .976))
    dark |= front & line(side, z, .011, (.128, 1.035), (.098, .985))
    navel = front & (np.hypot(side, z - 1.066) < .010)
    dark, light = dark | navel, light & ~navel
    # The spine, shoulder blades and the dimples above the hips.
    dark |= back & (line(side, z, .013, (0, 1.47), (0, 1.0)) | line(side, z, .011, (.055, 1.440), (.066, 1.375)))
    light |= back & shape(side, z, (.016, 1.200), (.050, 1.190), (.056, 1.110), (.036, 1.030), (.016, 1.030))
    dark |= back & (np.hypot(side - .042, z - 1.005) < .010)
    # Arms: a small round shoulder, and one long light down each half.
    joint = lambda j: Vector(j) + SHOULDER_IN
    t, f, o = limb(joint(base.SHOULDER), joint(base.ELBOW))
    light |= (o > -.1) & (t > -.35) & (t < .22 - .12 * np.abs(f))
    light |= (f > .45) & (t > .48) & (t < .80) & (np.abs(o - .1) < .40)
    t, f, o = limb(joint(base.ELBOW), joint(base.WRIST))
    light |= (o > .2) & (f > -.2) & (t > .08) & (t < .46)
    # Legs: a long light down the thigh, the kneecap, one smooth calf, the shin and heel.
    t, f, o = limb(base.HIP, base.KNEE)
    light |= (f > .15) & (z < .78) & shape(o, t, (-.26, .22), (.34, .22), (.36, .50), (.16, .76), (-.06, .76), (-.28, .50))
    dark |= (f < -.1) & (z < .78) & shape(o, t, (.05, .80), (.38, .98), (.05, 1.05), (-.33, .98))
    light |= (forward > .03) & shape(side, z, (.126, .543), (.156, .543), (.158, .520), (.142, .510), (.126, .520))
    dark |= (forward > .02) & shape(side, z, (.124, .506), (.142, .499), (.162, .506), (.154, .486), (.132, .486))
    t, f, o = limb(base.KNEE, base.ANKLE)
    light |= (f < -.15) & shape(o, t, (-.60, .12), (.60, .12), (.55, .32), (0, .46), (-.55, .36))
    light |= (f > .2) & (np.abs(o + .15) < .13) & (t > .14) & (t < .85)
    for toe in (.166, .185, .202, .219):
        dark |= (np.abs(side - toe) < .005) & (soft[:, 2] > .2) & (z < .075) & (forward > .140)
    # The head: a little shade beside the nose, under the lip, nose and chin, and in the ear.
    here = (z > 1.56) & (n[:, 1] > .35)
    dark |= here & (side < .012) & (np.abs(z - 1.582) < .004)
    dark |= (n[:, 2] < -.6) & (z > 1.45)
    dark |= (side > .085) & (n[:, 0] * np.sign(p[:, 0]) > .5) & shape(forward, z, (.004, 1.684), (-.010, 1.693), (-.021, 1.684), (-.018, 1.668), (-.008, 1.655), (.002, 1.662))
    tone = SKIN_TONE + 1.0 * light - 1.0 * dark - 1.0 * (dark & (n[:, 2] < -.6))

    pick = lambda ramp, tone: np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in ramp])[np.clip(tone, 0, len(ramp) - 1).astype(int)]
    spot = lambda x, y, height, size: np.linalg.norm(at - [x, y, height], axis=1) < size
    blood = spot(.142, .08, .53, .030) | spot(.424, .085, .84, .025) | spot(0, .115, 1.655, .013) 
    blood = blood[:, None] * .22 + (here & (np.hypot(side - .056, (z - 1.640) * 1.5) < .015))[:, None] * .12  # Cheeks.
    result = np.where(cloth[:, None], color(p, n, soft, cloth), pick(SKIN, tone) * (1 - blood) + BLOOD * blood)

    # The top is painted on: a stitched hem and edge, wide straps and a seam down each side.
    def top(grow):
        neck = np.where(soft[:, 1] > 0, 1.384, 1.405) + grow
        hem = 1.248 - grow
        edge = np.clip(.180 - np.maximum(z - 1.325, 0) * .9, .104, .164) + grow
        return ~cloth & (z > hem) & (z < 1.52) & (side < edge) & ((z < neck) | (side > .068 - grow))
    pixel = 1 / DENSITY
    stitch = np.mod(np.floor(at * DENSITY + .5).sum(1), 3) > 0
    inner, whole = top(-pixel), top(0)
    weave = .8 * soft[:, 2] + 1.0 * (whole & ~inner) - 1.0 * (inner & ~top(-2 * pixel) & stitch)
    weave -= 1.0 * ((np.abs(forward) < pixel / 2) & (side > .12)) + .9 * (front & (side < pixel / 2) & (z < 1.36))
    weave -= .8 * ((n[:, 2] < -.35) & (forward > .08))
    result = np.where(whole[:, None], pick(CLOTH, 2.5 + .8 * weave), result)

    column, row = np.floor(side * DENSITY + .5), np.floor(z * DENSITY + .5)
    for down, text in enumerate(FACE.split()):
        for across, key in enumerate(text):
            if key != ".":
                result[(n[:, 1] > .35) & (column == across) & (row == FACE_TOP - down)] = [int(COLORS[key][i:i + 2], 16) for i in (0, 2, 4)]
    return result


if __name__ == "__main__":
    base.unwrap = partial(unwrap, paint=paint)
    base.export()
