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

# --- Mesh: built for the right half, then mirrored ---------------------------------
verts, weights, faces = [], [], []
SKIN, BOXERS = (.84, .62, .50), (.36, .21, .12)  # sRGB
boxer_faces = set()


def add(point, weight):
    verts.append(Vector(point))
    weights.append(weight)
    return len(verts) - 1


def bridge(a, b, closed=True):
    count = len(a) if closed else len(a) - 1
    for i in range(count):
        j = (i + 1) % len(a)
        faces.append((a[i], a[j], b[j], b[i]))


def torso_ring(z, w, front, back, weight, fq=None, sf=None, sb=None, bq=None, qx=.62, dz=(0, 0, 0, 0, 0, 0)):
    """Front centre, round the right side, to back centre.

    fq, sf, sb and bq are the depths of the points in between: front quarter, side front,
    side back, back quarter. dz raises or lowers each of the six points.
    """
    fq, sf = fq or front * .9, sf or front * .35
    sb, bq = sb or back * .35, bq or back * .9
    points = [(0, front), (w * qx, fq), (w, sf), (w, -sb), (w * qx, -bq), (0, -back)]
    return [add((px, py, z + lift), weight) for (px, py), lift in zip(points, dz)]


HIPS, SPINE, CHEST, HEAD = {"hips": 1}, {"spine": 1}, {"chest": 1}, {"head": 1}
torso = [
    # Low at the crotch and under the buttocks, high at the hip crease.
    torso_ring(.862, .179, .084, .112, HIPS, fq=.092, bq=.134, dz=(-.012, .012, .040, .022, -.020, -.012)),
    torso_ring(.915, .175, .098, .118, HIPS, fq=.096, bq=.138, dz=(0, 0, .012, .008, 0, 0)),
    torso_ring(.965, .162, .100, .104, {"hips": .85, "spine": .15}, fq=.094, bq=.118),
    torso_ring(1.012, .147, .102, .088, {"hips": .6, "spine": .4}, bq=.094),
    torso_ring(1.065, .137, .104, .080, {"hips": .3, "spine": .7}, bq=.088),
    torso_ring(1.150, .146, .112, .088, SPINE, fq=.108, bq=.100),
    # Pectorals: one flat raised plate, straight across its lower edge, with an
    # angled underside running down to the ribs.
    torso_ring(1.258, .166, .120, .106, {"spine": .4, "chest": .6}, fq=.118, sf=.066, sb=.062, bq=.122, qx=.66, dz=(.016, .004, 0, 0, 0, 0)),
    torso_ring(1.322, .176, .145, .114, CHEST, fq=.145, sf=.084, sb=.074, bq=.132, qx=.68, dz=(0, 0, -.012, -.012, 0, 0)),
    torso_ring(1.392, .182, .114, .116, CHEST, fq=.114, sf=.080, sb=.078, bq=.134, qx=.66),
    torso_ring(1.470, .168, .081, .100, CHEST, fq=.081, sf=.046, sb=.056, bq=.110, qx=.64),
    torso_ring(1.500, .100, .060, .088, CHEST),
    torso_ring(1.518, .068, .062, .076, {"chest": .6, "head": .4}),
    torso_ring(1.552, .063, .066, .066, HEAD),
    torso_ring(1.556, .056, .108, .062, HEAD),
    torso_ring(1.606, .080, .114, .090, HEAD),
    torso_ring(1.700, .088, .108, .110, HEAD),
    torso_ring(1.765, .076, .088, .098, HEAD),
    torso_ring(1.800, .042, .046, .058, HEAD),
]
for i, (low, high) in enumerate(zip(torso, torso[1:])):
    for k in range(5):
        if k == 2 and i in (7, 8):
            continue  # The arm grows out of this hole.
        if i < 2:
            boxer_faces.add(len(faces))
        faces.append((low[k], low[k + 1], high[k + 1], high[k]))
faces.append(tuple(torso[-1]))

# Arm, in an A-pose.
DROOP = math.radians(55)
SHOULDER = Vector((.190, 0, 1.400))
ALONG = Vector((math.cos(DROOP), 0, -math.sin(DROOP)))
ACROSS = Vector((math.sin(DROOP), 0, math.cos(DROOP)))
HEX = [(.62, -.85), (1, 0), (.62, .85), (-.62, .85), (-1, 0), (-.62, -.85)]
ELBOW, WRIST, FINGERTIP = .285, .53, .735


