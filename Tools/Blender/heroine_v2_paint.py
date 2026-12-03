# Героиня v2: роспись «Гуашь» — плоские цвета из палитры концепта + мазки + мягкий AO; лицо — проекцией концепта.
# Запуск внутри heroine_v2_probe.blend:
#   exec(open(r"<repo>/Tools/Blender/heroine_v2_paint.py", encoding="utf8").read())
# Почему так: проекция концепта целиком тащит в текстуру нарисованные тени, а игровой свет затеняет ещё раз —
# героиня темнеет и мутнеет. Плоский цвет + AO в складках = свет делает объём сам (06_ART §1: без запечённого света).
# Лицо оставлено проекцией: там рисунок концепта (глаза, брови, рот) нужен, а затенения мало.
import bpy, numpy as np, os, math

REPO = r"C:\Unity_Projects\StealthCastle"
PROBE_PAINT_RUN = False
exec(open(REPO + r"\Tools\Blender\heroine_v2_probe_paint.py", encoding="utf8").read())

# Палитра (sRGB 0–255): медианы листов концепта 00_body_tpose / 03_skirt_on, волосы — по глазу (медиана темнит)
PAL = dict(
    skin=(232, 187, 132), leotard=(88, 96, 84), leggings=(54, 56, 44),
    hair=(118, 66, 40), hair_light=(156, 96, 58), hair_dark=(70, 38, 26),
    skirt=(112, 68, 80), hem=(86, 52, 60), band=(88, 54, 62))
BRIGHT = 1.06          # чуть светлее медианы: медиана концепта уже с его тенью
STROKE = 0.07          # сила мазков (±)
AO_MIN = 0.62          # самое тёмное место AO (мягко)
SLEEVE_T = 0.20        # рукав трико: доля длины руки от плеча (концепт ≈ 0,15–0,2)
CROTCH_Z, ANKLE_Z = 0.78, 0.11
# Ориентиры лица: на листе 00_body_tpose (px, вид спереди) и на модели (м). Глаза модели — кости *Eye
FACE = dict(eye_y=121.0, mouth_y=150.0, chin_y=169.0, hairline_y=85.0, fringe_y=104.0, face_cols=(245, 362), center_x=302.5, brow_row=112,
            mouth_z=1.465, hairline_z=1.653, chin_z=1.395, edge_t=0.07,
            concept_skin=(233, 189, 138),     # кожа лица на концепте: от неё отличаются черты
            feat_min=0.10, feat_soft=0.14,    # порог «это черта, а не кожа» и мягкость края
            blush=(226, 150, 128), blush_x=0.042, blush_dz=0.03, blush_r=0.016, blush_a=0.28)


def lin(c):  # sRGB 0–255 -> линейный 0–1 (картинки в Blender пишутся как sRGB)
    c = np.array(c, np.float32) / 255.0 * BRIGHT
    return np.clip(c, 0, 1)


def raster_mat(obj, size):
    """Как raster(), но ещё индекс материала (зоны тела) на тексель"""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
    uv = np.array([d.uv[:] for d in me.uv_layers.active.data], dtype=np.float64)
    co = np.array([(obj.matrix_world @ v.co)[:] for v in me.vertices])
    nrm = np.array([c.vector[:] for c in me.corner_normals]) @ np.array(obj.matrix_world.to_3x3()).T
    P, N, I, M = [], [], [], []
    for t in me.loop_triangles:
        L = list(t.loops); V = list(t.vertices)
        u = uv[L] * size - 0.5
        xmin, ymin = np.floor(u.min(0)).astype(int); xmax, ymax = np.ceil(u.max(0)).astype(int)
        gx, gy = np.meshgrid(np.arange(xmin, xmax + 1), np.arange(ymin, ymax + 1))
        pts = np.stack([gx.ravel(), gy.ravel()], 1).astype(np.float64)
        T = np.array([u[1] - u[0], u[2] - u[0]]).T
        if abs(np.linalg.det(T)) < 1e-12:
            continue
        b = np.linalg.solve(T, (pts - u[0]).T).T
        w = np.stack([1 - b[:, 0] - b[:, 1], b[:, 0], b[:, 1]], 1)
        m = (w > -0.02).all(1)
        p = pts[m].astype(int); w = w[m]
        ok = (p[:, 0] >= 0) & (p[:, 0] < size) & (p[:, 1] >= 0) & (p[:, 1] < size)
        w, p = w[ok], p[ok]
        if len(p) == 0:
            continue
        P.append(w @ co[V]); N.append(w @ nrm[L]); I.append(p); M.append(np.full(len(p), t.material_index))
    ev.to_mesh_clear()
    N = np.concatenate(N); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    return np.concatenate(I), np.concatenate(P), N, np.concatenate(M)


