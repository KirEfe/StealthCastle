"""Каменный очаг (концепт: Concepts/Furniture/furn_fireplace.jpg, папка ArtSource: furn_fireplace). В Unity — «Fireplace_Stump».

Очаг из круглых полевых камней: широкая арка-топка (настоящая пустота), полукруглый под из плит перед ней,
внутри — угли с поленьями и чёрный котёл на крюке с перекладины; толстая деревянная полка-мантель со свечами
и горшками; над ней — сужающийся каменный колпак и труба с шапкой из крупных плит.
Задняя сторона плоская (прислоняется к стене дома в +Y); саму стену дома не строим — она часть оболочки дома.
Под камнями — «раствор» (сердцевина): он и даёт тёмные швы и толстый внешний контур. Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import bpy  # noqa: E402
import furn_lib as L  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

importlib.reload(L)

P = dict(
    base_w=1.38, base_y=(-0.33, 0.35), base_h=1.04,   # низ: ширина, фасад/зад сердцевины по Y, высота до мантеля
    open_r=0.33, spring=0.40, ring_t=0.19,          # топка: полуширина (радиус арки), высота пят арки, ширина кольца камней
    floor_z=0.06, chamber_back=0.12,                # уровень пода и передняя грань задней стенки топки
    hearth=(0.6, 0.30, 0.06),                      # полукруглый под перед топкой: полуоси X, вынос вперёд, толщина
    mantel=(1.62, 0.34, 0.145), mantel_y=-0.27,      # полка: длина, глубина, толщина; центр по Y
    hood_bot=(0.48, -0.2), hood_top=(0.28, 0.0, 1.6),   # колпак: полуширина и фасад внизу; вверху + высота
    chim_top=(0.26, 0.02, 2.07),                   # труба вверху: полуширина, фасад, высота
    cap_h=0.13, cap_over=0.06,                     # шапка трубы: высота плит и свес
    row_base=0.17, row_side=0.2, row_hood=0.19, row_chim=0.16,     # высота рядов камней
    stone_d=0.1, ring_d=0.15,                       # толщина (вынос) камней кладки и кольца арки
    cauldron_z=0.2, bar_z=0.57,
    seed=4,
    ink=0.05, ink_fine=0.012,
)
STONES = [(0.76, 0.66, 0.50), (0.70, 0.61, 0.47), (0.66, 0.60, 0.50), (0.80, 0.71, 0.55)]
STONE_MOSS = (0.60, 0.62, 0.40)
STONE_OCHRE = (0.80, 0.65, 0.40)
FLOOR = (0.64, 0.54, 0.43)
MORTAR = (0.33, 0.28, 0.24)
GLOW = (0.56, 0.29, 0.15)
SOOT = (0.36, 0.20, 0.12)
WOOD = (0.82, 0.54, 0.26)
IRON = (0.18, 0.17, 0.18)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/furn_fireplace"


# ---------------------------------------------------------------- свои помощники (furn_lib не трогаем)
def rbox(bm, size, mi=0, matrix=None, p=3.0, n=2, jitter=0.0, rnd=None):
    """Скруглённый брусок/галька (куб-сфера с p-нормой) в локальных осях, matrix ставит на место. 48 треугольников."""
    vmap = {}

    def V(i, j, k):
        key = (i, j, k)
        if key not in vmap:
            c = [2 * i / n - 1, 2 * j / n - 1, 2 * k / n - 1]
            nn = sum(abs(x) ** p for x in c) ** (1 / p)
            c = [x / nn for x in c]
            if jitter and rnd:
                c = [x * (1 + rnd.uniform(-jitter, jitter)) for x in c]
            co = Vector((c[0] * size[0] / 2, c[1] * size[1] / 2, c[2] * size[2] / 2))
            vmap[key] = bm.verts.new(matrix @ co if matrix is not None else co)
        return vmap[key]
    faces = []
    for ax in range(3):
        o = [i for i in range(3) if i != ax]
        for side in (0, n):
            for u in range(n):
                for w in range(n):
                    def idx(a, b):
                        k = [0, 0, 0]
                        k[ax], k[o[0]], k[o[1]] = side, a, b
                        return V(*k)
                    faces.append(bm.faces.new((idx(u, w), idx(u + 1, w), idx(u + 1, w + 1), idx(u, w + 1))))
    for f in faces:
        f.material_index = mi
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def lathe(bm, prof, center=(0, 0, 0), seg=14, mi=0, matrix=None, mi_list=None, smooth=True):
    """Тело вращения вокруг локальной Z: prof — [(r, z), ...] снизу вверх (r=0 — точка на оси). Замкнутое."""
    rings = []
    for r, z in prof:
        pts = [Vector((0, 0, z))] if r < 1e-5 else [Vector((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)]
        rings.append([bm.verts.new((matrix @ p if matrix is not None else p) + Vector(center)) for p in pts])
    faces = []
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            fs = [bm.faces.new((a[0], b[(k + 1) % seg], b[k])) for k in range(seg)]
        elif len(b) == 1:
            fs = [bm.faces.new((a[k], a[(k + 1) % seg], b[0])) for k in range(seg)]
        else:
            fs = [bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k])) for k in range(seg)]
        for f in fs:
            f.material_index = mi_list[i] if mi_list else mi
        faces += fs
    for ring, m in ((rings[0], mi_list[0] if mi_list else mi), (rings[-1], mi_list[-1] if mi_list else mi)):
        if len(ring) > 1:
            f = bm.faces.new(ring)
            f.material_index = m
            faces.append(f)
    for f in faces:
        f.smooth = smooth
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def flat_poly(bm, pts, matrix, thick, mi=0):
    lo = [bm.verts.new(matrix @ Vector((x, y, 0.0))) for x, y in pts]
    hi = [bm.verts.new(matrix @ Vector((x, y, thick))) for x, y in pts]
    faces = [bm.faces.new(hi), bm.faces.new(list(reversed(lo)))]
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        faces.append(bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def box6(bm, x0, x1, y0, y1, z0, z1, mi=0, faces_mi=None):
    """Коробка с материалом на каждую грань: faces_mi = {'+x': m, '-y': m, ...}."""
    v = {(i, j, k): bm.verts.new((x, y, z)) for i, x in enumerate((x0, x1)) for j, y in enumerate((y0, y1)) for k, z in enumerate((z0, z1))}
    quads = {'-x': [(0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)], '+x': [(1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0)],
             '-y': [(0, 0, 0), (0, 0, 1), (1, 0, 1), (1, 0, 0)], '+y': [(0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)],
             '-z': [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], '+z': [(0, 0, 1), (0, 1, 1), (1, 1, 1), (1, 0, 1)]}
    fs = []
    for k, q in quads.items():
        f = bm.faces.new([v[c] for c in q])
        f.material_index = (faces_mi or {}).get(k, mi)
        fs.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=fs)


def frustum(bm, bot, top, z0, z1, mi=0):
    """Усечённая «пирамида»: bot/top = (x0, x1, y0, y1) нижнего и верхнего прямоугольника."""
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']:
        rect, z = (bot, z0) if v.co.z < 0 else (top, z1)
        v.co = Vector((rect[0] if v.co.x < 0 else rect[1], rect[2] if v.co.y < 0 else rect[3], z))
    for f in {f for v in r['verts'] for f in v.link_faces}:
        f.material_index = mi


def arch_core(bm, half_w, ri, zs, ztop, y0, y1, seg, mi, mi_vault):
    """Сердцевина над топкой: прямоугольник шириной 2·half_w от пят арки до ztop минус полукруг радиуса ri.
    Собрана из выпуклых четырёхугольников (вертикальные полосы), низ над аркой — свод топки (mi_vault)."""
    pts = [(-half_w, zs)] + [(ri * math.cos(math.pi - math.pi * i / seg), zs + ri * math.sin(math.pi - math.pi * i / seg)) for i in range(seg + 1)] + [(half_w, zs)]
    fb = [bm.verts.new((x, y0, z)) for x, z in pts]
    ft = [bm.verts.new((x, y0, ztop)) for x, z in pts]
    bb = [bm.verts.new((x, y1, z)) for x, z in pts]
    bt = [bm.verts.new((x, y1, ztop)) for x, z in pts]
    fs = []
    for i in range(len(pts) - 1):
        j = i + 1
        fs.append(bm.faces.new((fb[i], fb[j], ft[j], ft[i])))
        fs.append(bm.faces.new((bb[j], bb[i], bt[i], bt[j])))
        under = bm.faces.new((fb[i], bb[i], bb[j], fb[j]))
        under.material_index = mi_vault if 0 < i < len(pts) - 2 else mi
        fs.append(under)
        fs.append(bm.faces.new((ft[i], ft[j], bt[j], bt[i])))
    fs.append(bm.faces.new((fb[0], ft[0], bt[0], bb[0])))
    fs.append(bm.faces.new((fb[-1], bb[-1], bt[-1], ft[-1])))
    for f in fs:
        if f.material_index != mi_vault:
            f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=fs)


def fill_row(rnd, a, b, h, wmin=0.9, wmax=1.9):
    """Разбить отрезок [a, b] на камни шириной ~h·(wmin..wmax); последний подгоняется."""
    out, u = [], a
    while b - u > 0.02:
        w = rnd.uniform(wmin, wmax) * h
        if b - u - w < 0.55 * h:
            w = b - u
        out.append((u, u + w))
        u += w
    return out


def stones_on_quad(bm, rnd, p00, p10, p01, p11, row_h, depth, mats, v_from=0.0, v_to=None, allowed=None, gap=0.012, out=0.0,
                   wmin=1.0, wmax=1.75):
    """Кладка на четырёхугольной грани (p00 — низ-лево, если смотреть снаружи). Ряды снизу вверх,
    allowed(z_lo, z_hi, row_len) → список (u0, u1) — где в ряду можно класть (вырез под арку)."""
    p00, p10, p01, p11 = map(Vector, (p00, p10, p01, p11))
    mid0, mid1 = (p00 + p10) / 2, (p01 + p11) / 2
    Hs = (mid1 - mid0).length
    v_to = Hs if v_to is None else v_to
    v = v_from
    while Hs - v > 0.03 and v < v_to - 0.03:
        h = row_h * rnd.uniform(0.85, 1.15)
        if v_to - v - h < 0.5 * row_h:
            h = v_to - v
        f = (v + h / 2) / Hs
        A, B = p00.lerp(p01, f), p10.lerp(p11, f)
        X = (B - A).normalized()
        up = (mid1 - mid0).normalized()
        N = X.cross(up).normalized()
        up = N.cross(X).normalized()
        Lr = (B - A).length
        zlo, zhi = (p00.lerp(p01, v / Hs)).z, (p00.lerp(p01, (v + h) / Hs)).z
        spans = allowed(zlo, zhi, Lr) if allowed else [(0.0, Lr)]
        for a, b in spans:
            for u0, u1 in fill_row(rnd, a, b, h, wmin, wmax):
                hh = h * rnd.uniform(0.82, 1.0)
                c = A + X * ((u0 + u1) / 2) + N * out + up * rnd.uniform(-0.25, 0.25) * (h - hh)
                rot = Matrix.Rotation(rnd.uniform(-0.06, 0.06), 3, N)
                m = (Matrix((X, N, up)).transposed())
                m = (rot @ m).to_4x4()
                m.translation = c
                mi = rnd.choices(range(len(mats)), mats)[0]
                rbox(bm, ((u1 - u0) - gap, depth * rnd.uniform(0.85, 1.15), hh - gap), mi=mi, matrix=m,
                     p=rnd.uniform(2.3, 3.0), jitter=0.09, rnd=rnd)
        v += h


def candle(bm, rnd, x, y, z0, h, r):
    """Свеча с потёками (воск — слот 0, фитиль — 1)."""
    L.add_cyl(bm, r, r * 0.96, h, (x, y, z0 + h / 2), seg=10, mi=0)
    top = z0 + h
    for k in range(4):
        a = rnd.uniform(0, 2 * math.pi)
        ln = rnd.uniform(0.02, 0.05)
        cx, cy = x + math.cos(a) * r, y + math.sin(a) * r
        L.add_cyl(bm, 0.007, 0.007, ln, (cx, cy, top - ln / 2), seg=5, mi=0)
        L.add_blob(bm, (0.017, 0.017, 0.02), (cx, cy, top - ln), 0)
    L.add_blob(bm, (r * 3.0, r * 3.0, 0.016), (x, y, z0 + 0.004), 0)
    L.add_cyl(bm, 0.004, 0.003, 0.022, (x, y, top + 0.009), seg=5, mi=1)


# ---------------------------------------------------------------- очаг
def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("FireplaceStump")
    col = sc.collection
    m_stones = [L.material(f"FP_Stone{i}", c, tex="T_wall_stone.jpg", tex_mix=0.35) for i, c in enumerate(STONES)]
    m_stones += [L.material("FP_StoneMoss", STONE_MOSS, tex="T_wall_stone.jpg", tex_mix=0.35),
                 L.material("FP_StoneOchre", STONE_OCHRE, tex="T_wall_stone.jpg", tex_mix=0.35)]
    W_BASE = [1, 1, 1, 0.7, 0.18, 0.12]          # доли: обычные камни, мшистые, охристые
    W_HOOD = [1, 1, 1, 0.7, 0.45, 0.25]
    m_mortar = L.material("FP_Mortar", MORTAR)
    m_glow = L.material("FP_Glow", GLOW, tex="T_wall_stone.jpg", tex_mix=0.5)
    m_soot = L.material("FP_Soot", SOOT)
    m_wood = L.material("FP_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_iron = L.material("FP_Iron", IRON, rough=0.55)

    hw = P['base_w'] / 2
    yf, yb = P['base_y']
    Hb = P['base_h']
    ri, zs, rt = P['open_r'], P['spring'], P['ring_t']
    ro = ri + rt
    zf = P['floor_z']
    ycb = P['chamber_back']
    MO, GL, SO = 0, 1, 2

    # --- сердцевина («раствор»): опоры, перемычка над аркой, задняя стенка топки, под, колпак, труба ---
    bm = bmesh.new()
    for s in (-1, 1):
        x0, x1 = sorted((s * hw, s * ri))
        inner = '+x' if s < 0 else '-x'
        box6(bm, x0, x1, yf, yb, 0, zs, MO, {inner: GL})
    arch_core(bm, hw, ri, zs, Hb, yf, yb, 14, MO, SO)
    box6(bm, -ri, ri, ycb, yb, 0, zs + ri, MO, {'-y': GL})
    hx_, hd_, ht_ = P['hearth']
    pts = [(hx_ * math.cos(math.pi * i / 14), yf - hd_ * math.sin(math.pi * i / 14)) for i in range(15)] + [(-hx_, ycb), (hx_, ycb)]
    flat_poly(bm, pts, Matrix.Identity(4), ht_, 3)
    hb, hy0 = P['hood_bot']
    tx, ty, tz = P['hood_top']
    mats_core = [m_mortar, m_glow, m_soot, L.material("FP_Floor", FLOOR, tex="T_wall_stone.jpg", tex_mix=0.3)]
    base_core = L.new_object(col, "Core_Base", bm, mats_core)
    L.box_uv(base_core, grain=2, offset=(0.3, 0.6))
    # колпак и труба — отдельное выпуклое тело: только у него толстый контур (у низа с топкой «оболочка»
    # контура залезла бы внутрь проёма тёмными плитами)
    bm = bmesh.new()
    frustum(bm, (-hb, hb, hy0, yb), (-tx, tx, ty, yb), Hb, tz, MO)
    cx, cy, cz = P['chim_top']
    frustum(bm, (-tx, tx, ty, yb), (-cx, cx, cy, yb), tz, cz, MO)
    L.new_object(col, "Core_Upper", bm, mats_core)

    # --- камни ---
    bm = bmesh.new()
    sd = P['stone_d']

    def allowed_front(zlo, zhi, Lr):
        if zhi <= zf + 0.001:
            return [(0, Lr)]
        if zlo < zs:
            f = ro
        else:
            dz = zlo - zs
            f = math.sqrt(max(0.0, ro * ro - dz * dz)) if dz < ro else 0.0
        if f <= 0:
            return [(0, Lr)]
        return [(0, hw - f - 0.012), (hw + f + 0.012, Lr)]
    # фасад низа
    stones_on_quad(bm, rnd, (-hw, yf, zf), (hw, yf, zf), (-hw, yf, Hb), (hw, yf, Hb), P['row_base'], sd, W_BASE, allowed=allowed_front)
    # бока низа (до стены)
    stones_on_quad(bm, rnd, (-hw, yb, 0), (-hw, yf, 0), (-hw, yb, Hb), (-hw, yf, Hb), P['row_side'], sd, W_BASE, wmin=1.1, wmax=1.8)
    stones_on_quad(bm, rnd, (hw, yf, 0), (hw, yb, 0), (hw, yf, Hb), (hw, yb, Hb), P['row_side'], sd, W_BASE, wmin=1.1, wmax=1.8)
    # кольцо арки: столбы-косяки от пода до пят и клинья по дуге
    rd = P['ring_d']
    rm = ri + rt / 2
    ring_mats = [1, 1, 1, 0.8, 0.2, 0.15]
    for s in (-1, 1):
        z = zf
        hs = [0.15, 0.15, zs - zf - 0.3]
        for h in hs:
            m = Matrix.Translation((s * rm, yf - 0.015, z + h / 2))
            rbox(bm, (rt - 0.014, rd, h - 0.014), mi=rnd.choices(range(6), ring_mats)[0], matrix=m @ Matrix.Rotation(rnd.uniform(-0.05, 0.05), 4, 'Y'),
                 p=rnd.uniform(2.6, 3.2), jitter=0.05, rnd=rnd)
            z += h
    nv = 9
    for i in range(nv):
        th = math.pi * (i + 0.5) / nv
        c = Vector((rm * math.cos(th), yf - 0.015, zs + rm * math.sin(th)))
        radial = Vector((math.cos(th), 0, math.sin(th)))
        tang = Vector((-math.sin(th), 0, math.cos(th)))
        m = Matrix((tang, Vector((0, -1, 0)), radial)).transposed().to_4x4()
        m.translation = c
        rbox(bm, (math.pi * rm / nv - 0.014, rd, rt - 0.012), mi=rnd.choices(range(6), ring_mats)[0], matrix=m, p=rnd.uniform(2.6, 3.2), jitter=0.05, rnd=rnd)
    # колпак над полкой: фасад и бока
    def at(z, bot, top):
        return bot + (top - bot) * (z - Hb) / (tz - Hb)
    z_m = Hb + P['mantel'][2]
    fy = at(z_m, hy0, ty)
    fx = at(z_m, hb, tx)
    stones_on_quad(bm, rnd, (-fx, fy, z_m), (fx, fy, z_m), (-tx, ty, tz), (tx, ty, tz), P['row_hood'], sd * 1.15, W_HOOD, wmin=1.0, wmax=1.5)
    stones_on_quad(bm, rnd, (-hb, yb, Hb), (-hb, hy0, Hb), (-tx, yb, tz), (-tx, ty, tz), P['row_hood'], sd * 1.15, W_HOOD, wmin=1.0, wmax=1.5)
    stones_on_quad(bm, rnd, (hb, hy0, Hb), (hb, yb, Hb), (tx, ty, tz), (tx, yb, tz), P['row_hood'], sd * 1.15, W_HOOD, wmin=1.0, wmax=1.5)
    # труба
    stones_on_quad(bm, rnd, (-tx, ty, tz), (tx, ty, tz), (-cx, cy, cz), (cx, cy, cz), P['row_chim'], sd, W_HOOD, wmin=1.1, wmax=1.9)
    stones_on_quad(bm, rnd, (-tx, yb, tz), (-tx, ty, tz), (-cx, yb, cz), (-cx, cy, cz), P['row_chim'], sd, W_HOOD, wmin=1.1, wmax=1.9)
    stones_on_quad(bm, rnd, (tx, ty, tz), (tx, yb, tz), (cx, cy, cz), (cx, yb, cz), P['row_chim'], sd, W_HOOD, wmin=1.1, wmax=1.9)
    # шапка трубы: крупные плиты по кругу, в середине — тёмный дымоход
    ch, co = P['cap_h'], P['cap_over']
    zc_ = cz + ch / 2 - 0.01
    x0, x1, y0, y1 = -cx - co, cx + co, cy - co, yb
    caps = [((x0 + 0.0, x0 + 0.36), (y0, y0 + 0.2)), ((x0 + 0.36, x1), (y0, y0 + 0.2)),
            ((x0, x0 + 0.17), (y0 + 0.2, y1)), ((x1 - 0.17, x1), (y0 + 0.2, y1)), ((x0 + 0.17, x1 - 0.17), (y1 - 0.15, y1))]
    for (a, b), (c, d) in caps:
        m = Matrix.Translation(((a + b) / 2, (c + d) / 2, zc_ + rnd.uniform(-0.008, 0.012))) @ Matrix.Rotation(rnd.uniform(-0.04, 0.04), 4, 'Z')
        rbox(bm, (b - a - 0.012, d - c - 0.012, ch * rnd.uniform(0.92, 1.08)), mi=rnd.choices(range(6), [1, 1, 1, 1, 0.5, 0.2])[0], matrix=m,
             p=4.0, jitter=0.03, rnd=rnd)
    # плиты пода перед топкой
    for row, (r_in, r_out, n) in enumerate(((0.0, 0.42, 4), (0.42, 1.0, 6))):
        for k in range(n):
            a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
            am = (a0 + a1) / 2
            rr = (r_in + r_out) / 2
            cxp, cyp = hx_ * rr * math.cos(am), yf - hd_ * rr * math.sin(am)
            if row == 0:
                cxp, cyp = (k - (n - 1) / 2) * 0.27, yf - 0.08
            w = (hx_ * (r_out - r_in)) if row else 0.25
            ln = (hx_ * rr * (a1 - a0)) if row else 0.15
            m = Matrix.Translation((cxp, cyp, ht_ + 0.006)) @ Matrix.Rotation(am - math.pi / 2 if row else 0, 4, 'Z')
            rbox(bm, (ln - 0.016, (hd_ * 0.58 if row else 0.15) - 0.012, 0.05), mi=rnd.choices(range(6), [0.3, 0.6, 0.3, 1.5, 0.1, 0.1])[0], matrix=m,
                 p=4.0, jitter=0.05, rnd=rnd)
    stones = L.new_object(col, "Stones", bm, m_stones)
    L.box_uv(stones, grain=2, scale=0.8, offset=(rnd.random(), rnd.random()))

    # --- полка-мантель ---
    mw, md, mt = P['mantel']

    def warp_m(co, size):
        co.z += 0.008 * math.sin(co.x * 4.0 + 0.3) * (1 if co.z > 0 else 0.5) - 0.01 * (1 - (2 * co.x / size[0]) ** 2) * 0
        if co.y < 0:
            co.y -= 0.012 * math.sin(co.x * 6.0) + 0.006 * math.sin(co.x * 17.0)
        return co
    mantel = L.board(col, "Mantel", (mw, md, mt), (0, P['mantel_y'], Hb + mt / 2), m_wood, cuts=(12, 0, 0), warp=warp_m,
                     rot=(0, math.radians(-0.7), 0))
    L.box_uv(mantel, grain=0, offset=(rnd.random(), rnd.random()))
    L.bevel(mantel, 0.012, 2)

    # --- огонь: зола, поленья, угли ---
    mats_f = [L.material("FP_Ash", (0.42, 0.39, 0.37)), L.material("FP_Log", (0.36, 0.22, 0.14), tex="T_wood_beam.jpg", tex_mix=0.5),
              L.material("FP_Char", (0.12, 0.09, 0.08)), L.material("FP_Ember", (0.98, 0.52, 0.14)), L.material("FP_EmberRed", (0.85, 0.24, 0.08))]
    bm = bmesh.new()
    fy_ = (yf + ycb) / 2 - 0.05
    L.add_blob(bm, (0.56, 0.36, 0.035), (0, fy_, ht_ + 0.004), 0, subdiv=2)
    for k, (a, dx, dz) in enumerate(((0.35, -0.05, 0.03), (-0.45, 0.06, 0.035), (1.45, 0.0, 0.075))):
        mlog = L.rot_matrix(ry=math.pi / 2, rz=a, loc=(dx, fy_, ht_ + dz + 0.02))
        L.add_cyl(bm, 0.038, 0.034, 0.36, (0, 0, 0), seg=8, mi=1, matrix=mlog)
        for e in (-1, 1):
            L.add_cyl(bm, 0.03, 0.03, 0.006, (0, 0, e * 0.182), seg=8, mi=2, matrix=mlog)
    for k in range(14):
        a = rnd.uniform(0, 2 * math.pi)
        rr = rnd.uniform(0.0, 0.17)
        L.add_blob(bm, (rnd.uniform(0.04, 0.07), rnd.uniform(0.04, 0.06), rnd.uniform(0.025, 0.045)),
                   (math.cos(a) * rr * 1.4, fy_ + math.sin(a) * rr * 0.8, ht_ + 0.025 + rnd.uniform(0, 0.03)), rnd.choice((3, 3, 4, 2)))
    fire = L.new_object(col, "Fire", bm, mats_f)
    flame = (0.0, fy_, ht_ + 0.12)

    # --- котёл на крюке, перекладина с кронштейном ---
    bm = bmesh.new()
    cz0 = P['cauldron_z']
    POT = [(0, 0.0), (0.07, 0.004), (0.14, 0.05), (0.17, 0.12), (0.16, 0.2), (0.135, 0.23), (0.15, 0.245), (0.15, 0.262), (0.128, 0.262),
           (0.122, 0.245), (0, 0.245)]
    lathe(bm, POT, (0, fy_ + 0.03, cz0), seg=14, mi=0, mi_list=[0] * 9 + [1, 1])
    for e in (-1, 1):                                           # ушки
        L.add_torus(bm, 0.022, 0.008, (e * 0.15, fy_ + 0.03, cz0 + 0.235), seg=8, ring=4, mi=0, matrix=L.rot_matrix(rx=math.pi / 2))
    bz = P['bar_z']
    L.add_torus(bm, 0.15, 0.008, (0, fy_ + 0.03, cz0 + 0.235), seg=14, ring=4, mi=0, matrix=L.rot_matrix(rx=math.pi / 2), arc=math.pi)  # дужка
    hook_top = bz
    L.add_cyl(bm, 0.007, 0.007, hook_top - (cz0 + 0.385) + 0.01, (0, fy_ + 0.03, (hook_top + cz0 + 0.385) / 2), seg=5, mi=0)
    L.add_torus(bm, 0.018, 0.007, (0, fy_ + 0.03, cz0 + 0.395), seg=8, ring=4, mi=0, matrix=L.rot_matrix(rx=math.pi / 2))
    L.add_torus(bm, 0.022, 0.007, (0, fy_ + 0.03, bz), seg=8, ring=4, mi=0, matrix=L.rot_matrix(rx=math.pi / 2))
    L.add_cyl(bm, 0.02, 0.02, 2 * ri + 0.04, (0, 0, 0), seg=8, mi=0, matrix=L.rot_matrix(ry=math.pi / 2, loc=(0, fy_ + 0.03, bz)))
    L.add_cyl(bm, 0.013, 0.013, 0.17, (-ri + 0.05, fy_ + 0.03, bz - 0.085), seg=6, mi=0)            # кронштейн слева
    L.add_cyl(bm, 0.012, 0.012, 0.1, (0, 0, 0), seg=6, mi=0, matrix=L.rot_matrix(ry=math.pi / 2, loc=(-ri + 0.005, fy_ + 0.03, bz - 0.16)))
    L.add_torus(bm, 0.03, 0.009, (-ri + 0.08, fy_ + 0.03, bz - 0.14), seg=8, ring=4, mi=0, matrix=L.rot_matrix(rx=math.pi / 2), arc=math.pi)
    L.new_object(col, "Cauldron", bm, [m_iron, L.material("FP_Stew", (0.30, 0.20, 0.12))])

    # --- на полке: свечи слева, горшки и склянки справа ---
    zt = Hb + mt
    ym = P['mantel_y'] - 0.03
    bm = bmesh.new()
    for x, h, r in ((-0.66, 0.15, 0.03), (-0.58, 0.12, 0.032), (-0.47, 0.065, 0.034)):
        candle(bm, rnd, x, ym + rnd.uniform(-0.03, 0.03), zt, h, r)
    L.new_object(col, "Candles", bm, [L.material("FP_Wax", (0.93, 0.87, 0.72), rough=0.6), L.material("FP_Wick", (0.12, 0.1, 0.08))])
    bm = bmesh.new()
    mats_j = [L.material("FP_Clay", (0.66, 0.38, 0.24), rough=0.6), L.material("FP_Glaze", (0.55, 0.62, 0.62), rough=0.4),
              L.material("FP_Beige", (0.70, 0.62, 0.48), rough=0.6), L.material("FP_Glass", (0.50, 0.62, 0.68), rough=0.3),
              L.material("FP_Berry", (0.75, 0.22, 0.16))]
    POTS = [(0, 0), (0.045, 0), (0.06, 0.03), (0.06, 0.085), (0.048, 0.1), (0.052, 0.11), (0, 0.11)]
    JAR = [(0, 0), (0.04, 0), (0.06, 0.05), (0.058, 0.13), (0.042, 0.16), (0.046, 0.175), (0, 0.175)]
    VIAL = [(0, 0), (0.025, 0), (0.03, 0.03), (0.022, 0.055), (0.01, 0.065), (0.01, 0.085), (0, 0.085)]
    lathe(bm, POTS, (0.3, ym, zt), seg=12, mi=0, mi_list=[0, 0, 0, 2, 2, 0])
    lathe(bm, VIAL, (0.17, ym - 0.04, zt), seg=10, mi=3)
    lathe(bm, VIAL, (0.43, ym - 0.02, zt), seg=10, mi=1, matrix=Matrix.Diagonal((1.25, 1.25, 1.2, 1)))
    lathe(bm, JAR, (0.56, ym + 0.02, zt), seg=12, mi=2, mi_list=[2, 2, 2, 0, 0, 2])
    for k in range(3):                                         # ягоды/перчик у склянки
        L.add_blob(bm, (0.028, 0.02, 0.02), (0.08 + k * 0.025, ym - 0.06 + k * 0.01, zt + 0.01), 4)
    L.new_object(col, "Jars", bm, mats_j)
    return sc, flame


sc, flame = build()
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Core_Upper", "Mantel")      # толстый контур — колпак с трубой и полка; низ с топкой, камни и мелочь — тонкий
result = L.finish(sc, "Fireplace_Stump", P, FRAME, CONCEPT_DIR, target=(0.0, 0, 1.08), dist=4.3, views=(-28, 28), height=0.3,
                  version="v1", export=EXPORT, meta={"collider": "box", "sockets": {"Flame": flame}})
L.set_ink([o for o in sc.collection.all_objects if o.type == 'MESH'], False)
dg = bpy.context.evaluated_depsgraph_get()
tris = sum(sum(len(p.vertices) - 2 for p in o.evaluated_get(dg).to_mesh().polygons) for o in sc.collection.all_objects if o.type == 'MESH')
print("RESULT", result, "TRIS", tris, "FLAME", flame)
