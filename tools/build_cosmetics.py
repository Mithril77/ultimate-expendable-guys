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
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image

from paint_character import BLOOD, DENSITY, SKIN, color as paint_skin, see_through, unwrap

COSMETICS = Path(__file__).resolve().parent.parent / "content/cosmetics"
# Dark to light.
HAIR = ["2b1c15", "3b281d", "4c3527", "5d4332"]
LINEN = ["5f523f", "7d6e55", "988869", "a59475", "ad9c7c", "bbab8b"]
PALE_LINEN = ["5a5141", "796e5a", "978b72", "aca085", "b7ab90", "c5b99f"]
WOOD = ["271c19", "3a2a24", "4e3a30", "654c3c", "7d604a", "96775b"]  # As in build_props.py.
CARGO = ["40371f", "5b4e33", "75654a", "877653", "93825d", "a5946d"]
COMPRESSION = ["0c0c0e", "131316", "1a1a1e", "222227", "2c2c32", "383840"]
BANDANA = ["08080a", "101013", "1b1b1f", "27272c", "b9b4a6"]  # The last is the print.
IRON = ["1a191b", "2d2c2f", "434246", "5e5c5e"]
STEEL = ["222327", "3d3f44", "5b5e63", "797c80", "95989a", "b3b5b4"] + ["5b5e63", "797c80", "95989a"]  # The last three are 2 to 4 again, where rust gathers.
POT = ["2a2d32", "4f545a", "7c8187", "a2a6aa", "c3c6c8", "e6e8e8"] * 2  # The second six are where rust gathers.
OTHER_HAIR = [["120e0d", "1c1614", "28201d", "352b27"], ["43331f", "594630", "6f5a40", "867051"]]  # Black, dark blond.
ON_SKIN = ("shaved", "stubble", "warrior_cut")  # The skin shows through these, so their textures are see-through there. Their def.tres sets on_skin.
# Other colours: which palette above to swap, and what for. Each becomes <id>_<number>.png.
COLORS = {
    "shaved": ("HAIR", OTHER_HAIR),
    "buzz_cut": ("HAIR", OTHER_HAIR),
    "monk_cut": ("HAIR", OTHER_HAIR),
    "shaggy_hair": ("HAIR", OTHER_HAIR),
    "wolf_cut": ("HAIR", OTHER_HAIR),
    "warrior_cut": ("HAIR", OTHER_HAIR),
    "stubble": ("HAIR", OTHER_HAIR),
    "bandana": ("BANDANA", [["2c0c0d", "461415", "661f1f", "7c2a28", "c4bba9"], ["10182a", "18243d", "24365a", "2f456f", "bcbab0"], ["1b2014", "2a311f", "3e472e", "4d573a", "bfb99f"]]),  # Red, navy, olive.
    "short_beard": ("HAIR", OTHER_HAIR),
    "van_dyke": ("HAIR", OTHER_HAIR),
    "long_beard": ("HAIR", OTHER_HAIR),
    "linen_pants": ("LINEN", [["29281c", "383625", "45432f", "4c4a33", "504e36", "58563c"], ["2a1f17", "392a1f", "473527", "4e3a2b", "523d2d", "5a4332"]]),  # Olive, umber.
    "linen_shirt": ("PALE_LINEN", [["2d2b1f", "3e3c2a", "4f4c36", "5b583e", "625f43", "6b6849"], ["301f17", "422b20", "543729", "623f2f", "694433", "734a38"]]),  # Moss, russet.
    "cargo_pants": ("CARGO", [["1f1610", "31241a", "433225", "503d2d", "5a4634", "6a5441"], ["1b2015", "2a3120", "3a432d", "465036", "505a3e", "606b4b"]]),  # Brown, green.
    "compression_shirt": ("COMPRESSION", [["77787a", "929392", "acaba8", "bfbdb8", "cccac4", "d9d6d0"], ["101a2e", "182641", "213355", "2b4068", "364e7a", "456090"], ["2c0d0e", "421415", "591b1b", "6d2121", "802a29", "953a36"]]),  # White, blue, red.
    "chainmail": ("PADDING", [["161c2b", "232e47", "2f3f60", "394b6e"]]),  # Blue.
    "bucket": ("WOOD", [["211f1c", "322f2b", "45413b", "59544c", "6d675d", "837c70"], ["180e0b", "271712", "37221a", "472d22", "56382b", "694838"]]),  # Weathered grey, tarred.
    "kettle_helm": ("STEEL", [["1b1716", "302a28", "49413d", "5e544e", "726760", "877b71"] + ["482b1f", "643f2b", "7c5137"]]),  # Rusty.
    "pot": ("POT", [["211c1a", "3a322e", "554b45", "6c615a", "82766d", "9a8d82"] + ["24150f", "3a2219", "50301f", "693e28", "7e4e32", "8f6040"]]),  # Rusty.
}
MAIL_TONES = ["18181b", "2b2b2f", "434348", "5f5f64", "7b7b7f", "909091"]
PADDING = ["2e1512", "47201b", "5b2b24", "68352c"]
PLATE = ["19191b", "303236", "494c50", "62656a", "7c7f82", "a0a19f"]  # Duller than the hats' steel.
GLOVES = ["17120f", "261e19", "362b24", "453831"]
BRASS = ["4a3518", "7a5b2a", "a08044"]
LEATHER = ["1d120d", "301d14", "472b1c", "613c26", "7c5033"]

rgb = lambda code: [int(code[i:i + 2], 16) for i in (0, 2, 4)]


