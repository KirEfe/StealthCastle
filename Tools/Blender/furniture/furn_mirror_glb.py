"""Зеркало обличий из готовой модели с раскраской (ComfyUI/Hunyuan3D, ArtSource/Generated/Props/furn_mirror/source_comfy.glb).

Скульптура (звери, резьба) кодом получалась грубой, а у этой модели — как на концепте. Здесь: высота по концепту,
упрощение сетки (в исходнике 284 тыс. треугольников), точки огня — по белому воску свечей в текстуре, выгрузка в общий
пайплайн (атлас с мягкими тенями, FBX, <Имя>.json). Старое зеркало из кода — furn_mirror.py, архив Assets/_OldModels_Code.
"""
import importlib
import math
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
import furn_lib as L  # noqa: E402

importlib.reload(L)

P = dict(
    height=1.9,            # м, концепт
    target_tris=20000,     # после упрощения
    smooth_iter=2, smooth_factor=0.4,   # сгладить «шум» генератора: иначе оболочка контура пробивает мелкие неровности чешуйками
    wax_min=0.72,          # яркость «белого воска» для поиска свечей
    wax_max_z=0.8,         # свечи — у ножек
    flame_up=0.02,         # огонь чуть выше верхушки воска
    ink_fine=0.012,
)
SRC = L.ROOT + "/ArtSource/Generated/Props/furn_mirror/source_comfy.glb"
CONCEPT_DIR = L.ROOT + "/ArtSource/Generated/Props/furn_mirror"


def build():
    sc = L.work_scene("MirrorGlb")
    before = set(bpy.data.objects)
    with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
        bpy.ops.import_scene.gltf(filepath=SRC)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == 'MESH']
    for o in new:
        if o.name not in sc.collection.objects:
            sc.collection.objects.link(o)
    ob = meshes[0]
    ob.data.transform(ob.matrix_world)            # повороты/масштаб импорта — в сетку
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    for o in new:
        if o is not ob:
            bpy.data.objects.remove(o, do_unlink=True)
    ob.name = "Mirror"
    vs = np.array([v.co[:] for v in ob.data.vertices])
    lo, hi = vs.min(0), vs.max(0)
    s = P['height'] / (hi[2] - lo[2])
    ob.data.transform(Matrix.Diagonal((s, s, s, 1.0)) @ Matrix.Translation(Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))))
    # Точки огня: вершины с белым воском у ножек; две свечи слева, две справа — верхушки
    me = ob.data
    img = None
    for n in me.materials[0].node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image is not None:
            img = n.image
            break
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
    co = np.array([v.co[:] for v in me.vertices])
    bright = col.min(1)
    pts = co[vi[(bright > P['wax_min'])]]
    pts = pts[pts[:, 2] < P['wax_max_z']]
    flames = []
    for side in (-1, 1):
        g = pts[pts[:, 0] * side > 0.05]
        for _ in range(2):
            if len(g) == 0:
                break
            top = g[g[:, 2].argmax()]
            flames.append((float(top[0]), float(top[1]), float(top[2] + P['flame_up'])))
            g = g[np.hypot(g[:, 0] - top[0], g[:, 1] - top[1]) > 0.06]
    # Упрощение (модификатор — его применит запекание)
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    sm = ob.modifiers.new("Smooth", 'SMOOTH')
    sm.iterations = P['smooth_iter']
    sm.factor = P['smooth_factor']
    dec = ob.modifiers.new("Decimate", 'DECIMATE')
    dec.ratio = min(1.0, P['target_tris'] / tris)
    return sc, flames, tris


def export_native(sc, flames, name, out_dir, turn_deg=180.0):
    """Выгрузка с РОДНОЙ текстурой и развёрткой генератора (без перезапекания: оно размывало раскраску и давало чёрные
    крапинки мягких теней в щелях резьбы). Формат тот же: <name>.fbx, <name>_BaseColor.png, <name>.json"""
    import json
    import os
    os.makedirs(out_dir, exist_ok=True)
    ob = [o for o in sc.collection.all_objects if o.type == 'MESH'][0]
    L.set_ink([ob], False)
    dg = sc.view_layers[0].depsgraph
    dg.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    turn = Matrix.Rotation(math.radians(turn_deg), 4, 'Z')
    me.transform(turn)
    me.name = name
    img = next(n.image for n in me.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image is not None)
    W, H = img.size
    px = np.empty(W * H * 4, np.float32)
    img.pixels.foreach_get(px)
    out = bpy.data.images.new(name + "_BaseColor", W, H, alpha=False)
    out.pixels.foreach_set(px)
    out.filepath_raw = os.path.join(out_dir, name + "_BaseColor.png")
    out.file_format = 'PNG'
    out.save()
    for i in reversed(range(len(me.materials))):
        if me.materials[i] and me.materials[i].name.startswith("FL_InkPreview"):
            me.materials.pop(index=i)
    eo = bpy.data.objects.new(name, me)
    sc.collection.objects.link(eo)
    vl = sc.view_layers[0]
    vl.update()
    for o in vl.objects:
        o.select_set(o == eo, view_layer=vl)
    vl.objects.active = eo
    with bpy.context.temp_override(scene=sc, view_layer=vl, active_object=eo, object=eo, selected_objects=[eo], selected_editable_objects=[eo]):
        bpy.ops.export_scene.fbx(filepath=os.path.join(out_dir, name + ".fbx"), use_selection=True, object_types={'MESH'},
                                 mesh_smooth_type='FACE', apply_scale_options='FBX_SCALE_ALL', path_mode='STRIP', bake_space_transform=True)

    def to_unity(p):
        q = turn @ Vector(p)
        return [round(-q.x, 4), round(q.z, 4), round(-q.y, 4)]
    names = ["Flame", "Flame2", "Flame3", "Flame4"]
    with open(os.path.join(out_dir, name + ".json"), "w", encoding="utf-8") as f:
        json.dump({"sockets": {names[i]: to_unity(fl) for i, fl in enumerate(flames)}}, f, ensure_ascii=False, indent=1)
    return {"tris": sum(len(p.vertices) - 2 for p in me.polygons), "texture": f"{W}x{H}"}


sc, flames, src_tris = build()
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "MirrorOfGuises", P, (), CONCEPT_DIR, target=(0, 0, 0.95), dist=4.2, views=(-28, 28), height=0.3,
                  version="glb3", export=False)
if EXPORT:
    result["export"] = export_native(sc, flames, "MirrorOfGuises", L.ROOT + "/Assets/Art/Generated/Furniture/MirrorOfGuises")
print("RESULT", {"src_tris": src_tris, "flames": flames, **result})
