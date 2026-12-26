"""Builds cosmetics that fit the base body: content/cosmetics/<id>/<id>.glb, with their textures.

Run after editing, or after changing the body: python tools/build_cosmetics.py [id ...]
Each one is a function at the bottom that returns the right half of a mesh, in the same axes and
place as the body in build_character.py, and a paint function like the one in paint_character.py.
Clothes also return which polygons are the second material, and each point's bone weights.
"""
import math
import sys
from pathlib import Path

import build_character as body
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from paint_character import DENSITY, unwrap

COSMETICS = Path(__file__).resolve().parent.parent / "content/cosmetics"
# Dark to light.
HAIR = ["2b1c15", "3b281d", "4c3527", "5d4332"]
LINEN = ["5f523f", "7d6e55", "988869", "a59475", "ad9c7c", "bbab8b"]
LEATHER = ["1d120d", "301d14", "472b1c", "613c26", "7c5033"]

rgb = lambda code: [int(code[i:i + 2], 16) for i in (0, 2, 4)]


def build(name, points, polygons, paint, second=None, weights=None):
    corners, mirrored = [tuple(p) for p in points], []
    for i, (x, y, z) in enumerate(corners[:]):
        mirrored.append(i if abs(x) < 1e-5 else len(corners))
        if abs(x) >= 1e-5:
            corners.append((-x, y, z))
    polygons = polygons + [tuple(mirrored[i] for i in reversed(f)) for f in polygons]
    second = second or [False] * (len(polygons) // 2)
    second = (second * 2)[:len(polygons)]
    sheet, uvs = unwrap(corners, polygons, second, paint, 256 if weights else 128)

    if weights:  # Bends with the body, so it comes with the body's skeleton.
        rig, naked = body.build()
        for part in [o for o in bpy.data.objects if o.type == "MESH"]:
            bpy.data.objects.remove(part)
    else:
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
    model = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(model)
    if weights:
        model.parent = rig
        groups = [body.on_side(w, "_r") for w in weights] + [None] * (len(corners) - len(points))
        for i, w in enumerate(weights):
            if mirrored[i] != i:
                groups[mirrored[i]] = body.on_side(w, "_l")
        for i, group in enumerate(groups):
            for bone, value in group.items():
                (model.vertex_groups.get(bone) or model.vertex_groups.new(name=bone)).add([i], value, "REPLACE")
        model.modifiers.new("Skeleton", "ARMATURE").object = rig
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


def linen_pants():
    """Loose linen pants, bunched up round the ankles over a pair of leather boots."""
    points, weights, polygons, leather = {}, {}, [], []

    def add(name, at, weight):
        assert name not in points, f"two points called {name}"
        points[name], weights[name] = Vector(at), weight

    def face(names, boot=False):
        polygons.append(names.split())
        leather.append(boot)

    # The seat is the boxers' own polygons, let out.
    seat = [f for i, f in enumerate(body.faces) if i in body.boxer_faces]
    called = {i: name for name, i in body.points.items()}
    around = {}
    for f in seat:
        q = [body.verts[v] for v in f]
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
        for v in f:
            around.setdefault(v, []).append(normal)
    flip = 1 if sum((n for n in around[body.points["side1"]]), Vector()).x > 0 else -1
    for v, normals in around.items():
        name, at = called[v], body.verts[v].copy()
        out = flip * sum(normals, Vector()).normalized()
        if name.startswith("hem"):
            continue
        at += out * (.012 if at.z > .95 else .020)
        if body.verts[v].x == 0:
            at.x = 0
        elif at.x < .006:
            at.x = .006
        add(name, at, body.weights[v])
    for f in seat:
        names = [called[v] for v in f]
        polygons.append(names if flip > 0 else names[::-1])
        leather.append(False)
    # The waistband: straight up from there, then in to the skin.
    top = "band0 band1 side0 side1 side2 side3 side4".split()
    for i, name in enumerate(top):
        x, y, _ = points[name]
        add(f"waist{i}", (x * .985, y * .985 - .001, .992), {"hips": .72, "spine": .28})
        add(f"rim{i}", (x * .86, y * .84, .990), {"hips": .72, "spine": .28})
    for i in range(6):
        face(f"{top[i]} {top[i + 1]} waist{i + 1} waist{i}")
        face(f"waist{i} waist{i + 1} rim{i + 1} rim{i}")

    # The legs hang in rings, lettered like the body's: a inner front, b outer front, c outside,
    # d outer back, e inner back, f inside, g between inside and front.
    turns = dict(zip("abcdefg", (112, 62, 5, -52, -118, 180, 146)))

    def ring(name, z, centre, wide, deep, weight, sag=0.0, towards=0, uneven=()):
        """sag lowers the side at the angle `towards`. uneven moves single corners out."""
        for letter, angle in turns.items():
            c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            more = 1 + dict(uneven).get(letter, 0)
            x = max(centre[0] + c * wide * more, .006)
            add(name + letter, (x, centre[1] + s * deep * more, z - sag * math.cos(math.radians(angle - towards))), weight(letter) if callable(weight) else weight)

    ring("hem", .765, (.116, .000), .112, .124, body.THIGH)
    ring("thigh", .640, (.128, -.002), .098, .112, body.THIGH)
    ring("over", .556, (.139, .002), .086, .100, body.THIGH)
    ring("knee", .508, (.144, .006), .083, .096, lambda k: body.KNEECAP if k in "ab" else body.KNEE_CREASE if k in "de" else body.KNEE_CORNER)
    ring("under", .458, (.147, -.006), .084, .096, body.SHIN)
    ring("calf", .345, (.155, -.036), .090, .100, body.SHIN)
    # The bunch: three folds of cloth sagging onto each other, each hanging lowest on another side.
    folds = [(.262, .086, .098, .006, 90, ()), (.216, .102, .114, .020, 60, (("d", -.06), ("a", .05))), (.200, .087, .097, .018, 60, ()),
             (.172, .103, .114, .018, 230, (("b", -.05), ("e", .05))), (.158, .088, .098, .014, 230, ()),
             (.130, .101, .114, .010, 20, (("g", .05), ("d", .04))), (.112, .090, .100, .006, 90, ())]
    for i, (z, wide, deep, sag, towards, uneven) in enumerate(folds):
        ring(f"fold{i}", z, (.166, -.050 + .002 * i), wide, deep, body.SHIN, sag, towards, uneven)
    ring("cuff", .124, (.168, -.046), .052, .058, body.SHIN)
    rows = ["hem", "thigh", "over", "knee", "under", "calf"] + [f"fold{i}" for i in range(len(folds))] + ["cuff"]
    for high, low in zip(rows, rows[1:]):
        for a, b in zip("abcdefg", "bcdefga"):
            face(f"{high}{a} {high}{b} {low}{b} {low}{a}")

    # The boots: a sole, and an upper that rises from the toe to the ankle. Both go round from the
    # inside of the toe, by the outside and the heel, back along the inside.
    sole = ((.146, .206), (.186, .220), (.232, .208), (.264, .160), (.252, .060), (.243, -.040), (.222, -.118), (.178, -.134), (.134, -.118), (.112, -.040), (.120, .070), (.128, .160))
    middle = Vector((.182, .040))
    upper = (.052, .050, .052, .054, .070, .075, .078, .080, .078, .075, .070, .054)
    for i, at in enumerate(sole):
        inwards = (middle - Vector(at)).normalized()
        for name, z, inset in (("ground", 0, .003), ("welt", .024, 0), ("vamp", .025, .008), ("top", upper[i], .012)):
            if name == "ground" and i in (4, 5, 9, 10):
                z = .008  # The arch, in front of the heel.
            x, y = Vector(at) + inwards * inset
            add(f"{name}{i}", (x, y, z), body.FOOT)
    shaft = {4: (.216, .030), 5: (.224, -.040), 6: (.208, -.092), 7: (.176, -.108), 8: (.146, -.092), 9: (.124, -.040), 10: (.142, .030)}
    for i, (x, y) in shaft.items():
        add(f"ankle{i}", (x, y, .100 if i in (4, 10) else .110), body.FOOT)
        add(f"shaft{i}", (x + (.172 - x) * .12, min(y, .012), .170), body.FOOT)
    add("tongue0", (.150, .082, .076), body.FOOT)
    add("tongue1", (.208, .080, .076), body.FOOT)
    for i in range(12):
        k = (i + 1) % 12
        face(f"ground{i} ground{k} welt{k} welt{i}", True)
        face(f"welt{i} welt{k} vamp{k} vamp{i}", True)
        face(f"vamp{i} vamp{k} top{k} top{i}", True)
    face(" ".join(f"ground{i}" for i in range(12)), True)
    for line in """
top0 top1 top2 top3 tongue1 tongue0 top11
top3 top4 tongue1
top11 tongue0 top10
tongue0 tongue1 ankle4 ankle10
top4 ankle4 tongue1
top10 tongue0 ankle10
ankle4 shaft4 shaft10 ankle10
shaft4 shaft5 shaft6 shaft7 shaft8 shaft9 shaft10
""".strip().splitlines():
        face(line, True)
    for i, k in zip(range(4, 10), range(5, 11)):
        face(f"top{i} top{k} ankle{k} ankle{i}", True)
        face(f"ankle{i} ankle{k} shaft{k} shaft{i}", True)

    # Turn every polygon outwards: away from the leg, or the foot, inside it.
    order = list(points)
    result = []
    for names, boot in zip(polygons, leather):
        q = [points[n] for n in names]
        at = sum(q, Vector()) / len(q)
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector())
        if boot:
            inside = Vector((.180, min(max(at.y, -.05), .14), .04 if at.z < .09 else at.z - .01))
            if names[0].startswith("welt"):
                inside = at - Vector((0, 0, 1))
        elif names[0] in top or names[0].startswith("waist"):
            inside = Vector((0, 0, .96))
        else:
            inside = None  # The seat already does, and the leg's rings run round it the right way.
        if inside is not None and normal.dot(at - inside) < 0:
            names = names[::-1]
        result.append(tuple(order.index(n) for n in names))

    def paint(p, n, soft, boot):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        across = np.where(p[:, 0] < 0, -1, 1) * n[:, 0]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        front, back, outside = n[:, 1] > .45, n[:, 1] < -.45, across > .6
        line = lambda a, b, u, v, width: np.abs((u - a[0]) * (b[1] - a[1]) - (v - a[1]) * (b[0] - a[0])) / math.dist(a, b) < width / 2
        within = lambda v, low, high: (v > low) & (v < high)

        # Linen: loose folds hanging from the crotch and the knee, and deep ones in the bunch.
        light = (n[:, 2] > .2) & (z < .24) & (np.mod(column - deep, 9) > 2)  # Gathers running down the folds.
        dark = (n[:, 2] < -.25) & (z < .27)
        crease = lambda a, b, where: where & line(a, b, side, z, .012) & within(side, min(a[0], b[0]), max(a[0], b[0]))
        for a, b in (((.030, .850), (.115, .800)), ((.040, .800), (.105, .735)), ((.150, .640), (.200, .610)), ((.085, .492), (.150, .470)), ((.120, .440), (.185, .412)), ((.105, .330), (.175, .300))):
            dark |= crease(a, b, front)
        for a, b in (((.030, .815), (.120, .770)), ((.080, .520), (.190, .502)), ((.090, .478), (.170, .452)), ((.115, .330), (.200, .300))):
            dark |= crease(a, b, back)
        dark |= outside & (deep == 0) & within(z, .30, .955)  # The side seam.
        dark |= (column == 0) & within(z, .84, .955)
        # Short thick threads, barely darker than the cloth.
        thread = np.modf(np.abs(np.sin(np.floor((column + deep) / 4) * 12.9898 + row * 78.233) * 43758.5453))[0] > .84
        thread &= np.mod(row, 3) == 0
        tone = 4 - thread
        tone = np.where(light, 5, np.where(dark, 2, tone))
        # The waistband, gathered, with a drawstring.
        band = (z > .958) & (z < .991)
        tone = np.where(band, 4 - 2 * (np.mod(column + deep, 4) == 0), tone)
        tone = np.where((row == 123) & (np.abs(n[:, 2]) < .8), 1, tone)
        string = front & ((column == 2) & within(z, .905, .975) | (column == 1) & within(z, .965, .980) | (column == 3) & within(z, .900, .915))
        tone = np.where(string, 5, tone)
        tone = np.where((z > .9905) | (n[:, 2] > .9) & (z > .985), 1, tone)

        # Leather: a dark sole and heel, a pale welt stitch, a toe cap, laces.
        shine = (n[:, 2] > .45) & within(forward, .12, .20)
        hide = 2 + shine * 1 + ((soft[:, 2] > .5) & (z > .03)) * 1 - (soft[:, 2] < -.4)
        cap = np.floor((forward - .135) * DENSITY + .5) == 0
        hide = np.where(cap & (z > .026), 1, hide)
        hide = np.where((np.floor((forward + .062) * DENSITY + .5) == 0) & within(z, .026, .085), 1, hide)
        laces = within(side, .152, .206) & within(forward, .030, .100) & (n[:, 2] > .3)
        hide = np.where(laces, 1, hide)
        hide = np.where(laces & (np.mod(deep, 3) == 0), 4, hide)
        hide = np.where(z < .0245, 0, hide)
        hide = np.where((row == 3) & (np.mod(column + deep, 2) == 0) & (np.abs(n[:, 2]) < .7), 3, hide)
        ramp = lambda codes, t: np.array([rgb(c) for c in codes])[np.clip(t, 0, len(codes) - 1).astype(int)]
        return np.where(boot[:, None], ramp(LEATHER, hide), ramp(LINEN, tone))

    return [points[n] for n in order], result, paint, leather, [weights[n] for n in order]


for name in sys.argv[1:] or ["buzz_cut", "linen_pants"]:
    build(name, *globals()[name]())