def arm_ring(t, ry, ru, weight, upright=0.0, shape=HEX):
    """upright: 1 stands the ring up to match the side of the chest, 0 is square to the arm."""
    across = ACROSS.lerp(Vector((0, 0, 1)), upright).normalized()
    return [add(SHOULDER + ALONG * t + across * (u * ru) + Vector((0, y * ry, 0)), weight) for y, u in shape]


PALM = [(.92, -1), (1, 0), (.92, 1), (-.92, 1), (-1, 0), (-.92, -1)]
UPPER, FORE, HAND = {"upper_arm": 1}, {"forearm": 1}, {"hand": 1}
arm = [
    [torso[7][2], torso[8][2], torso[9][2], torso[9][3], torso[8][3], torso[7][3]],
    arm_ring(.030, .086, .088, {"upper_arm": .45, "chest": .55}, .85),
    arm_ring(.088, .088, .089, {"upper_arm": .85, "chest": .15}, .5),
    arm_ring(.165, .064, .062, UPPER),
    arm_ring(.235, .054, .050, {"upper_arm": .85, "forearm": .15}),
    arm_ring(.285, .046, .043, {"upper_arm": .5, "forearm": .5}),
    arm_ring(.322, .054, .051, {"upper_arm": .15, "forearm": .85}),
    arm_ring(.380, .060, .056, FORE),
    arm_ring(.470, .043, .038, FORE),
    arm_ring(.530, .031, .027, {"forearm": .5, "hand": .5}),
    arm_ring(.565, .044, .023, HAND, shape=PALM),
    arm_ring(.632, .0505, .0165, HAND, shape=PALM),
]
for a, b in zip(arm, arm[1:]):
    bridge(a, b)
faces.append(tuple(arm[-1]))


