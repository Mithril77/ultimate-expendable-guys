"""Builds core/player/model/character_female.glb: the female base body.

Run after editing: pip install bpy && python tools/build_character_female.py
It moves the points of the body in build_character.py, so both share their bones, clip names and most of the mesh.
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
base.HIS = [v.copy() for v in verts], list(base.faces), list(base.weights)  # His body, for the hats that are made for it.

# --- Shape ---------------------------------------------------------------------------
# Measured from a reference: long legs under a short torso, a high narrow waist, and hips as wide as the shoulders.
# The leg joints stay at the height of his, so every step still lands. She is shorter from the hips up.
DOWN = 16 / DENSITY  # How far the head comes down, in whole pixels.
HEAD_BACK = .026  # After moving her head, update TO_HER_HEAD in cosmetic_def.gd and HAT_AT in build_cosmetics_female.py, or hats sit wrong.
HEAD = .93  # Its size next to his. Hair and hats need the same scale.
HAND = .72
OLD = {name: Vector(getattr(base, name)) for name in ("SHOULDER", "ELBOW", "WRIST")}
base.HIP, base.KNEE, base.ANKLE = (.085, .004, .860), (.044, -.014, .505), (.044, -.018, .110)
SHOULDER, ELBOW, WRIST = Vector((.133, -.040, 1.332)), Vector((.154, -.046, 1.090)), Vector((.204, -.012, .881))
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
        verts[i] = Vector((.046 + (p.x - middle) * .60, -.070 + (p.y + .118) * .672, p.z * .85))
    elif re.match(r"neck\d", name):
        verts[i] = Vector((p.x * .76, -.027 + (p.y + .0075) * .80, base.HEAD_BASE.z + (p.z - base.HEAD_BASE.z) * HEAD - DOWN))

place("base", (0, .002, 1.366), (.028, -.004, 1.373), (.048, -.022, 1.385), (.0585, -.050, 1.407), (.053, -.081, 1.407), (.030, -.098, 1.399), (0, -.102, 1.395))
# The neck goes straight down and then turns into the shoulders, which slope off gently and end flat.
for i, position in enumerate(((0, -.003, 1.408), (.020, -.007, 1.411), (.034, -.021, 1.418), (.0385, -.042, 1.426), (.034, -.063, 1.430), (.020, -.075, 1.431), (0, -.079, 1.431))):
    base.add(f"throat{i}", position, {"chest": .3, "head": .7})
place("clav", (0, .034, 1.344), (.014, .033, 1.351), (.082, .018, 1.367))
place("trap", (.112, -.044, 1.386), (.105, -.084, 1.382))
place("blade", (.074, -.107, 1.345), (0, -.103, 1.342), (.084, -.113, 1.290), (0, -.104, 1.290))
# The shoulder is a ball round its joint, as on him: it rolls when the arm goes up. Rings above, level with and below the joint.
for name, position in {
    "arm0q": (.146, -.008, 1.361), "arm0r": (.152, -.040, 1.374), "arm0s": (.147, -.073, 1.367), "arm0t": (.124, -.091, 1.354),
    "arm1p": (.113, .020, 1.310), "arm1q": (.153, -.007, 1.328), "arm1r": (.171, -.040, 1.334), "arm1s": (.160, -.073, 1.332), "arm1t": (.122, -.095, 1.304),
    "arm2p": (.118, .009, 1.264), "arm2q": (.158, -.011, 1.258), "arm2r": (.1735, -.042, 1.258), "arm2s": (.163, -.072, 1.260), "arm2t": (.122, -.088, 1.260), "arm2v": (.119, -.036, 1.240),
}.items():
    verts[points[name]] = Vector(position)
place("pec", (0, .076, 1.255), (0, 0, 0), (.115, .026, 1.250))
place("under", (0, .088, 1.205), (.066, .084, 1.186), (.108, .038, 1.208))
verts[points["sternum"]] = Vector((0, .060, 1.302))
torso("rib", 1.160, .097, .092, -.062)
torso("waist", 1.092, .085, .092, -.048)
torso("navel", 1.024, .121, .100, -.082)
place("band", (0, .104, .962), (.084, .096, .964))
place("side", (.124, .052, .966), (.144, -.006, .966), (.128, -.062, .966), (.072, -.108, .968), (0, -.092, .968))
place("groin", (0, .098, .922), (.094, .095, .932))
place("fork", (0, .066, .872), (.014, .066, .872), (.032, .090, .892), (0, -.004, .862), (0, -.058, .868))
for letter, position in zip("abcdefg", ((.044, .088, .856), (.116, .076, .866), (.158, -.008, .866), (.134, -.079, .857), (.061, -.083, .839), (.009, 0, .848), (.015, .066, .852))):
    verts[points["top" + letter]] = Vector(position)
# A small gap at the top, then the thighs lean in and touch down to the knees.
leg("hem", .785, .005, .147, .084, -.083)
leg("mid", .680, .0005, .119, .068, -.069)
leg("cap", .556, .001, .084, .040, -.050)
leg("calf", .452, .002, .092, .022, -.074)
leg("shin", .392, .006, .094, .010, -.092)
leg("low", .155, .020, .066, .004, -.053)
leg("cuff", .096, .017, .071, .022, -.058)
verts[points["bend"]] = Vector((.013, -.046, .265))
place("knee", (.026, .038, .506), (.060, .032, .507))
for letter in "cdefg":
    verts[points["knee_" + letter]] = (verts[points["cap" + letter]] + verts[points["calf" + letter]]) / 2 + Vector((-.004 if letter in "cd" else .002, 0, 0))
arm("arm3", (OLD["SHOULDER"], OLD["ELBOW"]), (SHOULDER, ELBOW), .55, .0295)
arm("arm4", (OLD["SHOULDER"], OLD["ELBOW"]), (SHOULDER, ELBOW), 1, .0265)
arm("arm5", (OLD["ELBOW"], OLD["WRIST"]), (ELBOW, WRIST), .25, .032)


def head_point(name, *position):
    position = base.HEAD_BASE + (Vector(position) - base.HEAD_BASE) * base.HEAD_SIZE * HEAD - Vector((0, HEAD_BACK, DOWN))
    if name in points:
        verts[points[name]] = position
    else:
        base.add(name, position, base.HEAD)


ear_top = base.HEAD_BASE.z + (max(verts[i].z for name, i in points.items() if name.startswith("ear")) - base.HEAD_BASE.z) * HEAD - DOWN
for name, i in points.items():
    if base.weights[i] == base.HEAD and not name.startswith("neck"):
        verts[i] = base.HEAD_BASE + (verts[i] - base.HEAD_BASE) * HEAD - Vector((0, HEAD_BACK, DOWN))
        if name.startswith("ear"):
            verts[i].x += .004 - .20 * (ear_top - verts[i].z)  # Close to the skull, and leaning in towards the jaw below.

# Her head has the same polygons as his, and only their corners move. All of them lie flat, so that no edge
# shows but those between the large planes.
for row in (
    ("cap0", 0, .0325, 1.7764), ("cap1", .0414, -.0089, 1.7752), ("cap2", 0, -.0385, 1.7749), ("line0", 0, .0880, 1.7499), ("line1", .0500, .0721, 1.7326), ("line2", .0642, -.0089, 1.7404), ("line3", .0469, -.0714, 1.7320), ("line4", 0, -.0898, 1.7413),
    ("brow0", 0, .1013, 1.6917), ("brow1", .0119, .0967, 1.6917), ("brow2", .0593, .0772, 1.6949), ("brow3", .0776, -.0070, 1.6898), ("brow4", .0561, -.0788, 1.6862), ("brow5", 0, -.1025, 1.6895), ("ridge0", .0120, .0935, 1.6862), ("ridge1", .0604, .0738, 1.6898),
    ("bridge0", 0, .0965, 1.6731), ("bridge1", .0081, .0935, 1.6736), ("nose0", 0, .1096, 1.6325), ("nose1", .0058, .1075, 1.6325), ("nose2", .0107, .0916, 1.6243), ("nose3", 0, .0951, 1.6242),
    ("cheek0", .0666, .0690, 1.6380), ("chin0", 0, .0920, 1.5640), ("chin1", .0197, .0855, 1.5649), ("jaw0", .0577, -.0060, 1.6029), ("jaw1", .0374, .0404, 1.5819),
    ("occiput0", .0493, -.0683, 1.6436), ("occiput1", 0, -.0885, 1.6445), ("nape0", .0539, -.0277, 1.6132), ("nape1", .0440, -.0486, 1.6117), ("nape2", 0, -.0631, 1.6076),
):
    head_point(*row)
for name, up in (("neck0", .004), ("neck1", .012), ("neck2", .023), ("neck3", .016), ("neck4", .006)):
    verts[points[name]].z += up  # Tucked up behind the jawline. The middle stays lower, or the chin is a sharp point.

# The hips and the seat: even rows of polygons from the side ring down to the top of the legs. The seat is two globes that
# meet in the middle. They slope out from the small of the back, are fullest a little above the middle (row 1) and curve back in to the thigh.
# The fold is only under the inner part: outside, the hip runs on into the thigh.
# Columns go from the front of the hip round to the middle of the back.
SEAT = (
    ((("f", .132, .050, .945), ("c", .148, -.007, .944), ("h", .140, -.056, .944), ("d", .114, -.095, .945), ("s", .070, -.1145, .945), ("i", .027, -.103, .944), ("m", 0, -.086, .944)), base.HIPS),
    ((("f", .136, .050, .915), ("c", .1535, -.008, .915), ("h", .148, -.059, .916), ("d", .119, -.098, .918), ("s", .071, -.1165, .917), ("i", .026, -.1055, .916), ("m", 0, -.083, .916)), {"hips": .85, "thigh": .15}),
    ((("f", .137, .050, .884), ("c", .1575, -.008, .887), ("h", .150, -.058, .892), ("d", .122, -.095, .894), ("s", .071, -.1115, .891), ("i", .026, -.101, .890), ("m", 0, -.077, .893)), {"hips": .6, "thigh": .4}),
    ((("h", .1465, -.055, .876), ("d", .122, -.0885, .877), ("s", .070, -.1005, .869), ("i", .027, -.092, .870), ("m", 0, -.069, .878)), {"hips": .45, "thigh": .55}),
    ((("d", .119, -.083, .867), ("s", .067, -.0895, .852), ("i", .029, -.082, .858), ("m", 0, -.060, .871)), {"hips": .3, "thigh": .7}),
)
for row, (corners, weight) in enumerate(SEAT):
    for letter, x, y, z in corners:
        name, own = f"seat{row}{letter}", base.HIPS if letter == "m" else weight
        if his := {"seat1d": "glute0", "seat1s": "glute1", "seat1m": "glute2"}.get(name):  # Points without polygons must not be left over.
            points[name] = points[his]
            verts[points[name]], base.weights[points[name]] = Vector((x, y, z)), own
        else:
            base.add(name, (x, y, z), own)
verts[points["fork4"]] = Vector((0, -.050, .868))
seat_faces = [
    "band1 groin1 seat0f side0", "groin1 seat1f seat0f", "groin1 topb seat2f seat1f", "seat2f topb topc seat2c", "seat2c topc seat3h seat2h", "topc topd seat3h",
    "side0 seat0f seat0c side1", "side1 seat0c seat0h side2", "side2 seat0h seat0d", "side2 seat0d seat0s side3", "side3 seat0s seat0i", "side3 seat0i seat0m side4",
    *(f"seat{row}{a} seat{row + 1}{a} seat{row + 1}{b} seat{row}{b}" for row in (0, 1) for a, b in zip("fchdsi", "chdsim")),
    *(f"seat2{a} seat3{a} seat3{b} seat2{b}" for a, b in zip("hdsi", "dsim")),
    *(f"seat3{a} seat4{a} seat4{b} seat3{b}" for a, b in zip("dsi", "sim")),
    "seat3h topd seat4d seat3d", "seat4d topd tope seat4s", "seat4s tope seat4i", "seat4i tope fork4 seat4m",
]
seats = ["band1 groin1 topb topc side1 side0", "side1 topc topd glute0 side2", "side2 glute0 glute1 side3", "side3 glute1 glute2 side4", "glute0 topd glute1", "glute1 topd tope", "glute1 tope fork4 glute2"]

# The bust: a low dome of two rings and a middle, round against the chest. They are
# wide, nearly meet in the middle, and are fullest on that side and above.
# From above it slopes straight off the chest, and it is round only below.
# Its twelve corners start at the top and go round by the outside.
CHEST_EDGE = "bust_top arm1p pec2 under2 under1 under0 pec0 sternum".split()
base.add("bust_top", (.070, .040, 1.354), base.CHEST)
for ring, (out, inner, outer, over, under) in enumerate(((0, .060, .050, .076, .060), (.62, .054, .057, .052, .049), (.90, .034, .036, .028, .027))):
    for i, behind in enumerate((.052, .044, .040, .038, .050, .080, .094, .096, .092, .084, .074, .062)):
        across, up = math.sin(i * math.pi / 6), math.cos(i * math.pi / 6)
        full = (out + (ring == 1) * .12 * max(-across, 0)) * (1 - (0, .14, .07)[ring] * max(up, 0))
        base.add(f"bust{ring}_{i}", (.066 + (outer if across > 0 else inner) * across, behind + (.126 - behind) * full,
                                     1.254 - .006 * out + (over if up > 0 else under) * up), base.CHEST)
bust_faces = []
for i in range(4):  # Three corners of the bust for every two points of the chest.
    a, b, c = (CHEST_EDGE[(2 * i + k) % 8] for k in range(3))
    k = 3 * i
    bust_faces += [f"{a} {b} bust0_{k + 1} bust0_{k}", f"{b} bust0_{k + 2} bust0_{k + 1}", f"{b} {c} bust0_{(k + 3) % 12} bust0_{k + 2}"]
cup_faces = [f"bust{ring}_{i} bust{ring}_{(i + 1) % 12} bust{ring + 1}_{(i + 1) % 12} bust{ring + 1}_{i}" for ring in range(2) for i in range(12)]
bust_faces += [cup_faces.pop(i) for i in (11, 10, 9, 8)][1:3]  # Bare above, towards the middle.
bust_faces += ["bust0_11 bust0_0 bust1_11", "bust0_8 bust0_9 bust1_9"]
cup_faces += ["bust0_0 bust1_0 bust1_11", "bust0_8 bust1_9 bust1_8"]
base.add("bust_middle", (.067, .127, 1.246), base.CHEST)
cup_faces += [f"bust2_{i} bust2_{(i + 1) % 12} bust_middle" for i in range(12)]

NEW_FACES = {
    "base0 base1 neck1": "base0 base1 throat1 throat0",
    "base0 neck1 neck0": "throat0 throat1 neck1 neck0",
    **{f"base{i} base{i + 1} neck{i + 1} neck{i}": f"base{i} base{i + 1} throat{i + 1} throat{i}, throat{i} throat{i + 1} neck{i + 1} neck{i}" for i in range(1, 6)},
    **{old: seat_faces[i] if i < len(seats) - 1 else ",".join(seat_faces[i:]) for i, old in enumerate(seats)},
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
rims = {}  # The edges of the cups.
for n in cups:
    for a, b in zip(base.faces[n], base.faces[n][1:] + base.faces[n][:1]):
        rims.setdefault(frozenset((a, b)), []).append((verts[a], verts[b]))
rims = [np.array(uses[0]) for uses in rims.values() if len(uses) == 1]
# pec1 is no longer used. Its place goes to the last point.
last = len(verts) - 1
verts[points["pec1"]], base.weights[points["pec1"]] = verts[last], base.weights[last]
base.faces[:] = [tuple(points["pec1"] if i == last else i for i in f) for f in base.faces]
verts.pop(), base.weights.pop()
points[next(name for name, i in points.items() if i == last)] = points["pec1"]



def smooth(chosen, banded):
    """Rounds the body: new points follow the curve that the old ones lie on. Chosen faces are split round their
    middle, and banded ones only across, which adds a ring to a tube for half the polygons."""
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

    names = {i: name for name, i in points.items()}
    torso = lambda corners: "navel" if any(names[i].startswith(("rib", "waist", "navel")) for i in corners) else "smooth"
    edges, uses = {}, {}
    for f in base.faces:
        for a, b in zip(f, f[1:] + f[:1]):
            uses.setdefault(frozenset((a, b)), []).append(f)
    chosen_faces = {base.faces[n] for n in chosen | banded}
    for n in sorted(chosen | banded):
        f = base.faces[n]
        for a, b in zip(f, f[1:] + f[:1]):
            level = abs(verts[a].z - verts[b].z) < .3 * (verts[a] - verts[b]).length
            if frozenset((a, b)) not in edges and not (level and n in banded):
                # Where the rounding ends, the edge stays straight, or it would stick out as a ledge.
                inside = all(g in chosen_faces for g in uses[frozenset((a, b))])
                edges[frozenset((a, b))] = middle(f"{torso((a, b))}_edge{len(edges)}", (a, b), .8 if inside else 0)
    for n, f in enumerate(list(base.faces)):
        ring = [i for a, b in zip(f, f[1:] + f[:1]) for i in (a, edges.get(frozenset((a, b)))) if i is not None]
        if n in chosen:
            # build() sorts faces into meshes by the names of their points.
            centre = middle(f"{torso(f)}_centre{n}", f)
            parts = [(ring[k - 1], ring[k], ring[k + 1], centre) for k in range(0, len(ring), 2)]
        elif n in banded:
            own = {edges[frozenset((a, b))] for a, b in zip(f, f[1:] + f[:1]) if abs(verts[a].z - verts[b].z) >= .3 * (verts[a] - verts[b]).length}
            i, j = (k for k, point in enumerate(ring) if point in own)
            parts = [tuple(ring[i:j + 1]), tuple(ring[j:] + ring[:i + 1])]
        else:
            parts = [tuple(ring)]
        base.faces[n] = parts[0]
        if n in base.boxer_faces:
            base.boxer_faces.update(range(len(base.faces), len(base.faces) + len(parts) - 1))
        base.faces.extend(parts[1:])


def within(*patterns):
    """The faces whose points all have names like one of these."""
    own = [{i for name, i in points.items() if re.match(pattern, name)} for pattern in patterns]
    return {n for n, f in enumerate(base.faces) if any(set(f) <= some for some in own)}


smooth(set(), within(r"waist|navel|band|side", r"top[a-g]|hem"))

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

# Everything above was laid out before she got her height. Her stomach is longer than that, and her chest sits a little
# further back. The arms and the head move along whole. Paint still goes by the first layout, so that it lands on whole pixels.
FORWARD, LONGER = -.005, 2 / DENSITY


def settle(z):
    """How far a spot this high on the upright body moves forward and up."""
    t = np.clip((z - .945) / .300, 0, 1)
    return FORWARD * t * t * (3 - 2 * t), LONGER * np.clip((z - 1.020) / .120, 0, 1)


def on_arm(p):
    side, z = np.abs(p[:, 0]), p[:, 2]
    return (z > .68) & (z < 1.29) & (side > np.interp(z, (.88, .95, 1.00, 1.04, 1.12, 1.17, 1.22), (.168, .157, .142, .128, .112, .110, .118)))


def upright(p):
    """Where spots on the finished body are on the upright one."""
    side, z = np.abs(p[:, 0]), p[:, 2]
    level = np.linspace(.9, 1.3, 401)
    was = np.interp(z, level + settle(level)[1], level)
    was = np.where(z > 1.3, z - LONGER, np.where(z < .9, z, was))
    arm = on_arm(p)
    was = np.where(arm, z - LONGER, was)
    return np.stack([p[:, 0], p[:, 1] - np.where(arm, FORWARD, settle(was)[0]), was], 1)


upright_verts = [v.copy() for v in verts]
ARMS = {"upper_arm", "forearm", "hand", "fingers", "tips", "thumb", "elbow", "shoulder"}
for i, v in enumerate(verts):
    on, up = settle(9 if ARMS & set(base.weights[i]) else v.z)
    verts[i] = Vector((v.x, v.y + on, v.z + up))
for bone, (parent, *joints) in list(base.BONES.items()):
    base.BONES[bone] = (parent, *(j + Vector((0, *settle(9 if bone[:-2] in ARMS else j.z))) for j in joints))

# --- Paint ---------------------------------------------------------------------------
# As in paint_character.py: the right half of the face, from the centre line out.
FACE = """
...dddddd
...wkpkwd
...wkpkw.
...wiiiw.
.........
.........
.........
.........
.........
.........
mmn......
o........
"""
FACE_TOP = 216 - 16
COLORS = FACE_COLORS | {"m": "84403f", "n": "a8674f", "o": "b4745a"}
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


def garment_pick(colors, tone):
    codes = np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in colors])
    return codes[np.clip(tone, 0, len(colors) - 1).astype(int)]


def underwear(result, p, n, soft, cloth):
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    at = np.stack([side, forward, z], 1)
    column, row = np.floor(side * DENSITY + .5), np.floor(z * DENSITY + .5)
    pick = garment_pick
    # Underwear. The cups are whole polygons, so their edges are clean. The band fills everything under and between them,
    # rises to the cups at the sides and narrows round the back, so it is all one piece. It has a frilled hem and is laced
    # in the middle. The briefs are small, and hang from one thin string that sits high on each hip.
    ahead, pixel = forward > -.01, 1 / DENSITY
    near = np.full(len(p), 9.0)
    for a, b in rims:
        t = np.clip((at - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        near = np.minimum(near, np.linalg.norm(at - a - t[:, None] * (b - a), axis=1))
    frill = 1.170 + pixel * (np.mod(np.floor((side + forward) * DENSITY), 3) == 0)
    wing = np.interp(forward, [-.070, .030], [1.200, 1.250])
    band = (side < .106 + np.maximum(1.250 - z, 0) * .4) & (z > np.where(ahead, frill, 1.178)) & (z < wing)
    band &= (side < .09) | (n[:, 0] * np.sign(p[:, 0]) > -.2)  # Not the inside of the arms.
    straps = (np.abs(side - .0625) < .0058) & (z > np.where(ahead, 1.300, 1.195)) & (z < 1.42)
    straps &= ~(ahead & (z < 1.350) & (side > .0640) & (n[:, 0] * np.sign(p[:, 0]) > .30))  # The slope beside the cup would smear it.
    def briefs(grow):
        before = (z < .934 + .14 * side + grow) & (z > .866 + np.maximum(side - .020, 0) * 1.95 - grow)
        behind = (z < .974 - .06 * side + grow) & (z > .858 + np.maximum(side - .014, 0) * 1.45 - grow)
        return np.where(ahead, before, behind) & (side < .095)
    way = np.arctan2(side, forward + .01)  # From straight ahead round to straight behind.
    strings = (way > .44) & (way < 2.72) & (np.abs(z - np.interp(way, (.44, 1.45, 2.72), (.941, .992, .966))) < .0046) & (side < .170)
    lace = cloth | band | briefs(0)
    edge = (cloth & (near < .006) & (z > 1.250)) | (briefs(0) & ~briefs(-pixel)) | (band & ~cloth & ((z < 1.180) | (z > wing - pixel)))
    weave = 2.6 + np.where(band & ~cloth, .3, .7) * soft[:, 2] - 1.0 * edge
    weave = np.where(lace, weave, 1.6)
    laced = ahead & (z > 1.185) & (z < 1.240) & (column == np.mod(row, 2))
    result = np.where((lace | straps | strings)[:, None], pick(LINGERIE, np.where(laced, 4, weave)), result)
    knot = ahead & (column >= 6) & (column <= 7) & (np.abs(z - .940) < .008) & (soft[:, 1] > 0)  # Where the strings are tied.
    result[knot] = pick(LINGERIE, np.full(knot.sum(), 4))
    return result


def thrall(result, p, n, soft, cloth):
    """Strips of undyed cloth: one wound round the chest and gathered in the middle, one between the legs, tied at the hips."""
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    ahead, pixel = forward > -.01, 1 / DENSITY
    row = np.floor(z * DENSITY + .5)
    line = lambda level, thick=.6: np.abs(z - level) < pixel * thick
    # The chest: from under the bust to over it, dipping in the middle.
    mid = np.clip(1 - side / .085, 0, 1)
    top = np.where(ahead, 1.287 - .012 * mid, 1.260)
    low = np.where(ahead, 1.188 + .005 * mid, 1.194)
    chest = (z > low) & (z < top) & (side < np.where(forward > .005, .116, .108 + np.maximum(1.250 - z, 0) * .4))
    chest &= (side < .09) | (n[:, 0] * np.sign(p[:, 0]) > -.2)  # Not the inside of the arms.
    chest |= cloth & (z < top)
    weave = 2.4 + .7 * soft[:, 2]
    for level, bend in ((1.266, -.40), (1.214, .20)):  # Folds run in to where it is gathered.
        weave -= chest & ahead & line(1.238 + (level - 1.238) * (1 - .62 * mid) + bend * .010 * mid) & (side > .004)
    for level in (1.214, 1.236):
        weave -= chest & ~ahead & line(level + .10 * (side - .05))
    weave += chest & ahead & (np.abs(z - 1.256) < .009) & (side > .035) & (side < .085)
    weave -= 1.0 * (chest & ((z < low + pixel) | (z > top - pixel)))
    weave -= 1.0 * (chest & ahead & (side < pixel * 1.5) & (np.abs(z - 1.238) < .016))
    # The hips: a wide front narrowing between the legs, a small triangle behind that runs into a thin strip, and a band up to a knot at each side.
    way = np.arctan2(side, forward + .01)  # From straight ahead round to straight behind.
    level = np.interp(way, (.55, 1.45, 2.65), (.940, .985, .966))
    band = (way > .50) & (way < 2.72) & (np.abs(z - level) < .0125) & (side < .172)
    before = (z < .936 + .16 * side) & (z > .866 + np.maximum(side - .022, 0) * 1.22) & (side < .090)
    strip = np.interp(z, (.900, .930, .966), (.011, .017, .050))  # Half as wide as it is behind.
    behind = (z < .972) & (z > .850) & (side < strip)
    front = np.where(ahead, before, behind)
    hips = band | front
    weave -= band & ~front & (np.abs(z - level + .003) < pixel * .55)
    folds = np.abs(np.mod(side * DENSITY - (z - .868) * DENSITY * .42 * np.sign(side - .02) + .5, 5) - .5) < .8
    weave -= front & ahead & folds & (z < .930) & (side > .008)
    weave -= .9 * (before & ahead & ((z > .936 + .16 * side - pixel) | (z < .866 + np.maximum(side - .022, 0) * 1.22 + pixel * .9)))
    weave -= .9 * (behind & ~ahead & (side > strip - pixel * .9) & (z > .905))
    result = np.where((chest | hips)[:, None], garment_pick(THRALL, weave), result)
    # A knot on each hip: two loops and two loose ends.
    KNOT = """
