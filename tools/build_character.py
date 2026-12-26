"""Builds core/player/model/character.glb: the base low-poly body, its skeleton and animations.

Run after editing: pip install bpy && python tools/build_character.py
Blender axes: the character faces +Y with its right hand on +X, which Godot sees as facing -Z.
"""
import math
from pathlib import Path

import bpy
import bmesh  # Only exists once bpy is loaded.
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from paint_character import FACE_COLORS, eye_marks, unwrap
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "core/player/model/character.glb"
FPS = 60

# --- Mesh: the right half, then mirrored --------------------------------------------
# Every point and polygon is placed by hand, following the edges of the reference sculpt in
# straightened front and side views. x is to the right, y forward, z up, in metres. The rest
# pose is the sculpt's own stance: arms out and bent, feet apart.
points, verts, weights, faces = {}, [], [], []
boxer_faces = set()


def add(name, position, weight):
    points[name] = len(verts)
    verts.append(Vector(position))
    weights.append(weight)


def ring(prefix, weight, *positions):
    """Adds prefix0, prefix1, ... A position may carry its own weight as a fourth item."""
    for i, position in enumerate(positions):
        add(f"{prefix}{i}", position[:3], position[3] if len(position) > 3 else weight)


def face(names, boxers=False):
    if boxers:
        boxer_faces.add(len(faces))
    faces.append(tuple(points[n] for n in names.split()))


def between(prefix, low, high, z, weight):
    """A ring lying on the straight lines between two others, so it adds no crease."""
    for a, b in zip(low.split(), high.split()):
        i = a[-1]
        a, b = verts[points[a]], verts[points[b]]
        add(f"{prefix}{i}", a.lerp(b, (z - a.z) / (b.z - a.z)), weight)


HIPS, SPINE, CHEST, HEAD = {"hips": 1}, {"spine": 1}, {"chest": 1}, {"head": 1}
UPPER, FORE, HAND = {"upper_arm": 1}, {"forearm": 1}, {"hand": 1}
THIGH, SHIN, FOOT = {"thigh": 1}, {"shin": 1}, {"foot": 1}
HEAD_SIZE, HEAD_BASE = 1.16, Vector((0, -.01, 1.575))
# Joints fold at a hard corner: rigid above and below, and the points on the corner follow a helper
# bone that turns half as far. Blending them between two bones instead would bend it like a hose.
ELBOW_CORNER, KNEE_CORNER = {"elbow": 1}, {"knee": 1}
KNEECAP = {"knee": .4, "thigh": .35, "shin": .25}  # It sticks out, so its corner is blunted.
KNEE_CREASE = {"thigh": .5, "shin": .5}  # The back of the knee, which tucks in as it folds.
# Shoulders add a collarbone, which carries the whole shoulder up and forward with the arm.
COLLAR = {"clavicle": .5, "chest": .5}
NECK = {"chest": .6, "head": .4}

# Torso rings run from front centre (0), round the side (3), to back centre (6).
ring("neck", HEAD, (0, .048, 1.566), (.032, .042, 1.567), (.047, .022, 1.572), (.0525, -.008, 1.584), (.0505, -.036, 1.590), (.036, -.058, 1.591), (0, -.063, 1.591))
ring("base", NECK, (0, .061, 1.470), (.041, .052, 1.482), (.066, .030, 1.497), (.067, .003, 1.523), (.065, -.043, 1.529), (.042, -.076, 1.518), (0, -.082, 1.511))
ring("clav", CHEST, (0, .082, 1.452), (.019, .080, 1.464), (.142, .040, 1.474, {"chest": .85, "clavicle": .15}))
ring("trap", COLLAR, (.178, -.015, 1.495), (.160, -.072, 1.488))
ring("blade", CHEST, (.105, -.122, 1.460, {"chest": .7, "clavicle": .3}), (0, -.110, 1.454), (.115, -.138, 1.336, {"chest": .8, "clavicle": .2}), (0, -.124, 1.336))
# The chest plate: its lower edge (pec), and the end of the panel under it (rib).
add("sternum", (0, .130, 1.398), CHEST)
ring("pec", CHEST, (0, .157, 1.339), (.133, .134, 1.330), (.174, .094, 1.317))
ring("under", CHEST, (0, .149, 1.290), (.113, .1235, 1.274), (.167, .083, 1.285))
ring("rib", {"spine": .4, "chest": .6}, (0, .152, 1.234), (.102, .122, 1.211), (.157, .066, 1.226), (.182, -.008, 1.236, {"spine": .4, "chest": .5, "clavicle": .1}), (.165, -.078, 1.234, {"spine": .4, "chest": .45, "clavicle": .15}), (.105, -.114, 1.232), (0, -.102, 1.232))
ring("waist", SPINE, (0, .138, 1.127), (.091, .108, 1.127), (.136, .048, 1.132), (.148, -.010, 1.136), (.132, -.058, 1.134), (.082, -.080, 1.131), (0, -.072, 1.130))
ring("navel", {"hips": .45, "spine": .55}, (0, .141, 1.017), (.104, .109, 1.022), (.142, .055, 1.029), (.152, -.002, 1.033), (.137, -.052, 1.034), (.085, -.080, 1.034), (0, -.070, 1.031))
# Hips: groin is the V, glute the widest part of the seat.
ring("groin", HIPS, (0, .134, .911), (.117, .110, .940))
ring("fork", HIPS, (0, .096, .834), (.018, .094, .834), (.043, .116, .868), (0, 0, .826), (0, -.066, .836))
ring("glute", HIPS, (.172, -.054, .890), (.104, -.126, .892), (0, -.100, .884))
between("band", "groin0 groin1", "navel0 navel1", .962, {"hips": .85, "spine": .15})
ring("side", {"hips": .85, "spine": .15}, (.155, .055, .962), (.168, -.004, .962), (.160, -.062, .962), (.096, -.122, .962), (0, -.098, .962))

# Legs. None skips a corner that isn't there. Rings start at the inner front corner: a inner front, b outer front, c outside,
# d outer back, e inner back, f inside, g between inside and front.
def leg(prefix, weight, *positions):
    for letter, position in zip("abcdefg", positions):
        if position:
            add(prefix + letter, position[:3], position[3] if len(position) > 3 else weight)


