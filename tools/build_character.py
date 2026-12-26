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


def refine(longest, roundness):
    """Halves edges longer than this, so the body's polygons match the head's in size.

    Placed points stay put and new ones bulge slightly with the surface. Edges facing each other
    across a quad are split together, which keeps the rows running cleanly round the body.
    """
    edges = lambda f: [tuple(sorted(e)) for e in zip(f, f[1:] + f[:1])]
    body = [i for i, f in enumerate(faces) if any(weights[v] != HEAD for v in f)]
    row = {e: e for i in body for e in edges(faces[i])}

    def find(e):
        while row[e] != e:
            e = row[e]
        return e

    normals = [Vector() for _ in verts]
    for i in body:
        f = faces[i]
        if len(f) == 4:
            a, b, c, d = edges(f)
            row[find(a)], row[find(b)] = find(c), find(d)
        middle = sum((verts[v] for v in f), Vector()) / len(f)
        for a, b in zip(f, f[1:] + f[:1]):
            area = (verts[a] - middle).cross(verts[b] - middle)
            normals[a] += area
            normals[b] += area
    for v, n in zip(verts, normals):
        if v.x == 0:
            n.x = 0  # The other half pulls the other way.
        n.normalize()
    rows = {}
    for e in row:
        rows.setdefault(find(e), []).append((verts[e[0]] - verts[e[1]]).length)
    trim = {e for i in boxer_faces for e in edges(faces[i])} & {e for i in body if i not in boxer_faces for e in edges(faces[i])}

    def middle_of(corners, level=False):
        at = sum((verts[v] for v in corners), Vector()) / len(corners)
        out = sum((normals[v] * (verts[v] - at).dot(normals[v]) for v in corners), Vector()) / len(corners)
        if level:
            out.z = 0  # Keeps the edges of the boxers straight.
        blend = {}
        for v in corners:
            for bone, weight in weights[v].items():
                blend[bone] = blend.get(bone, 0) + weight / len(corners)
        verts.append(at + out * roundness)
        weights.append(blend)
        return len(verts) - 1

    middles = {e: middle_of(e, e in trim) for e in row if sum(rows[find(e)]) / len(rows[find(e)]) > longest}
    old, boxers = list(faces), set(boxer_faces)
    faces.clear()
    boxer_faces.clear()
    for i, f in enumerate(old):
        loop, cuts = [], []
        for v, e in zip(f, edges(f)):
            loop.append(v)
            if e in middles:
                cuts.append(len(loop))
                loop.append(middles[e])
        parts = [tuple(loop)]
        if i in body and len(cuts) > 1:
            centre = [middle_of(f)] if len(cuts) > 2 else []
            turned = lambda a, b: loop[a:b + 1] if a < b else loop[a:] + loop[:b + 1]
            parts = [tuple(turned(a, b) + centre) for a, b in zip(cuts, cuts[1:] + cuts[:1])]
        if i in boxers:
            boxer_faces.update(range(len(faces), len(faces) + len(parts)))
        faces.extend(parts)


HIPS, SPINE, CHEST, HEAD = {"hips": 1}, {"spine": 1}, {"chest": 1}, {"head": 1}
UPPER, FORE, HAND = {"upper_arm": 1}, {"forearm": 1}, {"hand": 1}
THIGH, SHIN, FOOT = {"thigh": 1}, {"shin": 1}, {"foot": 1}
HEAD_SIZE, HEAD_BASE = 1.08, Vector((0, -.01, 1.575))
SOCKET, NECK = {"chest": .5, "upper_arm": .5}, {"chest": .6, "head": .4}