##.##
##.##
..#..
.#.#.
.#.#.
"""
    across, down = np.floor(forward * DENSITY + 1).astype(int) + 2, 128 - row.astype(int)
    rows = KNOT.split()
    tied = (n[:, 0] * np.sign(p[:, 0]) > .5) & (side > .11) & (side < .172) & np.array([0 <= d < 5 and 0 <= a < 5 and rows[d][a] == "#" for d, a in zip(down, across)])
    return np.where(tied[:, None], garment_pick(THRALL, np.where(down == 2, 1, np.where(down < 2, 4, 3))), result)


def one_piece(result, p, n, soft, cloth):
    """A swimsuit cut: a scooped neck on thin straps, gathered at the waist, and cut high on the hips."""
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    ahead, pixel = forward > -.01, 1 / DENSITY
    on = lambda distance: np.abs(distance) < pixel * .55
    neck = np.where(ahead, 1.262 + .080 * (side / .066) ** 2.6, 1.150 + .130 * (side / .073) ** 2.4)
    out = np.where(forward > .005, np.interp(z, (1.285, 1.345), (.130, .086)), np.interp(z, (1.235, 1.300), (.124, .078)))
    out = np.where(z < 1.250, np.interp(z, (.900, .966, 1.050, 1.160, 1.250), (.185, .172, .142, .130, .128)), out)
    leg = np.where(ahead, .862 + np.maximum(side - .016, 0) * 2.38, .854 + np.maximum(side - .016, 0) * .80 + np.maximum(side - .062, 0) * 2.98)
    worn = (z > leg) & (z < neck) & (z < np.where(ahead, 1.346, 1.300)) & (side < out)
    worn &= (side < .09) | (z < 1.0) | (n[:, 0] * np.sign(p[:, 0]) > -.2)  # Not the inside of the arms.
    straps = (np.abs(side - .070) < .0075) & (z > np.where(ahead, 1.325, 1.220)) & (z < 1.43)
    weave = 2.6 + .8 * soft[:, 2]
    # Gathered at the sides: folds that run in and sag towards the middle.
    way = np.arctan2(side, forward + .01)  # From straight ahead round to straight behind.
    for level, near in ((1.092, .95), (1.070, .55), (1.048, .80), (1.026, .30), (1.004, .60)):
        at = level - .012 * np.cos(way)
        weave -= on(z - at) & (way > near) & (way < 2.5)
        weave += on(z - at - pixel) & (way > near + .15) & (way < 2.2)
    weave -= ahead & on(z - .980 + .012 * np.cos(way))
    weave -= (z < leg + pixel * 1.1) | (z > neck - pixel * 1.1) | (side > out - pixel) & (z > 1.290)
    return np.where((worn | straps)[:, None], garment_pick(SUIT, np.where(worn, weave, 2)), result)

# Lace: small flowers on a net. # is thick thread, + is thin.
FLOWERS = np.array([[".+#".index(c) for c in line] for line in """
..##...+..
.#++#.+.+.
.#++#+...+
..##+.....
.+.+..##.+
+...+#++#.
.+.+.#++#.
..+...##.+
""".split()])


def lace(result, p, n, soft, cloth):
    """See-through lace edged with ribbon: a bra hung from a choker, a garter belt, and bands round the thighs.

    The skin shows between the threads. The cups and briefs are lined, so they hardly let any through.
    """
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    at = np.stack([side, forward, z], 1)
    ahead, pixel = forward > -.01, 1 / DENSITY
    way = np.arctan2(side, forward + .01)  # From straight ahead round to straight behind.
    round_ = np.where(np.abs(soft[:, 0]) > .75, forward, side)
    column, row = np.floor(round_ * DENSITY + .5).astype(int), np.floor(z * DENSITY + .5).astype(int)
    scallop = pixel * np.array([0, 1, 2, 2, 1, 0])[column % 6]
    line = lambda value, target, thick=.9: np.abs(value - target) < pixel * thick
    def ribbon(start, end, thick=.0052):
        a, b, q = np.array(start), np.array(end), np.stack([side, z], 1)
        t = np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        return np.linalg.norm(q - a - t[:, None] * (b - a), axis=1) < thick
    near = np.full(len(p), 9.0)
    for a, b in rims:
        t = np.clip((at - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        near = np.minimum(near, np.linalg.norm(at - a - t[:, None] * (b - a), axis=1))
    outside = (side < .09) | (n[:, 0] * np.sign(p[:, 0]) > -.2)  # Not the inside of the arms.

    # The bra: low in the middle, its bound edge slants up and out to the shoulder straps. The band has a fringe under it.
    cups_top = 1.256 + .74 * np.maximum(side - .010, 0)
    cup = cloth & (z < cups_top)
    band = ~cloth & ahead & (z > 1.172 - scallop) & (z < np.interp(side, (0, .030, .085, .100, .116), (1.262, 1.222, 1.250, 1.312, 1.300))) & (side < .112 + np.maximum(1.250 - z, 0) * .3) & outside
    band |= ~ahead & (z > 1.186) & (z < 1.214) & (side < .125) & outside
    trim = (cup & (z > cups_top - pixel * 1.25)) | (ahead & (side < .115) & (near < np.where(cloth, .0050, .0085)) & (z > 1.180) & (z < 1.256)) | (band & ahead & line(z, 1.180)) | (band & ~ahead & ((z < 1.193) | (z > 1.207)))
    outer = np.where(ahead, np.interp(z, (1.310, 1.390), (.101, .090)), np.interp(z, (1.207, 1.390), (.080, .090)))
    trim |= (np.abs(side - outer) < .0055) & (z > np.where(ahead, 1.306, 1.207)) & (z < 1.43)
    # From the choker, over the slanted edge and down the outside of each cup.
    harness = ahead & (z < 1.416) & (ribbon((0, 1.396), (0, 1.420), .0065) | ribbon((0, 1.400), (.056, 1.302), .0056) | ribbon((.056, 1.302), (.086, 1.226), .0046))
    shadow = cup & ~harness & ribbon((.058, 1.300), (.086, 1.226), .0110)
    trim |= harness
    trim |= (side < .060) & np.isin(row, (181, 182, 183)) & (forward > -.11) & (forward < .045)

    # The garter belt: high on the waist, arched over the stomach, with a point where each garter hangs.
    top = 1.030 + scallop
    bottom = np.where(ahead, np.interp(side, (0, .035, .078, .128), (.990, .984, .956, .988)), np.interp(side, (0, .070, .128), (.986, .962, .988)))
    belt = (z > bottom) & (z < top) & (side < .150)
    trim |= belt & ((z < bottom + pixel * 1.3) | line(z, 1.024, .6))
    trim |= belt & ahead & ribbon((.100, 1.024), (.052, .974), .0045)
    # The briefs, joined to it by two ribbons a side.
    before = (z < .930 + .20 * side) & (z > .866 + np.maximum(side - .018, 0) * 1.95)
    strip = np.interp(z, (.900, .930, .966), (.012, .018, .050))
    behind = (z < .966) & (z > .850) & (side < strip)
    briefs = np.where(ahead, before, behind) & (side < .080)
    trim |= before & ahead & (z < .866 + np.maximum(side - .018, 0) * 1.95 + pixel * 1.1) & (side > .016)
    trim |= behind & ~ahead & (side > strip - pixel)
    trim |= ahead & (z > .915) & (z < .975) & (ribbon((.040, .925), (.070, .962), .0042) | ribbon((.022, .932), (.050, .974), .0042))
    # Garters down to a pair of thin bands round each thigh.
    legs = side < .20
    trim |= legs & (np.abs(side - .082) < .0050) & (z > .760) & (z < bottom + pixel)
    trim |= legs & np.isin(row, (93, 94, 97, 98))

    thread = FLOWERS[row % 8, column % 10]
    lined = cup | briefs
    worn = lined | band | belt
    edge = (belt & (z > top - pixel)) | (band & ahead & (z < 1.172 - scallop + pixel))
    cover = np.where(edge, .95, np.where(lined[:, None], (.82, .88, .95), (.16, .52, .92))[np.arange(len(p)), thread])
    ribbons, threads = garment_pick(LACE, 3 + .8 * soft[:, 2]), garment_pick(LACE, 2.6 + .8 * soft[:, 2])
    result = np.where(worn[:, None], np.round(result * (1 - cover[:, None]) + threads * cover[:, None]).astype(int), result)
    result = np.where(trim[:, None], ribbons, result)
    return np.where((shadow & ~trim)[:, None], np.round(result * .86).astype(int), result)


def tactical(result, p, n, soft, cloth):
    """A leather harness with steel rings, over a plain bra and briefs with a mesh top."""
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    ahead, pixel = forward > -.01, 1 / DENSITY
    way = np.arctan2(side, forward + .01)  # From straight ahead round to straight behind.
    column, row = np.floor(side * DENSITY + .5).astype(int), np.floor(z * DENSITY + .5).astype(int)
    depth = np.floor(forward * DENSITY + .5).astype(int)
    outside = (side < .09) | (n[:, 0] * np.sign(p[:, 0]) > -.2)  # Not the inside of the arms.
    under = lambda which, ramp, tone: np.where(which[:, None], garment_pick(ramp, tone), result)

    # The bra: rounded tops that dip in the middle, a plain band behind, and strings tied round the neck.
    cups_top = np.interp(side, (0, .012, .035, .060, .085, .116), (1.258, 1.260, 1.300, 1.330, 1.322, 1.290))
    bra = (cloth & (z < cups_top)) | (ahead & (row >= 152) & (z < np.interp(side, (0, .030, .090, .116), (1.258, 1.240, 1.270, 1.290))) & (side < .116) & outside)
    bra |= ~ahead & (row >= 153) & (z < np.interp(way, (1.6, 2.2), (1.262, 1.236))) & (side < .122) & outside
    strings = ahead & (z > 1.318) & (z < 1.415) & (np.abs(side - np.interp(z, (1.325, 1.400), (.068, .040))) < .0040)
    # The briefs: solid below, mesh above, with a band over the hips and a small bow.
    level = np.interp(way, (.55, 1.45, 2.65), (.936, .966, .958))
    band = (np.abs(z - level) < .0115) & (side < .172) & (z < 1.0)
    before = ahead & (z < .932 + .12 * side) & (z > .864 + np.maximum(side - .022, 0) * 1.15) & (side < .090)
    behind = ~ahead & (z < .966) & (z > .854 + np.maximum(side - .016, 0) * 1.20) & (side < .100)
    mesh = before & (row > 115) & (z < .925 + .12 * side)
    weave = 1.9 + .8 * soft[:, 2]
    weave -= bra & (z > cups_top - pixel) & cloth
    weave -= (before | behind) & (side > .020) & (z < np.where(ahead, .864 + np.maximum(side - .022, 0) * 1.15, .854 + np.maximum(side - .016, 0) * 1.20) + pixel)
    bare = result
    result = under(bra | strings | band | before | behind, FABRIC, weave)
    net = np.where((column + row) % 2 == 0, .92, .58)[:, None]
    result = np.where(mesh[:, None], np.round(bare * (1 - net) + garment_pick(FABRIC, weave) * net).astype(int), result)
    result = under(ahead & (((column == 2) & np.isin(row, (119, 120))) | ((column == 1) & (row == 119)) | ((column == 1) & (row == 117))), FABRIC, np.full(len(p), 4))

    # The leather. Every strap catches light along its top or middle.
    legs = side < .20
    ring = lambda across, up: (np.maximum(np.abs(column - across), np.abs(row - up)) == 2) & ~((np.abs(column - across) == 2) & (np.abs(row - up) == 2))
    hole = lambda across, up: np.maximum(np.abs(column - across), np.abs(row - up)) < 2
    CHEST, HIP = (178, 169, 158, 147), (8, 120)
    choker = np.isin(row, (181, 182, 183)) & (forward > -.11) & (forward < .045) & (side < .07)
    middle = ahead & (column <= 1) & (row <= 180) & (row >= 147)
    ribs = np.interp(way, (0, 1.2, 3.1), (1.150, 1.108, 1.112))
    chest = (np.abs(z - ribs) < .0118) & (side < .13) & outside
    belt = (row >= 128) & (row <= 134) & (side < .150)
    down = legs & (np.abs(column - 8) <= 1) & (row >= 98) & (row <= 128)
    cuff = legs & (row >= 93) & (row <= 99)
    gaps = ahead & np.any([hole(0, up) for up in CHEST], axis=0) | hole(*HIP)
    leather = (choker | middle | chest | belt | down | cuff) & ~gaps
    tone = 2.2 + .7 * soft[:, 2]
    tone += choker & (row == 183) | chest & (z > ribs + .004) | (belt & (row == 134)) | (cuff & (row == 99))
    tone += (middle & (column == 0) | down & (column == 8)) * .8
    tone -= 1.2 * (belt & (row == 131) | cuff & (row == 96))  # Two layers, one over the other.
    edge = (middle | down) & ~belt & ~cuff & (np.abs(column - np.where(down, 8, 0)) == 1)
    tone -= .7 * edge
    result = under(leather, LEATHER, tone)

    # The steel: rings, rivets, a buckle in front and one on the outside of each thigh.
    steel = ahead & np.any([ring(0, up) for up in CHEST], axis=0) | legs & ring(*HIP)
    steel |= ahead & (column == 0) & np.isin(row, (174, 164, 153))
    steel |= legs & (column == 8) & np.isin(row, (133, 126, 123, 117, 101, 98))
    buckle = ahead & (np.maximum(column, np.abs(row - 131)) == 2)
    buckle |= ahead & np.isin(column, (4, 6)) & (row >= 129) & (row <= 132)
    out = legs & (n[:, 0] * np.sign(p[:, 0]) > .5)
    buckle |= out & (np.maximum(np.abs(depth - 2), np.abs(row - 96)) == 2)
    buckle |= out & np.isin(depth, (-3, -6)) & (row >= 94) & (row <= 97)
    return under(steel | buckle, STEEL, 1.4 + soft[:, 2] + .8 * (row % 2))


def nightgown(result, p, n, soft, cloth):
    """Satin cups on ruffled straps, a lace band, and a sheer pleated skirt with briefs under it.

    The skirt stops where the legs part. Any longer and it would look like shorts.
    """
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    ahead, pixel = forward > -.01, 1 / DENSITY
    way = np.arctan2(side, forward + .01)  # From straight ahead round to straight behind.
    round_ = np.where(np.abs(soft[:, 0]) > .75, forward, side)
    column, row = np.floor(round_ * DENSITY + .5).astype(int), np.floor(z * DENSITY + .5).astype(int)
    outside = (side < .09) | (z < 1.0) | (n[:, 0] * np.sign(p[:, 0]) > -.2)  # Not the inside of the arms.
    body = outside & (side < np.interp(z, (.80, .95, 1.02, 1.16, 1.25), (.190, .172, .155, .126, .116)))
    wave = pixel * np.array([0, 1, 1, 0])[column % 4]
    shade = .8 * soft[:, 2]

    # The briefs, then the skirt over them: pleats that fall from the band, closer together where the cloth lies double.
    level = np.interp(way, (.55, 1.45, 2.65), (.938, .966, .958))
    briefs = (np.abs(z - level) < .0080) & (side < .172)
    briefs |= ahead & (z < .934 + .12 * side) & (z > .866 + np.maximum(side - .020, 0) * 1.35) & (side < .085)
    briefs |= ~ahead & (z < .962) & (z > .854 + np.maximum(side - .016, 0) * 1.20) & (side < .100)
    result = np.where(briefs[:, None], garment_pick(SATIN, 2.4 + shade), result)
    hem = .874 + wave
    skirt = body & (z > hem) & (z < 1.180)
    wide = np.interp(z, (.870, .966, 1.024, 1.083, 1.160), (.156, .138, .113, .086, .093))
    middle, deep = np.interp(z, (.870, 1.0, 1.083, 1.160), (0, .005, .022, .016)), np.interp(z, (.870, 1.0, 1.083, 1.160), (.105, .088, .071, .086))
    fold = np.mod(np.arctan2(side / wide, (forward - middle) / deep) * 2.55 + .15, 1)
    cover = np.where(fold < .30, .66, np.where(fold < .68, .46, .32)) + .08 * (z < .92)
    sheer = garment_pick(SATIN, np.where(fold < .30, 3.4, 2.6) + shade)
    result = np.where(skirt[:, None], np.round(result * (1 - cover[:, None]) + sheer * cover[:, None]).astype(int), result)
    result = np.where((skirt & (z < hem + pixel * 1.9))[:, None], garment_pick(SATIN, 3.6 + shade), result)

    # The band: lace between two ribbons, seamed under each cup, with a frill where the skirt starts.
    band = body & (z > 1.176) & (z < np.where(ahead, np.interp(side, (0, .030, .085, .116), (1.262, 1.224, 1.250, 1.290)), 1.222)) & ~cloth
    laced = np.array([.55, .74, .94])[FLOWERS[row % 8, column % 10]]
    result = np.where(band[:, None], np.round(result * (1 - laced[:, None]) + garment_pick(SATIN, 2.8 + shade) * laced[:, None]).astype(int), result)
    seam = band & ((row == 151) | ahead & (np.abs(side - .046) < pixel * .55) | ~ahead & (z > 1.222 - pixel * 1.2))
    result = np.where(seam[:, None], garment_pick(SATIN, 3.4 + shade), result)
    frill = body & np.isin(row, (148, 149, 150)) & ~((row == 148) & (column % 3 == 1))
    result = np.where(frill[:, None], garment_pick(SATIN, 3.3 + shade - 1.4 * (column % 3 == 1)), result)

    # The cups: plain satin, edged with a ruffle that slants out to the straps.
    cups_top = np.interp(side, (0, .012, .050, .090, .116), (1.258, 1.262, 1.300, 1.322, 1.322))
    cup = cloth & (z < cups_top + wave)
    weave = 2.5 + shade - 1.0 * (z < cups_top - pixel * 2.4) * (z > cups_top - pixel * 3.6)
    weave = np.where(z > cups_top - pixel * 2.4, 3.6 + shade - .9 * (column % 4 == 0), weave)
    result = np.where(cup[:, None], garment_pick(SATIN, weave), result)
    # The straps, with a ruffle standing out along the outside.
    inner = np.where(ahead, np.interp(z, (1.310, 1.390), (.086, .074)), .074)
    strap = (z > np.where(ahead, 1.300, 1.215)) & (z < 1.43) & (side > inner - .0055) & ~cup
    ruffle = strap & (side < inner + .0265 - pixel * (row % 3 == 0)) & (z > np.where(ahead, 1.312, 1.290)) & (n[:, 2] > -.5)
    along = np.where(np.abs(soft[:, 2]) > .75, np.floor(forward * DENSITY + .5).astype(int), row)
    result = np.where(ruffle[:, None], garment_pick(SATIN, 3.2 + shade - 1.3 * (along % 3 == 0)), result)
    result = np.where((strap & (side < inner + .0055))[:, None], garment_pick(SATIN, 2.0 + shade), result)

    # A keyhole between the cups, tied over with a bow.
    across = np.floor(side * DENSITY + .5).astype(int)
    keyhole = ahead & ~cloth & (across <= 1) & np.isin(row, (156, 157, 158))
    result = np.where(keyhole[:, None], garment_pick(["b9805f"], np.zeros(len(p))), result)
    bow = ahead & ((across == 0) & (row == 160) | (across == 1) & np.isin(row, (160, 161)) | (across == 2) & np.isin(row, (159, 160, 161)))
    return np.where(bow[:, None], garment_pick(SATIN, np.where(across == 0, 1, 4)), result)


def tied_briefs(p, n, small=False):
    """Small briefs on strings that tie at the hips: where the cloth, the strings, the knots and the ends of the knots are."""
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    ahead = forward > -.01
    way = np.arctan2(side, forward + .01)  # From straight ahead round to straight behind.
    top, before, behind = (.922, (.018, 2.15), (.012, 2.20)) if small else (.928, (.020, 1.65), (.014, 1.45))
    before = (z < top + .20 * side) & (z > .866 + np.maximum(side - before[0], 0) * before[1]) & (side < .080)
    behind = (z < top + .040 - .04 * side) & (z > .854 + np.maximum(side - behind[0], 0) * behind[1]) & (side < .090)
    first, last, low, thick = (.42, 2.78, .932, .0044) if small else (.50, 2.70, .940, .0054)
    string = (way > first) & (way < last) & (np.abs(z - np.interp(way, (first, 1.45, 2.65), (low, .986, top + .035))) < thick) & (side < .172)
    KNOT = """
