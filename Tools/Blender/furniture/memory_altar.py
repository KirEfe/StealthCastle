"""Алтарь памяти сестры Калины (погреб). Концепта нет — по описанию. В Unity — «MemoryAltar».

Низкий каменный алтарь: цоколь, тело с двенадцатью арочными нишами спереди (настоящие углубления, в каждой —
огарок свечи), толстая плита сверху. На плите — пепельно-серая дорожка через всю длину (концы свисают по бокам),
грозди сухой рябины и чёрное перо. Перед смотрит в −Y, спина — к стене.
Огонь — точки Flame, Flame2 … Flame12 на кончиках фитилей (горит/не горит — в Unity). Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import altar_parts as A  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
import house_parts_small as H  # noqa: E402
from mathutils import Vector  # noqa: E402

importlib.reload(L)
importlib.reload(A)
importlib.reload(S)
importlib.reload(H)

P = dict(
    plinth=(1.84, 0.68, 0.10),             # цоколь: ширина, глубина, высота
    body=(1.66, 0.60),                     # тело: ширина, глубина (от цоколя до плиты)
    slab=(1.80, 0.70, 0.15),               # плита сверху
    slab_front=-0.36,                      # передний край плиты (y)
    cols=6, rows=2,                        # ниши: столбцы × ряды (12)
    tile_depth=0.17, tile_gap=0.0,         # толщина лицевых блоков с нишами и шов между ними
    hole_w=0.18, hole_rect=0.14, hole_sill=0.075,   # ниша: ширина, высота прямой части, высота подоконника в блоке
    niche_d=0.13,                          # глубина ниши
    candle_r=(0.028, 0.036), candle_h=(0.055, 0.13), wick_h=0.016,
    runner_w=0.40, runner_y=-0.03, runner_hang=0.30, runner_t=0.007,
    seed=5,
    ink=0.05, ink_fine=0.012,
    version="v5",
)
COL = dict(
    stone=(0.44, 0.42, 0.45), slab=(0.52, 0.50, 0.52), plinth=(0.39, 0.37, 0.40),
    niche=(0.20, 0.17, 0.16),              # нутро ниши — закопчённая тень
    wax=(0.93, 0.87, 0.72), wick=(0.12, 0.10, 0.08),
    cloth=(0.63, 0.61, 0.59), cloth_band=(0.42, 0.40, 0.40),
    berry=(0.68, 0.12, 0.10), stem=(0.42, 0.30, 0.18), leaf=(0.50, 0.40, 0.22),
    feather=(0.10, 0.10, 0.13), feather_hi=(0.22, 0.23, 0.30),
)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/memory_altar"


# ---------------------------------------------------------------- свои помощники
def niche_tile(bm, x0, x1, z0, z1, yf, td, hw, rect_h, sill, nd, mi_face=0, mi_in=1):
    """Лицевой каменный блок [x0..x1]×[z0..z1] толщиной td (от yf назад) с арочной нишей глубиной nd —
    настоящая полость: кольцо лицевой грани, стенки ниши, дно ниши, бока и тыл блока (замкнутое тело).
    Вершины внешнего прямоугольника и арки идут по одним лучам из центра арки — грань лица из четырёхугольников."""
    cx = (x0 + x1) / 2
    cz = z0 + sill + rect_h                     # линия пяты арки
    r = hw / 2
    th = [math.pi * i / 8 for i in range(9)]
    th += [math.atan2(-rect_h, -r), math.atan2(-rect_h, r), -math.pi / 2]
    th += [math.atan2(zz - cz, xx - cx) for xx in (x0, x1) for zz in (z0, z1)]

    def outer(t):
        c, s = math.cos(t), math.sin(t)
        k = []
        if c > 1e-9:
            k.append((x1 - cx) / c)
        if c < -1e-9:
            k.append((x0 - cx) / c)
        if s > 1e-9:
            k.append((z1 - cz) / s)
        if s < -1e-9:
            k.append((z0 - cz) / s)
        d = min(k)
        return cx + c * d, cz + s * d

    def inner(t):
        c, s = math.cos(t), math.sin(t)
        if t >= -1e-9 or t <= -math.pi + 1e-9:
            return cx + c * r, cz + max(s, 0.0) * r
        k = [rect_h / -s]
        if abs(c) > 1e-9:
            k.append(r / abs(c))
        d = min(k)
        return cx + c * d, cz + s * d
    # Точки внешнего прямоугольника — общие доли по краям: верх = низ, лево = право (у всех блоков одинаковы),
    # поэтому соседние блоки сшиваются вершина в вершину. Внутренний контур — по лучу из центра арки к каждой точке.
    w, h = x1 - x0, z1 - z0
    fx, fz = {0.0, 1.0}, {0.0, 1.0}
    for t in th:
        x, z = outer(t)
        if abs(z - z0) < 1e-9 or abs(z - z1) < 1e-9:
            fx.add(round((x - x0) / w, 5))
        else:
            fz.add(round((z - z0) / h, 5))
    def thin(fs):                               # без почти-дублей; края 0 и 1 — всегда точные
        out = [0.0]
        for f in sorted(fs):
            if f - out[-1] > 0.02 and 1.0 - f > 0.02:
                out.append(f)
        return out + [1.0]
    fx, fz = thin(fx), thin(fz)
    pts = {(x0 + w * f, zz) for f in fx for zz in (z0, z1)} | {(xx, z0 + h * f) for f in fz for xx in (x0, x1)}
    pts = sorted(pts, key=lambda q: math.atan2(q[1] - cz, q[0] - cx))
    th = [math.atan2(q[1] - cz, q[0] - cx) for q in pts]
    outer_pts = pts
    of = [bm.verts.new((x, yf, z)) for x, z in outer_pts]
    ob = [bm.verts.new((x, yf + td, z)) for x, z in outer_pts]
    inf = [bm.verts.new((x, yf, z)) for x, z in map(inner, th)]
    inb = [bm.verts.new((x, yf + nd, z)) for x, z in map(inner, th)]
    n = len(th)
    faces = []

    def F(vs, mi):
        f = bm.faces.new(vs)
        f.material_index = mi
        faces.append(f)
    for i in range(n):
        j = (i + 1) % n
        F((of[i], of[j], inf[j], inf[i]), mi_face)
        F((inf[i], inf[j], inb[j], inb[i]), mi_in)
        F((of[i], ob[i], ob[j], of[j]), mi_face)
    F(list(inb), mi_in)
    F(list(ob), mi_face)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return cx, z0 + sill


def weld_blocks(bm, xl, zlo, zhi, mi_face=0):
    """Сшить соседние блоки в одно тело: общие вершины, внутренние боковые грани (стыки блоков) удалить —
    иначе каждый блок обводится своим контуром и лицо читается решёткой. Остаются бока только по периметру."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    inner = []
    for f in bm.faces:
        if f.material_index != mi_face:
            continue
        f.normal_update()
        c = f.calc_center_median()
        side = abs(f.normal.x) > 0.9 or abs(f.normal.z) > 0.9
        if side and abs(c.x) < xl - 1e-4 and zlo + 1e-4 < c.z < zhi - 1e-4:
            inner.append(f)
    bmesh.ops.delete(bm, geom=inner, context='FACES_ONLY')
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context='EDGES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def candle_stub(bm, base, r, h, wick_h, rnd, mi_wax=0, mi_wick=1):
    """Огарок: тело вращения (лужица, стенка, оплывший край, ямка), два потёка, фитиль. Возвращает кончик фитиля."""
    x, y, z = base
    prof = [(0, z), (r * 1.45, z), (r * 1.3, z + 0.006), (r, z + 0.012), (r * 0.98, z + h - 0.012), (r * 0.9, z + h),
            (r * 0.55, z + h - 0.006), (0, z + h - 0.008)]
    S.lathe(bm, prof, seg=10, center=(x, y, 0), mi=mi_wax)
    for k in range(2):
        a = rnd.uniform(-2.5, -0.6)               # потёки — к зрителю
        ln = rnd.uniform(0.025, min(0.06, h * 0.6))
        w = rnd.uniform(0.010, 0.014)
        px, py = x + math.cos(a) * (r + 0.001), y + math.sin(a) * (r + 0.001)
        L.add_cyl(bm, w / 2, w / 2, ln, (px, py, z + h - 0.006 - ln / 2), seg=5, mi=mi_wax)
        L.add_blob(bm, (w * 1.2, w * 1.1, w * 1.3), (px, py, z + h - 0.006 - ln), mi_wax)
    zt = z + h - 0.008
    L.add_cyl(bm, 0.0035, 0.003, wick_h, (x, y, zt + wick_h / 2), seg=5, mi=mi_wick)
    return (x, y, zt + wick_h)


