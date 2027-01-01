"""Builds the Robot skin: content/cosmetics/robot/robot.glb for the male and robot_her.glb for the female.

Run after editing, or after changing a body: python tools/build_robot.py
A thin dark frame, the body itself drawn in towards its bones, bends like the body does, and so do the wires along it.
Stiff, boxy armour plates lie over them, each on one bone. They are measured off the skin, so the robot keeps the shape of either body, and stay just under it, so that clothes and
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
FRAME, GREY, NAVY, STEEL, LENS, RIM, RED, YELLOW, BLUE, GREEN = range(10)
# Each dark to light.
GREYS = ["4b4d50", "696b6d", "878887", "9c9d9a", "aeaeaa", "c1c0ba"]
NAVYS = ["0e1420", "151e30", "1d2942", "263553", "324465", "47597a"]
STEELS = ["0e0f11", "17191c", "23262a", "33373c", "4a4f55", "686d73"]
WIRES = {RED: ["54171a", "8f2c2b", "b04a42"], YELLOW: ["6e511a", "a98332", "c9a655"], BLUE: ["1d4a63", "34789a", "5b9fbc"], GREEN: ["23452c", "3c7348", "619a69"]}
GLASS = ["5a5a5a", "a0a0a0", "ffffff"]  # The game puts the eye colour on it.
TONES = GREYS + NAVYS + STEELS + GLASS + sum(WIRES.values(), [])
START = {GREY: 0, NAVY: 6, FRAME: 12, STEEL: 12, RIM: 12, LENS: 18, RED: 21, YELLOW: 24, BLUE: 27, GREEN: 30}
UNDER = .0035  # How far the plates are below the skin.
# How thick the frame is next to the body, and right at the joints.
THIN, JOINT = .62, .46
WIRE = .0058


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
    shape.verts.index_update()
    return BVHTree.FromBMesh(shape), [v.normal.copy() for v in verts], ears, [[v.index for v in f.verts] for f in shape.faces]


def make(place):
    """place: moves a spot in one part of his body to where it is in this one."""
    cloth = cosmetics.Cloth()
    cloth.marks = []
    V = Vector
    skin, normals, ears, corners = measured()
    small = 1 if place is fits_him else .85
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

    def round_bone(start, end):
        """Which way is ahead and which is out from a bone. For a collarbone, out is up."""
        along = (end - start).normalized()
        ahead = (V((0, 1, 0)) - along * along.y).normalized()
        out = ahead.cross(along)
        return along, ahead, out if (out.z if abs(along.x) > .7 else out.x) > 0 else -out

    def around(name, held, start, end, columns, stuff, rows=3, most=.13, under=UNDER):
        """A plate round a limb, straight from end to end. columns: (degrees, from where, to where), 0 in front, 90 outside; the rest as a share of the bone."""
        along, ahead, out = round_bone(start, end)
        grid = [[] for _ in range(rows)]
        for degrees, low, high in columns:
            a = np.radians(degrees)
            way = ahead * np.cos(a) + out * np.sin(a)
            spots = [start.lerp(end, low + (high - low) * r / (rows - 1)) for r in range(rows)]
            far = [reach(at, way, most) - under for at in spots]
            for r, at in enumerate(spots):
                grid[r].append(at + way * min(far[r], far[0] + (far[-1] - far[0]) * r / (rows - 1)))
        cloth.plate(name, grid, held, stuff, lambda at: start + along * (at - start).dot(along), lining=FRAME, thick=.008)

    def centre(z):
        """The middle of the trunk at this height."""
        inside = V((0, -.035 if z > 1.0 else 0, z))
        return V((0, inside.y + (reach(inside, V((0, 1, 0)), .2) - reach(inside, V((0, -1, 0)), .2)) / 2, z))

    def trunk(name, held, columns, stuff, rows=3, most=.2, under=UNDER):
        """The same round the trunk, 180 behind, and from top to bottom by his height."""
        grid = []
        for r in range(rows):
            row = []
            for degrees, high, low in columns:
                a = np.radians(degrees)
                at, way = centre(at_height(high + (low - high) * r / (rows - 1))), V((np.sin(a), np.cos(a), 0))
                spot = at + way * (reach(at, way, most) - under)
                row.append(V((0, spot.y, spot.z)) if degrees in (0, 180) else spot)
            grid.append(row)
        cloth.plate(name, grid, held, stuff, lambda at: centre(at.z), lining=FRAME, thick=.008)

    def held_like(at):
        """How the skin nearest to this spot hangs on the bones."""
        near, _, f, _ = skin.find_nearest(at)
        found, total = {}, 0
        for i in corners[f]:
            i = i if i < len(body.verts) else twin_of[i]
            share = 1 / ((body.verts[i] - near).length + .004)
            total += share
            for bone, w in body.weights[i].items():
                found[bone] = found.get(bone, 0) + w * share
        found = {bone: w / total for bone, w in found.items() if w / total > .04}
        return {bone: w / sum(found.values()) for bone, w in found.items()}

    def wire(name, stuff, *path, wide=WIRE):
        """A cable just under the skin. path: (a bone, degrees, share of it, how deep), or "trunk" with his height for the share."""
        spots = []
        for part, degrees, t, deep in path:
            a = np.radians(degrees)
            if part == "trunk":
                at, way = centre(at_height(t)), V((np.sin(a), np.cos(a), 0))
            else:
                start, end = ends[part + "_r"]
                _, ahead, out = round_bone(start, end)
                at, way = start.lerp(end, t), ahead * np.cos(a) + out * np.sin(a)
            spots.append(at + way * (reach(at, way, .2 if part == "trunk" else .1) - deep * small))
        whole = [spots[0] * 2 - spots[1], *spots, spots[-1] * 2 - spots[-2]]
        bent = []
        for a, b, c, d in zip(whole, whole[1:], whole[2:], whole[3:]):  # Curved through all of them.
            for t in (0, .25, .5, .75):
                bent.append((b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t ** 2 + (b * 3 - a - c * 3 + d) * t ** 3) / 2)
        bent.append(spots[-1])
        for at in bent:
            at.x = max(at.x, .0062)
        tube(name, [held_like(at) for at in bent], *((at, wide * small) for at in bent), sides=5, stuff=stuff, turn=(.3, .9, .2))

    def mark(a, b, wide=.004, stuff=RIM):
        """A dark line on the plates, between two of their points."""
        cloth.marks.append((a, b, wide, stuff))

    limb = lambda name: ends[name + "_r"]

    # --- Frame ---
    chin = place("head", V((0, 0, 1.575))).z
    only_foot = lambda i: all(bone.startswith("foot") for bone in body.weights[i])
    used = [f for f in body.faces if not ears & set(f) and max(body.verts[i].z for i in f) < chin + .03 and not all(only_foot(i) for i in f)]
    joints = [(part, limb(part)[end], reaches) for part, end, reaches in (("forearm", 0, .09), ("shin", 0, .11), ("hand", 0, .05), ("foot", 0, .06))]
    waist, neck = at_height(1.12), at_height(1.53)

    def drawn_in(i):
        """Where a point of the skin goes, towards each bone that holds it."""
        v, goal = body.verts[i], V()
        for bone, share in body.weights[i].items():
            part = bone.removesuffix("_r")
            if part in ("hand", "fingers", "tips", "thumb"):
                at = v - normals[i] * .0035
            elif part == "clavicle":
                at = v - normals[i] * .016 * small
            elif part in ("hips", "spine", "chest", "head"):
                middle = centre(v.z)
                thin = (.76 if small == 1 or part != "chest" else .60) - .30 * np.exp(-((v.z - waist) / .07) ** 2) - .20 * np.exp(-((v.z - neck) / .05) ** 2)
                at = middle + (v - middle) * thin
            else:
                part = {"shoulder": "upper_arm", "elbow": "forearm", "knee": "shin"}.get(part, part)
                start, end = limb(part)
                along = (end - start).normalized()
                middle = start + along * (v - start).dot(along)
                thin = (.50 if part == "shin" else THIN) - sum((THIN - JOINT) * np.exp(-((v - joint).length / reaches) ** 2) for _, joint, reaches in joints)
                at = middle + (v - middle) * max(thin, JOINT)
            goal += at * share
        return goal

    twin_of = {}
    count = len(body.verts)
    for i, v in enumerate(body.verts):
        if abs(v.x) >= 1e-5:
            twin_of[count] = i
            count += 1
    for i in sorted({i for f in used for i in f}):
        at = drawn_in(i)
        cloth.add(f"frame{i}", (0 if abs(body.verts[i].x) < 1e-5 else max(at.x, .001), at.y, at.z), body.weights[i])
    digits = {"hand": GREY, "fingers": NAVY, "tips": GREY, "thumb": NAVY}
    for f in used:
        names, outside = [f"frame{i}" for i in f], sum((normals[i] for i in f), V())
        holds = [max(body.weights[i], key=body.weights[i].get).removesuffix("_r") for i in f]
        stuff = digits.get(max(holds, key=holds.count), FRAME)
        cloth.face(names, stuff, sum((cloth.points[n] for n in names), V()) / len(f) - outside)

    # --- Head: a box with its corners cut off, and one big lens ---
    HEAD = {"head": 1}
    spot = lambda *at: place("head", V(at))
    #           height, half its width, where the corner starts, front, front at the side, back at the side, back
    sections = ((1.590, .060, .046, .098, .078, -.022, -.040), (1.606, .070, .054, .105, .084, -.036, -.056), (1.660, .080, .060, .110, .088, -.056, -.080),
                (1.735, .082, .060, .110, .084, -.060, -.088), (1.776, .079, .057, .099, .072, -.056, -.082), (1.795, .062, .046, .070, .046, -.038, -.058))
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
    lens("sensor0", .052, 1.733, .0085, .111, 6, LENS)
    lens("sensor1", .050, 1.646, .0085, .111, 6, LENS)
    size = .93 if small < 1 else 1
    tube("ear", HEAD, (spot(.066, -.010, 1.680), .025 * size), (spot(.0815, -.010, 1.680), .022 * size), turn=(0, 0, 1))
    tube("jaw", HEAD, (spot(.058, .070, 1.598), .007 * size), (spot(.050, .094, 1.598), .007 * size), (spot(.006, .100, 1.598), .007 * size), sides=6, turn=(0, 0, 1))

    # --- Trunk ---
    HIPS, SPINE, CHEST = {"hips": 1}, {"spine": 1}, {"chest": 1}
    trunk("breast", CHEST, ((0, 1.424, 1.250), (38, 1.424, 1.242), (54, 1.420, 1.246), (67, 1.402, 1.262)), GREY, under=UNDER if small == 1 else .013)
    trunk("flank", CHEST, ((63, 1.330, 1.240), (90, 1.305, 1.228), (121, 1.330, 1.240)), NAVY)
    trunk("gorget", CHEST, ((0, 1.462, 1.434), (35, 1.466, 1.436), (64, 1.470, 1.436)), NAVY, rows=2)
    trunk("back", CHEST, ((170, 1.446, 1.250), (150, 1.446, 1.242), (130, 1.436, 1.246), (117, 1.414, 1.262)), GREY)
    for i, (top, low) in enumerate(((1.236, 1.160), (1.150, 1.058))):
        trunk(f"belly{i}_", SPINE if i else {"spine": .5, "chest": .5}, ((0, top, low), (22, top, low + .012)), (NAVY, GREY)[i], rows=2)
    for i, top in enumerate((1.216, 1.160, 1.104)):  # Like a shutter.
        trunk(f"slat{i}_", ({"chest": .5, "spine": .5}, SPINE, SPINE)[i], ((56, top, top - .046), (90, top + .004, top - .046), (132, top, top - .046)), (GREY, NAVY, GREY)[i], rows=2)
    for i in range(11):
        z = 1.440 - i * .0385
        held = CHEST if z > 1.27 else {"chest": .6, "spine": .4} if z > 1.21 else SPINE if z > 1.08 else {"spine": .5, "hips": .5}
        trunk(f"vertebra{i}_", held, ((180, z, z - .030), (171, z - .004, z - .026)), STEEL, rows=2)
    trunk("front", HIPS, ((0, 1.046, .880), (22, 1.046, .890), (36, 1.036, .930)), GREY)
    trunk("hip", HIPS, ((54, 1.046, .925), (90, 1.050, .895), (126, 1.046, .905)), NAVY)
    trunk("seat", HIPS, ((180, 1.010, .885), (160, 1.016, .875), (134, 1.010, .890)), GREY)

    # --- Arms ---
    CLAVICLE, UPPER, FORE, HAND = {"clavicle": 1}, {"upper_arm": 1}, {"forearm": 1}, {"hand": 1}
    a, b = limb("clavicle")
    around("yoke", CLAVICLE, a, b, ((8, .42, .90), (48, .32, .90), (90, .30, .90), (132, .32, .90), (172, .42, .90)), GREY, most=.10, under=.0075)
    a, b = limb("upper_arm")
    around("pauldron", UPPER, a, b, ((-45, .10, .40), (0, -.10, .42), (45, -.16, .44), (90, -.18, .46), (135, -.16, .44), (180, -.10, .42), (225, .10, .40)), NAVY, most=.085)
    around("sleeve", UPPER, a, b, [(k * 45 - 22.5, .50, .84) for k in range(8)] + [(337.4, .50, .84)], GREY, rows=2, most=.075)
    a, b = limb("forearm")
    around("outer_guard", FORE, a, b, ((8, .16, .64), (50, .13, .64), (100, .11, .64), (150, .13, .64), (192, .16, .64)), GREY, most=.075)
    around("inner_guard", FORE, a, b, ((206, .20, .64), (255, .22, .64), (305, .22, .64), (354, .20, .64)), NAVY, most=.075)
    around("cuff", FORE, a, b, [(k * 60 - 30, .69, .95) for k in range(6)] + [(329.9, .69, .95)], NAVY, rows=2, most=.06)
    a, b = limb("hand")
    around("knuckles", HAND, a, b, ((40, .15, .85), (70, .08, .95), (100, .08, .95), (130, .15, .85)), NAVY, rows=2, most=.05)

    def hinge(name, held, joint, bone, share, most):
        """A round joint right through the limb."""
        _, _, out = round_bone(*limb(bone))
        there, back = (reach(joint, way, most) - .005 for way in (out, -out))
        wide = min(there, back) * share
        tube(name, held, (joint - out * back, wide * .8), (joint - out * back * .8, wide), (joint + out * there * .8, wide), (joint + out * there, wide * .8), sides=10)
        tube(name + "_cap", held, (joint, wide * .55), (joint + out * (there + .0015), wide * .55), sides=8, stuff=NAVY)

    hinge("elbow", {"elbow": 1}, limb("forearm")[0], "forearm", .72, .06)

    # --- Legs ---
    THIGH, SHIN, FOOT = {"thigh": 1}, {"shin": 1}, {"foot": 1}
    a, b = limb("thigh")
    around("thigh", THIGH, a, b, ((-62, .22, .84), (-25, .12, .87), (20, .04, .87), (65, .01, .87), (108, .01, .84)), GREY, most=.12)
    around("hamstring", THIGH, a, b, ((124, .03, .84), (160, .12, .86), (200, .17, .86), (238, .22, .84)), NAVY, most=.12)
    hinge("knee", {"knee": 1}, limb("shin")[0], "shin", .80, .08)
    around("kneecap", {"knee": 1}, a, b, ((-40, .95, 1.05), (0, .92, 1.08), (40, .95, 1.05)), GREY, most=.08)
    a, b = limb("shin")
    around("shin", SHIN, a, b, ((-88, .15, .86), (-40, .11, .90), (0, .11, .92), (40, .11, .90), (90, .15, .86)), GREY, most=.09)
    around("calf", SHIN, a, b, ((105, .15, .84), (150, .13, .86), (205, .13, .86), (256, .15, .84)), NAVY, most=.09)

    # --- Wires ---
    wire("neck0", RED, ("trunk", 52, 1.592, .012), ("trunk", 55, 1.53, .009), ("trunk", 50, 1.475, .010), ("trunk", 48, 1.43, .022))
    wire("neck1", BLUE, ("trunk", 88, 1.592, .012), ("trunk", 84, 1.53, .009), ("trunk", 76, 1.50, .012), ("trunk", 66, 1.465, .026))
    wire("neck2", YELLOW, ("trunk", 150, 1.592, .014), ("trunk", 148, 1.53, .010), ("trunk", 156, 1.475, .012), ("trunk", 158, 1.43, .024))
    wire("belly_a", RED, ("trunk", 34, 1.270, .024), ("trunk", 32, 1.215, .010), ("trunk", 40, 1.15, .010), ("trunk", 32, 1.085, .010), ("trunk", 40, 1.02, .018))
    wire("belly_b", YELLOW, ("trunk", 48, 1.270, .024), ("trunk", 48, 1.215, .010), ("trunk", 32, 1.15, .013), ("trunk", 45, 1.085, .010), ("trunk", 46, 1.02, .010), ("trunk", 44, .95, .012))
    wire("belly_c", BLUE, ("trunk", 42, 1.270, .026), ("trunk", 40, 1.20, .016), ("trunk", 50, 1.13, .010), ("trunk", 40, 1.06, .012), ("trunk", 52, .99, .014))
    wire("spine_a", GREEN, ("trunk", 163, 1.44, .014), ("trunk", 161, 1.34, .010), ("trunk", 161, 1.24, .010), ("trunk", 152, 1.15, .010), ("trunk", 160, 1.06, .010), ("trunk", 158, 1.00, .020))
    wire("spine_b", RED, ("trunk", 142, 1.26, .024), ("trunk", 146, 1.21, .010), ("trunk", 161, 1.14, .010), ("trunk", 146, 1.06, .010), ("trunk", 146, 1.00, .020))
    wire("arm_a", RED, ("upper_arm", 60, .36, .020), ("upper_arm", 40, .47, .009), ("upper_arm", 20, .60, .018), ("upper_arm", 20, .88, .010), ("forearm", 350, .06, .009), ("forearm", 358, .20, .016))
    wire("arm_b", YELLOW, ("upper_arm", 130, .36, .020), ("upper_arm", 150, .47, .009), ("upper_arm", 160, .60, .018), ("upper_arm", 165, .90, .010), ("forearm", 185, .07, .009), ("forearm", 199, .20, .009), ("forearm", 199, .62, .009), ("forearm", 190, .74, .016))
    wire("arm_c", BLUE, ("upper_arm", 340, .84, .018), ("upper_arm", 345, .95, .009), ("forearm", 325, .10, .009), ("forearm", 320, .28, .016))
    wire("thigh_a", BLUE, ("trunk", 46, 1.00, .012), ("trunk", 46, .94, .010), ("thigh", 10, .05, .012), ("thigh", 20, .16, .020))
    wire("thigh_b", GREEN, ("thigh", 116, .08, .010), ("thigh", 116, .45, .009), ("thigh", 116, .82, .009), ("thigh", 140, .95, .010), ("shin", 125, .06, .010), ("shin", 98, .18, .009), ("shin", 98, .55, .009), ("shin", 98, .86, .010))
    wire("knee_a", RED, ("thigh", 165, .80, .020), ("thigh", 168, .92, .009), ("shin", 160, .03, .009), ("shin", 165, .18, .016))
    wire("knee_b", YELLOW, ("thigh", 205, .80, .020), ("thigh", 205, .92, .009), ("shin", 200, .03, .009), ("shin", 205, .18, .016))
    wire("ankle_a", BLUE, ("shin", 60, .84, .016), ("shin", 70, .93, .008), ("foot", 20, .05, .012), ("foot", 0, .22, .012))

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
    for r in range(3):  # One straight slab, also across her chest.
        middle, side = cloth.points[f"breast{r}_0"], cloth.points[f"breast{r}_1"]
        gap = max(side.y - (0 if small == 1 else .008) - middle.y, 0)
        middle.y += gap
        cloth.points[f"breast{r}_0_in"].y += gap
    breast = lambda r, c, t: cloth.points[f"breast0_{c}"].lerp(cloth.points[f"breast1_{c}"], t) if r == 0 else cloth.points[f"breast1_{c}"].lerp(cloth.points[f"breast2_{c}"], t)
    for r, t in ((0, .55), (0, .90), (1, .25)):  # A grille.
        mark(breast(r, 0, t), breast(r, 0, t).lerp(breast(r, 1, t), .5), .006)
    for name in ("thigh1", "shin1", "back1"):
        across = [cloth.points[f"{name}_{c}"] for c in range(5) if f"{name}_{c}" in cloth.points]
        for p, q in zip(across, across[1:]):
            mark(p, q, .0045)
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
        for a, b, wide, kind in cloth.marks:
            code = np.where((far_from(p, a, b) < wide) & np.isin(stuff, (GREY, NAVY)), 13, code)
        glass = stuff == LENS
        off = np.linalg.norm(p[:, [0, 2]] - np.array([cloth.eye.x, cloth.eye.z]), axis=1)
        code = np.where(glass, 18 + np.where(off > .010, 1, 2), code)
        code = np.where(stuff >= RED, np.array([START.get(int(kind), 0) for kind in stuff]) + 1 + light, code)
        return cosmetics.dye(TONES, code.astype(int))

    return paint


def save(place, name):
    cloth = make(place)
    points, polygons, *rest = cloth.result(painter(cloth), exact=True)
    leg = [all(bone.startswith(("thigh", "knee", "shin", "foot")) for bone in weight) for weight in rest[2]]
    # The game hides these in clothes that hide the legs. They would stick out through trousers and shoes.
    lit = {i for f, stuff in zip(polygons, cloth.stuff) if stuff == LENS for i in f}
    cosmetics.build(name, points, polygons, *rest, lit=lit, apart=("Feet", lambda corners: all(leg[i] for i in corners)))


if __name__ == "__main__":
    save(fits_him, NAME)
    import build_character_female as female  # Only now: it reshapes the body.

    female.use_her_paint()
    save(for_her(female), NAME + "_her")
    folder = cosmetics.COSMETICS / (NAME + "_her")
    shutil.move(folder / f"{NAME}_her.glb", cosmetics.COSMETICS / NAME / f"{NAME}_her.glb")
    shutil.rmtree(folder)
