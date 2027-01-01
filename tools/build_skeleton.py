"""Builds the Skeleton skin: content/cosmetics/skeleton/skeleton.glb for the male and skeleton_her.glb for the female.

Run after editing, or after changing a body: python tools/build_skeleton.py
The bones are laid out inside his body, and moved into hers from joint to joint. All of them stay under the skin, so that
clothes and hats fit over them like over the body. Only the right half is given.
"""
import shutil

import build_cosmetics as cosmetics
import build_character as body
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from paint_character import DENSITY

BONE, TOOTH, HOLLOW, GAP = range(4)
TONES = ["0b0908", "17120f", "4a3d2e", "7c6b51", "a39272", "c2b391", "d6caab", "e6dcc3"]
UNDER_SKIN = .003
NAME = "skeleton"
HIS = {name: [Vector(end) for end in ends[1:]] for name, ends in body.BONES.items()}
# How high things are on his trunk, and on hers. She is narrower and flatter too.
LEVELS = (.80, .89, 1.03, 1.21, 1.34, 1.452, 1.50), (.835, .895, 1.018, 1.150, 1.262, 1.360, 1.3906)


def fits_him(_, p):
    return p


def make(place):
    """place: moves a spot in one part of his body to where it is in this one."""
    cloth = cosmetics.Cloth()
    V = Vector

    def tube(name, part, held, *path, sides=6, stuff=BONE, turn=(0, 1, 0)):
        """Along a path of (spot, half its width, half its depth). turn: which way the depth goes. held: a weight, or one per spot."""
        spots = [place(part, V(at)) for at, *_ in path]
        size = 1 if place is fits_him else {"trunk": .80, "foot": .66, "hand": .74, "head": .93}.get(part, .84)
        rings = []
        for i, (_, wide, deep) in enumerate(path):
            along = (spots[min(i + 1, len(path) - 1)] - spots[max(i - 1, 0)]).normalized()
            ahead = (V(turn) - along * along.dot(V(turn))).normalized()
            side = along.cross(ahead)
            ring = []
            for k in range(sides):
                angle = 2 * np.pi * (k + .5) / sides
                cloth.add(f"{name}{i}_{k}", spots[i] + (side * np.cos(angle) * wide + ahead * np.sin(angle) * deep) * size, held[i] if isinstance(held, list) else held)
                ring.append(f"{name}{i}_{k}")
            rings.append(ring)
        for i, (a, b) in enumerate(zip(rings, rings[1:])):
            for k in range(sides):
                n = (k + 1) % sides
                cloth.face([a[k], a[n], b[n], b[k]], stuff, (spots[i] + spots[i + 1]) / 2)
        cloth.face(rings[0], stuff, spots[1])
        cloth.face(rings[-1], stuff, spots[-2])

    def block(name, part, held, low, high, stuff=BONE, taper=1.0):
        """A box, narrower at the bottom by taper. One that reaches the centre line is only its right half."""
        spots = {}
        middle = (V(low) + V(high)) / 2
        for i, x in enumerate((low[0], high[0])):
            for j, y in enumerate((low[1], high[1])):
                for k, z in enumerate((low[2], high[2])):
                    by = taper if k == 0 else 1
                    at = place(part, V((x if low[0] == 0 else middle.x + (x - middle.x) * by, middle.y + (y - middle.y) * by, z)))
                    cloth.add(f"{name}{i}{j}{k}", at, held)
                    spots[i, j, k] = f"{name}{i}{j}{k}"
        inside = sum((cloth.points[n] for n in spots.values()), V()) / 8
        for axis in range(3):
            for end in (0, 1):
                if axis == 0 and end == 0 and low[0] == 0:
                    continue
                a, b = [k for k in range(3) if k != axis]
                ring = []
                for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    key = [0, 0, 0]
                    key[axis], key[a], key[b] = end, u, v
                    ring.append(spots[tuple(key)])
                cloth.face(ring, stuff, inside)

    # --- Skull ---
    HEAD = {"head": 1}
    for name, *at in (
        ("t0", 0, .040, 1.797), ("t1", .045, -.006, 1.795), ("t2", 0, -.050, 1.795),
        ("l0", 0, .096, 1.764), ("l1", .053, .071, 1.762), ("l2", .076, -.004, 1.763), ("l3", .053, -.065, 1.758), ("l4", 0, -.081, 1.758),
        ("b0", 0, .110, 1.712), ("b1", .030, .110, 1.715), ("b2", .062, .092, 1.713), ("b3", .083, -.003, 1.704), ("b4", .058, -.074, 1.705), ("b5", 0, -.094, 1.705),
        ("o0", .054, -.066, 1.658), ("o1", 0, -.085, 1.658), ("u0", .055, -.030, 1.628), ("u1", 0, -.058, 1.628),
        ("g0", 0, .106, 1.692),
        ("r0", .017, .107, 1.695), ("r1", .038, .108, 1.7015), ("r2", .058, .095, 1.694), ("r3", .064, .088, 1.676), ("r4", .056, .090, 1.657), ("r5", .038, .098, 1.651), ("r6", .019, .104, 1.659), ("r7", .0125, .106, 1.677),
        ("v", .067, .066, 1.682), ("z0", .069, .080, 1.652), ("z1", .056, .084, 1.636), ("z2", .058, .040, 1.642),
        ("m1", .034, .098, 1.632), ("a", 0, .112, 1.666), ("n1", .008, .108, 1.655), ("n2", .0135, .104, 1.641), ("n3", .009, .103, 1.633), ("n4", 0, .105, 1.637),
        ("q0", 0, .104, 1.621), ("q1", .020, .101, 1.621), ("q2", .035, .086, 1.621), ("q3", .040, .050, 1.621), ("e0", 0, .050, 1.621),
    ):
        cloth.add(name, place("head", V(at)), HEAD)
    core = place("head", V((0, 0, 1.69)))
    for line in """t0 t1 t2|l0 l1 t1 t0|l1 l2 t1|l2 l3 t1|l3 l4 t2 t1|b0 b1 l0|b1 l1 l0|b1 b2 l1|b2 b3 l2 l1|b3 b4 l3 l2|b4 b5 l4 l3
b3 b4 o0 u0|b4 b5 o1 o0|o0 o1 u1 u0|b0 b1 r0 g0|b1 r1 r0|b1 b2 r2 r1|b2 v r3 r2|b2 b3 v|v b3 u0 z2|v z0 r4 r3|v z2 z0|z0 z1 r4|r4 z1 m1 r5
g0 r0 r7 a|r7 r6 n1 a|r6 r5 n2 n1|r5 m1 n2|n2 m1 q1 n3|n3 q1 q0 n4|m1 q2 q1|z1 q2 m1|z1 z2 q3 q2|z0 z2 z1|z2 u0 q3|q3 u0 u1|q3 u1 e0|q0 q1 q2 q3 e0""".replace("\n", "|").split("|"):
        cloth.face(line, BONE, core)
    # The sockets and the nose go in, and get dark.
    for title, rim, back, shrink, centre in (("socket", [f"r{i}" for i in range(8)], .034, .62, (.036, .100, 1.676)), ("nostril", ["a", "n1", "n2", "n3", "n4"], .020, .6, (0, .104, 1.646))):
        middle, deep = place("head", V(centre)), []
        for n in rim:
            at = cloth.points[n]
            inner = middle + (at - middle) * shrink
            inner.y = middle.y - back
            cloth.add(n + "_deep", (0 if at.x == 0 else inner.x, inner.y, inner.z), HEAD)
            deep.append(n + "_deep")
        for i in range(len(rim) - (title == "nostril")):
            k = (i + 1) % len(rim)
            cloth.face([rim[i], rim[k], deep[k], deep[i]], HOLLOW, middle - V((0, back / 2, 0)), True)
        cloth.face(deep, HOLLOW, middle, True)
    tube("cheekbone", "head", HEAD, ((.066, .076, 1.654), .005, .007), ((.077, .040, 1.657), .004, .006), ((.074, .000, 1.660), .004, .006), ((.060, -.020, 1.660), .004, .006), sides=4, turn=(0, 0, 1))
    # The jaw, and between it and the skull two rows of teeth in front of the dark.
    sections = (((0, .104), (0, .088), 1.591, 1.566), ((.025, .099), (.019, .084), 1.591, 1.567), ((.044, .070), (.034, .064), 1.594, 1.572), ((.057, .028), (.046, .028), 1.606, 1.583), ((.060, .006), (.050, .006), 1.622, 1.600))
    for i, (out, into, top, low) in enumerate(sections):
        for name, (x, y), z in (("a", out, top), ("b", (out[0], out[1] - .003), low), ("c", into, low), ("d", into, top)):
            cloth.add(f"jaw{i}{name}", place("head", V((x, y, z))), HEAD)
    for i in range(len(sections) - 1):
        inside = sum((cloth.points[f"jaw{k}{c}"] for k in (i, i + 1) for c in "abcd"), V()) / 8
        for a, b in ("ab", "bc", "cd", "da"):
            cloth.face(f"jaw{i}{a} jaw{i}{b} jaw{i + 1}{b} jaw{i + 1}{a}", BONE, inside)
    cloth.face("jaw4a jaw4b jaw4c jaw4d", BONE, cloth.points["jaw3a"])
    tube("ramus", "head", HEAD, ((.056, .012, 1.598), .005, .015), ((.062, .010, 1.650), .005, .010), sides=4)
    block("mouth", "head", HEAD, (0, .035, 1.588), (.031, .082, 1.625), GAP)
    for row, (top, low) in enumerate(((1.624, 1.6075), (1.606, 1.589))):
        for i, (x, y, turn) in enumerate(((.0055, .1005, 0), (.0165, .099, .15), (.0265, .0925, .6), (.0335, .081, 1.1))):
            across, out = V((np.cos(turn), -np.sin(turn), 0)), V((np.sin(turn), np.cos(turn), 0))
            for k, (u, v) in enumerate(((-1, 1), (1, 1), (1, -1), (-1, -1))):
                for end, z in (("t", top), ("l", low)):
                    cloth.add(f"tooth{row}{i}{k}{end}", place("head", V((x, y, z)) + across * u * .0046 + out * v * .005), HEAD)
            inside = place("head", V((x, y, (top + low) / 2)))
            for k in range(3):
                cloth.face([f"tooth{row}{i}{a}" for a in (f"{k}t", f"{(k + 1) % 4}t", f"{(k + 1) % 4}l", f"{k}l")], TOOTH, inside)
            for end in "tl":
                cloth.face([f"tooth{row}{i}{k}{end}" for k in range(4)], TOOTH, inside)

    # --- Spine: every vertebra is stiff, and turns a little more than the one below it. ---
    def held(z):
        for (low, a), (high, b) in zip(((.98, "hips"), (1.12, "spine"), (1.27, "chest"), (1.47, "chest")), ((1.12, "spine"), (1.27, "chest"), (1.47, "chest"), (1.58, "head"))):
            if z <= high:
                share = min(max((z - low) / (high - low), 0), 1)
                return {"chest": 1} if a == b else {n: w for n, w in ((a, 1 - share), (b, share)) if w > .01}
        return HEAD

    spine = lambda z: float(np.interp(z, (.97, 1.08, 1.25, 1.40, 1.50, 1.60), (-.042, -.030, -.062, -.070, -.040, -.018)))
    heights = [1.000 + .0385 * i for i in range(13)] + [1.497, 1.525, 1.553, 1.581, 1.607]
    for i, z in enumerate(heights):
        neck = z > 1.48
        tall, wide, y = (.010, .017, spine(z)) if neck else (.0145, .023 - .006 * (z - 1) / .46, spine(z))
        block(f"disc{i}", "trunk", held(z), (0, y - .017, z - tall), (wide, y + .017, z + tall))
        block(f"spur{i}", "trunk", held(z), (0, y - (.028 if neck else .036), z - tall * .9), (.0045, y - .014, z + tall * .2))
        if not neck and i < 12:
            block(f"wing{i}", "trunk", held(z), (.012, y - .020, z - .005), (.036 if z < 1.2 else .030, y - .010, z + .005))

    # --- Ribs ---
    CHEST = {"chest": 1}
    #        back z, front z, width, front y, how far round (180 reaches the breastbone)
    ribs = ((1.448, 1.428, .070, .072, 180), (1.418, 1.390, .096, .092, 180), (1.385, 1.352, .114, .104, 180), (1.350, 1.313, .126, .112, 180), (1.314, 1.276, .132, .114, 180),
            (1.277, 1.236, .132, .112, 170), (1.240, 1.196, .126, .106, 152), (1.203, 1.165, .114, .096, 122), (1.168, 1.142, .096, .080, 92))
    for i, (high, low, wide, front, end) in enumerate(ribs):
        back = spine(high) - .010
        path = []
        for t in np.linspace(12, end, 9 if end > 130 else 7):
            a = np.radians(t)
            middle, half = (front + back - .012) / 2, (front - back + .012) / 2
            x, y = np.sin(a) ** .85 * wide if t < 180 else .010, middle - np.cos(a) * half
            z = high + (low - high) * np.clip((t - 12) / 128, 0, 1) + (max(t - 140, 0) / 40) * (.016 if i > 2 else .006)
            path.append(((max(x, .010), y, z), .0045, .0095 if i else .0085))
        tube(f"rib{i}_", "trunk", CHEST if i < 7 else {"chest": .8, "spine": .2}, *path, sides=4, turn=(0, 0, 1))
    block("manubrium", "trunk", CHEST, (0, .070, 1.408), (.026, .090, 1.452), taper=.62)
    block("sternum", "trunk", CHEST, (0, .098, 1.282), (.016, .118, 1.412), taper=.8)
    block("xiphoid", "trunk", CHEST, (0, .104, 1.256), (.008, .114, 1.286), taper=.5)

    # --- Hips ---
    HIPS = {"hips": 1}
    middle = lambda at: V((at.x * .3, .02, at.z))
    ilium = [[(.024, -.078, .990), (.070, -.074, 1.018), (.116, -.022, 1.022), (.128, .044, .985)],
             [(.028, -.074, .948), (.068, -.062, .955), (.104, -.018, .955), (.112, .038, .946)],
             [(.046, -.050, .905), (.076, -.038, .895), (.100, -.004, .890), (.096, .034, .898)]]
    cloth.plate("ilium", [[place("trunk", V(at)) for at in row] for row in ilium], HIPS, BONE, middle, lining=BONE, thick=.012)
    tube("pubis", "trunk", HIPS, ((.094, .022, .898), .012, .012), ((.050, .058, .893), .009, .009), ((.002, .066, .880), .010, .013), turn=(0, 0, 1))
    tube("ischium", "trunk", HIPS, ((.090, -.010, .892), .016, .016), ((.068, -.034, .846), .012, .013), ((.044, .008, .840), .008, .009), ((.010, .056, .872), .008, .009), turn=(1, 0, 0))
    block("sacrum", "trunk", HIPS, (0, -.084, .905), (.034, -.050, .990), taper=.5)
    block("tailbone", "trunk", HIPS, (0, -.076, .872), (.009, -.060, .908), taper=.5)

    # --- Arms ---
    COLLAR, UPPER, FORE, HAND = {"clavicle": 1}, {"upper_arm": 1}, {"forearm": 1}, {"hand": 1}
    tube("collarbone", "clavicle", COLLAR, ((.020, .070, 1.442), .011, .010), ((.070, .060, 1.452), .007, .007), ((.140, .018, 1.462), .007, .007), ((.206, -.030, 1.450), .011, .008), turn=(0, 0, 1))
    shoulder_blade = [[(.056, -.100, 1.440), (.120, -.096, 1.446), (.186, -.062, 1.432)], [(.062, -.112, 1.385), (.108, -.108, 1.385), (.152, -.082, 1.382)], [(.076, -.116, 1.316), (.088, -.116, 1.306), (.102, -.110, 1.316)]]
    cloth.plate("scapula", [[place("clavicle", V(at)) for at in row] for row in shoulder_blade], COLLAR, BONE, lambda at: V((at.x * .8, .05, at.z)), lining=BONE, thick=.007)
    tube("scapula_ridge", "clavicle", COLLAR, ((.062, -.114, 1.412), .004, .005), ((.140, -.106, 1.436), .006, .008), ((.212, -.052, 1.452), .011, .007), sides=4, turn=(0, 0, 1))
    tube("shoulder_socket", "clavicle", COLLAR, ((.160, -.072, 1.410), .012, .010), ((.196, -.036, 1.414), .021, .017), turn=(0, 0, 1))
    tube("humerus", "upper_arm", UPPER, ((.216, -.022, 1.440), .016, .016), ((.222, -.022, 1.418), .029, .028), ((.240, -.023, 1.380), .021, .020), ((.262, -.025, 1.330), .012, .012),
         ((.296, -.028, 1.225), .012, .011), ((.309, -.029, 1.186), .024, .012), ((.316, -.030, 1.164), .024, .014))
    tube("ulna", "forearm", FORE, ((.313, -.044, 1.182), .009, .010), ((.317, -.034, 1.152), .013, .014), ((.340, -.022, 1.105), .0085, .0085), ((.408, .032, .960), .0075, .0075), ((.418, .038, .940), .010, .010), sides=5)
    tube("radius", "forearm", FORE, ((.332, -.020, 1.156), .011, .011), ((.352, .000, 1.115), .008, .008), ((.385, .040, 1.020), .009, .009), ((.424, .064, .955), .011, .011), ((.430, .064, .938), .013, .013), sides=5)
    tube("wrist", "hand", HAND, ((.425, .050, .938), .009, .021), ((.437, .058, .912), .012, .027), ((.444, .064, .894), .010, .026), sides=6)
    for name, y, bend, tip in (("index", .1215, .766, .735), ("middle", .0965, .762, .726), ("ring", .0710, .765, .737), ("little", .0465, .774, .752)):
        start = .064 + (y - .084) * .55
        tube(f"palm_{name}", "hand", HAND, ((.442, start, .902), .006, .006), ((.458, (start + y) / 2, .868), .0045, .0045), ((.470, y, .834), .008, .008), sides=4)
        tube(f"finger_{name}", "hand", {"fingers": 1}, ((.471, y, .826), .0075, .0075), ((.468, y - .001, .797), .005, .005), ((.463, y - .002, bend + .004), .007, .007), sides=4)
        tube(f"tip_{name}", "hand", {"tips": 1}, ((.462, y - .002, bend - .002), .0065, .0065), ((.436, y - .005, tip + .003), .0045, .0045), sides=4)
    tube("palm_thumb", "hand", HAND, ((.434, .080, .904), .007, .007), ((.420, .096, .880), .005, .005), ((.409, .107, .862), .0075, .0075), sides=4)
    tube("tip_thumb", "hand", {"thumb": 1}, ((.408, .108, .854), .007, .007), ((.405, .111, .826), .005, .005), ((.404, .112, .796), .006, .006), sides=4)

    # --- Legs ---
    THIGH, SHIN, FOOT = {"thigh": 1}, {"shin": 1}, {"foot": 1}
    tube("femur_head", "thigh", THIGH, ((.084, .002, .888), .014, .014), ((.098, .001, .880), .022, .022), ((.112, .000, .870), .014, .014), ((.140, -.004, .850), .014, .015), turn=(0, 1, 0))
    tube("femur", "thigh", THIGH, ((.146, -.006, .880), .013, .015), ((.146, -.006, .850), .020, .019), ((.143, -.002, .800), .015, .015), ((.140, .006, .690), .013, .014),
         ((.140, .004, .585), .016, .015), ((.140, .000, .540), .029, .021), ((.140, -.002, .512), .028, .023))
    tube("kneecap", "thigh", {"knee": 1}, ((.142, .046, .548), .009, .006), ((.142, .050, .530), .017, .010), ((.142, .046, .508), .008, .006))
    tube("tibia", "shin", SHIN, ((.140, .000, .500), .028, .021), ((.141, .000, .475), .025, .020), ((.143, .000, .435), .014, .016), ((.156, -.022, .270), .012, .013), ((.166, -.044, .140), .013, .013), ((.166, -.048, .108), .020, .017))
    tube("fibula", "shin", SHIN, ((.174, -.018, .468), .011, .011), ((.176, -.026, .430), .006, .007), ((.184, -.044, .260), .0055, .006), ((.190, -.056, .130), .007, .007), ((.192, -.056, .094), .009, .010), sides=4)
    tube("ankle", "foot", FOOT, ((.176, -.060, .096), .016, .016), ((.176, -.020, .076), .020, .017), ((.184, .024, .056), .025, .013), turn=(0, 0, 1))
    tube("heel", "foot", FOOT, ((.174, -.030, .062), .014, .016), ((.172, -.078, .044), .016, .022), ((.172, -.106, .030), .014, .018), turn=(0, 0, 1))
    for i, (x, y) in enumerate(((.154, .186), (.174, .192), (.193, .188), (.212, .178), (.230, .164))):
        big = 1.3 if i == 0 else 1
        start = .168 + i * .0095
        tube(f"sole{i}_", "foot", FOOT, ((start, .018, .052), .006 * big, .007), (((start + x) / 2, .070, .038), .0045 * big, .005), ((x, y - .062, .021), .0075 * big, .008), sides=4, turn=(0, 0, 1))
        tube(f"toe{i}_", "foot", FOOT, ((x, y - .056, .019), .0065 * big, .007), ((x + .001, y - .030, .015), .0048 * big, .005), ((x + .002, y - .008, .010), .0062 * big, .006), sides=4, turn=(0, 0, 1))

    under_skin(cloth)
    cloth.mirror()
    return cloth


