"""Builds core/player/model/character_female.glb: the female base body. Nothing in the game uses it yet.

Run after editing: pip install bpy && python tools/build_character_female.py
It moves the points of the body in build_character.py, so both share their bones, animations and most of the mesh.
The top of the skull is the same shape too, only smaller.
"""
import math
import re

import numpy as np

import build_character as base
import bmesh
from mathutils import Vector  # Only exists once bpy is loaded.
from paint_character import BLOOD, DENSITY, FACE_COLORS, SKIN, SKIN_TONE, eye_marks as original_marks, unwrap

base.OUT = base.OUT.with_name("character_female.glb")
points, verts = base.points, base.verts

# --- Shape ---------------------------------------------------------------------------
# Measured from a reference: long legs under a short torso, a high narrow waist, and hips as wide as the shoulders.
# The leg joints stay at the height of his, so every step still lands. She is shorter from the hips up.
DOWN = 16 / DENSITY  # How far the head comes down, in whole pixels.
HEAD_BACK = .012
HEAD = .93  # Its size next to his. Hair and hats need the same scale.
HAND = .72
OLD = {name: Vector(getattr(base, name)) for name in ("SHOULDER", "ELBOW", "WRIST")}
base.HIP, base.KNEE, base.ANKLE = (.095, .004, .860), (.087, .008, .505), (.062, -.018, .110)
SHOULDER, ELBOW, WRIST = Vector((.127, -.038, 1.322)), Vector((.205, -.036, 1.088)), Vector((.274, -.004, .888))
base.TOE = .168
base.BROWS_FROM -= DOWN


def place(prefix, *positions):
    """Moves the points prefix0, prefix1, ..."""
    for i, position in enumerate(positions):
        verts[points[f"{prefix}{i}"]] = Vector(position)


def torso(prefix, z, wide, front, back):
    """A ring of the torso, from front centre round to back centre."""
    place(prefix, *((x * wide, y, z) for x, y in ((0, front), (.60, front * .93), (.92, front * .50), (1, -.004), (.90, back * .62), (.52, back), (0, back * .84))))


def leg(prefix, z, inner, outer, front, back):
    """A ring of the leg. Letters as in build_character.py."""
    middle, wide = (inner + outer) / 2, (outer - inner) / 2
    y, ahead, behind = (front + back) / 2, front - (front + back) / 2, (front - back) / 2
    corners = {"a": (-.42, .96), "b": (.52, .84), "c": (1, 0), "d": (.56, -.90), "e": (-.46, -.94), "f": (-1, -.05), "g": (-.84, .56)}
    if prefix + "a" not in points:
        corners |= {"b": (.56, .78), "g": (-.30, 1)}
    for letter, (u, v) in corners.items():
        if prefix + letter in points:
            verts[points[prefix + letter]] = Vector((middle + u * wide, y + v * (ahead if v > 0 else behind), z))


def arm(prefix, old, new, t, thick):
    """A ring of the arm at t between two joints, with its corners in the same directions as his."""
    way, was = (new[1] - new[0]).normalized(), (old[1] - old[0]).normalized()
    for letter in "pqrstv":
        i = points[prefix + letter]
        out = verts[i] - old[0]
        out -= was * out.dot(was)
        out -= way * out.dot(way)
        verts[i] = new[0].lerp(new[1], t) + out.normalized() * thick


def hand(p):
    return WRIST + (Vector(p) - OLD["WRIST"]) * HAND


for name, i in points.items():
    p = verts[i]
    if re.match(r"arm6|palm|(index|middle|ring|little|thumb)\d_", name):
        verts[i] = hand(p)
    elif re.match(r"(step|toe|edge|sole)\d", name):  # Small feet that point straight ahead.
        middle = .176 + (p.y + .11) * .071
        verts[i] = Vector((.060 + (p.x - middle) * .60, -.070 + (p.y + .118) * .672, p.z * .85))
    elif re.match(r"neck\d", name):
        verts[i] = Vector((p.x * .76, -.035 + (p.y + .0075) * .80, base.HEAD_BASE.z + (p.z - base.HEAD_BASE.z) * HEAD - DOWN))

