# Проба героини v2: черновая роспись проекцией концепта (перед / бок / спина).
# Запуск внутри Blender (файл Concepts/Characters/_source/Heroine/heroine_v2_probe.blend):
#   exec(open(r"<repo>/Tools/Blender/heroine_v2_probe_paint.py", encoding="utf8").read())
# Почему не прямая проекция: пропорции концепта и модели расходятся (руки, голова), картинка «съезжает».
# Поэтому на каждой высоте ширина силуэта модели растягивается на ширину силуэта концепта в той же строке,
# а по высоте — кусочно-линейно по ориентирам (пол, промежность, плечи, подбородок, макушка).
# Фон концепта заранее «затягивается» соседним цветом строки — промахи у края берут цвет кромки, а не серый фон.
import bpy, numpy as np, os

REPO = r"C:\Unity_Projects\StealthCastle"
CONCEPT = REPO + r"\Concepts\Characters\heroine_v2"
OUT = REPO + r"\Assets\Art\Characters\HeroineV2Probe"

# Колонки трёх видов на листе концепта (px): перед, бок (смотрит вправо = правый бок), спина
VIEWS = {"front": (0, 600), "side": (600, 800), "back": (800, 1376)}
# Ориентиры по высоте: z модели (м) -> y на листе (px от верха)
BODY_Z2Y = [(0.0, 724), (0.78, 440), (1.38, 203), (1.43, 183), (1.70, 52)]


def load_sheet(name):
    img = bpy.data.images.load(os.path.join(CONCEPT, name), check_existing=True)
    w, h = img.size
    a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]  # верх строки 0
    bg = a[5, 5]
    mx, mn = a.max(2), a.min(2)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    fg = ~((np.abs(a - bg).sum(2) < 0.12) | ((sat < 0.08) & (mx > 0.55)))
    return a, fg


def hair_mask(a):
    """Пиксели волос: тёмно-коричневые (тон 5–45°, насыщенные, не светлые — не кожа)"""
    mx, mn = a.max(2), a.min(2)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (r >= g) & (g >= b * 0.9) & (sat > 0.35) & (mx < 0.62) & (mx > 0.12)


def inpaint_rows(a, fg):
    """Фон -> ближайший цвет фигуры в той же строке (в пределах вида); пустая строка -> строка выше"""
    out = a.copy()
    for x0, x1 in VIEWS.values():
        last = None
        for y in range(a.shape[0]):
            xs = np.nonzero(fg[y, x0:x1])[0]
            if len(xs) == 0:
                if last is not None:
                    out[y, x0:x1] = out[last, x0:x1]
                continue
            last = y
            allx = np.arange(x1 - x0)
            idx = np.searchsorted(xs, allx).clip(0, len(xs) - 1)
            left = xs[(idx - 1).clip(0)]
            right = xs[idx]
            near = np.where(np.abs(allx - left) < np.abs(allx - right), left, right)
            out[y, x0:x1] = a[y, x0 + near]
    return out


def row_extents(fg, view, y0, y1):
    x0, x1 = VIEWS[view]
    lo = np.full(fg.shape[0], np.nan); hi = np.full(fg.shape[0], np.nan)
    for y in range(y0, y1 + 1):
        xs = np.nonzero(fg[y, x0:x1])[0]
        if len(xs) > 2:
            lo[y], hi[y] = xs.min() + x0, xs.max() + x0
    # дыры по высоте — интерполяцией
    ys = np.arange(len(lo)); ok = ~np.isnan(lo)
    lo = np.interp(ys, ys[ok], lo[ok]); hi = np.interp(ys, ys[ok], hi[ok])
    return lo, hi


def raster(obj, size):
    """Тексели развёртки -> (индексы пикселей, позиция в мире, нормаль)"""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg); me = ev.to_mesh()
    me.calc_loop_triangles()
    uv = np.array([d.uv[:] for d in me.uv_layers.active.data], dtype=np.float64)
    co = np.array([(obj.matrix_world @ v.co)[:] for v in me.vertices])
    nrm = np.array([c.vector[:] for c in me.corner_normals])
    R = np.array(obj.matrix_world.to_3x3())
    nrm = nrm @ R.T
    P, N, I = [], [], []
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
        if not m.any():
            continue
        w = w[m]; p = pts[m].astype(int)
        ok = (p[:, 0] >= 0) & (p[:, 0] < size) & (p[:, 1] >= 0) & (p[:, 1] < size)
        w, p = w[ok], p[ok]
        P.append(w @ co[V]); N.append(w @ nrm[L]); I.append(p)
    ev.to_mesh_clear()
    P = np.concatenate(P); N = np.concatenate(N); I = np.concatenate(I)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    return I, P, N