##.##
#.#.#
##.##
.#.#.
.#.#.
.o.o.
"""
    rows = KNOT.split()
    across, down = np.floor(forward * DENSITY + 1).astype(int) + 2, 128 - np.floor(z * DENSITY + .5).astype(int)
    hip = (n[:, 0] * np.sign(p[:, 0]) > .5) & (side > .11) & (side < .172)
    code = np.array([rows[d][a] if 0 <= d < 6 and 0 <= a < 5 else "." for d, a in zip(down, across)])
    return np.where(ahead, before, behind), string, hip & (code == "#"), hip & (code == "o")


def kitty(result, p, n, soft, cloth):
    """A frilled band round the chest with a cat's face cut out of it, a collar with a bell, and briefs with ears."""
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    ahead, pixel = forward > -.01, 1 / DENSITY
    round_ = np.where(np.abs(soft[:, 0]) > .75, forward, side)
    column, row = np.floor(round_ * DENSITY + .5).astype(int), np.floor(z * DENSITY + .5).astype(int)
    across = np.floor(side * DENSITY + .5).astype(int)
    outside = (side < .09) | (n[:, 0] * np.sign(p[:, 0]) > -.2)  # Not the inside of the arms.
    skin, shade = result, .8 * soft[:, 2]
    wave = pixel * (column % 3 == 0)

    top, low = np.where(ahead, 1.316, 1.272) - wave, np.where(ahead, 1.166, 1.174) + wave
    chest = (z > low) & (z < top) & (side < np.where(z > 1.25, .129, .127 + (1.250 - z) * .3)) & (outside | cloth)
    weave = np.zeros(len(p))
    # Elastic near both edges: a dark line, a frill beyond it, and gathers running in from it.
    weave -= np.isin(row, np.array([165, 152])) & ahead | np.isin(row, np.array([160, 153])) & ~ahead
    frill = np.where(ahead, (row > 165) | (row < 152), (row > 160) | (row < 153))
    weave += np.where(frill, .9 - 1.2 * (column % 3 == 1), 0)
    weave -= .9 * (~frill & (column % 4 == 2) & np.where(ahead, (row > 162) | (row < 155), (row > 158) | (row < 155)))
    weave = 2.0 + shade + weave * chest
    briefs, string, knot, ends = tied_briefs(p, n)
    ears = ahead & (z >= .925) & (across >= 1) & (across <= 5) & (z < .934 + pixel * np.array([0, 1, 2, 4, 3, 1, 0])[np.minimum(across, 6)])
    weave -= briefs & ahead & (across > 2) & (z < .866 + np.maximum(side - .020, 0) * 1.65 + pixel)
    collar = np.isin(row, (181, 182)) & (forward > -.11) & (forward < .045) & (side < .07)
    straps = ahead & (z > 1.300) & (z < 1.420) & (np.abs(side - np.interp(z, (1.310, 1.380, 1.415), (.072, .046, .036))) < .0056)
    worn = chest | briefs | ears | string | knot | collar | straps
    weave = np.where(knot, 3.4, weave)
    result = np.where(worn[:, None], garment_pick(CLOTH, weave), result)

    # The face, its right half: # is the stitching round the hole, o the hole.
    FACE = """
...#...
..#o#..
..#o#..
##oo#..
oooo#..
oooo#++
oooo#..
oooo#++
ooo#...
###....
"""
    rows, down = FACE.split(), 165 - row
    code = np.array([rows[d][c] if a and 0 <= d < 10 and c < 7 else "." for d, c, a in zip(down, across, ahead)])
    result = np.where(((code == "o") & chest)[:, None], skin, result)
    stitched = np.isin(code, ("#", "+")) & chest | ends | ahead & (across == 3) & np.isin(row, (120, 121)) & ears
    result = np.where(stitched[:, None], garment_pick(STITCH, 1 + shade), result)
    bell = ahead & (z > 1.36) & (((across <= 1) & np.isin(row, (179, 178))) | (across == 0) & np.isin(row, (180, 177)))
    return np.where(bell[:, None], garment_pick(["8a6420", "d9a93c", "f3d27a"], np.where(row == 178, np.where(across == 0, 0, 1), 1.6)), result)


