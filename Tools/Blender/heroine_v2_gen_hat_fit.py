# Героиня v2: шляпа из модели генератора (glb с текстурой) на голову genC (слой 7 «Голова», 07_PIPELINE §9.1).
#   blender.exe --background <file.blend> --python Tools/Blender/heroine_v2_gen_hat_fit.py -- <папка текстур> <шляпа.glb>
# Шляпа — жёсткая вещь, садится напрямую:
#  1. масштаб — по полям: диаметр полей = brim_k × ширина головы с волосами (на концепте ≈ 1,7–1,9);
#     тулья тогда выходит по ширине черепа — шляпа сидит до лба, как на концепте;
#  2. центр — по центру головы, низ полей — на высоте лба (brim_z от макушки), наклон назад (перед полей выше);
#     кончик генератора смотрит назад (+Y) — так и на концепте;
#  3. волосы «под шляпу» (Heroine_Hair_Hat) прижимаются внутрь тульи — вариант волос для того и существует;
#     голова тела, если торчит, выталкивает тулью;
#  4. упрощение до бюджета, развёртка, запекание цвета с модели генератора;
#  5. веса: всё — кость Head, кончик — своя цепочка hat_0 → hat_1 (родитель Head): код может дать ей пружину.
# Прячет: ничего; меняет волосы на «под шляпу».
import bpy, bmesh, math
exec(open(r"C:\Unity_Projects\StealthCastle\Tools\Blender\heroine_v2_outfit_lib.py", encoding="utf8").read())

TEX_DIR = ARGV[0] if ARGV else None
SRC_GLB = ARGV[1]
NAME = "Heroine_Hat_Witch"
P = dict(brim_k=1.85,            # диаметр полей / ширина головы с волосами
         brim_below_top=0.10,     # низ полей (в центре) ниже макушки волос, м
         tilt=-9.0,               # наклон, градусы: задний край полей ниже переднего
         tris=1100, tex=512, lod0_tris=6000,
         hair_gap=0.006,          # волосы внутри тульи не ближе к ней, м
         skull_gap=0.004,
         tip_from=0.50, tip_mid=0.78)   # где начинается цепочка кончика (доля высоты шляпы)


def head_pts():
    out = []
    for on in ("Heroine_Hair_Hat", "Heroine_Body"):
        o = bpy.data.objects[on]; me = o.data
        vs = {v for f in me.polygons for v in f.vertices}
        out += [o.matrix_world @ me.vertices[i].co for i in vs]
    return [q for q in out if q.z > 1.45]


