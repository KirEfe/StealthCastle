"""Общие детали дворовой утвари (поленница, колода с топором, бочка, ящик с мешками) — дополняют furn_lib, его не меняют.

log_piece  — полено вдоль Y: круглое или колотое (половинка, треть, четвертушка); кора по дуге, светлые грани раскола,
             торцы веером с кольцами T_end_grain (центр колец — сердцевина, по краю — кора текстуры);
fit_piece  — вписать полено любого вида в круг-ячейку плотной (шестиугольной) укладки поленницы;
core_section — звёздный многоугольник по силуэту кучи, чуть внутрь (спрятанное ядро с толстым контуром);
extrude_xz / extrude_xy — призма по многоугольнику (ядро, доски днища);
axe        — топор: клин-лезвие с проушиной, топорище кривой трубкой;
sack       — завязанный мешок: тело вращения с шумом, горловина и вихор;
disk_planks — круглая крышка/днище из досок;
stave_body — корпус бочки одним замкнутым телом: плоские клёпки, тёмные бороздки, неровный утор.
Все функции пишут в общий bmesh и возвращают вершины (или многоугольник).
"""
import math
import random

import bmesh
from mathutils import Matrix, Vector, noise

import furn_shapes as S
import nat_parts_wood as W

SPAN = {'R': 360.0, 'H': 180.0, 'T': 120.0, 'Q': 90.0}


def piece_poly(kind, r, mid=90.0, n=14, amp=0.05, seed=0):
    """Сечение полена (x, z) около сердцевины (0, 0): точки и тип ребра i→i+1 ('b' — кора, 's' — раскол).
    kind: R — круглое, H — половинка, T — треть, Q — четвертушка; mid — куда смотрит середина дуги коры (град)."""
    span = SPAN[kind]
    pts, ek = [], []
    if span >= 360:
        for j in range(n):
            a = 2 * math.pi * j / n
            rr = r * (1 + amp * 2 * W.wave(a, seed, 1.3))
            pts.append((math.cos(a) * rr, math.sin(a) * rr))
            ek.append('b')
        return pts, ek
    m = max(2, int(round(n * span / 360)))
    for j in range(m + 1):
        a = math.radians(mid - span / 2 + span * j / m)
        rr = r * (1 + amp * 2 * W.wave(a, seed, 1.3))
        pts.append((math.cos(a) * rr, math.sin(a) * rr))
        ek.append('b' if j < m else 's')
    if span < 179:
        pts.append((0.0, 0.0))
        ek.append('s')
    return pts, ek


def dense(poly, step=0.006):
    """Точки по контуру многоугольника с шагом step (для укладки и ядра)."""
    out = []
    n = len(poly)
    for i in range(n):
        a, b = Vector(poly[i]), Vector(poly[(i + 1) % n])
        k = max(1, int((b - a).length / step))
        out += [a.lerp(b, t / k) for t in range(k)]
    return out


def log_piece(bm, kind, r, pith, y0, y1, mid=90.0, mi=(0, 1, 2), n=14, amp=0.05, seed=0, tilt=(0.0, 0.0),
              matrix=None, bulge=0.012, uv_s=1.6, uv_r=0.44):
    """Полено вдоль Y от y0 до y1; pith — (x, z) сердцевины. mi — (кора, раскол, торец). tilt — косина торцов
    (сдвиг по Y на метр по x и по z); uv_r — радиус полена в развёртке торца (0,5 — кора текстуры по краю). Торцы чуть выпуклые (bulge), веером: плоский n-угольник даёт шипы контура.
    Порядок вершин задаёт нормали наружу (сечение против часовой в осях x, z) — recalc не нужен.
    Возвращает сечение в мировых (x, z) — до matrix."""
    uvl = S.uv_layer(bm)
    loc, ek = piece_poly(kind, r, mid, n, amp, seed)
    px, pz = pith
    poly = [(x + px, z + pz) for x, z in loc]
    rnd = random.Random(seed)
    ta = (tilt[0] * rnd.uniform(-1, 1), tilt[1] * rnd.uniform(-1, 1))
    tb = (tilt[0] * rnd.uniform(-1, 1), tilt[1] * rnd.uniform(-1, 1))

    def P(x, z, end):
        t = ta if end == 0 else tb
        y = (y0 if end == 0 else y1) + t[0] * (x - px) + t[1] * (z - pz)
        p = Vector((x, y, z))
        return matrix @ p if matrix is not None else p
    N = len(poly)
    # бока: у каждой грани свои вершины — кора гладкая, раскол с острым ребром
    acc = 0.0
    for i in range(N):
        (xa, za), (xb, zb) = poly[i], poly[(i + 1) % N]
        seg_l = math.hypot(xb - xa, zb - za)
        vs = [bm.verts.new(P(xa, za, 0)), bm.verts.new(P(xa, za, 1)), bm.verts.new(P(xb, zb, 1)), bm.verts.new(P(xb, zb, 0))]
        f = bm.faces.new(vs)
        bark = ek[i] == 'b'
        f.material_index = mi[0] if bark else mi[1]
        f.smooth = bark
        u0 = acc if bark else 0.0
        for lp, uv in zip(f.loops, ((u0, y0), (u0, y1), (u0 + seg_l, y1), (u0 + seg_l, y0))):
            lp[uvl].uv = ((uv[0] + seed * 0.31) * uv_s, uv[1] * uv_s)
        acc += seg_l if bark else 0.0
    # торцы: веер из середины, кольца вокруг сердцевины
    cx = sum(x for x, _ in poly) / N
    cz = sum(z for _, z in poly) / N
    rad = max(r, 1e-3)
    for end, sgn in ((0, -1), (1, 1)):
        ring = [bm.verts.new(P(x, z, end)) for x, z in poly]
        c = P(cx, cz, end) + (matrix.to_3x3() if matrix is not None else Matrix.Identity(3)) @ Vector((0, sgn * bulge, 0))
        cv = bm.verts.new(c)
        pc = Vector((px, 0, pz))
        for j in range(N):
            vs = (cv, ring[j], ring[(j + 1) % N]) if end == 0 else (cv, ring[(j + 1) % N], ring[j])
            f = bm.faces.new(vs)
            f.material_index = mi[2]
            for lp, (x, z) in zip(f.loops, ((cx, cz), poly[j], poly[(j + 1) % N]) if end == 0 else
                                  ((cx, cz), poly[(j + 1) % N], poly[j])):
                lp[uvl].uv = (0.5 + (x - pc.x) / rad * uv_r, 0.5 + (z - pc.z) / rad * uv_r)
    return poly