place("base", (0, .012, 1.366), (.027, .006, 1.372), (.042, -.012, 1.382), (.046, -.038, 1.394), (.042, -.068, 1.398), (.025, -.087, 1.396), (0, -.092, 1.393))
place("clav", (0, .034, 1.344), (.014, .033, 1.351), (.074, .018, 1.364))
place("trap", (.102, -.037, 1.383), (.094, -.074, 1.380))
place("blade", (.066, -.106, 1.345), (0, -.103, 1.342), (.078, -.114, 1.280), (0, -.105, 1.280))
for name, position in {
    "arm0q": (.138, .016, 1.360), "arm0r": (.150, -.015, 1.373), "arm0s": (.144, -.046, 1.369), "arm0t": (.120, -.066, 1.350),
    "arm1p": (.112, .044, 1.310), "arm1q": (.153, .020, 1.312), "arm1r": (.169, -.015, 1.316), "arm1s": (.161, -.048, 1.314), "arm1t": (.124, -.072, 1.300),
    "arm2p": (.110, .034, 1.266), "arm2q": (.153, .018, 1.252), "arm2r": (.176, -.016, 1.256), "arm2s": (.166, -.048, 1.260), "arm2t": (.121, -.062, 1.260), "arm2v": (.106, -.010, 1.240),
}.items():
    verts[points[name]] = Vector(position) + Vector((-.008, -.024, 0))
place("pec", (0, .076, 1.255), (0, 0, 0), (.104, .026, 1.250))
place("under", (0, .098, 1.205), (.060, .093, 1.188), (.096, .040, 1.208))
verts[points["sternum"]] = Vector((0, .060, 1.302))
torso("rib", 1.165, .094, .104, -.080)
torso("waist", 1.100, .091, .098, -.058)
torso("navel", 1.030, .131, .096, -.074)
place("band", (0, .097, .966), (.094, .094, .966))
place("side", (.140, .052, .966), (.159, -.006, .966), (.145, -.066, .966), (.082, -.114, .972), (0, -.092, .968))
place("groin", (0, .094, .922), (.104, .103, .932))
place("fork", (0, .066, .872), (.014, .066, .872), (.032, .090, .892), (0, -.004, .862), (0, -.058, .868))
place("glute", (.150, -.078, .910), (.088, -.122, .922), (0, -.096, .892))
for letter, position in zip("abcdefg", ((.044, .111, .856), (.129, .096, .866), (.176, -.008, .872), (.131, -.092, .858), (.044, -.102, .856), (.006, 0, .850), (.012, .070, .854))):
    verts[points["top" + letter]] = Vector(position)
leg("hem", .785, .005, .170, .112, -.082)
leg("mid", .680, .010, .151, .101, -.073)
leg("cap", .556, .033, .126, .071, -.046)
leg("calf", .452, .036, .134, .049, -.069)
leg("shin", .392, .023, .142, .044, -.090)
leg("low", .155, .030, .087, .020, -.050)
leg("cuff", .096, .029, .088, .030, -.060)
verts[points["bend"]] = Vector((.031, -.036, .265))
place("knee", (.064, .068, .506), (.102, .062, .507))
for letter in "cdefg":
    verts[points["knee_" + letter]] = (verts[points["cap" + letter]] + verts[points["calf" + letter]]) / 2 + Vector((-.004 if letter in "cd" else .002, 0, 0))
arm("arm3", (OLD["SHOULDER"], OLD["ELBOW"]), (SHOULDER, ELBOW), .55, .035)
arm("arm4", (OLD["SHOULDER"], OLD["ELBOW"]), (SHOULDER, ELBOW), 1, .031)
arm("arm5", (OLD["ELBOW"], OLD["WRIST"]), (ELBOW, WRIST), .28, .034)


def head_point(name, *position):
    position = base.HEAD_BASE + (Vector(position) - base.HEAD_BASE) * base.HEAD_SIZE * HEAD - Vector((0, HEAD_BACK, DOWN))
    if name in points:
        verts[points[name]] = position
    else:
        base.add(name, position, base.HEAD)


for name, i in points.items():
    if base.weights[i] == base.HEAD and not name.startswith("neck"):
        verts[i] = base.HEAD_BASE + (verts[i] - base.HEAD_BASE) * HEAD - Vector((0, HEAD_BACK, DOWN))

# A softer face: thin arched brows, a small nose, full cheeks and a small round chin.
for row in (
    ("brow0", 0, .0980, 1.6920), ("brow1", .0150, .0965, 1.6930), ("brow_arch", .0400, .0920, 1.6985), ("brow2", .0600, .0835, 1.6915),
    ("ridge0", .0150, .0935, 1.6875), ("ridge_arch", .0400, .0890, 1.6930), ("ridge1", .0600, .0805, 1.6875),
    ("nose0", 0, .1045, 1.6450), ("nose1", .0055, .1032, 1.6445), ("nose2", .0100, .0925, 1.6385), ("nose3", 0, .0945, 1.6380),
    ("cheek0", .0675, .0730, 1.6460), ("cheek1", .0555, .0755, 1.6030), ("chin0", 0, .0910, 1.5640), ("chin1", .0180, .0865, 1.5660),
    ("jaw0", .0640, .0040, 1.5940), ("jaw1", .0480, .0440, 1.5725),
):
    head_point(*row)