def build(p=P):
    rest()
    src = import_gen(SRC_GLB, "GenHat_src")
    bm = bmesh.new(); bm.from_mesh(src.data)
    co = [v.co for v in bm.verts]
    gr = max(math.hypot(c.x, c.y) for c in co)              # радиус полей генератора
    gh = max(c.z for c in co)
    hp = head_pts()
    hw = max(q.x for q in hp) - min(q.x for q in hp)
    s = p["brim_k"] * hw / 2 / gr
    hair = bpy.data.objects["Heroine_Hair_Hat"]
    top = max((hair.matrix_world @ v.co).z for v in hair.data.vertices)
    cx = (max(q.x for q in hp) + min(q.x for q in hp)) / 2
    up = [q for q in hp if q.z > top - 0.08]
    cy = (max(q.y for q in up) + min(q.y for q in up)) / 2
    M = (Matrix.Translation(Vector((cx, cy, top - p["brim_below_top"]))) @ Matrix.Rotation(math.radians(p["tilt"]), 4, "X")
         @ Matrix.Scale(s, 4))
    bm.transform(M)
    bm.to_mesh(src.data); bm.free()
    hi = src
    # низкая: сварка швов развёртки, упрощение
    me = hi.data.copy(); me.name = NAME
    o = replace_obj(NAME, me)
    o.data.materials.clear()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(me); bm.free()
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    select_only(o)
    d = o.modifiers.new("dec", "DECIMATE"); d.ratio = p["tris"] / tris(o); d.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="dec")
    # голова тела торчит — выталкивает тулью
    bvw = body_bvh_world()
    bm = bmesh.new(); bm.from_mesh(o.data)
    pushed = 0
    for v in bm.verts:
        loc, nrm, fi, dist = bvw.find_nearest(v.co, 0.05)
        if loc is not None and v.co.z > 1.5:
            dd = (v.co - loc).dot(nrm)
            if -0.03 < dd < p["skull_gap"]:
                v.co += nrm * (p["skull_gap"] - dd); pushed += 1
    bm.normal_update(); bm.to_mesh(o.data); bm.free()
    # волосы «под шляпу» — внутрь тульи: луч от оси головы через вершину; дальше стенки шляпы — прижать
    hb = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
    if hair.data.users > 1:            # своя копия: правим только вариант «под шляпу»
        hair.data = hair.data.copy()
    hme = hair.data; inv = hair.matrix_world.inverted(); squeezed = 0
    zb = top - p["brim_below_top"] - 0.03
    for v in hme.vertices:
        w = hair.matrix_world @ v.co
        if w.z < zb:
            continue
        c = Vector((cx, cy, w.z)); r = w - c; L = r.length
        if L < 1e-6:
            continue
        h = hb.ray_cast(c, r / L, 0.5)
        if h[0] is not None:
            rh = (h[0] - c).length
            if L > rh - p["hair_gap"]:
                v.co = inv @ (c + r / L * max(rh - p["hair_gap"], 0.01)); squeezed += 1
    smart_uv(o)
    img, miss = bake_from(hi, o, NAME, p["tex"], TEX_DIR, exact=None, wide=(0.01, 0.03))
    # LOD0 «витрина» (инвентарь): та же посадка, больше граней, текстура 1024
    o0, _ = make_lod0(hi, NAME + "_LOD0", p["lod0_tris"], p["skull_gap"], body_bvh_world(), tex=1024, out_dir=TEX_DIR, z_from=1.5)
    bpy.data.objects.remove(hi, do_unlink=True)
    attach(o, NAME + "_Mat"); use_texture(o, img)
    # кость кончика
    zs = [(o.matrix_world @ v.co) for v in o.data.vertices]
    zmin = min(q.z for q in zs); H = max(q.z for q in zs) - zmin
    def ring_c(t):
        sl = [q for q in zs if abs(q.z - (zmin + t * H)) < 0.015 * max(H, 0.1)] or zs
        return Vector((sum(q.x for q in sl) / len(sl), sum(q.y for q in sl) / len(sl), zmin + t * H))
    tipv = max(zs, key=lambda q: q.z)
    far = max(zs, key=lambda q: (q - ring_c(p["tip_mid"])).length if q.z > zmin + p["tip_mid"] * H else -1)
    j0, j1, j2 = ring_c(p["tip_from"]), ring_c(p["tip_mid"]), far
    r = rig(); select_only(r)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = r.data.edit_bones
    for b in [b for b in eb if b.name.startswith("hat_")]:
        eb.remove(b)
    imw = r.matrix_world.inverted()
    b0 = eb.new("hat_0"); b0.head = imw @ j0; b0.tail = imw @ j1; b0.parent = eb[PFX + "Head"]; b0.use_deform = True
    b1 = eb.new("hat_1"); b1.head = imw @ j1; b1.tail = imw @ j2; b1.parent = b0; b1.use_connect = True; b1.use_deform = True
    bpy.ops.object.mode_set(mode="OBJECT")
    # веса: Head; кончик — плавно на hat_0 и hat_1 по высоте (одинаково для LOD1 и LOD0)
    for ob in (o, o0):
        per = []
        for q in (ob.matrix_world @ v.co for v in ob.data.vertices):
            t = (q.z - zmin) / H
            a = smoothstep(p["tip_from"] - 0.08, p["tip_from"] + 0.08, t)
            b_ = smoothstep(p["tip_mid"] - 0.06, p["tip_mid"] + 0.08, t)
            wts = {PFX + "Head": 1 - a}
            if a > 0:
                wts["hat_0"] = a * (1 - b_)
                wts["hat_1"] = a * b_
            per.append({k: x for k, x in wts.items() if x > 1e-3})
        set_weights(ob, per)
    return {"tris": tris(o), "scale": round(s, 4), "head_w": round(hw, 3), "brim_d": round(2 * gr * s, 3),
            "brim_z": round(top - p["brim_below_top"], 3), "pushed": pushed, "hair_squeezed": squeezed,
            "lod0_tris": tris(o0), "bake_miss": round(miss, 4), "tip": [round(x, 3) for x in tipv]}


res = build()
bpy.ops.wm.save_mainfile()
report("HAT", res)
