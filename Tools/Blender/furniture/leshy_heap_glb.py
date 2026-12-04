"""Леший — груда v2 «моховой холм со спящей медвежьей головой» (решение автора 2026-12-04) — модель из генератора → проп.
Вход: Concepts/Characters/_source/Leshy/leshy_heap_gen_source.glb (автор прогнал leshy/gen_input_heap через генератор).

    blender -b --factory-startup --python Tools/Blender/furniture/leshy_heap_glb.py -- [--export]

Как зеркало обличий (furn_mirror_glb.py): родная текстура и развёртка генератора (перезапекание размывает мех мха),
упрощение до P.tris, ширина — по прежней груде (2,6 м: место у Хранителя и кольцо грибов под неё). Лицо — в −Y.
Глаза в щели — отдельная часть «Glow» (свечение без контура, FurnitureProps3D.IsGlow): две сферы по бледно-голубым
пикселям атласа спереди; их UV смотрят в самый яркий пиксель глаза — светятся холодным цветом самой текстуры.
Выход (--export): Assets/Art/Generated/Furniture/LeshyHeap/LeshyHeap.fbx (части Body + Glow), LeshyHeap_BaseColor.png.
Тело — «Body», не «Frame»: каркасу конвейер даёт толстый 5-см контур мебели, холму из мха нужен тонкий контур природы.
Сборка префаба — FurnitureProps3D.Build("LeshyHeap", …): части сменились → пересобираются на месте, GUID прежний.
Превью: Concepts/Characters/leshy/blender_heap_v2_*.png.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = "C:/Unity_Projects/StealthCastle"
SRC = ROOT + "/Concepts/Characters/_source/Leshy/leshy_heap_gen_source.glb"
OUT_DIR = ROOT + "/Assets/Art/Generated/Furniture/LeshyHeap"
CONCEPT_DIR = ROOT + "/Concepts/Characters/leshy"
NAME = "LeshyHeap"
EXPORT = "--export" in sys.argv

P = dict(
    height=2.3,         # м до кончиков рогов: ниже поднявшегося деда (2,55 м) — груда это он же, свернувшийся;
                        # холм без рогов ≈ рост героини, медвежья морда у неё на уровне глаз
    merge=0.0005,       # м: сшить вершины, разрезанные по швам развёртки (glTF), — иначе сглаживание и упрощение рвут швы в щели
    tris=8000,          # 07 §8: «герой»-проп 5–10 тыс.
    smooth_iter=2, smooth_factor=0.4,   # сгладить шум генератора, иначе оболочка контура пробивает его чешуйками
    tex=2048,           # атлас генератора ужимается до 2048
    eye_val=0.70, eye_blue=0.06,        # глаз: яркий и голубее красного (бледно-голубое свечение)
    eye_front=0.25,     # глаза — в передней четверти глубины
    eye_r=0.055, eye_fwd=0.12,          # сфера глаза: радиус и вынос вперёд, м; глубже — верхний край щели прячет глаз от камеры 38°
    turn_deg=180.0,     # как у всей мебели: −Y Blender → −Z Unity после выгрузки
)


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def load():
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=SRC)
    new = [o for o in bpy.data.objects if o not in before]
    ob = [o for o in new if o.type == 'MESH'][0]
    ob.data.transform(ob.matrix_world)
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    for o in new:
        if o is not ob:
            bpy.data.objects.remove(o, do_unlink=True)
    ob.name = "Body"
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    n = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=P['merge'])
    print("MERGED", n - len(bm.verts))
    bm.to_mesh(ob.data)
    bm.free()
    vs = np.array([v.co[:] for v in ob.data.vertices])
    lo, hi = vs.min(0), vs.max(0)
    s = P['height'] / (hi[2] - lo[2])
    ob.data.transform(Matrix.Diagonal((s, s, s, 1.0)) @ Matrix.Translation(Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))))
    vs = np.array([v.co[:] for v in ob.data.vertices])
    print("SIZE", np.round(vs.max(0) - vs.min(0), 3), "tris", sum(len(p.vertices) - 2 for p in ob.data.polygons))
    return ob


def atlas(ob):
    return next(n.image for n in ob.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image is not None)


def find_eyes(ob):
    """Глаза: бледно-голубые яркие пиксели на вершинах передней части; две группы по знаку X"""
    me = ob.data
    img = atlas(ob)
    W, H = img.size
    px = np.empty(W * H * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(H, W, 4)
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    vi = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", vi)
    col = px[np.clip((uv[:, 1] * (H - 1)).astype(int), 0, H - 1), np.clip((uv[:, 0] * (W - 1)).astype(int), 0, W - 1), :3]
    co = np.array([v.co[:] for v in me.vertices])[vi]
    ymin, ymax = co[:, 1].min(), co[:, 1].max()
    front = co[:, 1] < ymin + P['eye_front'] * (ymax - ymin)
    eye = front & (col.max(1) > P['eye_val']) & (col[:, 2] > col[:, 0] + P['eye_blue'])
    print("EYE loops", int(eye.sum()))
    eyes = []
    for side in (-1, 1):
        m = eye & (co[:, 0] * side > 0)
        if m.sum() == 0:
            continue
        c = co[m].mean(0)
        best = np.argmax(np.where(m, col.sum(1), -1))
        eyes.append((Vector(c), Vector(uv[best]), col[best]))
    for c, u, k in eyes:
        print("EYE at", np.round(c[:], 3), "uv", np.round(u[:], 3), "col", np.round(k, 2))
    return eyes


def make_glow(eyes, mat):
    me = bpy.data.meshes.new("Glow")
    import bmesh
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    for c, u, _ in eyes:
        r = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=P['eye_r'],
                                      matrix=Matrix.Translation(c + Vector((0, -P['eye_fwd'], 0))))
        vs = set(r['verts'])
        for f in bm.faces:
            if f.verts[0] in vs:
                for lp in f.loops:
                    lp[uvl].uv = u
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new("Glow", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def simplify(ob):
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    sm = ob.modifiers.new("Smooth", 'SMOOTH')
    sm.iterations = P['smooth_iter']
    sm.factor = P['smooth_factor']
    dec = ob.modifiers.new("Decimate", 'DECIMATE')
    dec.ratio = min(1.0, P['tris'] / tris)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    ob.modifiers.clear()
    old = ob.data
    ob.data = me
    me.name = "Body"
    bpy.data.meshes.remove(old)
    for p in me.polygons:
        p.use_smooth = True
    print("TRIS", sum(len(p.vertices) - 2 for p in me.polygons))


def render(out, views):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light = "FLAT"
    sh.color_type = "TEXTURE"
    sc.render.resolution_x, sc.render.resolution_y = 900, 700
    w = sc.world or bpy.data.worlds.new("W")
    sc.world = w
    w.color = (1, 1, 1)
    sc.view_settings.view_transform = "Standard"
    cam = bpy.data.objects.get("PrevCam") or bpy.data.objects.new("PrevCam", bpy.data.cameras.new("PrevCam"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 3.0
    t = Vector((0, 0, 1.15))
    for i, ang in enumerate(views):
        r = math.radians(ang)
        cam.location = t + Vector((math.cos(r), math.sin(r), 0.0)) * 6
        cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f"{out}_{i}.png"
        bpy.ops.render.render(write_still=True)


def export(frame, glow):
    os.makedirs(OUT_DIR, exist_ok=True)
    img = atlas(frame)
    small = img.copy()
    small.scale(P['tex'], P['tex'])
    small.filepath_raw = f"{OUT_DIR}/{NAME}_BaseColor.png"
    small.file_format = 'PNG'
    small.save()
    turn = Matrix.Rotation(math.radians(P['turn_deg']), 4, 'Z')
    for o in (frame, glow):
        o.data.transform(turn)
    vl = bpy.context.view_layer
    for o in vl.objects:
        o.select_set(o in (frame, glow))
    vl.objects.active = frame
    bpy.ops.export_scene.fbx(filepath=f"{OUT_DIR}/{NAME}.fbx", use_selection=True, object_types={'MESH'},
                             mesh_smooth_type='FACE', apply_scale_options='FBX_SCALE_ALL', path_mode='STRIP',
                             bake_space_transform=True)
    meta_path = f"{OUT_DIR}/{NAME}.json"
    meta = json.load(open(meta_path, encoding="utf-8")) if os.path.exists(meta_path) else {"collider": "box", "ink": "nature", "sockets": {}}
    json.dump(meta, open(meta_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for o in (frame, glow):
        o.data.transform(turn.inverted())
    return f"{OUT_DIR}/{NAME}.fbx"


clear()
body = load()
eyes = find_eyes(body)
simplify(body)
glow = make_glow(eyes, body.data.materials[0]) if eyes else None
render(CONCEPT_DIR + "/blender_heap_v2", (-90, 0, 90, -45))
if EXPORT and glow is not None:
    print("FBX", export(body, glow))