def blur(a, rx, ry):
    """Размытие прямоугольником (по x на rx, по y на ry) — заготовка мазков"""
    for r, ax in ((rx, 1), (ry, 0)):
        if r < 1:
            continue
        c = np.cumsum(np.pad(a, [(r, r) if i == ax else (0, 0) for i in range(2)], mode="wrap"), axis=ax)
        a = (np.take(c, range(2 * r, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r), axis=ax)) / (2 * r)
    return a


def strokes(size, seed):
    """Мазки гуаши: вытянутые пятна двух масштабов + мелкое зерно, 0..1"""
    rng = np.random.default_rng(seed)
    a = blur(rng.random((size, size)), size // 40, size // 160)
    b = blur(rng.random((size, size)), size // 90, size // 300)
    g = blur(rng.random((size, size)), 1, 1)
    n = 0.5 * a + 0.35 * b + 0.15 * g
    n = (n - n.min()) / (n.max() - n.min() + 1e-6)
    return n


def bake_ao(obj, size, samples=48):
    """Мягкий AO в развёртку (Cycles). Остальные сетки сцены тоже затеняют (волосы на шею, юбка на ноги)"""
    sc = bpy.context.scene
    prev = sc.render.engine
    sc.render.engine = "CYCLES"; sc.cycles.samples = samples
    try:
        sc.cycles.device = "GPU"
    except Exception:
        pass
    img = bpy.data.images.get(obj.name + "_AO") or bpy.data.images.new(obj.name + "_AO", size, size, float_buffer=True)
    if tuple(img.size) != (size, size):
        img.scale(size, size)
    mats = [s.material for s in obj.material_slots if s.material]
    added = []
    for m in mats:
        m.use_nodes = True
        n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = img
        m.node_tree.nodes.active = n; added.append((m, n))
    for x in bpy.context.selected_objects:
        x.select_set(False)
    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    sc.render.bake.margin = 8
    sc.render.bake.use_selected_to_active = False   # AO на самой сетке (файл мог хранить «с высокой на низкую»)
    bpy.ops.object.bake(type="AO")
    for m, n in added:
        m.node_tree.nodes.remove(n)
    sc.render.engine = prev
    a = np.array(img.pixels[:], np.float32).reshape(size, size, 4)[..., 0]
    return a


def finish(tex, filled_mask, ao, seed, size):
    n = strokes(size, seed)
    shade = 1 + STROKE * (n - 0.5) * 2
    warm = np.stack([np.ones_like(n) * 1.03, np.ones_like(n), np.ones_like(n) * 0.95], -1)  # тёплый мазок
    cool = np.stack([np.ones_like(n) * 0.96, np.ones_like(n), np.ones_like(n) * 1.04], -1)  # холодный мазок
    n2 = strokes(size, seed + 1)[..., None]
    tex = tex * shade[..., None] * (warm * n2 + cool * (1 - n2))
    tex = tex * (AO_MIN + (1 - AO_MIN) * ao[..., None])
    return np.clip(tex, 0, 1)


def splat(size, I, col):
    tex = np.zeros((size, size, 3), np.float32); cnt = np.zeros((size, size), np.float32)
    np.add.at(tex, (I[:, 1], I[:, 0]), col); np.add.at(cnt, (I[:, 1], I[:, 0]), 1)
    f = cnt > 0; tex[f] /= cnt[f][:, None]
    for _ in range(8):  # отступ за края островов
        sh = [np.roll(tex, s, ax) for ax in (0, 1) for s in (1, -1)]
        fm = [np.roll(f, s, ax) for ax in (0, 1) for s in (1, -1)]
        acc = sum(s_ * f_[..., None] for s_, f_ in zip(sh, fm)); k = sum(f_.astype(np.float32) for f_ in fm)
        g = (~f) & (k > 0); tex[g] = acc[g] / k[g][:, None]; f = f | g
    return tex, f


def paint_body(size=1024):
    body = bpy.data.objects["Heroine_Body"]; hair = bpy.data.objects["Heroine_Hair_Free"]
    rig = bpy.data.objects["Heroine_Rig"]
    zones = [s.material.name.split("_")[-1] if s.material else "" for s in body.material_slots]
    # лицо — проекцией (с подгонкой силуэта), руки по длине
    I, P, N, M = raster_mat(body, size)
    zone = np.array([zones[m] for m in M])
    col = np.tile(lin(PAL["leotard"]), (len(P), 1))
    skin = lin(PAL["skin"])
    # руки: от плеча вдоль руки (А-поза), рукав — первые SLEEVE_T длины
    sh = {s: rig.matrix_world @ rig.data.bones[f"mixamorig:{s}Arm"].head_local for s in ("Left", "Right")}
    tip = {s: max((body.matrix_world @ v.co for v in body.data.vertices if (v.co.x > 0) == (s == "Left")), key=lambda q: abs(q.x)) for s in sh}
    for s in sh:
        a = np.array(sh[s][:]); d = np.array(tip[s][:]) - a; L = np.linalg.norm(d); d /= L
        m = np.isin(zone, ["Arms", "Hands"]) & ((P[:, 0] > 0) == (s == "Left"))
        t = ((P[m] - a) @ d) / L
        col[np.where(m)[0][t >= SLEEVE_T]] = skin
    col[zone == "Hands"] = skin
    # ноги: ниже промежности — легинсы, ниже щиколотки — кожа (босиком)
    legs = (P[:, 2] < CROTCH_Z) & np.isin(zone, ["Hips", "Shins", "Feet"])
    col[legs] = lin(PAL["leggings"])
    col[P[:, 2] < ANKLE_Z] = skin
    # голова: лицо — проекция вида спереди по ориентирам лица; шея и затылок под волосами — кожа.
    # Почему по ориентирам, а не по силуэту строки: на высоте глаз силуэт — это волосы, у концепта они другой ширины,
    # и глаза съезжали. Глаза и рот модели совмещаются с глазами и ртом концепта (у концепта глаза шире — стилизация)
    head = zone == "Head"
    col[head] = skin
    eye = {s: rig.matrix_world @ rig.data.bones[f"mixamorig:{s}Eye"].head_local for s in ("Left", "Right")}
    eye_z = (eye["Left"].z + eye["Right"].z) / 2
    face = head & (P[:, 2] >= FACE["chin_z"]) & (N[:, 1] < 0.35)
    a, fg = load_sheet("00_body_tpose.png"); img = inpaint_rows(a, fg)
    # --- овал к овалу. По высоте: линия волос, глаза, рот, низ подбородка (модель, м) -> строки концепта (px)
    hv = [body.matrix_world @ v.co for v in body.data.vertices]
    prof = [q for q in hv if abs(q.x) < 0.01 and 1.38 < q.z < FACE["mouth_z"] - 0.01]
    chin_tip = min(prof, key=lambda q: q.y)                       # самая выступающая точка подбородка
    z2y = [(chin_tip.z - 0.012, FACE["chin_y"]), (FACE["mouth_z"], FACE["mouth_y"]), (eye_z, FACE["eye_y"]), (FACE["hairline_z"], FACE["hairline_y"])]
    zs_, ys_ = zip(*z2y)
    yy = np.interp(P[face, 2], zs_, ys_)                            # np.interp: z по возрастанию
    # по ширине: на каждой высоте — край лица концепта (кожа без волос) к краю лица модели (передняя половина головы)
    cx0, cx1 = FACE["face_cols"]
    skin_c0 = np.array(FACE["concept_skin"], np.float32) / 255.0
    skinlike = fg & (np.linalg.norm(a - skin_c0, axis=2) < 0.16)       # край лица — по цвету кожи концепта
    yi = np.clip(np.round(yy).astype(int), 0, a.shape[0] - 1)
    lo_c = np.zeros(a.shape[0]); hi_c = np.zeros(a.shape[0])
    for y in range(int(min(ys_)), int(max(ys_)) + 1):
        xs = np.nonzero(skinlike[y, cx0:cx1])[0]
        lo_c[y], hi_c[y] = (xs.min() + cx0, xs.max() + cx0) if len(xs) > 3 else (np.nan, np.nan)
    ok = ~np.isnan(lo_c[int(min(ys_)):int(max(ys_)) + 1]); rows = np.arange(int(min(ys_)), int(max(ys_)) + 1)
    lo_c = np.interp(np.arange(a.shape[0]), rows[ok], lo_c[rows][ok]); hi_c = np.interp(np.arange(a.shape[0]), rows[ok], hi_c[rows][ok])
    def smooth1(v, r=4):  # медиана по соседним строкам: край лица не скачет
        return np.array([np.median(v[max(0, i - r):i + r + 1]) for i in range(len(v))])
    # лицо концепта фронтальное и симметричное, а чёлка закрывает половину лба: берём полуширину по широкой стороне,
    # выше бровей ширину не сужаем (сужение там — от чёлки, а не от лица)
    cxc = FACE["center_x"]
    hw = np.maximum(cxc - lo_c, hi_c - cxc)
    hw[:FACE["brow_row"]] = hw[FACE["brow_row"]]
    hw = smooth1(hw)
    lo_c, hi_c = cxc - hw, cxc + hw
    front = np.array([[q.x, q.z] for q, v in zip(hv, body.data.vertices) if q.y < -0.02 and q.z > 1.38
                      and any(body.vertex_groups[g.group].name in ("mixamorig:Head", "mixamorig:Jaw") and g.weight > 0.3 for g in v.groups)])
    zb = np.arange(1.38, 1.72, 0.005); lo_m = np.full(len(zb), np.nan); hi_m = np.full(len(zb), np.nan)
    kb = ((front[:, 1] - 1.38) / 0.005).astype(int)
    for k in np.unique(kb):
        if 0 <= k < len(zb):
            xs = front[kb == k, 0]; lo_m[k], hi_m[k] = xs.min(), xs.max()
    okm = ~np.isnan(lo_m)
    lo_m[okm] = smooth1(lo_m[okm], 2); hi_m[okm] = smooth1(hi_m[okm], 2)
    lo_m = np.interp(P[face, 2], zb[okm], lo_m[okm]); hi_m = np.interp(P[face, 2], zb[okm], hi_m[okm])
    t = (P[face, 0] - lo_m) / np.maximum(hi_m - lo_m, 1e-4)
    xx = (lo_c[yi] + t * (hi_c[yi] - lo_c[yi])).clip(0, a.shape[1] - 1).astype(int)
    # Лицо — НЕ картинка целиком: кожа лица — плоский цвет тела, с концепта — только черты
    # (где цвет заметно отличается от кожи концепта). Чёлка концепта — выше бровей — отсекается по строке, не по цвету
    c = img[yi, xx]
    skin_c = np.array(FACE["concept_skin"], np.float32) / 255.0
    w = np.clip((np.linalg.norm(c - skin_c, axis=1) - FACE["feat_min"]) / FACE["feat_soft"], 0, 1)
    w *= np.clip((yy - FACE["fringe_y"]) / 3.0, 0, 1)
    w *= np.clip((np.minimum(t, 1 - t) - FACE["edge_t"]) / 0.05, 0, 1)    # контур щёк концепта не берём
    w *= np.clip((FACE["chin_y"] - 2 - yy) / 3.0, 0, 1)                   # и контур подбородка
    w *= np.clip((-N[face, 1] - 0.2) / 0.4, 0, 1)
    feat = c * BRIGHT
    out = skin[None] * (1 - w[:, None]) + feat * w[:, None]
    # румянец: мягкие пятна на щеках
    for sx_ in (-1, 1):
        d2 = ((P[face, 0] - sx_ * FACE["blush_x"]) ** 2 + (P[face, 2] - (eye_z - FACE["blush_dz"])) ** 2) / FACE["blush_r"] ** 2
        b = (np.exp(-d2) * FACE["blush_a"])[:, None]
        out = out * (1 - b) + lin(FACE["blush"])[None] * b
    col[face] = out
    tex, f = splat(size, I, col)
    ao = bake_ao(body, size)
    fin = finish(tex, f, ao, 11, size)
    # черты лица — без мазков (мазок по глазу читается как грязь), кожа лица — с мазками, как всё тело
    fm = np.zeros((size, size), np.float32)
    fm[I[face, 1], I[face, 0]] = w
    fm = blur(fm, 1, 1)[..., None]
    clean = np.clip(tex * (0.8 + 0.2 * ao[..., None]), 0, 1)
    return fin * (1 - fm) + clean * fm


def paint_skirt(size=512):
    s = bpy.data.objects["Heroine_Lower_Skirt"]
    I, P, N, M = raster_mat(s, size)
    z = P[:, 2]; zmin, zmax = z.min(), z.max()
    col = np.tile(lin(PAL["skirt"]), (len(P), 1))
    col[z < zmin + 0.065] = lin(PAL["hem"])          # кайма подола
    col[z > zmax - 0.055] = lin(PAL["band"])         # пояс юбки
    # изнанка (нормаль к оси юбки) темнее
    radial = P[:, :2] - np.array([0.0, -0.02]); radial /= np.linalg.norm(radial, axis=1, keepdims=True) + 1e-9
    inner = (N[:, :2] * radial).sum(1) < -0.2
    col[inner] *= 0.72
    # вертикальные мазки складок: по углу вокруг юбки
    th = np.arctan2(radial[:, 0], -radial[:, 1])
    rng = np.random.default_rng(5); ph = rng.random(6) * 6.28
    v = sum(np.sin(th * k + ph[i]) for i, k in enumerate((5, 9, 14, 23, 31, 47))) / 6
    col *= (1 + 0.06 * v)[:, None]
    tex, f = splat(size, I, col)
    return finish(tex, f, bake_ao(s, size), 21, size)


def paint_hair(size=512):
    h = bpy.data.objects["Heroine_Hair_Free"]
    I, P, N, M = raster_mat(h, size)
    C = np.array([0.0, -0.045, 1.555])
    d = P - C; dn = d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-9)
    outward = (N * dn).sum(1)
    col = np.tile(lin(PAL["hair"]), (len(P), 1))
    up = np.clip(N[:, 2], 0, 1)[:, None]
    col = col * (1 - 0.5 * up) + lin(PAL["hair_light"]) * 0.5 * up       # верх — тёплый блик (янтарь, 06_ART)
    col[outward < 0] = lin(PAL["hair_dark"])                             # изнанка — тёмная
    th = np.arctan2(d[:, 0], -d[:, 1])
    rng = np.random.default_rng(9); ph = rng.random(5) * 6.28
    v = sum(np.sin(th * k + ph[i]) for i, k in enumerate((11, 17, 26, 39, 53))) / 5   # пряди вдоль роста
    col *= (1 + 0.10 * v)[:, None]
    part = (np.abs(np.degrees(th)) < 6) & (d[:, 2] > 0.05) & (d[:, 1] < 0)  # пробор
    col[part] = lin(PAL["hair_dark"])
    tex, f = splat(size, I, col)
    return finish(tex, f, bake_ao(h, size), 31, size)


def run_flat():
    out = {}
    for name, fn in (("Heroine_Body", paint_body), ("Heroine_Lower_Skirt", paint_skirt), ("Heroine_Hair_Free", paint_hair)):
        out[name] = save(name + "_BaseColor", fn())
    return out


if globals().get("PAINT_RUN", True):  # False — только загрузить функции (юбка под другое тело)
    _flat = run_flat()
