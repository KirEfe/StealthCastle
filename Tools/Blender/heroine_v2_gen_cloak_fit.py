# Героиня v2: плащ с пелериной и капюшоном из модели генератора (glb с текстурой) на genC (слой 6 «Плащ», 07_PIPELINE §9.1).
#   blender.exe --background <file.blend> --python Tools/Blender/heroine_v2_gen_cloak_fit.py -- <папка текстур> <плащ.glb>
# Как садится:
#  1. масштаб — по высоте: плечо пелерины генератора -> плечо тела, подол -> hem_z (концепт: середина голени);
#     спина плаща на высоте лопаток — за спиной рубахи с зазором;
#  2. упрощение до бюджета; выталкивание из внутренних слоёв (тело, рубаха, юбка, пояс с сумкой, волосы) — КРОМЕ рук:
#     в А-позе руки проходят сквозь бока плаща, выталкивание поставило бы плащ «палаткой» вокруг рук и так застыло бы;
#  3. развёртка, запекание цвета с модели генератора;
#  4. веса по правилам свободной одежды (§9.1): верх (пелерина, капюшон, плечи) — с костей спины, шеи и ключиц
#     (без рук и головы); ниже chain_top — только свои цепочки cloak_<цепь>_<кость> (родитель Spine2), ноги не входят.
# Прячет: ничего.
import bpy, bmesh, math
exec(open(r"C:\Unity_Projects\StealthCastle\Tools\Blender\heroine_v2_outfit_lib.py", encoding="utf8").read())

TEX_DIR = ARGV[0] if ARGV else None
SRC_GLB = ARGV[1]
NAME = "Heroine_Cloak_Base"
P = dict(gen_shoulder_z=0.95,     # высота плеча пелерины в модели генератора (её единицы)
         hem_z=0.24,              # подол спереди, м (концепт: середина голени)
         back_gap=0.02,           # спина плаща за спиной рубахи на высоте лопаток, м
         gap=0.010, push_depth=0.04,
         radial_from=0.15, spread_keep=0.03, spread_fade=0.08,   # радиальное выталкивание груди/капюшона, м
         sheet_dot=-0.4,          # LOD1 — один лицевой слой: грань убирается, если нормаль·(от оси) < sheet_dot (изнанка)
         stretch_from=1.0, stretch_y0=-0.14, stretch_y1=0.04, skirt_cover=0.03,  # задний подол ниже юбки
         tris=3600, tex=1024, lod0_tris=16000,
         arm_x=0.19,              # рубаха дальше |x| — рукава, из них не выталкивать
         chain_top=1.12, chain_blend=0.12, chains=9, bones=4, chain_span=150.0)


def push_targets(belt=True):
    """внешние поверхности внутренних слоёв без рук (мировые координаты) -> BVH;
    belt=False — без пояса с сумкой (радиальное выталкивание: сумка висит в разрезе плаща поверх него, как на концепте)"""
    co, polys = [], []

    def add(o, keep_face):
        me = o.data; base = len(co)
        co.extend(o.matrix_world @ v.co for v in me.vertices)
        polys.extend(tuple(base + i for i in f.vertices) for f in me.polygons if keep_face(o, f))
    b = body(); bm_ = b.data
    arm_mats = {i for i, m in enumerate(bm_.materials) if m.name.endswith(("Z_Arms", "Z_Hands"))}
    add(b, lambda o, f: f.material_index not in arm_mats)
    for n in ("Heroine_Upper_Blouse", "Heroine_Lower_Skirt", "Heroine_Belt_Satchel", "Heroine_Hair_Free", "Heroine_Hair_Hat"):
        o = bpy.data.objects.get(n)
        if o is None or (not belt and n == "Heroine_Belt_Satchel"):
            continue
        if n == "Heroine_Upper_Blouse":
            add(o, lambda o, f: abs((o.matrix_world @ f.center).x) < P["arm_x"])
        else:
            add(o, lambda o, f: True)
    return BVHTree.FromPolygons(co, polys)


def body_axis():
    """ось тела по высоте (кости Hips..Head) -> функция z -> точка оси"""
    ax = sorted((bh(n) for n in ("Hips", "Spine", "Spine1", "Spine2", "Neck", "Head")), key=lambda q: q.z)
    def axis(z):
        if z <= ax[0].z: return Vector((ax[0].x, ax[0].y, z))
        for a, b in zip(ax, ax[1:]):
            if z <= b.z:
                q = a.lerp(b, (z - a.z) / max(b.z - a.z, 1e-6)); return Vector((q.x, q.y, z))
        return Vector((ax[-1].x, ax[-1].y, z))
    return axis


