# Героиня v2: юбка, сшитая как ткань по выкройке концепта (heroine_v2/12_blouse_skirt_flat, 03_skirt_on).
#   blender.exe --background <file.blend> --python Tools/Blender/heroine_v2_skirt_cloth.py -- <папка текстур> [<сохранить как .blend>] [sim]
#   sim — только прогон ткани (без LOD, росписи и весов) — для подбора драпировки.
# Почему так (решение автора 2026-12-04: вещи должны быть приятны вблизи — в инвентаре, при смене одежды):
#   старая юбка была заранее выгнутым колоколом + 10 кадров ткани; дальше она «опадала в трубу», и прогон обрывали —
#   отсюда гладкие резиновые волны без сборки. Здесь наоборот — как у портного:
#  1. выкройка: пояс-лента (жёсткая, по телу) + полотнище-трапеция. Ширина полотнища у пояса = top_fullness × обхват
#     талии (лишняя ткань собирается в сборку), у подола — hem_len по кругу (расклёш);
#  2. состояние покоя ткани (rest shape key) — гладкая трапеция без единой складки. Складки рождаются сами:
#     от сборки у пояса и от веса ткани, упираясь в тело и ноги. Ткань считается до успокоения (не обрывается);
#  3. развёртка — сама выкройка (u — высота от подола, v — по кругу): кайма подола — ровная полоса;
#  4. LOD0 «витрина» — сетка прогона + толщина ткани; LOD1 «игра» — один слой, упрощён (материал двусторонний).
# Высоты — от костей модели: пояс = Spine + 6,5 см (самое узкое место талии, под ремнём — как на концепте), подол = щиколотка + hem_frac до колена.
import bpy, bmesh, math, os
exec(open(r"C:\Unity_Projects\StealthCastle\Tools\Blender\heroine_v2_outfit_lib.py", encoding="utf8").read())

TEX_DIR = ARGV[0] if ARGV else None
SAVE_AS = ARGV[1] if len(ARGV) > 1 and ARGV[1].endswith(".blend") else None
SIM_ONLY = "sim" in ARGV
NAME = "Heroine_Lower_Skirt"
P = dict(top_above_spine=0.065, band=0.055,          # пояс-лента: верх от кости Spine, высота, м
         band_gap=0.012,                            # ткань над рубахой/телом, м — БОЛЬШЕ зоны столкновения (body_dist + 0,003):
                                                    # иначе ткань с первого кадра внутри зоны, её мнёт и дёргает без конца
         hip_below_joint=0.035, hem_frac=0.75,      # линия бёдер; подол (концепт: ниже колена ≈ 0,35 м)
         top_fullness=1.15, ease=0.05, pleat_open=0.04,              # защипы у пояса (+15%, к бёдрам — 0), свобода по фигуре
         hem_len=2.2,                              # длина подола по кругу, м (концепт: эллипс 0,55×0,42 + складки)
         hem_rx=0.26, hem_ry=0.20,                  # стартовая форма подола (полуоси), м — ткань уйдёт от неё сама
         gather_start=0.006,                        # стартовая глубина сборки у пояса, м (дальше — сама ткань)
         bend_top=0.3, bend_ramp=0.12,             # изгиб у пояса = 30% (мягкие защипы), полный — на 12 см ниже бёдер
         gathers=14, around=112, row_step=0.015,    # сборок, вершин по кругу (6 на сборку), шаг рядов
         use_bend_group=1, fitted_rest=1, self_coll=1, blouse_coll=0, petticoat=0,   # рубаха НЕ препятствие: о её открытый край ткань мнётся в оборку
         frames=90, mass=0.25, tension=20.0, compression=20.0, shear=5.0, bending=4.0, air=4.0,
         self_dist=0.003, body_dist=0.004,
         thickness=0.003, lod1_tris=2400, tex=1024, hem_band=0.06)


for _a in ARGV:      # переопределение параметров для подбора: имя=значение
    if "=" in _a:
        _k, _v = _a.split("=", 1); P[_k] = type(P[_k])(float(_v)) if not isinstance(P[_k], bool) else _v == "1"
P.setdefault("use_bend_group", 1)
P.setdefault("fitted_rest", 1)


def perim(rs, ths, c):
    pts = [(c[0] + math.sin(t) * r, c[1] - math.cos(t) * r) for r, t in zip(rs, ths)]
    return sum(math.dist(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts)))


