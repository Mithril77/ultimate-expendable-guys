"""Builds the Robot skin: content/cosmetics/robot/robot.glb for the male and robot_her.glb for the female.

Run after editing, or after changing a body: python tools/build_robot.py
A dark frame, the body itself but slimmer, bends like the body does. Stiff armour plates lie over it, each on one bone.
They are measured off the skin, so the robot keeps the shape of either body, and stay just under it, so that clothes and
hats fit. Only the right half is given.
"""
import shutil

import build_cosmetics as cosmetics
import build_character as body
import bmesh  # Only exists once bpy is loaded.
import numpy as np
from build_skeleton import fits_him, for_her, under_skin
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from paint_character import DENSITY

NAME = "robot"
FRAME, GREY, NAVY, STEEL, ORANGE, LENS, RIM = range(7)
# Each dark to light.
GREYS = ["4b4d50", "696b6d", "878887", "9c9d9a", "aeaeaa", "c1c0ba"]
NAVYS = ["0e1420", "151e30", "1d2942", "263553", "324465", "47597a"]
STEELS = ["0e0f11", "17191c", "23262a", "33373c", "4a4f55", "686d73"]
ORANGES = ["6b2c10", "a3481a", "c9642a", "e39048"]
TONES = GREYS + NAVYS + STEELS + ORANGES
START = {GREY: 0, NAVY: 6, FRAME: 12, STEEL: 12, RIM: 12}
UNDER = .0035  # How far the plates are below the skin.
# And the frame, on each part. Deeper than the plates are flat, or it would stick out between their corners.
SLIM = {"chest": .024, "spine": .016, "hips": .020, "thigh": .022, "knee": .012, "shin": .016, "clavicle": .014, "shoulder": .016, "upper_arm": .016, "elbow": .010, "forearm": .013, "hand": .0075, "head": .012}


def measured():
    """The body as it is now: its skin to measure, and which way each point of it faces."""
    ears = {i for name, i in body.points.items() if name.startswith("ear")}
    shape, verts = bmesh.new(), []
    for v in body.verts:
        verts.append(shape.verts.new(v))
    twins = [v if abs(v.co.x) < 1e-5 else shape.verts.new((-v.co.x, v.co.y, v.co.z)) for v in verts]
    for f in body.faces:
        if not ears & set(f):
            for side in (verts, twins):
                try:
                    shape.faces.new([side[i] for i in f])
                except ValueError:
                    pass  # It lies on the centre line.
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.normal_update()
    return BVHTree.FromBMesh(shape), [v.normal.copy() for v in verts], ears