def bikini(result, p, n, soft, cloth):
    """Two wide triangles that hold the bust from the side, low briefs with high legs, and strings tied behind."""
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    ahead, pixel = forward > -.01, 1 / DENSITY
    row, across = np.floor(z * DENSITY + .5).astype(int), np.floor(side * DENSITY + .5).astype(int)
    outside = (side < .09) | (n[:, 0] * np.sign(p[:, 0]) > -.2)  # Not the inside of the arms.
    # Each triangle starts by the middle, hangs from a point over the bust, and goes round its outside to the ribs.
    round_ = side + np.maximum(.075 - forward, 0) * .8  # How far out, and then back along the ribs.
    inner, outer = np.interp(z, (1.200, 1.322), (.010, .058)), np.interp(z, (1.200, 1.250, 1.322), (.195, .150, .070))
    cup = (forward > -.01) & outside & (side < .136) & (z > 1.200) & (z < 1.322) & (side > inner) & (round_ < outer)
    hem = cup & ((side < inner + pixel) | (round_ > outer - pixel * 1.3) | (z < 1.200 + pixel))
    strings = outside & (row == 154) & (side < .136)
    strings |= ahead & (z > 1.306) & (z < 1.392) & (np.abs(side - np.interp(z, (1.316, 1.386), (.063, .049))) < .0056)
    # Over the shoulders, close by the neck, and round the back of it.
    at, near = np.stack([side, forward, z], 1), np.full(len(p), 9.0)
    path = np.array([(.047, .012, 1.378), (.049, -.012, 1.387), (.051, -.038, 1.397), (.045, -.070, 1.403), (.027, -.086, 1.403), (0, -.091, 1.403)])
    for a, b in zip(path, path[1:]):
        t = np.clip((at - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        near = np.minimum(near, np.linalg.norm(at - a - t[:, None] * (b - a), axis=1))
    strings |= near < .0078
    strings &= ~((z > 1.372) & (n[:, 2] < .4) & (side < .052) & (forward > -.050))  # Never on the front of the neck.
    # Tied behind, in a small bow with two ends.
    bow = ~ahead & (((across == 1) & np.isin(row, (155, 153))) | ((across == 2) & np.isin(row, (156, 155, 152, 151))) | ((across == 3) & np.isin(row, (156, 155))))
    # The briefs: low in front, cut high over the legs, a narrow band over the hips, and behind a small triangle that runs in between the cheeks.
    top = np.where(ahead, np.interp(side, (0, .050, .090, .130, .160), (.928, .937, .954, .973, .984)), np.interp(side, (0, .160), (.974, .984)))
    def leg(side):
        return np.where(ahead, np.interp(side, (.016, .050, .090, .130, .160), (.864, .906, .938, .957, .966)), np.interp(side, (.012, .022, .045, .090, .160), (.870, .922, .948, .962, .966)))

    briefs = (side < .175) & (z < top) & (z > np.where(side < np.where(ahead, .014, .011), .845, leg(side)))
    edge = briefs & ((z > top - pixel) | (side > .014) & ((z < leg(side) + pixel) | (z < leg(side + pixel))))
    trim = hem | edge | strings | bow
    sheet = np.where(trim[:, None], garment_pick(TRIM, 2.4 + .8 * soft[:, 2] + bow), garment_pick(CLOTH, 1.9 + .8 * soft[:, 2]))
    return np.where((cup | strings | bow | briefs)[:, None], sheet, result)


GARMENT = underwear
CLOTH, STITCH = ["08080c", "121219", "1e1e28", "2d2d3a", "464658"], ["c04a86", "ee7fb4", "f9b3d3"]
TRIM = ["a9a7ad", "c9c7ca", "e2e0df", "f1efec", "fbfaf7"]  # White, on the bikini in every colour.
SATIN = ["a08a60", "c6b387", "e3d4ab", "f3e9cb", "fdf8e8"]
FABRIC = ["08080c", "101017", "191922", "262633", "3d3d50"]
LEATHER = ["0c0b0b", "1a1919", "2b2a2b", "434244", "646366"]
STEEL = ["7b8089", "b4bac3", "e6e9ee"]
LACE = ["8b898f", "b1afb4", "cfcdd0", "e5e3e4", "f6f4f2"]
SUIT = ["8b898f", "b1afb4", "cfcdd0", "e5e3e4", "f6f4f2"]
THRALL = ["574f48", "776e65", "958a7f", "b0a599", "c8beb2"]


def paint(p, n, soft, cloth):
    """Like color() in paint_character.py, but with soft forms in place of muscles, and other underwear."""
    p = upright(p)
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
    column, row = np.floor(side * DENSITY + .5), np.floor(z * DENSITY + .5)
    body = head < 1.56
    # Lights and shades each count half a step of the palette, so that forms stay soft.
    light, dark = np.zeros(len(p)), np.zeros(len(p))
    def lit(where):
        light[where] += .5
    def shade(where):
        dark[where] += .5
    oval = lambda u, v, x, y, wide, tall: np.hypot((u - x) / wide, (v - y) / tall) < 1
    trunk = (side < np.where(z > 1.05, .125, .2)) & (z < 1.385) & (z > .84)
    front, back = trunk & (soft[:, 1] > .2), trunk & (soft[:, 1] < -.2)
    chest = front & (z > 1.24) & (z < 1.350)
    lit(body & (soft[:, 2] > .55) & ~chest), lit(body & (soft[:, 2] > .8) & ~chest)
    shade((soft[:, 2] < -.5) & (head < 1.5) & ~cloth)
    # Collarbones, the top of the bust and the hollow between.
    lit(front & shape(side, z, (.014, 1.351), (.078, 1.366), (.082, 1.357), (.018, 1.341)))
    shade(front & line(side, z, .009, (.018, 1.335), (.066, 1.349)))
    lit(front & oval(side, z, .046, 1.294, .034, .022))
    shade(front & (side < .012) & (z > 1.235) & (z < 1.308)), shade(front & (side < .004) & (z > 1.235) & (z < 1.292))
    # A soft stomach: light down the middle, and round below the navel.
    lit(front & oval(side, z, .030, 1.105, .026, .055))
    lit(front & oval(side, z, 0, .985, .058, .030)), lit(front & oval(side, z, 0, .988, .034, .017))
    shade(front & line(side, z, .008, (0, 1.150), (0, 1.045)))
    shade(front & line(side, z, .009, (.106, .990), (.088, .955), (.070, .930)))
    shade(front & line(side, z, .007, (.031, 1.440), (.009, 1.380)))
    navel = front & (column == 0) & (np.abs(z - 1.022) < .009)
    shade(navel), shade(navel)
    # The back: the spine, soft shoulder blades, two dimples, and the crease of the seat.
    shade(back & line(side, z, .010, (0, 1.330), (0, 1.000)))
    shade(back & line(side, z, .009, (.046, 1.310), (.052, 1.270), (.074, 1.245)))
    lit(back & oval(side, z, .030, 1.090, .017, .060))
    shade(back & (column >= 4) & (column <= 5) & (np.abs(z - 1.004) < .008))
    # Arms: light on the shoulder and along the outside.
    t, f, o = limb(SHOULDER, ELBOW)
    lit((o > -.1) & (t > -.35) & (t < .26 - .14 * np.abs(f)))
    lit((o > .45) & (t > .26) & (t < .86) & (np.abs(f - .1) < .40))
    t, f, o = limb(ELBOW, WRIST)
    lit((o > .35) & (t > .08) & (t < .62) & (np.abs(f) < .55))
    # Legs: a long light down the thigh, shade inside, dimpled knees, slim calves.
    joints = base.HIP, base.KNEE, base.ANKLE
    t, f, o = limb(*joints[:2])
    lit((f > .1) & (z < .86) & shape(o, t, (.00, .06), (.40, .10), (.56, .40), (.30, .84), (.04, .80), (-.12, .42)))
    shade((o < -.72) & (t > .10) & (t < .80) & (z < .84))
    lit((f < -.3) & (z < .82) & shape(o, t, (-.05, .22), (.35, .24), (.32, .56), (.12, .72), (-.06, .52)))
    knee = side - base.KNEE[0]
    lit((forward > .015) & oval(knee, z, 0, .524, .017, .016))
    shade((forward > .010) & (np.abs(z - .500) < .005) & (np.abs(np.abs(knee) - .012) < .006))
    shade((forward < -.02) & line(knee, z, .010, (-.022, .500), (.022, .504)))
    t, f, o = limb(*joints[1:])
    lit((f < -.15) & shape(o, t, (-.50, .12), (.50, .12), (.46, .36), (.06, .60), (-.40, .40)))
    lit((f > .2) & (np.abs(o + .05) < .16) & (t > .12) & (t < .86))
    for toe in (.166, .166, .187, .187, .207, .207, .227, .227):
        shade((np.abs(side - .046 - (toe - .1965) * .60) < .004) & (soft[:, 2] > .2) & (z < .075) & (forward > .112))
    # The head: a little shade under the nose, and in the ear.
    here = (head > 1.56) & (n[:, 1] > .35)
    for _ in range(2):
        shade((side > .080) & (n[:, 0] * np.sign(p[:, 0]) > .5) & shape((forward + .01 + HEAD_BACK) / HEAD - .01, head, (.004, 1.684), (-.010, 1.693), (-.021, 1.684), (-.018, 1.668), (-.008, 1.655), (.002, 1.662)))
    shade((n[:, 2] < -.8) & (head > 1.60))
    tone = 3 + np.minimum(light, 1) - np.minimum(dark, 1.5)

    ramp = lambda colors: np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in colors])
    pick = lambda colors, tone: ramp(colors)[np.clip(tone, 0, len(colors) - 1).astype(int)]
    skin = np.stack([np.interp(tone, range(len(SKIN)), channel) for channel in ramp(SKIN).T], 1)
    spot = lambda x, y, height, size: np.linalg.norm(at - [x, y, height], axis=1) < size
    blood = spot(base.KNEE[0], .045, .53, .022) | spot(WRIST.x + .034, WRIST.y + .026, WRIST.z - .077, .020) | spot(0, .100, 1.638 - DOWN, .012) 
    blood = blood[:, None] * .22 + (here & (np.hypot(side - .056, (head - 1.640) * 1.5) < .015))[:, None] * .12  # Cheeks.
    nipple = front & (np.hypot(side - .067, z - 1.246) < .012)
    blood = np.where(nipple[:, None], .36, blood)
    result = skin * (1 - blood) + BLOOD * blood

    # Nothing is worn on the arms, but they hang close to the hips.
    result = np.where((on_arm(p) & (z < 1.20) | (z >= 1.20) & (z < 1.30) & (side > .127))[:, None], result, GARMENT(result.copy(), p, n, soft, cloth))
    # The crease of the seat shows through what she wears.
    deep = back & (z > .866) & (z < .945) & (n[:, 2] < .6)
    result = result * (1 - .24 * (deep & (side < .5 / DENSITY)) - .10 * (deep & (side >= .5 / DENSITY) & (side < 1.5 / DENSITY) & (z < .930)))[:, None]
    column, row = np.floor(side * DENSITY + .5), np.floor(z * DENSITY + .5)
    for down, text in enumerate(FACE.split()):
        for across, key in enumerate(text):
            if key != ".":
                result[(n[:, 1] > .35) & (column == across) & (row == FACE_TOP - down)] = [int(COLORS[key][i:i + 2], 16) for i in (0, 2, 4)]
    return result


