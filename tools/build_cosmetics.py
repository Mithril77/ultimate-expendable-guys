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
STUBBLE = "835f4b"  # Where the hair thins out into skin.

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
    """A thin shell over the skull, following the head's own edges, and thinner at the hairline."""
    thickness, at_edge = .0075, .0035
    on_head = lambda *p: body.HEAD_BASE + (Vector(p) - body.HEAD_BASE) * body.HEAD_SIZE
    ears = {i for name, i in body.points.items() if name.startswith("ear")}
    skull = [f for f in body.faces if all(body.weights[v] == body.HEAD for v in f) and not ears & set(f)]
    surface = BVHTree.FromPolygons(body.verts, skull)

    # The skull's own corners, then the hairline from the forehead round the ear to the nape.
    names = "cap0 cap1 cap2 line0 line1 line2 line3 line4 brow3 brow4 brow5 occiput0 occiput1".split()
    points = {name: body.verts[body.points[name]].copy() for name in names}
    hairline = {
        "front0": (0, .092, 1.7280), "front1": (.034, .080, 1.7265), "front2": (.0510, .0695, 1.7305),
        "temple0": (.060, .050, 1.7215), "temple1": (.066, .036, 1.6885),
        "burn0": (.068, .033, 1.6705), "burn1": (.068, .029, 1.6560), "burn2": (.068, .016, 1.6545), "burn3": (.072, .016, 1.6785),
        "over0": (.074, .014, 1.6880), "over1": (.0755, -.004, 1.687), "over2": (.066, -.028, 1.6865),
        "nape0": (.0548, -.0495, 1.6377), "nape1": (.0500, -.0563, 1.6310), "nape2": (0, -.0695, 1.6310)}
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
front0 front1 front2 line1 line0
front2 temple0 temple1 over0 brow3 line2 line1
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
    out = {name: Vector() for name in order}
    for i, f in enumerate(polygons):
        q = [points[order[v]] for v in f]
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector())
        if normal.dot(sum(q, Vector()) / len(q) - centre) < 0:
            polygons[i], normal = tuple(reversed(f)), -normal
        for v in f:
            out[order[v]] += normal.normalized()
    edge = "front0 front1 front2 temple0 temple1 burn0 burn1 burn2 burn3 over0 brow3 over2 nape0 nape1 nape2".split()
    outer = []
    for name in order:
        if points[name].x == 0:
            out[name].x = 0
        outer.append(points[name] + out[name].normalized() * (at_edge if name in edge and name != "brow3" else thickness))
    # A bent quad can fold either way. Fold it outwards, or the head shows through.
    shell = []
    for f in polygons:
        if len(f) == 4 and ((outer[f[0]] + outer[f[2]]) / 2 - centre).length < ((outer[f[1]] + outer[f[3]]) / 2 - centre).length:
            f = f[1:] + f[:1]
        shell += [(f[0], f[1], f[2]), (f[0], f[2], f[3])] if len(f) == 4 else [f]
    polygons = shell[:]
    # The hairline is a small step down into the skin.
    inner = [points[name] - out[name].normalized() * .001 for name in edge]
    for i in range(len(edge) - 1):
        a, b = order.index(edge[i]), order.index(edge[i + 1])
        strip = (a, b, len(order) + i + 1, len(order) + i)
        q = [(outer + inner)[v] for v in strip]
        normal = (q[1] - q[0]).cross(q[3] - q[0])
        ring = [f for f in shell if a in f and b in f][0]
        inside = sum((outer[v] for v in ring), Vector()) / len(ring)
        polygons.append(strip if normal.dot(q[0] - inside) > 0 else tuple(reversed(strip)))
    line = np.array([outer[order.index(name)] for name in edge])

    def paint(p, n, soft, _):
        at = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
        cell = np.floor(at * DENSITY + .5)
        grain = np.modf(np.abs(np.sin(cell @ [12.9898, 78.233, 37.719]) * 43758.5453))[0]
        distance = np.full(len(p), np.inf)
        for a, b in zip(line, line[1:]):
            t = np.clip((at - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            distance = np.minimum(distance, np.linalg.norm(at - a - t[:, None] * (b - a), axis=1) * DENSITY)
        tone = 1 + (soft[:, 2] > .5) - (soft[:, 2] < -.35) + (grain > .92)
        result = np.array([rgb(c) for c in HAIR])[np.clip(tone, 0, len(HAIR) - 1)]
        # The hairline fades through a checkerboard.
        faded = (distance < .8) | (distance < 2) & (cell.sum(1) % 2 == 0)
        result[faded] = rgb(STUBBLE)
        return result

    return outer + inner, polygons, paint


for name in sys.argv[1:] or ["buzz_cut"]:
    build(name, *globals()[name]())
