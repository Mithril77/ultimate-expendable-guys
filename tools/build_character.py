"""Builds core/player/model/character.glb: the base low-poly body, its skeleton and animations.

Run after editing: pip install bpy && python tools/build_character.py
Blender axes: the character faces +Y with its right hand on +X, which Godot sees as facing -Z.
"""
import math
from pathlib import Path

import bpy
import bmesh  # Only exists once bpy is loaded.
from mathutils import Color, Matrix, Quaternion, Vector

OUT = Path(__file__).resolve().parent.parent / "core/player/model/character.glb"
FPS = 60

# --- Mesh: the right half, then mirrored --------------------------------------------
# Every point and polygon is placed by hand, following the edges of the reference sculpt in
# straightened front and side views. x is to the right, y forward, z up, in metres. The rest
# pose is the sculpt's own stance: arms out and bent, feet apart.
points, verts, weights, faces = {}, [], [], []
SKIN, BOXERS = (.84, .62, .50), (.36, .21, .12)  # sRGB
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
SOCKET, NECK = {"chest": .5, "upper_arm": .5}, {"chest": .6, "head": .4}

# Torso rings run from front centre (0), round the side (3), to back centre (6).
ring("neck", HEAD, (0, .048, 1.566), (.033, .041, 1.567), (.050, .022, 1.572), (.055, -.008, 1.584), (.052, -.040, 1.590), (.035, -.064, 1.591), (0, -.070, 1.591))
ring("base", NECK, (0, .061, 1.470), (.041, .052, 1.482), (.066, .030, 1.497), (.067, .003, 1.523), (.065, -.043, 1.529), (.042, -.076, 1.518), (0, -.082, 1.511))
ring("clav", CHEST, (0, .082, 1.452), (.019, .080, 1.464), (.142, .040, 1.474))
ring("trap", CHEST, (.178, -.015, 1.495), (.160, -.072, 1.488))
ring("blade", CHEST, (.105, -.122, 1.460), (0, -.110, 1.454), (.115, -.138, 1.336), (0, -.124, 1.336))
# The chest plate: its lower edge (pec), and the end of the panel under it (rib).
add("sternum", (0, .134, 1.398), CHEST)
ring("pec", CHEST, (0, .168, 1.339), (.133, .142, 1.330), (.174, .096, 1.317))
ring("under", CHEST, (0, .153, 1.290), (.113, .126, 1.274), (.167, .083, 1.285))
ring("rib", {"spine": .4, "chest": .6}, (0, .152, 1.234), (.102, .122, 1.211), (.157, .066, 1.226), (.182, -.008, 1.236), (.165, -.078, 1.234), (.105, -.114, 1.232), (0, -.102, 1.232))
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


HIP_JOINT = {"thigh": .6, "hips": .4}
leg("top", HIP_JOINT, (.048, .122, .820), (.141, .090, .836), (.207, -.008, .852), (.140, -.090, .829), (.050, -.088, .829), (.009, .000, .815), (.018, .074, .820))
leg("mid", THIGH, (.064, .120, .682), (.158, .064, .691), (.219, -.008, .706), (.160, -.094, .702), (.070, -.092, .696), (.023, -.010, .683), (.032, .074, .683))
between("hem", "mida midb midc midd mide midf midg", "topa topb topc topd tope topf topg", .775, {"thigh": .9, "hips": .1})
leg("cap", {"thigh": .8, "shin": .2}, (.114, .083, .556), (.154, .050, .562), (.183, .000, .552), (.186, -.058, .556), (.108, -.062, .552), (.085, -.008, .545), (.094, .044, .541))
ring("knee", {"thigh": .5, "shin": .5}, (.125, .080, .510), (.163, .056, .512))
leg("calf", {"thigh": .15, "shin": .85}, (.125, .046, .447), (.163, .025, .449), (.191, -.006, .476), (.197, -.070, .496), (.116, -.072, .490), (.088, -.012, .474), (.107, .058, .461))
leg("shin", SHIN, None, (.171, .000, .358), (.234, -.078, .374), (.196, -.138, .370), (.108, -.136, .366), (.067, -.066, .356), (.104, .038, .354))
add("bend", (.108, -.058, .250), SHIN)  # Curves the inside of the calf without adding an edge.
leg("low", {"shin": .8, "foot": .2}, None, (.180, -.026, .153), (.209, -.066, .151), (.190, -.098, .150), (.146, -.098, .150), (.128, -.048, .152), (.150, .006, .153))
leg("cuff", {"shin": .3, "foot": .7}, None, (.184, .006, .110), (.216, -.064, .068), (.205, -.102, .100), (.146, -.102, .098), (.126, -.050, .082), (.154, .017, .108))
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