def strip_sheet(bm, path, nrm, ys, thick, mi_fn, off_fn):
    """Полотно вдоль ломаной path (точки XZ) шириной по Y (значения ys); nrm — нормали пути (XZ);
    off_fn(i, k) — сдвиг по нормали (складки); mi_fn(i) — материал полосы. Замкнутое тело толщиной thick."""
    uvl = S.uv_layer(bm)
    top, bot = [], []
    for i, ((x, z), (nx, nz)) in enumerate(zip(path, nrm)):
        rt, rb = [], []
        for k, y in enumerate(ys):
            o = off_fn(i, k)
            p = Vector((x + nx * o, y, z + nz * o))
            rt.append(bm.verts.new(p + Vector((nx, 0, nz)) * thick / 2))
            rb.append(bm.verts.new(p - Vector((nx, 0, nz)) * thick / 2))
        top.append(rt)
        bot.append(rb)
    faces = []

    def F(vs, mi):
        f = bm.faces.new(vs)
        f.material_index = mi
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.x, lp.vert.co.y)
        faces.append(f)
    n, m = len(path), len(ys)
    for i in range(n - 1):
        mi = mi_fn(i)
        for k in range(m - 1):
            F((top[i][k], top[i][k + 1], top[i + 1][k + 1], top[i + 1][k]), mi)
            F((bot[i][k], bot[i + 1][k], bot[i + 1][k + 1], bot[i][k + 1]), mi)
        for k in (0, m - 1):
            F((top[i][k], top[i + 1][k], bot[i + 1][k], bot[i][k]), mi)
    for i in (0, n - 1):
        for k in range(m - 1):
            F((top[i][k], bot[i][k], bot[i][k + 1], top[i][k + 1]), mi_fn(min(i, n - 2)))
    for f in faces:
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=faces)


