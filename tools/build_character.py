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


def torso_ring(z, w, front, back, weight):
    """Front centre, round the right side, to back centre."""
    points = [(0, front), (w * .62, front * .9), (w, front * .35), (w, -back * .35), (w * .62, -back * .9), (0, -back)]
    return [add((px, py, z), weight) for px, py in points]


def outline(weight, *points):
    """The same six points placed one by one, as (x, y, z)."""
    return [add(point, weight) for point in points]


HIPS, SPINE, CHEST, HEAD = {"hips": 1}, {"spine": 1}, {"chest": 1}, {"head": 1}
# Traced from straightened front and side views of the reference sculpt.
torso = [
    outline(HIPS, (0, .090, .838), (.100, .119, .850), (.200, .050, .866), (.200, -.055, .862), (.112, -.112, .836), (0, -.092, .838)),
    outline(HIPS, (0, .130, .902), (.110, .124, .926), (.187, .050, .914), (.187, -.060, .905), (.112, -.128, .892), (0, -.106, .892)),
    outline({"hips": .85, "spine": .15}, (0, .134, .952), (.114, .127, .954), (.170, .050, .954), (.170, -.058, .952), (.106, -.120, .952), (0, -.104, .952)),
    outline({"hips": .45, "spine": .55}, (0, .136, 1.022), (.112, .130, 1.022), (.152, .050, 1.024), (.152, -.048, 1.024), (.092, -.084, 1.024), (0, -.076, 1.024)),
    outline(SPINE, (0, .134, 1.130), (.108, .130, 1.130), (.143, .050, 1.134), (.143, -.046, 1.134), (.090, -.082, 1.130), (0, -.074, 1.130)),
    outline({"spine": .4, "chest": .6}, (0, .146, 1.236), (.104, .144, 1.220), (.178, .058, 1.244), (.178, -.066, 1.240), (.108, -.112, 1.230), (0, -.102, 1.230)),
    # Pectorals: one flat raised plate, straight across its lower edge, with an
    # angled underside running down to the ribs.
    outline(CHEST, (0, .148, 1.290), (.115, .147, 1.276), (.190, .062, 1.302), (.190, -.084, 1.296), (.118, -.128, 1.300), (0, -.116, 1.300)),
    outline(CHEST, (0, .167, 1.335), (.125, .167, 1.335), (.190, .070, 1.394), (.190, -.090, 1.388), (.120, -.134, 1.360), (0, -.122, 1.360)),
    outline(CHEST, (0, .084, 1.466), (.136, .076, 1.476), (.176, .030, 1.502), (.176, -.064, 1.498), (.110, -.116, 1.462), (0, -.106, 1.462)),
    outline({"chest": .6, "head": .4}, (0, .060, 1.480), (.044, .056, 1.488), (.074, .020, 1.524), (.074, -.034, 1.524), (.046, -.070, 1.508), (0, -.074, 1.506)),
    torso_ring(1.552, .070, .062, .068, HEAD),
    torso_ring(1.556, .060, .108, .062, HEAD),
    torso_ring(1.606, .080, .114, .090, HEAD),
    torso_ring(1.700, .088, .108, .110, HEAD),
    torso_ring(1.765, .076, .088, .098, HEAD),
    torso_ring(1.800, .042, .046, .058, HEAD),
]
for i, (low, high) in enumerate(zip(torso, torso[1:])):
    for k in range(5):
        if k == 2 and i in (6, 7):
            continue  # The arm grows out of this hole.
        if i < 2:
            boxer_faces.add(len(faces))
        if i == 0 and k == 0:  # The V of the groin.
            faces.append((low[0], low[1], high[1]))
            boxer_faces.add(len(faces))
            faces.append((low[0], high[1], high[0]))
            continue
        faces.append((low[k], low[k + 1], high[k + 1], high[k]))
faces.append(tuple(torso[-1]))

# Arm, in an A-pose.
DROOP = math.radians(55)
SHOULDER = Vector((.232, -.022, 1.416))
ALONG = Vector((math.cos(DROOP), 0, -math.sin(DROOP)))
ACROSS = Vector((math.sin(DROOP), 0, math.cos(DROOP)))
HEX = [(.62, -.85), (1, 0), (.62, .85), (-.62, .85), (-1, 0), (-.62, -.85)]
ELBOW, WRIST, FINGERTIP = .262, .512, .717


def arm_ring(t, ry, ru, weight, upright=0.0, shape=HEX):
    """upright: 1 stands the ring up to match the side of the chest, 0 is square to the arm."""
    across = ACROSS.lerp(Vector((0, 0, 1)), upright).normalized()
    return [add(SHOULDER + ALONG * t + across * (u * ru) + Vector((0, y * ry, 0)), weight) for y, u in shape]