def fit_piece(kind, mid, center, cell_r, fill=1.0):
    """Подобрать радиус и сердцевину полена так, чтобы оно вписалось в круг-ячейку (center, cell_r) укладки:
    центр масс сечения — в центре ячейки, дальняя точка — на окружности. Возвращает (r, (x, z) сердцевины)."""
    pts = dense(piece_poly(kind, 1.0, mid, 36, 0.0)[0], 0.01)
    c = sum(pts, Vector((0, 0))) / len(pts)
    rho = max((p - c).length for p in pts)
    r = cell_r * fill / rho
    return r, (center[0] - c.x * r, center[1] - c.y * r)


def core_section(polys, inset=0.03, n=72, center=None, zmin=0.0, smooth=2):
    """Звёздный многоугольник (x, z) по силуэту набора сечений, сдвинутый внутрь на inset (ядро с толстым контуром)."""
    pts = [p for poly in polys for p in dense(poly, 0.01)]
    c = Vector(center) if center else sum(pts, Vector((0, 0))) / len(pts)
    rad = [0.0] * n
    for p in pts:
        d = p - c
        a = math.atan2(d.y, d.x) % (2 * math.pi)
        i = int(a / (2 * math.pi) * n) % n
        rad[i] = max(rad[i], d.length)
    for i in range(n):              # пустые сектора — от соседей
        if rad[i] == 0.0:
            rad[i] = max(rad[i - 1], rad[(i + 1) % n])
    for _ in range(smooth):
        rad = [(rad[i - 1] + 2 * rad[i] + rad[(i + 1) % n]) / 4 for i in range(n)]
    out = []
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        rr = max(rad[i] - inset, 0.02)
        out.append((c.x + math.cos(a) * rr, max(zmin, c.y + math.sin(a) * rr)))
    return out


def extrude_xz(bm, poly, y0, y1, mi=0):
    """Призма вдоль Y по многоугольнику (x, z); торцы веером."""
    a = [bm.verts.new((x, y0, z)) for x, z in poly]
    b = [bm.verts.new((x, y1, z)) for x, z in poly]
    n = len(poly)
    faces = [bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])) for i in range(n)]
    cx = sum(x for x, _ in poly) / n
    cz = sum(z for _, z in poly) / n
    for ring, y in ((a, y0), (b, y1)):
        c = bm.verts.new((cx, y, cz))
        faces += [bm.faces.new((ring[i], ring[(i + 1) % n], c)) for i in range(n)]
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return a + b


def extrude_xy(bm, poly, z0, z1, mi=0, matrix=None):
    """Призма вдоль Z по многоугольнику (x, y) — доска крышки/днища; верх и низ веером."""
    def P(x, y, z):
        p = Vector((x, y, z))
        return matrix @ p if matrix is not None else p
    a = [bm.verts.new(P(x, y, z0)) for x, y in poly]
    b = [bm.verts.new(P(x, y, z1)) for x, y in poly]
    n = len(poly)
    faces = [bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])) for i in range(n)]
    cx = sum(x for x, _ in poly) / n
    cy = sum(y for _, y in poly) / n
    for ring, z in ((a, z0), (b, z1)):
        c = bm.verts.new(P(cx, cy, z))
        faces += [bm.faces.new((ring[i], ring[(i + 1) % n], c)) for i in range(n)]
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return a + b