# --- Animation -------------------------------------------------------------------------
# The same clips as his, at the same lengths and with the same steps, so the game can use either. She keeps her knees
# and elbows in, leads with the hips and lands lightly.
pitch, yaw, ease, snap = base.pitch, base.yaw, base.ease, base.snap
SIDES = (("r", 1), ("l", -1))
his_limbs = base.limb_pose


def tilt(degrees):
    """Positive leans to her right."""
    return base.turn((0, 1, 0), degrees)


KNEES_IN, FOREARMS_OUT = 3.2, 8  # Degrees.


def limb_pose(side, thigh, knee, foot, arm_swing, elbow, spread=8.0, legs_apart=4.0, wrist=0.0):
    """His, with the legs closer together, the thighs leaning in to the knees, and the forearms angled out from the elbows."""
    apart = legs_apart * .5 - 2.5
    pose = his_limbs(side, thigh, knee, foot, arm_swing, elbow, spread, apart, wrist)
    s = 1 if side == "r" else -1
    out = lambda degrees: tilt(-s * degrees)
    hang = lambda name, flat=False: (lambda way: (Vector((way.x, 0, way.z)) if flat else way).rotation_difference(Vector((0, 0, -1))))(
        (base.BONES[f"{name}_{side}"][2] - base.BONES[f"{name}_{side}"][1]).normalized())
    leg, shin, arm = hang("thigh"), hang("shin", True), hang("upper_arm")
    lean = KNEES_IN * max(0, 1 - knee / 90)
    back = lean * math.dist(base.HIP, base.KNEE) / math.dist(base.KNEE, base.ANKLE)
    pose["thigh_" + side] = pitch(thigh) @ out(apart - lean) @ leg
    pose["shin_" + side] = leg.inverted() @ out(lean + back) @ pitch(-knee) @ shin
    pose["foot_" + side] = shin.inverted() @ out(-back) @ pitch(foot)
    pose["forearm_" + side] = arm.inverted() @ out(FOREARMS_OUT) @ pitch(elbow) @ hang("forearm")
    return pose


