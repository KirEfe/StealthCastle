"""Свечи четырёх уровней (крафт). Концепт: Concepts/Furniture/candle_tiers.jpg (папка ArtSource: candle_tiers).

Четыре отдельных предмета Unity, слабая → сильная:
  CandleTier1 — простая комковатая сальная свеча (жёлто-белая, наплывы и потёки);
  CandleTier2 — гладкая золотая восковая свеча, обёрнутая полосками ткани;
  CandleTier3 — зелёная травяная свеча с вдавленными листьями и цветами;
  CandleTier4 — тёмно-красная рябиновая свеча ведьмы: вырезанные руны, шнур и светящийся янтарный амулет.
Ручные предметы: начало координат префаба — хват (ось свечи на 1/3 высоты), Flame — кончик фитиля, коллайдера нет.
Каждая свеча — своя сцена и свой вызов L.finish.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import furn_lib as L  # noqa: E402

importlib.reload(L)

P = dict(
    t1=dict(r=0.055, h=0.225, foot=0.2, lump=0.14, drips=10, lumps=14, seed=11),       # сальная, комковатая
    t2=dict(r=0.054, h=0.245, seed=5),                                                  # пчелиный воск + лента
    t3=dict(r=0.060, h=0.24, lump=0.035, herb_scale=1.25, specks=36, drips=7, seed=21),                             # травяная
    t4=dict(r=0.058, h=0.28, lump=0.012, drips=3, seed=4, charm_u=0.03, glow=1.2),     # рябиновая с рунами
    rune_scale=1.3, rune_w=0.005,          # руны: масштаб ячейки и ширина прорези
    seg=24,                                  # сегментов по окружности свечи
    wick_r=0.0028, wick_h=0.016,
    grip_frac=1 / 3,                         # хват — доля высоты свечи
    ink_fine=0.005,                          # контур-предпросмотр (тонкий: предмет крошечный)
    cam_dist=0.55, cam_height=0.28, views=(-20, 25),
    version="v5",
)
COL = dict(
    tallow=(0.95, 0.82, 0.45),
    beeswax=(0.88, 0.62, 0.20), ribbon=(0.80, 0.68, 0.50),
    herb=(0.47, 0.60, 0.36), leaf=(0.36, 0.50, 0.22), leaf_dark=(0.16, 0.24, 0.10), speck=(0.66, 0.74, 0.46), stem=(0.28, 0.38, 0.16),
    petal=(0.95, 0.76, 0.60), pistil=(0.90, 0.70, 0.22),
    rowan=(0.50, 0.11, 0.10), rune=(0.22, 0.03, 0.03), rune_rim=(0.66, 0.22, 0.16), cord=(0.48, 0.32, 0.18), brass=(0.70, 0.52, 0.24),
    amber=(1.0, 0.50, 0.06), wick=(0.13, 0.10, 0.09),
)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/candle_tiers"


# ------------------------------------------------------------------------------------------------
# Вспомогательные тела
# ------------------------------------------------------------------------------------------------

def lathe(bm, prof, seg, mi=0, warp=None, smooth=True):
    """Тело вращения вокруг Z: prof — [(r, z)] снизу вверх, r = 0 — полюс. warp(co, a, k) → co (неровности)."""
    rings = []
    for k, (r, z) in enumerate(prof):
        if r <= 1e-7:
            co = Vector((0, 0, z))
            rings.append([bm.verts.new(warp(co, 0.0, k) if warp else co)])
            continue
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            co = Vector((r * math.cos(a), r * math.sin(a), z))
            ring.append(bm.verts.new(warp(co, a, k) if warp else co))
        rings.append(ring)
    faces = []
    for k in range(len(rings) - 1):
        A, B = rings[k], rings[k + 1]
        for i in range(seg):
            j = (i + 1) % seg
            if len(A) == 1 and len(B) == 1:
                break
            if len(A) == 1:
                faces.append(bm.faces.new((A[0], B[j], B[i])))
            elif len(B) == 1:
                faces.append(bm.faces.new((A[i], A[j], B[0])))
            else:
                faces.append(bm.faces.new((A[i], A[j], B[j], B[i])))
    for f in faces:
        f.material_index = mi
        f.smooth = smooth
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return [v for r in rings for v in r]


def ellipsoid(bm, size, center=(0, 0, 0), rot=0.0, seg=4, rows=3, mi=0, taper=0.0, smooth=True):
    """Вытянутое по X тело (лист, лепесток, капля): size = (длина, ширина по Z, толщина по Y), rot — поворот в плоскости XZ.
    taper > 0 — шире у основания (−X), острый кончик."""
    lx, lw, lt = size
    prof = [(0.0, -lx / 2)]
    for k in range(1, rows + 1):
        t = k / (rows + 1)
        s = math.sin(math.pi * t ** (1 + taper)) ** 0.8
        prof.append((s, -lx / 2 + lx * t))
    prof.append((0.0, lx / 2))
    vs = lathe(bm, prof, seg, mi, smooth=smooth)
    rm = Matrix.Rotation(-rot, 3, 'Y')      # поворот в плоскости XZ на rot (от +X к +Z)
    for v in vs:
        x, y, z = v.co                      # lathe: ось по Z → длина по X, ширина по Z, толщина по Y
        v.co = rm @ Vector((z, y * lt / 2, x * lw / 2)) + Vector(center)
    return vs


def strip(bm, pts, width, out=0.0008, inn=-0.002, mi=0, step=0.008):
    """Полоска по ломаной pts [(u, z)] в развёртке (u — вправо, y — наружу, z — вверх): стебель, черта руны."""
    dense = [pts[0]]
    for p0, p1 in zip(pts, pts[1:]):
        d = math.dist(p0, p1)
        n = max(1, int(d / step + 0.5))
        for i in range(1, n + 1):
            dense.append((p0[0] + (p1[0] - p0[0]) * i / n, p0[1] + (p1[1] - p0[1]) * i / n))
    rows = []
    for i, (u, z) in enumerate(dense):
        a = dense[max(i - 1, 0)]
        b = dense[min(i + 1, len(dense) - 1)]
        du, dz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(du, dz) or 1.0
        nu, nz = -dz / ln * width / 2, du / ln * width / 2
        rows.append([bm.verts.new((u + nu, inn, z + nz)), bm.verts.new((u + nu, out, z + nz)),
                     bm.verts.new((u - nu, out, z - nz)), bm.verts.new((u - nu, inn, z - nz))])
    faces = []
    for r0, r1 in zip(rows, rows[1:]):
        for j in range(4):
            faces.append(bm.faces.new((r0[j], r1[j], r1[(j + 1) % 4], r0[(j + 1) % 4])))
    faces.append(bm.faces.new(rows[0]))
    faces.append(bm.faces.new(list(reversed(rows[-1]))))
    for f in faces:
        f.material_index = mi
    return [v for r in rows for v in r]


def decal_strip(bm, pts, width, lift=0.0004, mi=0, step=0.006):
    """Плоская односторонняя полоска (стебель, прорезь руны) в развёртке: без толщины — контур Outline3D (Cull Front)
    вокруг неё не рисуется, как у росписи."""
    dense = [pts[0]]
    for p0, p1 in zip(pts, pts[1:]):
        n = max(1, int(math.dist(p0, p1) / step + 0.5))
        for i in range(1, n + 1):
            dense.append((p0[0] + (p1[0] - p0[0]) * i / n, p0[1] + (p1[1] - p0[1]) * i / n))
    rows = []
    for i, (u, z) in enumerate(dense):
        a = dense[max(i - 1, 0)]
        b = dense[min(i + 1, len(dense) - 1)]
        du, dz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(du, dz) or 1.0
        nu, nz = -dz / ln * width / 2, du / ln * width / 2
        rows.append([bm.verts.new((u + nu, lift, z + nz)), bm.verts.new((u - nu, lift, z - nz))])
    for r0, r1 in zip(rows, rows[1:]):
        bm.faces.new((r0[0], r1[0], r1[1], r0[1])).material_index = mi
    return [v for r in rows for v in r]


def decal_leaf(bm, center, length, width, rot, lift=0.0005, mi=0, border_mi=None, border=0.0013, n=10, rib_mi=None, mid=True):
    """Плоский лист-наклейка: веер от центра (две окружности для изгиба по свече) + тёмная кайма (нарисованный контур)."""
    cu, cz = center
    c, s = math.cos(rot), math.sin(rot)
    outline = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = math.cos(t) * length / 2
        w = width / 2 * math.sin(t) * (1 + 0.25 * math.cos(t))      # шире к основанию, кончик острый
        outline.append((x, w))

    def place(x, w, k=1.0):
        return bm.verts.new((cu + (x * c - w * s) * k, lift, cz + (x * s + w * c) * k))
    vc = bm.verts.new((cu, lift, cz))
    ring = [place(x, w) for x, w in outline]
    out = [vc] + ring
    if mid:
        mr = [place(x, w, 0.5) for x, w in outline]
        out += mr
    for i in range(n):
        j = (i + 1) % n
        if mid:
            bm.faces.new((vc, mr[i], mr[j])).material_index = mi
            bm.faces.new((mr[i], ring[i], ring[j], mr[j])).material_index = mi
        else:
            bm.faces.new((vc, ring[i], ring[j])).material_index = mi
    if border_mi is not None:
        br = []
        for x, w in outline:
            d = math.hypot(x, w) or 1.0
            br.append(place(x + x / d * border, w + w / d * border))
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((ring[i], br[i], br[j], ring[j])).material_index = border_mi
        out += br
    if rib_mi is not None:      # средняя жилка
        out += decal_strip(bm, [(cu - c * length * 0.45, cz - s * length * 0.45), (cu + c * length * 0.4, cz + s * length * 0.4)],
                           0.0012, lift + 0.0001, rib_mi)
    return out


def face_out(bm, faces):
    """Односторонние наклейки — лицом наружу от оси свечи."""
    flip = []
    for f in faces:
        f.normal_update()
        cc = f.calc_center_median()
        if f.normal.x * cc.x + f.normal.y * cc.y < 0:
            flip.append(f)
    if flip:
        bmesh.ops.reverse_faces(bm, faces=flip)


def wrap_on_body(verts, a0, radius_at, R0):
    """Развёртка → на поверхность свечи: x = дуга вправо от угла a0, y = отступ наружу, z = высота."""
    for v in verts:
        u, n, z = v.co
        a = a0 + u / R0
        r = radius_at(a, z) + n
        v.co = Vector((r * math.cos(a), r * math.sin(a), z))


def band(bm, radius_at, zc, slope, w, t, seg, mi=0, wob=0.0, phase=0.0, arc=None):
    """Лента/шнур на теле свечи: z = zc + slope·x, сечение w (по высоте) × t (наружу); arc=(a0, a1) — кусок."""
    a0, a1 = arc if arc else (0.0, 2 * math.pi)
    closed = arc is None
    n = seg if closed else seg + 1
    rows = []
    for i in range(n):
        a = a0 + (a1 - a0) * i / seg
        z = zc + slope * math.cos(a) * 0.055
        ww = w * (1 + wob * math.sin(7 * a + phase)) / 2
        r = radius_at(a, z)
        c, s = math.cos(a), math.sin(a)
        rows.append([bm.verts.new(((r - 0.002) * c, (r - 0.002) * s, z - ww)), bm.verts.new(((r + t) * c, (r + t) * s, z - ww * 0.9)),
                     bm.verts.new(((r + t) * c, (r + t) * s, z + ww * 0.9)), bm.verts.new(((r - 0.002) * c, (r - 0.002) * s, z + ww))])
    faces = []
    for i in range(n if closed else n - 1):
        r0, r1 = rows[i], rows[(i + 1) % n]
        for j in range(4):
            faces.append(bm.faces.new((r0[j], r1[j], r1[(j + 1) % 4], r0[(j + 1) % 4])))
    if not closed:
        faces.append(bm.faces.new(rows[0]))
        faces.append(bm.faces.new(list(reversed(rows[-1]))))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def drip(bm, radius_at, a, z_top, ln, w, mi=0, seg=8, sink=0.35):
    """Потёк: струйка от края вниз с круглой каплей на конце (не шип); прижат к поверхности (сплющен по нормали)."""
    rb, rs = w * 0.6, w * 0.42
    ln = max(ln, rb * 1.6)
    prof = [(0.0, -ln - rb), (rb * 0.72, -ln - rb * 0.7), (rb, -ln), (rb * 0.8, -ln + rb * 0.75), (rs, -ln + rb * 1.5)]
    if ln > rb * 2.6:
        prof.append((rs * 1.02, -ln * 0.45))
    prof += [(rs * 1.1, 0.0), (rs * 0.75, rs * 0.55), (0.0, rs * 0.75)]
    vs = lathe(bm, prof, seg, mi)
    for v in vs:
        x, y, z = v.co
        zz = z_top + z
        r = radius_at(a, zz) + x * 0.55 - sink * w * 0.4 + w * 0.15
        c, s = math.cos(a), math.sin(a)
        v.co = Vector((r * c - y * s, r * s + y * c, zz))
    return vs


def noise_fn(rnd, amp, terms):
    """Радиальный множитель 1 + amp·Σ sin(m·a + k·z + φ) — комки и вмятины."""
    ph = [(m, k, rnd.uniform(0, 6.28), wt) for m, k, wt in terms]
    tot = sum(t[3] for t in ph)

    def f(a, z):
        return 1 + amp * sum(wt * math.sin(m * a + k * z + p) for m, k, p, wt in ph) / tot
    return f


def wick(bm, z0, mi):
    L.add_cyl(bm, P['wick_r'], P['wick_r'] * 0.8, P['wick_h'] + 0.006, (0, 0, z0 + (P['wick_h'] - 0.006) / 2), seg=6, mi=mi)
    return z0 + P['wick_h']


def set_smooth(ob, on=True):
    for p in ob.data.polygons:
        p.use_smooth = on


# ------------------------------------------------------------------------------------------------
# Свечи
# ------------------------------------------------------------------------------------------------

def tier1():
    """Сальная: широкая, комковатая, наплыв-лужица у основания, рваный верх, много потёков и бугров."""
    Q = P['t1']
    rnd = random.Random(Q['seed'])
    sc = L.work_scene("CandleTier1")
    col = sc.collection
    m_wax = L.material("CT1_Wax", COL['tallow'], rough=0.7)
    m_wick = L.material("CT1_Wick", COL['wick'])
    R, h = Q['r'], Q['h']
    nf = noise_fn(rnd, Q['lump'], [(2, 60, 1.0), (3, 25, 0.8), (5, -70, 0.6), (4, 95, 0.5), (7, 45, 0.35)])
    zp = [rnd.uniform(0, 6.28) for _ in range(2)]

    def ztop(a):
        return 0.006 * math.sin(2 * a + zp[0]) + 0.004 * math.sin(5 * a + zp[1])

    def prof_r(z):
        foot = Q['foot'] * max(0.0, 1 - z / 0.035) ** 2
        return R * (1 + foot - 0.04 * z / h)

    def radius_at(a, z):
        return prof_r(z) * nf(a, z)
    prof = [(0, 0), (prof_r(0) * 0.97, 0), (prof_r(0.004), 0.004)]
    for k in range(1, 19):
        z = 0.004 + (h - 0.014) * k / 18
        prof.append((prof_r(z), z))
    top_k = len(prof)
    prof += [(R * 0.93, h + 0.002), (R * 0.82, h - 0.004), (R * 0.45, h - 0.011), (0, h - 0.013)]

    def warp(co, a, k):
        z = co.z
        if k > 0:
            f = nf(a, z)
            co.x *= f
            co.y *= f
        if k >= top_k - 3:
            co.z += ztop(a) * min(1.0, (k - top_k + 4) / 3)
        return co
    bm = bmesh.new()
    lathe(bm, prof, P['seg'], 0, warp)
    for k in range(Q['drips']):
        a = 2 * math.pi * k / Q['drips'] + rnd.uniform(-0.25, 0.25)
        ln = rnd.uniform(0.025, 0.12)
        drip(bm, radius_at, a, h - 0.006 + ztop(a), ln, rnd.uniform(0.014, 0.022), 0)
    for k in range(Q['lumps']):           # бугры застывшего сала на боках
        a = rnd.uniform(0, 2 * math.pi)
        z = rnd.uniform(0.04, h - 0.05)
        r = radius_at(a, z)
        if k % 2:     # поперечный валик (наплыв, застывший кольцом)
            size = (0.014, rnd.uniform(0.045, 0.06), rnd.uniform(0.014, 0.02))
        else:         # вертикальная капля-бугор
            size = (0.016, rnd.uniform(0.024, 0.032), rnd.uniform(0.03, 0.045))
        L.add_blob(bm, size, (r * math.cos(a), r * math.sin(a), z), 0, matrix=L.rot_matrix(rz=a), subdiv=1)
    zw = wick(bm, h - 0.013, 1)
    for f in bm.faces:
        f.smooth = f.material_index == 0
    L.new_object(col, "Candle", bm, [m_wax, m_wick])
    return sc, (0, 0, h * P['grip_frac']), (0, 0, zw), h


def tier2():
    """Пчелиный воск: ровный цилиндр со скруглёнными кромками, по середине — перекрещённые полоски ткани."""
    Q = P['t2']
    sc = L.work_scene("CandleTier2")
    col = sc.collection
    m_wax = L.material("CT2_Wax", COL['beeswax'], rough=0.45)
    m_rib = L.material("CT2_Ribbon", COL['ribbon'], rough=0.95)
    m_wick = L.material("CT2_Wick", COL['wick'])
    R, h = Q['r'], Q['h']

    def radius_at(a, z):
        return R
    prof = [(0, 0), (R * 0.95, 0), (R * 0.995, 0.004), (R, 0.012), (R, h * 0.5), (R, h - 0.012), (R * 0.985, h - 0.004),
            (R * 0.93, h), (R * 0.8, h - 0.002), (R * 0.4, h - 0.006), (0, h - 0.007)]
    bm = bmesh.new()
    lathe(bm, prof, P['seg'], 0)
    zw = wick(bm, h - 0.007, 1)
    L.new_object(col, "Candle", bm, [m_wax, m_wick])
    # три слоя ленты: внизу почти ровно, две наискосок крест-накрест
    bm = bmesh.new()
    for zc, slope, w, t, ph in ((h * 0.47, -0.10, 0.030, 0.0025, 0.0), (h * 0.53, 0.32, 0.028, 0.0042, 1.3),
                                (h * 0.58, -0.26, 0.027, 0.0058, 2.6)):
        band(bm, radius_at, zc, slope, w, t, 32, 0, wob=0.12, phase=ph)
    # оторванный хвостик спереди справа
    band(bm, radius_at, h * 0.52, 0.9, 0.022, 0.0072, 6, 0, wob=0.2, arc=(math.radians(-62), math.radians(-38)))
    ob = L.new_object(col, "Ribbon", bm, [m_rib])
    set_smooth(ob, False)
    return sc, (0, 0, h * P['grip_frac']), (0, 0, zw), h


def tier3():
    """Травяная: зелёный воск с потёками у края, впрессованные веточка, листья и мелкие цветы."""
    Q = P['t3']
    rnd = random.Random(Q['seed'])
    sc = L.work_scene("CandleTier3")
    col = sc.collection
    m_wax = L.material("CT3_Wax", COL['herb'], rough=0.6)
    m_wick = L.material("CT3_Wick", COL['wick'])
    m_leaf = L.material("CT3_Leaf", COL['leaf'])
    m_dark = L.material("CT3_LeafDark", COL['leaf_dark'])
    m_speck = L.material("CT3_Speck", COL['speck'])
    m_stem = L.material("CT3_Stem", COL['stem'])
    m_pet = L.material("CT3_Petal", COL['petal'])
    m_pis = L.material("CT3_Pistil", COL['pistil'])
    R, h = Q['r'], Q['h']
    nf = noise_fn(rnd, Q['lump'], [(3, 17, 1.0), (5, -11, 0.7), (2, 29, 0.5)])

    def prof_r(z):
        return R * (1 + 0.03 * max(0.0, 1 - z / 0.02) - 0.02 * z / h)

    def radius_at(a, z):
        return prof_r(z) * nf(a, z)
    prof = [(0, 0), (prof_r(0) * 0.96, 0), (prof_r(0.004), 0.004)]
    for k in range(1, 11):
        z = 0.004 + (h - 0.012) * k / 10
        prof.append((prof_r(z), z))
    prof += [(R * 0.95, h - 0.001), (R * 0.82, h - 0.004), (R * 0.4, h - 0.009), (0, h - 0.010)]

    def warp(co, a, k):
        if k > 0:
            f = nf(a, co.z)
            co.x *= f
            co.y *= f
        return co
    bm = bmesh.new()
    lathe(bm, prof, P['seg'], 0, warp)
    for k in range(Q['drips']):
        a = 2 * math.pi * k / Q['drips'] + rnd.uniform(-0.3, 0.3)
        drip(bm, radius_at, a, h - 0.006, rnd.uniform(0.012, 0.055), rnd.uniform(0.011, 0.016), 0, seg=7)
    zw = wick(bm, h - 0.010, 1)
    for f in bm.faces:
        f.smooth = f.material_index == 0
    L.new_object(col, "Candle", bm, [m_wax, m_wick])

    # --- впрессованные травы: наклейки в развёртке (u вправо от центра лица, z вверх), потом на поверхность ---
    bm = bmesh.new()
    vs = []
    LF, DK, ST, PT, PS, SP = 0, 1, 2, 3, 4, 5          # лист, тёмная кайма/жилка, стебель, лепесток, сердцевина
    # веточка слева: стебель и пары листиков
    vs += decal_strip(bm, [(-0.036, 0.045), (-0.029, 0.08), (-0.019, 0.125), (-0.010, 0.158)], 0.0022, 0.0003, ST)
    for i in range(6):
        t = 0.12 + 0.15 * i
        u = -0.036 + 0.026 * t
        z = 0.035 + 0.123 * t
        sz = 0.026 - 0.002 * i
        for rot in (math.radians(38), math.radians(142)):
            cu, cz = u + math.cos(rot) * sz * 0.5, z + math.sin(rot) * sz * 0.5
            vs += decal_leaf(bm, (cu, cz), sz, sz * 0.42, rot, 0.0005, LF, DK, 0.0009, n=8, mid=False)
    vs += decal_leaf(bm, (-0.007, 0.168), 0.02, 0.009, math.radians(70), 0.0005, LF, DK, 0.0009, n=8, mid=False)
    # крупные листья снизу (с жилкой)
    vs += decal_leaf(bm, (0.027, 0.072), 0.066, 0.026, math.radians(66), 0.0005, LF, DK, rib_mi=DK)
    vs += decal_leaf(bm, (-0.047, 0.05), 0.044, 0.018, math.radians(108), 0.0005, LF, DK, rib_mi=DK)
    # цветочная веточка справа
    vs += decal_strip(bm, [(0.010, 0.088), (0.016, 0.12), (0.022, 0.15), (0.030, 0.172)], 0.0018, 0.0003, ST)
    vs += decal_strip(bm, [(0.016, 0.12), (0.006, 0.148)], 0.0015, 0.0003, ST)
    vs += decal_leaf(bm, (0.024, 0.112), 0.015, 0.006, math.radians(30), 0.0005, LF, DK, 0.0008, n=6, mid=False)
    vs += decal_leaf(bm, (0.008, 0.106), 0.013, 0.005, math.radians(145), 0.0005, LF, DK, 0.0008, n=6, mid=False)

    def flower(u, z, s):
        out = []
        for k in range(5):
            a = 2 * math.pi * k / 5 + 0.3
            out += decal_leaf(bm, (u + math.cos(a) * s * 0.42, z + math.sin(a) * s * 0.42), s * 0.75, s * 0.55, a, 0.0007, PT, DK,
                              0.0007, n=5, mid=False)
        out += decal_leaf(bm, (u, z), s * 0.4, s * 0.4, 0.0, 0.0009, PS, None, n=5, mid=False)
        return out
    for u, z, s in ((0.03, 0.176, 0.012), (0.006, 0.152, 0.011), (-0.03, 0.205, 0.010), (0.046, 0.14, 0.009),
                    (-0.048, 0.098, 0.009), (0.05, 0.05, 0.008)):
        vs += flower(u, z, s)
    for k in range(Q['specks']):              # светлые крапинки трав в воске (по всей поверхности)
        u = rnd.uniform(-math.pi, math.pi) * R
        vs += decal_leaf(bm, (u, rnd.uniform(0.02, h - 0.02)), rnd.uniform(0.005, 0.011), rnd.uniform(0.003, 0.006),
                         rnd.uniform(0, 3.14), 0.0003, SP, None, n=5, mid=False)
    k_s = Q['herb_scale']                     # травы крупнее/мельче целиком, от центра лица
    for v in vs:
        v.co.x *= k_s
        v.co.z = 0.11 + (v.co.z - 0.11) * k_s
    wrap_on_body(vs, -math.pi / 2, radius_at, R)
    face_out(bm, bm.faces[:])
    ob = L.new_object(col, "Herbs", bm, [m_leaf, m_dark, m_stem, m_pet, m_pis, m_speck])
    set_smooth(ob, False)
    return sc, (0, 0, h * P['grip_frac']), (0, 0, zw), h


RUNES = {   # черты рун в развёртке, ячейка ~0.024 × 0.036 (u, z от центра)
    'mannaz': [[(-0.011, -0.018), (-0.011, 0.018)], [(0.011, -0.018), (0.011, 0.018)],
               [(-0.011, 0.018), (0.011, 0.0)], [(0.011, 0.018), (-0.011, 0.0)]],
    'fehu': [[(-0.008, -0.018), (-0.008, 0.018)], [(-0.008, 0.006), (0.010, 0.017)], [(-0.008, -0.005), (0.010, 0.006)]],
    'othala': [[(0.0, 0.018), (0.011, 0.005), (-0.009, -0.018)], [(0.0, 0.018), (-0.011, 0.005), (0.009, -0.018)]],
    'laguz': [[(-0.004, -0.018), (-0.004, 0.018)], [(-0.004, 0.018), (0.009, 0.008)]],
    'uruz': [[(-0.009, -0.018), (-0.009, 0.016), (0.009, 0.008), (0.009, -0.018)]],
}


def tier4():
    """Рябиновая свеча ведьмы: высокая, тёмно-красная, с нависающим краем, рунами, шнуром и янтарным амулетом."""
    Q = P['t4']
    rnd = random.Random(Q['seed'])
    sc = L.work_scene("CandleTier4")
    col = sc.collection
    m_wax = L.material("CT4_Wax", COL['rowan'], rough=0.5)
    m_wick = L.material("CT4_Wick", COL['wick'])
    m_rune = L.material("CT4_Rune", COL['rune'])
    m_rune_rim = L.material("CT4_RuneRim", COL['rune_rim'])
    m_cord = L.material("CT4_Cord", COL['cord'])
    m_brass = L.material("CT4_Brass", COL['brass'], rough=0.4)
    m_amber = L.material("CT4_Amber", COL['amber'], rough=0.2, emission=COL['amber'])
    m_amber.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = Q['glow']
    R, h = Q['r'], Q['h']
    nf = noise_fn(rnd, Q['lump'], [(3, 13, 1.0), (2, -21, 0.7)])

    def prof_r(z):
        t = z / h
        base = 1 + 0.06 * max(0.0, 1 - z / 0.03) ** 2       # чуть расширена у основания
        return R * (base - 0.035 * math.sin(math.pi * t))   # и слегка «талия» посередине

    def radius_at(a, z):
        return prof_r(z) * nf(a, z)
    prof = [(0, 0), (prof_r(0) * 0.97, 0), (prof_r(0.004), 0.004)]
    for k in range(1, 12):
        z = 0.004 + (h - 0.03) * k / 11
        prof.append((prof_r(z), z))
    prof += [(R * 1.05, h - 0.014), (R * 1.07, h - 0.004), (R * 0.97, h + 0.003), (R * 0.82, h - 0.006),
             (R * 0.4, h - 0.012), (0, h - 0.013)]

    def warp(co, a, k):
        if k > 0:
            f = nf(a, co.z)
            co.x *= f
            co.y *= f
        return co
    bm = bmesh.new()
    lathe(bm, prof, P['seg'], 0, warp)
    for a, ln in ((math.radians(-20), 0.05), (math.radians(-52), 0.03), (math.radians(160), 0.04))[:Q['drips']]:
        drip(bm, lambda a_, z_: radius_at(a_, z_) * (1.05 if z_ > h - 0.02 else 1.0), a, h - 0.008, ln, 0.015, 0, seg=7)
    zw = wick(bm, h - 0.013, 1)
    for f in bm.faces:
        f.smooth = f.material_index == 0
    L.new_object(col, "Candle", bm, [m_wax, m_wick])

    # --- руны: две колонки на лице; прорези — плоские наклейки (без контура), тёмная черта поверх светлой каймы ---
    bm = bmesh.new()
    vs = []
    for name, u, zt in (('mannaz', -0.026, 0.60), ('fehu', -0.026, 0.38), ('othala', -0.026, 0.16),
                        ('laguz', 0.022, 0.42), ('uruz', 0.022, 0.17)):
        for stroke in RUNES[name]:
            pts = [(u + p[0] * P['rune_scale'], zt * h + p[1] * P['rune_scale']) for p in stroke]
            vs += decal_strip(bm, pts, P['rune_w'] + 0.0016, 0.0004, 1)
            vs += decal_strip(bm, pts, P['rune_w'], 0.0006, 0)
    wrap_on_body(vs, -math.pi / 2, radius_at, R)
    face_out(bm, bm.faces[:])
    ob = L.new_object(col, "Runes", bm, [m_rune, m_rune_rim])
    set_smooth(ob, False)

    # --- шнур (два витка) и амулет ---
    bm = bmesh.new()
    zc = h * 0.77
    for k, (dz, tilt) in enumerate(((0.0, 0.05), (0.008, -0.06))):
        band(bm, radius_at, zc + dz, tilt, 0.0065, 0.0055, 28, 0)
    vs = []
    au = Q['charm_u']                                  # амулет справа на лице (по дуге)
    za = h * 0.6
    vs += ellipsoid(bm, (0.010, 0.008, 0.006), (au - 0.002, 0.004, zc - 0.002), seg=5, rows=2, mi=0)      # узел
    vs += strip(bm, [(au - 0.002, zc - 0.004), (au, za + 0.024)], 0.003, 0.004, 0.0005, mi=0)              # подвес
    bmv = len(bm.verts)
    L.add_torus(bm, 0.0045, 0.0015, (au, 0.004, za + 0.023), seg=10, ring=4, mi=1, matrix=L.rot_matrix(rx=math.pi / 2))
    L.add_torus(bm, 0.0125, 0.0024, (0, 0, 0), seg=16, ring=5, mi=1, matrix=Matrix.Translation((au, 0.0045, za)) @
                Matrix.Diagonal((1.0, 1.0, 1.3, 1.0)) @ L.rot_matrix(rx=math.pi / 2))
    bm.verts.ensure_lookup_table()
    vs += bm.verts[bmv:]
    vs += ellipsoid(bm, (0.031, 0.023, 0.011), (au, 0.006, za), rot=math.pi / 2, seg=8, rows=4, mi=2)
    wrap_on_body(vs, -math.pi / 2, radius_at, R)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = L.new_object(col, "Charm", bm, [m_cord, m_brass, m_amber])
    for p in ob.data.polygons:
        p.use_smooth = p.material_index == 2
    return sc, (0, 0, h * P['grip_frac']), (0, 0, zw), h


def tri_count(sc):
    return sum(len(p.vertices) - 2 for o in sc.collection.all_objects if o.type == 'MESH' for p in o.data.polygons)


EXPORT = globals().get("EXPORT") or L.want_export()
for i, fn in enumerate((tier1, tier2, tier3, tier4), 1):
    sc, grip, flame, h = fn()
    print("TRIS", sc.name, tri_count(sc))
    result = L.finish(sc, f"CandleTier{i}", P, (), CONCEPT_DIR, target=(0, 0, h * 0.5), dist=P['cam_dist'], views=P['views'],
                      height=P['cam_height'], version=f"{P['version']}_t{i}", export=EXPORT, origin=grip,
                      meta={"collider": "none", "sockets": {"Flame": flame, "Grip": grip}})
    print("RESULT", result)