def solve_amp(rb, g, W, ths, c):
    """амплитуда сборки: периметр ряда rb + a·g = W"""
    if perim(rb, ths, c) >= W:
        return 0.0
    lo, hi = 0.0, 0.25
    for _ in range(40):
        m = (lo + hi) / 2
        if perim([r + m * x for r, x in zip(rb, g)], ths, c) < W: lo = m
        else: hi = m
    return (lo + hi) / 2


def build(p=P):
    rest()
    b = body(); r = rig()
    hips = bh("Hips"); C = (hips.x, hips.y)
    ztop = bh("Spine").z + p["top_above_spine"]; zband = ztop - p["band"]
    zhip = (bh("LeftUpLeg").z + bh("RightUpLeg").z) / 2 - p["hip_below_joint"]
    knee = (bh("LeftLeg").z + bh("RightLeg").z) / 2; ankle = (bh("LeftFoot").z + bh("RightFoot").z) / 2
    zhem = ankle + p["hem_frac"] * (knee - ankle)
    k = max((b.matrix_world @ v.co).z for v in b.data.vertices) / 1.67
    # внешняя поверхность тела + рубахи (луч снаружи внутрь с 0,4 м: кисти в А-позе дальше)
    # руки и рукава не в счёт: в А-позе кисти на уровне пояса, луч цеплял их и тянул пояс «крыльями» (2026-12-04)
    co, polys = [], []
    arm_m = {i for i, m in enumerate(b.data.materials) if m.name.endswith(("Z_Arms", "Z_Hands"))}
    for o in (b, bpy.data.objects.get("Heroine_Upper_Blouse")):
        if o is None: continue
        base = len(co); co += [o.matrix_world @ v.co for v in o.data.vertices]
        keep = (lambda f: f.material_index not in arm_m) if o == b else (lambda f, o=o: abs((o.matrix_world @ f.center).x) < 0.19)
        polys += [tuple(base + i for i in f.vertices) for f in o.data.polygons if keep(f)]
    bvh = BVHTree.FromPolygons(co, polys)
    N = p["around"]; ths = [2 * math.pi * i / N for i in range(N)]
    dirs = [Vector((math.sin(t), -math.cos(t), 0)) for t in ths]

    def outer_r(z, d):
        o = Vector((C[0], C[1], z)) + d * 0.4
        h = bvh.ray_cast(o, -d, 0.4)
        return 0.4 - h[3] if h[0] is not None else 0.08
    g = [0.5 + 0.5 * math.cos(p["gathers"] * t) for t in ths]
    # ---- пояс-лента: по телу/рубахе + место под сборку
    rw = [outer_r(zband + 0.01, d) + p["band_gap"] for d in dirs]
    c_waist = perim(rw, ths, C)
    rhip = [max(outer_r(zhip, d), outer_r(zhip + 0.03, d)) + p["band_gap"] for d in dirs]
    W_top = p["top_fullness"] * (1 + p["ease"]) * c_waist          # ткани у пояса (с защипами)
    W_hip = (1 + p["ease"]) * perim(rhip, ths, C)
    # пояс-лента облегает; ткань под ней сжата (покой ткани шире) — защипы выпирают сами под лентой
    a_top = min(solve_amp(rw, g, W_top, ths, C), p["gather_start"])
    band_rows = [ztop, ztop - 0.03, zband - 0.006]
    bm = bmesh.new()
    # лента идёт по изгибу талии; только нижний ряд накрывает верх полотнища
    def band_r(z, i, d, last):
        r_ = outer_r(z, d) + p["band_gap"]
        return (max(r_, rw[i]) if last else r_) + a_top + 0.003
    BV = [[bm.verts.new((C[0] + d.x * band_r(z, i, d, z == band_rows[-1]), C[1] + d.y * band_r(z, i, d, z == band_rows[-1]), z))
           for i, d in enumerate(dirs)] for z in band_rows]
    for a_ in range(len(BV) - 1):
        for i in range(N):
            j = (i + 1) % N; bm.faces.new((BV[a_][i], BV[a_][j], BV[a_ + 1][j], BV[a_ + 1][i]))
    # развёртка ленты — отдельный остров сверху (u 0,88…1)
    buv = bm.loops.layers.uv.new("UVMap")
    bidx = {v: (ri, i) for ri, row in enumerate(BV) for i, v in enumerate(row)}
    for f in bm.faces:
        ii = [bidx[l.vert][1] for l in f.loops]; wrap = max(ii) == N - 1 and min(ii) == 0
        for l in f.loops:
            ri, i = bidx[l.vert]
            l[buv].uv = (1.0 - 0.12 * ri / (len(BV) - 1), (N if (wrap and i == 0) else i) / N)
    band_me = bpy.data.meshes.new(NAME + "_band"); bm.to_mesh(band_me); bm.free()
    flip_outward(band_me, lambda q: Vector((C[0], C[1], q.z)))
    # ---- полотнище: стартовая форма (сборка у пояса -> колокол) и покой (гладкая трапеция)
    z0 = zband + 0.015
    rows = [z0]
    while rows[-1] - p["row_step"] > zhem + 0.005:
        rows.append(rows[-1] - p["row_step"])
    rows.append(zhem)
    hx, hy = p["hem_rx"] * k, p["hem_ry"] * k
    start, flat, Ws = [], [], []
    for z in rows:
        if z >= zhip:
            # талия -> бёдра: по фигуре (+ свобода), защипы у пояса сходят на нет к бёдрам (А-силуэт, выкройка 12_flat)
            rb = [max(outer_r(z, d) + p["band_gap"], rw[i] if z > zband - 0.03 else 0) for i, d in enumerate(dirs)]
            # защипы зашиты в ленту плоско: под лентой ткани ровно по ней, раскрываются за pleat_open ниже, к бёдрам — 0
            tw = smoothstep(zband - 0.01, zband - 0.01 - p["pleat_open"], z) * smoothstep(zhip, zband - 0.01 - p["pleat_open"], z)
            W = perim(rb, ths, C) * (1 + p["ease"] * smoothstep(zband - 0.01, zband - 0.03, z)) * (1 + (p["top_fullness"] - 1) * tw)
        else:
            t = (zhip - z) / (zhip - zhem); s = 1 - (1 - t) ** 1.6
            rb = [rhip[i] + (max(math.hypot(hx * math.sin(th), hy * math.cos(th)), rhip[i] + 0.04) - rhip[i]) * s
                  for i, th in enumerate(ths)]
            W = W_hip + (p["hem_len"] - W_hip) * t
        a = solve_amp(rb, g, W, ths, C)
        if z > zband - 0.03:      # под лентой — сжато
            a = min(a, p["gather_start"])
        start.append([Vector((C[0] + d.x * (rb[i] + a * g[i]), C[1] + d.y * (rb[i] + a * g[i]), z)) for i, d in enumerate(dirs)])
        # покой — та же форма без складок, растянутая до длины ткани W (по фигуре, не цилиндр: нечему раздуваться)
        sc_ = W / perim(rb, ths, C)
        if p["fitted_rest"]:
            flat.append([Vector((C[0] + d.x * rb[i] * sc_, C[1] + d.y * rb[i] * sc_, z)) for i, d in enumerate(dirs)])
        else:
            flat.append([Vector((C[0] + d.x * W / 6.2832, C[1] + d.y * W / 6.2832, z)) for d in dirs])
        Ws.append(W)
    if "dbg" in ARGV:
        for ri in (0, 1, 2, 3, 4, 6, 10, 20, len(rows) - 2):
            ps = sum((start[ri][i] - start[ri][(i + 1) % N]).length for i in range(N))
            pf = sum((flat[ri][i] - flat[ri][(i + 1) % N]).length for i in range(N))
            vs = sum((start[ri][i] - start[ri + 1][i]).length for i in range(N)) / N
            vf = sum((flat[ri][i] - flat[ri + 1][i]).length for i in range(N)) / N
            print("DBG", ri, round(rows[ri], 3), "W", round(Ws[ri], 3), "perim start", round(ps, 3), "flat", round(pf, 3), "vert start", round(vs, 4), "flat", round(vf, 4))
    bm = bmesh.new()
    V = [[bm.verts.new(q) for q in row] for row in start]
    for a_ in range(len(V) - 1):
        for i in range(N):
            j = (i + 1) % N; bm.faces.new((V[a_][i], V[a_][j], V[a_ + 1][j], V[a_ + 1][i]))
    # развёртка-выкройка: u — высота от подола (вдоль ткани), v — по кругу; пояс — отдельный остров сверху
    uvl = bm.loops.layers.uv.new("UVMap")
    H = sum((flat[a_ + 1][0] - flat[a_][0]).length for a_ in range(len(rows) - 1))
    acc = [0.0]
    for a_ in range(len(rows) - 1):
        acc.append(acc[-1] + (flat[a_ + 1][0] - flat[a_][0]).length)
    vidx = {v: (ri, i) for ri, row in enumerate(V) for i, v in enumerate(row)}
    for f in bm.faces:
        ii = [vidx[l.vert][1] for l in f.loops]
        wrap = max(ii) == N - 1 and min(ii) == 0
        for l in f.loops:
            ri, i = vidx[l.vert]
            vv = (N if (wrap and i == 0) else i) / N
            l[uvl].uv = ((H - acc[ri]) / H * 0.86, vv)
    me = bpy.data.meshes.new(NAME + "_sim"); bm.to_mesh(me); bm.free()
    o = replace_obj(NAME + "_sim", me)
    flip_outward(me, lambda q: Vector((C[0], C[1], q.z)))
    for f in me.polygons: f.use_smooth = True
    # покой ткани — гладкая трапеция
    o.shape_key_add(name="Basis"); kf = o.shape_key_add(name="flat")
    for ri, row in enumerate(flat):
        for i, q in enumerate(row):
            kf.data[ri * N + i].co = q
    # жёсткость на изгиб: у пояса мягкая (мелкая сборка), к подолу — полная (держит трапецию)
    bend = o.vertex_groups.new(name="bend")
    for ri, z in enumerate(rows):
        w = p["bend_top"] + (1 - p["bend_top"]) * smoothstep(zband, zhip - p["bend_ramp"], z) if False else             p["bend_top"] + (1 - p["bend_top"]) * smoothstep(0, 1, (zband - z) / max(zband - (zhip - p["bend_ramp"]), 1e-3))
        bend.add(list(range(ri * N, ri * N + N)), w, "REPLACE")
    pin = o.vertex_groups.new(name="pin")
    pin.add(list(range(N)), 1.0, "REPLACE"); pin.add(list(range(N, 2 * N)), 0.6, "REPLACE")
    # ---- подъюбник: невидимая «колонна» вокруг обеих ног (выпуклая оболочка сечений) — ткань не проваливается
    #      в щель между бёдрами вертикальной складкой (на концепте перед гладкий). Только для прогона, потом удаляется
    from mathutils.geometry import convex_hull_2d
    leg_pts = [b.matrix_world @ v.co for v in b.data.vertices]
    arm_v = {vi for f in b.data.polygons if f.material_index in arm_m for vi in f.vertices}
    leg_pts = [q for i_, q in enumerate(leg_pts) if i_ not in arm_v]
    pz = [zhip - 0.02]
    while pz[-1] - 0.03 > zhem - 0.04:
        pz.append(pz[-1] - 0.03)
    M = 48; pbm = bmesh.new(); PR = []
    for zq in pz:
        sl = [(q.x, q.y) for q in leg_pts if abs(q.z - zq) < 0.03]
        if len(sl) < 3:
            continue
        hull = [sl[i_] for i_ in convex_hull_2d(sl)]
        cx_ = sum(h[0] for h in hull) / len(hull); cy_ = sum(h[1] for h in hull) / len(hull)
        ring = []
        for m_ in range(M):
            a_ = 2 * math.pi * m_ / M; dx, dy = math.sin(a_), -math.cos(a_); best = 0.05
            for h0, h1 in zip(hull, hull[1:] + hull[:1]):      # луч из центра до стороны оболочки
                ex, ey = h1[0] - h0[0], h1[1] - h0[1]; den = dx * ey - dy * ex
                if abs(den) < 1e-9: continue
                t_ = ((h0[0] - cx_) * ey - (h0[1] - cy_) * ex) / den; u_ = ((h0[0] - cx_) * dy - (h0[1] - cy_) * dx) / den
                if t_ > 0 and -1e-6 <= u_ <= 1 + 1e-6: best = max(best, t_)
            ring.append(pbm.verts.new((cx_ + dx * best, cy_ + dy * best, zq)))
        PR.append(ring)
    for a_ in range(len(PR) - 1):
        for m_ in range(M):
            n_ = (m_ + 1) % M; pbm.faces.new((PR[a_][m_], PR[a_][n_], PR[a_ + 1][n_], PR[a_ + 1][m_]))
    pme = bpy.data.meshes.new("_petticoat"); pbm.to_mesh(pme); pbm.free()
    pet = replace_obj("_petticoat", pme)
    # ---- прогон ткани
    cols = []
    if p["petticoat"]:
        m_ = pet.modifiers.new("Collision", "COLLISION"); pet.collision.thickness_outer = p["body_dist"]
        pet.collision.cloth_friction = 5
    for co_ in (b, bpy.data.objects.get("Heroine_Upper_Blouse") if p["blouse_coll"] else None):
        if co_ is None: continue
        m_ = co_.modifiers.new("Collision", "COLLISION"); cols.append((co_, m_))
        co_.collision.thickness_outer = p["body_dist"]; co_.collision.cloth_friction = 5
    cl = o.modifiers.new("Cloth", "CLOTH"); st = cl.settings
    st.quality = 10; st.mass = p["mass"]; st.tension_stiffness = p["tension"]; st.compression_stiffness = p["compression"]
    st.shear_stiffness = p["shear"]; st.bending_stiffness = p["bending"]; st.air_damping = p["air"]
    st.vertex_group_mass = "pin"; st.pin_stiffness = 5; st.rest_shape_key = kf
    if p["use_bend_group"]:
        st.vertex_group_bending = "bend"; st.bending_stiffness_max = p["bending"]; st.bending_stiffness = p["bending"] * p["bend_top"]
    cs = cl.collision_settings; cs.distance_min = 0.003; cs.collision_quality = 4
    cs.use_self_collision = bool(p["self_coll"]); cs.self_distance_min = p["self_dist"]; cs.self_friction = 5
    sc = bpy.context.scene
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = p["frames"]; sc.frame_start = 1; sc.frame_end = p["frames"]
    prev = None; moves = []
    dg = bpy.context.evaluated_depsgraph_get()
    for fr in range(1, p["frames"] + 1):
        sc.frame_set(fr)
        if fr % 5 == 0:
            ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
            cur = [v.co.copy() for v in ev.data.vertices]
            if prev:
                moves.append((fr, round(sum((a - b_).length for a, b_ in zip(cur, prev)) / len(cur) * 1000, 2)))
            prev = cur
    # результат ткани -> в сетку (modifier_apply не работает при ключах формы)
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    res_co = [v.co.copy() for v in ev.data.vertices]
    o.modifiers.remove(cl)
    o.shape_key_clear()
    for v, q in zip(o.data.vertices, res_co):
        v.co = q
    o.data.update()
    for co_, m_ in cols:
        co_.modifiers.remove(m_)
    bpy.data.objects.remove(pet, do_unlink=True)
    o.vertex_groups.remove(pin); o.vertex_groups.remove(bend)
    sc.frame_set(1)
    W_ = [o.matrix_world @ v.co for v in o.data.vertices]
    info = {"H": round(H, 3), "ztop": round(ztop, 3), "zband": round(zband, 3), "zhip": round(zhip, 3), "zhem": round(zhem, 3),
            "c_waist": round(c_waist, 3), "W_top": round(W_top, 3), "a_top": round(a_top, 3), "rows": len(rows),
            "hem_after": round(min(q.z for q in W_), 3), "width_x": round(max(q.x for q in W_) - min(q.x for q in W_), 3),
            "depth_y": round(max(q.y for q in W_) - min(q.y for q in W_), 3), "move_mm_per5": moves}
    band = replace_obj(NAME + "_band", band_me)
    return o, band, info