HIP_JOINT = {"thigh": .75, "hips": .25}
leg("top", HIP_JOINT, (.048, .122, .820), (.141, .090, .836), (.207, -.008, .852), (.140, -.090, .829), (.050, -.088, .829), (.009, .000, .815), (.018, .074, .820))
leg("mid", THIGH, (.064, .120, .682), (.158, .064, .691), (.219, -.008, .706), (.160, -.094, .702), (.070, -.092, .696), (.023, -.010, .683), (.032, .074, .683))
between("hem", "mida midb midc midd mide midf midg", "topa topb topc topd tope topf topg", .775, THIGH)
leg("cap", THIGH, (.114, .083, .556), (.154, .050, .562), (.183, .000, .552), (.186, -.058, .556), (.108, -.062, .552), (.085, -.008, .545), (.094, .044, .541))
ring("knee", KNEECAP, (.125, .080, .510), (.163, .056, .512))
leg("calf", SHIN, (.125, .046, .447), (.163, .025, .449), (.191, -.006, .476), (.197, -.070, .496), (.116, -.072, .490), (.088, -.012, .474), (.107, .058, .461))
for letter in "cdefg":  # The rest of the way round the knee, straight between its neighbours.
    add("knee_" + letter, (verts[points["cap" + letter]] + verts[points["calf" + letter]]) / 2, KNEE_CREASE if letter in "de" else KNEE_CORNER)
leg("shin", SHIN, None, (.171, .000, .358), (.234, -.078, .374), (.196, -.138, .370), (.108, -.136, .366), (.067, -.066, .356), (.104, .038, .354))
add("bend", (.108, -.058, .250), SHIN)  # Curves the inside of the calf without adding an edge.
leg("low", SHIN, None, (.180, -.026, .153), (.209, -.066, .151), (.190, -.098, .150), (.146, -.098, .150), (.128, -.048, .152), (.150, .006, .153))
leg("cuff", FOOT, None, (.184, .006, .110), (.216, -.064, .068), (.205, -.102, .100), (.146, -.102, .098), (.126, -.050, .082), (.154, .017, .108))
# Feet: an instep row, a toe row, then the sole.
ring("step", FOOT, (.158, .112, .062), (.190, .114, .066), (.242, .092, .052))
ring("toe", FOOT, (.142, .192, .032), (.176, .202, .034), (.250, .176, .031))
ring("edge", FOOT, (.231, -.030, .026), (.211, -.118, .029), (.140, -.118, .029), (.121, -.050, .030))
ring("sole", FOOT, (.143, .196, 0), (.177, .206, 0), (.253, .180, 0), (.233, -.030, 0), (.208, -.112, 0), (.143, -.112, 0), (.123, -.050, 0))

# Arms. Rings start at the inner front corner: p inner front, q outer front, r outside,
# s outer back, t inner back, v inside. arm0-2 are the deltoid.
def arm(prefix, weight, *positions):
    for letter, position in zip("pqrstv", positions):
        if position:
            add(prefix + letter, position[:3], position[3] if len(position) > 3 else weight)


# (The weights of arm0-arm3 come from SHOULDER_WEIGHTS below.)
arm("arm0", UPPER, None, (.234, .037, 1.453), (.254, -.018, 1.476), (.243, -.073, 1.474), (.206, -.098, 1.468))
arm("arm1", UPPER, (.195, .073, 1.396), (.269, .038, 1.401), (.299, -.020, 1.411), (.284, -.077, 1.410), (.206, -.105, 1.388))  # p is where chest and shoulder meet.
arm("arm2", UPPER, (.200, .056, 1.339), (.268, .035, 1.317), (.309, -.020, 1.329), (.291, -.073, 1.341), (.216, -.090, 1.337), (.196, -.012, 1.298))
arm("arm3", UPPER, (.252, .044, 1.233), (.300, .028, 1.252), (.338, -.020, 1.272), (.324, -.077, 1.270), (.270, -.098, 1.262), (.227, -.034, 1.214))
# The shoulder is a ball that rolls: its top edge stays with the collarbone, the next ring makes the
# half turn, and the rest is solid arm. The front (q) runs half a step ahead, or the top of the arm
# dips when it points forward. Only the armpit, front (p), back (t) and under (v), blends with the
# chest. Sharing the ball's own points between more bones makes it lumpy.
# How far each point follows the chest, the collarbone, the half turn and the arm:
SHOULDER_WEIGHTS = {
    "arm0": {"q": (0, .5, .5, 0), "r": (0, 1, 0, 0), "s": (0, 1, 0, 0), "t": (0, 1, 0, 0)},
    "arm1": {"p": (.3, .6, .1, 0), "q": (0, 0, .5, .5), "r": (0, 0, 1, 0), "s": (0, 0, 1, 0), "t": (.1, .65, .25, 0)},
    "arm2": {"p": (.35, .15, .5, 0), "t": (.35, .1, .45, .1), "v": (.45, .1, .45, 0)},
}
for prefix, row in SHOULDER_WEIGHTS.items():
    for letter, values in row.items():
        weights[points[prefix + letter]] = {bone: x for bone, x in zip(("chest", "clavicle", "shoulder", "upper_arm"), values) if x}
arm("arm4", ELBOW_CORNER, (.299, .021, 1.143), (.333, .016, 1.153), (.359, -.020, 1.188), (.351, -.073, 1.175), (.305, -.083, 1.158), (.270, -.030, 1.150))
arm("arm5", FORE, (.315, .049, 1.074), (.358, .037, 1.098), (.415, -.004, 1.113), (.401, -.062, 1.098), (.336, -.074, 1.086), (.292, -.006, 1.062))
arm("arm6", {"forearm": .5, "hand": .5}, (.405, .076, .935), (.425, .081, .943), (.456, .056, .945), (.453, .022, .927), (.411, .017, .916), (.392, .040, .926))
arm("palm", HAND, (.452, .124, .823), (.470, .136, .829), (.492, .106, .834), (.490, .034, .828), (.456, .030, .820), (.448, .080, .821))

