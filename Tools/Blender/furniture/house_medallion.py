"""Медальон (концепт: ArtSource/Generated/Props/medallion/concept.jpg). В Unity — «Medallion».

Толстый серебряный диск 8 см (реальный размер; старая модель ошибочно была 23 см): широкий бортик, утопленное
поле с цветком из 16 лепестков, в центре — янтарный камень в оправе, сбоку ушко и короткая цепочка петлёй.
Корпус, оправа и камень — одно тело вращения (без внутренних кайм контура); лепестки — картинкой в текстуре.
Подбираемый предмет: коллайдера нет. Лежит лицом вверх.
"""
import importlib
import math
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
import house_parts_small as H  # noqa: E402

importlib.reload(L)
importlib.reload(H)

P = dict(
    R=0.04, T=0.012,                  # радиус и толщина диска
    face_r=0.0305, face_drop=0.003,   # утопленное поле: радиус, глубина
    gem_r=0.0068, gem_h=0.006, bezel=0.003,
    seg=32,
    petals=16, petal_len=0.32, petal_w=0.17, petal_r0=0.22,   # доли радиуса поля
    bail=dict(angle=135.0, R=0.0058, r=0.0018),
    chain=dict(n=9, loop_r=0.0155, link_R=0.0048, link_r=0.0017, stretch=1.35),
    tex=1024,
    ink_fine=0.0025,
    cam_dist=0.26, cam_height=0.85, views=(-20, 25),
    version="v5",
)
COL = dict(
    silver=(0.70, 0.70, 0.67), side=(0.44, 0.44, 0.42), field=(0.52, 0.52, 0.50), petal=(0.80, 0.79, 0.75),
    petal_vein=(0.62, 0.61, 0.58), line=(0.24, 0.23, 0.22), amber=(0.95, 0.58, 0.10), chain=(0.62, 0.62, 0.59),
)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/medallion"


def flower_image():
    """Поле медальона: 16 острых лепестков со светлой заливкой, тёмной обводкой и жилкой; тёмное кольцо у оправы."""
    cv = H.Canvas(P['tex'], COL['field'], alpha=1.0)
    cv.mottle(0.10, 8, seed=2)
    c = (0.5, 0.5)
    n = P['petals']
    r0 = P['petal_r0'] * 0.5
    ln = P['petal_len']
    for k in range(n):
        a = 2 * math.pi * k / n + math.pi / 2
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        m = 10
        for i in range(m + 1):
            t = i / m
            wd = P['petal_w'] * 0.5 * math.sin(math.pi * t) ** 0.75 * (1 - 0.25 * t)
            pts.append((r0 + ln * t, wd))
        for i in range(m - 1, 0, -1):
            t = i / m
            wd = P['petal_w'] * 0.5 * math.sin(math.pi * t) ** 0.75 * (1 - 0.25 * t)
            pts.append((r0 + ln * t, -wd))
        poly = [(c[0] + ca * x - sa * y, c[1] + sa * x + ca * y) for x, y in pts]
        cv.poly(poly, COL['petal'], line=COL['line'], line_w=0.008)
        vein = [(c[0] + ca * (r0 + ln * t), c[1] + sa * (r0 + ln * t)) for t in (0.12, 0.75)]
        cv.stroke(vein, (0.012, 0.003), COL['petal_vein'], alpha=0.8)
    cv.ring(c, r0 * 0.98, 0.012, COL['line'], alpha=0.9)
    cv.ring(c, 0.497, 0.01, COL['line'], alpha=0.85)        # край поля у бортика
    return cv.image("MD_Flower")