# Torso rings run from front centre (0), round the side (3), to back centre (6).
ring("neck", HEAD, (0, .048, 1.566), (.030, .041, 1.567), (.043, .022, 1.572), (.0475, -.008, 1.584), (.0455, -.040, 1.590), (.033, -.064, 1.591), (0, -.070, 1.591))
ring("base", NECK, (0, .061, 1.470), (.041, .052, 1.482), (.066, .030, 1.497), (.067, .003, 1.523), (.065, -.043, 1.529), (.042, -.076, 1.518), (0, -.082, 1.511))
ring("clav", CHEST, (0, .082, 1.452), (.019, .080, 1.464), (.142, .040, 1.474))
ring("trap", CHEST, (.178, -.015, 1.495), (.160, -.072, 1.488))
ring("blade", CHEST, (.105, -.122, 1.460), (0, -.110, 1.454), (.115, -.138, 1.336), (0, -.124, 1.336))
# The chest plate: its lower edge (pec), and the end of the panel under it (rib).
add("sternum", (0, .134, 1.398), CHEST)
add("plate", (.092, .112, 1.405), CHEST)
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
# Construction planes: a round skull, one slanted plane for each eye socket, a box nose, a front
# plane from the cheekbone to the chin, the side of the jaw and a chin bevel. No hair, eyes or lips.
# Rows of the skull run from front centre (0) round to back centre.
for name, *position in (
    ("cap0", 0, 0.012, 1.7805),
    ("cap1", 0, -0.036, 1.7805),
    ("dome0", 0, 0.06, 1.7685),
    ("dome1", 0.03, 0.049, 1.768),
    ("dome2", 0.0465, 0.016, 1.7665),
    ("dome3", 0.0505, -0.017, 1.766),
    ("dome4", 0.043, -0.054, 1.766),
    ("dome5", 0.024, -0.0715, 1.766),
    ("dome6", 0, -0.077, 1.766),
    ("line0", 0, 0.091, 1.736),
    ("line1", 0.043, 0.073, 1.736),
    ("line2", 0.063, 0.035, 1.736),
    ("line3", 0.07, -0.014, 1.736),
    ("line4", 0.061, -0.065, 1.736),
    ("line5", 0.0355, -0.0905, 1.736),
    ("line6", 0, -0.097, 1.736),
    ("brow0", 0, 0.0985, 1.6925),
    ("brow1", 0.015, 0.0965, 1.6905),
    ("brow2", 0.049, 0.08, 1.692),
    ("brow3", 0.0665, 0.047, 1.692),
    ("brow4", 0.073, -0.006, 1.692),
    ("brow5", 0.067, -0.062, 1.689),
    ("brow6", 0.041, -0.09, 1.688),
    ("brow7", 0, -0.0985, 1.688),
    ("cheek0", 0.0165, 0.0835, 1.669),
    ("cheek1", 0.057, 0.0615, 1.671),
    ("cheek2", 0.0665, 0.052, 1.655),
    ("cheek3", 0.0705, 0.004, 1.657),
    ("cheek4", 0.0455, 0.0693, 1.612),
    ("nose0", 0, 0.0955, 1.682),
    ("nose1", 0.0085, 0.0935, 1.681),
    ("nose2", 0, 0.117, 1.637),
    ("nose3", 0.0085, 0.114, 1.636),
    ("nose4", 0.016, 0.0905, 1.628),
    ("nose5", 0, 0.0965, 1.625),
    ("chin0", 0, 0.0965, 1.5735),
    ("chin1", 0.0155, 0.092, 1.5735),
    ("chin2", 0, 0.0885, 1.556),
    ("chin3", 0.0215, 0.083, 1.5595),
    ("jaw0", 0.043, 0.043, 1.567),
    ("jaw1", 0.0585, -0.002, 1.585),
    ("nape0", 0.0605, -0.022, 1.621),
    ("nape1", 0.056, -0.051, 1.619),
    ("nape2", 0.034, -0.0715, 1.618),
    ("nape3", 0, -0.077, 1.618),
):
    add(name, position, HEAD)
