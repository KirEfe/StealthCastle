"""Героиня-ведьма (болванка) по листу Concepts/Characters/sheet_B_tpose_grey.jpg — сборка в открытом Blender.

Запуск (через расширение Blender Lab «MCP», клиент Tools/Blender/bl.py):
    python -I Tools/Blender/bl.py -c "import sys; sys.path.insert(0, r'C:/Unity_Projects/StealthCastle/Tools/Blender'); import importlib, heroine_kit; importlib.reload(heroine_kit); result = heroine_kit.build()"

Пересобирает всё с нуля: тело — копия исходного меша манекена Quaternius (Mannequin_F, скелет UAL, смотрит в +Y)
с увеличенной головой (пропорция ~1 к 6, решение автора 2026-11-19); одежда — объекты в коллекции HeroineGen.
Привязка к скелету и экспорт — следующий этап.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

GEN = "HeroineGen"
BODY = "Mannequin_F"
ORIG_DATA = "Mannequin_F_orig"
ARM = "Armature"

HEAD_SCALE = 1.24          # 0,25 м → 0,31 м: 1 к 6
HEAD_PIVOT_Z = 1.56        # Низ головы (шея) — центр увеличения

# Палитра листа B
COLORS = {
    "Hat": (0.13, 0.20, 0.19),
    "HatBand": (0.33, 0.48, 0.20),
    "Cloak": (0.11, 0.25, 0.24),
    "Shirt": (0.24, 0.31, 0.22),
    "Skirt": (0.33, 0.18, 0.29),
    "Belt": (0.62, 0.38, 0.14),
    "Satchel": (0.80, 0.50, 0.16),
    "Boots": (0.30, 0.22, 0.16),
    "Legs": (0.19, 0.23, 0.15),
    "Skin": (0.85, 0.68, 0.58),
    "Hair": (0.33, 0.22, 0.14),
    "BroomStick": (0.42, 0.30, 0.18),
    "Bristles": (0.66, 0.52, 0.28),
}


# --- Общее ------------------------------------------------------------------------------

def material(name):
    mat = bpy.data.materials.get("H_" + name) or bpy.data.materials.new("H_" + name)
    color = COLORS[name]
    mat.diffuse_color = (*color, 1.0)  # Цвет для Workbench
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.9
    return mat


def collection():
    col = bpy.data.collections.get(GEN)
    if col is None:
        col = bpy.data.collections.new(GEN)
        bpy.context.scene.collection.children.link(col)
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    return col


def new_object(name, bm, mat_name, col, smooth=True):
    mesh = bpy.data.meshes.get(name)
    if mesh is not None:
        bpy.data.meshes.remove(mesh)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = smooth
    mesh.materials.append(material(mat_name))
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def solidify(obj, thickness):
    mod = obj.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = 0.0
    return mod


def ring_mesh(rings, segments=24, cap_bottom=False, cap_top=False, arc=None):
    """Тело вращения из колец: rings = [(центр Vector, радиус X, радиус Y)], снизу вверх.
    arc = (начало, конец) в радианах — незамкнутая оболочка (плащ), иначе замкнутая труба"""
    bm = bmesh.new()
    closed = arc is None
    a0, a1 = arc if arc else (0.0, 2 * math.pi)
    count = segments if closed else segments + 1
    grid = []
    for center, rx, ry in rings:
        row = []
        for i in range(count):
            t = a0 + (a1 - a0) * i / segments
            row.append(bm.verts.new(center + Vector((math.sin(t) * rx, math.cos(t) * ry, 0.0))))
        grid.append(row)
    for r in range(len(grid) - 1):
        for i in range(segments):
            j = (i + 1) % count if closed else i + 1
            bm.faces.new((grid[r][i], grid[r][j], grid[r + 1][j], grid[r + 1][i]))
    if cap_bottom and closed:
        bm.faces.new(list(reversed(grid[0])))
    if cap_top and closed:
        bm.faces.new(grid[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# --- Тело ----------------------------------------------------------------------------------

def body():
    """Свежая копия меша манекена: голова ×HEAD_SCALE (по весу группы Head — шея переходит плавно), цвета по зонам"""
    obj = bpy.data.objects[BODY]
    orig = bpy.data.meshes.get(ORIG_DATA)
    if orig is None:
        orig = obj.data.copy()
        orig.name = ORIG_DATA
        orig.use_fake_user = True
    old = obj.data
    obj.data = orig.copy()
    obj.data.name = BODY + "_work"
    if old.users == 0 and old.name != ORIG_DATA:
        bpy.data.meshes.remove(old)

    mw = obj.matrix_world
    inv = mw.inverted()
    head_group = obj.vertex_groups["Head"].index
    neck_group = obj.vertex_groups["neck_01"].index
    pivot = Vector((0.0, 0.0, HEAD_PIVOT_Z))
    top = 0.0
    for v in obj.data.vertices:
        w = 0.0
        for g in v.groups:
            if g.group == head_group:
                w += g.weight
            elif g.group == neck_group:
                w += g.weight * 0.35
        w = min(1.0, w)
        if w <= 0.0:
            continue
        p = mw @ v.co
        p = pivot + (p - pivot) * (1.0 + (HEAD_SCALE - 1.0) * w)
        v.co = inv @ p
        top = max(top, p.z)

    # Цвета по зонам (позже — текстура): голова и кисти — кожа, руки и торс — рубашка, ноги — чулки
    names = ["Skin", "Shirt", "Legs"]
    obj.data.materials.clear()
    for n in names:
        obj.data.materials.append(material(n))
    for poly in obj.data.polygons:
        c = mw @ poly.center
        if c.z > HEAD_PIVOT_Z - 0.02 or abs(c.x) > 0.58:
            poly.material_index = 0
        elif c.z > 0.95:
            poly.material_index = 1
        else:
            poly.material_index = 2
    return top


# --- Одежда --------------------------------------------------------------------------------

def hat(col, head_top):
    """Широкие поля + конус-тулья, конец заломлен назад-вбок, лента"""
    brim_z = head_top - 0.075
    bm = bmesh.new()
    # Поля: диск с лёгким провисом к краю
    rings = []
    for k, (r, dz) in enumerate([(0.12, 0.0), (0.24, -0.01), (0.35, -0.028), (0.41, -0.055)]):
        rings.append((Vector((0.0, 0.0, brim_z + dz)), r, r * 0.97))
    brim = new_object("Hat_Brim", ring_mesh(rings, 40), "Hat", col)
    solidify(brim, 0.012)

    # Тулья: кольца вдоль изогнутой оси — вверх, потом конец назад (-Y) и вбок
    rings = []
    steps = 12
    for i in range(steps + 1):
        t = i / steps
        bend = max(0.0, (t - 0.55) / 0.45)
        center = Vector((0.11 * bend ** 1.5, -0.05 * t - 0.17 * bend ** 1.8, brim_z + 0.42 * t - 0.08 * bend ** 2))
        r = 0.145 * (1.0 - t) ** 0.9 + 0.006
        rings.append((center, r, r))
    crown = new_object("Hat_Crown", ring_mesh(rings, 24, cap_bottom=True, cap_top=True), "Hat", col)

    band_rings = [(Vector((0.0, -0.004, brim_z + 0.005)), 0.148, 0.148), (Vector((0.0, -0.01, brim_z + 0.07)), 0.128, 0.128)]
    band = new_object("Hat_Band", ring_mesh(band_rings, 24), "HatBand", col)
    solidify(band, 0.01)
    return [brim, crown, band]


def hair(col, head_top):
    """Каре до подбородка: смятая сфера вокруг головы, срезанная спереди-снизу (лицо открыто)"""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=1.0)
    center = Vector((0.0, -0.015, head_top - 0.165))
    for v in bm.verts:
        x, y, z = v.co
        v.co = center + Vector((x * 0.155, y * 0.15, z * 0.19))
    face_cut = [f for f in bm.faces if f.calc_center_median().y > center.y + 0.02 and abs(f.calc_center_median().x) < 0.085 and f.calc_center_median().z < center.z + 0.07]
    bottom_cut = [f for f in bm.faces if f.calc_center_median().z < center.z - 0.12]
    bmesh.ops.delete(bm, geom=list(set(face_cut + bottom_cut)), context="FACES")
    obj = new_object("Hair", bm, "Hair", col)
    solidify(obj, 0.012)
    return obj


def capelet(col):
    """Короткая пелерина: от шеи до груди, расширяется к низу; капюшон сзади"""
    rings = [
        (Vector((0.0, -0.01, 1.53)), 0.075, 0.07),
        (Vector((0.0, -0.01, 1.48)), 0.15, 0.11),
        (Vector((0.0, 0.0, 1.42)), 0.21, 0.165),
        (Vector((0.0, 0.005, 1.33)), 0.23, 0.185),
        (Vector((0.0, 0.005, 1.25)), 0.235, 0.19),
    ]
    rings.reverse()
    cape = new_object("Capelet", ring_mesh(rings, 32), "Cloak", col)
    solidify(cape, 0.015)
    hood_rings = [(Vector((0.0, -0.10, z)), rx, ry) for z, rx, ry in [(1.44, 0.11, 0.05), (1.50, 0.12, 0.06), (1.56, 0.10, 0.05), (1.60, 0.05, 0.03)]]
    hood = new_object("Hood", ring_mesh(hood_rings, 16, cap_top=True), "Cloak", col)
    return [cape, hood]


def cloak(col):
    """Длинный плащ за спиной: незамкнутая оболочка (открыта спереди), от плеч до ~0,4 м"""
    rings = []
    for z, r in [(0.40, 0.44), (0.70, 0.37), (1.00, 0.30), (1.25, 0.24), (1.43, 0.16)]:
        rings.append((Vector((0.0, -0.03, z)), r, r * 0.72))
    obj = new_object("Cloak", ring_mesh(rings, 28, arc=(math.radians(110), math.radians(250))), "Cloak", col)
    solidify(obj, 0.012)
    return obj


def skirt(col):
    rings = [(Vector((0.0, 0.0, z)), rx, ry) for z, rx, ry in [(0.44, 0.31, 0.27), (0.70, 0.25, 0.21), (0.92, 0.17, 0.14), (1.02, 0.145, 0.12)]]
    obj = new_object("Skirt", ring_mesh(rings, 32), "Skirt", col)
    solidify(obj, 0.012)
    return obj


def belt(col):
    rings = [(Vector((0.0, 0.0, 0.985)), 0.158, 0.132), (Vector((0.0, 0.0, 1.03)), 0.152, 0.126)]
    band = new_object("Belt", ring_mesh(rings, 32), "Belt", col)
    solidify(band, 0.012)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.11, v.co.y * 0.05, v.co.z * 0.10)) + Vector((-0.12, 0.10, 0.94))
    satchel = new_object("Satchel", bm, "Satchel", col, smooth=False)
    bev = satchel.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.012
    bev.segments = 2
    return [band, satchel]


def boots(col):
    objs = []
    for side, x in (("L", -0.089), ("R", 0.089)):
        rings = [(Vector((x, 0.0, z)), r, r) for z, r in [(0.10, 0.068), (0.20, 0.064), (0.30, 0.066)]]
        shaft = new_object("Boot_" + side, ring_mesh(rings, 16, cap_top=False), "Boots", col)
        solidify(shaft, 0.01)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * 0.11, v.co.y * 0.27, v.co.z * 0.11)) + Vector((x, 0.045, 0.055))
        foot = new_object("BootFoot_" + side, bm, "Boots", col, smooth=False)
        bev = foot.modifiers.new("Bevel", "BEVEL")
        bev.width = 0.035
        bev.segments = 3
        objs += [shaft, foot]
    return objs


def broom(col):
    """Метла наискосок за спиной"""
    tilt = Matrix.Rotation(math.radians(28), 4, "Y")
    base = Vector((0.0, -0.22, 0.95))
    stick_rings = [(Vector((0.0, 0.0, z)), 0.018, 0.018) for z in (-0.55, 0.62)]
    stick = new_object("Broom_Stick", ring_mesh(stick_rings, 10, cap_bottom=True, cap_top=True), "BroomStick", col)
    bristle_rings = [(Vector((0.0, 0.0, z)), r, r * 0.8) for z, r in [(-0.95, 0.09), (-0.75, 0.07), (-0.55, 0.03)]]
    bristles = new_object("Broom_Bristles", ring_mesh(bristle_rings, 16, cap_bottom=True), "Bristles", col)
    for obj in (stick, bristles):
        obj.matrix_world = Matrix.Translation(base) @ tilt
    return [stick, bristles]


def build():
    col = collection()
    head_top = body()
    parts = hat(col, head_top) + [hair(col, head_top)] + capelet(col) + [cloak(col), skirt(col)] + belt(col) + boots(col) + broom(col)
    return {"head_top": round(head_top, 3), "parts": [p.name for p in parts]}


# --- Снимки ------------------------------------------------------------------------------------

def snap_game(path, distance=22.0, pitch=50.0, yaw=45.0, fov=60.0, res=(900, 600)):
    """Вид как в игре: перспектива, наклон ~50°, героиня маленькая (проверка читаемости силуэта)"""
    scene = bpy.context.scene
    snap_setup(scene, res)
    cam_data = bpy.data.cameras.get("GameCam") or bpy.data.cameras.new("GameCam")
    cam_data.type = "PERSP"
    cam_data.angle = math.radians(fov)
    cam = bpy.data.objects.get("GameCam") or bpy.data.objects.new("GameCam", cam_data)
    if cam.name not in scene.collection.objects:
        scene.collection.objects.link(cam)
    p, y = math.radians(pitch), math.radians(yaw)
    target = Vector((0.0, 0.0, 0.9))
    offset = Vector((-math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p))) * distance
    cam.location = target + offset
    cam.rotation_euler = (offset * -1).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def snap_setup(scene, res):
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "MATERIAL"
    shading.show_object_outline = True
    shading.object_outline_color = (0.05, 0.05, 0.06)
    shading.background_type = "WORLD"
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.film_transparent = False
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.color = (0.82, 0.82, 0.82)


def snap(path_prefix, views=("front", "side", "back"), height=2.2, res=(700, 900)):
    """Ортографические снимки Workbench (цвета материалов, контур) спереди / сбоку / сзади"""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "MATERIAL"
    shading.show_object_outline = True
    shading.object_outline_color = (0.05, 0.05, 0.06)
    shading.background_type = "WORLD"
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.film_transparent = False
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.color = (0.82, 0.82, 0.82)

    cam_data = bpy.data.cameras.get("SnapCam") or bpy.data.cameras.new("SnapCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = height * res[1] / res[0] if res[1] > res[0] else height
    cam = bpy.data.objects.get("SnapCam") or bpy.data.objects.new("SnapCam", cam_data)
    if cam.name not in scene.collection.objects:
        scene.collection.objects.link(cam)
    scene.camera = cam
    poses = {
        "front": ((0.0, 6.0, 1.0), (math.radians(90), 0.0, math.radians(180))),
        "back": ((0.0, -6.0, 1.0), (math.radians(90), 0.0, 0.0)),
        "side": ((-6.0, 0.0, 1.0), (math.radians(90), 0.0, math.radians(-90))),
    }
    cam_data.ortho_scale = height
    scene.render.resolution_x, scene.render.resolution_y = res
    out = []
    for view in views:
        loc, rot = poses[view]
        cam.location = loc
        cam.rotation_euler = rot
        scene.render.filepath = f"{path_prefix}_{view}.png"
        bpy.ops.render.render(write_still=True)
        out.append(scene.render.filepath)
    return out


# --- Привязка к скелету ----------------------------------------------------------------------

# Жёстко к одной кости
RIGID = {
    "Hat_Brim": "Head", "Hat_Crown": "Head", "Hat_Band": "Head", "Hair": "Head",
    "Broom_Stick": "spine_03", "Broom_Bristles": "spine_03", "Satchel": "pelvis",
}


def _body_kd():
    body = bpy.data.objects[BODY]
    mw = body.matrix_world
    verts = body.data.vertices
    kd = KDTree(len(verts))
    for i, v in enumerate(verts):
        kd.insert(mw @ v.co, i)
    kd.balance()
    names = {g.index: g.name for g in body.vertex_groups}
    return kd, verts, names


def _set_weights(obj, per_vertex):
    """per_vertex: список словарей {кость: вес}; нормирует, оставляет 4 сильнейших"""
    obj.vertex_groups.clear()
    groups = {}
    for i, weights in enumerate(per_vertex):
        top = sorted(weights.items(), key=lambda kv: -kv[1])[:4]
        total = sum(w for _, w in top) or 1.0
        for bone, w in top:
            if w <= 0.0:
                continue
            g = groups.get(bone) or obj.vertex_groups.new(name=bone)
            groups[bone] = g
            g.add([i], w / total, "REPLACE")


def _transfer(obj, kd, verts, names):
    """Веса тела: 4 ближайшие вершины, вес по обратному расстоянию"""
    mw = obj.matrix_world
    out = []
    for v in obj.data.vertices:
        acc = {}
        for co, idx, dist in kd.find_n(mw @ v.co, 4):
            k = 1.0 / max(dist, 1e-4)
            for g in verts[idx].groups:
                bone = names[g.group]
                acc[bone] = acc.get(bone, 0.0) + g.weight * k
        out.append(acc)
    return out


def _lower_garment(obj, top_bone_heights, leg_share):
    """Юбка и плащ: верх за спину/таз по высоте, низ частично за бёдра (без разрыва между ногами)"""
    mw = obj.matrix_world
    out = []
    for v in obj.data.vertices:
        p = mw @ v.co
        acc = {}
        # Вертикальная цепочка: (кость, высота) снизу вверх — линейно между соседними
        chain = top_bone_heights
        if p.z <= chain[0][1]:
            acc[chain[0][0]] = 1.0
        elif p.z >= chain[-1][1]:
            acc[chain[-1][0]] = 1.0
        else:
            for (b0, z0), (b1, z1) in zip(chain, chain[1:]):
                if z0 <= p.z <= z1:
                    t = (p.z - z0) / (z1 - z0)
                    acc[b0] = acc.get(b0, 0.0) + 1.0 - t
                    acc[b1] = acc.get(b1, 0.0) + t
        # Бёдра: тем сильнее, чем ниже таза; сторона — по X (левая нога в -X)
        down = max(0.0, min(1.0, (0.92 - p.z) / 0.5)) * leg_share
        if down > 0.0:
            right = max(0.0, min(1.0, 0.5 + p.x / 0.2))
            for b in list(acc):
                acc[b] *= 1.0 - down
            acc["thigh_r"] = acc.get("thigh_r", 0.0) + down * right
            acc["thigh_l"] = acc.get("thigh_l", 0.0) + down * (1.0 - right)
        out.append(acc)
    return out


def rig():
    arm = bpy.data.objects[ARM]
    kd, verts, names = _body_kd()
    col = bpy.data.collections[GEN]
    report = {}
    for obj in col.objects:
        if obj.name in RIGID:
            weights = [{RIGID[obj.name]: 1.0} for _ in obj.data.vertices]
        elif obj.name == "Skirt":
            weights = _lower_garment(obj, [("pelvis", 0.9), ("spine_01", 1.05)], 0.6)
        elif obj.name == "Cloak":
            weights = _lower_garment(obj, [("pelvis", 0.9), ("spine_01", 1.05), ("spine_02", 1.2), ("spine_03", 1.38)], 0.3)
        else:
            weights = _transfer(obj, kd, verts, names)
        _set_weights(obj, weights)
        world = obj.matrix_world.copy()
        obj.parent = arm
        obj.matrix_world = world
        for m in [m for m in obj.modifiers if m.type == "ARMATURE"]:
            obj.modifiers.remove(m)
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm
        report[obj.name] = sorted(g.name for g in obj.vertex_groups)[:6]
    return report


# --- Тестовая поза --------------------------------------------------------------------------

def _rotate_bone(arm, bone, axis, degrees):
    """Повернуть кость вокруг мировой оси через её начало (поза, не покой)"""
    pb = arm.pose.bones[bone]
    bpy.context.view_layer.update()
    head = arm.matrix_world @ pb.head
    rot = Matrix.Translation(head) @ Matrix.Rotation(math.radians(degrees), 4, axis) @ Matrix.Translation(-head)
    world = arm.matrix_world @ pb.matrix
    pb.matrix = arm.matrix_world.inverted() @ rot @ world
    bpy.context.view_layer.update()


def pose_test(on=True):
    """Руки вниз, шаг левой вперёд — проверить, как одежда тянется за скелетом"""
    arm = bpy.data.objects[ARM]
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    if not on:
        return
    _rotate_bone(arm, "upperarm_l", "Y", -72)
    _rotate_bone(arm, "upperarm_r", "Y", 72)
    _rotate_bone(arm, "lowerarm_l", "X", 15)
    _rotate_bone(arm, "lowerarm_r", "X", 15)
    _rotate_bone(arm, "thigh_l", "X", 28)
    _rotate_bone(arm, "calf_l", "X", -25)
    _rotate_bone(arm, "thigh_r", "X", -18)
    _rotate_bone(arm, "spine_02", "Z", 8)
    _rotate_bone(arm, "Head", "Z", -10)


# --- Экспорт ------------------------------------------------------------------------------------

EXPORT_PATH = r"C:/Unity_Projects/StealthCastle/Assets/Art/Characters/Heroine/Heroine_Witch.fbx"


def export(path=EXPORT_PATH):
    """Тело + одежда одним мешем (модификаторы, кроме скелета, применены) + скелет → FBX для Unity (Humanoid)"""
    import os
    pose_test(False)
    arm = bpy.data.objects[ARM]
    body = bpy.data.objects[BODY]
    parts = [body] + list(bpy.data.collections[GEN].objects)
    scene_col = bpy.context.scene.collection
    dups = []
    for obj in parts:
        dup = obj.copy()
        dup.data = obj.data.copy()
        scene_col.objects.link(dup)
        dups.append(dup)
    for dup in dups:
        for m in list(dup.modifiers):
            if m.type == "ARMATURE":
                dup.modifiers.remove(m)
            else:
                with bpy.context.temp_override(object=dup, active_object=dup):
                    bpy.ops.object.modifier_apply(modifier=m.name)
    main = dups[0]
    with bpy.context.temp_override(active_object=main, selected_editable_objects=dups, object=main):
        bpy.ops.object.join()
    main.name = "Heroine"
    main.data.name = "Heroine"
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
    info = {"path": path, "verts": len(main.data.vertices), "materials": [m.name for m in main.data.materials],
            "groups": len(main.vertex_groups)}
    bpy.data.objects.remove(main, do_unlink=True)
    return info