# ---------------------------------------------------------------- алтарь
def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("MemoryAltar")
    col = sc.collection
    m_stone = H.mottled_material("MA_Stone", COL['stone'], amp=0.14, scale=5.0, rough=0.95)
    m_slab = H.mottled_material("MA_Slab", COL['slab'], amp=0.12, scale=4.0, rough=0.95)
    m_plinth = H.mottled_material("MA_Plinth", COL['plinth'], amp=0.12, scale=5.0, rough=0.95)
    m_niche = L.material("MA_Niche", COL['niche'], rough=1.0)
    m_wax = L.material("MA_Wax", COL['wax'], rough=0.6)
    m_wick = L.material("MA_Wick", COL['wick'])
    m_cloth = H.mottled_material("MA_Cloth", COL['cloth'], amp=0.06, scale=30.0, rough=1.0)
    m_band = L.material("MA_ClothBand", COL['cloth_band'], rough=1.0)
    m_berry = L.material("MA_Berry", COL['berry'], rough=0.5)
    m_stem = L.material("MA_Stem", COL['stem'])
    m_leaf = L.material("MA_Leaf", COL['leaf'])
    m_fea = L.material("MA_Feather", COL['feather'], rough=0.5)
    m_fea2 = L.material("MA_FeatherHi", COL['feather_hi'], rough=0.5)

    pw, pd, ph = P['plinth']
    bw, bd = P['body']
    sw, sd, sh = P['slab']
    ys0 = P['slab_front']
    yb0 = -bd / 2                      # лицо тела
    yb1 = bd / 2                       # спина тела
    zb0 = ph
    zb1 = 1.10 - sh                    # низ плиты

    # --- цоколь: обколотый камень, шире книзу ---
    def warp_plinth(co, size):
        t = (co.z + size[2] / 2) / size[2]
        k = 1 + 0.015 * (1 - t)
        co.x *= k
        co.y *= k
        return co
    plinth = L.board(col, "Plinth", (pw, pd, ph), (0, ys0 + 0.01 + pd / 2, ph / 2), m_plinth, cuts=(6, 2, 0), warp=warp_plinth)
    A.noisy(plinth.data.vertices, 0.008, freq=4.0, seed=3, axes=(1, 1, 0.5))
    L.bevel(plinth, 0.018, 2)

    # --- плита: толстая, края обколоты ---
    slab = L.board(col, "Slab", (sw, sd, sh), (0, ys0 + sd / 2, zb1 + sh / 2), m_slab, cuts=(8, 3, 0))
    A.noisy(slab.data.vertices, 0.007, freq=3.5, seed=7, axes=(1, 1, 0.6))
    L.bevel(slab, 0.022, 2)

    # --- тело: задний блок (за нишами) + лицевые блоки с нишами ---
    td = P['tile_depth']
    yf = yb0
    back = L.board(col, "BodyBack", (bw, yb1 - (yf + td) + 0.004, zb1 - zb0 + 0.01), (0, (yf + td - 0.004 + yb1) / 2, (zb0 + zb1) / 2),
                   m_stone)
    L.bevel(back, 0.01, 1)

    bm = bmesh.new()
    cw = bw / P['cols']
    rh = (zb1 - zb0) / P['rows']
    g = P['tile_gap'] / 2
    sills = []
    for rrow in range(P['rows'] - 1, -1, -1):          # сверху вниз — нумерация огней с верхнего ряда
        for c in range(P['cols']):
            x0 = -bw / 2 + cw * c
            z0 = zb0 + rh * rrow
            dy = 0.0                                     # лицо сплошное: швы между блоками давали «решётку»
            sills.append(niche_tile(bm, x0 + g, x0 + cw - g, z0 + g, z0 + rh - g, yf + dy, td - dy, P['hole_w'], P['hole_rect'],
                                    P['hole_sill'] - g, P['niche_d'], 0, 1))
    weld_blocks(bm, bw / 2, zb0, zb1)
    L.new_object(col, "NicheBlocks", bm, [m_stone, m_niche])

    # скрытое ядро (толстый контур силуэта тела): за дном ниш, внутри боков и спины
    ink = P['ink']
    cy0 = yf + P['niche_d'] + 0.035
    cy1 = yb1 - ink + 0.008
    L.board(col, "Core", (bw - 2 * ink + 0.016, cy1 - cy0, zb1 - zb0 - 0.02), (0, (cy0 + cy1) / 2, (zb0 + zb1) / 2), m_stone)

    # --- огарки в нишах ---
    bm = bmesh.new()
    flames = []
    for (cx, zs) in sills:
        r = rnd.uniform(*P['candle_r'])
        h = rnd.uniform(*P['candle_h'])
        flames.append(candle_stub(bm, (cx + rnd.uniform(-0.012, 0.012), yf + 0.062, zs), r, h, P['wick_h'], rnd))
    L.new_object(col, "Candles", bm, [m_wax, m_wick])

    # --- дорожка: вдоль плиты, концы свисают по бокам ---
    zt = 1.10 + 0.012
    rc = 0.04
    hang = P['runner_hang']
    path, nrm = [], []
    left = []
    for i in range(6):                               # свисающий конец (снизу вверх)
        t = i / 6
        left.append(((-sw / 2 - 0.01, zt - rc - hang * (1 - t)), (-1, 0)))
    for i in range(5):                               # перегиб через край
        a = math.pi - math.pi / 2 * i / 4
        left.append(((-sw / 2 + rc - 0.01 + math.cos(a) * rc, zt - rc + math.sin(a) * rc), (math.cos(a), math.sin(a))))
    mid = [((-sw / 2 + rc + (sw - 2 * rc) * i / 14, zt), (0, 1)) for i in range(1, 14)]
    right = [((-p[0], p[1]), (-q[0], q[1])) for p, q in reversed(left)]
    for p, q in left + mid + right:
        path.append(p)
        nrm.append(q)
    W = P['runner_w']
    nw = 6
    ys = [P['runner_y'] - W / 2 + W * k / nw for k in range(nw + 1)]
    n = len(path)

    def off(i, k):
        x, z = path[i]
        hang_t = max(0.0, (zt - rc - z) / hang)      # 0 на плите … 1 у края
        wave = math.sin(k / nw * math.pi * 3 + (0.7 if x < 0 else 2.1))
        return 0.004 * math.sin(x * 9 + k) + hang_t * 0.022 * wave
    band = {1, 2, n - 3, n - 4}

    def mi(i):
        return 1 if i in band else 0
    bm = bmesh.new()
    strip_sheet(bm, path, nrm, ys, P['runner_t'], mi, off)
    L.new_object(col, "Runner", bm, [m_cloth, m_band])

    # --- сухая рябина: веточки и грозди ягод ---
    bm = bmesh.new()
    bunches = [(-0.52, -0.16, 0.6), (0.30, 0.06, -0.4), (0.62, -0.20, 2.3), (-0.20, 0.12, 1.4)]
    for bi, (bx, by, ang) in enumerate(bunches):
        z0 = zt + 0.006 if abs(by - P['runner_y']) < W / 2 else 1.10 + 0.004
        d = Vector((math.cos(ang), math.sin(ang), 0))
        sd_ = Vector((-d.y, d.x, 0))
        base = Vector((bx, by, z0 + 0.008)) - d * 0.16
        S.branch(bm, [base, base + d * 0.08 + sd_ * 0.01 + Vector((0, 0, 0.006)), base + d * 0.15 + Vector((0, 0, 0.012))],
                 0.006, 0.004, sides=4, mi=1)
        for k in range(3):                            # листочки (сухие, пёрышком)
            a = ang + rnd.uniform(-1.2, 1.2) + math.pi
            c = base + d * rnd.uniform(0.0, 0.08) + Vector((math.cos(a), math.sin(a), 0)) * 0.05
            L.add_blob(bm, (0.075, 0.022, 0.006), (c.x, c.y, z0 + 0.004), 2, L.rot_matrix(rz=a, ry=rnd.uniform(-0.15, 0.15)))
        nb = 16 if bi < 3 else 9
        c0 = Vector((bx, by, z0))
        for k in range(nb):                           # ягоды: плотная горка
            a = rnd.uniform(0, 2 * math.pi)
            rr = 0.055 * math.sqrt(rnd.random())
            hz = 0.018 + 0.02 * (1 - rr / 0.055) + rnd.uniform(0, 0.008)
            br = rnd.uniform(0.013, 0.017)
            L.add_blob(bm, (2 * br, 2 * br, 2 * br * 0.92), (c0.x + math.cos(a) * rr * 1.25, c0.y + math.sin(a) * rr, z0 + hz - 0.004), 0)
    for (x, y) in ((-0.30, -0.27), (0.12, -0.25), (0.47, -0.05)):   # несколько ягод раскатились
        L.add_blob(bm, (0.03, 0.03, 0.028), (x, y, zt + 0.018 if abs(y - P['runner_y']) < W / 2 else 1.10 + 0.016), 0)
    L.new_object(col, "Rowan", bm, [m_berry, m_stem, m_leaf])

    # --- чёрное перо: лопасть, светлый отлив по краю, стержень ---
    bm = bmesh.new()
    fm = L.rot_matrix(rz=math.radians(-24), loc=(0.02, -0.13, zt + 0.01))
    L.add_blob(bm, (0.42, 0.10, 0.014), (0, 0, 0), 0, fm, subdiv=2)
    L.add_blob(bm, (0.14, 0.06, 0.012), (0.15, 0.016, 0.002), 1, fm)
    A.add_tube(bm, [fm @ Vector((-0.29, 0.0, 0.0)), fm @ Vector((-0.19, 0.0, 0.005)), fm @ Vector((0.2, 0.0, 0.007))], 0.0045,
               ring=4, mi=1)
    L.new_object(col, "Feather", bm, [m_fea, m_fea2])
    return sc, flames


sc, flames = build()
H.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
A.preview_ao(sc)
sockets = {("Flame" if i == 0 else f"Flame{i + 1}"): f for i, f in enumerate(flames)}
result = L.finish(sc, "MemoryAltar", P, ("Plinth", "Slab", "Core"), CONCEPT_DIR, target=(0, 0, 0.6), dist=3.6,
                  views=(-30, 25), height=0.5, version=P['version'], export=EXPORT,
                  meta={"collider": "box", "sockets": sockets})
print("RESULT", result)
