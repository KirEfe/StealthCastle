"""ЗАГЛУШКА Рябины-призрака (пролог, В14) — ЗАМЕНЕНА моделью v2 (rjabina_v2_build.py); повторно не выгружать (--export пишет в архив). Концепт заглушки (старый, в архиве): Concepts/_OldConcepts/rjabina_v1/rjabina_ghost_v1.jpg. Новый облик — Concepts/Characters/rjabina_v2/ (06_ART §5.3).
Облик сестёр открыт (06_ART §5.3) — это простая фигура в стиле до настоящей модели персонажа.
Крупные формы: длинное платье-колокол (подол волной — растворяется в шейдере Ghost3D), шаль на плечах
с мысом на спине, платок с узлом на затылке, руки сложены у пояса, веточка рябины на шали.
Цвета — цвет вершин (атрибут Col), материал в Unity — StealthCastle/Ghost3D. Лицо в Blender — −Y,
в Unity +Z (вперёд по ходу). Ноги не нужны: призрак плывёт. Все размеры — в P.

Запуск: blender -b --factory-startup --python Tools/Blender/rjabina_ghost.py [-- --export] [-- --render out.png]
"""
import math
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

P = dict(
    height=1.66,
    # платье: профиль (высота, радиус) от подола к поясу; эллипс по Y (спереди-сзади)
    dress=[(0.06, 0.40), (0.25, 0.36), (0.55, 0.29), (0.80, 0.22), (0.98, 0.165)],
    dress_y=0.8, hem_waves=7, hem_wave_amp=0.035,
    torso=[(0.98, 0.165), (1.12, 0.175), (1.26, 0.19), (1.36, 0.17), (1.42, 0.075)],
    torso_y=0.72,
    shawl=[(1.47, 0.08), (1.42, 0.18), (1.34, 0.255), (1.22, 0.28)], shawl_y=0.8, shawl_back_tip=0.24,
    head_z=1.545, head_r=0.105, scarf_r=0.118, knot=(0.0, 0.10, 1.52),
    hands=(0.0, -0.17, 1.02), hand_r=0.055,
    sleeve_r=0.06,
    sprig=(-0.13, -0.21, 1.33),
    seg=28, seed=3,
)
C = dict(
    dress=(0.66, 0.30, 0.17), dress_dark=(0.50, 0.22, 0.13), torso=(0.70, 0.36, 0.20),
    shawl=(0.90, 0.60, 0.28), shawl_edge=(0.78, 0.45, 0.18), scarf=(0.58, 0.16, 0.12),
    skin=(0.96, 0.80, 0.64), berry=(0.95, 0.28, 0.08), leaf=(0.55, 0.55, 0.22),
)
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
EXPORT = "--export" in ARGS
RENDER = ARGS[ARGS.index("--render") + 1] if "--render" in ARGS else None
OUT_FBX = "C:/Unity_Projects/StealthCastle/Assets/_OldModels_Code/RjabinaGhost/Rjabina_Ghost.fbx"  # в архиве (07 §7)
rnd = random.Random(P["seed"])


def paint(bm, col, var=0.05, shade_by=None):
    """Цвет вершин граням (мазок: лёгкий разброс тона на вершину)."""
    layer = bm.loops.layers.color.get("Col") or bm.loops.layers.color.new("Col")
    for f in bm.faces:
        for lp in f.loops:
            c = col(lp.vert.co) if callable(col) else col
            k = 1.0 + rnd.uniform(-var, var)
            lp[layer] = (min(1, c[0] * k), min(1, c[1] * k), min(1, c[2] * k), 1.0)


def obj_from_bm(bm, name):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    return ob


def lathe(profile, sy, seg, wave=None, close_top=True, close_bottom=False, back_tip=0.0):
    """Тело вращения по профилю [(z, r)], эллипс по Y; wave(угол)->добавка радиуса для первого кольца."""
    bm = bmesh.new()
    rings = []
    for i, (z, r) in enumerate(profile):
        ring = []
        for k in range(seg):
            a = k / seg * 2 * math.pi
            rr = r + (wave(a) if (wave and i == 0) else 0.0)
            x, y = math.sin(a) * rr, -math.cos(a) * rr * sy   # a=0 — лицо (−Y)
            zz = z
            if back_tip and i == len(profile) - 1:              # мыс шали на спине
                zz -= back_tip * max(0.0, -math.cos(a)) ** 3      # a=π — спина
            ring.append(bm.verts.new((x, y, zz)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(seg):
            a, b = rings[i][k], rings[i][(k + 1) % seg]
            c, d = rings[i + 1][(k + 1) % seg], rings[i + 1][k]
            bm.faces.new((a, b, c, d))
    if close_top:
        bm.faces.new(list(reversed(rings[-1])))
    if close_bottom:
        bm.faces.new(rings[0])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def sphere(center, r, sx=1.0, sy=1.0, sz=1.0, sub=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(center), verts=bm.verts)
    return bm


def capsule(p0, p1, r, seg=10):
    bm = bmesh.new()
    v = Vector(p1) - Vector(p0)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r * 0.9, depth=v.length)
    rot = v.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((Vector(p0) + Vector(p1)) / 2) @ rot, verts=bm.verts)
    return bm