def under_skin(cloth):
    """Moves whatever comes too close to the skin back under it."""
    ears = {i for name, i in body.points.items() if name.startswith("ear")}
    faces = [f for f in body.faces if not ears & set(f)]
    count = len(body.verts)
    skin = BVHTree.FromPolygons(body.verts + [Vector((-v.x, v.y, v.z)) for v in body.verts], faces + [tuple(i + count for i in reversed(f)) for f in faces])
    # The points were laid out by hand, so the polygons of the body may still face either way.
    for _ in range(4):
        moved = 0
        for name, at in cloth.points.items():
            spot, way, _, far = skin.find_nearest(at)
            outside = sum(skin.ray_cast(at, d)[0] is None for d in (Vector((.31, .9, .2)), Vector((-.7, -.6, .3)), Vector((.2, -.3, .9)), Vector((-.2, .4, -.9)))) > 1
            if outside or far < UNDER_SKIN - 1e-4:
                into = (spot - at).normalized() if outside else (at - spot).normalized()
                goal = spot + into * UNDER_SKIN
                cloth.points[name] = Vector((0 if at.x == 0 else goal.x, goal.y, goal.z))
                moved += 1
                if _ == 0 and (goal - at).length > .008:
                    print(f"  {name} moved {(goal - at).length * 1000:.0f} mm")
        print(f"{moved} points were too close to the skin")
        if not moved:
            break