add("arm0q", (.234, .037, 1.453), {"chest": .6, "upper_arm": .4})
add("arm0r", (.254, -.018, 1.476), {"chest": .6, "upper_arm": .4})
add("arm0s", (.243, -.073, 1.474), {"chest": .6, "upper_arm": .4})
add("arm0t", (.206, -.098, 1.468), {"chest": .8, "upper_arm": .2})
add("arm1p", (.195, .073, 1.396), {"chest": .75, "upper_arm": .25})  # The point where chest and shoulder meet.
arm("arm1", {"upper_arm": .85, "chest": .15}, None, (.269, .038, 1.401), (.299, -.020, 1.411), (.284, -.077, 1.410), (.206, -.105, 1.388, {"chest": .75, "upper_arm": .25}))
arm("arm2", UPPER, (.200, .056, 1.339, SOCKET), (.268, .035, 1.317), (.309, -.020, 1.329), (.291, -.073, 1.341), (.216, -.090, 1.337, SOCKET), (.196, -.012, 1.298, SOCKET))
arm("arm3", UPPER, (.252, .044, 1.233), (.300, .028, 1.252), (.338, -.020, 1.272), (.324, -.077, 1.270), (.270, -.098, 1.262), (.227, -.034, 1.214))
arm("arm4", {"upper_arm": .5, "forearm": .5}, (.299, .021, 1.143), (.333, .016, 1.153), (.359, -.020, 1.188), (.351, -.073, 1.175), (.305, -.083, 1.158), (.270, -.030, 1.150))
arm("arm5", FORE, (.315, .049, 1.074), (.358, .037, 1.098), (.415, -.004, 1.113), (.401, -.062, 1.098), (.336, -.074, 1.086), (.292, -.006, 1.062))
arm("arm6", {"forearm": .5, "hand": .5}, (.405, .076, .935), (.425, .081, .943), (.456, .056, .945), (.453, .022, .927), (.411, .017, .916), (.392, .040, .926))
arm("palm", HAND, (.452, .124, .823), (.470, .136, .829), (.492, .106, .834), (.490, .034, .828), (.456, .030, .820), (.448, .080, .821))