def hands(pose, inward=0, flick=0):
    """Turns the arms in across the body and bends the hands outwards."""
    for side, s in SIDES:
        pose["upper_arm_" + side] = yaw(s * inward) @ pose["upper_arm_" + side]
        pose["hand_" + side] = tilt(-s * flick) @ pose["hand_" + side]
    return pose


def stand(pose, feet, *arms):
    """Puts both feet flat on their spots (x and y), whatever the hips do. The leg under the higher hip is straight, its knee
    even locked back a little, and the other bends as much as it has to."""
    upper, lower = math.dist(base.HIP[1:], base.KNEE[1:]), math.dist(base.KNEE[1:], base.ANKLE[1:])
    slant = math.degrees(math.atan2(base.KNEE[1] - base.ANKLE[1], base.KNEE[2] - base.ANKLE[2]))
    joints = {side: pose["hips"] @ (Vector((s * base.HIP[0], base.HIP[1], base.HIP[2])) - Vector((0, 0, .89))) for side, s in SIDES}
    reach = {side: (upper + lower) ** 2 - (feet[side][1] - joint.y) ** 2 for side, joint in joints.items()}
    height = min(math.sqrt(reach[side]) - joint.z for side, joint in joints.items())  # Of the hips over the ankles.
    for side, s in SIDES:
        x, y = feet[side]
        down, ahead = height + joints[side].z, y - joints[side].y
        far = min(math.hypot(down, ahead), upper + lower)
        bend = math.acos(max(-1, min(1, (far**2 - upper**2 - lower**2) / (2 * upper * lower)))) - math.radians(4) * math.exp((far - upper - lower) / .002)
        thigh = math.degrees(math.atan2(ahead, down) + math.atan2(lower * math.sin(bend), upper + lower * math.cos(bend)))
        knee = math.degrees(bend) - slant
        apart = math.degrees(math.asin((x - pose.get("shift", 0) - joints[side].x) * s / .75))
        pose |= limb_pose(side, thigh, knee, knee - thigh, *arms, legs_apart=(apart + 2.5) * 2)
        pose["thigh_" + side] = pose["hips"].inverted() @ pose["thigh_" + side]
        pose["foot_" + side] = pose["foot_" + side] @ tilt(s * apart)
    return pose


