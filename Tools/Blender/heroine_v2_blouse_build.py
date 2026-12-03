# Героиня v2: рубаха (слой 2 «Верх», 07_PIPELINE §9.1) под любое тело на скелете Mixamo. Работает в фоне:
#   blender.exe --background <file.blend> --python Tools/Blender/heroine_v2_blouse_build.py -- <папка текстур>
# Как строится (концепт heroine_v2/12_blouse_skirt_flat, 02_blouse_stockings_on):
#  - основа — грани зон тела Z_Torso + Z_Arms (+ верх Z_Hips до пояса юбки: рубаха заправлена). Поэтому рубаха
#    точно повторяет тело, а прятать под ней можно ровно эти зоны: край рубахи = край зоны;
#  - торс отодвинут от тела на зазор, грудь «перекрыта» тканью (сглаживание + выталкивание наружу тела);
#  - рукав пышный: прибавка к радиусу растёт к середине предплечья и собирается в манжету у запястья,
#    снизу рукав провисает больше (ткань тянет вниз). Манжета продлена до запястья;
#  - края (ворот, манжеты, низ) — кромка-подворот, а не Solidify (граней втрое меньше);
#  - веса — с ближайшей точки тела: рубаха гнётся как тело, плечи не ломаются (А-поза).
# Почему скрипт, а не генератор: рубаха облегает именно это тело и должна закрывать ровно зоны тела;
# вещь из генератора пришлось бы подгонять к телу и всё равно перекладывать по зонам.
import bpy, bmesh, math
exec(open(r"C:\Unity_Projects\StealthCastle\Tools\Blender\heroine_v2_outfit_lib.py", encoding="utf8").read())

TEX_DIR = ARGV[0] if ARGV else None
NAME = "Heroine_Upper_Blouse"
P = dict(zones=("Z_Torso", "Z_Arms"), tuck_below_skirt_top=0.065,   # низ рубахи: под поясом юбки (пояс 6 см)
         gap=0.008, gap_tuck=0.003,       # заправленная часть прижата юбкой                       # зазор торса от тела (меньше — грани между вершинами уходят в тело: лопатки, поясница)
         sleeve_base=0.010,               # прибавка рукава у плеча
         puff=0.026, puff_at=0.66, puff_w=0.22,   # пышность рукава: сколько, где (доля плечо→запястье), ширина
         gather_from=0.84, gather_to=0.92, cuff=0.007,  # сборка в манжету и прибавка манжеты
         sag=0.6,                          # насколько низ рукава провисает больше верха
         cuff_len=0.03,                    # манжета дальше края зоны рук, м
         smooth_iters=8, lip_thick=0.003, lip_depth=0.014,
         shape_from="GenBlouse_raw",       # форма с модели генератора (объект после heroine_v2_gen_item_prep.py); нет — профиль выше
         shape_smooth=3, shape_tris=2300,  # сглаживание после переноса формы; итог в треугольниках до кромки
         side_from=0.72, side_to=0.93,     # бока торса (|sin угла|) — по телу: у генератора там прилегают рукава
         pal=dict(blouse=(106, 124, 84), cuff=(92, 108, 72), inner=(70, 82, 56), slit=(48, 54, 38)))


def arm_param(w, side):
    """доля плечо→запястье и точка на оси руки"""
    a, b, c = bh(side + "Arm"), bh(side + "ForeArm"), bh(side + "Hand")
    best = None
    for p0, p1, t0, t1 in ((a, b, 0.0, 0.5), (b, c, 0.5, 1.0)):
        seg = p1 - p0; u = max(0.0, min(1.0, (w - p0).dot(seg) / seg.length_squared))
        q = p0 + seg * u; d = (w - q).length
        if best is None or d < best[0]:
            best = (d, t0 + (t1 - t0) * u, q, seg.normalized())
    return best[1], best[2], best[3]


def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def ray_hits(bvh, o, d, maxd):
    """все пересечения луча по порядку (расстояния от начала)"""
    out = []; start = o.copy(); acc = 0.0
    for _ in range(8):
        h = bvh.ray_cast(start, d, maxd - acc)
        if h[0] is None:
            break
        acc += (h[0] - start).length + 1e-4; out.append(acc); start = h[0] + d * 1e-4
        if acc >= maxd:
            break
    return out


def outer_r(hits, pair=0.09):
    """наружная поверхность ткани: у оболочки попадания парами (изнанка, лицо) — берётся лицо первой пары"""
    if not hits:
        return None
    return hits[1] if len(hits) > 1 and hits[1] - hits[0] < pair else hits[0]