# Head.
# Built around the landmarks of the head reference: no hair, blank eyes, no lips. Rows of the
# skull run from front centre (0) round to back centre.
for name, *position in (
    ("fore0", 0, 0.1005, 1.719),
    ("fore1", 0.018, 0.099, 1.719),
    ("fore2", 0.037, 0.0915, 1.719),
    ("fore3", 0.056, 0.0765, 1.719),
    ("fore4", 0.069, 0.05, 1.719),
    ("fore5", 0.075, 0.012, 1.719),
    ("fore6", 0.0765, -0.03, 1.719),
    ("fore7", 0.067, -0.065, 1.719),
    ("fore8", 0.041, -0.09, 1.719),
    ("fore9", 0, -0.099, 1.719),
    ("line0", 0, 0.09, 1.747),
    ("line1", 0.02, 0.088, 1.747),
    ("line2", 0.038, 0.0785, 1.747),
    ("line3", 0.054, 0.062, 1.747),
    ("line4", 0.066, 0.038, 1.747),
    ("line5", 0.0725, 0.004, 1.747),
    ("line6", 0.0735, -0.033, 1.747),
    ("line7", 0.0635, -0.065, 1.747),
    ("line8", 0.038, -0.087, 1.747),
    ("line9", 0, -0.0945, 1.747),
    ("dome0", 0, 0.0655, 1.771),
    ("dome1", 0.018, 0.063, 1.771),
    ("dome2", 0.032, 0.0545, 1.771),
    ("dome3", 0.043, 0.039, 1.771),
    ("dome4", 0.0505, 0.02, 1.771),
    ("dome5", 0.054, -0.005, 1.771),
    ("dome6", 0.054, -0.034, 1.771),
    ("dome7", 0.0465, -0.057, 1.771),
    ("dome8", 0.028, -0.0725, 1.771),
    ("dome9", 0, -0.078, 1.771),
    ("peak0", 0, 0.033, 1.785),
    ("peak1", 0.019, 0.022, 1.785),
    ("peak2", 0.026, -0.012, 1.785),
    ("peak3", 0.019, -0.043, 1.785),
    ("peak4", 0, -0.051, 1.785),
    ("peak5", 0, -0.008, 1.79),
    ("brow0", 0, 0.103, 1.692),
    ("brow1", 0.014, 0.102, 1.6885),
    ("brow2", 0.034, 0.0975, 1.6905),
    ("brow3", 0.0535, 0.0835, 1.6895),
    ("brow4", 0.066, 0.058, 1.69),
    ("brow5", 0.0725, 0.02, 1.693),
    ("brow6", 0.0755, -0.03, 1.69),
    ("brow7", 0.0665, -0.064, 1.689),
    ("brow8", 0.041, -0.09, 1.688),
    ("brow9", 0, -0.0985, 1.688),
    ("eye0", 0.0165, 0.086, 1.6725),
    ("eye1", 0.027, 0.087, 1.6795),
    ("eye2", 0.041, 0.0835, 1.6805),
    ("eye3", 0.052, 0.075, 1.675),
    ("eye4", 0.042, 0.0835, 1.6665),
    ("eye5", 0.027, 0.0875, 1.6655),
    ("rim0", 0.0155, 0.0885, 1.659),
    ("rim1", 0.029, 0.0905, 1.6565),
    ("rim2", 0.045, 0.086, 1.658),
    ("rim3", 0.0575, 0.073, 1.663),
    ("rim4", 0.0675, 0.053, 1.667),
    ("rim5", 0.072, 0.016, 1.666),
    ("nose0", 0, 0.0985, 1.68),
    ("nose1", 0.008, 0.096, 1.679),
    ("nose2", 0, 0.1115, 1.657),
    ("nose3", 0.0075, 0.1085, 1.657),
    ("nose4", 0, 0.12, 1.638),
    ("nose5", 0.0092, 0.116, 1.637),
    ("nose6", 0, 0.114, 1.6285),
    ("nose7", 0.0078, 0.111, 1.628),
    ("wing0", 0.0165, 0.097, 1.639),
    ("wing1", 0.0175, 0.0955, 1.627),
    ("wing2", 0, 0.0985, 1.6235),
    ("bone0", 0.032, 0.0885, 1.641),
    ("bone1", 0.0555, 0.0735, 1.65),
    ("bone2", 0.069, 0.049, 1.653),
    ("bone3", 0.071, 0.014, 1.652),
    ("bone4", 0.071, -0.03, 1.653),
    ("bone5", 0.062, -0.06, 1.653),
    ("bone6", 0.038, -0.082, 1.652),
    ("bone7", 0, -0.089, 1.652),
    ("hollow0", 0.029, 0.0885, 1.622),
    ("hollow1", 0.05, 0.0705, 1.621),
    ("hollow2", 0.065, 0.045, 1.623),
    ("hollow3", 0.0685, 0.01, 1.623),
    ("hollow4", 0.064, -0.026, 1.619),
    ("hollow5", 0.056, -0.05, 1.618),
    ("hollow6", 0.034, -0.07, 1.617),
    ("hollow7", 0, -0.076, 1.617),
    ("mouth0", 0, 0.097, 1.602),
    ("mouth1", 0.0185, 0.093, 1.602),
    ("mouth2", 0.0325, 0.083, 1.6),
    ("mouth3", 0.0465, 0.0665, 1.597),
    ("mouth4", 0.0605, 0.041, 1.598),
    ("chin0", 0, 0.093, 1.584),
    ("chin1", 0.0185, 0.0893, 1.585),
    ("chin2", 0, 0.0945, 1.566),
    ("chin3", 0.019, 0.09, 1.566),
    ("chin4", 0, 0.082, 1.553),
    ("chin5", 0.0185, 0.078, 1.554),
    ("jaw0", 0.036, 0.069, 1.561),
    ("jaw1", 0.051, 0.044, 1.57),
    ("jaw2", 0.063, 0.007, 1.587),
):
    add(name, position, HEAD)