def model_extents(P, axis, zbins):
    """Мин/макс координаты по оси на каждой высоте (бины по 1 см)"""
    zi = np.clip(((P[:, 2] - zbins[0]) / 0.01).astype(int), 0, len(zbins) - 1)
    lo = np.full(len(zbins), np.nan); hi = np.full(len(zbins), np.nan)
    for k in np.unique(zi):
        v = P[zi == k, axis]; lo[k], hi[k] = v.min(), v.max()
    ok = ~np.isnan(lo); ks = np.arange(len(zbins))
    return np.interp(ks, ks[ok], lo[ok]), np.interp(ks, ks[ok], hi[ok])


def arm_columns(fg, y_band=(185, 245)):
    """Руки концепта на виде спереди: для каждого столбца — верх и низ руки (px)"""
    W = fg.shape[1]
    top = np.full(W, np.nan); bot = np.full(W, np.nan)
    for x in range(W):
        ys = np.nonzero(fg[y_band[0]:y_band[1], x])[0]
        if len(ys):
            top[x], bot[x] = ys.min() + y_band[0], ys.max() + y_band[0]
    return top, bot


def paint(objs_sizes, sheet, z2y, silhouette_objs=None, only=None, arms=None):
    """only: маска пикселей, из которых берётся цвет (волосы — только волосы).
    arms: (x плечевого сустава модели, x кончика пальцев модели) — руки подгоняются вдоль руки отдельно"""
    a, fg = load_sheet(sheet)
    img = inpaint_rows(a, fg & only(a) if only else fg)
    H, W = fg.shape
    zs, ys = zip(*z2y)
    y_lo = int(min(ys)); y_hi = int(max(ys))
    ext = {v: row_extents(fg, v, y_lo, y_hi) for v in VIEWS}
    global ARM_TB
    ARM_TB = arm_columns(fg)
    # силуэт модели строится по всем указанным объектам вместе (тело + волосы)
    data = {o.name: raster(o, s) for o, s in objs_sizes}
    for o in silhouette_objs or []:
        if o.name not in data:
            data[o.name] = raster(o, 512)
    allP = np.concatenate([data[o.name][1] for o in (silhouette_objs or [o for o, _ in objs_sizes])])
    z0 = allP[:, 2].min(); zbins = np.arange(z0, allP[:, 2].max() + 0.011, 0.01)
    xlo, xhi = model_extents(allP, 0, zbins)
    ylo_m, yhi_m = model_extents(allP, 1, zbins)
    results = {}
    for o, size in objs_sizes:
        I, P, N = data[o.name]
        z = P[:, 2]
        yy = np.interp(z, zs, ys).clip(0, H - 1)
        yi = yy.astype(int)
        k = np.clip(((z - z0) / 0.01).astype(int), 0, len(zbins) - 1)
        cols = {}
        for v in VIEWS:
            lo, hi = ext[v]
            c_lo, c_hi = lo[yi], hi[yi]
            if v == "side":
                m_lo, m_hi = -yhi_m[k], -ylo_m[k]; q = -P[:, 1]      # экран вправо = -Y (вперёд)
            elif v == "front":
                m_lo, m_hi = xlo[k], xhi[k]; q = P[:, 0]               # экран вправо = +X
            else:
                m_lo, m_hi = -xhi[k], -xlo[k]; q = -P[:, 0]            # спина: экран вправо = -X
            t = (q - m_lo) / np.maximum(m_hi - m_lo, 1e-4)
            xx = (c_lo + t * (c_hi - c_lo)).clip(0, W - 1).astype(int)
            cols[v] = img[yi, xx]
        if arms:
            # Руки: у концепта они короче (стилизация) — сопоставляем долю длины руки, а не общую ширину строки.
            # Вид спереди для передней половины, спина — для задней; верх и низ руки не заходят на контур
            xs_m, xt_m = arms
            arm = np.abs(P[:, 0]) > xs_m
            if arm.any():
                Pa = P[arm]; side = np.sign(Pa[:, 0])
                t = ((np.abs(Pa[:, 0]) - xs_m) / (xt_m - xs_m)).clip(0, 1)
                # середина и полутолщина руки модели по |X| (бины по 1 см)
                xb = ((np.abs(Pa[:, 0]) - xs_m) / 0.01).astype(int)
                mid = np.zeros(xb.max() + 1); half = np.zeros(xb.max() + 1)
                for k_ in np.unique(xb):
                    zz = Pa[xb == k_, 2]; mid[k_] = (zz.max() + zz.min()) / 2; half[k_] = max((zz.max() - zz.min()) / 2, 0.01)
                vz = ((Pa[:, 2] - mid[xb]) / half[xb]).clip(-1, 1)
                for v, sgn_screen in (("front", 1), ("back", -1)):
                    x0, x1 = VIEWS[v]; cx = (x0 + x1) / 2 if v == "front" else None
                    lo, hi = ext[v]
                    c_mid = (lo[203] + hi[203]) / 2  # центр вида по строке плеч
                    c_sh = 60.0; c_tip = (hi[212] - lo[212]) / 2
                    xx = (c_mid + sgn_screen * side * (c_sh + t * (c_tip - c_sh))).clip(x0, x1 - 1).astype(int)
                    top, bot = ARM_TB
                    tt, bb = top[xx] + 3, bot[xx] - 3
                    yy_ = ((tt + bb) / 2 - vz * (bb - tt) / 2)
                    yy_ = np.where(np.isnan(yy_), 212, yy_).clip(0, H - 1).astype(int)
                    c = cols[v].copy(); c[arm] = img[yy_, xx]; cols[v] = c
                # бок руки в торец не виден — берём перед
                c = cols["side"].copy(); c[arm] = cols["front"][arm]; cols["side"] = c
        wf = np.maximum(0, -N[:, 1]) ** 2 + 0.02
        wb = np.maximum(0, N[:, 1]) ** 2 + 0.02
        ws = N[:, 0] ** 2 + 0.02
        col = (cols["front"] * wf[:, None] + cols["back"] * wb[:, None] + cols["side"] * ws[:, None]) / (wf + wb + ws)[:, None]
        tex = np.zeros((size, size, 3), np.float32); cnt = np.zeros((size, size), np.float32)
        np.add.at(tex, (I[:, 1], I[:, 0]), col); np.add.at(cnt, (I[:, 1], I[:, 0]), 1)
        filled = cnt > 0
        tex[filled] /= cnt[filled][:, None]
        # отступ за края островов (8 px), чтобы не было швов
        for _ in range(8):
            sh = [np.roll(tex, s, ax) for ax in (0, 1) for s in (1, -1)]
            fm = [np.roll(filled, s, ax) for ax in (0, 1) for s in (1, -1)]
            acc = sum(s_ * f_[..., None] for s_, f_ in zip(sh, fm)); n = sum(f_.astype(np.float32) for f_ in fm)
            grow = (~filled) & (n > 0)
            tex[grow] = acc[grow] / n[grow][:, None]; filled = filled | grow
        results[o.name] = tex
    return results