def make(place):
    """place: moves a spot in one part of his body to where it is in this one."""
    cloth = cosmetics.Cloth()
    cloth.marks = []
    V = Vector
    skin, normals, ears = measured()
    at_height = lambda z: place("trunk", V((0, 0, z))).z
    ends = {name: [V(end) for end in both[1:]] for name, both in body.BONES.items()}

    def tube(name, held, *path, sides=8, stuff=STEEL, turn=(0, 1, 0)):
        """Through spots that are given as (where, half its width). held: a weight, or one per spot."""
        spots, rings = [V(at) for at, _ in path], []
        for i, (at, wide) in enumerate(path):
            along = (spots[min(i + 1, len(path) - 1)] - spots[max(i - 1, 0)]).normalized()
            ahead = (V(turn) - along * along.dot(V(turn))).normalized()
            side = along.cross(ahead)
            ring = []
            for k in range(sides):
                angle = 2 * np.pi * (k + .5) / sides
                cloth.add(f"{name}{i}_{k}", spots[i] + (side * np.cos(angle) + ahead * np.sin(angle)) * wide, held[i] if isinstance(held, list) else held)
                ring.append(f"{name}{i}_{k}")
            rings.append(ring)
        for i, (a, b) in enumerate(zip(rings, rings[1:])):
            for k in range(sides):
                n = (k + 1) % sides
                cloth.face([a[k], a[n], b[n], b[k]], stuff, (spots[i] + spots[i + 1]) / 2)
        cloth.face(rings[0], stuff, spots[1])
        cloth.face(rings[-1], stuff, spots[-2])

    def reach(start, way, most):
        far = skin.ray_cast(start, way)[3]
        return min(far if far is not None else most, most)

    def finer(columns):
        """With another column in between each two."""
        between = [tuple((a + b) / 2 for a, b in zip(*pair)) for pair in zip(columns, columns[1:])]
        return [c for pair in zip(columns, between) for c in pair] + [columns[-1]]

    def around(name, held, start, end, columns, stuff, rows=3, most=.13, under=UNDER):
        """A plate round a limb. columns: (degrees, from where, to where), 0 in front, 90 outside; the rest as a share of the bone."""
        along = (end - start).normalized()
        ahead = (V((0, 1, 0)) - along * along.y).normalized()
        out = ahead.cross(along)
        out = out if out.x > 0 else -out
        grid = []
        for r in range(rows):
            row = []
            for degrees, low, high in finer(columns):
                a = np.radians(degrees)
                way, at = ahead * np.cos(a) + out * np.sin(a), start.lerp(end, low + (high - low) * r / (rows - 1))
                row.append(at + way * (reach(at, way, most) - under))
            grid.append(row)
        cloth.plate(name, grid, held, stuff, lambda at: start + along * (at - start).dot(along), lining=FRAME, thick=.008)

    def trunk(name, held, columns, stuff, rows=3, most=.2, under=UNDER):
        """The same round the trunk, 180 behind, and from top to bottom by his height."""
        def centre(z):
            inside = V((0, -.035 if z > 1.0 else 0, z))
            return V((0, inside.y + (reach(inside, V((0, 1, 0)), .2) - reach(inside, V((0, -1, 0)), .2)) / 2, z))

        grid = []
        for r in range(rows):
            row = []
            for degrees, high, low in finer(columns):
                a = np.radians(degrees)
                at, way = centre(at_height(high + (low - high) * r / (rows - 1))), V((np.sin(a), np.cos(a), 0))
                spot = at + way * (reach(at, way, most) - under)
                row.append(V((0, spot.y, spot.z)) if degrees in (0, 180) else spot)
            grid.append(row)
        cloth.plate(name, grid, held, stuff, lambda at: centre(at.z), lining=FRAME, thick=.008)

    def mark(part, a, b, wide=.0045, stuff=ORANGE, flat=False):
        """flat: on whatever is straight behind it, seen from the front."""
        cloth.marks.append((place(part, V(a)), place(part, V(b)), wide, stuff, flat))

    # --- Frame ---
    chin = place("head", V((0, 0, 1.575))).z
    only_foot = lambda i: all(bone.startswith("foot") for bone in body.weights[i])
    used = [f for f in body.faces if not ears & set(f) and max(body.verts[i].z for i in f) < chin + .03 and not all(only_foot(i) for i in f)]
    for i in sorted({i for f in used for i in f}):
        slim = sum(SLIM.get(bone.removesuffix("_r"), .0035) * share for bone, share in body.weights[i].items())
        at = body.verts[i] - normals[i] * slim * (1 if place is fits_him else .85)
        cloth.add(f"frame{i}", (0 if abs(body.verts[i].x) < 1e-5 else max(at.x, .001), at.y, at.z), body.weights[i])
    for f in used:
        names, outside = [f"frame{i}" for i in f], sum((normals[i] for i in f), V())
        cloth.face(names, FRAME, sum((cloth.points[n] for n in names), V()) / len(f) - outside)

    # --- Head: a box with its corners cut off, and one big lens ---
    HEAD = {"head": 1}
    spot = lambda *at: place("head", V(at))
    #           height, half its width, where the corner starts, front, front at the side, back at the side, back
    sections = ((1.584, .047, .034, .084, .066, -.018, -.034), (1.606, .066, .046, .102, .080, -.034, -.054), (1.660, .078, .052, .110, .084, -.054, -.078),
                (1.728, .081, .055, .109, .080, -.058, -.086), (1.772, .077, .053, .096, .068, -.054, -.080), (1.793, .060, .042, .066, .044, -.036, -.056))
    for i, (z, wide, corner, front, front_side, back_side, back) in enumerate(sections):
        for k, at in enumerate(((0, front), (corner, front), (wide, front_side), (wide, back_side), (corner, back), (0, back))):
            cloth.add(f"head{i}_{k}", spot(*at, z), HEAD)
    core = spot(0, .01, 1.69)
    for i in range(len(sections) - 1):
        for k in range(5):
            stuff = NAVY if k == 2 and i < 4 or k == 3 or i == 0 else GREY
            cloth.face([f"head{i}_{k}", f"head{i}_{k + 1}", f"head{i + 1}_{k + 1}", f"head{i + 1}_{k}"], stuff, core)
    cloth.face([f"head{len(sections) - 1}_{k}" for k in range(6)], GREY, core)
    cloth.face([f"head0_{k}" for k in range(6)], STEEL, core)

    def lens(name, x, z, wide, front, sides, glass):
        """A dark ring that stands out, with the glass sunk into it."""
        middle = spot(x, front, z)
        loops = []
        for title, share, back in (("base", 1.18, -.014), ("rim", 1.0, 0), ("lip", .74, 0), ("glass", .66, -.006)):
            loop = []
            for k in range(sides):
                angle = 2 * np.pi * k / sides
                at = spot(x + np.sin(angle) * wide * share, front + back, z + np.cos(angle) * wide * share)
                if x == 0:
                    if at.x < -1e-5:
                        continue
                    at.x = 0 if abs(at.x) < 1e-5 else at.x
                cloth.add(f"{name}_{title}{k}", at, HEAD)
                loop.append(f"{name}_{title}{k}")
            loops.append(loop)
        count = len(loops[0])
        for (a, b), inwards in zip(zip(loops, loops[1:]), (False, False, True)):
            for k in range(count - (x == 0)):
                n = (k + 1) % count
                cloth.face([a[k], a[n], b[n], b[k]], RIM, middle - V((0, .05 if not inwards else 0, 0)), inwards)
        cloth.face(loops[-1], glass, middle - V((0, .05, 0)))

    lens("eye", 0, 1.690, .033, .117, 12, LENS)
    lens("sensor", .047, 1.727, .0095, .112, 6, LENS)
    tube("ear", HEAD, (spot(.066, -.010, 1.672), .021 * (spot(1, 0, 0) - spot(0, 0, 0)).x), (spot(.0815, -.010, 1.672), .019 * (spot(1, 0, 0) - spot(0, 0, 0)).x), sides=8, turn=(0, 0, 1))
    for z in (1.617, 1.634):  # Vents where a mouth would be.
        mark("head", (0, .1, z), (.026, .1, z), .0042, RIM, True)
    tube("neck", [HEAD, {"head": .5, "chest": .5}, {"chest": 1}], *((place("trunk", V(at)), .0065) for at in ((.040, .030, 1.585), (.044, .024, 1.525), (.056, .022, 1.465))), sides=6)
    mark("head", (.076, .050, 1.735), (.076, .050, 1.705))

    # --- Trunk ---
    HIPS, SPINE, CHEST = {"hips": 1}, {"spine": 1}, {"chest": 1}
    trunk("breast", CHEST, ((0, 1.418, 1.262), (18, 1.420, 1.254), (36, 1.420, 1.246), (52, 1.414, 1.244), (66, 1.400, 1.262)), GREY, rows=7)
    trunk("gorget", CHEST, ((0, 1.458, 1.430), (35, 1.462, 1.432), (62, 1.468, 1.432)), NAVY, rows=2)
    trunk("side", CHEST, ((80, 1.300, 1.235), (98, 1.300, 1.225), (116, 1.300, 1.235)), NAVY)
    trunk("back", CHEST, ((180, 1.440, 1.262), (160, 1.440, 1.256), (142, 1.436, 1.246), (126, 1.420, 1.262)), GREY, rows=5)
    for i, (top, low, wide) in enumerate(((1.240, 1.188, 40), (1.178, 1.126, 33), (1.116, 1.062, 27))):
        trunk(f"belly{i}_", SPINE if i else {"spine": .5, "chest": .5}, ((0, top, low), (wide / 2, top, low), (wide, top - .008, low + .008)), (NAVY, GREY, GREY)[i], rows=2)
    for i in range(5):
        z = 1.232 - i * .046
        held = {"chest": .6, "spine": .4} if i == 0 else SPINE if i < 4 else {"spine": .5, "hips": .5}
        trunk(f"vertebra{i}_", held, ((180, z, z - .034), (166, z - .004, z - .030)), STEEL, rows=2)
    trunk("waist", SPINE, ((78, 1.170, 1.075), (100, 1.176, 1.070), (122, 1.170, 1.075)), NAVY)
    trunk("front", HIPS, ((0, 1.040, .880), (20, 1.040, .890), (40, 1.030, .930)), GREY)
    trunk("hip", HIPS, ((62, 1.020, .955), (90, 1.030, .935), (118, 1.020, .945)), NAVY)
    trunk("seat", HIPS, ((180, 1.000, .890), (160, 1.006, .880), (138, 1.000, .895)), GREY)
    for i, (degrees, high, low) in enumerate(((56, 1.240, 1.030), (143, 1.240, 1.020))):  # Pistons beside the belly and the spine.
        spots = []
        for z in (high, (high + low) / 2, low):
            at, a = V((0, 0, at_height(z))), np.radians(degrees)
            way = V((np.sin(a), np.cos(a), 0))
            spots.append(at + way * (reach(at, way, .2) - .0135))
        tube(f"rod{i}_", [CHEST, SPINE, HIPS], *((at, .0055) for at in spots), sides=6)
        tube(f"sleeve{i}_", [{"chest": .9, "spine": .1}, SPINE], (spots[0].lerp(spots[1], .15), .0095), (spots[1], .0095), sides=6, stuff=STEEL)
    breast = lambda r, c: cloth.points[f"breast{r}_{c}"]  # Measured, because her chest stands out.
    a, b = (cloth.points[f"gorget0_{c}"].lerp(cloth.points[f"gorget1_{c}"], .5) for c in (1, 2))
    cloth.marks.append((a, b, .0045, ORANGE, False))
    for r in range(6):
        cloth.marks.append((breast(r, 0), breast(r + 1, 0), .004, RIM, False))  # A seam down the middle.
    for r in (2, 3):
        cloth.marks.append((cloth.points[f"side{r - 1}_0"], cloth.points[f"side{r - 1}_4"], .003, RIM, False))
    mark("trunk", (.030, -.120, 1.300), (.030, -.120, 1.270))

    # --- Arms ---
    limb = lambda name: ends[name + "_r"]
    CLAVICLE, UPPER, FORE, HAND = {"clavicle": 1}, {"upper_arm": 1}, {"forearm": 1}, {"hand": 1}
    a, b = limb("upper_arm")
    around("pauldron", UPPER, a, b, ((-40, .10, .34), (0, -.02, .38), (45, -.10, .42), (90, -.13, .44), (135, -.10, .42), (180, -.02, .38), (215, .10, .34)), NAVY, rows=4, most=.085)
    around("sleeve", UPPER, a, b, ((-70, .52, .80), (-20, .50, .84), (30, .49, .86), (90, .49, .87), (150, .49, .86), (200, .50, .84), (250, .52, .80)), GREY, most=.075)
    a, b = limb("forearm")
    around("elbow_guard", FORE, a, b, ((20, .17, .50), (60, .14, .54), (110, .12, .56), (160, .14, .54), (210, .17, .50)), GREY, most=.075)
    around("inner_guard", FORE, a, b, ((235, .20, .50), (285, .20, .50), (355, .20, .50)), NAVY, rows=2, most=.075)
    around("cuff", FORE, a, b, [(k * 60 - 30, .60, .90) for k in range(6)] + [(329.9, .60, .90)], NAVY, most=.06)
    a, b = limb("hand")
    around("knuckles", HAND, a, b, ((40, .15, .85), (70, .08, .95), (100, .08, .95), (130, .15, .85)), GREY, rows=2, most=.05)

    # --- Legs ---
    THIGH, SHIN, FOOT = {"thigh": 1}, {"shin": 1}, {"foot": 1}
    a, b = limb("thigh")
    around("thigh", THIGH, a, b, ((-50, .26, .74), (-15, .16, .82), (25, .10, .84), (65, .06, .82), (100, .08, .76)), GREY, rows=5, most=.12)
    around("hamstring", THIGH, a, b, ((125, .14, .74), (160, .20, .80), (195, .24, .80), (230, .28, .74)), NAVY, rows=4, most=.12)
    around("kneecap", {"knee": 1}, a, b, ((-48, .95, 1.03), (-18, .91, 1.07), (18, .91, 1.07), (48, .95, 1.03)), NAVY, most=.08)
    a, b = limb("shin")
    around("shin", SHIN, a, b, ((-75, .20, .76), (-35, .14, .84), (0, .12, .86), (35, .14, .84), (80, .20, .76)), GREY, rows=5, most=.09)
    around("calf", SHIN, a, b, ((110, .18, .66), (150, .14, .72), (190, .14, .72), (235, .18, .66)), NAVY, rows=4, most=.09)
    out = lambda name, t: limb(name)[0].lerp(limb(name)[1], t)
    for name, lows in (("thigh", (.36, .46)), ("upper_arm", (.60, .70))):  # A short orange line on the outside.
        line = []
        for t in lows:
            start, way = out(name, t), V((.8, .6, 0)) if name == "thigh" else V((1, 0, 0))
            line.append(start + way * (reach(start, way, .12) - UNDER))
        cloth.marks.append((*line, .0045, ORANGE, False))

    # --- Feet: a heel, a middle and a toe ---
    foot = lambda *at: place("foot", V(at))
    def shoe(name, stuff, *rows):
        """rows: how far ahead, the inner and outer side, and how high."""
        loops = []
        for i, (y, inner, outer, top) in enumerate(rows):
            bevel = (outer - inner) * .22
            loop = []
            for k, at in enumerate(((inner, y, .004), (inner, y, top * .6), (inner + bevel, y, top), (outer - bevel, y, top), (outer, y, top * .6), (outer, y, .004))):
                cloth.add(f"{name}{i}_{k}", foot(*at), FOOT)
                loop.append(f"{name}{i}_{k}")
            loops.append(loop)
        middle = sum((cloth.points[n] for loop in loops for n in loop), V()) / (len(loops) * 6)
        for p, q in zip(loops, loops[1:]):
            for k in range(6):
                n = (k + 1) % 6
                cloth.face([p[k], p[n], q[n], q[k]], stuff, middle)
        cloth.face(loops[0], stuff, middle)
        cloth.face(loops[-1], stuff, middle)

    shoe("heel", NAVY, (-.116, .146, .200, .050), (-.060, .134, .212, .074), (-.022, .134, .214, .074))
    shoe("instep", GREY, (-.016, .136, .214, .086), (.050, .136, .226, .064), (.108, .138, .236, .046))
    shoe("toe", NAVY, (.114, .140, .238, .042), (.158, .146, .234, .034), (.186, .156, .214, .020))
    ankle = limb("foot")[0]
    tube("ankle", FOOT, (ankle + V((0, 0, .004)), .026 if place is fits_him else .021), (foot(.174, -.038, .055), .030 if place is fits_him else .022), turn=(0, 1, 0))

    under_skin(cloth)
    cloth.mirror()
    kept = [i for i, f in enumerate(cloth.polygons) if not all(n.startswith("sensor") and n.endswith("*") for n in f)]  # Only on one side.
    cloth.polygons, cloth.stuff = [cloth.polygons[i] for i in kept], [cloth.stuff[i] for i in kept]
    cloth.marks += [(V((-a.x, a.y, a.z)), V((-b.x, b.y, b.z)), *rest) for a, b, *rest in cloth.marks]
    cloth.eye = spot(0, 0, 1.690)
    return cloth


