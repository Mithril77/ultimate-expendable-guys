"""Builds cosmetics that fit the base body: content/cosmetics/<id>/<id>.glb, with their textures.

Run after editing, or after changing the body: python tools/build_cosmetics.py [id ...]
Each one is a function at the bottom that returns the right half of a mesh, in the same axes and
place as the body in build_character.py, and a paint function like the one in paint_character.py.
"""
import sys
from pathlib import Path

import build_character as body
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from paint_character import DENSITY, unwrap

COSMETICS = Path(__file__).resolve().parent.parent / "content/cosmetics"
HAIR = ["2b1c15", "3b281d", "4c3527", "5d4332"]  # Dark to light.

rgb = lambda code: [int(code[i:i + 2], 16) for i in (0, 2, 4)]


def build(name, points, polygons, paint):
    corners, mirrored = [tuple(p) for p in points], []
    for i, (x, y, z) in enumerate(corners[:]):
        mirrored.append(i if abs(x) < 1e-5 else len(corners))
        if abs(x) >= 1e-5:
            corners.append((-x, y, z))
    polygons = polygons + [tuple(mirrored[i] for i in reversed(f)) for f in polygons]
    sheet, uvs = unwrap(corners, polygons, [False] * len(polygons), paint, 128)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(corners, [], polygons)
    layer = mesh.uv_layers.new()
    for polygon in mesh.polygons:
        for loop, uv in zip(polygon.loop_indices, uvs[polygon.index]):
            layer.data[loop].uv = uv
    image = bpy.data.images.new("texture", sheet.shape[1], sheet.shape[0])
    image.pixels.foreach_set((np.dstack([sheet, np.full(sheet.shape[:2], 255)]) / 255).astype(np.float32).ravel())
    image.pack()
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.use_backface_culling = True
    nodes = material.node_tree.nodes
    texture = nodes.new("ShaderNodeTexImage")
    texture.image, texture.interpolation = image, "Closest"
    material.node_tree.links.new(texture.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    mesh.materials.append(material)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, mesh))
    folder = COSMETICS / name
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(folder / f"{name}.glb"), export_format="GLB", export_yup=True)
    print(f"{name}: {sum(len(f) - 2 for f in polygons)} triangles")


# --- Cosmetics -----------------------------------------------------------------------


def buzz_cut():
    """A thin shell over the skull, equally thick all over, following the head's own edges."""
    thickness = .0075
    on_head = lambda *p: body.HEAD_BASE + (Vector(p) - body.HEAD_BASE) * body.HEAD_SIZE
    ears = {i for name, i in body.points.items() if name.startswith("ear")}
    skull = [f for f in body.faces if all(body.weights[v] == body.HEAD for v in f) and not ears & set(f)]
    surface = BVHTree.FromPolygons(body.verts, skull)

    # The skull's own corners, then the hairline from the forehead round the ear to the nape.
    names = "cap0 cap1 cap2 line0 line1 line2 line3 line4 brow3 brow4 brow5 occiput0 occiput1".split()
    points = {name: body.verts[body.points[name]].copy() for name in names}
    hairline = {
        "front0": (0, .092, 1.7285), "front1": (.0510, .0695, 1.7285), "temple0": (.061, .046, 1.7285), "temple1": (.066, .0369, 1.6885),
        "burn0": (.068, .0328, 1.6705), "burn1": (.068, .0295, 1.6560), "burn2": (.068, .0160, 1.6560), "burn3": (.072, .0150, 1.6785),
        "over0": (.074, .0140, 1.6880), "over1": (.0755, -.004, 1.687), "over2": (.066, -.028, 1.6865),
        "nape0": (.0557, -.0440, 1.6340), "nape1": (.0505, -.0576, 1.6340), "nape2": (0, -.0711, 1.6340)}
    for name, at in hairline.items():
        if name != "over1":  # That one is brow3.
            near = surface.find_nearest(on_head(*at))[0]
            points[name] = Vector((0, near.y, near.z)) if at[0] == 0 else near
    faces = """
cap0 cap1 cap2
line0 line1 cap1 cap0
line1 line2 cap1
line2 line3 cap1
line3 line4 cap2 cap1
front0 front1 line1 line0
front1 temple0 temple1 over0 brow3 line2 line1
temple1 burn0 burn3 over0
burn0 burn1 burn2 burn3
brow3 over2 brow4 line3 line2
brow4 brow5 line4 line3
over2 nape0 occiput0 brow4
nape0 nape1 occiput0
brow4 occiput0 occiput1 brow5
nape1 nape2 occiput1 occiput0
"""
    order = list(points)
    polygons = [tuple(order.index(n) for n in line.split()) for line in faces.split("\n") if line]
    centre = on_head(0, 0, 1.69)
    facing = {name: [] for name in order}
    for i, f in enumerate(polygons):
        q = [points[order[v]] for v in f]
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector())
        if normal.dot(sum(q, Vector()) / len(q) - centre) < 0:
            polygons[i], normal = tuple(reversed(f)), -normal
        for v in f:
            facing[order[v]].append(normal.normalized())
    edge = "front0 front1 temple0 temple1 burn0 burn1 burn2 burn3 over0 brow3 over2 nape0 nape1 nape2".split()
    # Each corner moves so that every polygon round it ends up the same distance from the skin.
    out = {}
    for name in order:
        around = [list(n) for n in facing[name]] + [[-n.x, n.y, n.z] for n in facing[name] if points[name].x == 0]
        out[name] = Vector(np.linalg.lstsq(np.array(around), np.full(len(around), thickness), rcond=.15)[0])
        if points[name].x == 0:
            out[name].x = 0
    outer = [points[name] + out[name] for name in order]
    # A bent quad can fold either way. Fold it outwards, or the head shows through.
    shell = []
    for f in polygons:
        if len(f) == 4 and ((outer[f[0]] + outer[f[2]]) / 2 - centre).length < ((outer[f[1]] + outer[f[3]]) / 2 - centre).length:
            f = f[1:] + f[:1]
        shell += [(f[0], f[1], f[2]), (f[0], f[2], f[3])] if len(f) == 4 else [f]
    polygons = shell[:]
    # The hairline is a small step down into the skin.
    inner = [points[name] - out[name].normalized() * .004 for name in edge]
    for i in range(len(edge) - 1):
        a, b = order.index(edge[i]), order.index(edge[i + 1])
        # Neighbouring polygons run along a shared edge in opposite directions. That makes the strip
        # face outwards too; facing in, it would be invisible and the skin would show.
        forwards = any((a, b) in zip(f, f[1:] + f[:1]) for f in shell)
        i, k = (i, i + 1) if forwards else (i + 1, i)
        a, b = (a, b) if forwards else (b, a)
        polygons.append((b, a, len(order) + i, len(order) + k))

    def paint(p, n, soft, _):
        at = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
        cell = np.floor(at * DENSITY + .5)
        grain = np.modf(np.abs(np.sin(cell @ [12.9898, 78.233, 37.719]) * 43758.5453))[0]
        tone = 1 + (n[:, 2] > .5) - (n[:, 2] < -.6) + (grain > .92)
        return np.array([rgb(c) for c in HAIR])[np.clip(tone, 0, len(HAIR) - 1)]

    return outer + inner, polygons, paint


for name in sys.argv[1:] or ["buzz_cut"]:
    build(name, *globals()[name]())
