# Героиня v2: сапоги из модели генератора (после heroine_v2_gen_item_prep.py -> объект GenBoot_raw) на тело genC.
#   blender.exe --background <file.blend> --python Tools/Blender/heroine_v2_gen_boots_fit.py -- <папка текстур>
# Ботинок — цельный предмет (не ткань по телу), поэтому садится напрямую, а не переносом формы:
#  1. поворот носком вперёд (−Y), масштаб — равномерный, по длине стопы тела + запас на носок и пятку
#     (пропорции ботинка генератора не искажаются);
#  2. подошва на z = 0, пятка — за пяткой тела, середина следа — по середине стопы; голенище наклоняется
#     к оси голени (сдвиг, пропорциональный высоте), чтобы нога шла по его центру;
#  3. стопа тела обязана поместиться: ширина подгоняется, остаток — выталкиванием вершин (не ближе min_gap);
#  4. упрощение до бюджета, зеркальная копия на правую ногу, развёртка, веса с тела, роспись по высотам и нормалям.
# Прячет Z_Feet (голень — нет: выше голенища нога в чулке видна под юбкой).
import bpy, bmesh, math
exec(open(r"C:\Unity_Projects\StealthCastle\Tools\Blender\heroine_v2_outfit_lib.py", encoding="utf8").read())

TEX_DIR = ARGV[0] if ARGV else None
NAME = "Heroine_Feet_Boots"
P = dict(src="GenBoot_raw", toe_axis="+X",          # куда смотрит нос в модели генератора
         toe_room=0.024, heel_room=0.010,            # запас длины ботинка за пальцами и за пяткой, м
         min_gap=0.008, tris_per_boot=850,
         voxel=0.005, pre_smooth=4,                   # своя пересборка (м) и сглаживание до упрощения
         sole_h=0.016, cuff_h=0.060, sole_flat=0.010,                  # высоты подошвы и отворота (для росписи), м
         pal=dict(leather=(98, 68, 48), cuff=(112, 80, 58), sole=(46, 35, 30), lace=(56, 40, 32)))


def foot_info(sx):
    b = body(); me = b.data
    zi = {i for i, m in enumerate(me.materials) if m.name.endswith(("Z_Feet", "Z_Shins"))}
    vs = {v for f in me.polygons if f.material_index in zi for v in f.vertices}
    pts = [b.matrix_world @ me.vertices[i].co for i in vs]
    pts = [q for q in pts if q.x * sx > 0]
    foot = [q for q in pts if q.z < 0.06]
    return pts, min(q.y for q in foot), max(q.y for q in foot), (min(q.x for q in foot) + max(q.x for q in foot)) / 2


def shin_center(pts, z):
    sl = [q for q in pts if abs(q.z - z) < 0.03]
    return Vector(((min(q.x for q in sl) + max(q.x for q in sl)) / 2, (min(q.y for q in sl) + max(q.y for q in sl)) / 2, z))


