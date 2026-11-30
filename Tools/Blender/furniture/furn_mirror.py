"""Зеркало личин. Концепт: Concepts/Furniture/furn_mirror.jpg (папка ArtSource: furn_mirror).

Высокое напольное зеркало: тяжёлая резная рама (выпуклый профиль, волнистый край, завитки, роспись листьями),
по раме карабкаются звери — лиса слева, сова на гребне, ворон на правом плече, кошка справа. Тёмное дымчатое
стекло с фиолетовым отливом и полосами блика. Рама стоит на двух лапах; на их носах — по паре свечей
(точки Flame, Flame2… на кончиках фитилей).
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402

importlib.reload(L)
importlib.reload(S)

P = dict(
    depth=0.09,                 # толщина рамы
    center=(0.0, 0.95),         # точка, из которой лучами сопоставляются внутренний и внешний контуры
    # правая половина контуров (x, z), снизу по центру вверх до верха по центру; левая — зеркально
    inner=[(0.0, 0.44), (0.19, 0.44), (0.23, 0.48), (0.235, 0.9), (0.23, 1.34), (0.215, 1.39), (0.19, 1.41),
           (0.175, 1.46), (0.12, 1.53), (0.0, 1.57)],
    outer=[(0.0, 0.27), (0.13, 0.26), (0.21, 0.15), (0.33, 0.12), (0.38, 0.2), (0.36, 0.3), (0.395, 0.42), (0.39, 0.52),
           (0.34, 0.6), (0.35, 0.72), (0.385, 0.82), (0.38, 0.92), (0.335, 1.0), (0.34, 1.12), (0.38, 1.22), (0.375, 1.32),
           (0.335, 1.4), (0.33, 1.5), (0.29, 1.57), (0.23, 1.6), (0.19, 1.67), (0.12, 1.665), (0.07, 1.7), (0.0, 1.71)],
    mid_frac=0.42, mid_raise=0.04,      # выпуклость резьбы
    glass_inset=0.025,
    feet_x=0.29, foot=(0.13, 0.5, 0.11),
    seed=5,
    ink=0.05, ink_fine=0.012,
)
WOOD = (0.88, 0.60, 0.27)
WOOD_DARK = (0.62, 0.38, 0.17)
CARVE = (0.92, 0.66, 0.32)          # резные звери (сова, кошка) — светлее рамы
LEAF_GREEN = (0.45, 0.58, 0.36)
LEAF_TEAL = (0.36, 0.58, 0.58)
GLASS = (0.29, 0.28, 0.34)
GLASS_SHINE = (0.43, 0.39, 0.54)
FOX = (0.86, 0.48, 0.20)
FOX_CREAM = (0.96, 0.87, 0.70)
RAVEN = (0.26, 0.25, 0.27)
BEAK = (0.48, 0.46, 0.45)
EYE = (0.95, 0.88, 0.66)
DARK = (0.12, 0.09, 0.08)
WAX = (0.95, 0.90, 0.76)
WICK = (0.12, 0.10, 0.08)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/furn_mirror"


def full_contour(half):
    """Правая половина → замкнутый контур против часовой (вид спереди): низ → правый бок → верх → левый бок."""
    pts = list(half) + [(-x, z) for x, z in reversed(half[1:-1])]
    return pts


def closed_spline(pts, step):
    """Замкнутая Catmull-Rom через точки (x, z), шаг ~step."""
    n = len(pts)
    P_ = [Vector((x, z, 0)) for x, z in pts]
    out = []
    for i in range(n):
        p0, p1, p2, p3 = P_[i - 1], P_[i], P_[(i + 1) % n], P_[(i + 2) % n]
        m = max(1, int(math.ceil((p2 - p1).length / step)))
        for k in range(m):
            t = k / m
            t2, t3 = t * t, t * t * t
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            out.append((q.x, q.y))
    return out


def ray_hit(poly, c, ang, far=True):
    d = (math.cos(ang), math.sin(ang))
    best = None
    n = len(poly)
    for i in range(n):
        (x0, z0), (x1, z1) = poly[i], poly[(i + 1) % n]
        ex, ez = x1 - x0, z1 - z0
        den = d[0] * ez - d[1] * ex
        if abs(den) < 1e-12:
            continue
        t = ((x0 - c[0]) * ez - (z0 - c[1]) * ex) / den
        s = ((x0 - c[0]) * d[1] - (z0 - c[1]) * d[0]) / den
        if t > 0 and -1e-9 <= s <= 1 + 1e-9:
            if best is None or (t > best if far else t < best):
                best = t
    return (c[0] + d[0] * best, c[1] + d[1] * best)


def resample(poly, n):
    acc = [0.0]
    for i in range(1, len(poly) + 1):
        a, b = poly[i - 1], poly[i % len(poly)]
        acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    out = []
    j = 0
    for k in range(n):
        s = acc[-1] * k / n
        while acc[j + 1] < s:
            j += 1
        a, b = poly[j], poly[(j + 1) % len(poly)]
        t = (s - acc[j]) / max(acc[j + 1] - acc[j], 1e-9)
        out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def spiral(bm, c, R, a0, turns=1.1, direction=1, y=0.0, r=0.026, mi=0):
    pts = []
    n = 22
    for i in range(n + 1):
        u = i / n
        rr = R * (1 - 0.78 * u)
        a = a0 + direction * u * turns * 2 * math.pi
        pts.append(Vector((c[0] + rr * math.cos(a), y, c[1] + rr * math.sin(a))))
    S.tube(bm, pts, lambda u: r * (1 - 0.45 * u), sides=6, mi=mi)


def scale_about(ob, anchor, k, move=(0, 0, 0)):
    """Масштаб детали вокруг точки опоры (в сетке, не объектом — контур-предпросмотр не толстеет)."""
    a = Vector(anchor)
    ob.data.transform(Matrix.Translation(a + Vector(move)) @ Matrix.Scale(k, 4) @ Matrix.Translation(-a))


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("MirrorOfGuises")
    col = sc.collection
    m_wood = L.material("MG_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_dark = L.material("MG_WoodDark", WOOD_DARK, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_green = L.material("MG_Leaf", LEAF_GREEN, tex="T_wood_beam.jpg", tex_mix=0.3)
    m_teal = L.material("MG_Teal", LEAF_TEAL, tex="T_wood_beam.jpg", tex_mix=0.3)
    m_carve = L.material("MG_Carve", CARVE, tex="T_wood_beam.jpg", tex_mix=0.45)
    m_glass = L.material("MG_Glass", GLASS, rough=0.2, emission=(0.30, 0.20, 0.50))
    m_glass.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.05
    m_shine = L.material("MG_GlassShine", GLASS_SHINE, rough=0.2, emission=(0.45, 0.32, 0.70))
    m_shine.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.1
    m_fox = L.material("MG_Fox", FOX)
    m_cream = L.material("MG_FoxCream", FOX_CREAM)
    m_raven = L.material("MG_Raven", RAVEN, rough=0.6)
    m_beak = L.material("MG_Beak", BEAK)
    m_eye = L.material("MG_Eye", EYE)
    m_black = L.material("MG_Dark", DARK)
    m_wax = L.material("MG_Wax", WAX, rough=0.6)
    m_wick = L.material("MG_Wick", WICK)

    d = P['depth']
    yf, yb = -d / 2, d / 2
    c = P['center']
    inner = closed_spline(full_contour(P['inner']), 0.02)
    outer = closed_spline(full_contour(P['outer']), 0.02)
    angs = sorted({round(math.atan2(z - c[1], x - c[0]) % (2 * math.pi), 3) for x, z in resample(inner, 90) + resample(outer, 90)})
    merged = []
    for a in angs:
        if not merged or a - merged[-1] > 0.012:
            merged.append(a)
    if 2 * math.pi - merged[-1] + merged[0] < 0.012:
        merged.pop()
    IN = [ray_hit(inner, c, a, far=False) for a in merged]
    OUT = [ray_hit(outer, c, a, far=True) for a in merged]
    N = len(merged)

    # --- рама: внутренняя стенка, выпуклая резная лицевая сторона, внешняя стенка, спинка ---
    bm = bmesh.new()
    uvl = S.uv_layer(bm)
    f_mid = P['mid_frac']
    paint_green = [(sx * 0.2, 1.6) for sx in (-1, 1)] + [(sx * 0.31, 1.27) for sx in (-1, 1)] + [(sx * 0.31, 0.52) for sx in (-1, 1)]
    paint_teal = [(sx * 0.31, 0.93) for sx in (-1, 1)] + [(0.0, 0.34)]

    def row(pts, y, frac=None):
        vs = []
        for k in range(N):
            if frac is None:
                x, z = pts[k]
            else:
                x = IN[k][0] + (OUT[k][0] - IN[k][0]) * frac
                z = IN[k][1] + (OUT[k][1] - IN[k][1]) * frac
            vs.append(bm.verts.new((x, y, z)))
        return vs
    r_ib = row(IN, yb)
    r_if = row(IN, yf + 0.012)
    r_mid = row(None, yf - P['mid_raise'], f_mid)
    r_of = row(OUT, yf + 0.004)
    r_ob = row(OUT, yb)
    strips = [(r_ib, r_if), (r_if, r_mid), (r_mid, r_of), (r_of, r_ob), (r_ob, r_ib)]
    for si, (ra, rb) in enumerate(strips):
        for k in range(N):
            k1 = (k + 1) % N
            f = bm.faces.new((ra[k], ra[k1], rb[k1], rb[k]))
            mi = 0
            if si in (1, 2):
                cx = (ra[k].co.x + rb[k].co.x) / 2
                cz = (ra[k].co.z + rb[k].co.z) / 2
                if any(math.hypot(cx - px, cz - pz) < 0.045 for px, pz in paint_teal):
                    mi = 2
            f.material_index = mi
            for lp in f.loops:
                co = lp.vert.co
                lp[uvl].uv = (co.x + co.y, co.z)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    frame = L.new_object(col, "FrameBody", bm, [m_wood, m_green, m_teal])

    # --- стекло: тёмное, в глубине рамы, с полосами отлива ---
    bm = bmesh.new()
    yg = yf + P['glass_inset']
    gv = [bm.verts.new((x, yg, z)) for x, z in IN]
    f = bm.faces.new(gv)
    if f.normal.y > 0:
        f.normal_flip()
    for (x0, z0, x1, z1, w) in ((-0.21, 0.66, 0.21, 1.14, 0.12), (-0.21, 1.02, 0.2, 1.46, 0.06)):
        dx, dz = x1 - x0, z1 - z0
        ln = math.hypot(dx, dz)
        nx, nz = -dz / ln * w / 2, dx / ln * w / 2
        q = [bm.verts.new((x0 - nx, yg - 0.002, z0 - nz)), bm.verts.new((x1 - nx, yg - 0.002, z1 - nz)),
             bm.verts.new((x1 + nx, yg - 0.002, z1 + nz)), bm.verts.new((x0 + nx, yg - 0.002, z0 + nz))]
        f = bm.faces.new(q)
        f.material_index = 1
        if f.normal.y > 0:
            f.normal_flip()
    L.new_object(col, "Glass", bm, [m_glass, m_shine])

    # --- завитки поверх резьбы ---
    bm = bmesh.new()
    ys = yf - P['mid_raise'] - 0.012
    for sx in (-1, 1):
        spiral(bm, (sx * 0.31, 1.26), 0.065, math.pi if sx > 0 else 0, direction=-sx, y=ys)
        spiral(bm, (sx * 0.31, 0.84), 0.065, 0 if sx > 0 else math.pi, direction=sx, y=ys)
        spiral(bm, (sx * 0.15, 1.6), 0.05, -math.pi / 2, direction=sx, y=ys)
        spiral(bm, (sx * 0.3, 0.44), 0.06, math.pi / 2, direction=-sx, y=ys)
        # зелёные листья в углублениях между завитками
        for (lx, lz, ang) in ((0.21, 1.585, 0.5), (0.32, 1.05, 1.3), (0.31, 0.63, 1.9)):
            L.add_blob(bm, (0.085, 0.014, 0.036), (sx * lx, ys + 0.006, lz), 1, matrix=L.rot_matrix(ry=-sx * ang))
    L.new_object(col, "Scrolls", bm, [m_carve, m_green])

    # --- лапы и подставки под свечи ---
    fx = P['feet_x']
    fw, fd, fh = P['foot']
    feet = []
    for sx in (-1, 1):
        def warp_foot(co, size):
            v = co.y / size[1] + 0.5                       # 0 — нос, 1 — пятка
            if co.z > 0:
                co.z -= 0.035 * (1 - min(v * 3, 1)) ** 2 + 0.03 * max(0, v - 0.75) * 4
            if co.z < 0 and 0.3 < v < 0.7:
                co.z += 0.03                               # вырез снизу (лапа на двух опорах)
            return co
        ob = L.board(col, f"Foot_{'L' if sx < 0 else 'R'}", (fw, fd, fh), (sx * fx, -0.02, fh / 2), m_dark, cuts=(0, 6, 0),
                     warp=warp_foot)
        feet.append(ob)
        ob = L.board(col, f"Plinth_{'L' if sx < 0 else 'R'}", (fw + 0.05, 0.15, 0.05), (sx * fx, -0.17, fh + 0.0), m_wood)
        feet.append(ob)
    for ob in feet:
        L.box_uv(ob, grain=1, offset=(rnd.random(), rnd.random()))
        L.bevel(ob, 0.01, 1)
    L.box_uv(frame, grain=2)

    # --- свечи: по две на каждой подставке ---
    bm = bmesh.new()
    flames = []
    ztop = fh + 0.025
    for (cx, cy, h, r) in ((-fx - 0.035, -0.18, 0.13, 0.026), (-fx + 0.035, -0.15, 0.09, 0.024),
                           (fx - 0.04, -0.15, 0.085, 0.024), (fx + 0.03, -0.18, 0.14, 0.027)):
        L.add_cyl(bm, r, r * 0.95, h, (cx, cy, ztop + h / 2), seg=10)
        L.add_torus(bm, r - 0.003, 0.006, (cx, cy, ztop + h - 0.003), seg=10, ring=5)
        for k in range(3):
            a = rnd.uniform(0, 2 * math.pi)
            ln = rnd.uniform(0.02, 0.05)
            L.add_cyl(bm, 0.0065, 0.0065, ln, (cx + math.cos(a) * r, cy + math.sin(a) * r, ztop + h - ln / 2), seg=6)
            L.add_blob(bm, (0.016, 0.016, 0.018), (cx + math.cos(a) * r, cy + math.sin(a) * r, ztop + h - ln), 0)
        L.add_blob(bm, (r * 3.2, r * 3.0, 0.016), (cx, cy, ztop + 0.004), 0)     # лужица воска
        L.add_cyl(bm, 0.003, 0.0025, 0.02, (cx, cy, ztop + h + 0.007), seg=5, mi=1)
        flames.append((cx, cy, ztop + h + 0.017))
    L.new_object(col, "Candles", bm, [m_wax, m_wick])

    # --- сова на гребне ---
    bm = bmesh.new()
    oz = 1.67
    oy = -0.005
    L.add_blob(bm, (0.17, 0.13, 0.17), (0, oy, oz + 0.075), 0, subdiv=2)                  # тело
    L.add_blob(bm, (0.16, 0.12, 0.12), (0, oy - 0.005, oz + 0.18), 0, subdiv=2)           # голова
    for sx in (-1, 1):
        L.add_cyl(bm, 0.016, 0.002, 0.055, (0, 0, 0), seg=6, matrix=L.rot_matrix(ry=sx * 0.6, loc=(sx * 0.065, oy, oz + 0.24)))
        L.add_blob(bm, (0.05, 0.1, 0.13), (sx * 0.075, oy + 0.005, oz + 0.07), 0, matrix=L.rot_matrix(ry=sx * 0.2))  # крылья
        L.add_cyl(bm, 0.022, 0.022, 0.012, (0, 0, 0), seg=12, mi=1,
                  matrix=L.rot_matrix(rx=math.pi / 2, loc=(sx * 0.038, oy - 0.058, oz + 0.19)))                  # глаза
        L.add_cyl(bm, 0.01, 0.01, 0.006, (0, 0, 0), seg=8, mi=2,
                  matrix=L.rot_matrix(rx=math.pi / 2, loc=(sx * 0.036, oy - 0.066, oz + 0.19)))
        L.add_blob(bm, (0.035, 0.03, 0.02), (sx * 0.03, oy - 0.05, oz + 0.005), 0)                              # лапки
    L.add_cyl(bm, 0.014, 0.002, 0.035, (0, 0, 0), seg=6, mi=3, matrix=L.rot_matrix(rx=math.pi, loc=(0, oy - 0.062, oz + 0.16)))
    for k in range(3):                                                                      # пёрышки на груди
        L.add_blob(bm, (0.05, 0.02, 0.025), (0, oy - 0.062, oz + 0.04 + k * 0.035), 1 if k == 1 else 0)
    ob = L.new_object(col, "Owl", bm, [m_carve, m_eye, m_black, m_dark])
    scale_about(ob, (0, oy, oz), 1.1)

    # --- ворон на правом плече ---
    bm = bmesh.new()
    rx, rz = 0.33, 1.55
    L.add_blob(bm, (0.13, 0.12, 0.25), (rx + 0.02, -0.0, rz + 0.08), 0, matrix=L.rot_matrix(ry=0.45), subdiv=2)   # тело
    L.add_blob(bm, (0.1, 0.09, 0.095), (rx - 0.035, -0.005, rz + 0.22), 0, subdiv=2)                               # голова
    L.add_cyl(bm, 0.022, 0.002, 0.08, (0, 0, 0), seg=6, mi=1,
              matrix=L.rot_matrix(ry=-math.pi / 2 - 0.25, loc=(rx - 0.11, -0.005, rz + 0.21)))                      # клюв
    S.tube(bm, S.spline([(rx + 0.07, 0, rz - 0.02), (rx + 0.11, 0, rz - 0.12), (rx + 0.13, 0, rz - 0.2)], 0.03),
           lambda u: 0.035 - 0.02 * u, sides=6, flat=0.4)                                                          # хвост
    for sy in (-1, 1):
        L.add_blob(bm, (0.06, 0.03, 0.2), (rx + 0.04, sy * 0.05, rz + 0.06), 0, matrix=L.rot_matrix(ry=0.5))      # крылья
        L.add_blob(bm, (0.014, 0.01, 0.014), (rx - 0.06, sy * 0.042, rz + 0.235), 2)
    for k in (-1, 1):
        L.add_cyl(bm, 0.008, 0.008, 0.05, (rx + k * 0.025, -0.01, rz - 0.035), seg=5, mi=1)
    ob = L.new_object(col, "Raven", bm, [m_raven, m_beak, m_black])
    scale_about(ob, (rx, 0, rz - 0.04), 1.3)

    # --- лиса, карабкающаяся по левому боку ---
    bm = bmesh.new()
    fxp = -0.43
    L.add_blob(bm, (0.12, 0.11, 0.32), (fxp, 0.0, 1.30), 0, matrix=L.rot_matrix(ry=-0.18), subdiv=2)                # тело
    L.add_blob(bm, (0.07, 0.06, 0.2), (fxp - 0.02, -0.04, 1.36), 1, matrix=L.rot_matrix(ry=-0.25))                 # грудка
    L.add_blob(bm, (0.12, 0.1, 0.1), (fxp - 0.005, -0.01, 1.53), 0, subdiv=2)                                     # голова
    L.add_cyl(bm, 0.04, 0.008, 0.1, (0, 0, 0), seg=8, mi=1, matrix=L.rot_matrix(ry=-math.pi / 2 - 0.25, loc=(fxp - 0.085, -0.015, 1.515)))
    L.add_blob(bm, (0.018, 0.018, 0.018), (fxp - 0.135, -0.015, 1.503), 2)                                        # нос
    for sy in (-1, 1):
        L.add_cyl(bm, 0.03, 0.002, 0.075, (0, 0, 0), seg=5, matrix=L.rot_matrix(ry=0.25, loc=(fxp + 0.025, sy * 0.03, 1.6)))   # уши
    for z in (1.42, 1.18):                                                                                          # лапы к раме
        S.tube(bm, S.spline([(fxp, -0.02, z), (fxp + 0.06, -0.035, z - 0.02), (fxp + 0.1, -0.03, z - 0.01)], 0.03), 0.02, sides=6)
    S.tube(bm, S.spline([(fxp + 0.02, 0.0, 1.16), (fxp - 0.03, -0.01, 1.04), (fxp - 0.01, -0.02, 0.92), (fxp + 0.04, -0.02, 0.84)], 0.03),
           lambda u: 0.035 + 0.035 * math.sin(math.pi * min(u * 1.2, 1.0)), sides=8)                               # хвост
    L.add_blob(bm, (0.07, 0.07, 0.09), (fxp + 0.045, -0.02, 0.83), 1)                                             # белый кончик
    ob = L.new_object(col, "Fox", bm, [m_fox, m_cream, m_black])
    scale_about(ob, (fxp + 0.1, 0, 1.2), 1.2)

    # --- кошка справа ---
    bm = bmesh.new()
    cxp = 0.41
    L.add_blob(bm, (0.15, 0.13, 0.25), (cxp, -0.0, 0.86), 0, subdiv=2)                                            # тело
    L.add_blob(bm, (0.12, 0.1, 0.1), (cxp - 0.005, -0.01, 1.03), 0, subdiv=2)                                     # голова
    for sx in (-1, 1):
        L.add_cyl(bm, 0.028, 0.002, 0.06, (0, 0, 0), seg=5, matrix=L.rot_matrix(ry=sx * 0.25, loc=(cxp + sx * 0.035, -0.01, 1.09)))
        L.add_cube(bm, (0.026, 0.008, 0.008), (cxp + sx * 0.026, -0.058, 1.035), mi=1, matrix=None)               # глаза-щёлки
    S.tube(bm, S.spline([(cxp + 0.05, 0.0, 0.75), (cxp + 0.09, -0.03, 0.8), (cxp + 0.08, -0.05, 0.9), (cxp + 0.04, -0.06, 0.93)], 0.03),
           lambda u: 0.022 - 0.008 * u, sides=6)                                                                  # хвост
    ob = L.new_object(col, "Cat", bm, [m_carve, m_black])
    scale_about(ob, (cxp - 0.04, 0, 0.735), 1.35, move=(0, 0, -0.13))
    return sc, flames


sc, flames = build()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("TRIS", S.tri_count(sc, objs))
EXPORT = globals().get("EXPORT") or L.want_export()
sockets = {("Flame" if i == 0 else f"Flame{i + 1}"): f for i, f in enumerate(flames)}
result = L.finish(sc, "MirrorOfGuises", P, ("Frame", "Foot"), CONCEPT_DIR, target=(0.0, 0, 0.98), dist=4.6,
                  views=(-24, 24), height=0.28, version="v4", export=EXPORT, meta={"collider": "box", "sockets": sockets})
print("RESULT", result)