def outer_sheet(bm, min_dot):
    """LOD1 «игра»: оставить только лицевой слой ткани (нормаль смотрит от оси тела), изнанку и торцы убрать.
    Плащ генератора — толстая оболочка; при упрощении до игрового бюджета ребро грани (~5 см) больше толщины ткани,
    лицо и изнанка схлопываются и подол рвётся «зубцами». Один слой + двусторонний материал — обычная ткань в играх."""
    # торцы (подвёрнутый край пелерины, подол) оставляем — иначе граница слоя выходит «зубцами»;
    # убираем только явную изнанку (нормаль к телу) и сглаживаем выбор по соседям (большинство) — ровная граница
    axis = body_axis()
    keep = {}
    for f in bm.faces:
        c = f.calc_center_median(); d = c - axis(c.z); d.z = 0
        keep[f] = d.length >= 1e-4 and f.normal.dot(d.normalized()) >= min_dot
    for _ in range(3):
        nk = {}
        for f in bm.faces:
            nb = {g for e in f.edges for g in e.link_faces if g is not f}
            votes = sum(keep[g] for g in nb) + keep[f]
            nk[f] = votes * 2 > len(nb) + 1
        keep = nk
    drop = [f for f, k in keep.items() if not k]
    bmesh.ops.delete(bm, geom=drop, context="FACES")
    # мелкие обрывки торцов
    seen, isl = set(), []
    for f in bm.faces:
        if f in seen: continue
        st, cur = [f], []
        seen.add(f)
        while st:
            g = st.pop(); cur.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h not in seen: seen.add(h); st.append(h)
        isl.append(cur)
    small = [g for c in isl if len(c) < 200 for g in c]
    bmesh.ops.delete(bm, geom=small, context="FACES")
    return len(drop) + len(small)


def back_hem_stretch(bm, p):
    """У плаща генератора подол сзади выше, чем спереди, — юбка выглядывает из-под него (на концепте закрыта).
    Ниже талии тянем вниз только заднюю половину: k(y) плавно от 1 (перед) до k (спина),
    так что задний подол уходит ниже подола юбки на skirt_cover; перед и ширина не меняются."""
    sk = bpy.data.objects.get("Heroine_Lower_Skirt")
    if sk is None:
        return 1.0
    ws = [sk.matrix_world @ v.co for v in sk.data.vertices]
    sk_hem = min(q.z for q in ws if q.y > 0.03)          # подол юбки сзади
    zw = p["stretch_from"]
    back = [v.co.z for v in bm.verts if v.co.y > 0.06 and abs(v.co.x) < 0.18 and v.co.z < 0.6]
    if not back:
        return 1.0
    # задний подол — нижний край задней стороны: верхний процентиль минимумов по столбцам x
    cols = {}
    for v in bm.verts:
        if v.co.y > 0.06 and abs(v.co.x) < 0.18:
            k_ = round(v.co.x / 0.03); cols[k_] = min(cols.get(k_, 9), v.co.z)
    b_hem = max(cols.values())                            # самый высокий участок заднего подола
    k = (zw - (sk_hem - p["skirt_cover"])) / max(zw - b_hem, 1e-3)
    if k <= 1.0:
        return 1.0
    for v in bm.verts:
        if v.co.z < zw:
            kk = 1 + (k - 1) * smoothstep(p["stretch_y0"], p["stretch_y1"], v.co.y)
            v.co.z = zw - (zw - v.co.z) * kk
    return k


def radial_push(bm, bvw, p):
    """Глубокое проникновение (грудь в пелерине, волосы в капюшоне): луч от оси тела наружу по горизонтали;
    вершина ближе внешней поверхности внутренних слоёв (+ gap) — выносится наружу по лучу.
    Сдвиг расползается на соседей в радиусе spread_keep без ослабления (обе стороны толстой ткани едут вместе)
    и дальше затухает до spread_fade — без ступенек. Ближайшая точка тут не годится: при погружении на 10+ см
    ближайшей оказывается чужая сторона, и ткань рвётся дырой (2026-12-04)."""
    from mathutils.kdtree import KDTree
    axis = body_axis()
    vs = [v for v in bm.verts]
    need, dirs = {}, {}
    for v in vs:
        if v.co.z < p["radial_from"]:
            continue
        c = axis(v.co.z)
        d = v.co - c; d.z = 0; r = d.length
        if r < 1e-4:
            continue
        d /= r; dirs[v] = d
        h = bvw.ray_cast(c + d * 0.6, -d, 0.6)
        if h[0] is None:
            continue
        R = 0.6 - h[3]
        if r < R + p["gap"]:
            need[v] = R + p["gap"] - r
    if not need:
        return 0
    kd = KDTree(len(need))
    nv = list(need)
    for i, v in enumerate(nv):
        kd.insert(v.co, i)
    kd.balance()
    keep, fade = p["spread_keep"], p["spread_fade"]
    moved = 0
    for v in vs:
        if v not in dirs:
            continue
        m = 0.0
        for co, i, dist in kd.find_range(v.co, keep + fade):
            m = max(m, need[nv[i]] * (1.0 - max(0.0, dist - keep) / fade))
        if m > 0:
            v.co += dirs[v] * m; moved += 1
    return moved


