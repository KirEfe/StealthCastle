"""Чистка сгенерированного пропа (Tripo / Meshy) до игровой модели — фоновый Blender.

    blender -b --factory-startup --python Tools/Blender/clean_generated_prop.py -- <вход.fbx|glb> <папка_выхода> <имя> <высота_м> [треугольников] [базовый_цвет.png]

Шаги (время каждого — в отчёте):
 1. Импорт, один меш, центр по X/Y, низ на 0, высота — заданная (метры).
 2. Упрощение до заданного числа треугольников (по умолчанию 4000).
 3. Базовый цвет из генератора сохраняется рядом (<имя>_basecolor_src.png) — вход для Tools/Textures/fix_generated_texture.py.
    Если задан готовый базовый цвет — подставляется в материал.
 4. Экспорт <папка>/<имя>.fbx (сетка без текстур — материал собирается в Unity; оси запечены в сетку) и <имя>.blend.
Отчёт — строкой REPORT_JSON.
"""
import json
import os
import sys
import time

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT_DIR, NAME, HEIGHT = args[0], args[1], args[2], float(args[3])
TARGET_TRIS = int(args[4]) if len(args) > 4 else 4000
BASECOLOR = args[5] if len(args) > 5 else None
os.makedirs(OUT_DIR, exist_ok=True)

report = {"steps": {}}
t0 = time.time()


def step(name):
    global t0
    now = time.time()
    report["steps"][name] = round(now - t0, 1)
    t0 = now


bpy.ops.wm.read_homefile(use_empty=True)
if SRC.lower().endswith((".glb", ".gltf")):
    bpy.ops.import_scene.gltf(filepath=SRC)
else:
    bpy.ops.import_scene.fbx(filepath=SRC)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
for o in bpy.data.objects:
    if o.type != "MESH":
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
mesh = bpy.context.view_layer.objects.active
mesh.name = NAME
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
report["source_tris"] = sum(len(p.vertices) - 2 for p in mesh.data.polygons)

# --- 1. Размер и точка опоры ------------------------------------------------------------------------------
vs = [v.co for v in mesh.data.vertices]
mins = Vector([min(v[i] for v in vs) for i in range(3)])
maxs = Vector([max(v[i] for v in vs) for i in range(3)])
k = HEIGHT / max(maxs.z - mins.z, 1e-6)
shift = Vector(((mins.x + maxs.x) / 2, (mins.y + maxs.y) / 2, mins.z))
for v in mesh.data.vertices:
    v.co = (v.co - shift) * k
mesh.data.update()
size = (maxs - mins) * k
report["size_m"] = [round(c, 3) for c in size]
step("1_size")

# --- 2. Упрощение -------------------------------------------------------------------------------------------
tris = report["source_tris"]
if tris > TARGET_TRIS:
    mod = mesh.modifiers.new("Decimate", "DECIMATE")
    mod.ratio = TARGET_TRIS / tris
    bpy.ops.object.modifier_apply(modifier=mod.name)
mesh.data.calc_loop_triangles()
report["tris"] = len(mesh.data.loop_triangles)
report["verts"] = len(mesh.data.vertices)
step("2_decimate")

# --- 3. Текстура --------------------------------------------------------------------------------------------
src_img = None
for m in mesh.data.materials:
    if not (m and m.use_nodes):
        continue
    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    link = bsdf and next((l for l in m.node_tree.links if l.to_socket == bsdf.inputs["Base Color"]), None)
    if link and link.from_node.type == "TEX_IMAGE" and link.from_node.image:
        src_img = link.from_node.image
        if BASECOLOR:
            link.from_node.image = bpy.data.images.load(BASECOLOR, check_existing=True)
if src_img is not None:
    path = os.path.join(OUT_DIR, f"{NAME}_basecolor_src.png")
    src_img.filepath_raw = path
    src_img.file_format = "PNG"
    src_img.save()
    report["basecolor_src"] = path
    report["basecolor_size"] = list(src_img.size)
report["materials"] = [m.name for m in mesh.data.materials if m]
step("3_texture")

# --- 4. Экспорт ---------------------------------------------------------------------------------------------
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True)
fbx = os.path.join(OUT_DIR, f"{NAME}.fbx")
bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE",
                         apply_scale_options="FBX_SCALE_ALL", path_mode="STRIP",
                         bake_space_transform=True)  # Y вверх в самой сетке: в Unity берётся только сетка, без поворота узла
report["fbx"] = fbx
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, f"{NAME}.blend"))
step("4_export")
print("REPORT_JSON " + json.dumps(report, ensure_ascii=False))