def clip_strip(poly, x0, x1):
    """Отсечь многоугольник (x, y) полосой x0 ≤ x ≤ x1 (Сазерленд — Ходжмен)."""
    def clip(pts, keep, inter):
        out = []
        n = len(pts)
        for i in range(n):
            p, q = pts[i], pts[(i + 1) % n]
            if keep(p):
                out.append(p)
                if not keep(q):
                    out.append(inter(p, q))
            elif keep(q):
                out.append(inter(p, q))
        return out

    def at(xc):
        def f(p, q):
            t = (xc - p[0]) / (q[0] - p[0])
            return (xc, p[1] + (q[1] - p[1]) * t)
        return f
    pts = clip(poly, lambda p: p[0] >= x0, at(x0))
    return clip(pts, lambda p: p[0] <= x1, at(x1)) if pts else []


def disk_planks(bm, r, n, z0, z1, gap=0.006, seg=36, mi=0, jitter=0.0, seed=0, center=(0.0, 0.0)):
    """Круглая крышка из n досок вдоль Y (щели gap); jitter — разная высота досок."""
    rnd = random.Random(seed)
    circ = [(math.cos(2 * math.pi * i / seg) * r, math.sin(2 * math.pi * i / seg) * r) for i in range(seg)]
    w = 2 * r / n
    vs = []
    for k in range(n):
        poly = clip_strip(circ, -r + k * w + gap / 2, -r + (k + 1) * w - gap / 2)
        if len(poly) < 3:
            continue
        dz = rnd.uniform(-jitter, jitter)
        vs += extrude_xy(bm, [(x + center[0], y + center[1]) for x, y in poly], z0 + dz, z1 + dz, mi=mi)
    return vs


def axe(bm, eye, d_handle, d_blade, handle_pts, mi_iron=0, mi_edge=1, mi_wood=2, scale=1.0, handle_r=(0.022, 0.026)):
    """Топор: проушина в eye, лезвие клином в сторону d_blade (лезвие перпендикулярно топорищу), топорище —
    трубка по handle_pts (первая точка — чуть за проушиной, торец виден). Возвращает вершины."""
    u = Vector(d_handle).normalized()
    w = Vector(d_blade)
    w = (w - u * w.dot(u)).normalized()
    t = u.cross(w)                                      # толщина лезвия
    e = Vector(eye)
    s = scale
    # ряды по длине лезвия: (w, u от, u до, толщина)
    rows = [(-0.035, -0.045, 0.045, 0.05), (0.04, -0.05, 0.05, 0.048), (0.075, -0.05, 0.058, 0.03),
            (0.17, -0.072, 0.082, 0.012), (0.205, -0.08, 0.09, 0.004)]
    vs = []
    rings = []
    for wv, ua, ub, th in rows:
        ring = []
        for uu, tt in ((ua, -th / 2), (ub, -th / 2), (ub, th / 2), (ua, th / 2)):
            p = e + (w * wv + u * uu + t * tt) * s
            ring.append(bm.verts.new(p))
        rings.append(ring)
        vs += ring
    faces = []
    for i in range(len(rings) - 1):
        for j in range(4):
            f = bm.faces.new((rings[i][j], rings[i][(j + 1) % 4], rings[i + 1][(j + 1) % 4], rings[i + 1][j]))
            f.material_index = mi_edge if i == len(rings) - 2 else mi_iron
            faces.append(f)
    for ring, rev in ((rings[0], True), (rings[-1], False)):
        f = bm.faces.new(list(reversed(ring)) if rev else ring)
        f.material_index = mi_iron if rev else mi_edge
        faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    pts = S.spline(handle_pts, 0.04)
    n = len(pts)
    r0, r1 = handle_r
    vs += S.tube(bm, pts, lambda q: (r0 + (r1 - r0) * q) * (1 + 0.25 * max(0.0, q - 0.9) * 10), sides=8, mi=mi_wood, flat=0.8)
    return vs