# The bust: three rings and a small flat front, turned outwards, sloping straight down from above and full below.
# Its twelve corners start at the top and go round by the outside.
CHEST_EDGE = "bust_top arm1p pec2 under2 under1 under0 pec0 sternum".split()
base.add("bust_top", (.066, .046, 1.345), base.CHEST)
for ring, (size, out) in enumerate(((1, 0), (.85, .45), (.47, .83), (.17, 1))):
    for i, behind in enumerate((.054, .046, .040, .038, .052, .084, .099, .099, .094, .084, .074, .064)):
        across, up = math.sin(i * math.pi / 6), math.cos(i * math.pi / 6)
        length = size * (1 - .12 * up * (0 < ring))
        base.add(f"bust{ring}_{i}", (.068 + .027 * out + .043 * size * across, behind + (.128 - behind) * out,
                                     1.258 - .006 * out + (.068 if up > 0 else .052) * length * up), base.CHEST)
bust_faces = []
for i in range(4):  # Three corners of the bust for every two points of the chest.
    a, b, c = (CHEST_EDGE[(2 * i + k) % 8] for k in range(3))
    k = 3 * i
    bust_faces += [f"{a} {b} bust0_{k + 1} bust0_{k}", f"{b} bust0_{k + 2} bust0_{k + 1}", f"{b} {c} bust0_{(k + 3) % 12} bust0_{k + 2}"]
cup_faces = [f"bust{ring}_{i} bust{ring}_{(i + 1) % 12} bust{ring + 1}_{(i + 1) % 12} bust{ring + 1}_{i}" for ring in range(3) for i in range(12)]
cup_faces.append(" ".join(f"bust3_{i}" for i in range(12)))

NEW_FACES = {
    "brow0 brow1 brow2 line1 line0": "brow0 brow1 brow_arch brow2 line1 line0",
    "brow1 brow2 ridge1 ridge0": "brow1 brow_arch ridge_arch ridge0, brow_arch brow2 ridge1 ridge_arch",
    "ridge0 ridge1 cheek0 chin1 nose2": "ridge0 ridge_arch ridge1 cheek0 cheek1 chin1 nose2",
    "cheek0 jaw1 chin1": "cheek0 jaw1 cheek1, cheek1 jaw1 chin1",
    "clav0 sternum pec0 pec1 arm1p clav2 clav1": "clav0 sternum bust_top clav2 clav1, clav2 bust_top arm1p," + ",".join(bust_faces),
    "pec1 pec2 arm2p arm1p": "pec2 arm2p arm1p",
    "pec0 under0 under1 pec1": cup_faces[0],
    "pec1 under1 under2 pec2": ",".join(cup_faces[1:]),
}
for old, new in NEW_FACES.items():
    first, *rest = [tuple(points[n] for n in f.split()) for f in new.split(",")]
    base.faces[base.faces.index(tuple(points[n] for n in old.split()))] = first
    base.faces += rest

cups = {base.faces.index(tuple(points[n] for n in f.split())) for f in cup_faces}
# pec1 is no longer used. Its place goes to the last point.
last = len(verts) - 1
verts[points["pec1"]], base.weights[points["pec1"]] = verts[last], base.weights[last]
base.faces[:] = [tuple(points["pec1"] if i == last else i for i in f) for f in base.faces]
verts.pop(), base.weights.pop()
points[next(name for name, i in points.items() if i == last)] = points["pec1"]