# Head.
# A round skull with a flat face: a brow ridge, one front plane each side, a wedge nose, and the sides of the
# head behind it. The rest of the face is painted on.
# Rows of the skull run from front centre (0) round to back centre.
for name, *position in (
    ("cap0", 0, 0.044, 1.7705),
    ("cap1", 0.042, -0.004, 1.768),
    ("cap2", 0, -0.044, 1.7685),
    ("line0", 0, 0.0875, 1.742),
    ("line1", 0.0495, 0.0645, 1.74),
    ("line2", 0.0695, -0.004, 1.742),
    ("line3", 0.0495, -0.0605, 1.737),
    ("line4", 0, -0.075, 1.737),
    ("brow0", 0, 0.1035, 1.6865),
    ("brow1", 0.009, 0.103, 1.6852),
    ("brow2", 0.056, 0.0885, 1.6908),
    ("brow3", 0.0755, -0.004, 1.687),
    ("brow4", 0.055, -0.069, 1.688),
    ("brow5", 0, -0.0855, 1.688),
    ("ridge0", 0.0095, 0.0965, 1.6762),
    ("ridge1", 0.055, 0.0815, 1.6818),
    ("cheek0", 0.063, 0.0775, 1.65),
    ("bridge0", 0, 0.1018, 1.6690),  # The nose goes in below the brow, and out again from here, level with the eyes.
    ("bridge1", 0.009, 0.1008, 1.6685),
    ("nose0", 0, 0.1130, 1.6335),
    ("nose1", 0.0085, 0.1108, 1.6330),
    ("nose2", 0.0155, 0.0938, 1.6310),
    ("nose3", 0, 0.0975, 1.6312),
    ("chin0", 0, 0.0975, 1.5635),
    ("chin1", 0.028, 0.0895, 1.565),
    ("jaw0", 0.0655, 0.004, 1.587),
    ("jaw1", 0.052, 0.05, 1.5715),
    ("occiput0", 0.0525, -0.063, 1.647),
    ("occiput1", 0, -0.078, 1.647),
    ("nape0", 0.06, -0.018, 1.616),
    ("nape1", 0.047, -0.048, 1.611),
    ("nape2", 0, -0.059, 1.611),
):
    add(name, HEAD_BASE + (Vector(position) - HEAD_BASE) * HEAD_SIZE, HEAD)
for line in """
cap0 cap1 cap2
line0 line1 cap1 cap0
line1 line2 cap1
line2 line3 cap1
line3 line4 cap2 cap1
brow0 brow1 brow2 line1 line0
brow2 brow3 line2 line1
brow3 brow4 line3 line2
brow4 brow5 line4 line3
brow1 brow2 ridge1 ridge0
ridge0 ridge1 cheek0 chin1 nose2
nose3 nose2 chin1 chin0
brow0 brow1 bridge1 bridge0
bridge0 bridge1 nose1 nose0
brow1 ridge0 bridge1
ridge0 nose2 bridge1
bridge1 nose2 nose1
nose0 nose1 nose2 nose3
brow2 brow3 cheek0 ridge1
cheek0 brow3 jaw0
cheek0 jaw0 jaw1
cheek0 jaw1 chin1
brow3 brow4 occiput0 nape0 jaw0
occiput0 nape1 nape0
brow4 brow5 occiput1 occiput0
occiput0 occiput1 nape2 nape1
chin0 chin1 neck1 neck0
chin1 jaw1 neck2 neck1
jaw1 jaw0 neck3 neck2
jaw0 nape0 neck3
nape0 nape1 neck4 neck3
nape1 nape2 neck6 neck5 neck4
base0 base1 neck1
base0 neck1 neck0
base1 base2 neck2 neck1
base2 base3 neck3 neck2
base3 base4 neck4 neck3
base4 base5 neck5 neck4
base5 base6 neck6 neck5
clav0 clav1 base0
clav1 clav2 base2 base1 base0
clav2 trap0 base3 base2
trap0 trap1 base4 base3
trap1 arm0t blade0 base5 base4
blade0 blade1 base6 base5
clav0 sternum pec0 pec1 arm1p clav2 clav1
pec1 pec2 arm2p arm1p
pec0 under0 under1 pec1
pec1 under1 under2 pec2
pec2 under2 arm2v arm2p
under0 rib0 rib1 under1
under1 rib1 rib2 under2
under2 rib2 rib3 arm2v
arm2v rib3 rib4 arm2t
arm2t rib4 blade2
rib4 rib5 blade2
arm2t blade2 arm1t
arm1t blade2 blade0 arm0t
blade0 blade2 blade3 blade1
blade2 rib5 rib6 blade3
clav2 arm0q arm0r trap0
clav2 arm1p arm0q
trap0 arm0r arm0s trap1
trap1 arm0s arm0t
arm1p arm1q arm0q
arm1p arm2q arm1q
arm1p arm2p arm2q
arm0q arm1q arm1r arm0r
arm0r arm1r arm1s arm0s
arm0s arm1s arm1t arm0t
arm1q arm2q arm2r arm1r
arm1r arm2r arm2s arm1s
arm1s arm2s arm2t arm1t
palmp palmq palmr palms palmt palmv
navel0 band0 band1 navel1
navel1 band1 side0 navel2
navel2 side0 side1 navel3
navel3 side1 side2 navel4
navel4 side2 side3 navel5
navel5 side3 side4 navel6
capa knee0 knee_g capg
knee0 calfa calfg knee_g
capb capc knee_c knee1
knee1 knee_c calfc calfb
capa capb knee1 knee0
knee0 knee1 calfb calfa
capc capd knee_d knee_c
knee_c knee_d calfd calfc
capd cape knee_e knee_d
knee_d knee_e calfe calfd
cape capf knee_f knee_e
knee_e knee_f calff calfe
capf capg knee_g knee_f
knee_f knee_g calfg calff
calfg calfa calfb shinb shing
calfb calfc shinc shinb
calfc calfd shind shinc
calfd calfe shine shind
calfe calff shinf shine
calff calfg shing shinf
cuffg cuffb step1 step0
cuffb cuffc step2 step1
step0 step1 toe1 toe0
step1 step2 toe2 toe1
cuffc edge0 toe2 step2
cuffc cuffd edge1 edge0
cuffd cuffe edge2 edge1
cuffe cufff edge3 edge2
cufff cuffg step0 toe0 edge3
toe0 toe1 sole1 sole0
toe1 toe2 sole2 sole1
toe2 edge0 sole3 sole2
edge0 edge1 sole4 sole3
edge1 edge2 sole5 sole4
edge2 edge3 sole6 sole5
edge3 toe0 sole0 sole6
sole0 sole1 sole2 sole3 sole4 sole5 sole6
""".strip().splitlines():
    face(line)
for line in """
band0 groin0 groin1 band1
groin0 fork0 fork1 fork2 groin1
groin1 fork2 topa topb
band1 groin1 topb topc side1 side0
fork2 fork1 topg topa
fork0 fork3 topf topg fork1
fork3 fork4 tope topf
side1 topc topd glute0 side2
side2 glute0 glute1 side3
side3 glute1 glute2 side4
glute0 topd glute1
glute1 topd tope
glute1 tope fork4 glute2
""".strip().splitlines():
    face(line, boxers=True)
