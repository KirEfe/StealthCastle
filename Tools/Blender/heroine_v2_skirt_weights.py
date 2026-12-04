# Героиня v2: риг юбки по общим правилам одежды (разбор практик 2026-12-02, 07_PIPELINE §9.1). Работает в фоне:
#   blender.exe --background heroine_v2_probe.blend --python Tools/Blender/heroine_v2_skirt_weights.py
# Правила:
#  1. Верх юбки (пояс … линия бёдер) — на костях тела: веса берутся с ближайшей точки тела.
#  2. Низ — ТОЛЬКО на своих цепочках skirt_<цепь>_<кость>, кости ног не используются: иначе «штанины» и подол,
#     отлетающий крылом (проверено: привязка подола к бёдрам как у старой юбки).
#  3. Ноги двигают цепочки, а не ткань: ведение бедром и капсулы ног — в профиле пружины (ClothSpringProfile3D).
#  4. Цепочек много (12): между цепочками нет связи, нога проходит в щель — чем гуще, тем меньше щели.
#  Вершина — максимум 2 цепочки × 2 кости.
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc

P = dict(
    axis=None,                   # ось юбки (x, y), м; None — по кости Hips
    chains=12, bones=4,          # цепочек и костей в цепочке
    root_z=None,                 # корни цепочек — линия бёдер; None — сустав бедра − 3,5 см
    blend=None,                  # переход «кости тела» -> «цепочки» (сверху вниз), м; None — линия бёдер +6 / −4 см
    inset=0.01,                  # кости — чуть внутри ткани
    hips="mixamorig:Hips")


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def run(p=P):
    s = bpy.data.objects["Heroine_Lower_Skirt"]; rig = bpy.data.objects["Heroine_Rig"]
    body = bpy.data.objects["Heroine_Body"]
    for b in rig.pose.bones:
        b.matrix_basis.identity()
    dg = bpy.context.evaluated_depsgraph_get()
    p = dict(p)  # высоты — от костей этой модели, не числами под одну героиню
    hb = lambda n: rig.matrix_world @ rig.data.bones["mixamorig:" + n].head_local
    if p["axis"] is None:
        p["axis"] = (hb("Hips").x, hb("Hips").y)
    if p["root_z"] is None:
        p["root_z"] = (hb("LeftUpLeg").z + hb("RightUpLeg").z) / 2 - 0.035
    if p["blend"] is None:
        p["blend"] = (p["root_z"] + 0.06, p["root_z"] - 0.04)
    ax, ay = p["axis"]
    mw = s.matrix_world
    W = [mw @ v.co for v in s.data.vertices]

    # --- низ подола по углу (подол после прогона ткани неровный)
    NB = 24
    hem = [9.0] * NB
    for w in W:
        k = int((math.atan2(w.x - ax, -(w.y - ay)) % (2 * math.pi)) / (2 * math.pi) * NB) % NB
        hem[k] = min(hem[k], w.z)
    # сектор без вершин подола (кольца после прогона ткани повёрнуты) — по соседям
    low = [h for h in hem if h < 0.6]
    for k in range(NB):
        if hem[k] > 0.6:
            nb = [hem[(k + d) % NB] for d in (-2, -1, 1, 2) if hem[(k + d) % NB] < 0.6]
            hem[k] = min(nb) if nb else min(low)

    def hem_z(th):
        return hem[int((th % (2 * math.pi)) / (2 * math.pi) * NB) % NB]

    # --- кости: 12 цепочек по поверхности юбки
    bvh_s = BVHTree.FromObject(s, dg)

    def surf(z, th):
        d = Vector((math.sin(th), -math.cos(th), 0))
        o = Vector((ax, ay, z)) + d * 0.8
        h = bvh_s.ray_cast(o, -d)
        q = h[0] if h[0] is not None else Vector((ax, ay, z)) + d * 0.2
        return q - d * p["inset"]

    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = rig; rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    for b in [b for b in eb if b.name.startswith("skirt_")]:
        eb.remove(b)
    imw = rig.matrix_world.inverted()
    NC, NBn = p["chains"], p["bones"]
    for c in range(NC):
        th = 2 * math.pi * c / NC
        zb = hem_z(th) + 0.02
        pts = [imw @ surf(p["root_z"] + (zb - p["root_z"]) * i / NBn, th) for i in range(NBn + 1)]
        prev = eb[p["hips"]]
        for i in range(NBn):
            b = eb.new(f"skirt_{c}_{i}")
            b.head = pts[i]; b.tail = pts[i + 1]; b.roll = 0
            b.parent = prev; b.use_connect = i > 0; b.use_deform = True
            prev = b
    bpy.ops.object.mode_set(mode="OBJECT")

    # --- веса тела для верха: ближайшая точка тела, веса её грани (барицентрически)
    ev = body.evaluated_get(dg); bm = ev.to_mesh()
    bvh_b = BVHTree.FromObject(body, dg)
    bgi = {g.index: g.name for g in body.vertex_groups}
    vw = [{bgi[g.group]: g.weight for g in v.groups} for v in body.data.vertices]
    bmw = body.matrix_world; ibmw = bmw.inverted()

    def body_w(w):
        loc, nrm, fi, dist = bvh_b.find_nearest(ibmw @ w)
        poly = bm.polygons[fi]
        cos = [bm.vertices[i].co for i in poly.vertices]
        ws = poly_3d_calc(cos, loc)
        acc = {}
        for i, x in zip(poly.vertices, ws):
            for n, y in vw[i].items():
                acc[n] = acc.get(n, 0) + x * y
        return acc

    new = []
    for w in W:
        t = smooth(p["blend"][0], p["blend"][1], w.z)
        fin = {}
        if t < 1:
            bw = body_w(w); tot = sum(bw.values()) or 1
            for n, x in bw.items():
                fin[n] = fin.get(n, 0) + x / tot * (1 - t)
        if t > 0:
            th = math.atan2(w.x - ax, -(w.y - ay)) % (2 * math.pi)
            a = th / (2 * math.pi) * NC; c0 = int(a) % NC; c1 = (c0 + 1) % NC; fa = a - int(a)
            zb = hem_z(th) + 0.02
            sp = (p["root_z"] - w.z) / max(p["root_z"] - zb, 0.05) * NBn
            u = min(max(sp - 0.5, 0), NBn - 1); i0 = int(min(u, NBn - 1.001)); fi = u - i0
            for c, wc in ((c0, 1 - fa), (c1, fa)):
                for i, wi in ((i0, 1 - fi), (min(i0 + 1, NBn - 1), fi)):
                    k = f"skirt_{c}_{i}"; fin[k] = fin.get(k, 0) + wc * wi * t
        top = sorted(((n, x) for n, x in fin.items() if x > 0.004), key=lambda kv: -kv[1])[:4]
        tt = sum(x for _, x in top) or 1
        new.append({n: x / tt for n, x in top})
    ev.to_mesh_clear()
    for g in list(s.vertex_groups):
        s.vertex_groups.remove(g)
    names = sorted({n for d in new for n in d})
    vg = {n: s.vertex_groups.new(name=n) for n in names}
    for i, d in enumerate(new):
        for n, x in d.items():
            vg[n].add([i], x, "REPLACE")

    # выгрузка — отдельно: Tools/Blender/heroine_v2_export.py (одни правила осей для всех трёх FBX)
    bpy.ops.wm.save_mainfile()
    legs = sum(1 for d in new if any(("UpLeg" in n or "Leg" in n) for n in d))
    return {"groups": len(names), "skirt_bones": sum(1 for n in names if n.startswith("skirt_")),
            "verts_with_leg_bones": legs, "hem_min": round(min(hem), 3), "hem_max": round(max(hem), 3)}


if globals().get("SKIRT_W_RUN", True):   # False — только загрузить run() (вызов из heroine_v2_skirt_cloth.py)
    _res = run()
    print("SKIRT>", _res)
