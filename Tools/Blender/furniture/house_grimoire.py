"""Гримуар (концепт: ArtSource/Generated/Props/grimoire/concept.jpg). В Unity — «Grimoire».

Толстая книга в тёмной коже: пухлые доски обложки, скруглённый корешок, блок старых страниц, латунная застёжка
с петлёй на торце, три ленты-закладки (красная, две зелёные) свисают на пол. Тиснёное дерево с корнями
и трещины кожи — картинкой в текстуре (не отдельными телами: иначе у каждой ветки своя кайма контура).
Подбираемый предмет: коллайдера нет. Корешок — на −X, обрез с закладками — к лицу (−Y).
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
import house_parts_small as H  # noqa: E402

importlib.reload(L)
importlib.reload(H)

P = dict(
    W=0.262, D=0.272, Hh=0.112,           # обложка: ширина X (от корешка), длина Y, толщина книги
    cover=0.022, over=0.009,              # толщина доски обложки, её выступ над страницами
    spine_sy=0.42,                        # сплюснутость корешка (доля радиуса наружу)
    clasp=dict(y=-0.04, w=0.064, plate=0.075, t=0.006, drop=0.075, ring_R=0.019, ring_r=0.005),
    ribbons=[(-0.08, "red", 0.035, -0.025), (0.0, "green", 0.045, 0.0), (0.075, "green", 0.03, 0.03)],   # x, цвет, вылет по полу, увод вбок
    ribbon_w=0.026,
    tree=dict(seed=7, levels=4, spread=0.55, roots=7, trunk=0.10, branch=0.065, crown=0.175, root=0.165, root_fan=1.2, taper=0.5),
    tex=1024,
    ink_fine=0.006,
    cam_dist=0.95, cam_height=0.62, views=(-35, 20),
    version="v5",
)
COL = dict(
    leather=(0.34, 0.20, 0.17), leather_dark=(0.22, 0.12, 0.10), tree=(0.60, 0.43, 0.31), tree_hi=(0.72, 0.55, 0.40),
    tree_line=(0.17, 0.09, 0.07), pages=(0.80, 0.69, 0.52), brass=(0.50, 0.43, 0.23), brass_dark=(0.30, 0.25, 0.13),
    red=(0.55, 0.20, 0.18), green=(0.33, 0.47, 0.27),
)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/grimoire"


def tree_image():
    """Тиснёное дерево с корнями на верхней доске: светлая заливка, тёмная обводка, рамка-тиснение и трещины."""
    T = P['tree']
    rnd = random.Random(T['seed'])
    cv = H.Canvas(P['tex'], COL['leather'], alpha=1.0)
    cv.mottle(0.16, 6, seed=3)
    strokes = []

    def grow(p, ang, ln, w, lvl, sign):
        pts = [p]
        q = p
        n = 4
        for k in range(n):
            a = ang + rnd.uniform(-0.25, 0.25)
            q = (q[0] + math.cos(a) * ln / n, q[1] + math.sin(a) * ln / n)
            pts.append(q)
        strokes.append((pts, (w, w * T['taper'])))
        if lvl <= 0:
            return
        kids = 2 if lvl > 1 else rnd.choice((2, 3))
        for i in range(kids):
            da = (i - (kids - 1) / 2) * P['tree']['spread'] * sign * 1.0 + rnd.uniform(-0.15, 0.15)
            grow(q, ang + da, ln * rnd.uniform(0.62, 0.78), w * T['taper'] * 1.05, lvl - 1, sign)

    trunk = [(0.5, 0.34), (0.485, 0.43), (0.505, 0.51), (0.5, 0.58)]
    strokes.append((trunk, (T['trunk'], T['trunk'] * 0.8)))
    for i in range(5):                       # крона вверх (+Y — к дальнему краю)
        a = math.pi / 2 + (i - 2) * 0.38
        grow(trunk[-1], a, T['crown'] * (0.8 if i in (0, 4) else 1.0), T['branch'], T['levels'] - 1, 1)
    for i in range(T['roots']):              # корни веером вниз и в стороны
        a = -math.pi / 2 + (i - (T['roots'] - 1) / 2) * (2 * T['root_fan'] / (T['roots'] - 1))
        grow((0.5, 0.36), a, T['root'] * (1.15 if abs(i - 3) == 3 else 1.0), T['branch'] * 0.8, 2, -1)
    # обводка, потом заливка, потом блик по оси
    for pts, (w0, w1) in strokes:
        cv.stroke(pts, (w0 / 2 + 0.007, w1 / 2 + 0.005), COL['tree_line'])
    for pts, (w0, w1) in strokes:
        cv.stroke(pts, (w0 / 2, w1 / 2), COL['tree'])
    for pts, (w0, w1) in strokes:
        if w0 > 0.008:
            cv.stroke([(x - w0 * 0.15, y + w0 * 0.1) for x, y in pts], (w0 * 0.14, w1 * 0.1), COL['tree_hi'], alpha=0.8)
    # рамка тиснения у края и трещины кожи
    m = 0.07
    rect = [(m, m), (1 - m, m), (1 - m, 1 - m), (m, 1 - m), (m, m)]
    cv.stroke(rect, 0.004, COL['leather_dark'], alpha=0.9)
    cv.stroke([(x + 0.006, y - 0.006) for x, y in rect], 0.0025, (0.48, 0.32, 0.26), alpha=0.6)
    for crack in ([(0.18, 0.0), (0.2, 0.05), (0.19, 0.09)], [(0.66, 0.0), (0.69, 0.04), (0.71, 0.06)],
                  [(1.0, 0.82), (0.95, 0.84), (0.92, 0.88)], [(0.0, 0.6), (0.04, 0.62)]):
        cv.stroke(crack, 0.003, COL['tree_line'], alpha=0.85)
    return cv.image("GR_TreeArt")


def build():
    sc = L.work_scene("Grimoire")
    col = sc.collection
    m_leather = H.mottled_material("GR_Leather", COL['leather'], amp=0.15, scale=16)
    m_dark = L.material("GR_LeatherDark", COL['leather_dark'])
    m_pages = H.page_material("GR_Pages", COL['pages'], line=(0.52, 0.42, 0.30), period=0.005)
    m_brass = H.mottled_material("GR_Brass", COL['brass'], amp=0.3, scale=60, rough=0.6)
    m_bdark = L.material("GR_BrassDark", COL['brass_dark'], rough=0.5)
    m_red = H.mottled_material("GR_Red", COL['red'], amp=0.12, scale=30)
    m_green = H.mottled_material("GR_Green", COL['green'], amp=0.12, scale=30)

    W, D, Hh, ct, ov = P['W'], P['D'], P['Hh'], P['cover'], P['over']
    x0 = -W / 2                                   # линия корешка
    # --- доски обложки: нижняя — простая, верхняя — с картинкой дерева ---
    art = tree_image()
    m_top = H.decal_material("GR_CoverArt", COL['leather'], art, (x0 + 0.02, -D / 2 + 0.004, W / 2 - 0.004, D / 2 - 0.004))
    bm = bmesh.new()
    L.add_cube(bm, (W, D, ct), (0, 0, ct / 2), 0)
    bot = L.new_object(col, "CoverBottom", bm, [m_leather])
    bm = bmesh.new()
    L.add_cube(bm, (W, D, ct), (0, 0, Hh - ct / 2), 0)
    top = L.new_object(col, "CoverTop", bm, [m_top])
    H.planar_uv(top, (0, 1))
    # --- корешок: сплюснутый цилиндр вдоль Y, тёмные бинты на концах ---
    bm = bmesh.new()
    rr = Hh / 2
    xs = x0 + rr * P['spine_sy'] - 0.006
    rot = Matrix.Rotation(math.pi / 2, 4, 'X')
    L.add_cyl(bm, rr, rr, D - 0.004, (0, 0, 0), seg=10, mi=0,
              matrix=Matrix.Translation((xs, 0, Hh / 2)) @ Matrix.Diagonal((P['spine_sy'], 1, 1, 1)) @ rot)
    for yb in (-D * 0.42, D * 0.42):
        L.add_cyl(bm, rr + 0.004, rr + 0.004, 0.012, (0, 0, 0), seg=10, mi=1,
                  matrix=Matrix.Translation((xs - 0.002, yb, Hh / 2)) @ Matrix.Diagonal((P['spine_sy'], 1, rr / (rr + 0.004), 1)) @ rot)
    spine = L.new_object(col, "Spine", bm, [m_leather, m_dark])
    # --- блок страниц: слегка неровные пачки ---
    bm = bmesh.new()
    px0, px1 = x0 + 0.01, W / 2 - ov
    py0, py1 = -D / 2 + ov, D / 2 - ov
    zb, zt = ct - 0.001, Hh - ct + 0.001
    nlay = 3
    for k in range(nlay):
        za = zb + (zt - zb) * k / nlay
        zz = zb + (zt - zb) * (k + 1) / nlay
        d = 0.0035 * (1 if k % 2 else -1)
        L.add_cube(bm, (px1 - px0 + d, py1 - py0 + d, zz - za + 0.001), ((px0 + px1) / 2 + d / 2, 0, (za + zz) / 2), 0)
    pages = L.new_object(col, "Pages", bm, [m_pages])

    # --- застёжка: пластина на верхней доске, перегиб через торец, язык с петлёй ---
    C = P['clasp']
    bm = bmesh.new()
    xe = W / 2
    yc = C['y']
    L.add_cube(bm, (C['plate'], C['w'], C['t']), (xe - C['plate'] / 2 + 0.004, yc, Hh + C['t'] / 2 - 0.001), 0)
    L.add_cyl(bm, C['t'] * 1.6, C['t'] * 1.6, C['w'], (0, 0, 0), seg=8, mi=0,
              matrix=Matrix.Translation((xe + 0.004, yc, Hh - 0.002)) @ rot)
    L.add_cube(bm, (C['t'], C['w'], C['drop']), (xe + 0.006, yc, Hh - C['drop'] / 2), 0)
    # язык-замок: брусок на торце страниц, петля
    L.add_cube(bm, (0.012, C['w'] * 0.78, 0.05), (xe + 0.004, yc, Hh * 0.42), 0)
    L.add_torus(bm, C['ring_R'], C['ring_r'], (xe + 0.016, yc, Hh * 0.5), seg=12, ring=6, mi=0,
                matrix=L.rot_matrix(ry=math.pi / 2) @ L.rot_matrix(rz=0))
    for dx, dy in ((-0.04, -0.013), (-0.04, 0.013)):
        L.add_blob(bm, (0.009, 0.009, 0.006), (xe + dx + 0.004 + 0.02, yc + dy, Hh + C['t']), 1, subdiv=1)
    clasp = L.new_object(col, "Clasp", bm, [m_brass, m_bdark])

    # --- закладки: из нижней части обреза к лицу, ложатся на пол; конец с вырезом «ласточкин хвост» ---
    bm = bmesh.new()
    yf = py0
    for x, ck, run, dx in P['ribbons']:
        zr = 0.035 + 0.01 * (x > 0)
        path = [Vector((x, yf + 0.02, zr)), Vector((x, yf - 0.004, zr)), Vector((x + 0.004, yf - 0.016, zr * 0.5)),
                Vector((x + 0.006, yf - 0.026, 0.004)), Vector((x + 0.01 + dx * 0.5, yf - 0.026 - run * 0.5, 0.0025)),
                Vector((x + 0.014 + dx, yf - 0.026 - run, 0.0025))]

        def notch(u, s):
            return (0, 0.006 * max(0.0, 1 - abs(s) * 2), 0) if u > 0.999 else (0, 0, 0)
        S.ribbon(bm, path, Vector((run, dx, 0)).normalized(), P['ribbon_w'], 0.0025, nw=2, mi=0 if ck == "red" else 1, offset_fn=notch)
    # короткая красная — на торце у застёжки
    path = [Vector((xe - 0.02 - ov, 0.07, Hh * 0.55)), Vector((xe + 0.002, 0.07, Hh * 0.55)), Vector((xe + 0.012, 0.072, Hh * 0.3)),
            Vector((xe + 0.016, 0.074, Hh * 0.12))]
    S.ribbon(bm, path, Vector((0, 1, 0)), P['ribbon_w'] * 0.8, 0.0025, nw=2, mi=0,
             offset_fn=lambda u, s: (0, 0, 0.006 * max(0.0, 1 - abs(s) * 2)) if u > 0.999 else (0, 0, 0))
    L.new_object(col, "Ribbons", bm, [m_red, m_green])

    for ob in (bot, top):
        L.bevel(ob, 0.009, 2)
    L.bevel(pages, 0.002, 1)
    L.bevel(clasp, 0.0015, 1).angle_limit = math.radians(50)
    return sc


sc = build()
H.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "Grimoire", P, (), CONCEPT_DIR, target=(0.0, -0.01, 0.05), dist=P['cam_dist'], views=P['views'],
                  height=P['cam_height'], version=P['version'], export=EXPORT, meta={"collider": "none", "sockets": {}})
print("RESULT", result)