def build():
    sc = L.work_scene("Medallion")
    col = sc.collection
    m_silver = H.mottled_material("MD_Silver", COL['silver'], amp=0.12, scale=120, rough=0.45)
    m_side = H.mottled_material("MD_Side", COL['side'], amp=0.12, scale=120, rough=0.5)
    rf = P['face_r']
    m_face = H.decal_material("MD_Face", COL['field'], flower_image(), (-rf, -rf, rf, rf), rough=0.5)
    m_amber = L.material("MD_Amber", COL['amber'], rough=0.2)
    m_chain = H.mottled_material("MD_Chain", COL['chain'], amp=0.15, scale=200, rough=0.45)

    R, T = P['R'], P['T']
    F = T - P['face_drop']
    gb, gh, bz = P['gem_r'], P['gem_h'], P['bezel']
    prof = [(0, 0), (R - 0.002, 0), (R, 0.0022), (R, T - 0.0022), (R - 0.0018, T), (rf + 0.0022, T), (rf + 0.0004, T - 0.0012),
            (rf, F), (gb + bz, F), (gb + bz * 0.5, F + 0.0018), (gb + 0.0002, F + 0.0012),
            (gb * 0.85, F + gh * 0.55), (gb * 0.5, F + gh * 0.9), (0, F + gh)]
    bm = bmesh.new()
    S.lathe(bm, prof, seg=P['seg'], mi=0)
    for f in bm.faces:                       # материалы по зонам: бок, поле, камень, остальное — серебро
        cc = f.calc_center_median()
        rr = math.hypot(cc.x, cc.y)
        f.normal_update()
        if rr > R - 0.0025 and abs(f.normal.z) < 0.7:
            f.material_index = 1
        elif rr < gb:
            f.material_index = 3
        elif gb + bz - 0.0005 < rr < rf and abs(cc.z - F) < 0.0003:
            f.material_index = 2
        f.smooth = True
    body = L.new_object(col, "Body", bm, [m_silver, m_side, m_face, m_amber])
    H.planar_uv(body, (0, 1), mats=[2])

    # --- ушко и цепочка петлёй, лежат на полу ---
    B, C = P['bail'], P['chain']
    a = math.radians(B['angle'])
    d = Vector((math.cos(a), math.sin(a), 0))
    t = Vector((-math.sin(a), math.cos(a), 0))
    bm = bmesh.new()
    pb = d * (R + B['R'] * 0.55)
    # ушко: кольцо стоит вертикально, плоскость — по радиусу
    L.add_torus(bm, B['R'], B['r'], (0, 0, 0), seg=10, ring=5, mi=0,
                matrix=Matrix.Translation((pb.x, pb.y, T * 0.5)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    lc = pb + d * (C['loop_r'] + B['R'] * 0.7)
    n = C['n']
    for k in range(n):
        th = a + math.pi + 2 * math.pi * (k + 0.5) / (n + 0.6)
        pos = lc + Vector((math.cos(th), math.sin(th), 0)) * C['loop_r']
        tang = Vector((-math.sin(th), math.cos(th), 0))
        rot = Matrix.Rotation(math.atan2(tang.y, tang.x), 4, 'Z')
        flat = k % 2 == 0
        if flat:
            m = Matrix.Translation((pos.x, pos.y, C['link_r'])) @ rot @ Matrix.Diagonal((C['stretch'], 1.0, 1.0, 1.0))
        else:
            m = Matrix.Translation((pos.x, pos.y, C['link_R'] * 0.75)) @ rot @ Matrix.Rotation(math.pi / 2, 4, 'X') @ \
                Matrix.Diagonal((C['stretch'], 1.0, 1.0, 1.0))
        L.add_torus(bm, C['link_R'], C['link_r'], (0, 0, 0), seg=10, ring=5, mi=0, matrix=m)
    chain = L.new_object(col, "Chain", bm, [m_chain])
    H.smooth_shade(chain)
    return sc


sc = build()
H.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "Medallion", P, (), CONCEPT_DIR, target=(-0.006, 0.006, 0.004), dist=P['cam_dist'], views=P['views'],
                  height=P['cam_height'], version=P['version'], export=EXPORT, meta={"collider": "none", "sockets": {}})
print("RESULT", result)