def idle(t):
    """Weight on one hip with the other knee relaxed, swaying slowly from there."""
    breath, late = math.sin(2 * t * math.tau), math.sin(t * math.tau - .6)
    weight = .45 + .55 * math.sin(t * math.tau)
    pose = {
        "shift": .020 * weight,
        "hips": tilt(-1.8 * weight) @ yaw(-3),
        "spine": tilt(2.2 * weight) @ pitch(breath),
        "chest": tilt(1.5 * late + 1) @ yaw(2 + 2 * late) @ pitch(1.5 * breath),
        "head": tilt(-3 - 2 * late) @ yaw(1 - 3 * late) @ pitch(- 1.5 * math.sin(2 * t * math.tau - .6)),
    }
    stand(pose, {"r": (.048, -.024), "l": (-.054, -.012)}, -7 + 2 * breath, 20 + 3 * late, 4)
    return hands(pose, 0, 14 + 3 * late), 0.0


def run(t):
    """Upright and light: the feet land almost in line, the hips roll, and the arms stay close."""
    phase = (t + .3) * math.tau
    lead, late = snap(math.sin(phase), .8), snap(math.sin(phase - .35), .8)
    bob = math.cos(2 * (t - .13) * math.tau)
    height = .812 - .030 * bob
    pose = {
        "drop": height - .89,
        "hips": yaw(15 * lead) @ tilt(7 * math.cos(phase)) @ pitch(-7),
        "spine": yaw(-14 * lead) @ tilt(-6 * math.cos(phase)) @ pitch(-1 - 2 * bob),
        "chest": yaw(-12 * late) @ tilt(-3 * math.cos(phase - .35)) @ pitch(-1 - 2 * bob),
        "head": yaw(11 * late) @ pitch(7 + 2 * bob),
    }
    for (side, _), at in zip(SIDES, (0, .5)):
        p = phase + at * math.tau
        arm = snap(math.sin(p - .3), 1.1)
        foot = base.foot_path(t + at, .26, (.58, -.39, 50), ((.40, -.52, .50, -84), (.56, -.20, .52, -66), (.74, .26, .40, -24), (.89, .44, .22, 0)))
        base.step(pose, side, height, foot, -8 - 34 * arm, 98 - 10 * arm, 17, legs_apart=-1, wrist=-12 * math.sin(p - .9))
    return hands(pose, 20, 16), None