def build(p=P):
    rest()
    src = bpy.data.objects[p["src"]]
    bm = bmesh.new(); bm.from_mesh(src.data); bm.transform(src.matrix_world)
    rot = {"+X": -90, "-X": 90, "+Y": 180, "-Y": 0}[p["toe_axis"]]
    bm.transform(Matrix.Rotation(math.radians(rot), 4, "Z"))
    co = [v.co for v in bm.verts]
    zmin = min(c.z for c in co)
    sole = [c for c in co if c.z < zmin + 0.02 * (max(c.z for c in co) - zmin)]
    L = max(c.y for c in sole) - min(c.y for c in sole)
    pts, tip, back, fx = foot_info(1)
    s = (back - tip + p["toe_room"] + p["heel_room"]) / L
    bm.transform(Matrix.Scale(s, 4))
    co = [v.co for v in bm.verts]
    zmin = min(c.z for c in co); ymax = max(c.y for c in co)
    sole = [c for c in co if c.z < zmin + 0.01]
    cx = (min(c.x for c in sole) + max(c.x for c in sole)) / 2
    bm.transform(Matrix.Translation(Vector((fx - cx, back + p["heel_room"] - ymax, -zmin))))
    top = max(v.co.z for v in bm.verts)
    # голенище — по оси голени: сдвиг по высоте от щиколотки до верха
    ankle = bh("LeftFoot").z
    shaft = [v.co for v in bm.verts if v.co.z > top - 0.05]
    sc_top = Vector(((min(c.x for c in shaft) + max(c.x for c in shaft)) / 2, (min(c.y for c in shaft) + max(c.y for c in shaft)) / 2, 0))
    leg_top = shin_center(pts, top - 0.03)
    d = Vector((leg_top.x - sc_top.x, leg_top.y - sc_top.y, 0))
    for v in bm.verts:
        k = smoothstep(ankle, top, v.co.z)
        v.co += d * k
    me = bpy.data.meshes.new("_boot"); bm.to_mesh(me); bm.free()
    o = replace_obj("_boot_L", me)
    select_only(o)
    # своя воксельная пересборка уже в метрах: ровная сетка без «каши» генератора, упрощение по ней не рвётся
    rm = o.modifiers.new("vox", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = p["voxel"]; rm.adaptivity = 0.0
    bpy.ops.object.modifier_apply(modifier="vox")
    sm = o.modifiers.new("sm", "SMOOTH"); sm.factor = 0.5; sm.iterations = p["pre_smooth"]
    bpy.ops.object.modifier_apply(modifier="sm")
    dec = o.modifiers.new("dec", "DECIMATE"); dec.ratio = min(1.0, p["tris_per_boot"] / max(tris(o), 1)); dec.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="dec")
    # стопа и голень внутри: выталкивание уже лёгкой сетки + мягкое сглаживание вытолкнутой зоны
    bvw = body_bvh_world()
    bm = bmesh.new(); bm.from_mesh(o.data)
    near = set()
    for v in bm.verts:
        loc, nrm, fi, dist = bvw.find_nearest(v.co, 0.04)
        if loc is not None and (v.co - loc).dot(nrm) < p["min_gap"] + 0.01:
            near.add(v)
    gap = lambda c: p["min_gap"]
    for _ in range(3):
        for v in near:
            loc, nrm, fi, dist = bvw.find_nearest(v.co, 0.06)
            if loc is not None:
                dd = (v.co - loc).dot(nrm)
                if -0.04 < dd < p["min_gap"]:
                    v.co += nrm * (p["min_gap"] - dd)
        new = {v: v.co * 0.6 + sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) * 0.4 for v in near if v.link_edges}
        for v, c in new.items():
            v.co = c
    for v in near:
        loc, nrm, fi, dist = bvw.find_nearest(v.co, 0.06)
        if loc is not None:
            dd = (v.co - loc).dot(nrm)
            if -0.04 < dd < p["min_gap"]:
                v.co += nrm * (p["min_gap"] - dd)
    # обратная проверка: грани лёгкой сетки крупные (~1.5 см), вершины тела (косточка щиколотки) пролезают сквозь
    # середину грани, хотя все вершины сапога снаружи — такие точки тела раздвигают свою грань наружу
    from mathutils.bvhtree import BVHTree
    inside_pts = [q for q in pts if q.z < top - 0.01]
    for _ in range(4):
        bm.faces.ensure_lookup_table(); bm.normal_update()
        bvb = BVHTree.FromBMesh(bm)
        hit = 0
        for q in inside_pts:
            loc, nrm, fi, dist = bvb.find_nearest(q, 0.05)
            if loc is None:
                continue
            f = bm.faces[fi]
            dd = (loc - q).dot(f.normal)          # >0 — точка тела под поверхностью сапога
            if dd < p["min_gap"]:
                for v in f.verts:
                    v.co += f.normal * (p["min_gap"] - dd)
                hit += 1
        if not hit:
            break
    # подошва — плоская: после вокселей и упрощения низ рваный, «зубцы» видны тёмной полосой
    for v in bm.verts:
        if v.co.z < p["sole_flat"]:
            v.co.z = 0.0
    moved = len(near)
    bm.normal_update(); bm.to_mesh(o.data); bm.free()
    # правый — зеркало по x
    bm = bmesh.new(); bm.from_mesh(o.data)
    geom = bmesh.ops.duplicate(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces))["geom"]
    nv = [g for g in geom if isinstance(g, bmesh.types.BMVert)]
    for v in nv:
        v.co.x = -v.co.x
    bmesh.ops.reverse_faces(bm, faces=[g for g in geom if isinstance(g, bmesh.types.BMFace)])
    bm.normal_update()
    me2 = bpy.data.meshes.new(NAME); bm.to_mesh(me2); bm.free()
    bpy.data.objects.remove(o, do_unlink=True)
    o = replace_obj(NAME, me2)
    smart_uv(o)
    attach(o, NAME + "_Mat")
    n = weights_from_body(o)
    return {"tris": tris(o), "scale": round(s, 4), "top": round(top, 3), "shear": [round(d.x, 3), round(d.y, 3)], "pushed": moved, "groups": n}


def paint():
    pal = {k: lin(v) for k, v in P["pal"].items()}
    o = bpy.data.objects[NAME]
    top = max(v.co.z for v in o.data.vertices)

    def col(Pp, N, M):
        c = np.tile(pal["leather"], (len(Pp), 1))
        c[Pp[:, 2] < P["sole_h"]] = pal["sole"]
        c[Pp[:, 2] > top - P["cuff_h"]] = pal["cuff"]
        fx = np.where(Pp[:, 0] > 0, 1, -1) * 0.11
        lx = Pp[:, 0] - fx
        front = (N[:, 1] < -0.35) & (Pp[:, 2] > 0.07) & (Pp[:, 2] < top - P["cuff_h"]) & (np.abs(lx) < 0.022)
        k = 38.0
        cross = (np.abs(((Pp[:, 2] * k + lx * k * 1.8) % 1) - 0.5) > 0.40) | (np.abs(((Pp[:, 2] * k - lx * k * 1.8) % 1) - 0.5) > 0.40)
        c[front & cross] = pal["lace"]
        toe = (N[:, 2] > 0.35) & (Pp[:, 2] < 0.09) & (Pp[:, 2] > P["sole_h"])
        c[toe] = c[toe] * 1.12
        return c
    return paint_item(o, col, 512, 51, TEX_DIR, ao_exclude=("Heroine_Body",))


res = build()
if TEX_DIR:
    res["texture"] = paint()
bpy.ops.wm.save_mainfile()
report("GENBOOTS", res)
