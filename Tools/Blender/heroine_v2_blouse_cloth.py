# Героиня v2: рубаха-ПРОБА, сшитая как ткань по выкройке концепта (heroine_v2/12_blouse_skirt_flat, 02_blouse_stockings_on).
#   blender.exe --background <file.blend> --python Tools/Blender/heroine_v2_blouse_cloth.py -- <папка текстур> [<сохранить как .blend>] [sim] [имя=значение …]
# Проба по просьбе автора (2026-12-04): одобренную рубаху (Heroine_Upper_Blouse) НЕ заменяет — кладёт рядом Heroine_Upper_BlouseCloth (+_LOD0).
# Тот же способ, что юбка и плащ (heroine_v2_skirt_cloth, heroine_v2_cloak_cloth — функции берутся оттуда):
#  1. стан (перед + спинка одной трубой): от горловины ложится на плечи и грудь, ниже груди свободно висит, низ заправлен
#     в юбку — там ткань держится по талии (под поясом юбки). Покой ткани шире формы: свобода по груди, напуск над поясом;
#  2. рукава — «фонарики»: трубы вдоль руки от плечевого сустава до запястья, у оката чуть собраны, к манжете
#     расширяются (puff_max) и собраны в манжету-полосу; ткань провисает под рукой сама (А-поза);
#  3. стык рукава со станом: верх рукава лежит поверх стана (зазор больше) — стан под рукавом прикрыт; рука под рубахой
#     в игре спрятана (зона Z_Arms), так что стан, проходящий у подмышки сквозь руку, не виден;
#  4. LOD0 — сетка прогона + толщина ткани (с ограничением у острых вершин); LOD1 — один слой, упрощён.
import bpy, bmesh, math
_BR = globals().get("BLOUSE_RUN", True)
CLOAK_RUN = False
exec(open(r"C:\Unity_Projects\StealthCastle\Tools\Blender\heroine_v2_cloak_cloth.py", encoding="utf8").read())

SIM_ONLY = "sim" in ARGV
NAME_B = "Heroine_Upper_BlouseCloth"
BP = dict(cy=0.0,                                   # ось стана (y), м
          neck_back=0.012, neck_front=-0.024, neck_side=0.024,   # горловина от кости Neck: сзади, спереди ниже (круглый вырез), по бокам
          neck_gap=0.004, gap=0.010,                # горловина над шеей; ткань над телом
          cols=96, row_step=0.015, yoke=0.06, yoke_fade=0.06,
          tuck_top=1.05, blouse_top=1.16, hem=0.985, tuck_gap=0.004,   # заправлено ниже tuck_top (под поясом юбки); напуск — до blouse_top
          ease_top=1.08, ease_blouse=1.32,          # свобода по груди; ткань напуска над поясом (концепт: рубаха свободная, нависает)
          sleeve_cols=40, sleeve_step=0.016, sleeve_gap=0.016,   # рукав: вершин по кругу, шаг рядов, зазор над рукой (> стана — лежит поверх)
          armroot_r=0.075,                          # стан у корня руки (ближе к оси руки) — держится формой
          cap_back=0.0, cap_pin=0.04, cap_flare=0.012, puff_cap=1.2, puff_max=1.85, puff_at=0.82,   # рукав начинается за суставом; сборка у оката; ширина «фонарика» к манжете
          cuff_len=0.05, cuff_gap=0.006, wrist_ext=0.012,             # манжета: ширина, зазор над запястьем, выход за запястье
          frames=100, sleeve_bending=6.0,
          thickness=0.0025, lod1_tris=2600, tex=1024)
for _a in ARGV:
    if "=" in _a and _a.split("=", 1)[0] in BP:
        _k, _v = _a.split("=", 1); BP[_k] = type(BP[_k])(float(_v))
PAL_B = dict(blouse=(106, 118, 86), seam=(78, 88, 62))      # концепт 02/12: зелёный (104–107, 116–118, 83–86)


