"""Проверка модели из генератора 3D: статистика сетки и рендер видов спереди / сбоку / сзади — фоновый Blender.

    blender -b --factory-startup --python Tools/Blender/gen_check_views.py -- <модель.glb> <папка_вывода> <префикс>

Рендер — Workbench, ортокамера, плоский свет, цвет из текстуры (так видно, что нарисовано, без света сцены).
Вид спереди — камера с -Y (glTF смотрит в +Z → в Blender лицом в -Y). Отчёт — строкой REPORT_JSON.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

RES = 1024  # сторона кадра


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    src, out_dir, prefix = argv[0], argv[1], argv[2]
    os.makedirs(out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    deps = bpy.context.evaluated_depsgraph_get()
    tris = verts = 0
    lo = Vector((1e9, 1e9, 1e9))
    hi = -lo
    for o in meshes:
        me = o.evaluated_get(deps).to_mesh()
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
        verts += len(me.vertices)
        for v in me.vertices:
            w = o.matrix_world @ v.co
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
        o.evaluated_get(deps).to_mesh_clear()
    images = [{"name": i.name, "size": list(i.size)} for i in bpy.data.images if i.size[0]]
    mats = [m.name for m in bpy.data.materials]
    report = {
        "file": os.path.basename(src), "objects": len(meshes), "tris": tris, "verts": verts,
        "dims": [round(x, 3) for x in (hi - lo)], "min": [round(x, 3) for x in lo],
        "materials": mats, "images": images,
        "armature": any(o.type == "ARMATURE" for o in bpy.context.scene.objects),
    }

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "FLAT"
    scene.display.shading.color_type = "TEXTURE"
    scene.render.resolution_x = scene.render.resolution_y = RES
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new("w")
    scene.display.shading.background_type = "VIEWPORT"
    scene.display.shading.background_color = (1, 1, 1)
    scene.view_settings.view_transform = "Standard"

    center = (lo + hi) / 2
    size = max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z) * 1.08
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = size
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    dist = size * 3
    views = {"front": (0, -1), "side_right": (1, 0), "back": (0, 1), "side_left": (-1, 0)}
    for name, (dx, dy) in views.items():
        cam.location = center + Vector((dx * dist, dy * dist, 0))
        direction = center - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out_dir, f"{prefix}_{name}.png")
        bpy.ops.render.render(write_still=True)
    print("REPORT_JSON " + json.dumps(report, ensure_ascii=True))


main()