def digit(start, forward, spread, bends, lengths, width, depth):
    """A chain of blocks starting inside the palm. forward points along it, and it bends towards the body."""
    side = spread.normalized()
    rings, at, angle = [], start, 0.0
    for i, bend in enumerate((*bends, bends[-1])):
        along = Quaternion(side, math.radians(angle + bend / 2)) @ forward
        out = side.cross(along).normalized()
        size = 1 - .09 * i
        rings.append([add(at + side * (a * width * size) + out * (b * depth * size), HAND)
                      for a, b in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
        if i < len(lengths):
            angle += bend
            at = at + Quaternion(side, math.radians(angle)) @ forward * lengths[i]
    for a, b in zip(rings, rings[1:]):
        bridge(a, b)
    faces.append(tuple(rings[0]))
    faces.append(tuple(rings[-1]))


FRONT = Vector((0, 1, 0))
for y, length, curl in ((.0375, .95, 1), (.0125, 1.05, 1.1), (-.0125, 1, 1.25), (-.0375, .82, 1.45)):
    digit(SHOULDER + ALONG * .626 + FRONT * y, ALONG, FRONT, [10 * curl, 18 * curl, 22 * curl],
          [.045 * length, .036 * length, .028 * length], .0124, .0165)
thumb = (ALONG * .80 + FRONT * .58 - ACROSS * .22).normalized()
digit(SHOULDER + ALONG * .556 + FRONT * .024, thumb, (FRONT - thumb * FRONT.dot(thumb)), [0, 10, 14],
      [.040, .034, .028], .0160, .0175)

# Leg.
HEPT = [(-.6, .8), (.25, 1), (.95, .45), (.95, -.45), (.25, -1), (-.6, -.8), (-1, 0)]
LEG_X, KNEE, ANKLE = .098, .485, .105


def leg_ring(z, rx, ry, weight, y=0.0, x=0.0, cap=0.0):
    """cap pushes the front out, for the kneecap."""
    return [add((LEG_X + px * rx + x, py * ry + y + (cap if i < 2 else 0), z), weight) for i, (px, py) in enumerate(HEPT)]


def foot_ring(z, w, toe, heel):
    points = [(-w * .75, toe * .93), (w * .35, toe), (w, toe * .62), (w * .85, -heel * .7), (w * .3, -heel), (-w * .6, -heel), (-w, toe * .3)]
    return [add((LEG_X + .008 + px, py, z), {"foot": 1}) for px, py in points]


THIGH, SHIN = {"thigh": 1}, {"shin": 1}
crotch = add((0, -.01, .828), HIPS)
leg = [
    torso[0] + [crotch],
    leg_ring(.770, .092, .114, {"thigh": .8, "hips": .2}),
    leg_ring(.690, .096, .112, THIGH),
    leg_ring(.585, .077, .089, THIGH),
    leg_ring(.532, .056, .066, {"thigh": .85, "shin": .15}),
    leg_ring(.488, .053, .060, {"thigh": .5, "shin": .5}, .002, cap=.016),
    leg_ring(.445, .055, .062, {"thigh": .15, "shin": .85}, -.004, .003),
    leg_ring(.380, .073, .082, SHIN, -.022, .009),
    leg_ring(.240, .050, .060, SHIN, -.015, .003),
    leg_ring(.150, .036, .045, {"shin": .7, "foot": .3}, -.011),
    foot_ring(.108, .042, .075, .064),
    foot_ring(.034, .054, .205, .080),
    foot_ring(0, .057, .215, .084),
]
for i, (a, b) in enumerate(zip(leg, leg[1:])):
    if i < 1:
        boxer_faces.update(range(len(faces), len(faces) + len(a)))
    bridge(a, b)
faces.append(tuple(leg[-1]))

# --- Skeleton: name -> (parent, head, tail) ----------------------------------------
BONES = {
    "hips": (None, (0, 0, .89), (0, 0, 1.03)),
    "spine": ("hips", (0, 0, 1.03), (0, 0, 1.21)),
    "chest": ("spine", (0, 0, 1.21), (0, 0, 1.50)),
    "head": ("chest", (0, 0, 1.50), (0, 0, 1.80)),
}
for side, s in (("r", 1), ("l", -1)):
    flip = Matrix.Diagonal((s, 1, 1))
    joints = [flip @ (SHOULDER + ALONG * t) for t in (0, ELBOW, WRIST, FINGERTIP)]
    BONES["upper_arm_" + side] = ("chest", joints[0], joints[1])
    BONES["forearm_" + side] = ("upper_arm_" + side, joints[1], joints[2])
    BONES["hand_" + side] = ("forearm_" + side, joints[2], joints[3])
    BONES["thigh_" + side] = ("hips", (s * LEG_X, 0, .85), (s * LEG_X, .004, KNEE))
    BONES["shin_" + side] = ("thigh_" + side, (s * LEG_X, .004, KNEE), (s * LEG_X, -.01, ANKLE))
    BONES["foot_" + side] = ("shin_" + side, (s * LEG_X, -.01, ANKLE), (s * LEG_X, .17, .03))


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
    points, mirrored = list(verts), []
    limbs = {"upper_arm", "forearm", "hand", "thigh", "shin", "foot"}
    named = lambda w, side: {(n + side if n in limbs else n): v for n, v in w.items()}
    groups = [named(w, "_r") for w in weights]
    for i, p in enumerate(verts):
        if abs(p.x) < 1e-6:
            mirrored.append(i)
        else:
            mirrored.append(len(points))
            points.append(Vector((-p.x, p.y, p.z)))
            groups.append(named(weights[i], "_l"))
    polygons = faces + [tuple(mirrored[i] for i in reversed(f)) for f in faces]

    mesh = bpy.data.meshes.new("Body")
    mesh.from_pydata(points, [], polygons)
    assert not mesh.validate(), "bad geometry"
    for polygon in mesh.polygons:
        polygon.material_index = 1 if polygon.index % len(faces) in boxer_faces else 0
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="SHORT_EDGE")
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
    print("triangles:", len(mesh.polygons))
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
    """arm_swing: forward from hanging. spread: arm out from the body."""
    s = 1 if side == "r" else -1
    along = Vector((s * ALONG.x, 0, ALONG.z))
    return {
        "thigh_" + side: pitch(thigh) @ turn((0, 1, 0), -s * legs_apart),
        "shin_" + side: pitch(-knee),
        "foot_" + side: pitch(foot),
        "upper_arm_" + side: pitch(arm_swing) @ turn((0, 1, 0), s * (90 - math.degrees(DROOP) - spread)),
        "forearm_" + side: turn(along.cross(Vector((0, 1, 0))), elbow),
    }


def idle(t):
    breath = math.sin(t * math.tau)
    pose = {"spine": pitch(-3 + breath), "chest": pitch(1.2 * breath), "head": pitch(2 - 1.6 * breath)}
    for side in "rl":
        pose |= limb_pose(side, 7, 12, 5, -2 + 2 * breath, 22 + 2 * breath, 16 + breath, 7)
        toes_out = -14 if side == "r" else 14
        pose["thigh_" + side] = yaw(toes_out) @ pose["thigh_" + side]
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
        x = LEG_X if side == "r" else -LEG_X
        points += [(to_pose @ Vector((x, y, 0))).z for y in (-.088, .215)]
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