def torso(p, b):
    C = Vector((0, p["cy"], 0))
    am = arm_faces(b)
    hull = make_bvh([(b, lambda o, f: f.material_index not in am)])
    nz = bh("Neck").z; zb, zf, zs = nz + p["neck_back"], nz + p["neck_front"], nz + p["neck_side"]
    # круглый вырез: по бокам горловина выше (шея с боков переходит в плечо круто — ниже вырез расползался лодочкой к плечам)
    zcol = lambda t: zs - (zs - zb) * max(math.cos(t), 0) ** 2 - (zs - zf) * max(-math.cos(t), 0) ** 2
    m = int(p["cols"]); ths = [2 * math.pi * c / m for c in range(m)]

    def post(k, c, q, d):          # ниже напуска — к талии (заправлено): радиус тела + зазор
        if q.z > p["blouse_top"]:
            return q
        rt = ray_r(hull, C, q.z, d) + p["tuck_gap"]
        r = (Vector((q.x, q.y, 0)) - Vector((C.x, C.y, 0))).length
        r2 = r + (rt - r) * smoothstep(p["blouse_top"], p["tuck_top"], q.z)
        return Vector((C.x + d.x * r2, C.y + d.y * r2, q.z))

    def W_fn(k, t, row):
        z = sum(q.z for q in row) / len(row)
        e = p["ease_top"] + (p["ease_blouse"] - p["ease_top"]) * smoothstep(1.22, p["blouse_top"] - 0.03, z)
        return plen(row, True) * e
    o, kf, info = piece(NAME_B + "_torso", hull, hull, C, ths, zcol, p["hem"], None,
                        lambda t, d: ray_r(hull, C, zcol(t), d) + p["neck_gap"], p["gap"], 0.0, 0, p["row_step"],
                        (0.0, 0.48, 0.0, 1.0), p["yoke"], p["yoke_fade"], wrap=True, W_fn=W_fn, post=post)
    pin = o.vertex_groups["pin"]
    tuck = [v.index for v in o.data.vertices if v.co.z < p["tuck_top"]]
    pin.add(tuck, 1.0, "REPLACE")
    # у корня руки стан проходит сквозь руку (под рукавом, не виден) — держится формой: препятствие-рука выталкивала его иглами
    for side in ("Left", "Right"):
        A0, A1 = bh(side + "Arm"), bh(side + "ForeArm"); T = (A1 - A0).normalized()
        near = []
        for v in o.data.vertices:
            q = v.co - A0; a = q.dot(T)
            if -0.06 < a < 0.12 and (q - T * a).length < p["armroot_r"]:
                near.append(v.index)
        pin.add(near, 1.0, "REPLACE"); info["armroot_" + side] = len(near)
    info["tuck_verts"] = len(tuck)
    return o, kf, info