def inner_points():
    """точки внутренних слоёв без рук — для обратной проверки"""
    b = body(); me = b.data
    arm = {i for i, m in enumerate(me.materials) if m.name.endswith(("Z_Arms", "Z_Hands"))}
    arm_v = {v for f in me.polygons if f.material_index in arm for v in f.vertices}
    body_pts = []
    used = {v for f in me.polygons for v in f.vertices} - arm_v
    m3 = b.matrix_world.to_3x3()
    for i in used:
        v = me.vertices[i]; body_pts.append((b.matrix_world @ v.co, (m3 @ v.normal).normalized()))
    other = []
    for n in ("Heroine_Upper_Blouse", "Heroine_Lower_Skirt", "Heroine_Belt_Satchel", "Heroine_Hair_Free", "Heroine_Hair_Hat"):
        o = bpy.data.objects.get(n)
        if o is not None:
            other.append((o, (lambda o, w: abs(w.x) < P["arm_x"]) if n == "Heroine_Upper_Blouse" else None))
    return body_pts + surface_points(other)


def build(p=P):
    rest()
    src = import_gen(SRC_GLB, "GenCloak_src")
    bm = bmesh.new(); bm.from_mesh(src.data)
    zsh = (bh("LeftArm").z + bh("LeftShoulder").z) / 2 + 0.03
    s = (zsh - p["hem_z"]) / p["gen_shoulder_z"]
    bm.transform(Matrix.Translation(Vector((0, 0, p["hem_z"]))) @ Matrix.Scale(s, 4))
    # спина: на высоте лопаток — за рубахой
    zb = bh("Spine2").z - 0.02
    bl = bpy.data.objects.get("Heroine_Upper_Blouse") or body()
    back_b = max((bl.matrix_world @ v.co).y for v in bl.data.vertices if abs((bl.matrix_world @ v.co).z - zb) < 0.03
                 and abs((bl.matrix_world @ v.co).x) < 0.08)
    sl = [v.co for v in bm.verts if abs(v.co.z - zb) < 0.03 and abs(v.co.x) < 0.08 and v.co.y > 0]
    back_c = min(c.y for c in sl)      # изнанка спины плаща (ближняя к телу сторона)
    bm.transform(Matrix.Translation(Vector((0, back_b + p["back_gap"] - back_c, 0))))
    back_k = back_hem_stretch(bm, p)
    radial = radial_push(bm, push_targets(belt=False), p)
    bm.to_mesh(src.data); bm.free()
    hi = src
    me = hi.data.copy(); me.name = NAME
    o = replace_obj(NAME, me); o.data.materials.clear()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.normal_update()
    dropped = outer_sheet(bm, p["sheet_dot"])
    bm.to_mesh(me); bm.free()
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    select_only(o)
    d = o.modifiers.new("dec", "DECIMATE"); d.ratio = p["tris"] / tris(o); d.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="dec")
    # доводка выталкиванием к ближайшей поверхности (плечи сверху, мелкие касания)
    bvw = push_targets()
    bm = bmesh.new(); bm.from_mesh(o.data)
    pushed = 0
    for _ in range(3):
        moved = {}
        for v in bm.verts:
            loc, nrm, fi, dist = bvw.find_nearest(v.co, p["push_depth"] + 0.05)
            if loc is None:
                continue
            dd = (v.co - loc).dot(nrm)
            # глубина до 15 см: пелерина генератора сшита под плоскую грудь и уходит в рубаху глубже 6 см (2026-12-04)
            if -p["push_depth"] < dd < p["gap"]:
                moved[v] = nrm * (p["gap"] - dd)
        if not moved:
            break
        pushed += len(moved)
        for v, m in moved.items():
            v.co += m
        # сглаживание сдвига по соседям — без ступенек
        for v in list(moved):
            for e in v.link_edges:
                u = e.other_vert(v)
                if u not in moved:
                    u.co += moved[v] * 0.5 / max(len(u.link_edges), 1)
    bm.normal_update(); bm.to_mesh(o.data); bm.free()
    smart_uv(o, margin=0.006)
    img, miss = bake_from(hi, o, NAME, p["tex"], TEX_DIR, exact=None, wide=(0.012, 0.035))
    o0, _ = make_lod0(hi, NAME + "_LOD0", p["lod0_tris"], p["gap"], bvw, tex=2048, out_dir=TEX_DIR)
    bpy.data.objects.remove(hi, do_unlink=True)
    attach(o, NAME + "_Mat"); use_texture(o, img)
    # цепочки
    W = [(o.matrix_world @ v.co) for v in o.data.vertices]
    yc = bh("Spine").y
    def ang(q):
        return math.degrees(math.atan2(q.x, q.y - yc))      # 0 — спина, ±180 — перед
    N, K = p["chains"], p["bones"]
    angs = [-p["chain_span"] + 2 * p["chain_span"] * i / (N - 1) for i in range(N)]
    ztop, hem = p["chain_top"], min(q.z for q in W)
    zj = [ztop - (ztop - hem) * k / K for k in range(K + 1)]
    step = 2 * p["chain_span"] / (N - 1)
    joints = []
    for a in angs:
        js = []
        for z in zj:
            sl = [q for q in W if abs(((ang(q) - a + 180) % 360) - 180) < step / 2 and abs(q.z - z) < 0.05]
            if not sl:
                sl = sorted(W, key=lambda q: abs(((ang(q) - a + 180) % 360) - 180) + abs(q.z - z) * 100)[:6]
            js.append(Vector((sum(q.x for q in sl) / len(sl), sum(q.y for q in sl) / len(sl), z)))
        joints.append(js)
    r = rig(); select_only(r)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = r.data.edit_bones
    for b in [b for b in eb if b.name.startswith("cloak_")]:
        eb.remove(b)
    imw = r.matrix_world.inverted()
    for c, js in enumerate(joints):
        prev = eb[PFX + "Spine2"]
        for k in range(K):
            b = eb.new("cloak_%d_%d" % (c, k)); b.head = imw @ js[k]; b.tail = imw @ js[k + 1]
            b.parent = prev; b.use_connect = k > 0; b.use_deform = True; prev = b
    bpy.ops.object.mode_set(mode="OBJECT")
    # веса
    allowed = lambda n: any(t in n for t in ("Spine", "Neck", "Shoulder")) and "Arm" not in n
    wf = body_weights_fn(only=allowed)
    for ob in (o, o0):
        set_weights(ob, cloak_weights([(ob.matrix_world @ v.co) for v in ob.data.vertices], wf, angs, ang, ztop, hem, step, N, K, p))
    return {"tris": tris(o), "lod0_tris": tris(o0), "scale": round(s, 4), "zsh": round(zsh, 3), "hem": round(hem, 3), "back_k": round(back_k, 3), "radial": radial, "sheet_dropped": dropped, "pushed": pushed, 
            "bake_miss": round(miss, 4), "chains": N, "bones": K}