def far_from(p, a, b):
    """How far each spot is from the nearest point of a line."""
    a, along = np.array(a), np.array(b) - np.array(a)
    t = np.clip((p - a) @ along / max(along @ along, 1e-9), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * along, axis=1)


def painter(cloth):
    def paint(p, n, stuff):
        stuff = np.broadcast_to(stuff, len(p)).copy()
        cell = np.floor(np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1) * DENSITY + .5)
        grain = np.modf(np.abs(np.sin(cell @ [12.9898, 78.233, 37.719]) * 43758.5453))[0]
        patch = np.modf(np.abs(np.sin(np.floor(cell / 3) @ [39.346, 11.135, 83.155]) * 24634.6345))[0]
        edge = np.full(len(p), 1.0)
        for kind in (GREY, NAVY, STEEL):
            own = stuff == kind
            if own.any():
                for a, b in cloth.edges.get(kind, []):
                    edge[own] = np.minimum(edge[own], far_from(p[own], a, b))
        light = (n[:, 2] > .5) * 1 - (n[:, 2] < -.5)
        tone = np.full(len(p), 3) + light - (patch > .88)
        rubbed = (edge < .006) & (grain > .25)
        tone = np.where(rubbed, tone + 1, tone)
        tone = np.where((patch > .90) & (grain > .55) & (edge < .012), 1, tone)  # Chipped.
        ribs = np.mod(cell[:, 2], 3) == 0
        frame = 1 + light * .5 + np.where(ribs, 1, 0)
        tone = np.where(stuff == FRAME, frame, np.where(stuff == RIM, 1 + light + (grain > .8), tone))
        code = np.array([START.get(int(kind), 0) for kind in stuff]) + np.clip(np.round(tone), 0, 5)
        for a, b, wide, kind, flat in cloth.marks:
            far = far_from(p * [1, 0, 1], np.array(a) * [1, 0, 1], np.array(b) * [1, 0, 1]) + (n[:, 1] < .2) if flat else far_from(p, a, b)
            near = (far < wide) & np.isin(stuff, (GREY, NAVY))
            code = np.where(near, 18 + 2 if kind == ORANGE else 13, code)
        glass = stuff == LENS
        off = np.linalg.norm(p[:, [0, 2]] - np.array([cloth.eye.x, cloth.eye.z]), axis=1)
        code = np.where(glass, 18 + np.where(off > .018, 1, np.where(off > .009, 2, 3)), code)
        return cosmetics.dye(TONES, code.astype(int))

    return paint


def save(place, name):
    cloth = make(place)
    points, polygons, *rest = cloth.result(painter(cloth), exact=True)
    leg = [all(bone.startswith(("thigh", "knee", "shin", "foot")) for bone in weight) for weight in rest[2]]
    # The game hides these in clothes that hide the legs. They would stick out through trousers and shoes.
    cosmetics.build(name, points, polygons, *rest, apart=("Feet", lambda corners: all(leg[i] for i in corners)))


if __name__ == "__main__":
    save(fits_him, NAME)
    import build_character_female as female  # Only now: it reshapes the body.

    female.use_her_paint()
    save(for_her(female), NAME + "_her")
    folder = cosmetics.COSMETICS / (NAME + "_her")
    shutil.move(folder / f"{NAME}_her.glb", cosmetics.COSMETICS / NAME / f"{NAME}_her.glb")
    shutil.rmtree(folder)