class GenShape:
    """форма вещи из генератора: радиус ткани торса (по высоте и углу) и рукава (по доле длины и углу).
    Модель генератора нормирована (около 2 по наибольшей стороне) и сшита под чужое тело — поэтому берётся не сетка,
    а форма: она переносится на сетку, которая уже сидит на этом теле (ворот, манжета, заправка — по зонам тела)."""
    def __init__(self, o, zneck, zwaist):
        me = o.data
        self.P = np.array([(o.matrix_world @ v.co)[:] for v in me.vertices])
        self.bvh = BVHTree.FromPolygons([Vector(c) for c in self.P], [tuple(f.vertices) for f in me.polygons])
        P = self.P
        self.top = float(P[:, 2].max())
        mid = P[np.abs(P[:, 0]) < 0.12]            # низ торса — по середине (рукава ниже, их не берём)
        self.hem = float(mid[:, 2].min())
        self.s = (zneck - zwaist) / (self.top - self.hem)          # метров на единицу генератора
        self.zneck = zneck
        self.cuff = {}
        for side, sx in (("Left", 1), ("Right", -1)):
            q = P[P[:, 0] * sx > 0.3]
            low = q[q[:, 2] < np.percentile(q[:, 2], 3)]
            self.cuff[side] = Vector(low.mean(0))
        self.yc_cache = {}

    def yc(self, zg):
        k = round(zg, 2)
        if k not in self.yc_cache:
            sl = self.P[(np.abs(self.P[:, 2] - zg) < 0.02) & (np.abs(self.P[:, 0]) < 0.12)]
            self.yc_cache[k] = float((sl[:, 1].min() + sl[:, 1].max()) / 2) if len(sl) else 0.0
        return self.yc_cache[k]

    def zg(self, z):
        return self.top - (self.zneck - z) / self.s

    def torso_r(self, z, th):
        zg = min(max(self.zg(z), self.hem + 0.02), self.top - 0.03)
        o = Vector((0, self.yc(zg), zg)); d = Vector((math.sin(th), -math.cos(th), 0))
        r = outer_r(ray_hits(self.bvh, o, d, 1.5))
        return None if r is None else r * self.s

    def sleeve_r(self, side, pivot_body, t, phi):
        G0 = Vector((pivot_body.x / self.s, self.yc(self.zg(pivot_body.z)), self.zg(pivot_body.z)))
        G1 = self.cuff[side]
        ax = (G1 - G0).normalized()
        up = Vector((0, 0, 1)) - ax * ax.z; up.normalize(); sd = ax.cross(up)
        o = G0 + (G1 - G0) * min(max(t, 0.0), 1.0)
        d = up * math.cos(phi) + sd * math.sin(phi)
        r = outer_r(ray_hits(self.bvh, o, d, 0.6), 0.06)
        return None if r is None else r * self.s