def cloak_weights(W, wf, angs, ang, ztop, hem, step, N, K, p):
    per = []
    for q in W:
        al = smoothstep(ztop - p["chain_blend"], ztop, q.z)
        wts = {}
        if al > 0:
            for k_, x in (wf(q) or {PFX + "Spine2": 1.0}).items():
                wts[k_] = wts.get(k_, 0) + x * al
        if al < 1:
            a = max(min(ang(q), angs[-1]), angs[0])
            ci = min(int((a - angs[0]) / step), N - 2); fa = (a - angs[ci]) / step
            t = (ztop - q.z) / (ztop - hem) * K
            hats = [max(0.0, 1 - abs(t - (k + 0.5))) for k in range(K)]
            if t <= 0.5:
                hats[0] = 1.0
            if t >= K - 0.5:
                hats[-1] = 1.0
            sh = sum(hats) or 1.0
            for cc, wc in ((ci, 1 - fa), (ci + 1, fa)):
                for k, hk in enumerate(hats):
                    x = (1 - al) * wc * hk / sh
                    if x > 1e-3:
                        n_ = "cloak_%d_%d" % (cc, k); wts[n_] = wts.get(n_, 0) + x
        per.append(wts)
    return per


res = build()
bpy.ops.wm.save_mainfile()
report("CLOAK", res)