def build():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    seg = P["seg"]
    parts = []
    # платье
    wave = lambda a: P["hem_wave_amp"] * math.sin(a * P["hem_waves"] + 0.6)
    bm = lathe(P["dress"], P["dress_y"], seg, wave=wave, close_top=False)
    paint(bm, lambda co: C["dress_dark"] if co.z < 0.35 else C["dress"])
    parts.append(obj_from_bm(bm, "Dress"))
    # торс (лиф)
    bm = lathe(P["torso"], P["torso_y"], seg, close_top=True)
    paint(bm, C["torso"])
    parts.append(obj_from_bm(bm, "Torso"))
    # шаль: колокол на плечах с мысом на спине
    bm = lathe(P["shawl"], P["shawl_y"], seg, close_top=False, back_tip=P["shawl_back_tip"])
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.02)
    paint(bm, lambda co: C["shawl_edge"] if co.z < 1.25 else C["shawl"])
    parts.append(obj_from_bm(bm, "Shawl"))
    # рукава: от плеча вниз-вперёд к сложенным рукам
    hx, hy, hz = P["hands"]
    for s in (-1, 1):
        bm = capsule((s * 0.2, 0.0, 1.30), (s * 0.06, hy + 0.03, hz + 0.03), P["sleeve_r"])
        paint(bm, C["torso"])
        parts.append(obj_from_bm(bm, f"Sleeve_{'L' if s < 0 else 'R'}"))
    bm = sphere(P["hands"], P["hand_r"], 1.5, 0.9, 0.8)
    paint(bm, C["skin"])
    parts.append(obj_from_bm(bm, "Hands"))
    # шея, голова, платок, узел
    bm = capsule((0, 0, 1.40), (0, 0.0, P["head_z"] - 0.05), 0.045, seg=10)
    paint(bm, C["skin"])
    parts.append(obj_from_bm(bm, "Neck"))
    bm = sphere((0, -0.01, P["head_z"]), P["head_r"], 0.92, 1.0, 1.12)
    paint(bm, C["skin"])
    parts.append(obj_from_bm(bm, "Head"))
    bm = sphere((0, 0.015, P["head_z"] + 0.012), P["scarf_r"], 0.98, 1.0, 1.1)
    # платок: срезать переднюю нижнюю часть (лицо открыто)
    cut = [v for v in bm.verts if v.co.y < -0.02 and v.co.z < P["head_z"] + 0.05]
    bmesh.ops.delete(bm, geom=cut, context="VERTS")
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.012)
    paint(bm, C["scarf"])
    parts.append(obj_from_bm(bm, "Scarf"))
    kx, ky, kz = P["knot"]
    for dx, s in ((0.0, 0.045), (-0.04, 0.03), (0.04, 0.03)):
        bm = sphere((kx + dx, ky + 0.02, kz - (0.04 if dx else 0.0)), s, 1.0, 0.8, 1.3 if dx else 1.0, sub=1)
        paint(bm, C["scarf"])
        parts.append(obj_from_bm(bm, "Knot"))
    # веточка рябины на шали: гроздь ягод + два листа
    sx, sy, sz = P["sprig"]
    for i in range(6):
        a = i / 6 * 2 * math.pi
        bm = sphere((sx + 0.025 * math.cos(a), sy - 0.01, sz + 0.025 * math.sin(a)), 0.02, sub=1)
        paint(bm, C["berry"], var=0.08)
        parts.append(obj_from_bm(bm, "Berry"))
    for dx, dz, rot in ((0.05, 0.04, 0.6), (-0.045, 0.05, -0.6)):
        bm = sphere((sx + dx, sy - 0.005, sz + dz), 0.035, 0.45, 0.15, 1.0, sub=1)
        bmesh.ops.rotate(bm, cent=Vector((sx + dx, sy, sz + dz)), matrix=Matrix.Rotation(rot, 3, "Y"), verts=bm.verts)
        paint(bm, C["leaf"])
        parts.append(obj_from_bm(bm, "Leaf"))
    # склеить в одну сетку
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = "Rjabina_Ghost"
    k = P["height"] / max(v.co.z for v in ob.data.vertices)
    ob.scale = (k, k, k)
    bpy.ops.object.transform_apply(scale=True)
    return ob


ob = build()
tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
print("RJABINA tris", tris, "dims", tuple(round(d, 3) for d in ob.dimensions))

if RENDER:
    sc = bpy.context.scene
    mat = bpy.data.materials.new("VC")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    ob.data.materials.append(mat)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.0
    out = []
    for i, yaw in enumerate((0, 90, 180)):
        a = math.radians(yaw)
        cam.location = (math.sin(a) * 5, -math.cos(a) * 5, 0.85)
        cam.rotation_euler = (math.radians(90), 0, a)
        sun = bpy.data.objects.get("Sun") or bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
        if sun.name not in sc.collection.objects:
            sc.collection.objects.link(sun)
        sun.rotation_euler = (math.radians(50), 0, math.radians(30))
        sc.render.engine = "BLENDER_WORKBENCH"
        sc.display.shading.color_type = "VERTEX"
        sc.display.shading.light = "STUDIO"
        sc.render.resolution_x, sc.render.resolution_y = 400, 400
        p = RENDER.replace(".png", f"_{i}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        out.append(p)
    print("RENDERED", out)

if EXPORT:
    import os
    os.makedirs(os.path.dirname(OUT_FBX), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.export_scene.fbx(filepath=OUT_FBX, use_selection=True, apply_scale_options="FBX_SCALE_UNITS",
                             axis_forward="-Z", axis_up="Y", bake_space_transform=True,
                             mesh_smooth_type="FACE", colors_type="SRGB", add_leaf_bones=False)
    print("EXPORTED", OUT_FBX)
