"""Дух леса (одичавший дух) по листам Concepts/Characters (A, B) — сборка в открытом Blender.

    python -I Tools/Blender/bl.py -c "import sys; sys.path.insert(0, r'C:/Unity_Projects/StealthCastle/Tools/Blender'); import importlib, spirit_kit; importlib.reload(spirit_kit); result = spirit_kit.setup()"   # один раз: новый файл
    ... result = spirit_kit.build(); spirit_kit.export()

Тело — не меш манекена, а деревянные сегменты вдоль костей скелета UAL (того же, что у героини и стражей):
кривые, с бороздами коры, каждый сегмент жёстко на своей кости — двигается как ожившая коряга.
Голова — вытянутый череп с тёмными глазницами и бледными зрачками, ветвистые рога; мох на плечах; длинные пальцы.
Скелет манекена (рост 1,8 м); в Unity дух масштабируется до ~2,4 м.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

GEN = "SpiritGen"
ARM = "Armature"
MANNEQUIN_FBX = r"C:/Unity_Projects/StealthCastle/Assets/ThirdParty/Quaternius/UniversalAnimationLibrary/Mannequin_F.fbx"
BLEND_PATH = r"C:/Unity_Projects/StealthCastle/ArtSource/Characters/Spirit/spirit.blend"
EXPORT_PATH = r"C:/Unity_Projects/StealthCastle/Assets/Art/Characters/Spirit/Spirit_Forest.fbx"

COLORS = {
    "Bark": (0.20, 0.15, 0.10),
    "BarkLight": (0.32, 0.26, 0.18),
    "Moss": (0.27, 0.36, 0.13),
    "EyeSocket": (0.03, 0.03, 0.03),
    "Eye": (0.80, 0.86, 0.78),
    "Antler": (0.28, 0.22, 0.16),
}

# Сегменты: кость → (радиус у начала, радиус у конца, материал, удлинение к концу)
LIMBS = {
    "pelvis": (0.11, 0.10, "Bark", 1.0), "spine_01": (0.095, 0.11, "Bark", 1.0),
    "spine_02": (0.12, 0.145, "Bark", 1.0), "spine_03": (0.15, 0.09, "Bark", 1.0),
    "neck_01": (0.055, 0.05, "Bark", 1.2),
    "clavicle_l": (0.055, 0.06, "Bark", 1.0), "clavicle_r": (0.055, 0.06, "Bark", 1.0),
    "upperarm_l": (0.06, 0.045, "Bark", 1.05), "upperarm_r": (0.06, 0.045, "Bark", 1.05),
    "lowerarm_l": (0.048, 0.036, "Bark", 1.1), "lowerarm_r": (0.048, 0.036, "Bark", 1.1),
    "hand_l": (0.04, 0.03, "Bark", 1.0), "hand_r": (0.04, 0.03, "Bark", 1.0),
    "thigh_l": (0.08, 0.055, "Bark", 1.0), "thigh_r": (0.08, 0.055, "Bark", 1.0),
    "calf_l": (0.058, 0.04, "Bark", 1.05), "calf_r": (0.058, 0.04, "Bark", 1.05),
    "foot_l": (0.042, 0.032, "Bark", 1.0), "foot_r": (0.042, 0.032, "Bark", 1.0),
    "ball_l": (0.03, 0.008, "BarkLight", 1.8), "ball_r": (0.03, 0.008, "BarkLight", 1.8),
}
FINGERS = ("index", "middle", "ring", "pinky", "thumb")


def material(name):
    mat = bpy.data.materials.get("S_" + name) or bpy.data.materials.new("S_" + name)
    color = COLORS[name]
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.95
    return mat


def setup():
    """Новый файл: очистить сцену, импортировать манекен (скелет), спрятать его меш, сохранить как spirit.blend"""
    import os
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.import_scene.fbx(filepath=MANNEQUIN_FBX)
    body = bpy.data.objects.get("Mannequin_F")
    if body is not None:
        body.name = "Mannequin_Ref"
        body.hide_render = True
        body.hide_set(True)
    os.makedirs(os.path.dirname(BLEND_PATH), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    return {"saved": bpy.data.filepath, "objects": [o.name for o in bpy.data.objects]}


def _collection():
    col = bpy.data.collections.get(GEN)
    if col is None:
        col = bpy.data.collections.new(GEN)
        bpy.context.scene.collection.children.link(col)
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    return col


def _bark_segment(bm, a, b, r0, r1, rng, rings=6, sides=8, groove=0.28):
    """Кривая ветка от a до b: кольца с бороздами (шум по радиусу) и лёгким изгибом"""
    axis = (b - a)
    length = axis.length
    d = axis.normalized()
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    u = d.cross(ref).normalized()
    v = d.cross(u).normalized()
    bend = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0.0)) * length * 0.06
    phase = [rng.uniform(0, 1) for _ in range(sides)]
    grid = []
    for i in range(rings + 1):
        t = i / rings
        center = a + axis * t + (u * bend.x + v * bend.y) * math.sin(math.pi * t)
        r = r0 + (r1 - r0) * t
        row = []
        for k in range(sides):
            ang = 2 * math.pi * k / sides + t * 0.6  # Лёгкая закрутка волокон
            rr = r * (1.0 - groove * (0.5 + 0.5 * math.sin(phase[k] * 6.28 + t * 3.0)) * (k % 2))
            row.append(bm.verts.new(center + (u * math.cos(ang) + v * math.sin(ang)) * rr))
        grid.append(row)
    for i in range(rings):
        for k in range(sides):
            bm.faces.new((grid[i][k], grid[i][(k + 1) % sides], grid[i + 1][(k + 1) % sides], grid[i + 1][k]))
    bm.faces.new(list(reversed(grid[0])))
    bm.faces.new(grid[-1])
    return [vv for row in grid for vv in row]


def _blob(bm, center, radii, rng, segs=10, rough=0.25):
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    verts = res["verts"]
    for vv in verts:
        n = vv.co.normalized()
        k = 1.0 + rough * rng.uniform(-1, 1)
        vv.co = center + Vector((n.x * radii[0], n.y * radii[1], n.z * radii[2])) * k
    return verts


class _Part:
    """Меш-кусок: bmesh + диапазоны вершин → кость (жёстко) + материал.
    Диапазоны по индексам, а не ссылки на вершины: bmesh.ops.create_icosphere сбрасывает прежние ссылки"""
    def __init__(self, name, mat):
        self.name = name
        self.mat = mat
        self.bm = bmesh.new()
        self.ranges = []
        self.count = 0

    def add(self, _verts, bone):
        n = len(self.bm.verts)
        self.ranges.append((self.count, n, bone))
        self.count = n


def build(seed=7):
    rng = random.Random(seed)
    arm = bpy.data.objects[ARM]
    W = arm.matrix_world
    bones = arm.data.bones

    def head(n):
        return W @ bones[n].head_local

    def tail(n):
        return W @ bones[n].tail_local

    col = _collection()
    bark = _Part("Spirit_Bark", "Bark")
    light = _Part("Spirit_BarkLight", "BarkLight")
    moss = _Part("Spirit_Moss", "Moss")
    sockets = _Part("Spirit_Sockets", "EyeSocket")
    eyes = _Part("Spirit_Eyes", "Eye")
    antler = _Part("Spirit_Antlers", "Antler")
    parts = {"Bark": bark, "BarkLight": light}

    # Конечности и туловище
    for bone, (r0, r1, mat, stretch) in LIMBS.items():
        a, b = head(bone), tail(bone)
        a = a - (b - a).normalized() * min(0.04, (b - a).length * 0.2)  # Перекрыть сустав — без щелей
        b = a + (b - a) * stretch
        part = parts[mat]
        part.add(_bark_segment(part.bm, a, b, r0, r1, rng), bone)
    # Пальцы — длинные, тонкие, последний сустав как коготь
    for side in ("l", "r"):
        for f in FINGERS:
            for k, (r0, r1, st) in enumerate([(0.014, 0.011, 1.5), (0.011, 0.008, 1.6), (0.008, 0.002, 2.4)], start=1):
                bone = f"{f}_0{k}_{side}"
                if bone not in bones:
                    continue
                a, b = head(bone), tail(bone)
                light.add(_bark_segment(light.bm, a, a + (b - a) * st, r0, r1, rng, rings=3, sides=6, groove=0.15), bone)
    # Рёбра-сучья на груди: пара изогнутых веток вокруг spine_02/03
    for side in (-1, 1):
        for z, bone in ((1.22, "spine_02"), (1.30, "spine_03")):
            a = Vector((0.0, 0.07, z))
            b = Vector((side * 0.11, 0.03, z - 0.06))
            bark.add(_bark_segment(bark.bm, a, b, 0.018, 0.008, rng, rings=3, sides=6), bone)

    # Сучья: на плечах и предплечьях — короткие острые ветки наружу-вверх
    for side, s_name in ((-1, "l"), (1, "r")):
        for bone, count, out, up in ((f"clavicle_{s_name}", 3, 0.10, 0.12), (f"upperarm_{s_name}", 2, 0.05, 0.10), (f"lowerarm_{s_name}", 2, 0.04, 0.08)):
            a0, b0 = head(bone), tail(bone)
            for k in range(count):
                t = (k + 0.5) / count
                a = a0 + (b0 - a0) * t
                b = a + Vector((side * out * rng.uniform(0.6, 1.2), rng.uniform(-0.06, 0.02), up * rng.uniform(0.7, 1.3)))
                bark.add(_bark_segment(bark.bm, a, b, 0.016, 0.003, rng, rings=2, sides=5, groove=0.1), bone)

    # Голова: вытянутый череп, подбородок вниз; глазницы и зрачки (лицом в +Y)
    hb, ht = head("Head"), tail("Head")
    skull_c = hb + Vector((0.0, 0.015, 0.11))
    bark.add(_blob(bark.bm, skull_c, (0.075, 0.085, 0.13), rng, rough=0.08), "Head")
    jaw_c = hb + Vector((0.0, 0.05, 0.0))
    bark.add(_blob(bark.bm, jaw_c, (0.045, 0.05, 0.06), rng, rough=0.1), "Head")
    for side in (-1, 1):
        sc = hb + Vector((side * 0.032, 0.083, 0.12))
        sockets.add(_blob(sockets.bm, sc, (0.024, 0.012, 0.03), rng, rough=0.05), "Head")
        eyes.add(_blob(eyes.bm, sc + Vector((0.0, 0.006, -0.004)), (0.008, 0.006, 0.009), rng, rough=0.0), "Head")

    # Рога: от висков вверх-наружу, по 3 отростка
    for side in (-1, 1):
        base = hb + Vector((side * 0.05, -0.01, 0.2))
        main_pts = [base]
        p = base
        for k in range(4):
            p = p + Vector((side * 0.075, -0.02, 0.09 - k * 0.008))
            main_pts.append(p)
        for a, b in zip(main_pts, main_pts[1:]):
            antler.add(_bark_segment(antler.bm, a, b, 0.022, 0.015, rng, rings=2, sides=6, groove=0.1), "Head")
        for k in (1, 2, 3):
            a = main_pts[k]
            b = a + Vector((side * 0.025 * rng.uniform(0.5, 1.5), rng.uniform(-0.04, 0.03), 0.11 + 0.025 * k))
            antler.add(_bark_segment(antler.bm, a, b, 0.014, 0.004, rng, rings=2, sides=5, groove=0.1), "Head")

    # Мох: комья на плечах и спине
    for c, bone in [((-0.13, -0.01, 1.47), "clavicle_l"), ((0.13, -0.01, 1.47), "clavicle_r"), ((-0.06, -0.06, 1.42), "spine_03"),
                    ((0.07, -0.07, 1.38), "spine_03"), ((0.0, -0.08, 1.30), "spine_02"), ((-0.10, 0.04, 1.40), "spine_03")]:
        moss.add(_blob(moss.bm, Vector(c), (0.10, 0.08, 0.065), rng, rough=0.35), bone)

    objs = []
    for part in (bark, light, moss, sockets, eyes, antler):
        mesh = bpy.data.meshes.get(part.name)
        if mesh is not None:
            bpy.data.meshes.remove(mesh)
        bone_of = [(i, bone) for start, end, bone in part.ranges for i in range(start, end)]
        mesh = bpy.data.meshes.new(part.name)
        part.bm.to_mesh(mesh)
        part.bm.free()
        for poly in mesh.polygons:
            poly.use_smooth = part.mat not in ("Bark", "BarkLight", "Antler")
        mesh.materials.append(material(part.mat))
        obj = bpy.data.objects.new(part.name, mesh)
        col.objects.link(obj)
        groups = {}
        for i, bone in bone_of:
            g = groups.get(bone) or obj.vertex_groups.new(name=bone)
            groups[bone] = g
            g.add([i], 1.0, "REPLACE")
        obj.parent = arm
        obj.matrix_parent_inverse = arm.matrix_world.inverted()
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm
        objs.append(obj.name)
    return {"parts": objs}


def export(path=EXPORT_PATH):
    """Все части одним мешем + скелет → FBX (как у героини)"""
    import os
    arm = bpy.data.objects[ARM]
    parts = list(bpy.data.collections[GEN].objects)
    scene_col = bpy.context.scene.collection
    dups = []
    for obj in parts:
        dup = obj.copy()
        dup.data = obj.data.copy()
        scene_col.objects.link(dup)
        for m in list(dup.modifiers):
            dup.modifiers.remove(m)
        dups.append(dup)
    main = dups[0]
    with bpy.context.temp_override(active_object=main, selected_editable_objects=dups, object=main):
        bpy.ops.object.join()
    main.name = "Spirit"
    main.data.name = "Spirit"
    mod = main.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    arm.select_set(True)
    main.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"},
        use_mesh_modifiers=True, add_leaf_bones=False, bake_anim=False,
        mesh_smooth_type="FACE", apply_scale_options="FBX_SCALE_ALL",
    )
    info = {"path": path, "verts": len(main.data.vertices), "materials": [m.name for m in main.data.materials]}
    bpy.data.objects.remove(main, do_unlink=True)
    return info
