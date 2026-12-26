"""Builds core/player/model/character.glb: the base low-poly body, its skeleton and animations.

Run after editing: pip install bpy && python tools/build_character.py
Blender axes: the character faces +Y with its right hand on +X, which Godot sees as facing -Z.
"""
import math
from pathlib import Path

import bpy
import bmesh  # Only exists once bpy is loaded.
from mathutils import Matrix, Quaternion, Vector

OUT = Path(__file__).resolve().parent.parent / "core/player/model/character.glb"
FPS = 60

# --- Mesh: built for the right half, then mirrored ---------------------------------
verts, weights, faces = [], [], []


def add(point, weight):
    verts.append(Vector(point))
    weights.append(weight)
    return len(verts) - 1


def bridge(a, b, closed=True):
    count = len(a) if closed else len(a) - 1
    for i in range(count):
        j = (i + 1) % len(a)
        faces.append((a[i], a[j], b[j], b[i]))


def torso_ring(z, w, front, back, weight, y=0.0):
    """Front centre, round the right side, to back centre."""
    points = [(0, front), (w * .62, front * .9), (w, front * .35), (w, -back * .35), (w * .62, -back * .9), (0, -back)]
    return [add((px, py + y, z), weight) for px, py in points]


HIPS, SPINE, CHEST, HEAD = {"hips": 1}, {"spine": 1}, {"chest": 1}, {"head": 1}
torso = [
    torso_ring(.80, .188, .110, .130, HIPS),
    torso_ring(.89, .190, .112, .130, HIPS),
    torso_ring(1.00, .165, .112, .102, {"hips": .4, "spine": .6}),
    torso_ring(1.12, .208, .142, .118, {"spine": .4, "chest": .6}),
    torso_ring(1.21, .235, .152, .130, CHEST),
    torso_ring(1.300, .205, .108, .118, CHEST),
    torso_ring(1.345, .088, .068, .078, {"chest": .6, "head": .4}),
    torso_ring(1.390, .080, .068, .070, HEAD),
    torso_ring(1.405, .118, .138, .085, HEAD),
    torso_ring(1.480, .150, .160, .142, HEAD),
    torso_ring(1.620, .158, .158, .170, HEAD),
    torso_ring(1.740, .132, .125, .142, HEAD),
    torso_ring(1.800, .075, .065, .080, HEAD),
]
for i, (low, high) in enumerate(zip(torso, torso[1:])):
    for k in range(5):
        if k == 2 and i in (3, 4):
            continue  # The arm grows out of this hole.
        faces.append((low[k], low[k + 1], high[k + 1], high[k]))
faces.append(tuple(torso[-1]))

# Arm, in an A-pose.
DROOP = math.radians(40)
SHOULDER = Vector((.220, 0, 1.225))
ALONG = Vector((math.cos(DROOP), 0, -math.sin(DROOP)))
ACROSS = Vector((math.sin(DROOP), 0, math.cos(DROOP)))
HEX = [(.62, -.85), (1, 0), (.62, .85), (-.62, .85), (-1, 0), (-.62, -.85)]
ARM_BULK, LEG_BULK = 1.25, 1.12
ELBOW, WRIST, FINGERTIP = .25, .45, .62


def arm_ring(t, ry, ru, weight):
    return [add(SHOULDER + ALONG * t + (ACROSS * (u * ru) + Vector((0, y * ry, 0))) * ARM_BULK, weight) for y, u in HEX]


UPPER, FORE, HAND = {"upper_arm": 1}, {"forearm": 1}, {"hand": 1}
arm = [
    [torso[3][2], torso[4][2], torso[5][2], torso[5][3], torso[4][3], torso[3][3]],
    arm_ring(.055, .072, .076, {"upper_arm": .75, "chest": .25}),
    arm_ring(.14, .060, .060, UPPER),
    arm_ring(.215, .049, .049, {"upper_arm": .85, "forearm": .15}),
    arm_ring(.25, .049, .047, {"upper_arm": .5, "forearm": .5}),
    arm_ring(.285, .052, .049, {"upper_arm": .15, "forearm": .85}),
    arm_ring(.35, .050, .048, FORE),
    arm_ring(.45, .035, .031, {"forearm": .5, "hand": .5}),
    arm_ring(.485, .050, .034, HAND),
    arm_ring(.555, .056, .033, HAND),
    arm_ring(.62, .040, .022, HAND),
]
THUMB_AT = 8
for i, (a, b) in enumerate(zip(arm, arm[1:])):
    for k in range(6):
        if not (i == THUMB_AT and k in (0, 1)):
            j = (k + 1) % 6
            faces.append((a[k], a[j], b[j], b[k]))
faces.append(tuple(arm[-1]))
a, b = arm[THUMB_AT], arm[THUMB_AT + 1]
hole = [a[0], a[1], a[2], b[2], b[1], b[0]]
middle = sum((verts[i] for i in hole), Vector()) / 6
thumb = [add(middle + (verts[i] - middle) * .55 + Vector((0, .032, 0)) + ALONG * .035, HAND) for i in hole]
bridge(hole, thumb)
faces.append(tuple(thumb))