def save(name, tex):
    os.makedirs(OUT, exist_ok=True)
    size = tex.shape[0]
    im = bpy.data.images.get(name) or bpy.data.images.new(name, size, size)
    if tuple(im.size) != (size, size):
        im.scale(size, size)
    rgba = np.concatenate([tex, np.ones((size, size, 1), np.float32)], 2)
    im.pixels[:] = rgba.ravel()
    im.filepath_raw = os.path.join(OUT, name + ".png"); im.file_format = "PNG"; im.save()
    return im


def run():
    body = bpy.data.objects["Heroine_Body"]; hair = bpy.data.objects["Heroine_Hair_Free"]
    skirt = bpy.data.objects["Heroine_Lower_Skirt"]
    rig = bpy.data.objects["Heroine_Rig"]
    xs_m = abs((rig.matrix_world @ rig.data.bones["mixamorig:LeftArm"].head_local).x)
    xt_m = max(abs((body.matrix_world @ v.co).x) for v in body.data.vertices)
    r = paint([(body, 1024)], "00_body_tpose.png", BODY_Z2Y, silhouette_objs=[body, hair], arms=(xs_m, xt_m))
    r.update(paint([(hair, 512)], "00_body_tpose.png", BODY_Z2Y, silhouette_objs=[body, hair], only=hair_mask))
    # юбка: свой лист, по высоте — от пояса до подола юбки концепта
    zmin = min((skirt.matrix_world @ v.co).z for v in skirt.data.vertices)
    zmax = max((skirt.matrix_world @ v.co).z for v in skirt.data.vertices)
    r.update(paint([(skirt, 512)], "03_skirt_on.png", [(zmin, 628), (zmax, 318)]))
    out = {}
    for o, n in ((body, "Heroine_Body"), (hair, "Heroine_Hair_Free"), (skirt, "Heroine_Lower_Skirt")):
        out[n] = save(n + "_BaseColor", r[o.name])
    return out


if globals().get("PROBE_PAINT_RUN", True):
    _painted = run()