def build(p=P):
    rest()
    b = body(); me_b = b.data
    skirt_top = bh("Spine").z + 0.03          # как в heroine_v2_skirt_build.py
    ztuck = skirt_top - p["tuck_below_skirt_top"]
    keep_mats = {i for i, m in enumerate(me_b.materials) if any(m.name.endswith(z) for z in p["zones"])}
    hips_mat = next(i for i, m in enumerate(me_b.materials) if m.name.endswith("Z_Hips"))
    bm = bmesh.new(); bm.from_mesh(me_b)
    bm.transform(b.matrix_world)
    for lay in list(bm.verts.layers.deform):   # веса тела не копировать как есть: группы пересоздаются ниже
        bm.verts.layers.deform.remove(lay)
    kill = [f for f in bm.faces if not (f.material_index in keep_mats or (f.material_index == hips_mat and f.calc_center_median().z > ztuck))]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    # рукава — вдвое гуще (пышность и сборка видны в силуэте)
    arm_mat = next(i for i, m in enumerate(me_b.materials) if m.name.endswith("Z_Arms"))
    if p["shape_from"] and bpy.data.objects.get(p["shape_from"]):   # форма генератора: гуще вся рубаха (складки)
        arm_edges = list(bm.edges)
    else:
        arm_edges = list({e for f in bm.faces if f.material_index == arm_mat for e in f.edges})
    bmesh.ops.subdivide_edges(bm, edges=arm_edges, cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    for f in bm.faces:
        f.material_index = 0
    bm.normal_update()
    # --- вес «рука» у вершины (с тела): чем больше, тем сильнее профиль рукава
    wf = body_weights_fn()
    dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(b, dg, deform=False)
    imw = b.matrix_world.inverted(); mw3 = b.matrix_world.to_3x3()

    def armw(w):
        d = wf(w); tot = sum(d.values()) or 1
        L = sum(x for n, x in d.items() if n.startswith(PFX + "LeftArm") or n.startswith(PFX + "LeftFore") or n.startswith(PFX + "LeftHand")) / tot
        R = sum(x for n, x in d.items() if n.startswith(PFX + "RightArm") or n.startswith(PFX + "RightFore") or n.startswith(PFX + "RightHand")) / tot
        return ("Left", L) if L >= R else ("Right", R)

    src = bpy.data.objects.get(p["shape_from"]) if p["shape_from"] else None
    gs = GenShape(src, max(v.co.z for v in bm.verts if abs(v.co.x) < 0.1), skirt_top - 0.02) if src else None
    target = {}
    for v in bm.verts:
        w = v.co.copy()
        side, a = armw(w)
        loc, nrm, fi, dist = bvh.find_nearest(imw @ w)
        n = (mw3 @ nrm).normalized()
        off = n * p["gap"]
        if gs is not None:
            # торс: радиус ткани генератора от оси тела; бока — по телу (у генератора там рукава)
            yb = bh("Spine1").y
            th = math.atan2(w.x, -(w.y - yb))
            rb = math.hypot(w.x, w.y - yb)
            rg = gs.torso_r(w.z, th)
            k = smoothstep(p["side_from"], p["side_to"], abs(math.sin(th)))
            rt = rb + p["gap"] if rg is None else max(rg * (1 - k) + (rb + p["gap"] + 0.006) * k, rb + p["gap"])
            pt = Vector((0, yb, w.z)) + Vector((math.sin(th), -math.cos(th), 0)) * rt
            ps = pt
            if a > 0.05:
                t, q, ax = arm_param(w, side)
                up = Vector((0, 0, 1)) - ax * ax.z; up.normalize(); sd = ax.cross(up)
                rd = w - q; rd = rd - ax * rd.dot(ax); rbody = rd.length
                rd = rd.normalized() if rd.length > 1e-6 else n
                phi = math.atan2(rd.dot(sd), rd.dot(up))
                rsg = gs.sleeve_r(side, bh(side + "Arm"), t, phi)
                rs = max(rsg if rsg is not None else rbody + p["gap"], rbody + p["gap"])
                ps = q + rd * rs
            target[v] = pt * (1 - a) + ps * a
            continue
        if a > 0.05:
            t, q, ax = arm_param(w, side)
            rd = w - q; rd = rd - ax * rd.dot(ax)
            rd = rd.normalized() if rd.length > 1e-6 else n
            pf = p["sleeve_base"] + p["puff"] * math.exp(-((t - p["puff_at"]) / p["puff_w"]) ** 2)
            g = smoothstep(p["gather_from"], p["gather_to"], t)
            pf = pf * (1 - g) + p["cuff"] * g
            pf *= 1 + p["sag"] * max(0.0, -rd.z) * (1 - g)
            off = off * (1 - a) + rd * (p["gap"] + pf) * a
        target[v] = w + off
    for v, c in target.items():
        v.co = c
    # --- ткань перекрывает впадины (грудь, лопатки): сглаживание + не ближе зазора к телу
    border = {v for e in bm.edges if e.is_boundary for v in e.verts}
    zfree = skirt_top + 0.03   # ниже — рубаха заправлена: по телу с зазором, без сглаживания (иначе мостик через
                               # поясницу выводит ткань сквозь пояс юбки; зазор рубахи 8 мм < зазора юбки 14 мм)
    for _ in range(p["shape_smooth"] if gs is not None else p["smooth_iters"]):
        new = {}
        for v in bm.verts:
            if v in border or v.co.z < zfree:
                continue
            nb = [e.other_vert(v).co for e in v.link_edges]
            new[v] = v.co * 0.5 + sum(nb, Vector()) / len(nb) * 0.5
        for v, c in new.items():
            loc, nrm, fi, dist = bvh.find_nearest(imw @ c)
            L = b.matrix_world @ loc; n = (mw3 @ nrm).normalized()
            if (c - L).dot(n) < p["gap"]:
                c = c + n * (p["gap"] - (c - L).dot(n))
            v.co = c
    bvw = body_bvh_world()
    # --- манжета: край у запястья продлить вдоль руки
    for side, sx in (("Left", 1), ("Right", -1)):
        wrist = bh(side + "Hand")
        loop = [e for e in bm.edges if e.is_boundary and all(x.co.x * sx > 0.3 for x in e.verts)]
        if not loop:
            continue
        r = bmesh.ops.extrude_edge_only(bm, edges=loop)
        nv = [g for g in r["geom"] if isinstance(g, bmesh.types.BMVert)]
        t, q, ax = arm_param(wrist, side)
        for v in nv:
            v.co = v.co + ax * p["cuff_len"]
        # край манжеты — ровное кольцо поперёк руки
        c = sum((v.co for v in nv), Vector()) / len(nv)
        ring_loop(bm, nv, c, ax, bvw, p["cuff"] + p["gap"])
    # ворот и низ — ровные кольца (край зоны тела рваный)
    bnd = {v for e in bm.edges if e.is_boundary for v in e.verts}
    neck_v = [v for v in bnd if v.co.z > 1.2 and abs(v.co.x) < 0.12]
    if neck_v:   # ворот: высота сглажена вдоль края (не «водолазка» по самой высокой точке), радиус — тело + зазор
        nc = Vector((0, bh("Neck").y, 0))
        neck_v.sort(key=lambda v: math.atan2(v.co.x, -(v.co.y - nc.y)))
        z0 = [v.co.z for v in neck_v]; k = len(z0)
        zs = [sum(z0[(i + d) % k] for d in range(-4, 5)) / 9 + 0.006 for i in range(k)]
        for v, z in zip(neck_v, zs):
            ring_loop(bm, [v], Vector((0, nc.y, z)), Vector((0, 0, 1)), bvw, p["gap"] + 0.002)
    hem_v = [v for v in bnd if v.co.z < ztuck + 0.05 and abs(v.co.x) < 0.22]
    if hem_v:
        ring_loop(bm, hem_v, Vector((bh("Hips").x, bh("Hips").y, ztuck)), Vector((0, 0, 1)), bvw, p["gap_tuck"])
    # последний проход: ни одна вершина не ближе зазора к телу (после колец ворота и манжет)
    for v in bm.verts:
        loc, nrm, fi, dist = bvw.find_nearest(v.co)
        d = (v.co - loc).dot(nrm)
        g = p["gap_tuck"] + (p["gap"] - p["gap_tuck"]) * smoothstep(skirt_top - 0.01, zfree, v.co.z)
        if v.co.z < zfree or d < g:
            v.co = v.co + nrm * (g - d)
    bm.normal_update()
    me = bpy.data.meshes.new(NAME); bm.to_mesh(me); bm.free()
    o = replace_obj(NAME, me)
    flip_outward(me, lambda c: Vector((0, 0.0, c.z)) if abs(c.x) < 0.17 else Vector((math.copysign(0.17, c.x), 0.0, c.z)))
    if gs is not None and tris(o) > p["shape_tris"]:     # упрощение до бюджета (края держатся)
        select_only(o)
        d = o.modifiers.new("dec", "DECIMATE"); d.ratio = p["shape_tris"] / tris(o); d.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="dec")
    lip(o, p["lip_thick"], p["lip_depth"])
    smart_uv(o)
    attach(o, NAME + "_Mat")
    n = weights_from_body(o)
    return {"tris": tris(o), "groups": n, "ztuck": round(ztuck, 3),
            "gen": None if gs is None else {"s": round(gs.s, 4), "top": round(gs.top, 3), "hem": round(gs.hem, 3),
                                            "cuffL": [round(x, 3) for x in gs.cuff["Left"]]}}