def sack(bm, h, r, matrix, seed=0, mi=0, squash=0.78, neck=0.8, tuft=0.18, bulge_amp=0.07, frill=0.25):
    """Завязанный мешок высотой h, радиусом r (в плане сплюснут squash по Y): пузо, перехват горловины на доле neck,
    сверху — вихор мешковины с рваным краем. matrix ставит на место (низ — z = 0 локально)."""
    prof = [(0.0, 0.0), (0.6, 0.0), (0.92, 0.05), (1.0, 0.18), (0.95, 0.36), (0.8, 0.54), (0.55, 0.69),
            (0.26, neck - 0.02), (0.15, neck + 0.02), (0.2, neck + 0.06), (0.4, 1 - tuft * 0.35), (0.5, 0.985),
            (0.3, 1.0), (0.0, 0.94)]
    vs = S.lathe(bm, [(pr * r, pz * h) for pr, pz in prof], seg=18)
    off = Vector((seed * 1.7, seed * 0.3, seed * 2.1))
    for v in vs:
        p = v.co
        a = math.atan2(p.y, p.x)
        zt = p.z / h
        k = 1 + bulge_amp * 2 * noise.noise(Vector((p.x * 4, p.y * 4, p.z * 3)) + off)
        if zt > neck + 0.04:
            k *= 1 + frill * math.sin(a * 5 + seed) * min(1.0, (zt - neck) * 6)   # рваный вихор
        v.co = Vector((p.x * k, p.y * k * squash, max(0.0, p.z)))
        v.co = matrix @ v.co
    return vs


def stave_body(bm, rprof, n, T, z_in, tops, groove=0.002, gap=0.006, nz=10, chamfer=0.012, mi_a=0, mi_b=1, mi_gap=2,
               mi_in=3, uv_s=1.0):
    """Корпус бочки одним замкнутым телом (под толстый контур): n плоских клёпок через одну mi_a / mi_b (разный тон),
    между ними узкая полоса mi_gap (тёмная щель) с мелкой бороздкой groove. tops[i] — верх клёпки i (неровный утор);
    внутренняя стенка от утора вниз до z_in (там закрыта — сверху ляжет крышка), низ закрыт.
    Кромки утора и низа — фасками chamfer: без острых изломов оболочка контура не «стреляет» шипами
    (отдельные клёпки и глубокие бороздки давали клетку чёрных плавников). rprof(z) — наружный радиус на высоте z."""
    uvl = S.uv_layer(bm)
    cols = []                                      # (угол, глубина, верх, индекс клёпки)
    r_ = rprof(0.5)
    da = gap / r_
    for i in range(n):
        a0 = 2 * math.pi * i / n
        a1 = 2 * math.pi * (i + 1) / n
        cols.append((a0, groove, (tops[i] + tops[i - 1]) / 2, i))
        cols.append((a0 + da, 0.0, tops[i], i))
        cols.append((a1 - da, 0.0, tops[i], i))
    m = len(cols)
    c = chamfer

    def ring(fr, fz):
        """Кольцо: fz(h) → z, fr(z, d) → радиус."""
        out = []
        for a, d, h, _ in cols:
            z = fz(h)
            rr = fr(z, d)
            out.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, z)))
        return out
    rows = [ring(lambda z, d: rprof(z) - d - c, lambda h: 0.0)]                 # низ — фаска
    kinds = []
    for k in range(nz + 1):
        rows.append(ring(lambda z, d: rprof(z) - d, lambda h, k=k: c + (h - 2 * c) * k / nz))
        kinds.append('out' if k else 'edge')
    rows.append(ring(lambda z, d: rprof(z) - d - c, lambda h: h))                # утор: наружная фаска
    kinds.append('edge')
    rows.append(ring(lambda z, d: rprof(z) - T + c, lambda h: h))                # верх утора
    kinds.append('edge')
    rows.append(ring(lambda z, d: rprof(z) - T, lambda h: h - c))                # внутренняя фаска
    kinds.append('in')
    rows.append(ring(lambda z, d: rprof(z) - T, lambda h: z_in))
    kinds.append('in')
    faces = []
    for k in range(len(rows) - 1):
        kind = kinds[k]
        for j in range(m):
            j1 = (j + 1) % m
            f = bm.faces.new((rows[k][j], rows[k][j1], rows[k + 1][j1], rows[k + 1][j]))
            st = cols[j][3]
            tone = mi_a if st % 2 == 0 else mi_b
            if kind == 'in':
                f.material_index = mi_in
            elif kind == 'out' and (cols[j][1] > 0 or cols[j1][1] > 0):
                f.material_index = mi_gap
            else:
                f.material_index = tone
            for lp in f.loops:
                co = lp.vert.co
                lp[uvl].uv = ((math.atan2(co.y, co.x) * r_ + st * 0.37) * uv_s, co.z * uv_s)
            faces.append(f)
    for rw, z in ((rows[0], 0.0), (rows[-1], z_in)):
        cv = bm.verts.new((0, 0, z))
        for j in range(m):
            f = bm.faces.new((cv, rw[(j + 1) % m], rw[j]))
            f.material_index = mi_in
            faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return [v for row in rows for v in row]