def build(name, points, polygons, paint, second=None, weights=None, under_hat=None, hinge=None, over_hair=None, mirror=True, sway=None, bones=None):
    """mirror: whether this is only the right half. If not, second has to be given.
    under_hat: where the points go while a hat is worn. The game knows it as a blend shape.
    over_hair: the same for a hat that fits closely, while there is thick hair under it.
    sway: how far the air moves each point, in metres. The shader reads it from the second UV.
    bones: more bones, that Drape swings, as name -> (parent, head, tail).
    hinge: makes the second material an object of its own, "dangle", that can swing from here.
    For several, a list of (name, whether a polygon with this middle belongs to it, hinge, parent)."""
    corners, mirrored = [tuple(p) for p in points], []
    for i, (x, y, z) in enumerate(corners[:]):
        lone = not mirror or abs(x) < 1e-5
        mirrored.append(i if lone else len(corners))
        if not lone:
            corners.append((-x, y, z))
    if mirror:
        polygons = polygons + [tuple(mirrored[i] for i in reversed(f)) for f in polygons]
    second = second or [False] * (len(polygons) // 2)
    second = (second * 2)[:len(polygons)]
    wide = 256 if weights else 128
    draw = lambda: unwrap(corners, polygons, second, paint, wide)[0]
    painted = (lambda: see_through(draw)) if name in ON_SKIN else draw
    uvs, sheet = unwrap(corners, polygons, second, paint, wide)[1], painted()

    if name in COLORS:
        palette, others = COLORS[name]
        for number, tones in enumerate(others, 1):
            own, globals()[palette] = globals()[palette], tones
            Image.fromarray(painted()[::-1]).save(COSMETICS / name / f"{name}_{number}.png")
            globals()[palette] = own

    if weights:  # Bends with the body, so it comes with the body's skeleton.
        rig, naked = body.build()
        for part in [o for o in bpy.data.objects if o.type == "MESH"]:
            bpy.data.objects.remove(part)
        if bones:
            bpy.context.view_layer.objects.active = rig
            bpy.ops.object.mode_set(mode="EDIT")
            for bone, (parent, head, tail) in bones.items():
                own = rig.data.edit_bones.new(bone)
                own.head, own.tail, own.parent = head, tail, rig.data.edit_bones[parent]
            bpy.ops.object.mode_set(mode="OBJECT")
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(corners, [], polygons)
    layer = mesh.uv_layers.new()
    for polygon in mesh.polygons:
        for loop, uv in zip(polygon.loop_indices, uvs[polygon.index]):
            layer.data[loop].uv = uv
    if sway:
        second_layer = mesh.uv_layers.new()
        for polygon in mesh.polygons:
            for loop, i in zip(polygon.loop_indices, polygon.vertices):
                second_layer.data[loop].uv = (0, 1 + sway[i])  # Exporting turns it over, so it ends up below 0, where the body's never is.
    image = bpy.data.images.new("texture", sheet.shape[1], sheet.shape[0], alpha=name in ON_SKIN)
    image.pixels.foreach_set((np.dstack([sheet, np.full(sheet.shape[:2], 255)])[..., :4] / 255).astype(np.float32).ravel())
    image.pack()
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.use_backface_culling = True
    nodes = material.node_tree.nodes
    texture = nodes.new("ShaderNodeTexImage")
    texture.image, texture.interpolation = image, "Closest"
    material.node_tree.links.new(texture.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    if name in ON_SKIN:  # Or exporting would drop it.
        material.node_tree.links.new(texture.outputs["Alpha"], nodes["Principled BSDF"].inputs["Alpha"])
    nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    mesh.materials.append(material)
    model = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(model)
    if hinge:
        dangles = hinge if isinstance(hinge, list) else [("dangle", lambda at: True, hinge, None)]
        whole, made = mesh.copy(), {None: (model, Vector())}

        def keep(part, wanted):
            shape = bmesh.new()
            shape.from_mesh(part.data)
            shape.faces.ensure_lookup_table()
            unwanted = [f for f in shape.faces if not wanted(second[f.index], f.calc_center_median())]
            bmesh.ops.delete(shape, geom=unwanted, context="FACES_ONLY" if under_hat or over_hair else "FACES")  # A shape needs every point.
            shape.to_mesh(part.data)

        keep(model, lambda is_second, at: not is_second)
        for title, belongs, at, parent in dangles:
            part = bpy.data.objects.new(title, whole.copy())
            bpy.context.scene.collection.objects.link(part)
            keep(part, lambda is_second, middle: is_second and belongs(middle))
            part.data.transform(Matrix.Translation(-at))
            part.parent, above = made[parent]  # Under the model, so the model stays the first mesh.
            part.location = at - above
            made[title] = part, at
    if under_hat or over_hair:
        model.shape_key_add(name="Basis")
        flat = model.shape_key_add(name="under_hat" if under_hat else "over_hair")
        for i, (x, y, z) in enumerate(under_hat or over_hair):
            flat.data[i].co = (x, y, z)
            if mirrored[i] != i:
                flat.data[mirrored[i]].co = (-x, y, z)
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


class Cloth:
    """Collects the points and polygons of something worn on the body. Give only the right half, and then mirror() it."""

    def __init__(self):
        self.points, self.weights, self.sway, self.bones, self.polygons, self.stuff = {}, {}, {}, {}, [], []
        self.edges = {}  # Of every kind of plate, for painting.

    def add(self, name, at, weight, sway=0.0):
        assert name not in self.points, f"two points called {name}"
        self.points[name], self.weights[name], self.sway[name] = Vector(at), body.on_side(weight, "_r"), sway

    def face(self, names, stuff, inside, inwards=False):
        """Faces away from the spot `inside`, or towards it."""
        names = names.split() if isinstance(names, str) else list(names)
        q = [self.points[n] for n in names]
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector())
        if (normal.dot(sum(q, Vector()) / len(q) - Vector(inside)) < 0) != inwards:
            names.reverse()
        self.polygons.append(names)
        self.stuff.append(stuff)

    def strip(self, name, joints, holder="hips"):
        """A strip of bones from the top down, that Drape swings from the hips, or from another bone. If that one is on the right,
        end the name with an r, for mirror()."""
        for k, at in enumerate(joints):
            below = joints[k + 1] if k + 1 < len(joints) else at + (at - joints[k - 1]) * .2
            self.bones[f"{name}_{k}"] = (f"{name}_{k - 1}" if k else holder, at, below)

    def clear(self, stuff, low, high, margin=.005, arms=True):
        """Moves this stuff out until the skin between these heights is this far under it, wherever it covers it.
        arms: whether to mind those too. Not for what only covers the torso, next to them."""
        body.build()
        skin = []
        for part in [o for o in bpy.data.objects if o.type == "MESH"]:
            arm = {g.index for g in part.vertex_groups if g.name.startswith(("upper_arm", "shoulder", "elbow", "forearm", "hand"))}
            for polygon in part.data.polygons:
                if not arms and any(g.group in arm and g.weight > .4 for v in polygon.vertices for g in part.data.vertices[v].groups):
                    continue
                q = [part.data.vertices[v].co.copy() for v in polygon.vertices]
                if min(p.x for p in q) > -1e-5 and max(p.z for p in q) > low and min(p.z for p in q) < high:
                    middle = sum(q, Vector()) / len(q)
                    skin += [(at, polygon.normal.copy()) for a, b in zip(q, q[1:] + q[:1]) for at in (a.lerp(middle, .02), a.lerp(b, .5).lerp(middle, .02), a.lerp(middle, .5))] + [(middle, polygon.normal.copy())]
        own, deep = [f for f, of in zip(self.polygons, self.stuff) if of == stuff], .025
        order = {n: i for i, n in enumerate(self.points)}
        for _ in range(40):
            tree = BVHTree.FromPolygons(list(self.points.values()), [[order[n] for n in f] for f in own])
            moves = {}
            for at, way in skin:
                _, facing, index, far = tree.ray_cast(at - way * deep, way, deep + margin)
                if index is not None and facing.dot(way) > .2 and far < deep + margin - 1e-4:
                    for n in own[index]:
                        if far < moves.get(n, (9,))[0]:
                            moves[n] = far, way
            for n, (far, way) in moves.items():
                x = self.points[n].x
                self.points[n] += way * (deep + margin - far) * .6
                self.points[n].x = 0 if x == 0 else max(self.points[n].x, .001)
            if not moves:
                return
        print(f"still {len(moves)} points too close to the skin")

    def plate(self, title, rows, held, stuff, inside, closed=False, lining=None, thick=.005, lip=.010, rims=None):
        """A stiff plate from rows of points, on one bone. closed: each row goes all the way round. lining: what its back is
        made of, for where it can be seen. rims: which rows are edges, if not the first and the last. Ends on the centre line aren't."""
        count, last = len(rows[0]), len(rows) - 1
        rims = (0, last) if rims is None else rims
        ends = [] if closed else [c for c in (0, count - 1) if any(abs(row[c].x) > 1e-5 for row in rows)]
        columns = [(c, (c + 1) % count) for c in range(count if closed else count - 1)]
        normals = [[Vector() for _ in row] for row in rows]
        for r in range(last):
            for a, b in columns:
                spots = ((r, a), (r, b), (r + 1, b), (r + 1, a))
                q = [rows[i][k] for i, k in spots]
                normal = sum((u.cross(v) for u, v in zip(q, q[1:] + q[:1])), Vector())
                middle = sum(q, Vector()) / 4
                if normal.dot(middle - inside(middle)) < 0:
                    normal = -normal
                for i, k in spots:
                    normals[i][k] += normal.normalized()
        for r, row in enumerate(rows):
            for c, at in enumerate(row):
                normal = normals[r][c]
                if at.x == 0 and c not in ends:
                    normal.x = 0
                self.add(f"{title}{r}_{c}", at, held)
                on_rim = r in rims or c in ends
                if lining is not None or on_rim:
                    self.add(f"{title}{r}_{c}_in", at - normal.normalized() * (thick if lining is not None else lip), held)
        border = [(r, a, r, b, 1 if r == 0 else last - 1, a) for r in rims for a, b in columns]
        border += [(r, c, r + 1, c, r, abs(c - 1)) for r in range(last) for c in ends]
        for r in range(last):
            for a, b in columns:
                names = [f"{title}{r}_{a}", f"{title}{r}_{b}", f"{title}{r + 1}_{b}", f"{title}{r + 1}_{a}"]
                middle = sum((self.points[n] for n in names), Vector()) / 4
                self.face(names, stuff, inside(middle))
                if lining is not None:
                    self.face([n + "_in" for n in names], lining, inside(middle), True)
        for r, a, r2, b, away, across in border:
            self.face([f"{title}{r}_{a}", f"{title}{r2}_{b}", f"{title}{r2}_{b}_in", f"{title}{r}_{a}_in"], stuff, rows[away][across])
            self.edges.setdefault(stuff, []).append((rows[r][a], rows[r2][b]))

    def mirror(self):
        other = {n: n if abs(p.x) < 1e-5 else n + "*" for n, p in self.points.items()}
        left = lambda bone: bone.replace("r_", "l_") if bone in self.bones else bone[:-2] + "_l" if bone.endswith("_r") else bone
        for n, twin in other.items():
            if twin != n:
                x, y, z = self.points[n]
                self.points[twin], self.sway[twin] = Vector((-x, y, z)), self.sway[n]
                self.weights[twin] = {left(bone): w for bone, w in self.weights[n].items()}
        self.polygons += [[other[n] for n in reversed(f)] for f in self.polygons]
        self.stuff += self.stuff
        self.bones |= {left(bone): (left(parent), *(Vector((-x, y, z)) for x, y, z in ends)) for bone, (parent, *ends) in self.bones.items() if left(bone) != bone}

    def result(self, paint):
        """What build() needs. paint also gets what each spot is made of."""
        order = {n: i for i, n in enumerate(self.points)}
        points, polygons = list(self.points.values()), [tuple(order[n] for n in f) for f in self.polygons]
        tree, stuff = BVHTree.FromPolygons(points, polygons), np.array(self.stuff)

        def painted(p, n, soft, _):
            def under(at, way):  # Where polygons cross, the one that faces the right way.
                return min(tree.find_nearest_range(Vector(at), .004) or [tree.find_nearest(Vector(at))], key=lambda hit: (round(1 - hit[1].dot(Vector(way)), 3) > .002, hit[3]))[2]

            return paint(p, n, stuff[[under(at, way) for at, way in zip(p, n)]])

        return points, polygons, painted, [False] * len(polygons), list(self.weights.values()), None, None, None, False, list(self.sway.values()), self.bones


# --- Cosmetics -----------------------------------------------------------------------


def buzz_cut(thickness=.0075):
    """A thin shell over the skull, equally thick all over, following the head's own edges."""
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


def haircut(columns, rows):
    """Thick hair as one sheet, wrapped from its top edge down the outside and back up underneath.

    columns: degrees round the head, 90 at the front to -90 at the back. rows: for each, a function
    from the column's number to (how far down, thickness). How far down is a height, or degrees above
    level if it is over 2.
    """
    middle = Vector((0, -.005, 1.70))
    ears = {i for name, i in body.points.items() if name.startswith("ear")}
    skull = BVHTree.FromPolygons(body.verts, [f for f in body.faces if all(body.weights[v] == body.HEAD for v in f) and not ears & set(f)])

    def spot(turn, down, thick):
        round_ = Vector((math.cos(math.radians(turn)) if abs(turn) != 90 else 0, math.sin(math.radians(turn)), 0))
        if down > 2:
            start, way = middle, (round_ * math.cos(math.radians(down)) + Vector((0, 0, math.sin(math.radians(down))))).normalized()
            if down >= 90:
                way = Vector((0, 0, 1))
        else:
            start, way = Vector((0, middle.y, down)), round_
        far = skull.ray_cast(start, way)[3] or 0
        # Below the ears it hangs straight down instead of following the neck.
        if down < 1.66:
            far = max(far, .088)
        return start + way * (far + thick)

    points, grid = [], []
    for row in rows:
        line = []
        for number, turn in enumerate(columns):
            down, thick = row(number)
            if down >= 90 and line:
                line.append(line[0])
                continue
            line.append(len(points))
            points.append(spot(turn, down, thick))
        grid.append(line)
    polygons = []
    for high, low in zip(grid, grid[1:]):
        for a in range(len(columns) - 1):
            f = [high[a], high[a + 1], low[a + 1], low[a]]
            f = [v for i, v in enumerate(f) if v not in f[:i]]
            # Split so that it bulges. Dents would make it look crumpled.
            if len(f) == 4:
                q = [points[v] for v in f]
                f = f[1:] + f[:1] if ((q[0] + q[2]) / 2 - middle).length < ((q[1] + q[3]) / 2 - middle).length else f
                polygons += [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
            else:
                polygons.append(tuple(f))

    # Room inside a hat: the bucket's, which is the tightest there is.
    rim, tip = Vector((0, .012, 1.664)), math.radians(7)
    up = Vector((0, math.sin(tip), math.cos(tip)))
    squeezed = []
    for p in points:
        height = (p - rim).dot(up)
        if height > -.015:
            axis = rim + up * height
            room = (.1335 - .0912 * max(height, 0)) * .966 - .006
            out = p - axis
            p = axis + out * min(1, room / max(out.length, 1e-6)) - up * max(height - .160, 0)
        squeezed.append(p)

    def paint(p, n, soft, _):
        # Locks running down from the crown, each one flat tone, with a few dark gaps between them.
        side, ahead = np.abs(p[:, 0]), p[:, 1] - middle.y
        turn = np.arctan2(ahead, side) + .05 * np.sin(p[:, 2] * 95)
        lock = np.floor(turn * .11 * DENSITY / 2)
        chance = lambda seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
        length = np.floor((p[:, 2] + .03 * chance(3)) * DENSITY / 9)
        tone = 1 + (n[:, 2] > .45) - (n[:, 2] < -.5) + (chance(length) > .74) - (chance(length + 40) > .84)
        return dye(HAIR, tone)

    return points, polygons, paint, None, None, squeezed


def monk_cut():
    """A bald crown in a thick ring of hair, cut straight round like a bowl."""
    ends = [1.719, 1.718, 1.713, 1.690, 1.676, 1.660, 1.652]
    full = [.017, .018, .021, .029, .029, .022, .018]  # Enough at the sides to cover the tops of the ears.
    return haircut([90, 62, 36, 8, -22, -56, -90], [
        lambda i: (48, -.004), lambda i: (45, .011), lambda i: (24, full[i] + .003),
        lambda i: (ends[i], full[i]), lambda i: (ends[i] + .003, -.004)])


def shaggy_hair():
    """Medium length and wavy: parted in the middle, off the forehead but for a few loose locks, over the ears."""
    columns = [90, 78, 66, 54, 43, 31, 16, 0, -16, -34, -52, -71, -90]
    ends = [1.768, 1.733, 1.752, 1.708, 1.690, 1.612, 1.642, 1.594, 1.630, 1.586, 1.622, 1.582, 1.606]
    fringe = 5  # The first columns end on the forehead.

    def between(share, thick, wave):
        def row(i):
            end = math.degrees(math.atan2(ends[i] - 1.70, .10))
            angle = 58 + (end - 58) * share
            z = 1.70 + .10 * math.tan(math.radians(angle))
            return (angle if angle > 12 else z), (.013 if i == 0 else thick) + (wave if i % 2 else -wave)
        return row

    return haircut(columns, [
        lambda i: (90, .018), lambda i: (58, .013 if i == 0 else .028),
        between(.34, .031, .005), between(.60, .030, -.007), between(.82, .027, .007),
        lambda i: (ends[i], .013 if i < fringe else (.027 if i % 2 else .016)),
        lambda i: (ends[i] + .004, -.002 if i < fringe else .002),
        lambda i: (ends[i] + .012 if i < fringe else 1.69, -.006)])


def wolf_cut():
    """Down to the neck in two flicked-out layers, with a middle part and long bangs swept off the face."""
    columns = [90, 80, 68, 56, 45, 33, 18, 2, -16, -34, -52, -71, -90]
    upper = [1.772, 1.754, 1.716, 1.680, 1.634, 1.618, 1.634, 1.606, 1.628, 1.604, 1.626, 1.602, 1.618]
    lower = [0, 0, 0, 0, 0, 1.578, 1.556, 1.530, 1.550, 1.524, 1.546, 1.522, 1.540]
    bangs = 5  # The first columns have no lower layer.

    def between(share, thick, wave):
        def row(i):
            end = math.degrees(math.atan2(upper[i] - 1.70, .10))
            angle = 60 + (end - 60) * share
            z = 1.70 + .10 * math.tan(math.radians(angle))
            return (angle if angle > 12 else z), (.015 if i == 0 else thick) + (wave if i % 2 else -wave)
        return row

    return haircut(columns, [
        lambda i: (90, .036), lambda i: (60, .024 if i == 0 else .037),
        between(.34, .036, .004), between(.64, .032, -.005), between(.86, .029, .004),
        lambda i: (upper[i], .013 if i < 2 else (.052 if i % 2 else .032)),
        lambda i: (upper[i] + .004, -.002 if i < bangs else .016),
        lambda i: (upper[i] + .008, -.004) if i < bangs else ((upper[i] + lower[i]) / 2, .010),
        lambda i: (upper[i] + .010, -.005) if i < bangs else (lower[i], .050 if i % 2 else .026),
        lambda i: (upper[i] + .011, -.005) if i < bangs else (lower[i] + .004, .002),
        lambda i: (upper[i] + .012 if i < bangs else 1.69, -.006)])


def stubbled(p, amount, patchy=.9):
    """Hair so short that the skin shows between: amount is 0 for bare skin to 1 for all hair."""
    cell = np.floor(np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1) * DENSITY + .5)
    grain = np.modf(np.abs(np.sin(cell @ [12.9898, 78.233, 37.719]) * 43758.5453))[0]
    bare, hair = np.array(rgb(SKIN[3])), np.array(rgb(HAIR[1]))
    shades = np.array([bare + (hair - bare) * share for share in (0, .22, .42, .62, .82, 1)])
    return shades[np.clip(np.floor(amount * 5 + grain * patchy), 0, 5).astype(int)]


def shaved():
    """The default: stubble where the hair would grow, thinning out along the hairline."""
    points, polygons, _ = buzz_cut(.0055)
    hairline = [np.array(p) for p in points[-14:]]  # buzz_cut() puts the foot of its edge last.

    def paint(p, n, soft, _):
        at = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
        far = np.full(len(p), np.inf)
        for a, b in zip(hairline, hairline[1:]):
            t = np.clip((at - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            far = np.minimum(far, np.linalg.norm(at - a - t[:, None] * (b - a), axis=1))
        return stubbled(p, .16 + .30 * np.clip(far / .022, 0, 1), .9)

    return points, polygons, paint


def warrior_cut():
    """Short and choppy on top, brushed forward into a rough fringe, over sides that fade to skin."""
    sides, under, _ = buzz_cut(.004)
    columns = [90, 79, 68, 57, 46, 34, 20, 4, -14, -32, -50, -70, -90]
    ends = [1.742, 1.766, 1.738, 1.764, 1.741, 1.757, 1.744, 1.752, 1.743, 1.750, 1.741, 1.748, 1.740]
    rough = lambda i, by: by if i % 2 else -by
    top, over, _, _, _, squeezed = haircut(columns, [
        lambda i: (90, .022), lambda i: (68 + rough(i, 4), .025 + rough(i, .006)),
        lambda i: (50 + rough(i, 3), .028 - rough(i, .006)),
        lambda i: (37, (.027 if i < 6 else .021) + rough(i, .005)),
        lambda i: (ends[i], (.022 if i < 6 else .012) - rough(i, .003)),
        lambda i: (ends[i] + .004, -.003)])

    def paint(p, n, soft, side):
        across, ahead, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        # The fade: hair at the ridge of the head, skin by the ears, lower down at the back.
        bare = np.interp(ahead, [-.07, -.03, .03], [1.650, 1.676, 1.694])
        fade = stubbled(p, np.clip((z - bare) / (1.752 - bare), 0, 1) ** 1.2)
        # Short tufts, all lying forwards.
        tuft = np.floor(across * DENSITY / 3 + .7 * np.sin(ahead * 70))
        chance = lambda seed: np.modf(np.abs(np.sin(tuft * 12.9898 + seed * 78.233) * 43758.5453))[0]
        piece = np.floor((ahead - z + .04 * chance(3)) * DENSITY / 5)
        tone = 1 + (n[:, 2] > .55) - (n[:, 2] < -.4) + (chance(piece) > .72) - (chance(piece + 40) > .78)
        return np.where(side[:, None], fade, dye(HAIR, tone))

    points = [Vector(p) for p in sides] + top
    polygons = under + [tuple(v + len(sides) for v in f) for f in over]
    return points, polygons, paint, [True] * len(under) + [False] * len(over), None, [Vector(p) for p in sides] + squeezed


def beard(cheeks, moustache, thick, drop=None, streaks=False):
    """A beard in columns, from the middle of the chin round the jaw to the ear.

    cheeks: the height of the top edge for each column; fewer than seven end it sooner.
    moustache: (x, top, bottom) from the middle outwards. If it reaches the third column's top, they join.
    thick: how far out it stands at the top edge, halfway, at the jaw, and on the moustache.
    drop: the points of two more rows below the jaw, for a long beard. streaks: paint it in locks.
    """
    ears = {i for name, i in body.points.items() if name.startswith("ear")}
    skull = BVHTree.FromPolygons(body.verts, [f for f in body.faces if all(body.weights[v] == body.HEAD for v in f) and not ears & set(f)])
    corner = lambda name: body.verts[body.points[name]]
    ahead = lambda x, z: skull.ray_cast(Vector((x, .3, z)), Vector((0, -1, 0)))[0]
    beside = lambda y, z: skull.ray_cast(Vector((.3, y, z)), Vector((-1, 0, 0)))[0]
    on_skin = [lambda z, x=x: ahead(x, z) for x in (0, .017, .036, .053)] + [lambda z, y=y: beside(y, z) for y in (.062, .037, .019)]
    jaw = [corner("chin0"), corner("chin0").lerp(corner("chin1"), .55), corner("chin1"), corner("chin1").lerp(corner("jaw1"), .5),
           corner("jaw1"), corner("jaw1").lerp(corner("jaw0"), .5), corner("jaw1").lerp(corner("jaw0"), .82)]
    neck = [corner("neck" + k) for k in "0112233"]
    points, sunk, polygons = [], [], []

    def add(at, by, down=0.0):
        """A point standing off the skin, and its partner under the skin for where the beard ends."""
        way = Vector((at.x, at.y - .01, 0)).normalized() + Vector((0, 0, -down))
        points.append(Vector((0 if at.x == 0 else at.x + way.x * by, at.y + way.y * by, at.z + way.z * by)))
        sunk.append(Vector((at.x, at.y, at.z)) - Vector((way.x, way.y, 0)) * .004)
        return len(points) - 1

    count = len(cheeks)
    grid = [[add(on_skin[i](z), thick[0]) for i, z in enumerate(cheeks)],
            [add(on_skin[i]((z + jaw[i].z) / 2), thick[1]) for i, z in enumerate(cheeks)],
            [add(jaw[i], thick[2], .6) for i in range(count)]]
    for row in drop or ():
        grid.append([add(Vector(at), 0) for at in row])
    grid.append([add(jaw[i].lerp(neck[i], .45) + Vector((0, 0, -.004)), 0) for i in range(count)])
    for i, index in enumerate(grid[-1]):
        sunk[index] = points[index] + Vector((0, 0, .010))
    strips = list(zip(grid, grid[1:]))
    top = [add(ahead(x, high), thick[3]) for x, high, _ in moustache]
    joined = moustache[-1][2] == cheeks[2]
    low = [add(ahead(x, z), thick[3]) for x, _, z in (moustache[:-1] if joined else moustache)]
    if joined:
        low.append(grid[0][2])
        polygons.append((top[-1], grid[0][3], grid[0][2]))
    middle = Vector((0, .03, 1.60))
    for high, below in strips + [(top, low)]:
        for a in range(len(high) - 1):
            f = [high[a], high[a + 1], below[a + 1], below[a]]
            q = [points[v] for v in f]
            f = f[1:] + f[:1] if ((q[0] + q[2]) / 2 - middle).length < ((q[1] + q[3]) / 2 - middle).length else f
            polygons += [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
    # They all run the same way round. Turn them over if that is inwards.
    a, b, c = (points[v] for v in polygons[-1])
    if (b - a).cross(c - a).y < 0:
        polygons = [f[::-1] for f in polygons]
    # Every open edge turns in to the skin.
    sides = {e for f in polygons for e in zip(f, f[1:] + f[:1])}
    turned = {}
    for a, b in sorted(sides):
        if (b, a) in sides or points[a].x == points[b].x == 0:
            continue
        for v in (a, b):
            if v not in turned:
                turned[v] = len(points)
                points.append(sunk[v])
        polygons.append((b, a, turned[a], turned[b]))

    def paint(p, n, soft, _):
        side = np.abs(p[:, 0])
        cell = np.floor(np.stack([side, p[:, 1], p[:, 2]], 1) * DENSITY + .5)
        noise = lambda v: np.modf(np.abs(np.sin(v) * 43758.5453))[0]
        grain = noise(cell @ [12.9898, 78.233, 37.719])
        tone = 1 + (n[:, 2] > .5) - (n[:, 2] < -.6)
        if streaks:
            # Locks running down to the tip, some light and some dark.
            lock = np.floor((side + .3 * np.maximum(.06 - p[:, 1], 0)) * DENSITY / 1.5 / (.55 + .45 * np.clip((p[:, 2] - 1.46) / .1, 0, 1)) + .6 * np.sin(p[:, 2] * 110))
            chance = noise(lock * 12.9898 + np.floor((p[:, 2] + .03 * noise(lock * 3.7)) * DENSITY / 7) * 78.233)
            tone = tone + (chance > .66) - (chance < .2)
        else:
            tone = tone + (grain > .88) - (grain < .10)
        return dye(HAIR, tone)

    return points, polygons, paint


def short_beard():
    """Full but trimmed close, from the sideburns round the mouth."""
    return beard([1.590, 1.585, 1.603, 1.618, 1.630, 1.668, 1.668], [(0, 1.632, 1.609), (.018, 1.634, 1.609), (.037, 1.622, 1.603)], (.006, .009, .010, .008))


def stubble():
    """A few days' growth: painted skin, too thin to stand out."""
    cheeks = [1.590, 1.585, 1.603, 1.622, 1.636, 1.668, 1.668]
    points, polygons, _ = beard(cheeks, [(0, 1.634, 1.609), (.018, 1.636, 1.609), (.037, 1.626, 1.603)], (.0025, .0035, .003, .0025))

    def paint(p, n, soft, _):
        side, ahead, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        # Thins out up the cheeks and under the jaw. Thickest on the lip and the chin.
        edge = np.interp(ahead, [.019, .037, .062, .090, .112], [1.690, 1.676, 1.638, 1.624, 1.640])
        amount = .30 * np.clip((edge - z) / .030, 0, 1)
        amount = np.where((side < .044) & (ahead > .09), .45, amount)
        amount = np.where(n[:, 2] < -.6, .2, amount)
        return stubbled(p, amount, 1.7 * np.clip(amount / .2, 0, 1))

    return points, polygons, paint


def van_dyke():
    """A moustache that turns down at the ends, over a separate pointed chin beard with a soul patch."""
    return beard([1.593, 1.580, 1.576, 1.571], [(0, 1.629, 1.610), (.018, 1.635, 1.609), (.034, 1.624, 1.603), (.045, 1.608, 1.597)], (.006, .010, .012, .010))


def long_beard():
    """Thick and grown out to a rough point over the collar, with a heavy moustache."""
    return beard([1.594, 1.590, 1.594, 1.624, 1.636, 1.668, 1.668], [(0, 1.632, 1.600), (.018, 1.636, 1.598), (.037, 1.624, 1.594)], (.010, .018, .024, .016), [
        [(0, .150, 1.520), (.022, .144, 1.518), (.045, .126, 1.522), (.062, .098, 1.530), (.073, .066, 1.544), (.079, .036, 1.566), (.083, .018, 1.582)],
        [(0, .138, 1.452), (.016, .136, 1.468), (.030, .120, 1.466), (.045, .096, 1.494), (.056, .068, 1.508), (.068, .038, 1.546), (.076, .020, 1.572)]], True)


def bandana():
    """A folded bandana tied round the head, with a knot at the back and two loose tails."""
    middle = Vector((0, -.005, 0))
    ears = {i for name, i in body.points.items() if name.startswith("ear")}
    skull = BVHTree.FromPolygons(body.verts, [f for f in body.faces if all(body.weights[v] == body.HEAD for v in f) and not ears & set(f)])
    turns = [90, 70, 50, 30, 10, -10, -30, -50, -70, -90]
    # Height, how far off the skin, and whether it is one of the edges tucked in against the head.
    rows = [(1.768, -.004, True), (1.768, .009, False), (1.755, .014, False), (1.725, .014, False), (1.712, .010, False), (1.712, -.004, True)]
    # Over thick hair it needs the room that squeezed hair takes up, as in haircut().
    rim, tip = Vector((0, .012, 1.664)), math.radians(7)
    up = Vector((0, math.sin(tip), math.cos(tip)))
    points, over, polygons, tail, spots = [], [], [], [], {}

    def add(at, wide=None):
        points.append(Vector(at))
        over.append(Vector(wide or at))
        return len(points) - 1

    def face(f, inside, is_tail=False):
        q = [points[v] for v in f]
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector())
        polygons.append(tuple(f) if normal.dot(sum(q, Vector()) / len(q) - inside) > 0 else tuple(f[::-1]))
        tail.append(is_tail)

    for i, (z, by, tucked) in enumerate(rows):
        for j, turn in enumerate(turns):
            way = Vector((0 if abs(turn) == 90 else math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0))
            start = middle + Vector((0, 0, z))
            far = skull.ray_cast(start, way)[3]
            room = .07
            while ((p := start + way * room - rim) - up * p.dot(up)).length < (.1335 - .0912 * p.dot(up)) * .966 - .006:
                room += .0005
            spots[i, j] = add(start + way * (far + by), start + way * (far + by if tucked else max(far + by, room + by * .7)))
    for i in range(len(rows) - 1):
        for j in range(len(turns) - 1):
            face([spots[i, j], spots[i, j + 1], spots[i + 1, j + 1], spots[i + 1, j]], Vector((0, -.005, 1.74)) if i in (0, 4) else middle + Vector((0, 0, 1.74)))

    for j in range(len(turns) - 1):  # The inside, for when nobody wears it.
        f = [spots[0, j], spots[0, j + 1], spots[5, j + 1], spots[5, j]]
        at = sum((points[v] for v in f), Vector()) / 4
        face(f, at + Vector((at.x, at.y + .005, 0)))

    # The knot, a rounded lump.
    heart = Vector((0, -.124, 1.738))
    rings = [[add(heart + Vector((x * wide, y, z * wide))) for x, z in ((0, .021), (.018, .016), (.025, 0), (.018, -.016), (0, -.021))] for y, wide in ((.022, .9), (-.004, 1.08), (-.018, .62))]
    for near, back in zip(rings, rings[1:]):
        for j in range(4):
            face([near[j], near[j + 1], back[j + 1], back[j]], heart)
    face(rings[-1], heart)

    # A tail in two lengths, each hinged at its top. They overlap, so no gap opens when they bend.
    flat = lambda x, z, y: Vector((x, y, z))
    knots = Vector((.010, -.134, 1.728)), Vector((.030, -.137, 1.655))
    for outline in ([(.003, 1.730), (.017, 1.733), (.046, 1.655), (.040, 1.648), (.022, 1.648), (.015, 1.657)],
                    [(.016, 1.659), (.045, 1.657), (.066, 1.592), (.040, 1.574), (.027, 1.600)]):
        lower = outline[0][1] < 1.7
        half = .0022 if lower else .0030
        front, back = ([add(flat(x, z, -.137 + s * half)) for x, z in outline] for s in (1, -1))
        core = sum((points[v] for v in front + back), Vector()) / (len(front) * 2)
        face(front, core, True)
        face(back, core, True)
        for j in range(len(front)):
            k = (j + 1) % len(front)
            face([front[j], front[k], back[k], back[j]], core, True)

    def paint(p, n, soft, loose):
        side, ahead, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, ahead, z))
        along = np.where(np.abs(n[:, 0]) > np.abs(n[:, 1]), deep, column)
        # Flowers and dots by turns, between two dotted lines.
        step, level = np.mod(along + 4, 8) - 4, row - 223
        flower = (np.abs(step) + np.abs(level) == 1)
        dot = (step == -4) & (np.abs(level) == 1)
        border = (np.abs(level) == 3) & (np.mod(along, 2) == 0)
        band = (ahead > -.118) & (z > 1.7) & (np.abs(n[:, 2]) < .7) & ~loose
        tone = 2 + (n[:, 2] > .3) - (n[:, 2] < -.3)
        tone = np.where(band & (flower | dot | border), 4, tone)
        # The tails: the same dots, and a hem.
        pattern = loose & (np.abs(n[:, 1]) > .7) & (np.mod(column + 2 * row, 5) == 0) & (np.mod(row, 2) == 0) & (z < 1.70)
        tone = np.where(pattern, 4, tone)
        tone = np.where(~loose & (ahead < -.118) & (np.mod(column + row, 4) == 0), 1, tone)  # Creases in the knot.
        return dye(BANDANA, tone)

    mirror = lambda at, s: Vector((at.x * s, at.y, at.z))
    dangles = []
    for title, s in (("tail_r", 1), ("tail_l", -1)):
        dangles += [(title, lambda at, s=s: at.x * s > 0 and at.z > 1.6525, mirror(knots[0], s), None),
                    (title + "_end", lambda at, s=s: at.x * s > 0 and at.z <= 1.6525, mirror(knots[1], s), title)]
    return points, polygons, paint, tail, None, None, dangles, over


def threads(column, deep, row):
    """Where linen shows a short thick thread, barely darker than the cloth."""
    chance = np.modf(np.abs(np.sin(np.floor((column + deep) / 4) * 12.9898 + row * 78.233) * 43758.5453))[0]
    return (chance > .84) & (np.mod(row, 3) == 0)


def dye(codes, tone):
    return np.array([rgb(c) for c in codes])[np.clip(tone, 0, len(codes) - 1).astype(int)]


def trousers(legs, folds, paint, panels=()):
    """Pants bunched up round the ankles, over a pair of leather boots.

    legs and folds: the rings of the legs, from the top down, as `ring` takes them.
    panels: raised pieces on the legs, as (name, angles, rows), a row being (z, how far out, weight).
    """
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

    for name, *spec in legs:
        ring(name, *spec)
    for i, (z, wide, deep, sag, towards, uneven) in enumerate(folds):
        ring(f"fold{i}", z, (.166, -.050 + .002 * i), wide, deep, body.SHIN, sag, towards, uneven)
    ring("cuff", .124, (.168, -.046), .052, .058, body.SHIN)
    rows = [spec[0] for spec in legs] + [f"fold{i}" for i in range(len(folds))] + ["cuff"]
    for high, low in zip(rows, rows[1:]):
        for a, b in zip("abcdefg", "bcdefga"):
            face(f"{high}{a} {high}{b} {low}{b} {low}{a}")

    cloth = BVHTree.FromPolygons(list(points.values()), [[list(points).index(n) for n in f] for f in polygons])
    panel_middle = {}
    for name, angles, lines in panels:
        for i, (z, by, weight) in enumerate(lines):
            axis = Vector((*leg_middle(legs, z), z))
            for j, angle in enumerate(angles):
                way = Vector((math.cos(math.radians(angle)), math.sin(math.radians(angle)), 0))
                near = axis + way * cloth.ray_cast(axis, way)[3]
                add(f"{name}_{i}_{j}", near + way * by, weight)
                if i in (0, len(lines) - 1) or j in (0, len(angles) - 1):
                    add(f"{name}_{i}_{j}_in", near - way * .006, weight)
        grid = [[f"{name}_{i}_{j}" for j in range(len(angles))] for i in range(len(lines))]
        panel_middle[name] = sum((points[n] for line in grid for n in line), Vector()) / (len(lines) * len(angles))
        panel_middle[name] = panel_middle[name].lerp(Vector((*leg_middle(legs, panel_middle[name].z), panel_middle[name].z)), .3)
        for high, low in zip(grid, grid[1:]):
            for j in range(len(angles) - 1):
                face(f"{high[j]} {high[j + 1]} {low[j + 1]} {low[j]}")
        border = grid[0] + [line[-1] for line in grid[1:]] + grid[-1][-2::-1] + [line[0] for line in grid[-2:0:-1]]
        for one, two in zip(border, border[1:] + border[:1]):
            face(f"{one} {two} {two}_in {one}_in")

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
        elif names[0].split("_")[0] in panel_middle:
            inside = panel_middle[names[0].split("_")[0]]
        elif names[0] in top or names[0].startswith("waist"):
            inside = Vector((0, 0, .96))
        else:
            inside = None  # The seat already does, and the leg's rings run round it the right way.
        if inside is not None and normal.dot(at - inside) < 0:
            names = names[::-1]
        result.append(tuple(order.index(n) for n in names))

    return [points[n] for n in order], result, paint, leather, [weights[n] for n in order]


def leg_middle(legs, z):
    """Where the middle of a leg is at a height, sideways and forwards."""
    rings = sorted((spec[1], spec[2]) for spec in legs)
    return [float(np.interp(z, [r[0] for r in rings], [r[1][k] for r in rings])) for k in (0, 1)]


KNEE_WEIGHTS = lambda k: body.KNEECAP if k in "ab" else body.KNEE_CREASE if k in "de" else body.KNEE_CORNER


def linen_pants():
    """Loose linen pants, bunched up round the ankles."""
    legs = [("hem", .765, (.116, .000), .112, .124, body.THIGH),
            ("thigh", .640, (.128, -.002), .098, .112, body.THIGH),
            ("over", .556, (.139, .002), .086, .100, body.THIGH),
            ("knee", .508, (.144, .006), .083, .096, KNEE_WEIGHTS),
            ("under", .458, (.147, -.006), .084, .096, body.SHIN),
            ("calf", .345, (.155, -.036), .090, .100, body.SHIN)]
    # The bunch: three folds of cloth sagging onto each other, each hanging lowest on another side.
    folds = [(.262, .086, .098, .006, 90, ()), (.216, .102, .114, .020, 60, (("d", -.06), ("a", .05))), (.200, .087, .097, .018, 60, ()),
             (.172, .103, .114, .018, 230, (("b", -.05), ("e", .05))), (.158, .088, .098, .014, 230, ()),
             (.130, .101, .114, .010, 20, (("g", .05), ("d", .04))), (.112, .090, .100, .006, 90, ())]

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
        tone = 4 - threads(column, deep, row)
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
        return np.where(boot[:, None], dye(LEATHER, hide), dye(LINEN, tone))

    return trousers(legs, folds, paint)


def cargo_pants():
    """Sturdy cargo pants: a webbing belt, a flapped pocket on each thigh, and padded knees."""
    legs = [("hem", .765, (.116, .000), .108, .122, body.THIGH),
            ("thigh", .640, (.128, -.002), .099, .112, body.THIGH),
            ("over", .556, (.139, .002), .089, .101, body.THIGH),
            ("knee", .508, (.144, .006), .085, .097, KNEE_WEIGHTS),
            ("under", .458, (.147, -.006), .084, .095, body.SHIN),
            ("calf", .345, (.155, -.036), .086, .097, body.SHIN)]
    folds = [(.240, .080, .092, .004, 90, ()), (.196, .088, .100, .012, 60, (("d", -.05), ("a", .04))), (.180, .082, .092, .010, 60, ()),
             (.118, .091, .104, .006, 20, ()), (.103, .083, .094, .004, 90, ())]
    pocket = (52, 5, -34)
    panels = [("pocket", pocket, [(.752, .013, body.THIGH), (.612, .016, body.THIGH)]),
              ("flap", (55, 5, -37), [(.768, .016, body.THIGH), (.724, .023, body.THIGH)]),
              ("pad", (118, 88, 55), [(.572, .009, body.THIGH), (.508, .013, body.KNEECAP), (.440, .009, body.SHIN)])]

    def paint(p, n, soft, boot):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        across = np.where(p[:, 0] < 0, -1, 1) * n[:, 0]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        front, back, outside = n[:, 1] > .45, n[:, 1] < -.45, across > .6
        within = lambda v, low, high: (v > low) & (v < high)
        near = lambda a, b: np.hypot(side - a[0] - (t := np.clip(((side - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / math.dist(a, b)**2, 0, 1)) * (b[0] - a[0]), z - a[1] - t * (b[1] - a[1]))
        line = lambda where, *ends, width=.0055: where & (near(*ends) < width)
        middle = [np.interp(z, sorted(leg[1] for leg in legs), [leg[2][k] for leg in sorted(legs, key=lambda leg: leg[1])]) for k in (0, 1)]
        angle = np.degrees(np.arctan2(forward - middle[1], side - middle[0]))

        light = (n[:, 2] > .2) & (z < .22)
        dark = (n[:, 2] < -.25) & (z < .25)
        # Creases at the crotch, behind the knee and down the shin.
        for ends in (((.030, .850), (.105, .812)), ((.045, .800), (.095, .752)), ((.100, .410), (.165, .385)), ((.125, .320), (.190, .296))):
            dark |= line(front, *ends)
        for ends in (((.030, .815), (.120, .775)), ((.085, .528), (.190, .512)), ((.095, .484), (.180, .464)), ((.120, .320), (.200, .296))):
            dark |= line(back, *ends)
        # Seams: the fly, down the outside, slanted hip pockets, the seat, and round the leg either side of the knee.
        dark |= outside & (deep == 0) & within(z, .24, .950)
        dark |= (column == 0) & within(z, .84, .950) | front & (column == 4) & within(z, .872, .950) | line(front, (.031, .872), (.004, .852), width=.004)
        dark |= line(~back, (.105, .950), (.165, .868), width=.004) | line(back, (0, .895), (.150, .930), width=.004)
        dark |= ((row == 75) | (row == 54)) & (z < .7)
        tone = np.where(light, 5, np.where(dark, 2, 4))

        # The thigh pocket: a stitched flap in shade underneath, and a pleat down the middle.
        pocket = within(angle, -38, 56) & within(z, .608, .772)
        tone = np.where(pocket & (row <= 92), 4, tone)
        tone = np.where(pocket & (np.abs(angle - 5) < 3.2) & (z < .724), 2, tone)
        tone = np.where(pocket & within(z, .704, .7235), 2, tone)
        tone = np.where(pocket & (z > .7235), 5, tone)
        tone = np.where(pocket & (row == 94), 3, tone)
        tone = np.where(pocket & (np.abs(n[:, 2]) > .7), 2, tone)
        # The knee pad: quilted in level ribs, inside a plain edge.
        pad = within(angle, 53, 120) & within(z, .438, .574) & (n[:, 1] > .2)
        tone = np.where(pad, 3 - (np.mod(row, 3) == 0), tone)
        tone = np.where(pad & ((row >= 72) | (row <= 57)), 3, tone)

        # The belt: dark webbing with a steel buckle, held by loops.
        belt = within(z, .951, .991)
        tone = np.where(belt, 1 - (np.abs(row - 124.5) > 1.6), tone)
        tone = np.where(belt & (np.isin(column, (9, 10)) & (front | back) | outside & (np.abs(deep) < 1.5)), 3, tone)
        tone = np.where((z > .9905) | (n[:, 2] > .9) & (z > .985), 0, tone)
        cloth = dye(CARGO, tone)
        buckle = belt & front & (column <= 4)
        cloth = np.where(buckle[:, None], dye(IRON, 2 + (row == 126) - (column == 2) - (row <= 122)), cloth)

        # Boots: a dark sole, a toe cap and laces.
        hide = 1 + (n[:, 2] > .45) * 1 + ((soft[:, 2] > .5) & (z > .03)) * 1 - (soft[:, 2] < -.4)
        hide = np.where((np.floor((forward - .135) * DENSITY + .5) == 0) & (z > .026), 0, hide)
        laces = within(side, .152, .206) & within(forward, .030, .100) & (n[:, 2] > .3)
        hide = np.where(laces, np.where(np.mod(deep, 3) == 0, 3, 0), hide)
        hide = np.where(z < .0245, 0, hide)
        return np.where(boot[:, None], dye(LEATHER, hide), cloth)

    return trousers(legs, folds, paint, panels)


def compression_shirt():
    """A tight, short-sleeved shirt: the body's own polygons, let out a little, so it moves just like the skin."""
    called = {i: name for name, i in body.points.items()}
    parts = ("base", "clav", "trap", "blade", "sternum", "pec", "under", "rib", "waist", "navel", "band", "side", "arm0", "arm1", "arm2", "arm3")
    skin = [f for i, f in enumerate(body.faces) if i not in body.boxer_faces and all(called[v].startswith(parts) for v in f)]
    corner = lambda f: [body.verts[v] for v in f]
    facing = lambda q: sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
    flip = 1 if facing(corner(next(f for f in skin if body.points["waist3"] in f))).x > 0 else -1
    around = {}
    for f in skin:
        for v in f:
            around.setdefault(v, []).append(flip * facing(corner(f)))
    # Each corner moves so that every polygon round it ends up the same distance from the skin, less at the bottom so that it tucks into pants.
    order, points, weights = list(around), [], []
    for v in order:
        at, normals = body.verts[v], [list(n) for n in around[v]]
        if at.x == 0:
            normals += [[-x, y, z] for x, y, z in normals]
        out = Vector(np.linalg.lstsq(np.array(normals), np.full(len(normals), .009 if at.z > 1.04 else .004), rcond=.3)[0])
        points.append(Vector((0 if at.x == 0 else at.x + out.x, at.y + out.y, at.z + out.z)))
        weights.append(body.weights[v])
    # The sleeves end most of the way from the armpit to the next ring.
    for letter in "pqrstv":
        low, high = order.index(body.points["arm3" + letter]), order.index(body.points["arm2" + letter])
        t = .72
        points[low] = points[high].lerp(points[low], t)
        weights[low] = {bone: w for bone in {**weights[low], **weights[high]} if (w := weights[high].get(bone, 0) * (1 - t) + weights[low].get(bone, 0) * t) > .001}
    # Bent polygons fold outwards, whichever way the skin's fold, or it would poke through.
    def fold(f):
        """The triangles that take up the most room."""
        if len(f) < 3:
            return 0, []
        options = []
        for i in range(1, len(f) - 1):
            (one, left), (two, right) = fold(f[:i + 1]), fold(f[i:])
            a, b, c = points[f[0]], points[f[i]], points[f[-1]]
            options.append((one + two + a.cross(b).dot(c), left + right + [(f[0], f[i], f[-1])]))
        return max(options)

    polygons = [triangle for f in skin for triangle in fold(tuple(order.index(v) for v in (f if flip > 0 else f[::-1])))[1]]
    # Every open edge turns in to the skin.
    sides = {e for f in polygons for e in zip(f, f[1:] + f[:1])}
    turned = {}
    for a, b in sorted(sides):
        if (b, a) in sides or points[a].x == points[b].x == 0:
            continue
        for v in (a, b):
            if v not in turned:
                turned[v] = len(points)
                away = sum((Vector(n) for n in around[order[v]]), Vector()).normalized()
                at = points[v] - away * .014
                points.append(Vector((0 if points[v].x == 0 else at.x, at.y, at.z)))
                weights.append(weights[v])
        polygons.append((b, a, turned[a], turned[b]))
    elbow, shoulder = Vector((.316, -.030, 1.166)), Vector((.236, -.022, 1.408))

    def paint(p, n, soft, _):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        # The muscles underneath show through: the skin's own light and dark, a step up or down.
        ramp = np.array([rgb(c) for c in SKIN])
        ramp = np.concatenate([ramp, ramp * .78 + BLOOD * .22])
        under = paint_skin(p, n, soft, np.zeros(len(p), bool)).astype(float)
        tone = np.argmin(np.linalg.norm(under[:, None] - ramp[None], axis=2), axis=1) % len(SKIN)
        deep = np.floor(forward * DENSITY + .5)
        tone = np.where((np.hypot(side, z - 1.066) < .02) & (n[:, 1] > .3), 3, tone)  # But no navel.
        down = ((np.stack([side, forward, z], 1) - shoulder) @ (elbow - shoulder)) / (elbow - shoulder).length_squared
        tone = np.where((side < .2) & (np.abs(n[:, 0]) > .6) & (deep == -1) & (z < 1.28), 1, tone)  # The side seam.
        tone = np.where((side > .215) & (down > .47) & (down < .50), 1, tone)
        tone = np.where((side < .075) & (z > 1.455) & (np.hypot(side / 1.05, (forward + .012) * .95) < .083), 1, tone)  # The collar.
        return dye(COMPRESSION, tone)

    return points, polygons, paint, None, weights


def linen_shirt():
    """A loose linen shirt: a low V-neck laced with leather string, full sleeves, a hem worn out."""
    points, weights, polygons, string = {}, {}, [], []

    def add(name, at, weight):
        assert name not in points, f"two points called {name}"
        points[name], weights[name] = Vector(at), weight

    def face(names, is_string=False):
        polygons.append(names.split())
        string.append(is_string)

    # Points are given on the skin, then let out from it.
    called = {i: name for name, i in body.points.items()}
    skin = [f for f in body.faces if all(called[v].startswith(("arm", "clav", "trap", "blade", "base", "sternum", "pec", "under", "rib")) for v in f)]
    surface = BVHTree.FromPolygons(body.verts, skin)
    inside = lambda at: Vector((.06, -.01, at.z)) if at.x < .19 else Vector((.236, -.022, 1.40))

    def off_skin(x, y, z, by):
        near, normal, *_ = surface.find_nearest((x, y, z))
        if normal.dot(near - inside(near)) < 0:
            normal = -normal
        near = near + normal * by
        return Vector((0 if x == 0 else near.x, near.y, near.z))

    # The V and the collar, from the bottom of the V round to the back of the neck. Each point has
    # a partner under the skin, so the edge has thickness and no gap opens when he moves his head.
    chest, collar = {"chest": 1}, {"chest": .75, "clavicle": .25}
    neck = [((0, .160, 1.338), chest), ((.034, .13, 1.405), chest), ((.066, .06, 1.478), collar), ((.092, -.008, 1.512), collar),
            ((.066, -.084, 1.500), collar), ((0, -.105, 1.486), chest)]
    for i, (at, weight) in enumerate(neck):
        add(f"neck{i}", off_skin(*at, .014), weight)
        add(f"lining{i}", off_skin(*at, -.008 if i < 2 else -.030), weight)
    for i in range(len(neck) - 1):
        face(f"neck{i} neck{i + 1} lining{i + 1} lining{i}")

    # Shoulders: the body's own corners, let out, so they move exactly like it.
    for name in "pec1 pec2 clav2 trap0 trap1 blade0 blade1 blade2 blade3".split() + ["arm0" + k for k in "qrst"] + ["arm1" + k for k in "pqrst"]:
        i = body.points[name]
        at, around = body.verts[i], Vector()
        for f in body.faces:
            if i in f:
                q = [body.verts[v] for v in f]
                normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
                around += normal if normal.dot(sum(q, Vector()) / len(q) - inside(at)) > 0 else -normal
        at = at + around.normalized() * {"arm1r": .007, "arm1s": .004, "clav2": .022, "arm1p": .022, "arm0q": .018}.get(name, .015)
        add(name, (0 if body.verts[i].x == 0 else at.x, at.y, at.z), {"shoulder": .6, "clavicle": .4} if name == "arm1s" else body.weights[i])  # Or a raised arm makes a flap.
    for line in """
neck0 neck1 arm1p pec1
neck1 neck2 clav2 arm1p
neck2 neck3 trap0 clav2
neck3 neck4 trap1 trap0
neck4 blade0 arm0t trap1
neck4 neck5 blade1 blade0
pec1 pec2 arm2p arm1p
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
arm2t blade2 arm1t
arm1t blade2 blade0 arm0t
blade0 blade2 blade3 blade1
""".strip().splitlines():
        face(line)

    # Sleeves: the arm's rings, let out further towards the wrist, then gathered into a cuff.
    def ring(name, source, by, weight=None, towards=None, t=0.0):
        """The arm's ring `source`, moved the fraction t to the ring `towards`, and let out."""
        at = {k: body.verts[body.points[source + k]].lerp(body.verts[body.points[(towards or source) + k]], t) for k in "pqrstv"}
        middle = sum(at.values(), Vector()) / 6
        for k, p in at.items():
            add(name + k, p + (p - middle).normalized() * by, weight or body.weights[body.points[source + k]])

    ring("arm2", "arm2", .015)
    ring("arm3", "arm3", .018)
    ring("arm4", "arm4", .020)
    ring("arm5", "arm5", .017)
    ring("full", "arm5", .028, body.FORE, "arm6", .62)
    ring("gather", "arm5", .012, body.FORE, "arm6", .84)
    ring("cuff", "arm6", .011)
    ring("wrist", "arm6", .001)
    rows = ["arm2", "arm3", "arm4", "arm5", "full", "gather", "cuff", "wrist"]
    for high, low in zip(rows, rows[1:]):
        for a, b in zip("pqrstv", "qrstvp"):
            face(f"{high}{a} {high}{b} {low}{b} {low}{a}")

    # The body hangs straight from the chest and flares a little over the pants.
    share = lambda leg: {"hips": 1 - leg, "thigh": leg}
    hang = [("ribs", 1.215, .196, .166, -.128, [{"chest": .6, "spine": .4}] * 7),
            ("belly", 1.095, .188, .165, -.126, [{"spine": .9, "hips": .1}] * 7),
            ("belt", .985, .198, .172, -.152, [{"hips": .72, "spine": .28}] * 7),
            ("seat", .915, .216, .182, -.168, [share(x) for x in (0, .15, .15, .1, .05, .05, 0)]),
            ("hem", .850, .232, .192, -.182, [share(x) for x in (0, .35, .35, .25, .15, .15, 0)])]
    for name, z, wide, front, back, weight in hang:
        fold = {"hem": (-.004, .014, -.010, .012, -.010, .014, -.006), "seat": (0, .004, -.004, .004, -.002, .004, 0)}.get(name, [0] * 7)
        for i, (x, y) in enumerate(((0, front), (.52, front * .97), (.86, front * .62), (1, -.004), (.90, back * .66), (.52, back * .98), (0, back))):
            out = Vector((x * wide, y)).normalized() * fold[i]
            add(f"{name}{i}", (x * wide + out.x, y + out.y, z), weight[i])
    for i in range(7):
        x, y, z = points[f"hem{i}"]
        add(f"under{i}", (x * .88, y * .88, z + .012), weights[f"hem{i}"])
    for line in """
neck0 pec1 ribs1 ribs0
pec1 pec2 ribs2 ribs1
pec2 arm2p arm2v ribs3 ribs2
arm2v arm2t ribs4 ribs3
arm2t blade2 ribs5 ribs4
blade2 blade3 ribs6 ribs5
""".strip().splitlines():
        face(line)
    rows = ["ribs", "belly", "belt", "seat", "hem", "under"]
    for high, low in zip(rows, rows[1:]):
        for i in range(6):
            face(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}")

    # The string crosses the V twice, and its ends hang down either side.
    def on_edge(t):
        i = min(int(t), 1)
        return points[f"neck{i}"].lerp(points[f"neck{i + 1}"], t - i) + Vector((.004, .003, 0))

    def strip(name, path):
        """A flat string facing forwards."""
        path = [Vector(p) for p in path]
        for i, p in enumerate(path):
            along = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            across = Vector((along.z, 0, -along.x)).normalized() * .0045
            add(f"{name}{i}a", p + across, chest)
            add(f"{name}{i}b", p - across, chest)
        for i in range(len(path) - 1):
            face(f"{name}{i}a {name}{i}b {name}{i + 1}b {name}{i + 1}a", True)

    other_side = lambda p: Vector((-p.x, p.y, p.z))
    holes = [on_edge(t) for t in (.42, .95, 1.42)]
    strip("cross", (holes[0], other_side(holes[1])))
    strip("lace", (holes[1], other_side(holes[2])))
    end = lambda x, z: off_skin(x, .13, z, .024)
    strip("tail", (holes[2], end(.062, 1.400), end(.056, 1.345)))

    # Turn every polygon outwards: neighbours run along a shared edge in opposite directions.
    order = list(points)
    result = [[order.index(n) for n in f] for f in polygons]
    edges = {}
    for i, f in enumerate(result):
        for a, b in zip(f, f[1:] + f[:1]):
            edges.setdefault(frozenset((a, b)), []).append(i)
    sides = lambda f: set(zip(f, f[1:] + f[:1]))
    done, queue = set(), [polygons.index("belly2 belly3 belt3 belt2".split())]
    normal = lambda f: sum((points[order[a]].cross(points[order[b]]) for a, b in sides(f)), Vector())
    if normal(result[queue[0]]).x < 0:
        result[queue[0]].reverse()
    while queue:
        i = queue.pop()
        done.add(i)
        for a, b in list(sides(result[i])):
            for k in edges[frozenset((a, b))]:
                if k != i and k not in done and k not in queue:
                    if (a, b) in sides(result[k]):
                        result[k].reverse()
                    queue.append(k)
    for i, f in enumerate(result):
        assert string[i] or i in done, "loose polygon"
        if string[i] and normal(f).y < 0:
            f.reverse()

    edge = [points[f"neck{i}"] for i in range(3)]

    def paint(p, n, soft, cord):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        front, back = n[:, 1] > .45, n[:, 1] < -.45
        trunk = (side < .235) & (z < 1.36)
        near = lambda a, b, u, v: np.hypot(u - a[0] - (t := np.clip(((u - a[0]) * (b[0] - a[0]) + (v - a[1]) * (b[1] - a[1])) / math.dist(a, b)**2, 0, 1)) * (b[0] - a[0]), v - a[1] - t * (b[1] - a[1]))
        crease = lambda where, *ends, width=.0055: where & (near(*ends, side, z) < width)

        dark = np.zeros(len(p), bool)
        # Folds pulled from the armpits, and long ones hanging to the hem.
        for ends in (((.168, 1.330), (.120, 1.265)), ((.176, 1.285), (.140, 1.215)), ((.070, 1.010), (.085, .880)), ((.130, .985), (.150, .870))):
            dark |= crease(front & trunk, *ends)
        for ends in (((.150, 1.340), (.095, 1.270)), ((.170, 1.270), (.120, 1.190)), ((.050, 1.000), (.060, .880)), ((.115, .985), (.135, .870))):
            dark |= crease(back & trunk, *ends)
        dark |= trunk & (np.abs(n[:, 0]) > .6) & (deep == 0) & (z < 1.25)  # The side seam.
        # Sleeves: creases inside the elbow, and gathers above the cuff.
        elbow, wrist = Vector((.316, -.030, 1.166)), Vector((.425, .049, .933))
        down = ((np.stack([side, forward, z], 1) - elbow) @ (wrist - elbow)) / (wrist - elbow).length_squared
        arm = ~trunk & (z < 1.36) & (side > .235)
        dark |= arm & (np.abs(down + .10) < .022) & (forward > -.03) | arm & (np.abs(down - .10) < .022) & (forward > .0)
        gather = arm & (down > .66) & (down < .84)
        dark |= gather & (np.mod(column + deep, 5) == 0)
        tone = np.where(dark, 2, 4 - threads(column, deep, row))
        # Bound edges: the cuff, the hem, and a band along the V and collar.
        tone = np.where(arm & (np.abs(down - .85) < .016), 1, tone)
        tone = np.where((row == 111) & trunk, 2, tone)
        band = np.minimum(near(edge[0].xz, edge[1].xz, side, z), near(edge[1].xz, edge[2].xz, side, z))
        band = np.where((forward > .03) & (z > 1.32), band, 1)
        tone = np.where(band < .013, 3, tone)
        tone = np.where((n[:, 2] < -.75) & (z < .87), 1, tone)
        return np.where(cord[:, None], dye(LEATHER, np.full(len(p), 3)), dye(PALE_LINEN, tone))

    return [points[n] for n in order], [tuple(f) for f in result], paint, string, [weights[n] for n in order]


def plate_edge(p, segments):
    """How far each spot is from the nearest of these lines."""
    far = np.full(len(p), np.inf)
    for a, b in segments:
        a, b = np.array(a), np.array(b)
        t = np.clip(((p - a) @ (b - a)) / max((b - a) @ (b - a), 1e-9), 0, 1)
        far = np.minimum(far, np.linalg.norm(p - a - t[:, None] * (b - a), axis=1))
    return far


def chainmail():
    """A mail shirt over a padded one, with a belt, gloves, steel forearms, a neck guard and one armoured shoulder.
    Cloth and mail bend with him. Every plate of steel hangs on a single bone, so it only turns and slides over its neighbours."""
    cloth = Cloth()
    MAIL, PAD, STRAP, GLOVE, LINING, BUCKLE, STEEL_FROM = range(7)
    rivets = []
    HIPS, CHEST = {"hips": 1}, {"chest": 1}

    # --- What bends: mail, padding, belt and gloves
    called = {i: name for name, i in body.points.items()}
    skin = [f for f in body.faces if all(called[v].startswith(("arm", "clav", "trap", "blade", "base", "sternum", "pec", "under", "rib")) for v in f)]
    surface = BVHTree.FromPolygons(body.verts, skin)
    inside = lambda at: Vector((.06, -.01, at.z)) if at.x < .19 else Vector((.236, -.022, 1.40))

    def off_skin(x, y, z, by):
        near, normal, *_ = surface.find_nearest((x, y, z))
        if normal.dot(near - inside(near)) < 0:
            normal = -normal
        near = near + normal * by
        return Vector((0 if x == 0 else near.x, near.y, near.z))

    def let_out(name, by, inside=inside):
        """One of the body's own corners, moved out from the skin."""
        i = body.points[name]
        at, around = body.verts[i], Vector()
        for f in body.faces:
            if i in f:
                q = [body.verts[v] for v in f]
                normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
                around += normal if normal.dot(sum(q, Vector()) / len(q) - inside(at)) > 0 else -normal
        at = at + around.normalized() * by
        return Vector((0 if body.verts[i].x == 0 else at.x, at.y, at.z))

    def quad(names, stuff, centre=None):
        names = names.split() if isinstance(names, str) else names
        middle = sum((cloth.points[n] for n in names), Vector()) / len(names)
        cloth.face(names, stuff, centre or inside(middle))

    # The neck ends under the neck guard.
    neck = [(0, .095, 1.448), (.046, .085, 1.460), (.086, .045, 1.485), (.094, -.010, 1.510), (.070, -.082, 1.503), (0, -.102, 1.495)]
    for i, at in enumerate(neck):
        cloth.add(f"neck{i}", at, CHEST)
    for name in "pec0 pec1 pec2 clav2 trap0 trap1 blade0 blade1 blade2 blade3".split() + ["arm0" + k for k in "qrst"] + ["arm1" + k for k in "pqrst"]:
        by = {"arm1r": .010, "arm1s": .007, "clav2": .018, "arm1p": .022, "arm0q": .018, "trap0": .010, "trap1": .010}.get(name, .015)
        cloth.add(name, let_out(name, by), {"shoulder": .6, "clavicle": .4} if name == "arm1s" else body.weights[body.points[name]])

    around_arm = {}

    def ring(name, source, by, towards=None, t=0.0, weight=None):
        """The arm's ring `source`, moved the fraction t to the ring `towards`, and let out."""
        at = {k: body.verts[body.points[source + k]].lerp(body.verts[body.points[(towards or source) + k]], t) for k in "pqrstv"}
        around_arm[name] = middle = sum(at.values(), Vector()) / 6
        for k, p in at.items():
            cloth.add(name + k, p + (p - middle).normalized() * by, weight or body.weights[body.points[source + k]])

    def sleeve(rows, stuff):
        for high, low in zip(rows, rows[1:]):
            for a, b in zip("pqrstv", "qrstvp"):
                centre = (around_arm[high] + around_arm[low]) / 2
                if around_arm[high] == around_arm[low]:  # The edge of an opening.
                    centre += Vector((-.1, 0, .3))
                quad(f"{high}{a} {high}{b} {low}{b} {low}{a}", stuff, centre)

    ring("arm2", "arm2", .017)
    ring("sleeve", "arm3", .022)
    ring("wide", "arm3", .030, "arm4", .40, body.UPPER)
    ring("open", "arm3", .040, "arm4", .82, body.UPPER)
    ring("opening", "arm3", .008, "arm4", .82, body.UPPER)
    ring("pad1", "arm3", .004)
    ring("pad2", "arm4", .010)
    ring("pad3", "arm5", .009)
    ring("pad4", "arm5", .007, "arm6", .6, body.FORE)
    for line in """
neck0 neck1 pec1 pec0
neck1 arm1p pec1
neck1 neck2 clav2 arm1p
neck2 neck3 trap0 clav2
neck3 neck4 trap1 trap0
neck4 blade0 arm0t trap1
neck4 neck5 blade1 blade0
pec1 pec2 arm2p arm1p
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
arm2t blade2 arm1t
arm1t blade2 blade0 arm0t
blade0 blade2 blade3 blade1
""".strip().splitlines():
        quad(line, MAIL)
    sleeve(["arm2", "sleeve"], MAIL)
    sleeve(["sleeve", "wide", "open", "opening"], MAIL)  # On his left only. The other arm has plates there.
    sleeve(["pad1", "pad2", "pad3", "pad4"], PAD)

    LEVELS = ((1.215, .196, .168, .132), (1.100, .194, .172, .130), (1.045, .197, .178, .136), (1.005, .183, .163, .127), (.975, .187, .165, .137),
              (.915, .218, .184, .172), (.850, .240, .196, .194), (.780, .256, .204, .206), (.700, .268, .210, .214))

    def spot(turn, z, out=0.0):
        """Round his trunk, by degrees from the front, over the pants. Boxier than an ellipse."""
        heights = [level[0] for level in LEVELS][::-1]
        wide, front, back = (np.interp(z, heights, [level[k] for level in LEVELS][::-1]) for k in (1, 2, 3))
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        size = (abs(s)**2.6 + abs(c)**2.6)**(-1 / 2.6)
        at = Vector((s * size * wide, c * size * (front if c > 0 else back), z))
        return at + Vector((s, c, 0)) * out

    turns = (0, 32, 60, 92, 124, 151, 180)
    rows = (("ribs", 1.215, {"chest": .6, "spine": .4}), ("belly", 1.100, {"spine": .9, "hips": .1}), ("blouse", 1.045, {"spine": .5, "hips": .5}), ("tucked", 1.000, HIPS))
    for name, z, weight in rows:
        for i, turn in enumerate(turns):
            at = spot(turn, z, {"blouse": (0, .006, -.003, .004, -.003, .006, 0)[i]}.get(name, 0))
            cloth.add(f"{name}{i}", (0 if turn in (0, 180) else at.x, at.y, z), weight)
    for line in ("pec0 pec1 ribs1 ribs0", "pec1 pec2 ribs2 ribs1", "pec2 arm2p arm2v ribs3 ribs2", "arm2v arm2t ribs4 ribs3", "arm2t blade2 ribs5 ribs4", "blade2 blade3 ribs6 ribs5"):
        quad(line, MAIL)
    for (high, *_), (low, *_) in zip(rows, rows[1:]):
        for i in range(6):
            quad(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", MAIL, (0, 0, cloth.points[low + "0"].z))

    # Gloves: his hands, let out a little, up under the steel on his forearms.
    hand = [f for f in body.faces if all(called[v].startswith(("arm6", "palm", "index", "middle", "ring", "little", "thumb")) for v in f)]
    middles = {}
    for f in hand:
        for v in f:
            title = called[v].split("_")[0].rstrip("0123456789") if "_" in called[v] else "hand"
            middles.setdefault(title, set()).add(v)
    middles = {title: sum((body.verts[v] for v in own), Vector()) / len(own) for title, own in middles.items()}
    title_of = lambda f: called[f[0]].split("_")[0].rstrip("0123456789") if "_" in called[f[0]] else "hand"
    for f in hand:
        for v in f:
            if "glove_" + called[v] not in cloth.points:
                cloth.add("glove_" + called[v], let_out(called[v], .004 if "_" in called[v] else .007, lambda at, title=title_of(f): middles[title]), body.weights[v])
        quad(["glove_" + called[v] for v in f], GLOVE, middles[title_of(f)])
    ring("gauntlet", "arm5", .012, "arm6", .70, body.FORE)
    for a, b in zip("pqrstv", "qrstvp"):
        quad(f"gauntlet{a} gauntlet{b} glove_arm6{b} glove_arm6{a}", GLOVE, around_arm["gauntlet"] + Vector((.008, .012, -.035)))

    # Straps that hold the neck guard, from its corners to under the arms.
    path = [off_skin(*at, by) for at, by in (((.120, .11, 1.425), .024), ((.150, .13, 1.375), .026), ((.172, .11, 1.325), .024), ((.192, .07, 1.290), .012))]
    held = (CHEST, {"chest": .85, "clavicle": .15}, {"chest": .9, "clavicle": .1}, {"chest": .8, "clavicle": .1, "spine": .1})
    for i, at in enumerate(path):
        along = (path[min(i + 1, 3)] - path[max(i - 1, 0)]).normalized()
        across = along.cross((at - inside(at)).normalized()).normalized() * .013
        cloth.add(f"strap{i}a", at + across, held[i])
        cloth.add(f"strap{i}b", at - across, held[i])
    for i in range(3):
        quad(f"strap{i}a strap{i}b strap{i + 1}b strap{i + 1}a", STRAP)

    # --- What doesn't: plates
    plate, edges = lambda *what, lined=False, **how: cloth.plate(*what, lining=LINING if lined else None, **how), cloth.edges
    GUARD, FOREARM, TOP, CAP, LAME, UPPER_ARM, COUTER = range(STEEL_FROM, STEEL_FROM + 7)
    # The neck guard: a collar with a plate below it that comes to a point on his chest and back.
    collar = [[Vector(at) for at in row] for row in (
        ((0, .100, 1.496), (.047, .090, 1.505), (.083, .050, 1.526), (.097, -.005, 1.545), (.084, -.066, 1.550), (.048, -.106, 1.546), (0, -.117, 1.543)),
        ((0, .109, 1.470), (.051, .099, 1.479), (.091, .054, 1.500), (.106, -.006, 1.520), (.092, -.074, 1.522), (.053, -.118, 1.516), (0, -.129, 1.513)))]
    collar.append([off_skin(*at, .034) for at in ((0, .12, 1.425), (.068, .11, 1.440), (.128, .055, 1.470), (.146, -.015, 1.497), (.128, -.092, 1.480), (.070, -.120, 1.462), (0, -.115, 1.452))])
    collar.append([off_skin(*at, by) for at, by in (((0, .16, 1.352), .026), ((.075, .14, 1.392), .028), ((.142, .080, 1.440), .028), ((.170, -.015, 1.490), .026), ((.146, -.110, 1.455), .026), ((.080, -.125, 1.425), .026), ((0, -.12, 1.392), .026))])
    plate("guard", collar, CHEST, GUARD, lambda at: Vector((0, -.010, at.z - .06)))
    for x, y, z in ((.105, .10, 1.432), (.022, .15, 1.385), (.118, -.11, 1.455)):
        rivets.append((off_skin(x, y, z, .030), .008))

    def tube(source, towards, *rows):
        """Rings round the arm, each a fraction of the way between two of its own, let out."""
        result = []
        for t, by in rows:
            at = [body.verts[body.points[source + k]].lerp(body.verts[body.points[towards + k]], t) for k in "pqrstv"]
            middle = sum(at, Vector()) / 6
            result.append([p + (p - middle).normalized() * by for p in at])
        return result

    def along(rows):
        """The middle of the arm next to a spot."""
        a, b = (sum(row, Vector()) / len(row) for row in (rows[0], rows[-1]))
        return lambda at: a + (b - a) * max(0, min(1, (at - a).dot(b - a) / (b - a).length_squared))

    rows = tube("arm5", "arm6", (.12, .022), (.30, .017), (.86, .017), (.98, .026))
    plate("forearm", rows, body.FORE, FOREARM, along(rows), closed=True, lip=.012)

    cloth.mirror()
    # The other sleeve ends under the plates.
    keep = [i for i, f in enumerate(cloth.polygons) if not any(n.startswith(("wide", "open")) and not n.endswith("*") for n in f)]
    cloth.polygons, cloth.stuff = [cloth.polygons[i] for i in keep], [cloth.stuff[i] for i in keep]

    # The armoured shoulder, on his right. The top plate goes with the collarbone, the cap turns half as far as the arm, the rest with the arm.
    def arcs(*sections):
        """Arcs from front to back over the arm: middle, which way is outwards, how far, and how far to the front and back."""
        result = []
        for middle, out, far, wide in sections:
            out = Vector((out[0], 0, out[1])).normalized()
            row = []
            for degrees in (-98, -66, -33, 0, 33, 66, 98):
                s, c = math.sin(math.radians(degrees)), math.cos(math.radians(degrees))
                size = (abs(s)**2.4 + abs(c)**2.4)**(-1 / 2.4)
                row.append(Vector(middle) + out * (c * size * far) - Vector((0, s * size * wide, 0)))
            result.append(row)
        return result

    under = lambda at: Vector((.225, -.022, 1.36))
    plate("top", arcs(((.148, -.020, 1.440), (.10, 1), .088, .106), ((.200, -.020, 1.425), (.45, 1), .126, .127), ((.222, -.020, 1.405), (1, 1), .137, .134)), {"clavicle_r": 1}, TOP, under, lined=True)
    plate("cap", arcs(((.215, -.020, 1.405), (.75, 1), .122, .124), ((.232, -.020, 1.385), (1, .55), .124, .127), ((.240, -.022, 1.355), (1, .22), .118, .124)), {"shoulder_r": 1}, CAP, under, lined=True)
    plate("lame", arcs(((.240, -.022, 1.365), (1, .30), .104, .113), ((.254, -.025, 1.310), (1, .30), .104, .110), ((.268, -.028, 1.268), (1, .33), .104, .106)), {"upper_arm_r": 1}, LAME, lambda at: Vector((.255, -.025, at.z)), lined=True)
    rows = tube("arm3", "arm4", (-.25, .024), (.10, .020), (.62, .018), (.74, .023))
    plate("upper", rows, {"upper_arm_r": 1}, UPPER_ARM, along(rows), closed=True, lip=.012)
    # A cup with a point over the elbow.
    joint, out = Vector(body.ELBOW), Vector((.62, -.74, .06)).normalized()
    aside = out.cross(Vector((.32, -.03, -.95))).normalized()
    down = aside.cross(out)
    cup = [[joint + out * (deep + (.012 if k in (0, 4) else 0)) + aside * (math.cos(math.radians(k * 45)) * wide) + down * (math.sin(math.radians(k * 45)) * wide * 1.05) for k in range(8)]
           for deep, wide in ((.012, .076), (.052, .063), (.078, .034), (.092, .004))]
    plate("couter", cup, {"elbow_r": 1}, COUTER, lambda at: joint - out * .05, closed=True, lined=True)
    for title, columns in (("top1_", (1, 5)), ("cap1_", (1, 5)), ("lame1_", (1, 5))):
        rivets += [(cloth.points[f"{title}{c}"], .008) for c in columns]

    # --- The skirts of both shirts, on ten strips of bones, and the belt over their tops
    JOINTS = (.930, .835, .735)

    def held(turn, z):
        if z > .950:
            return HIPS
        loose = float(np.interp(z, (.880, .950), (1, 0)))
        low = float(np.interp(z, (JOINTS[1] - .04, JOINTS[1] + .04), (1, 0)))
        result = {"hips": 1 - loose} if loose < 1 else {}
        first, share = int(turn // 36), turn % 36 / 36
        for strip, own in ((first % 10, 1 - share), ((first + 1) % 10, share)):
            for k, part in enumerate((1 - low, low)):
                if own * part * loose > .001:
                    result[f"skirt{strip}_{k}"] = own * part * loose
        return result

    for k in range(10):
        cloth.strip(f"skirt{k}", [spot(k * 36, z) for z in JOINTS])
    slit = .870  # The mail is open at the sides from here down, and shows the padding.
    for title, stuff, out, levels in (("skirt", MAIL, .006, (1.004, .950, .905, slit, .800, .728)), ("padding", PAD, -.006, (.960, .905, slit, .800, .738))):
        columns = [k * 18 for k in range(20)]
        for i, z in enumerate(levels):
            for k, turn in enumerate(columns):
                fold = (.5 if k % 2 else -.5) * float(np.interp(z, (.73, .92), (.012, 0)))
                spots = {"": turn}
                if stuff == MAIL and z < slit and k in (5, 15):  # The two sides of the slit.
                    wide = float(np.interp(z, (.728, slit), (11, 0))) * (1 if k == 5 else -1)
                    spots = {"_front": turn - wide, "_back": turn + wide}
                for side, own in spots.items():
                    at = spot(own, z, out + fold)
                    cloth.add(f"{title}{i}_{k}{side}", at, held(own, z))
                    cloth.add(f"{title}{i}_{k}{side}_in", spot(own, z, out + fold - .005), held(own, z))
        for i, (z, low) in enumerate(zip(levels, levels[1:])):
            for k in range(20):
                j = (k + 1) % 20
                name = lambda row, at, next_to: f"{title}{row}_{at}" + ("" if f"{title}{row}_{at}" in cloth.points else "_front" if (next_to < at) == (at == 5) else "_back")
                q = [name(i, k, j), name(i, j, k), name(i + 1, j, k), name(i + 1, k, j)]
                q = q if k % 2 else q[1:] + q[:1]
                for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    cloth.face(f, stuff, (0, 0, low))
                    if z < .93:
                        cloth.face([n + "_in" for n in f], LINING, (0, 0, low), True)
                if i == len(levels) - 2:
                    a, b = name(i + 1, k, j), name(i + 1, j, k)
                    cloth.face([a, b, b + "_in", a + "_in"], stuff, (0, 0, 2))
    belt = [[spot(k * 24, z, out) for k in range(15)] for z, out in ((1.024, .013), (.976, .013))]
    plate("belt", belt, HIPS, STRAP, lambda at: Vector((0, 0, at.z)), closed=True, lip=.016)
    buckle = [[spot(turn, z, .021) for turn in (-9, 9)] for z in (1.030, .970)]
    plate("buckle", buckle, HIPS, BUCKLE, lambda at: Vector((0, 0, at.z)), lip=.012)

    used = {n for f in cloth.polygons for n in f}
    for kept in (cloth.points, cloth.weights, cloth.sway):
        for n in set(kept) - used:
            del kept[n]
    edges = {stuff: [(Vector((abs(a.x), a.y, a.z)), Vector((abs(b.x), b.y, b.z))) for a, b in lines] for stuff, lines in edges.items()}

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (p[:, 0], forward, z))
        face = np.argmax(np.abs(n), axis=1)
        u, v = np.where(face == 0, deep, column), np.where(face == 2, deep, row)
        q = np.stack([side, forward, z], 1)
        # Mail: rows of rings that lean one way and then the other, with dark gaps between them.
        band, lean = np.mod(v, 3), np.where(np.mod(np.floor(v / 3), 2) == 0, 1, -1)
        gap = np.mod(u + lean * band, 3)
        ring = np.where(gap == 0, 4, np.where(gap == 1, 3 - (band == 0), np.where(band == 1, 0, 1)))
        shade = (n[:, 2] < -.35) | (np.abs(z - 1.034) < .008) & (side < .22) | (z < .962) & (z > .940)  # Below his chest, and either side of the belt.
        light = (n[:, 2] > .45) & (ring == 4)
        chance = np.modf(np.abs(np.sin(np.floor(u / 4) * 12.9898 + np.floor(v / 4) * 78.233) * 43758.5453))[0]
        result = dye(MAIL_TONES, np.maximum(ring - shade - (chance > .93) + light, 0))
        # Padding: stitched in lengthwise rows.
        around = np.where(z > .93, np.where(face == 0, deep, column) + np.round((1.2 - z) * 60), u)
        tone = np.where(np.mod(around, 6) == 0, 0, np.where(np.mod(around, 6) == 3, 3, 2)) - (n[:, 2] < -.5)
        result = np.where((stuff == PAD)[:, None], dye(PADDING, np.maximum(tone, 0)), result)
        # Leather: darker stitched edges.
        belted = (z > .96) & (z < 1.04) & (side < .23)
        tone = np.where(belted & ((z > 1.016) | (z < .984)), 1, 2 + (chance > .8))
        tone = np.where(belted & (np.abs(row - 128) < 1) & (np.mod(u, 7) == 3) & (n[:, 1] > .5) & (side > .05), 0, tone)
        result = np.where((stuff == STRAP)[:, None], dye(LEATHER, tone), result)
        # Gloves: creases over the knuckles and the joints of the fingers, and a seam down each side.
        creased = np.isin(row, (105, 98)) & (face != 2)
        tone = np.where(creased, 1, 2 + (n[:, 0] * np.sign(p[:, 0]) > .3)) - (n[:, 2] < -.6)
        tone = np.where((np.abs(z - .875) < .012) & (np.mod(deep, 4) == 0) & (n[:, 0] * np.sign(p[:, 0]) > .3), 1, tone)
        result = np.where((stuff == GLOVE)[:, None], dye(GLOVES, tone), result)
        result = np.where((stuff == LINING)[:, None], dye(PLATE, np.zeros(len(p))), result)
        # Steel: worn bright along the edges with a dark line inside, a little dented, darker below.
        for own in edges:
            far = plate_edge(q, edges[own])
            if own == BUCKLE:
                hollow = (far > .012) & ~((np.abs(row - 128) < 1) & (p[:, 0] > -.015))
                result = np.where((stuff == own)[:, None], np.where(hollow[:, None], dye(LEATHER, np.full(len(p), 1)), dye(BRASS, 1 + (far < .006))), result)
                continue
            if own < STEEL_FROM:
                continue
            tone = np.where(n[:, 2] > .45, 3, np.where(n[:, 2] < -.15, 1, 2))
            tone = np.where((chance > .93) & (np.mod(u + v, 4) == 0), tone - 1, tone)
            tone = np.where((far > .008) & (far < .016), 1, np.where(far <= .008, 4, tone))
            for at, wide in rivets:
                gap = np.linalg.norm(q - np.array(at), axis=1)
                tone = np.where(gap < wide * 1.7, 1, tone)
                tone = np.where(gap < wide * .9, 5, tone)
            result = np.where((stuff == own)[:, None], dye(PLATE, tone), result)
        return result

    return cloth.result(paint)


def bucket():
    """A wooden bucket, upside down on his head and tipped forward over his eyes."""
    sides, tip, rim = 12, math.radians(7), Vector((0, .012, 1.664))
    # The outline from the middle of the inside, down to the rim, up over two hoops, to the middle
    # of the sunken bottom: height above the rim, and radius.
    outline = [(.170, 0), (.170, .118), (0, .1335), (0, .146), (.026, .1435), (.027, .149), (.052, .147), (.053, .141),
               (.150, .132), (.151, .1375), (.174, .1355), (.175, .1300), (.235, .1245), (.235, .1125), (.212, .1140), (.212, 0)]
    place = lambda x, y, h: rim + Vector((x, y * math.cos(tip) + h * math.sin(tip), h * math.cos(tip) - y * math.sin(tip)))
    points, polygons, handle = [], [], []

    def face(corners, facing, is_handle=False):
        normal = sum((a.cross(b) for a, b in zip(corners, corners[1:] + corners[:1])), Vector())
        polygons.append(tuple(range(len(points), len(points) + len(corners)))[::1 if normal.dot(facing) > 0 else -1])
        points.extend(corners)
        handle.append(is_handle)

    turns = [math.pi * i / (sides // 2) for i in range(sides // 2 + 1)]  # From the front round to the back.
    on = lambda h, r, a: place(0 if a in (0, math.pi) else r * math.sin(a), r * math.cos(a), h)
    for (h, r), (h2, r2) in zip(outline, outline[1:]):
        if r == 0 or r2 == 0:  # A flat round end.
            face([on(h, max(r, r2), a) for a in turns], place(0, 0, 1 if r2 == 0 else -1) - rim)
            continue
        for a, b in zip(turns, turns[1:]):
            middle = (a + b) / 2
            facing = place((h2 - h) * math.sin(middle), (h2 - h) * math.cos(middle), r - r2) - rim
            face([on(h, r, a), on(h, r, b), on(h2, r2, b), on(h2, r2, a)], facing)

    # The handle has swung down behind his neck.
    swing, reach, thick = math.radians(42), .155, .0055
    pivot = place(.147, 0, .040)
    path = []
    for i in range(5):
        a = math.pi / 2 * i / 4
        path.append(Vector((0 if i == 4 else pivot.x * math.cos(a), pivot.y - math.sin(swing) * reach * math.sin(a), pivot.z - math.cos(swing) * reach * math.sin(a))))
    flat = Vector((0, math.cos(swing), -math.sin(swing)))  # Straight out of the handle's plane.
    for i in range(4):
        ends = []
        for k in (i, i + 1):
            along = Vector((-1, 0, 0)) if k == 4 else (path[k + 1] - path[max(k - 1, 0)]).normalized()
            out = along.cross(flat).normalized() * thick
            ends.append([path[k] + out, path[k] + flat * thick, path[k] - out, path[k] - flat * thick])
            if k == 4:
                for corner in ends[-1]:
                    corner.x = 0
        for j in range(4):
            corners = [ends[0][j], ends[0][(j + 1) % 4], ends[1][(j + 1) % 4], ends[1][j]]
            face(corners, sum(corners, Vector()) / 4 - (path[i] + path[i + 1]) / 2, True)

    # Join up corners that share a spot, so the outside is one piece of texture.
    spots, merged = {}, []
    for p in points:
        merged.append(spots.setdefault(tuple(round(v, 5) for v in p), len(spots)))
    polygons = [tuple(merged[i] for i in f) for f in polygons]

    def paint(p, n, soft, iron):
        q = p - np.array(rim)
        height = q[:, 2] * math.cos(tip) + q[:, 1] * math.sin(tip)
        across, ahead = np.abs(q[:, 0]), q[:, 1] * math.cos(tip) - q[:, 2] * math.sin(tip)
        turn, radius = np.arctan2(across, ahead), np.hypot(across, ahead)
        up = n[:, 2] * math.cos(tip) + n[:, 1] * math.sin(tip)
        stave = np.pi / (sides // 2)
        from_edge = np.abs(turn / stave - np.round(turn / stave)) * stave * radius * DENSITY
        grain, level = np.floor(turn * .14 * DENSITY + .5), np.floor(height * DENSITY + .5)
        chance = np.modf(np.abs(np.sin(grain * 12.9898 + np.floor((level + grain * 3) / 6) * 78.233) * 43758.5453))[0]
        # Staves, each a little lighter or darker, with long grain, and a dark gap between them.
        tone = 3 + np.array([1, 0, 1, 0, 1, 0, 1])[np.clip((turn / stave).astype(int), 0, 6)] - (chance > .80)
        tone = np.where(from_edge < .55, 1, tone)
        tone = np.where((height > .222) & (radius > .108), tone + 1, tone)  # The worn end.
        tone = np.where((height < .008) & (up > -.5), tone - 1, tone)
        # The bottom: planks, in shade where they meet the wall.
        board = (up > .8) & (height < .220)
        planks = 3 - (np.mod(np.floor(across * DENSITY + .5), 7) == 3) * 2 - (radius > .100)
        tone = np.where(board, planks, tone)
        inner = (n[:, 0] * q[:, 0] + n[:, 1] * q[:, 1] < -.01) & (height < .2) | (up < -.8) & (height > .1)
        tone = np.where(inner, 0 + (from_edge > .55) * (height < .03), tone)
        # Hoops: a lit top edge, and a rivet on every other stave.
        hoop = ((height > .0255) & (height < .0535) | (height > .1495) & (height < .1755)) & (radius > .125)
        rivet = (np.abs(np.mod(turn / stave, 2) - .5) * stave * radius * DENSITY < 1.05) & (np.abs(np.minimum(np.abs(height - .039), np.abs(height - .162))) < .008)
        metal = np.where(rivet, 3, 1 + ((height > .046) & (height < .06) | (height > .168)))
        metal = np.where(iron, 1 + (soft[:, 2] > .3), metal)
        return np.where((hoop | iron)[:, None], dye(IRON, metal), dye(WOOD, tone))

    return [Vector(s) for s in spots], polygons, paint, handle


def pot():
    """A stainless steel stockpot, upside down on his head, with its rim just below his eyes and a loop handle on both sides."""
    sides, tip, rim = 16, math.radians(7), Vector((0, .012, 1.664))
    # The outline from the middle of the inside, down to the rolled rim, up the wall, to the middle of the thick base:
    # height above the bucket's rim, and radius.
    outline = [(.180, 0), (.180, .1355), (.010, .1355), (.006, .1400), (.008, .1475), (.018, .1475), (.020, .1415),
               (.226, .1415), (.228, .1445), (.246, .1445), (.254, .1370), (.254, 0)]
    place = lambda x, y, h: rim + Vector((x, y * math.cos(tip) + h * math.sin(tip), h * math.cos(tip) - y * math.sin(tip)))
    spots, polygons = {}, []
    turns = [math.pi * i / (sides // 2) for i in range(sides // 2 + 1)]  # From the front round to the back.

    def face(corners, facing):
        normal = sum((a.cross(b) for a, b in zip(corners, corners[1:] + corners[:1])), Vector())
        numbers = tuple(spots.setdefault(tuple(round(v, 5) for v in c), len(spots)) for c in corners)
        polygons.append(numbers[::1 if normal.dot(facing) > 0 else -1])

    on = lambda h, r, a: place(0 if a in (0, math.pi) else r * math.sin(a), r * math.cos(a), h)
    for (h, r), (h2, r2) in zip(outline, outline[1:]):
        if r == 0 or r2 == 0:  # A flat round end.
            face([on(h, max(r, r2), a) for a in turns], place(0, 0, 1 if r2 == 0 else -1) - rim)
            continue
        for a, b in zip(turns, turns[1:]):
            middle = (a + b) / 2
            facing = place((h2 - h) * math.sin(middle), (h2 - h) * math.cos(middle), r - r2) - rim
            face([on(h, r, a), on(h, r, b), on(h2, r2, b), on(h2, r2, a)], facing)

    # The handle: a bent rod that comes out of the wall, dips towards the rim and goes back in.
    body_faces, thick = len(polygons), .0062
    path = [(.131, -.050, .056), (.164, -.046, .050), (.183, -.030, .045), (.183, .030, .045), (.164, .046, .050), (.131, .050, .056)]
    rings = []
    for i, at in enumerate(path):
        along = (Vector(path[min(i + 1, 5)]) - Vector(path[max(i - 1, 0)])).normalized()
        flat = (Vector((0, 0, 1)) - along * along.z).normalized()
        out = along.cross(flat)
        rings.append([Vector(at) + way * thick for way in (out, flat, -out, -flat)])
    for i in range(5):
        for j in range(4):
            corners = [rings[i][j], rings[i][(j + 1) % 4], rings[i + 1][(j + 1) % 4], rings[i + 1][j]]
            facing = sum(corners, Vector()) / 4 - (Vector(path[i]) + Vector(path[i + 1])) / 2
            face([place(*c) for c in corners], place(*facing) - rim)

    def paint(p, n, soft, handle):
        q = p - np.array(rim)
        height = q[:, 2] * math.cos(tip) + q[:, 1] * math.sin(tip)
        across, ahead = np.abs(q[:, 0]), q[:, 1] * math.cos(tip) - q[:, 2] * math.sin(tip)
        radius, up = np.hypot(across, ahead), n[:, 2] * math.cos(tip) + n[:, 1] * math.sin(tip)
        out = n[:, 0] * q[:, 0] + n[:, 1] * q[:, 1]
        # The room mirrored in the wall: clean upright bands, with one nearly black and one nearly white. Not the same on both sides.
        turn = np.degrees(np.arctan2(q[:, 0], ahead)) % 360
        starts = [0, 14, 22, 40, 48, 66, 92, 112, 124, 150, 172, 184, 206, 232, 246, 268, 292, 312, 322, 342]
        bands = [3, 2, 0, 2, 3, 4, 5, 4, 3, 2, 1, 2, 3, 4, 5, 4, 3, 4, 5, 4]
        tone = np.array(bands)[np.searchsorted(starts, turn, side="right") - 1]
        wall = (height > .020) & (height < .226)
        # The rim and the thick base catch the light along their edges, over a dark line where they meet the wall.
        tone = np.where(wall & ((height < .0285) | (height > .2185)), np.maximum(tone - 2, 0), tone)
        tone = np.where(~wall, np.clip(tone + 1, 3, 5), tone)
        # The bottom, on top now: brushed in rings, with a groove near the edge.
        top = (up > .8) & (height > .24)
        ring = np.floor(radius * DENSITY + .5)
        tone = np.where(top, 3 + (np.mod(ring, 6) < 3) - 2 * (ring == 14), tone)
        # Where the handle is welded on: a plate at each end with a rivet in it.
        off = np.abs(np.abs(ahead) - .050)
        plate = wall & (across > .10) & (off < .0165) & (np.abs(height - .056) < .0165)
        tone = np.where(plate, np.where((off < .0085) & (np.abs(height - .056) < .0085), 5, 3), tone)
        tone = np.where(plate & (height < .0440), 1, tone)
        inner = (out < -.01) & (height < .19) & (height > .009) | (up < -.8) & (height > .1)
        tone = np.where(inner, 0 + (height < .030), tone)
        tone = np.where(handle, 2 + (soft[:, 2] > -.3) + 2 * (soft[:, 2] > .4), tone)
        # Rust, only seen on the rusty one: it eats up from the rim, runs down from the base and spreads round the handles.
        around = np.floor(turn / 360 * 28)
        chance = lambda seed: np.modf(np.abs(np.sin(around * 12.9898 + seed * 78.233) * 43758.5453))[0]
        rust = (height < .030 + .055 * chance(1) ** 2) | (height > .205 - .110 * chance(2) ** 2) & ~top
        rust |= wall & (across > .10) & (np.hypot(off, (height - .062) * .8) < .030) | handle & (np.abs(ahead) > .034)
        rust |= top & ((radius > .118) | (np.hypot(q[:, 0] - .035, ahead + .025) < .038))
        return dye(POT, np.where(rust, 6 + np.clip(tone, 0, 5), tone))

    return [Vector(s) for s in spots], polygons, paint, [i >= body_faces for i in range(len(polygons))]


def kettle_helm():
    """A steel helmet with a wide brim that slopes down over his eyes. As roomy as the bucket."""
    sides, tip, rim = 12, math.radians(7), Vector((0, .012, 1.664))
    # The outline from the middle of the inside, down under the brim, back up over it and the band
    # that holds it on, to the top: height above the bucket's rim, and radius.
    outline = [(.170, 0), (.170, .1185), (.046, .1335), (.002, .217), (.008, .223), (.054, .1455), (.068, .1450), (.069, .1400),
               (.122, .1360), (.168, .1235), (.210, .0800), (.246, 0)]
    place = lambda x, y, h: rim + Vector((x, y * math.cos(tip) + h * math.sin(tip), h * math.cos(tip) - y * math.sin(tip)))
    spots, polygons = {}, []
    turns = [math.pi * i / (sides // 2) for i in range(sides // 2 + 1)]  # From the front round to the back.

    def face(corners, facing):
        normal = sum((a.cross(b) for a, b in zip(corners, corners[1:] + corners[:1])), Vector())
        numbers = tuple(spots.setdefault(tuple(round(v, 5) for v in c), len(spots)) for c in corners)
        polygons.append(numbers[::1 if normal.dot(facing) > 0 else -1])

    on = lambda h, r, a: place(0 if a in (0, math.pi) else r * math.sin(a), r * math.cos(a), h)
    for (h, r), (h2, r2) in zip(outline, outline[1:]):
        if r == 0:
            face([on(h2, r2, a) for a in turns], place(0, 0, -1) - rim)
            continue
        for a, b in zip(turns, turns[1:]):
            middle = (a + b) / 2
            facing = place((h2 - h) * math.sin(middle), (h2 - h) * math.cos(middle), r - r2) - rim
            face([on(h, r, a), on(h, r, b)] + ([on(h2, 0, 0)] if r2 == 0 else [on(h2, r2, b), on(h2, r2, a)]), facing)

    # A leather strap in a loose loop under his chin, on a hinge on both sides, hanging straight down.
    helm = len(polygons)
    hinge = place(0, .0615, .044)
    path = [Vector((x, -down)) for x, down in ((.1150, 0), (.1060, .058), (.0860, .106), (.0480, .146), (0, .158))]
    ends = []
    for i, at in enumerate(path):
        along = Vector((-1, 0)) if i == 4 else (path[i + 1] - path[max(i - 1, 0)]).normalized()
        out = Vector((-along.y, along.x)) * -.0028
        ends.append([hinge + Vector((0 if i == 4 else at.x + s * out.x, w, at.y + s * out.y)) for s, w in ((1, .008), (1, -.008), (-1, -.008), (-1, .008))])
    for a, b in zip(ends, ends[1:]):
        for j in range(4):
            corners = [a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]]
            face(corners, sum(corners, Vector()) / 4 - sum(a + b, Vector()) / 8)

    def paint(p, n, soft, strap):
        q = p - np.array(rim)
        height = q[:, 2] * math.cos(tip) + q[:, 1] * math.sin(tip)
        across, ahead = np.abs(q[:, 0]), q[:, 1] * math.cos(tip) - q[:, 2] * math.sin(tip)
        turn, radius = np.arctan2(across, ahead), np.hypot(across, ahead)
        out = n[:, 0] * q[:, 0] + n[:, 1] * q[:, 1]
        dome, band, brim = height > .0685, (height > .0535) & (height <= .0685), height <= .0535
        # The dome shines across the shoulder and darkens down by the band. The brim is worn bright along its edge.
        tone = np.full(len(p), 3)
        tone = np.where(dome & (height > .118) & (height < .160), 4, tone)
        tone = np.where(dome & (height < .084) | brim & (radius < .160), 2, tone)
        tone = np.where(brim & (radius > .212), 4, tone)
        # Rust creeps out from the band and in from the brim's edge, the same on both sides.
        uneven = np.modf(np.abs(np.sin(np.floor(turn / np.pi * 20) * 12.9898) * 43758.5453))[0]
        rust = dome & (height < .082 + .046 * uneven) | brim & ((radius > .206 - .026 * uneven) | (radius < .154 + .016 * uneven))
        tone = np.where(rust, tone + 4, tone)
        # Where the two halves meet, from front to back: a thin raised strip with a dark line along it.
        seam = across * DENSITY
        rivet = lambda level: np.abs(height - level) * DENSITY < 1.05
        tone = np.where(dome & (seam < 2.05), 1, tone)
        tone = np.where(dome & (seam < 1.05), 4, tone)
        tone = np.where(dome & (seam > 3) & (seam < 5) & (rivet(.100) | rivet(.150)), 5, tone)
        # The band, with a rivet in the middle of every side.
        side = np.pi / (sides // 2)
        tone = np.where(band, 2 + (height > .061), tone)
        tone = np.where(band & (np.abs(np.mod(turn / side, 1) - .5) * side * radius * DENSITY < 1.05) & rivet(.061), 5, tone)
        # The inside, and the shade under the brim.
        tone = np.where((out < 0) | (n[:, 2] < -.3), 0 + (radius > .150), tone)
        return np.where(strap[:, None], dye(LEATHER, 2 + (p[:, 1] > hinge.y)), dye(STEEL, tone))

    return [Vector(s) for s in spots], polygons, paint, [i >= helm for i in range(len(polygons))], None, None, hinge


def sallet():
    """A knight's closed helmet: a skull with a comb, a pointed visor under a slit for his eyes, a tail of plates over
    his nape, and a chin plate with two more down his throat. All of it turns with the head."""
    cloth = Cloth()
    LINING, STRAP, SKULL, TAIL, TAIL_END, BROW, VISOR, CHIN, THROAT, THROAT_END = range(10)
    HEAD, core = {"head": 1}, lambda at: Vector((0, .010, min(max(at.z, 1.60), 1.76)))
    around = lambda at: Vector((0, .010, at.z))

    def row(turns, wide, front, heights, point=0.0, back=0.0):
        """Round the head, by degrees from the front. point: how much further out the middle of the front is."""
        result = []
        for turn, z in zip(turns, heights):
            s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
            result.append(Vector((0 if turn in (0, 180) else s * wide, .008 + c * (front if c > 0 else back) + (point if turn == 0 else 0), z)))
        return result

    turns = (0, 30, 60, 90, 120, 150, 180)
    level = lambda z: [z] * len(turns)
    rows = [row(turns, .113, .130, (1.708, 1.708, 1.696, 1.650, 1.636, 1.630, 1.628), .003, .136),
            row(turns, .112, .124, level(1.758), .004, .139), row(turns, .094, .096, level(1.806), .006, .114), row(turns, .054, .046, level(1.838), .008, .068)]
    rows.append([Vector((0, y, z)) for y, z in ((.050, 1.846), (.034, 1.851), (.016, 1.854), (-.006, 1.855), (-.026, 1.853), (-.044, 1.849), (-.058, 1.844))])
    cloth.plate("skull", rows, HEAD, SKULL, core, lining=LINING, rims=(0,))
    behind = (86, 118, 149, 180)
    cloth.plate("tail", [row(behind, .108, .130, (1.668, 1.660, 1.656, 1.654), back=.133), row(behind, .117, .130, (1.622, 1.612, 1.606, 1.603), back=.166)], HEAD, TAIL, around, lining=LINING)
    cloth.plate("end", [row(behind, .110, .130, (1.634, 1.626, 1.620, 1.617), back=.150), row(behind, .124, .130, (1.596, 1.586, 1.580, 1.574), back=.202)], HEAD, TAIL_END, around, lining=LINING)
    # The visor: a band over his brow and the plate below the slit, both on the pivots at his temples.
    ahead = (0, 25, 50, 73, 97)
    cloth.plate("brow", [row(ahead, .121, .142, (1.702, 1.701, 1.698, 1.694, 1.692), .008), row(ahead, .119, .140, (1.736, 1.735, 1.732, 1.728, 1.722), .008)], HEAD, BROW, around)
    cloth.plate("visor", [row(ahead, .122, .146, (1.674, 1.676, 1.682, 1.698, 1.714), .012), row(ahead, .126, .154, (1.640, 1.643, 1.650, 1.662, 1.684), .034),
                          row(ahead, .117, .140, (1.596, 1.602, 1.614, 1.632, 1.654), .010)], HEAD, VISOR, around, lining=LINING)
    # The chin and throat. Each plate hangs over the next one, and ends a little further forward.
    for title, stuff, high, low, last, sizes in (("chin", CHIN, 1.624, 1.558, 104, ((.106, .128, .004), (.111, .137, .010))),
                                                 ("throat", THROAT, 1.570, 1.526, 97, ((.106, .131, .008), (.116, .134, .010))),
                                                 ("lowest", THROAT_END, 1.538, 1.494, 88, ((.111, .128, .008), (.125, .142, .014)))):
        upper, lower = (0, 25, 50, 75, last), (0, 25, 50, 75, last - 10)
        cloth.plate(title, [row(upper, sizes[0][0], sizes[0][1], [high + rise * (title == "chin") for rise in (0, .002, .010, .028, .048)], sizes[0][2]), row(lower, sizes[1][0], sizes[1][1], [low - .008, low, low + .004, low + .008, low + .010], sizes[1][2])],
                    HEAD, stuff, around, lining=LINING)
    # A strap round the back of his neck holds that on.
    nape = (92, 122, 151, 180)
    cloth.plate("strap", [row(nape, .103, .130, [z] * 4, back=.112) for z in (1.582, 1.562)], HEAD, STRAP, around, lining=STRAP, thick=.004)
    cloth.mirror()

    rivets = [(.121, .000, 1.704, .009), (.114, -.062, 1.634, .006), (.060, -.112, 1.632, .006), (.110, .012, 1.590, .006), (.110, .016, 1.546, .006), (.116, .022, 1.514, .006)]

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        face = np.argmax(np.abs(n), axis=1)
        u, v = (np.floor(np.where(face == k, a, b) * DENSITY + .5) for k, a, b in ((0, forward, side), (2, forward, z)))
        chance = np.modf(np.abs(np.sin(np.floor(u / 4) * 12.9898 + np.floor(v / 4) * 78.233) * 43758.5453))[0]
        q, result = np.stack([side, forward, z], 1), dye(PLATE, np.zeros(len(p)))
        for own, lines in cloth.edges.items():
            far = plate_edge(q, lines)
            tone = np.where(n[:, 2] > .45, 3, np.where(n[:, 2] < -.15, 1, 2))
            tone = np.where((chance > .94) & (np.mod(u + v, 4) == 0), tone - 1, tone)
            tone = np.where((own in (SKULL, VISOR)) & (side < .005), 4, tone)  # The comb, and the visor's keel.
            tone = np.where((own in (SKULL, VISOR)) & (far > .008) & (far < .016), 1, np.where(far <= .008, 4, tone))
            for x, y, height, wide in rivets:
                gap = np.linalg.norm((q - np.array((x, y, height))) * (.5, 1, 1), axis=1)
                tone = np.where(gap < wide * 1.7, 1, tone)
                tone = np.where(gap < wide, 5, tone)
            result = np.where((stuff == own)[:, None], dye(LEATHER, 1 + (far > .006)) if own == STRAP else dye(PLATE, tone), result)
        return result

    points, polygons, painted, second, *_ = cloth.result(paint)
    return points, polygons, painted, second, None, None, None, None, False


if __name__ == "__main__":
    for name in sys.argv[1:] or ["shaved", "buzz_cut", "linen_pants", "linen_shirt", "bucket", "pot", "monk_cut", "shaggy_hair", "kettle_helm", "sallet", "wolf_cut", "cargo_pants", "compression_shirt", "chainmail", "short_beard", "van_dyke", "long_beard", "warrior_cut", "stubble", "bandana"]:
        build(name, *globals()[name]())