for line in """
peak0 peak1 peak2 peak3 peak4 peak5
dome0 dome1 peak0
dome1 dome2 peak1 peak0
dome2 dome3 peak1
dome3 dome4 peak2 peak1
dome4 dome5 dome6 peak2
dome6 dome7 peak3 peak2
dome7 dome8 peak3
dome8 dome9 peak4 peak3
brow0 brow1 nose1 nose0
brow1 eye0 nose1
brow1 brow2 eye1 eye0
brow2 brow3 eye2 eye1
brow3 eye3 eye2
eye0 eye1 eye2 eye3 eye4 eye5
eye0 eye5 rim1 rim0
eye5 eye4 rim2 rim1
eye4 eye3 rim3 rim2
brow3 brow4 rim4 rim3 eye3
nose0 nose1 nose3 nose2
nose1 eye0 rim0 nose3
nose2 nose3 nose5 nose4
nose3 rim0 wing0 nose5
nose5 wing0 wing1 nose7
nose4 nose5 nose7 nose6
nose6 nose7 wing1 wing2
rim0 rim1 bone0 wing0
rim1 rim2 bone1 bone0
rim2 rim3 bone1
rim3 rim4 bone2 bone1
brow4 brow5 rim5 rim4
rim4 rim5 bone3 bone2
brow5 brow6 bone4 bone3 rim5
wing0 bone0 hollow0 wing1
bone0 bone1 hollow1 hollow0
bone1 bone2 hollow2 hollow1
bone2 bone3 hollow3 hollow2
bone3 bone4 hollow4 hollow3
wing2 wing1 mouth1 mouth0
wing1 hollow0 mouth2 mouth1
hollow0 hollow1 mouth3 mouth2
hollow1 hollow2 mouth4 mouth3
hollow2 hollow3 jaw2 mouth4
hollow3 hollow4 jaw2
mouth0 mouth1 chin1 chin0
mouth1 mouth2 chin1
chin0 chin1 chin3 chin2
chin2 chin3 chin5 chin4
chin1 mouth2 mouth3 jaw0 chin3
chin3 jaw0 chin5
mouth3 mouth4 jaw1 jaw0
mouth4 jaw2 jaw1
chin4 chin5 neck1 neck0
chin5 jaw0 neck1
jaw0 jaw1 neck2 neck1
jaw1 jaw2 neck3 neck2
jaw2 hollow4 neck3
hollow4 hollow5 neck4 neck3
hollow5 hollow6 neck5 neck4
hollow6 hollow7 neck6 neck5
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
arm2t rib4 rib5 blade2 arm1t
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
capa knee0 calfa calfg capg
capb capc calfc calfb knee1
capa capb knee1 knee0
knee0 knee1 calfb calfa
capc capd calfd calfc
capd cape calfe calfd
cape capf calff calfe
capf capg calfg calff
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


def digit(name, side, widths, depths, *path):
    """A finger: blocks along a path that starts inside the palm. side runs across it."""
    side = Vector(side).normalized()
    path = [Vector(p) for p in path]
    for i, at in enumerate(path):
        along = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        out = side.cross(along).normalized()
        ring(f"{name}{i}_", HAND, *[at + side * (a * widths[i]) + out * (b * depths[i]) for a, b in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
    for i in range(len(path) - 1):
        for k in range(4):
            face(f"{name}{i}_{k} {name}{i + 1}_{k} {name}{i + 1}_{(k + 1) % 4} {name}{i}_{(k + 1) % 4}")
    for i in (0, len(path) - 1):
        face(" ".join(f"{name}{i}_{k}" for k in range(4)))


for name, y, bend, tip in (("index", .1215, .766, .735), ("middle", .0965, .762, .726), ("ring", .0710, .765, .737), ("little", .0465, .774, .752)):
    digit(name, (0, 1, 0), (.0122, .0118, .0095), (.0165, .0150, .0110),
          (.471, y, .832), (.463, y - .002, bend), (.434, y - .005, tip))
digit("thumb", (0, 1, .25), (.0150, .0150, .0120), (.0150, .0150, .0115),
      (.430, .082, .905), (.408, .108, .858), (.404, .112, .792))

for low, high in (("fore", "line"), ("line", "dome"), ("brow", "fore")):
    for i in range(9):
        face(f"{low}{i} {low}{i + 1} {high}{i + 1} {high}{i}")
for i in range(3):
    face(f"brow{i + 6} brow{i + 7} bone{i + 5} bone{i + 4}")
    face(f"bone{i + 4} bone{i + 5} hollow{i + 5} hollow{i + 4}")

# Ears: a rim around a sunken bowl, leaning out at the back.
EAR = ((.012, 1.664), (.004, 1.675), (-.010, 1.680), (-.021, 1.672), (-.021, 1.653), (-.011, 1.635), (.002, 1.624), (.010, 1.633))
for i, (y, z) in enumerate(EAR):
    x = .078 - y * .5 - max(0, 1.65 - z) * .2
    add(f"earin{i}", (.060, y, z), HEAD)
    add(f"earout{i}", (x, y, z), HEAD)
    add(f"bowl{i}", (x * .5 + .0375, y * .55 - .001, 1.656 + (z - 1.656) * .6), HEAD)
for i in range(8):
    k = (i + 1) % 8
    face(f"earin{i} earin{k} earout{k} earout{i}")
    face(f"earout{i} earout{k} bowl{k} bowl{i}")
face(" ".join(f"earin{i}" for i in range(8)))
face(" ".join(f"bowl{i}" for i in range(8)))


# --- Skeleton: name -> (parent, head, tail) ----------------------------------------
BONES = {
    "hips": (None, (0, 0, .89), (0, 0, 1.03)),
    "spine": ("hips", (0, 0, 1.03), (0, 0, 1.21)),
    "chest": ("spine", (0, 0, 1.21), (0, 0, 1.50)),
    "head": ("chest", (0, 0, 1.50), (0, 0, 1.80)),
}
SHOULDER, ELBOW, WRIST, KNUCKLES = (.236, -.022, 1.408), (.316, -.030, 1.166), (.425, .049, .933), (.471, .083, .826)
HIP, KNEE, ANKLE, TOES = (.110, .004, .860), (.141, .004, .505), (.172, -.050, .110), (.190, .130, .030)
for side, s in (("r", 1), ("l", -1)):
    flip = Matrix.Diagonal((s, 1, 1))
    for parent, names, joints in (("chest", ("upper_arm", "forearm", "hand"), (SHOULDER, ELBOW, WRIST, KNUCKLES)),
                                  ("hips", ("thigh", "shin", "foot"), (HIP, KNEE, ANKLE, TOES))):
        for name, head, tail in zip(names, joints, joints[1:]):
            BONES[f"{name}_{side}"] = (parent, flip @ Vector(head), flip @ Vector(tail))
            parent = f"{name}_{side}"


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS

    data = bpy.data.armatures.new("Skeleton")
    rig = bpy.data.objects.new("Skeleton", data)
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (parent, head, tail) in BONES.items():
        bone = data.edit_bones.new(name)
        bone.head, bone.tail = head, tail
        bone.parent = data.edit_bones[parent] if parent else None
    bpy.ops.object.mode_set(mode="OBJECT")

    # Mirror, sharing the vertices on the centre line.
    corners, mirrored = list(verts), []
    limbs = {"upper_arm", "forearm", "hand", "thigh", "shin", "foot"}
    named = lambda w, side: {(n + side if n in limbs else n): v for n, v in w.items()}
    groups = [named(w, "_r") for w in weights]
    for i, p in enumerate(verts):
        if abs(p.x) < 1e-6:
            mirrored.append(i)
        else:
            mirrored.append(len(corners))
            corners.append(Vector((-p.x, p.y, p.z)))
            groups.append(named(weights[i], "_l"))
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
    for name, color in (("Skin", SKIN), ("Boxers", BOXERS)):
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        material.use_backface_culling = True
        shader = material.node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = (*Color(color).from_srgb_to_scene_linear(), 1)
        shader.inputs["Roughness"].default_value = 1
        mesh.materials.append(material)
    print("triangles:", sum(len(p.vertices) - 2 for p in mesh.polygons))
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


def limb_pose(side, thigh, knee, foot, arm_swing, elbow, spread=8.0, legs_apart=4.0):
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
    }


def idle(t):
    """The rest pose, breathing."""
    breath = math.sin(t * math.tau)
    pose = {"spine": pitch(breath), "chest": pitch(1.2 * breath), "head": pitch(-1.6 * breath)}
    for side in "rl":
        pose["upper_arm_" + side] = pitch(-1.5 * breath)
        pose["forearm_" + side] = pitch(1.5 * breath)
    return pose, 0.0


def run(t):
    phase = t * math.tau
    pose = {
        "hips": yaw(9 * math.sin(phase)) @ pitch(-8),
        "spine": yaw(-9 * math.sin(phase)) @ pitch(-6),
        "chest": yaw(-12 * math.sin(phase)),
        "head": yaw(12 * math.sin(phase)) @ pitch(12),
    }
    for side, p in (("r", phase), ("l", phase + math.pi)):
        swing, recover = math.sin(p), max(0.0, math.cos(p + .35))
        pose |= limb_pose(side, 20 + 44 * swing, 14 + 88 * recover, 8 * swing - 22 * max(0.0, -swing), -5 - 48 * swing, 82, 14)
    return pose, .17 * max(0.0, math.sin(2 * phase - math.pi / 2))


def jump(t):
    sway = math.sin(t * math.tau)
    pose = {"spine": pitch(-6), "head": pitch(8)}
    pose |= limb_pose("r", 58 + 2 * sway, 80, -18, 25, 60, 35 + 3 * sway)
    pose |= limb_pose("l", -8 - 2 * sway, 28, -30, -25, 50, 35 + 3 * sway)
    return pose, None


def fall(t):
    sway = math.sin(t * math.tau)
    pose = {"spine": pitch(-8), "head": pitch(-4)}
    pose |= limb_pose("r", 32 + 4 * sway, 48, -12, 12 + 6 * sway, 35, 78 + 6 * sway, 9)
    pose |= limb_pose("l", 14 - 4 * sway, 38, -16, 12 - 6 * sway, 35, 78 - 6 * sway, 9)
    return pose, None


def ghost(t):
    """Floating, legs trailing."""
    sway = math.sin(t * math.tau)
    pose = {"hips": pitch(-14), "spine": pitch(4 + 2 * sway), "head": pitch(12 - 2 * sway)}
    pose |= limb_pose("r", -6 + 5 * sway, 30 - 5 * sway, -32, 14 + 4 * sway, 32, 30 + 5 * sway, 4)
    pose |= limb_pose("l", -12 - 5 * sway, 46 + 5 * sway, -32, 14 + 4 * sway, 32, 30 + 5 * sway, 4)
    return pose, None


def crouch(t):
    breath = math.sin(t * math.tau)
    pose = {"hips": pitch(-15), "spine": pitch(-14 + breath), "chest": pitch(-6), "head": pitch(32 - breath)}
    for side in "rl":
        pose |= limb_pose(side, 90, 125, 50, 22, 55 + 2 * breath, 20, 14)
    return pose, 0.0


def crouch_walk(t):
    phase = t * math.tau
    pose = {"hips": yaw(5 * math.sin(phase)) @ pitch(-16), "spine": yaw(-5 * math.sin(phase)) @ pitch(-14), "chest": pitch(-6), "head": pitch(33)}
    for side, p in (("r", phase), ("l", phase + math.pi)):
        thigh, knee = 76 + 24 * math.sin(p), 104 + 26 * max(0.0, math.cos(p)) - 8 * math.sin(p)
        pose |= limb_pose(side, thigh, knee, 16 - thigh + knee, 18 - 14 * math.sin(p), 58, 20, 10)
    return pose, 0.0


def slide(t):
    """Low on one hip: right leg out in front, left folded under, left arm out for balance."""
    sway = math.sin(t * math.tau)
    pose = {"drop": -.68, "hips": pitch(28), "spine": pitch(-14 + sway), "chest": pitch(-8), "head": pitch(-8)}
    pose |= limb_pose("r", 57, 6, -25, 35 + 2 * sway, 45, 32)
    pose |= limb_pose("l", 52, 140, -30, -20 + 3 * sway, 25, 58 + 3 * sway, 28)
    return pose, None


def mantle(t):
    """Hands up on the ledge, knees tucked, then the arms push down."""
    reach = min(1.0, 2 - 2 * t)
    tuck = .5 + t if t < .5 else 1 - .8 * (t - .5)
    pose = {"spine": pitch(-16), "chest": pitch(-10), "head": pitch(17)}
    for side, thigh, knee in (("r", 74, 109), ("l", 43, 80)):
        pose |= limb_pose(side, thigh * tuck, knee * tuck, -25 * tuck, 14 + 135 * reach, 14 + 34 * (1 - abs(reach * 2 - 1)), 8)
    return pose, None


CLIPS = {"idle": (idle, 144), "run": (run, 32), "jump": (jump, 60), "fall": (fall, 36), "ghost": (ghost, 120),
         "crouch": (crouch, 144), "crouch_walk": (crouch_walk, 48), "slide": (slide, 60), "mantle": (mantle, 16)}


def lowest_foot(rig):
    points = []
    for side in "rl":
        bone = rig.pose.bones["foot_" + side]
        to_pose = bone.matrix @ bone.bone.matrix_local.inverted()
        s = 1 if side == "r" else -1
        points += [(to_pose @ Vector((s * x, y, 0))).z for x, y in ((.175, -.112), (.177, .206))]
    return min(points)


def animate(rig):
    rig.animation_data_create()
    for name, (pose_at, length) in CLIPS.items():
        action = bpy.data.actions.new(name)
        rig.animation_data.action = action
        hips = rig.pose.bones["hips"]
        for frame in range(0, length + 1, 2 if length < 60 else 6):
            pose, lift = pose_at(frame / length)
            for bone in rig.pose.bones:
                rest = bone.bone.matrix_local.to_quaternion()
                bone.rotation_mode = "QUATERNION"
                bone.rotation_quaternion = rest.inverted() @ pose.get(bone.name, Quaternion()) @ rest
            hips.location = hips.bone.matrix_local.to_quaternion().inverted() @ Vector((0, 0, pose.get("drop", 0)))
            bpy.context.view_layer.update()
            if lift is not None:  # Keep the lower foot on the floor.
                offset = Vector((0, 0, lift - lowest_foot(rig)))
                hips.location = hips.bone.matrix_local.to_quaternion().inverted() @ offset
            for bone in rig.pose.bones:
                bone.keyframe_insert("rotation_quaternion", frame=frame)
            hips.keyframe_insert("location", frame=frame)
        track = rig.animation_data.nla_tracks.new()
        track.name = name
        track.strips.new(name, 0, action)
        track.mute = True
        rig.animation_data.action = None


if __name__ == "__main__":
    skeleton, _ = build()
    animate(skeleton)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT), export_format="GLB", export_animation_mode="NLA_TRACKS",
        export_force_sampling=True, export_optimize_animation_size=True, export_materials="EXPORT", export_yup=True)