for i in range(6):
    face(f"rib{i} waist{i} waist{i + 1} rib{i + 1}")
    face(f"waist{i} navel{i} navel{i + 1} waist{i + 1}")
for a, b in zip("abcdefg", "bcdefga"):
    face(f"top{a} hem{a} hem{b} top{b}", boxers=True)
    face(f"hem{a} mid{a} mid{b} hem{b}")
    face(f"mid{a} cap{a} cap{b} mid{b}")
for a, b in zip("bcdefg", "cdefgb"):
    before, after = (" bend" if a == "f" else ""), (" bend" if b == "f" else "")
    face(f"shin{a}{before} low{a} low{b}{after} shin{b}")
    face(f"low{a} cuff{a} cuff{b} low{b}")
for high, low in (("arm2", "arm3"), ("arm3", "arm4"), ("arm4", "arm5"), ("arm5", "arm6"), ("arm6", "palm")):
    for a, b in zip("pqrstv", "qrstvp"):
        face(f"{high}{a} {low}{a} {low}{b} {high}{b}")


def digit(name, bones, side, widths, depths, *path):
    """A finger: blocks along a path that starts inside the palm. side runs across it.
    bones has the bone that each point of the path follows."""
    side = Vector(side).normalized()
    path = [Vector(p) for p in path]
    for i, at in enumerate(path):
        along = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        out = side.cross(along).normalized()
        ring(f"{name}{i}_", {bones[i]: 1}, *[at + side * (a * widths[i]) + out * (b * depths[i]) for a, b in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
    for i in range(len(path) - 1):
        for k in range(4):
            face(f"{name}{i}_{k} {name}{i + 1}_{k} {name}{i + 1}_{(k + 1) % 4} {name}{i}_{(k + 1) % 4}")
    for i in (0, len(path) - 1):
        face(" ".join(f"{name}{i}_{k}" for k in range(4)))


for name, y, bend, tip in (("index", .1215, .766, .735), ("middle", .0965, .762, .726), ("ring", .0710, .765, .737), ("little", .0465, .774, .752)):
    digit(name, ("hand", "fingers", "tips"), (0, 1, 0), (.0122, .0118, .0095), (.0165, .0150, .0110),
          (.471, y, .832), (.463, y - .002, bend), (.434, y - .005, tip))
digit("thumb", ("hand", "hand", "thumb"), (0, 1, .25), (.0150, .0150, .0120), (.0150, .0150, .0115),
      (.430, .082, .905), (.408, .108, .858), (.404, .112, .792))

# Ears: tilted back, with a round top and a narrow lobe. The front edge lies against the head and
# the back edge stands away from it.
EAR = ((.012, 1.672), (.002, 1.687), (-.018, 1.688), (-.028, 1.672), (-.018, 1.647), (-.002, 1.631), (.007, 1.636))
for i, (y, z) in enumerate(EAR):
    for name, x in (("in", .058), ("out", .0765 - (y - .012) * .24)):
        add(f"ear{name}{i}", HEAD_BASE + (Vector((x, y, z)) - HEAD_BASE) * HEAD_SIZE, HEAD)
for i in range(len(EAR)):
    k = (i + 1) % len(EAR)
    face(f"earin{i} earin{k} earout{k} earout{i}")
face(" ".join(f"earin{i}" for i in range(len(EAR))))
face(" ".join(f"earout{i}" for i in range(len(EAR))))


# --- Skeleton: name -> (parent, head, tail) ----------------------------------------
BONES = {
    "hips": (None, (0, 0, .89), (0, 0, 1.03)),
    "spine": ("hips", (0, 0, 1.03), (0, 0, 1.21)),
    "chest": ("spine", (0, 0, 1.21), (0, 0, 1.50)),
    "head": ("chest", (0, 0, 1.50), (0, 0, 1.80)),
}
SHOULDER, ELBOW, WRIST, KNUCKLES = (.236, -.022, 1.408), (.316, -.030, 1.166), (.425, .049, .933), (.471, .083, .826)
HALF_TURNS = {}  # Helper bone -> the bone it turns half as far as.
HIP, KNEE, ANKLE, TOES = (.110, .004, .860), (.141, .004, .505), (.172, -.050, .110), (.190, .130, .030)
for side, s in (("r", 1), ("l", -1)):
    flip = Matrix.Diagonal((s, 1, 1))
    for parent, names, joints in (("chest", ("upper_arm", "forearm", "hand"), (SHOULDER, ELBOW, WRIST, KNUCKLES)),
                                  ("hips", ("thigh", "shin", "foot"), (HIP, KNEE, ANKLE, TOES))):
        for name, head, tail in zip(names, joints, joints[1:]):
            BONES[f"{name}_{side}"] = (parent, flip @ Vector(head), flip @ Vector(tail))
            parent = f"{name}_{side}"
    BONES[f"clavicle_{side}"] = ("chest", flip @ Vector((.025, .030, 1.440)), flip @ Vector(SHOULDER))
    BONES[f"upper_arm_{side}"] = (f"clavicle_{side}", *BONES[f"upper_arm_{side}"][1:])
    # Four fingers bend as one, at the knuckles and in the middle. Animations leave them alone; the game poses them.
    for name, parent, head, tail in (("fingers", "hand", (.471, .083, .826), (.463, .083, .766)), ("tips", "fingers", (.463, .083, .766), (.434, .080, .732)),
                                     ("thumb", "hand", (.408, .108, .858), (.404, .112, .792))):
        BONES[f"{name}_{side}"] = (f"{parent}_{side}", flip @ Vector(head), flip @ Vector(tail))
    for name, (parent, below, joint) in {"shoulder": ("clavicle", "upper_arm", SHOULDER), "elbow": ("upper_arm", "forearm", ELBOW), "knee": ("thigh", "shin", KNEE)}.items():
        HALF_TURNS[f"{name}_{side}"] = f"{below}_{side}"
        BONES[f"{name}_{side}"] = (f"{parent}_{side}", flip @ Vector(joint), flip @ Vector(joint) + Vector((0, 0, .05)))


LIMBS = {"clavicle", "shoulder", "upper_arm", "elbow", "forearm", "hand", "fingers", "tips", "thumb", "thigh", "knee", "shin", "foot"}


def on_side(weight, side):
    """The same weights with the bones of one side: thigh becomes thigh_r."""
    return {(name + side if name in LIMBS else name): value for name, value in weight.items()}


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS

    data = bpy.data.armatures.new("Skeleton")
    rig = bpy.data.objects.new("Skeleton", data)
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (_, head, tail) in BONES.items():
        bone = data.edit_bones.new(name)
        bone.head, bone.tail = head, tail
    for name, (parent, _, _) in BONES.items():
        data.edit_bones[name].parent = data.edit_bones[parent] if parent else None
    bpy.ops.object.mode_set(mode="OBJECT")

    # Mirror, sharing the vertices on the centre line.
    corners, mirrored = list(verts), []
    groups = [on_side(w, "_r") for w in weights]
    for i, p in enumerate(verts):
        if abs(p.x) < 1e-6:
            mirrored.append(i)
        else:
            mirrored.append(len(corners))
            corners.append(Vector((-p.x, p.y, p.z)))
            groups.append(on_side(weights[i], "_l"))
    polygons = faces + [tuple(mirrored[i] for i in reversed(f)) for f in faces]

    mesh = bpy.data.meshes.new("Body")
    mesh.from_pydata(corners, [], polygons)
    assert not mesh.validate(), "bad geometry"
    for polygon in mesh.polygons:
        polygon.material_index = 1 if polygon.index % len(faces) in boxer_faces else 0
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # That can turn a whole piece inside out, which only shows in the engine. A piece facing
    # outwards has a positive volume.
    left = set(bm.faces)
    while left:
        piece, queue = [], [left.pop()]
        while queue:
            piece.append(queue.pop())
            near = {f for e in piece[-1].edges for f in e.link_faces} & left
            left -= near
            queue += near
        if sum(f.normal.dot(f.calc_center_median()) * f.calc_area() for f in piece) < 0:
            bmesh.ops.reverse_faces(bm, faces=piece)
    open_edges = [e for e in bm.edges if not e.is_manifold]
    assert not open_edges, f"{len(open_edges)} open edges"
    bm.to_mesh(mesh)
    bm.free()
    body = bpy.data.objects.new("Body", mesh)
    scene.collection.objects.link(body)
    body.parent = rig
    for i, group in enumerate(groups):
        for name, value in group.items():
            (body.vertex_groups.get(name) or body.vertex_groups.new(name=name)).add([i], value, "REPLACE")
    body.modifiers.new("Skeleton", "ARMATURE").object = rig
    sheet, uvs = unwrap(corners, [tuple(p.vertices) for p in mesh.polygons], [p.material_index == 1 for p in mesh.polygons])
    # Which pixels the game recolours: irises in red, their shaded top in green.
    parts = [(sheet == [int(FACE_COLORS[key][i:i + 2], 16) for i in (0, 2, 4)]).all(2) for key in "ik"]
    Image.fromarray(np.dstack(parts + [parts[0] & False])[::-1].astype(np.uint8) * 255).save(OUT.with_name(OUT.stem + "_face.png"))
    Image.fromarray(eye_marks((parts[0] | parts[1])[::-1])).save(OUT.with_name(OUT.stem + "_marks.png"))
    layer = mesh.uv_layers.new()
    for polygon in mesh.polygons:
        for loop, uv in zip(polygon.loop_indices, uvs[polygon.index]):
            layer.data[loop].uv = uv
    # The eyebrows are the underside of the brow ridge. The game colours that whole strip, which it
    # knows by its second UV.
    is_brow = lambda polygon: polygon.normal.z < -.3 and polygon.normal.y > .35 and polygon.center.z > BROWS_FROM
    brows = mesh.uv_layers.new()
    for polygon in mesh.polygons:
        for loop in polygon.loop_indices:
            brows.data[loop].uv = (is_brow(polygon), 0)
    image = bpy.data.images.new("texture", sheet.shape[1], sheet.shape[0])
    image.pixels.foreach_set((np.dstack([sheet, np.full(sheet.shape[:2], 255)]) / 255).astype(np.float32).ravel())
    image.pack()
    for name in ("Skin", "Boxers"):
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        material.use_backface_culling = True
        nodes = material.node_tree.nodes
        texture = nodes.new("ShaderNodeTexImage")
        texture.image, texture.interpolation = image, "Closest"
        material.node_tree.links.new(texture.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
        nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
        mesh.materials.append(material)
    print("triangles:", sum(len(p.vertices) - 2 for p in mesh.polygons))
    # Clothes can hide two parts, so those are meshes of their own: the legs from the waistband down,
    # and the torso with the arms. The head, hands and upper chest stay, for open collars and cuffs.
    legs = {i for i, f in enumerate(faces) if i in boxer_faces or any({"thigh", "shin", "foot"} & set(weights[v]) for v in f)}
    covered = {i for name, i in points.items() if name not in ("arm0t", "arm1p") and
               name.startswith(("arm0", "arm1", "arm2", "arm3", "arm4", "arm5", "pec2", "blade2", "blade3", "under", "rib", "waist", "navel"))}
    torso = {i for i, f in enumerate(faces) if i not in legs and covered & set(f)}
    parts = [(body, set(range(len(faces))) - legs - torso)]
    for name, own in (("Legs", legs), ("Torso", torso)):
        part = body.copy()
        part.name, part.data = name, mesh.copy()
        scene.collection.objects.link(part)
        parts.append((part, own))
    for part, own in parts:
        bm = bmesh.new()
        bm.from_mesh(part.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index % len(faces) not in own], context="FACES")
        bm.to_mesh(part.data)
        bm.free()
    # That strip is lit as if it were upright. Its shade would look like eyebrows on someone without any.
    normals = []
    for polygon in body.data.polygons:
        n = polygon.normal.copy()
        if is_brow(polygon):
            n = Vector((n.x, n.y, 0)).normalized()
        normals += [n] * polygon.loop_total
    body.data.normals_split_custom_set(normals)
    return rig, body


# --- Animation ----------------------------------------------------------------------
# Poses map a bone to a turn in the character's own axes, relative to its parent.
def turn(axis, degrees):
    return Quaternion(axis, math.radians(degrees))


def pitch(degrees):
    """Positive swings a hanging limb forward or leans a spine back."""
    return turn((1, 0, 0), degrees)


def yaw(degrees):
    return turn((0, 0, 1), degrees)


def snap(x, hold=1.5):
    """Reshapes a -1..1 swing: it lingers at both ends and whips through the middle."""
    return math.tanh(hold * x) / math.tanh(hold)


def ease(t, start, end):
    """0 before start, 1 after end, smooth in between."""
    x = min(1.0, max(0.0, (t - start) / (end - start)))
    return x * x * (3 - 2 * x)


def limb_pose(side, thigh, knee, foot, arm_swing, elbow, spread=8.0, legs_apart=4.0, wrist=0.0):
    """Angles are measured from limbs hanging straight down, not from the rest pose.
    arm_swing: forward. spread: arm out from the body.
    """
    s = 1 if side == "r" else -1
    down, axis = Vector((0, 0, -1)), Vector((0, 1, 0))
    direction = lambda name: (BONES[f"{name}_{side}"][2] - BONES[f"{name}_{side}"][1]).normalized()
    # What brings each rest bone to hanging. Legs only lose their sideways slant.
    arm, fore = (direction(n).rotation_difference(down) for n in ("upper_arm", "forearm"))
    leg, shin = (Vector((direction(n).x, 0, direction(n).z)).rotation_difference(down) for n in ("thigh", "shin"))
    return {
        "thigh_" + side: pitch(thigh) @ turn(axis, -s * legs_apart) @ leg,
        "shin_" + side: leg.inverted() @ pitch(-knee) @ shin,
        "foot_" + side: shin.inverted() @ pitch(foot),
        "upper_arm_" + side: pitch(arm_swing) @ turn(axis, -s * spread) @ arm,
        "forearm_" + side: arm.inverted() @ pitch(elbow) @ fore,
        "hand_" + side: fore.inverted() @ pitch(wrist) @ fore,
    }


BROWS_FROM = 1.69  # Only the brow ridge has polygons like this so high up.
TOE = .256  # How far the toes are in front of the ankle.


def foot_path(t, stance, toe, swing):
    """Where a foot is at t in its step: the ankle's y and z, and the foot's pitch.

    For the first part of the step, stance, the toes stay on the ground and travel back from toe[0]
    to toe[1] at a constant speed while the heel peels off. Then it passes through the swing keys.
    """
    def on_ground(x):
        lift = -toe[2] * ease(x, .3, 1)
        a = math.radians(lift)
        return (toe[0] + (toe[1] - toe[0]) * x - TOE * math.cos(a) - .11 * math.sin(a), .11 * math.cos(a) - TOE * math.sin(a), lift)

    t %= 1
    if t <= stance:
        return on_ground(t / stance)
    keys = [(stance * .9, *on_ground(.9)), (stance, *on_ground(1)), *swing, (1, *on_ground(0)), (1 + stance * .1, *on_ground(.1))]
    i = next(i for i in range(1, len(keys) - 2) if t <= keys[i + 1][0])
    before, a, b, after = keys[i - 1:i + 3]
    span = b[0] - a[0]
    x = (t - a[0]) / span
    return tuple(
        (2 * x**3 - 3 * x**2 + 1) * a[k] + (x**3 - 2 * x**2 + x) * span * (b[k] - before[k]) / (b[0] - before[0])
        + (3 * x**2 - 2 * x**3) * b[k] + (x**3 - x**2) * span * (after[k] - a[k]) / (after[0] - a[0]) for k in (1, 2, 3))


def step(pose, side, height, foot, *arms, legs_apart=4.0, wrist=0.0, stretch=.995):
    """Bends a leg so its ankle reaches foot, with the hips at this height. The hips' own turn is undone.
    stretch: how straight the leg gets when that is far."""
    s = 1 if side == "r" else -1
    pivot, hips = Vector(BONES["hips"][1]), pose["hips"]
    joint = hips @ (Vector((s * HIP[0], HIP[1], HIP[2])) - pivot) + Vector((0, 0, height))
    y, z, tilt = foot
    upper, lower = math.dist(HIP[1:], KNEE[1:]), math.dist(KNEE[1:], ANKLE[1:])
    slant = math.degrees(math.atan2(KNEE[1] - ANKLE[1], KNEE[2] - ANKLE[2]))
    y, z = y - joint.y, joint.z - z - .012  # The hips' roll would push the soles into the floor.
    reach = min(math.hypot(y, z), stretch * (upper + lower))
    bend = math.acos(max(-1, min(1, (reach**2 - upper**2 - lower**2) / (2 * upper * lower))))
    thigh = math.degrees(math.atan2(y, z) + math.atan2(lower * math.sin(bend), upper + lower * math.cos(bend)))
    knee = math.degrees(bend) - slant
    pose |= limb_pose(side, thigh, knee, tilt - thigh + knee, *arms, legs_apart=legs_apart, wrist=wrist)
    pose["thigh_" + side] = hips.inverted() @ pose["thigh_" + side]


# Hips lead; chest, head, arms and hands follow a little later. Swings go through snap(), which
# keeps the poses strong and the changes between them abrupt.
def idle(t):
    """The rest pose, breathing twice while the weight moves from one leg to the other."""
    breath, weight, late = math.sin(2 * t * math.tau), snap(math.sin(t * math.tau), 2), snap(math.sin(t * math.tau - .5), 2)
    tilt = lambda degrees: turn((0, 1, 0), degrees)
    side_step = .022 * weight
    leg = math.degrees(math.asin(side_step / .75))
    bend = 2.5 + 1.5 * breath
    pose = {
        "shift": side_step,
        "spine": tilt(-2.5 * weight) @ pitch(1.5 * breath - 2),
        "chest": tilt(-1.5 * late) @ yaw(4 * late) @ pitch(2 * breath),
        "head": tilt(3 * late) @ yaw(-6 * late) @ pitch(1.5 - 2.5 * math.sin(2 * t * math.tau - .6)),
    }
    for side, s in (("r", 1), ("l", -1)):
        pose["thigh_" + side] = tilt(leg) @ pitch(bend)
        pose["shin_" + side] = pitch(-2 * bend)
        pose["foot_" + side] = pitch(bend) @ tilt(-leg)
        pose["upper_arm_" + side] = pitch(-3 * breath - 3 * s * late)
        pose["forearm_" + side] = pitch(5 + 4 * math.sin(2 * t * math.tau - .7))
        pose["hand_" + side] = pitch(5 * math.sin(2 * t * math.tau - 1.3))
    return pose, 0.0


def run(t):
    """The hips ride one smooth curve and the legs reach for the ground from there."""
    phase = (t + .3) * math.tau  # The right leg is furthest forward just before it lands, at t = 0.
    lead, late = snap(math.sin(phase), .8), snap(math.sin(phase - .35), .8)
    bob = math.cos(2 * (t - .13) * math.tau)
    height = .8 - .035 * bob
    pose = {
        "drop": height - BONES["hips"][1][2],
        "hips": yaw(12 * lead) @ turn((0, 1, 0), 3 * math.cos(phase)) @ pitch(-9),
        "spine": yaw(-12 * lead) @ pitch(-7 - 2 * bob),
        "chest": yaw(-15 * late) @ turn((0, 1, 0), -3 * math.cos(phase - .35)) @ pitch(-2 - 2 * bob),
        "head": yaw(15 * late) @ pitch(15 + 3 * bob),
    }
    for side, at in (("r", 0), ("l", .5)):
        p = phase + at * math.tau
        arm = snap(math.sin(p - .3), 1.1)
        foot = foot_path(t + at, .26, (.58, -.39, 50), ((.40, -.52, .47, -78), (.56, -.20, .52, -62), (.74, .26, .40, -18), (.89, .44, .22, 6)))
        step(pose, side, height, foot, -4 - 54 * arm, 84 - 18 * arm, 14 + 4 * arm * arm, wrist=-16 * math.sin(p - .9))
    return pose, None


def jump(t):
    """Kicks off at full stretch, then tucks. Holds the last frame."""
    tuck, late = ease(t, .1, .6), ease(t, .25, .85)
    pose = {"hips": yaw(-8 * tuck), "spine": pitch(4 - 14 * tuck), "chest": yaw(12 * late) @ pitch(8 - 10 * late), "head": pitch(10 - 2 * late)}
    pose |= limb_pose("r", 24 + 48 * tuck, 14 + 84 * tuck, -42 + 28 * late, 62 - 32 * late, 30 + 45 * tuck, 14 + 26 * late, wrist=-25 + 35 * late)
    pose |= limb_pose("l", -22 + 16 * tuck, 6 + 38 * tuck, -48 + 14 * late, 40 - 75 * late, 25 + 35 * tuck, 20 + 22 * late, wrist=-25 + 15 * late)
    return pose, None


def fall(t):
    """Arms out, treading air."""
    phase = t * math.tau
    kick, late = snap(math.sin(phase)), snap(math.sin(phase - .8))
    pose = {"hips": yaw(5 * kick), "spine": yaw(-5 * kick) @ pitch(-10), "chest": yaw(-6 * late) @ pitch(-3), "head": pitch(-6 + 2 * late)}
    for side, s in (("r", 1), ("l", -1)):
        pose |= limb_pose(side, 26 + s * (9 + 10 * kick), 46 - s * 9 * late, -14 - 6 * s * late,
                          14 + s * 14 * late, 34 + s * 8 * kick, 84 + 12 * s * kick, 9, wrist=-14 * s * math.sin(phase - 1.6))
    return pose, None


def land(t):
    """Drops into a squash, springs a little too far back up, settles into the rest pose."""
    squash = ease(t, -.12, .16) * (1 - ease(t, .2, .62))
    over = math.sin(math.pi * ease(t, .5, 1))
    late = ease(t, 0, .26) * (1 - ease(t, .3, .8))
    pose = {"spine": pitch(-24 * squash + 5 * over), "chest": pitch(-14 * late + 3 * over), "head": pitch(8 * squash + 14 * late - 4 * over)}
    for side in "rl":
        pose["thigh_" + side] = pitch(62 * squash)
        pose["shin_" + side] = pitch(-104 * squash)
        pose["foot_" + side] = pitch(42 * squash)
        pose["upper_arm_" + side] = turn((0, 1, 0), (-24 if side == "r" else 24) * late) @ pitch(-30 * squash + 12 * over)
        pose["forearm_" + side] = pitch(34 * late)
        pose["hand_" + side] = pitch(-22 * squash + 18 * late)
    return pose, 0.0


def ghost(t):
    """Floating, legs trailing."""
    phase = t * math.tau
    sway, late, later = math.sin(phase), math.sin(phase - .8), math.sin(phase - 1.6)
    pose = {"drop": .035 * sway, "hips": pitch(-14 + 2 * sway), "spine": pitch(4 + 3 * late), "chest": yaw(4 * later), "head": yaw(-4 * later) @ pitch(12 - 4 * late)}
    pose |= limb_pose("r", -6 + 8 * late, 30 - 10 * later, -32, 14 + 7 * late, 32 + 8 * later, 32 + 9 * sway, 4, wrist=-14 * later)
    pose |= limb_pose("l", -12 - 8 * late, 46 + 10 * later, -32, 14 + 7 * later, 32 + 8 * late, 32 + 9 * sway, 4, wrist=-14 * later)
    return pose, None


CROUCH_DROP = -.445 # How far the hips come down.


def crouch(t):
    breath, late = math.sin(t * math.tau), math.sin(t * math.tau - .7)
    pose = {"hips": pitch(-15), "spine": pitch(-14 + 2 * breath), "chest": yaw(4 * snap(late, 2)) @ pitch(-6 + breath), "head": yaw(-4 * snap(late, 2)) @ pitch(32 - 3 * late)}
    for side in "rl":
        pose |= limb_pose(side, 90 + breath, 125 + 2 * breath, 50 + breath, 22 + 2 * breath, 55 + 4 * late, 20, 14, wrist=4 * late)
    return pose, 0.0


def crouch_walk(t):
    phase = (t + .3) * math.tau
    lead, late = snap(math.sin(phase), .8), snap(math.sin(phase - .4), .8)
    bob = math.cos(2 * (t - .2) * math.tau)
    height = .57 - .012 * bob
    pose = {
        "drop": height - BONES["hips"][1][2],
        "hips": yaw(8 * lead) @ turn((0, 1, 0), 3 * math.cos(phase)) @ pitch(-16),
        "spine": yaw(-8 * lead) @ pitch(-14 - 1.5 * bob),
        "chest": yaw(-7 * late) @ pitch(-6),
        "head": yaw(7 * late) @ pitch(33 + 1.5 * bob),
    }
    for side, at in (("r", 0), ("l", .5)):
        p = phase + at * math.tau
        arm = snap(math.sin(p - .4), 1.1)
        foot = foot_path(t + at, .42, (.58, -.22, 42), ((.56, -.30, .33, -48), (.72, .04, .30, -26), (.88, .34, .20, 0)))
        step(pose, side, height, foot, 18 - 19 * arm, 58 - 8 * arm, 20, legs_apart=10, wrist=-10 * math.sin(p - 1))
    return pose, None


def turn_step(t):
    """Two small steps on the spot, for when the body turns to catch up with the head."""
    pose, lift = idle(0)
    pose = {name: value for name, value in pose.items() if name != "shift"}
    for side, at in (("r", 0), ("l", .5)):
        up = max(0.0, math.sin((t - at) * math.tau))
        pose["thigh_" + side] = pitch(6 + 26 * up)
        pose["shin_" + side] = pitch(-12 - 44 * up)
        pose["foot_" + side] = pitch(6 + 8 * up)
    return pose, 0.0


def slide(t):
    """Low on one hip: right leg out in front, left folded under, left arm out for balance."""
    sway, rattle = math.sin(t * math.tau), math.sin(3 * t * math.tau)
    pose = {"drop": -.68, "hips": pitch(28 + .8 * rattle), "spine": pitch(-14 + 2 * sway), "chest": yaw(5 * sway) @ pitch(-8 - rattle), "head": yaw(-5 * sway) @ pitch(-8 + 1.5 * rattle)}
    pose |= limb_pose("r", 57 + rattle, 6 + 2 * rattle, -25 + 3 * rattle, 35 + 5 * sway, 45 + 3 * rattle, 32)
    pose |= limb_pose("l", 52, 140, -30, -20 + 8 * sway, 25 + 4 * rattle, 58 + 8 * sway, 28, wrist=-10 * sway)
    return pose, None


def wall_slide(t):
    """Facing the wall, palms and toes dragging down it."""
    sway, rattle = math.sin(t * math.tau), math.sin(3 * t * math.tau)
    pose = {"hips": pitch(10 + rattle), "spine": pitch(-8 + sway), "chest": yaw(3 * sway) @ pitch(-4 - rattle), "head": pitch(8 + rattle)}
    pose |= limb_pose("r", 62 + 2 * rattle, 100 + 2 * rattle, -8, 100 + 3 * sway, 55 + 2 * rattle, 18, 12, wrist=25)
    pose |= limb_pose("l", 34 - 2 * rattle, 78 - 2 * rattle, -8, 82 - 3 * sway, 75 - 2 * rattle, 22, 12, wrist=25)
    return pose, None


def mantle(t):
    """Hands up on the ledge, the right knee up and over first, then the arms push down into a crouch on top."""
    push, down = ease(t, .02, .6), ease(t, .1, .6)
    pose = {
        "drop": CROUCH_DROP * down,
        "hips": pitch(6 - 21 * push), "spine": pitch(-2 - 12 * push - 14 * math.sin(math.pi * push)),
        "chest": yaw(10 * math.sin(math.pi * push)) @ pitch(6 - 12 * push), "head": pitch(20 + 12 * push),
    }
    for side, tuck in (("r", ease(t, 0, .4)), ("l", ease(t, .2, .8))):
        start = 14 if side == "r" else -10
        pose |= limb_pose(side, start + (90 - start) * tuck, 20 + 105 * tuck, -35 + 85 * ease(t, .35, .8),
                          158 - 136 * push, 14 + 41 * push + 40 * math.sin(math.pi * push), 10 + 10 * push, 4 + 10 * down, wrist=-60 * math.sin(math.pi * push))
    return pose, None


CLIPS = {"idle": (idle, 240), "run": (run, 32), "jump": (jump, 24), "fall": (fall, 40), "land": (land, 22), "ghost": (ghost, 120),
         "crouch": (crouch, 144), "crouch_walk": (crouch_walk, 36), "turn": (turn_step, 28), "slide": (slide, 60), "mantle": (mantle, 24), "wall_slide": (wall_slide, 60)}


def lowest_foot(rig):
    points = []
    for side in "rl":
        bone = rig.pose.bones["foot_" + side]
        to_pose = bone.matrix @ bone.bone.matrix_local.inverted()
        s = 1 if side == "r" else -1
        points += [(to_pose @ Vector((s * x, y, 0))).z for x, y in ((.175, -.112), (.177, ANKLE[1] + TOE))]
    return min(points)


def lift_collarbones(pose):
    """A raised arm takes the collarbone with it, after the first 30 degrees. The arm still points
    where the pose says."""
    for side, s in (("r", 1), ("l", -1)):
        _, head, tail = BONES["upper_arm_" + side]
        arm = pose.get("upper_arm_" + side, Quaternion())
        way = arm @ (tail - head).normalized()
        raised = math.degrees(way.angle(Vector((0, 0, -1))))
        collar = turn((0, 0, 1), s * 12 * way.y) @ turn((0, 1, 0), -s * 27 * ease(raised, 30, 170))
        pose["clavicle_" + side] = collar
        pose["upper_arm_" + side] = collar.inverted() @ arm


def animate(rig):
    rig.animation_data_create()
    for name, (pose_at, length) in CLIPS.items():
        action = bpy.data.actions.new(name)
        rig.animation_data.action = action
        hips = rig.pose.bones["hips"]
        for frame in range(0, length + 1, 2 if length < 60 else 6):
            pose, lift = pose_at(frame / length)
            lift_collarbones(pose)
            for helper, bone in HALF_TURNS.items():
                pose[helper] = Quaternion().slerp(pose.get(bone, Quaternion()), .5)
            for bone in rig.pose.bones:
                rest = bone.bone.matrix_local.to_quaternion()
                bone.rotation_mode = "QUATERNION"
                bone.rotation_quaternion = rest.inverted() @ pose.get(bone.name, Quaternion()) @ rest
            hips.location = hips.bone.matrix_local.to_quaternion().inverted() @ Vector((pose.get("shift", 0), 0, pose.get("drop", 0)))
            bpy.context.view_layer.update()
            if lift is not None:  # Keep the lower foot on the floor.
                offset = Vector((pose.get("shift", 0), 0, lift - lowest_foot(rig)))
                hips.location = hips.bone.matrix_local.to_quaternion().inverted() @ offset
            for bone in rig.pose.bones:
                bone.keyframe_insert("rotation_quaternion", frame=frame)
            hips.keyframe_insert("location", frame=frame)
        track = rig.animation_data.nla_tracks.new()
        track.name = name
        track.strips.new(name, 0, action)
        track.mute = True
        rig.animation_data.action = None


def export():
    skeleton, _ = build()
    animate(skeleton)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT), export_format="GLB", export_animation_mode="NLA_TRACKS",
        export_force_sampling=True, export_optimize_animation_size=True, export_materials="EXPORT", export_yup=True)


if __name__ == "__main__":
    export()