def paint(p, n, stuff):
    cell = np.floor(np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1) * DENSITY + .5)
    grain = np.modf(np.abs(np.sin(cell @ [12.9898, 78.233, 37.719]) * 43758.5453))[0]
    patch = np.modf(np.abs(np.sin(np.floor(cell / 3) @ [39.346, 11.135, 83.155]) * 24634.6345))[0]
    bone = 5 + (n[:, 2] > .5) - (n[:, 2] < -.5) + (grain > .93) - (patch > .86)
    return cosmetics.dye(TONES, np.select([stuff == HOLLOW, stuff == GAP, stuff == TOOTH], [n[:, 1] < .6, 0, 6 + (n[:, 1] > .5)], bone))


def save(place, name):
    points, polygons, *rest = make(place).result(paint)
    foot = [any(bone.startswith("foot") for bone in weight) for weight in rest[2]]
    cosmetics.build(name, points, polygons, *rest, apart=("Feet", lambda corners: all(foot[i] for i in corners)))  # The game hides them in shoes.


def for_her(female):
    """Where the parts of his skeleton go in her."""
    hers = {name: [Vector(end) for end in ends[1:]] for name, ends in body.BONES.items()}
    settled = Vector((0, female.FORWARD, female.LONGER))

    def place(part, p):
        if part == "head":
            return body.HEAD_BASE + (p - body.HEAD_BASE) * female.HEAD - Vector((0, female.HEAD_BACK, female.DOWN)) + settled
        if part == "hand":
            return female.hand(p) + settled
        if part == "foot":
            middle = .176 + (p.y + .11) * .071
            return Vector((.046 + (p.x - middle) * .60, -.070 + (p.y + .118) * .672, p.z * .85))
        if part == "trunk":
            z = p.z
            if z > 1.50:  # The neck, up to her head.
                top = place("head", Vector((0, 0, 1.607))).z
                up = LEVELS[1][-1] + (z - 1.50) / .107 * (top - LEVELS[1][-1])
            else:
                up = float(np.interp(z, *LEVELS))
            wide = float(np.interp(z, (.89, 1.03, 1.15, 1.30, 1.45), (.80, .82, .66, .70, .66)))
            deep = float(np.interp(z, (.89, 1.03, 1.20, 1.35, 1.45, 1.60), (.78, .74, .68, .60, .60, .9)))
            back = float(np.interp(z, (.89, 1.03, 1.20, 1.35, 1.50, 1.60), (-.004, -.004, -.010, -.030, -.028, -.030)))
            return Vector((p.x * wide, p.y * deep + back, up))
        (a, b), (c, d) = HIS[part + "_r"], hers[part + "_r"]
        was, now = (b - a).normalized(), (d - c).normalized()
        t = (p - a).dot(was)
        out = p - a - was * t
        return c + now * (t * (d - c).length / (b - a).length) + was.rotation_difference(now) @ out * (.78 if part == "clavicle" else .74)

    return place


if __name__ == "__main__":
    save(fits_him, NAME)
    import build_character_female as female  # Only now: it reshapes the body.

    female.use_her_paint()
    save(for_her(female), NAME + "_her")
    folder = cosmetics.COSMETICS / (NAME + "_her")
    shutil.move(folder / f"{NAME}_her.glb", cosmetics.COSMETICS / NAME / f"{NAME}_her.glb")
    shutil.rmtree(folder)