def paint():
    pal = {k: lin(v) for k, v in P["pal"].items()}
    neck = bh("Neck")

    def col(Pp, N, M):
        c = np.tile(pal["blouse"], (len(Pp), 1))
        ax = np.abs(Pp[:, 0])
        c[ax > 0.40] = pal["cuff"]                                            # манжеты
        # внутренняя сторона (кромка-подворот): нормаль смотрит к оси тела/руки
        c[M == 1] = pal["inner"]                                              # изнанка (кромка-подворот)
        slit = (np.abs(Pp[:, 0]) < 0.0045) & (Pp[:, 2] > neck.z - 0.07) & (Pp[:, 2] < neck.z + 0.02) & (Pp[:, 1] < 0)
        c[slit] = pal["slit"]                                                 # разрез ворота (концепт)
        # сборка у манжет и плеча: продольные складки
        ph = np.arctan2(Pp[:, 2] - 1.15, Pp[:, 1])
        c *= (1 + 0.07 * np.sin(ph * 14) * (ax > 0.33))[:, None]
        return c
    return paint_item(bpy.data.objects[NAME], col, 512, 41, TEX_DIR, ao_exclude=("Heroine_Body",))


res = build()
if TEX_DIR:
    res["texture"] = paint()
bpy.ops.wm.save_mainfile()
report("BLOUSE", res)