# Leg.
HEPT = [(-.6, .8), (.25, 1), (.95, .45), (.95, -.45), (.25, -1), (-.6, -.8), (-1, 0)]
LEG_X, KNEE, ANKLE = .112, .43, .10


def leg_ring(z, rx, ry, weight, y=0.0):
    return [add((LEG_X + px * rx * LEG_BULK, py * ry * LEG_BULK + y, z), weight) for px, py in HEPT]


def foot_ring(z, w, toe, heel):
    points = [(-w * .75, toe * .93), (w * .35, toe), (w, toe * .62), (w * .85, -heel * .7), (w * .3, -heel), (-w * .6, -heel), (-w, toe * .3)]
    return [add((LEG_X + .008 + px, py, z), {"foot": 1}) for px, py in points]


THIGH, SHIN = {"thigh": 1}, {"shin": 1}
crotch = add((0, -.01, .755), HIPS)
leg = [
    torso[0] + [crotch],
    leg_ring(.70, .088, .112, {"thigh": .8, "hips": .2}),
    leg_ring(.58, .080, .096, THIGH),
    leg_ring(.475, .067, .076, {"thigh": .85, "shin": .15}),
    leg_ring(.43, .066, .076, {"thigh": .5, "shin": .5}, .004),
    leg_ring(.385, .063, .072, {"thigh": .15, "shin": .85}),
    leg_ring(.29, .064, .080, SHIN, -.012),
    leg_ring(.125, .044, .052, {"shin": .7, "foot": .3}, -.012),
    foot_ring(.070, .068, .150, .080),
    foot_ring(0, .078, .205, .090),
]
for a, b in zip(leg, leg[1:]):
    bridge(a, b)
faces.append(tuple(leg[-1]))

# --- Skeleton: name -> (parent, head, tail) ----------------------------------------
BONES = {
    "hips": (None, (0, 0, .82), (0, 0, .97)),
    "spine": ("hips", (0, 0, .97), (0, 0, 1.12)),
    "chest": ("spine", (0, 0, 1.12), (0, 0, 1.33)),
    "head": ("chest", (0, 0, 1.33), (0, 0, 1.80)),
}
for side, s in (("r", 1), ("l", -1)):
    flip = Matrix.Diagonal((s, 1, 1))
    joints = [flip @ (SHOULDER + ALONG * t) for t in (0, ELBOW, WRIST, FINGERTIP)]
    BONES["upper_arm_" + side] = ("chest", joints[0], joints[1])
    BONES["forearm_" + side] = ("upper_arm_" + side, joints[1], joints[2])
    BONES["hand_" + side] = ("forearm_" + side, joints[2], joints[3])
    BONES["thigh_" + side] = ("hips", (s * LEG_X, 0, .78), (s * LEG_X, .004, KNEE))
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
    material = bpy.data.materials.new("Body")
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


def limb_pose(side, thigh, knee, foot, arm_swing, elbow, spread=8.0, legs_apart=2.0):
    """arm_swing: forward from hanging. spread: arm out from the body."""
    s = 1 if side == "r" else -1
    along = Vector((s * ALONG.x, 0, ALONG.z))
    return {
        "thigh_" + side: pitch(thigh) @ turn((0, 1, 0), -s * legs_apart),
        "shin_" + side: pitch(-knee),
        "foot_" + side: pitch(foot),
        "upper_arm_" + side: pitch(arm_swing) @ turn((0, 1, 0), s * (50 - spread)),
        "forearm_" + side: turn(along.cross(Vector((0, 1, 0))), elbow),
    }


def idle(t):
    breath = math.sin(t * math.tau)
    pose = {"spine": pitch(-3 + breath), "chest": pitch(1.2 * breath), "head": pitch(2 - 1.6 * breath)}
    for side in "rl":
        pose |= limb_pose(side, 7, 12, 5, -2 + 2 * breath, 16 + 2 * breath, 11 + breath, 4)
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
        pose |= limb_pose(side, 20 + 44 * swing, 14 + 88 * recover, 8 * swing - 22 * max(0.0, -swing), -5 - 48 * swing, 82, 12)
    return pose, .16 * max(0.0, math.sin(2 * phase - math.pi / 2))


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


CLIPS = {"idle": (idle, 144), "run": (run, 32), "jump": (jump, 60), "fall": (fall, 36), "ghost": (ghost, 120)}


def lowest_foot(rig):
    points = []
    for side in "rl":
        bone = rig.pose.bones["foot_" + side]
        to_pose = bone.matrix @ bone.bone.matrix_local.inverted()
        x = LEG_X if side == "r" else -LEG_X
        points += [(to_pose @ Vector((x, y, 0))).z for y in (-.09, .20)]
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
            hips.location = (0, 0, 0)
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