def smooth(chosen):
    """Splits these faces in four and rounds them: new points follow the curve that the old ones lie on."""
    bm = bmesh.new()
    whole = {}
    for f in base.faces:
        for s in (1, -1):
            for i in f:
                key = i, s if verts[i].x > 1e-6 else 1
                if key not in whole:
                    whole[key] = bm.verts.new((verts[i].x * s, verts[i].y, verts[i].z))
            bm.faces.new([whole[i, s if verts[i].x > 1e-6 else 1] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    normals = {i: v.normal.copy() for (i, s), v in whole.items() if s == 1}
    bm.free()

    def middle(name, corners, bend=.8):
        flat = sum((verts[i] for i in corners), Vector()) / len(corners)
        curved = sum((flat - normals[i] * (flat - verts[i]).dot(normals[i]) for i in corners), Vector()) / len(corners)
        weight = {}
        for i in corners:
            for bone, value in base.weights[i].items():
                weight[bone] = weight.get(bone, 0) + value / len(corners)
        base.add(name, flat.lerp(curved, bend), weight)
        if all(verts[i].x < 1e-6 for i in corners):
            verts[-1].x = 0
        return len(verts) - 1

    edges, uses = {}, {}
    for f in base.faces:
        for a, b in zip(f, f[1:] + f[:1]):
            uses.setdefault(frozenset((a, b)), []).append(f)
    chosen_faces = {base.faces[n] for n in chosen}
    for n in chosen:
        f = base.faces[n]
        for a, b in zip(f, f[1:] + f[:1]):
            if frozenset((a, b)) not in edges:
                # Where the rounding ends, the edge stays straight, or it would stick out as a ledge.
                inside = all(g in chosen_faces for g in uses[frozenset((a, b))])
                edges[frozenset((a, b))] = middle(f"smooth{len(edges)}", (a, b), .8 if inside else 0)
    names = {i: name for name, i in points.items()}
    for n, f in enumerate(list(base.faces)):
        ring = [i for a, b in zip(f, f[1:] + f[:1]) for i in (a, edges.get(frozenset((a, b)))) if i is not None]
        if n not in chosen:
            base.faces[n] = tuple(ring)
            continue
        # build() sorts faces into meshes by the names of their points.
        centre = middle(("navel" if any(names[i].startswith(("rib", "waist", "navel")) for i in f) else "smooth") + f"_centre{n}", f)
        parts = [(ring[k - 1], ring[k], ring[k + 1], centre) for k in range(0, len(ring), 2)]
        base.faces[n] = parts[0]
        if n in base.boxer_faces:
            base.boxer_faces.update(range(len(base.faces), len(base.faces) + len(parts) - 1))
        base.faces.extend(parts[1:])


# From the ribs down to the middle of the thighs.
ROUND = re.compile(r"rib\d|waist|navel|band|side|groin|fork|glute|top[a-g]|hem|mid[a-g]")
round_points = {i for name, i in points.items() if ROUND.match(name)}
smooth({n for n, f in enumerate(base.faces) if set(f) <= round_points})

BONES = {"hips": ((0, 0, .89), (0, 0, 1.01)), "spine": ((0, 0, 1.01), (0, 0, 1.14)), "chest": ((0, 0, 1.14), (0, 0, 1.50 - DOWN)), "head": ((0, 0, 1.50 - DOWN), (0, 0, 1.80 - DOWN))}
SIDE_BONES = {
    "clavicle": ((.018, .000, 1.335), SHOULDER), "upper_arm": (SHOULDER, ELBOW), "forearm": (ELBOW, WRIST), "hand": (WRIST, hand((.471, .083, .826))),
    "fingers": (hand((.471, .083, .826)), hand((.463, .083, .766))), "tips": (hand((.463, .083, .766)), hand((.434, .080, .732))), "thumb": (hand((.408, .108, .858)), hand((.404, .112, .792))),
    "thigh": (base.HIP, base.KNEE), "shin": (base.KNEE, base.ANKLE), "foot": (base.ANKLE, (.062, .100, .030)),
} | {name: (joint, Vector(joint) + Vector((0, 0, .05))) for name, joint in {"shoulder": SHOULDER, "elbow": ELBOW, "knee": base.KNEE}.items()}
for bone, (parent, *_) in list(base.BONES.items()):
    head, tail = BONES.get(bone) or SIDE_BONES[bone[:-2]]
    flip = -1 if bone.endswith("_l") else 1
    base.BONES[bone] = (parent, *(Vector((j[0] * flip, j[1], j[2])) for j in (head, tail)))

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
mm.......
nnn......
"""
FACE_TOP = 216 - 16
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

    head = base.HEAD_BASE.z + (z + DOWN - base.HEAD_BASE.z) / HEAD  # As high as it would be on him.
    light, dark = (soft[:, 2] > .55) & (head < 1.56), (soft[:, 2] < -.5) & (head < 1.5) & ~cloth
    trunk = (side < .175) & (z < 1.38) & (z > .94)
    front, back = trunk & (soft[:, 1] > .25), trunk & (soft[:, 1] < -.25)
    # Collarbones, a faint line above the navel, and the spine.
    light |= front & shape(side, z, (.016, 1.350), (.080, 1.362), (.082, 1.353), (.018, 1.340))
    dark |= front & line(side, z, .008, (0, 1.140), (0, 1.060))
    light |= front & shape(side, z, (0, 1.000), (.040, .996), (.050, .972), (.028, .950), (0, .946))
    navel = front & (np.hypot(side, z - 1.020) < .009)
    dark, light = dark | navel, light & ~navel
    dark |= back & line(side, z, .010, (0, 1.33), (0, 1.00))
    # A small round shoulder.
    t, f, o = limb(SHOULDER, ELBOW)
    light |= (o > -.1) & (t > -.35) & (t < .20 - .12 * np.abs(f))
    # Legs: a long light down the thigh, a small kneecap, a smooth calf and shin.
    joints = base.HIP, base.KNEE, base.ANKLE
    t, f, o = limb(*joints[:2])
    light |= (f > .15) & shape(o, t, (.10, .20), (.30, .34), (.32, .52), (.18, .78), (.06, .66), (.00, .42))
    knee = side - base.KNEE[0]
    light |= (forward > .03) & shape(knee, z, (-.012, .540), (.012, .540), (.014, .520), (0, .511), (-.012, .520))
    dark |= (forward > .02) & shape(knee, z, (-.012, .504), (0, .499), (.014, .504), (.008, .491), (-.006, .491))
    t, f, o = limb(*joints[1:])
    light |= (f < -.15) & shape(o, t, (-.40, .14), (.40, .14), (.34, .32), (0, .44), (-.34, .34))
    light |= (f > .2) & (np.abs(o + .10) < .11) & (t > .14) & (t < .80)
    for toe in (.166, .187, .207, .227):
        dark |= (np.abs(side - .060 - (toe - .1965) * .60) < .004) & (soft[:, 2] > .2) & (z < .075) & (forward > .112)
    # The head: a little shade under the nose and chin, and in the ear.
    here = (head > 1.56) & (n[:, 1] > .35)
    dark |= (n[:, 2] < -.8) & (head > 1.45)
    dark |= (side > .078) & (n[:, 0] * np.sign(p[:, 0]) > .5) & shape((forward + .01 + HEAD_BACK) / HEAD - .01, head, (.004, 1.684), (-.010, 1.693), (-.021, 1.684), (-.018, 1.668), (-.008, 1.655), (.002, 1.662))
    tone = SKIN_TONE + 1.0 * light - 1.0 * dark - 1.0 * (dark & (n[:, 2] < -.6))

    pick = lambda ramp, tone: np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in ramp])[np.clip(tone, 0, len(ramp) - 1).astype(int)]
    spot = lambda x, y, height, size: np.linalg.norm(at - [x, y, height], axis=1) < size
    blood = spot(base.KNEE[0], .075, .53, .022) | spot(.308, .022, .811, .020) | spot(0, .100, 1.651 - DOWN, .012) 
    blood = blood[:, None] * .22 + (here & (np.hypot(side - .056, (head - 1.640) * 1.5) < .015))[:, None] * .12  # Cheeks.
    result = pick(SKIN, tone) * (1 - blood) + BLOOD * blood

    # Underwear: thin straps and high-cut briefs with a lighter trim. The cups are whole polygons, so their edges are clean.
    ahead = forward > 0
    def briefs(grow):
        high = .949 + grow
        out = np.clip((side - .022) / .15, 0, 1)
        low = np.where(ahead, .866 + .056 * out**.55, .856 + .066 * out**1.3) - grow
        return (z < high) & (z > low) & (side < .212)
    pixel = 1 / DENSITY
    straps = (np.abs(side - .068) < .0062) & (z > np.where(ahead, 1.322, 1.195)) & (z < 1.42)
    straps |= (side < .122) & (np.abs(z - 1.190) < .009) & ~(ahead & (side < .110) & (soft[:, 2] < -.75))
    whole = cloth | briefs(0)
    weave = .8 * soft[:, 2] + 1.3 * (briefs(0) & ~briefs(-pixel)) + 1.0 * (straps & ~whole) - .9 * (~ahead & (z < .94) & (z > .85) & (side < pixel / 2))
    result = np.where((whole | straps)[:, None], pick(LINGERIE, 2.5 + .8 * weave), result)

    column, row = np.floor(side * DENSITY + .5), np.floor(z * DENSITY + .5)
    for down, text in enumerate(FACE.split()):
        for across, key in enumerate(text):
            if key != ".":
                result[(n[:, 1] > .35) & (column == across) & (row == FACE_TOP - down)] = [int(COLORS[key][i:i + 2], 16) for i in (0, 2, 4)]
    return result


if __name__ == "__main__":
    base.eye_marks = eye_marks
    base.unwrap = lambda corners, polygons, _: unwrap(corners, polygons, [i % len(base.faces) in cups for i in range(len(polygons))], paint)
    base.export()
