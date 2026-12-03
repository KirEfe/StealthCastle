# Героиня v2: вещь из генератора (сырая сетка ~1 млн треугольников, без развёртки) -> лёгкая чистая заготовка.
#   blender.exe --background <file.blend> --python Tools/Blender/heroine_v2_gen_item_prep.py -- <in.glb> <имя> [треуг.]
# Шаги: импорт; сварка вершин; воксельная пересборка в цельную оболочку; упрощение «схлопыванием» до промежуточных
# ~60 тыс. (форма держится, а «лесенка» вокселей генератора усредняется); мягкое сглаживание (убрать остаток лесенки,
# не трогая силуэт); результат — объект <имя>_raw в сцене. Примерка на тело и итоговое упрощение — в скриптах вещей.
# Почему не QuadriFlow/ретопология Blender: на сетках генератора QuadriFlow отказывает («не цельная», 2026-12-02),
# а своё упрощение уже показало себя на теле чище ретопологии сервиса (DEVLOG 2026-12-02).
import bpy, bmesh, sys, json

A = sys.argv[sys.argv.index("--") + 1:]
SRC, NAME = A[0], A[1]
MID = int(A[2]) if len(A) > 2 else 60000
VOXEL = float(A[3]) if len(A) > 3 else 0.007   # в единицах генератора (модель ~2 по наибольшей стороне)


def run():
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=SRC)
    new = [o for o in bpy.data.objects if o not in before]
    mesh = [o for o in new if o.type == "MESH"][0]
    for o in new:
        if o is not mesh:
            bpy.data.objects.remove(o, do_unlink=True)
    mesh.parent = None
    old = bpy.data.objects.get(NAME + "_raw")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    mesh.name = NAME + "_raw"; mesh.data.name = NAME + "_raw"
    mesh.data.materials.clear()
    bm = bmesh.new(); bm.from_mesh(mesh.data)
    bm.transform(mesh.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(mesh.data); bm.free()
    mesh.matrix_world.identity()
    t0 = len(mesh.data.polygons)
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = mesh; mesh.select_set(True)
    # воксельная пересборка: сетка генератора — «каша» (сотни тысяч несвязанных рёбер), упрощение по ней взрывается
    rm = mesh.modifiers.new("vox", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = VOXEL; rm.adaptivity = 0.0
    bpy.ops.object.modifier_apply(modifier="vox")
    # мелкие осколки (острова вокселей) — прочь: оставить куски от 1% вершин
    bm = bmesh.new(); bm.from_mesh(mesh.data); seen = set(); isl = []
    for v in bm.verts:
        if v in seen:
            continue
        st = [v]; seen.add(v); comp = [v]
        while st:
            x = st.pop()
            for e in x.link_edges:
                y = e.other_vert(x)
                if y not in seen:
                    seen.add(y); st.append(y); comp.append(y)
        isl.append(comp)
    big = max(len(c) for c in isl)
    bmesh.ops.delete(bm, geom=[v for c in isl if len(c) < 0.01 * big for v in c], context="VERTS")
    bm.to_mesh(mesh.data); bm.free()
    d = mesh.modifiers.new("dec", "DECIMATE"); d.ratio = min(1.0, MID / max(len(mesh.data.polygons), 1)); d.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="dec")
    sm = mesh.modifiers.new("sm", "SMOOTH"); sm.factor = 0.5; sm.iterations = 4
    bpy.ops.object.modifier_apply(modifier="sm")
    bm = bmesh.new(); bm.from_mesh(mesh.data)
    bnd = sum(1 for e in bm.edges if e.is_boundary); nm = sum(1 for e in bm.edges if not e.is_manifold)
    parts = 0; seen = set()
    for v in bm.verts:
        if v in seen:
            continue
        parts += 1; st = [v]; seen.add(v)
        while st:
            x = st.pop()
            for e in x.link_edges:
                y = e.other_vert(x)
                if y not in seen:
                    seen.add(y); st.append(y)
    co = [v.co for v in bm.verts]
    bm.free()
    bpy.ops.wm.save_mainfile()
    return {"src_tris": t0, "tris": len(mesh.data.polygons), "boundary_edges": bnd, "nonmanifold": nm, "parts": parts,
            "min": [round(min(c[i] for c in co), 3) for i in range(3)], "max": [round(max(c[i] for c in co), 3) for i in range(3)]}


print("PREP>", json.dumps(run(), ensure_ascii=False))