PALM = [(.92, -1), (1, 0), (.92, 1), (-.92, 1), (-1, 0), (-.92, -1)]
UPPER, FORE, HAND = {"upper_arm": 1}, {"forearm": 1}, {"hand": 1}
arm = [
    [torso[6][2], torso[7][2], torso[8][2], torso[8][3], torso[7][3], torso[6][3]],
    arm_ring(.020, .088, .088, {"upper_arm": .45, "chest": .55}, .85),
    arm_ring(.086, .088, .084, {"upper_arm": .85, "chest": .15}, .4),
    arm_ring(.142, .073, .064, UPPER),
    arm_ring(.206, .062, .056, {"upper_arm": .9, "forearm": .1}),
    arm_ring(.262, .050, .045, {"upper_arm": .5, "forearm": .5}),
    arm_ring(.300, .057, .053, {"upper_arm": .15, "forearm": .85}),
    arm_ring(.345, .061, .057, FORE),
    arm_ring(.430, .047, .043, FORE),
    arm_ring(.512, .033, .028, {"forearm": .5, "hand": .5}),
    arm_ring(.547, .045, .024, HAND, shape=PALM),
    arm_ring(.614, .0515, .0168, HAND, shape=PALM),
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
    digit(SHOULDER + ALONG * .608 + FRONT * y, ALONG, FRONT, [9 * curl, 24 * curl, 30 * curl],
          [.052 * length, .042 * length, .034 * length], .0124, .0165)
thumb = (ALONG * .84 + FRONT * .30 - ACROSS * .45).normalized()
digit(SHOULDER + ALONG * .538 + FRONT * .024 - ACROSS * .006, thumb, (FRONT - thumb * FRONT.dot(thumb)), [0, 10, 14],
      [.046, .040, .034], .0165, .0175)

# Leg.
HEPT = [(-.6, .8), (.25, 1), (.95, .45), (.95, -.45), (.25, -1), (-.6, -.8), (-1, 0)]
LEG_X, KNEE, ANKLE = .103, .495, .105


def leg_ring(z, rx, ry, weight, y=0.0, x=0.0, cap=0.0):
    """cap pushes the front out, for the kneecap."""
    return [add((LEG_X + px * rx + x, py * ry + y + (cap if i < 2 else 0), z), weight) for i, (px, py) in enumerate(HEPT)]


def foot_ring(z, w, toe, heel):
    points = [(-w * .75, toe * .93), (w * .35, toe), (w, toe * .62), (w * .85, -heel * .7), (w * .3, -heel), (-w * .6, -heel), (-w, toe * .3)]
    return [add((LEG_X + .008 + px, py, z), {"foot": 1}) for px, py in points]


THIGH, SHIN = {"thigh": 1}, {"shin": 1}
crotch = add((0, 0, .826), HIPS)
leg = [
    torso[0] + [crotch],
    leg_ring(.765, .100, .108, {"thigh": .8, "hips": .2}, .010),
    leg_ring(.690, .101, .106, THIGH, .010, .004),
    leg_ring(.548, .058, .071, {"thigh": .85, "shin": .15}, .010),
    leg_ring(.500, .055, .064, {"thigh": .5, "shin": .5}, .000, cap=.014),
    leg_ring(.446, .067, .073, {"thigh": .15, "shin": .85}, -.026),
    leg_ring(.370, .084, .088, SHIN, -.044, .003),
    leg_ring(.250, .057, .064, SHIN, -.044),
    leg_ring(.150, .042, .051, {"shin": .7, "foot": .3}, -.044),
    foot_ring(.104, .046, .022, .104),
    foot_ring(.038, .056, .212, .116),
    foot_ring(0, .060, .216, .112),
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
    BONES["thigh_" + side] = ("hips", (s * LEG_X, .008, .85), (s * LEG_X, .004, KNEE))
    BONES["shin_" + side] = ("thigh_" + side, (s * LEG_X, .004, KNEE), (s * LEG_X, -.044, ANKLE))
    BONES["foot_" + side] = ("shin_" + side, (s * LEG_X, -.044, ANKLE), (s * LEG_X, .13, .03))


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


def limb_pose(side, thigh, knee, foot, arm_swing, elbow, spread=8.0, legs_apart=4.0, elbow_out=0.0):
    """arm_swing: forward from hanging. spread: arm out from the body."""
    s = 1 if side == "r" else -1
    along = Vector((s * ALONG.x, 0, ALONG.z))
    return {
        "thigh_" + side: pitch(thigh) @ turn((0, 1, 0), -s * legs_apart),
        "shin_" + side: pitch(-knee),
        "foot_" + side: pitch(foot),
        "upper_arm_" + side: pitch(arm_swing) @ turn((0, 1, 0), s * (90 - math.degrees(DROOP) - spread)),
        "forearm_" + side: turn((0, 1, 0), -s * elbow_out) @ turn(along.cross(Vector((0, 1, 0))), elbow),
    }


def idle(t):
    breath = math.sin(t * math.tau)
    pose = {"spine": pitch(breath), "chest": pitch(1.2 * breath), "head": pitch(-1 - 1.6 * breath)}
    for side in "rl":
        pose |= limb_pose(side, 2, 3, 1, -7 + 2 * breath, 25 + 2 * breath, 18.5 + breath, 6, 12)
        toes_out = -10 if side == "r" else 10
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
        points += [(to_pose @ Vector((x, y, 0))).z for y in (-.112, .216)]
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