def finish(o, band, info, p=P):
    """лента + полотнище -> LOD0 (толщина ткани) и LOD1 (один слой, упрощён); веса; роспись"""
    select_only(o); band.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.join()
    old0 = bpy.data.objects.get(NAME + "_LOD0")
    if old0:
        bpy.data.objects.remove(old0, do_unlink=True)
    lod0 = o; lod0.name = NAME + "_LOD0"; lod0.data.name = NAME + "_LOD0"
    me1 = lod0.data.copy(); me1.name = NAME
    lod1 = replace_obj(NAME, me1)                 # старая юбка уходит
    select_only(lod1)
    d = lod1.modifiers.new("dec", "DECIMATE"); d.ratio = p["lod1_tris"] / tris(lod1); d.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="dec")
    # роспись — ДО толщины: у толстой ткани лицо и изнанка делят развёртку, а изнанка в тени — AO затемнял лицо
    if TEX_DIR:
        attach(lod0, NAME + "_LOD0_Mat")
        tex, gp = paint(lod0, p["tex"], info["H"], p)
    solidify(lod0, p["thickness"])
    # веса: кости skirt_* и веса — общий скрипт юбки (на LOD1), на LOD0 — переносом с LOD1
    g = {"__name__": "skw", "SKIRT_W_RUN": False}
    exec(open(REPO_BL + "heroine_v2_skirt_weights.py", encoding="utf8").read(), g)
    wres = g["run"]()
    select_only(lod0)
    m = lod0.modifiers.new("dt", "DATA_TRANSFER"); m.object = lod1; m.use_vert_data = True
    m.data_types_verts = {"VGROUP_WEIGHTS"}; m.vert_mapping = "POLYINTERP_NEAREST"
    bpy.ops.object.datalayout_transfer(modifier="dt"); bpy.ops.object.modifier_apply(modifier="dt")
    attach(lod1, NAME + "_Mat"); attach(lod0, NAME + "_LOD0_Mat")
    info.update({"lod0_tris": tris(lod0), "lod1_tris": tris(lod1), "weights": wres})
    if TEX_DIR:
        im0 = gp["save"](NAME + "_LOD0_BaseColor", tex)
        t1 = tex.reshape(p["tex"] // 2, 2, p["tex"] // 2, 2, 3).mean((1, 3))
        im1 = gp["save"](NAME + "_BaseColor", t1)
        use_texture(lod0, im0); use_texture(lod1, im1)
    return lod0, lod1


REPO_BL = r"C:\Unity_Projects\StealthCastle\Tools\Blender" + "\\"


def paint(obj, size, H, p):
    """роспись по выкройке: цвет концепта, тёмная кайма подола ровной полосой, лента пояса, вертикальные мазки, AO"""
    import numpy as np
    g = {"__name__": "paint", "PAINT_RUN": False}
    exec(open(REPO_BL + "heroine_v2_paint.py", encoding="utf8").read(), g)
    g["OUT"] = TEX_DIR
    I, P_, N_, M_ = g["raster_mat"](obj, size)
    u = (I[:, 0] + 0.5) / size; v = (I[:, 1] + 0.5) / size
    PAL, lin = g["PAL"], g["lin"]
    col = np.tile(lin(PAL["skirt"]), (len(u), 1))
    col[u < p["hem_band"] / H * 0.86] = lin(PAL["hem"])         # кайма подола (концепт: тёмная полоса ~6 см)
    col[u > 0.87] = lin(PAL["band"])                             # пояс-лента
    rng = np.random.default_rng(5); ph = rng.random(5) * 6.28
    s_ = sum(np.sin(2 * np.pi * v * k + ph[i]) for i, k in enumerate((7, 11, 17, 26, 37))) / 5   # вертикальные мазки
    col *= (1 + 0.06 * s_)[:, None]
    tex, f = g["splat"](size, I, col)
    # тень AO — только от того, что под юбкой и рядом (тело, рубаха, сапоги). Плащ поверх и копия самой юбки
    # (вторая детализация на том же месте) затеняли её целиком — роспись выходила почти чёрной (2026-12-04)
    keep = {obj.name, "Heroine_Body", "Heroine_Upper_Blouse", "Heroine_Feet_Boots"}
    was = {x.name: x.hide_render for x in bpy.data.objects}
    for x in bpy.data.objects:
        if x.type == "MESH":
            x.hide_render = x.name not in keep
    ao = g["bake_ao"](obj, size)
    for x in bpy.data.objects:
        x.hide_render = was.get(x.name, x.hide_render)
    return g["finish"](tex, f, ao, 21, size), g


o, band, info = build()
if not SIM_ONLY:
    finish(o, band, info)
if SAVE_AS:
    bpy.ops.wm.save_as_mainfile(filepath=SAVE_AS, copy=True)
elif not SIM_ONLY:
    bpy.ops.wm.save_mainfile()
report("SKIRTCLOTH", info)