def jump(t):
    """Springs up with a straight back, one knee up and the other foot kicked behind."""
    tuck, late = ease(t, .1, .6), ease(t, .25, .85)
    pose = {"hips": yaw(-6 * tuck), "spine": pitch(5 - 5 * tuck), "chest": yaw(8 * late) @ pitch(6 - 4 * late), "head": pitch(4)}
    pose |= limb_pose("r", 20 + 44 * tuck, 14 + 82 * tuck, -44 + 14 * late, 48 - 34 * late, 38 + 22 * tuck, 24 + 30 * late, 3)
    pose |= limb_pose("l", -16 + 12 * tuck, 6 + 74 * tuck, -50, 30 - 40 * late, 32 + 18 * tuck, 28 + 30 * late, 3)
    return hands(pose, 0, 26 * late), None


def fall(t):
    """Arms out like wings, knees together."""
    phase = t * math.tau
    kick, late = math.sin(phase), math.sin(phase - .8)
    pose = {"hips": yaw(4 * kick), "spine": yaw(-4 * kick) @ pitch(-3), "chest": yaw(-4 * late) @ pitch(3), "head": pitch(-10 + 2 * late)}
    for side, s in SIDES:
        pose |= limb_pose(side, 20 + s * (12 + 6 * kick), 48 - s * (12 + 6 * late), -38 - 5 * s * late, 8 + s * 8 * kick, 26 + 6 * s * late, 78 + 9 * s * kick, 3)
    return hands(pose, 0, 24), None


def land(t):
    """Sinks with the knees together and the hands out for balance, then straightens up."""
    squash = ease(t, -.12, .16) * (1 - ease(t, .2, .62))
    over = math.sin(math.pi * ease(t, .5, 1))
    late = ease(t, 0, .26) * (1 - ease(t, .3, .8))
    pose = {"spine": pitch(-15 * squash + 5 * over), "chest": pitch(-6 * late + 4 * over), "head": pitch(4 * squash + 10 * late - 3 * over)}
    for side, s in SIDES:
        pose |= limb_pose(side, 58 * squash, 100 * squash, 42 * squash, -7 - 16 * squash, 20 + 26 * late, 15 + 30 * late, 3)
    return hands(pose, 0, 14 + 22 * late), 0.0


def crouch(t):
    """Low on her toes, knees together and to one side."""
    breath, late = math.sin(t * math.tau), math.sin(t * math.tau - .7)
    pose = {"hips": yaw(-10) @ pitch(-12), "spine": pitch(-10 + 2 * breath), "chest": yaw(8 + 3 * late) @ pitch(-3 + breath), "head": yaw(2 - 3 * late) @ pitch(23 - 3 * late)}
    for side, s in SIDES:
        pose |= limb_pose(side, 92 - 6 * s + breath, 126 + 4 * s + 2 * breath, 44 + 9 * s + breath, 24 + 2 * breath, 62 + 4 * late, 14, 3, wrist=4 * late)
    return hands(pose, 14, 12), 0.0


def turn_step(t):
    """Two small steps on the spot."""
    pose, lift = idle(0)
    for side, at in (("r", 0), ("l", .5)):
        up = max(0.0, math.sin((t - at) * math.tau))
        pose["thigh_" + side] = pitch(26 * up) @ pose["thigh_" + side]
        pose["shin_" + side] = pose["shin_" + side] @ pitch(-46 * up)
        pose["foot_" + side] = pose["foot_" + side] @ pitch(-6 * up)
    return pose, lift


base.limb_pose = limb_pose
base.CLIPS |= {name: (clip, base.CLIPS[name][1]) for name, clip in {"idle": idle, "run": run, "jump": jump, "fall": fall, "land": land, "crouch": crouch, "turn": turn_step}.items()}


def use_her_paint():
    """For base.build()."""
    base.eye_marks = eye_marks
    base.unwrap = lambda corners, polygons, _: unwrap(corners, polygons, [i % len(base.faces) in cups for i in range(len(polygons))], paint)


if __name__ == "__main__":
    use_her_paint()
    base.export()