def sleeve(p, b, side):
    """рукав-труба вдоль руки (плечо -> локоть -> запястье); кольца поперёк оси, радиус — по руке + зазор"""
    A0, A1, A2 = bh(side + "Arm"), bh(side + "ForeArm"), bh(side + "Hand")
    am = arm_faces(b)
    arm = make_bvh([(b, lambda o, f: f.material_index in am)])
    L1, L2 = (A1 - A0).length, (A2 - A1).length; L = L1 + L2
    s0, s1 = -p["cap_back"], L + p["wrist_ext"]
    n = max(6, round((s1 - s0) / p["sleeve_step"]) + 1); M = int(p["sleeve_cols"])

    def frame(s):
        if s <= L1:
            T = (A1 - A0).normalized(); P0 = A0 + T * s
        else:
            T = (A2 - A1).normalized(); P0 = A1 + T * (s - L1)
        k = smoothstep(L1 - 0.06, L1 + 0.06, s)      # у локтя оси сопрягаются плавно
        T = ((A1 - A0).normalized() * (1 - k) + (A2 - A1).normalized() * k).normalized()
        U = T.cross(Vector((0, 1, 0))).normalized()    # «вверх» по руке в плоскости А-позы
        V = T.cross(U).normalized()
        return P0, T, U, V
    rings, Ws = [], []
    for i in range(n):
        s = s0 + (s1 - s0) * i / (n - 1)
        P0, T, U, V = frame(s)
        rs = []
        for j in range(M):
            ph = 2 * math.pi * j / M; d = U * math.cos(ph) + V * math.sin(ph)
            h = arm.ray_cast(P0 + d * 0.2, -d, 0.2)
            rs.append(0.2 - h[3] if h[0] is not None else None)
        ok = [r for r in rs if r]
        med = sorted(ok)[len(ok) // 2] if ok else 0.045
        rs = [max(r, 0.7 * med) if r else med for r in rs]
        rs = [(rs[j - 1] + 2 * rs[j] + rs[(j + 1) % M]) / 4 for j in range(M)]     # сглаживание по кругу
        cuff = s > L - p["cuff_len"]
        gap = p["cuff_gap"] if cuff else p["sleeve_gap"] + p["cap_flare"] * (1 - smoothstep(s0, s0 + 0.05, s))   # окат шире — накрывает плечо стана
        ring = [P0 + (U * math.cos(2 * math.pi * j / M) + V * math.sin(2 * math.pi * j / M)) * (rs[j] + gap) for j in range(M)]
        t = (s - s0) / (L - p["cuff_len"] - s0)
        puff = 1.0 if cuff else p["puff_cap"] + (p["puff_max"] - p["puff_cap"]) * smoothstep(0.0, p["puff_at"], t)
        rings.append((ring, P0, cuff)); Ws.append(plen(ring, True) * puff)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    Vt = [[bm.verts.new(q) for q in ring] for ring, _, _ in rings]
    u0, u1 = (0.50, 0.74) if side == "Left" else (0.76, 1.0)
    for i in range(n - 1):
        for j in range(M):
            j2 = (j + 1) % M
            f = bm.faces.new((Vt[i][j], Vt[i][j2], Vt[i + 1][j2], Vt[i + 1][j]))
            for l in f.loops:
                ii = i if l.vert in (Vt[i][j], Vt[i][j2]) else i + 1
                jj = j if l.vert in (Vt[i][j], Vt[i + 1][j]) else (M if j2 == 0 else j2)
                l[uvl].uv = (u1 - (u1 - u0) * ii / (n - 1), jj / M)
    me = bpy.data.meshes.new(NAME_B + "_sleeve" + side); bm.to_mesh(me); bm.free()
    o = replace_obj(NAME_B + "_sleeve" + side, me)
    for f in me.polygons:
        f.use_smooth = True
    axis_pt = lambda q: min((rp for _, rp, _ in rings), key=lambda rp: (rp - q).length)
    out = sum(1 for f in me.polygons if (f.center - axis_pt(f.center)).dot(f.normal) > 0)
    if out < len(me.polygons) / 2:
        for f in me.polygons:
            f.flip()
    o.shape_key_add(name="Basis"); kf = o.shape_key_add(name="flat")
    for i, (ring, P0, cuff) in enumerate(rings):
        sc = Ws[i] / plen(ring, True)
        for j, q in enumerate(ring):
            kf.data[i * M + j].co = P0 + (q - P0) * sc
    pin = o.vertex_groups.new(name="pin")
    for i in range(n):          # окат держится формой на cap_pin от начала (верх рукава лежит под плечом стана)
        s = s0 + (s1 - s0) * i / (n - 1)
        w = 1.0 - smoothstep(s0 + p["cap_pin"] * 0.5, s0 + p["cap_pin"], s)
        if w > 1e-3:
            pin.add(list(range(i * M, i * M + M)), w, "REPLACE")
    pin.add([i * M + j for i, (_, _, cuff) in enumerate(rings) if cuff for j in range(M)], 1.0, "REPLACE")
    return o, kf, {"rows": n, "L": round(L, 3)}


def build_blouse(p=BP):
    rest()
    b = body()
    sp = dict(P, frames=int(p["frames"]))
    t, kf, it = torso(p, b)
    preview_mat(t, PAL_B["blouse"])
    it["moves"] = simulate(t, kf, [b], sp)
    parts, info = [t], {"torso": it}
    for side in ("Left", "Right"):
        s, kfs, isl = sleeve(p, b, side)
        preview_mat(s, PAL_B["blouse"])
        isl["moves"] = simulate(s, kfs, [b], sp, {"bending": p["sleeve_bending"]})
        parts.append(s); info["sleeve" + side] = isl
    return parts, info


def paint_blouse(obj, size, p):
    import numpy as np
    g = {"__name__": "paint", "PAINT_RUN": False}
    exec(open(REPO_BL + "heroine_v2_paint.py", encoding="utf8").read(), g)
    g["OUT"] = TEX_DIR
    I, P_, N_, M_ = g["raster_mat"](obj, size)
    u = (I[:, 0] + 0.5) / size; v = (I[:, 1] + 0.5) / size
    lin = g["lin"]
    col = np.tile(lin(PAL_B["blouse"]), (len(u), 1))
    rng = np.random.default_rng(13); ph = rng.random(5) * 6.28
    s_ = sum(np.sin(2 * np.pi * v * k + ph[i]) for i, k in enumerate((6, 11, 17, 27, 39))) / 5
    col *= (1 + 0.06 * s_)[:, None]
    seam = lin(PAL_B["seam"])
    col[(u < 0.48) & (u > 0.48 - 0.006)] = seam                                   # обтачка горловины
    col[(u < 0.48) & (u > 0.48 - 0.05) & (np.abs(v - 0.5) < 0.004)] = seam        # разрез у горловины спереди (концепт 02)
    for u0, u1 in ((0.50, 0.74), (0.76, 1.0)):                                    # шов манжеты
        n_cuff = (p["cuff_len"] + p["wrist_ext"]) / (p["cap_back"] + 0.4 + p["wrist_ext"])
        uc = u0 + (u1 - u0) * n_cuff
        col[(u > uc - 0.003) & (u < uc + 0.003)] = seam
    tex, f = g["splat"](size, I, col)
    keep = {obj.name, "Heroine_Body", "Heroine_Lower_Skirt", "Heroine_Belt_Satchel", "Heroine_Hair_Free"}
    was = {x.name: x.hide_render for x in bpy.data.objects}
    for x in bpy.data.objects:
        if x.type == "MESH":
            x.hide_render = x.name not in keep
    ao = g["bake_ao"](obj, size)
    for x in bpy.data.objects:
        x.hide_render = was.get(x.name, x.hide_render)
    return g["finish"](tex, f, ao, 51, size), g


def finish_blouse(parts, info, p=BP):
    for name in (NAME_B, NAME_B + "_LOD0"):
        o = bpy.data.objects.get(name)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    lod0 = join(parts, NAME_B + "_LOD0")
    me1 = lod0.data.copy(); me1.name = NAME_B; lod1 = replace_obj(NAME_B, me1)
    select_only(lod1)
    d = lod1.modifiers.new("dec", "DECIMATE"); d.ratio = p["lod1_tris"] / tris(lod1); d.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="dec")
    attach(lod0, NAME_B + "_LOD0_Mat")
    if TEX_DIR:
        tex, gp = paint_blouse(lod0, p["tex"], p)
    solidify(lod0, p["thickness"], even=False, clamp=1.0)
    fingers = ("Thumb", "Index", "Middle", "Ring", "Pinky")
    for o in (lod1, lod0):
        weights_from_body(o, only=lambda n: not any(f in n for f in fingers))
    attach(lod1, NAME_B + "_Mat"); attach(lod0, NAME_B + "_LOD0_Mat")
    for o in (lod0, lod1):
        o.data.materials[0].use_backface_culling = False
    info.update({"lod0_tris": tris(lod0), "lod1_tris": tris(lod1)})
    if TEX_DIR:
        im0 = gp["save"](NAME_B + "_LOD0_BaseColor", tex)
        t1 = tex.reshape(p["tex"] // 2, 2, p["tex"] // 2, 2, 3).mean((1, 3))
        im1 = gp["save"](NAME_B + "_BaseColor", t1)
        use_texture(lod0, im0); use_texture(lod1, im1)
    return lod0, lod1


if _BR:
    parts, info = build_blouse()
    if not SIM_ONLY:
        finish_blouse(parts, info)
    if SAVE_AS:
        bpy.ops.wm.save_as_mainfile(filepath=SAVE_AS, copy=True)
    elif not SIM_ONLY:
        bpy.ops.wm.save_mainfile()
    report("BLOUSECLOTH", info)