for line in """
dome0 dome1 cap0
dome1 dome2 cap0
dome2 dome3 cap1 cap0
dome3 dome4 cap1
dome4 dome5 cap1
dome5 dome6 cap1
brow0 brow1 brow2 line1 line0
brow0 brow1 nose1 nose0
brow1 brow2 cheek1 cheek0 nose1
brow2 brow3 cheek2 cheek1
brow3 brow4 cheek3 cheek2
nose0 nose1 nose3 nose2
nose1 cheek0 nose4 nose3
nose2 nose3 nose4 nose5
cheek0 cheek1 cheek2 cheek4 chin1 nose4
nose5 nose4 chin1 chin0
cheek2 cheek3 jaw1 jaw0 cheek4
cheek4 jaw0 chin3 chin1
chin0 chin1 chin3 chin2
brow4 brow5 nape1 nape0 cheek3
cheek3 nape0 jaw1
brow5 brow6 nape2 nape1
brow6 brow7 nape3 nape2
chin2 chin3 neck1 neck0
chin3 jaw0 neck2 neck1
jaw0 jaw1 neck3 neck2
jaw1 nape0 neck3
nape0 nape1 neck4 neck3
nape1 nape2 neck5 neck4
nape2 nape3 neck6 neck5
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
clav0 sternum plate clav1
sternum pec0 pec1 plate
plate pec1 arm1p
clav1 plate arm1p clav2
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
capa knee0 calfg capg
knee0 calfa calfg
capb capc calfc knee1
knee1 calfc calfb
capa capb knee1 knee0
knee0 knee1 calfb calfa
capc capd calfd calfc
capd cape calfe calfd
cape capf calff calfe
capf capg calfg calff
calfg calfa shing
calfa calfb shinb shing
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


refine(.06, .4)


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

for i in range(6):
    face(f"line{i} line{i + 1} dome{i + 1} dome{i}")
for i in range(1, 6):
    face(f"brow{i + 1} brow{i + 2} line{i + 1} line{i}")

# Ears: a block each, bevelled towards the outer face and leaning out at the back.
EAR = ((.012, 1.661), (-.004, 1.679), (-.021, 1.672), (-.020, 1.650), (-.002, 1.624), (.010, 1.633))
for i, (y, z) in enumerate(EAR):
    add(f"earin{i}", (.060, y, z), HEAD)
    add(f"earout{i}", (.080 - y * .5 - max(0, 1.65 - z) * .2, y * .85 - .001, 1.654 + (z - 1.654) * .88), HEAD)
for i in range(6):
    k = (i + 1) % 6
    face(f"earin{i} earin{k} earout{k} earout{i}")
face(" ".join(f"earin{i}" for i in range(6)))
face(" ".join(f"earout{i}" for i in range(6)))
for v, weight in zip(verts, weights):
    if weight == HEAD:
        v[:] = HEAD_BASE + (v - HEAD_BASE) * HEAD_SIZE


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


def foot_path(t, stance, toe, swing):
    """Where a foot is at t in its step: the ankle's y and z, and the foot's pitch.

    For the first part of the step, stance, the toes stay on the ground and travel back from toe[0]
    to toe[1] at a constant speed while the heel peels off. Then it passes through the swing keys.
    """
    def on_ground(x):
        lift = -toe[2] * ease(x, .3, 1)
        a = math.radians(lift)
        return (toe[0] + (toe[1] - toe[0]) * x - .256 * math.cos(a) - .11 * math.sin(a), .11 * math.cos(a) - .256 * math.sin(a), lift)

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


def step(pose, side, height, foot, *arms, legs_apart=4.0, wrist=0.0):
    """Bends a leg so its ankle reaches foot, with the hips at this height. The hips' own turn is undone."""
    s = 1 if side == "r" else -1
    pivot, hips = Vector(BONES["hips"][1]), pose["hips"]
    joint = hips @ (Vector((s * HIP[0], HIP[1], HIP[2])) - pivot) + Vector((0, 0, height))
    y, z, tilt = foot
    upper, lower = math.dist(HIP[1:], KNEE[1:]), math.dist(KNEE[1:], ANKLE[1:])
    slant = math.degrees(math.atan2(KNEE[1] - ANKLE[1], KNEE[2] - ANKLE[2]))
    y, z = y - joint.y, joint.z - z - .012  # The hips' roll would push the soles into the floor.
    reach = min(math.hypot(y, z), .995 * (upper + lower))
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


def mantle(t):
    """Hands up on the ledge, knees tucked one after the other, then the arms push down."""
    push, right, left = ease(t, .3, .9), ease(t, 0, .45) * (1 - .5 * ease(t, .6, 1)), ease(t, .2, .7) * (1 - .4 * ease(t, .75, 1))
    pose = {"spine": pitch(-6 - 16 * push), "chest": pitch(4 - 16 * push), "head": pitch(24 - 6 * push)}
    for side, thigh, knee, tuck in (("r", 82, 112, right), ("l", 56, 92, left)):
        pose |= limb_pose(side, thigh * tuck, 12 + knee * tuck, -30 + 10 * tuck, 152 - 136 * push, 12 + 52 * math.sin(math.pi * push), 8, wrist=-50 * push)
    return pose, None


CLIPS = {"idle": (idle, 240), "run": (run, 32), "jump": (jump, 24), "fall": (fall, 40), "land": (land, 22), "ghost": (ghost, 120),
         "crouch": (crouch, 144), "crouch_walk": (crouch_walk, 36), "turn": (turn_step, 28), "slide": (slide, 60), "mantle": (mantle, 16)}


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


if __name__ == "__main__":
    skeleton, _ = build()
    animate(skeleton)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT), export_format="GLB", export_animation_mode="NLA_TRACKS",
        export_force_sampling=True, export_optimize_animation_size=True, export_materials="EXPORT", export_yup=True)
