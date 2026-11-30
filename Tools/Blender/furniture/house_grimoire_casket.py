"""Ларец под гримуар (концепт: ArtSource/Generated/Props/grimoire_casket/concept.jpg). В Unity — «GrimoireCasket».

v4+: широкий и низкий (~0,50 × 0,30 × 0,30 м). Корпус из толстых грубых досок: перед/зад — доски во всю длину
(торцы досок видны на углах), торцы ящика — филёнка в раме из толстых брусков. Плоская крышка чуть нависает:
борт + три доски сверху. Щели между досками — не прорезями: доски вплотную, фаска + AO запекания дают тёмную линию.
Две железные полосы огибают крышку (скругление по фаске) и спускаются по переду/заду корпуса, вровень + 4 мм;
заклёпки — рисунком в текстуре полос. Уголки-накладки на верхних углах крышки.
Замок по центру переда: накладка-пластина (заклёпки рисунком), скоба-петля, дужка чистой дугой через петлю,
круглый корпус с полумесяцем (в текстуре). Руна на крышке — отдельный тонкий объект «Rune» → часть «Glow».
Мелкий предмет (< 0,5 м): весь контур тонкий.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
import house_parts_small as H  # noqa: E402

importlib.reload(L)
importlib.reload(H)
importlib.reload(S)

P = dict(
    LX=0.484, LY=0.284,               # корпус: длина X, глубина Y (крышка шире на 2·over)
    body_top=0.204,                   # верх корпуса (низ крышки)
    wall=0.035, planks=3,             # толщина досок перед/зад, число досок по высоте
    end=dict(stile=0.045, t=0.02, rail=0.04, inset=0.012),   # рама торца: ширина бруска, выступ, высота перекладины
    lid=dict(skirt=0.058, top=0.03, over=0.008, boards=3, side=0.03),
    lump=0.004,                       # «рубленость» досок (случайный сдвиг углов)
    bevel=0.006,
    band=dict(x=0.163, w=0.046, t=0.005, emb=0.001, r=0.007, spacing=0.052, bottom=0.004),
    corner=dict(a=0.026, h=0.07, t=0.004),
    lock=dict(plate=(0.06, 0.006, 0.056), plate_gap=0.0, staple_z=0.004,
              staple_R=0.011, staple_r=0.004,
              shackle_R=0.025, shackle_r=0.0055, leg=0.004,
              disc_r=0.052, disc_front=0.046, disc_t=0.024, seg=20),
    rune=dict(x=-0.03, y=0.008, w=0.0095, h=0.0025, up=0.001,
              strokes=[[(-0.019, -0.034), (-0.019, 0.034)],
                       [(-0.019, 0.034), (0.010, 0.033), (0.021, 0.022), (0.020, 0.010), (0.008, 0.002), (-0.019, 0.001)],
                       [(-0.004, 0.001), (0.024, -0.034)]],
              halo=0.095),
    tex=512, seed=7,
    ink_fine=0.006,
    cam_dist=1.35, cam_height=0.45, views=(-30, 25),
    version="v7",
)
COL = dict(
    wood=[(0.41, 0.30, 0.22), (0.34, 0.25, 0.19), (0.46, 0.35, 0.26)], wood_end=(0.34, 0.25, 0.19),
    iron=(0.31, 0.30, 0.31), corner=(0.22, 0.21, 0.22), iron_dark=(0.13, 0.12, 0.13), rivet_hi=(0.50, 0.49, 0.49),
    rune=(0.70, 0.92, 1.0), glow=(0.50, 0.78, 0.92), moon=(0.58, 0.60, 0.60),
)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/grimoire_casket"


# ------------------------------------------------------------------ картинки (рисуются кодом)
def rivet_tile():
    """Одна заклёпка по центру плитки; плитка повторяется вдоль полосы (u — поперёк, v — вдоль)."""
    cv = H.Canvas(64, COL['iron'], alpha=0.0)
    cv.disc((0.5, 0.5), 0.20, COL['iron_dark'])
    cv.disc((0.5, 0.5), 0.15, (0.36, 0.35, 0.35))
    cv.disc((0.45, 0.56), 0.07, COL['rivet_hi'])
    return cv.image("GC_RivetTile")


def plate_image():
    """Накладка замка: тёмная кромка и 4 заклёпки по углам. Холст: u — X мира, v — Z."""
    cv = H.Canvas(P['tex'] // 2, COL['iron'], alpha=1.0)
    cv.mottle(0.12, 6, seed=3)
    n = cv.n
    e = np.minimum(np.minimum(cv.U, 1 - cv.U), np.minimum(cv.V, 1 - cv.V))
    cv._blend(np.clip((0.07 - e) / 0.03, 0, 1), COL['iron_dark'], 0.85)
    for cu in (0.2, 0.8):
        for cvv in (0.2, 0.8):
            cv.disc((cu, cvv), 0.075, COL['iron_dark'])
            cv.disc((cu, cvv), 0.055, (0.36, 0.35, 0.35))
            cv.disc((cu - 0.015, cvv + 0.018), 0.025, COL['rivet_hi'])
    del n
    return cv.image("GC_Plate")


def moon_image():
    """Лицо замка: толстый обод, утопленное поле, выпуклый полумесяц с тенью. Холст: u — X мира, v — Z."""
    cv = H.Canvas(P['tex'], COL['iron'], alpha=1.0)
    cv.mottle(0.12, 7, seed=5)
    cv.ring((0.5, 0.5), 0.40, 0.035, COL['iron_dark'], alpha=0.9)        # кромка обода
    cv.disc((0.5, 0.5), 0.30, (0.24, 0.23, 0.24))                         # утопленное поле
    cv.ring((0.5, 0.5), 0.30, 0.03, COL['iron_dark'])
    m = H.Canvas(P['tex'], (0, 0, 0), alpha=0.0)

    def crescent(c, r, off):
        m.a[:] = 0
        m.disc(c, r, (1, 1, 1))
        m.disc((c[0] + off[0], c[1] + off[1]), r * 0.80, (0, 0, 0))
        return (m.a[..., 0] > 0.5).astype('float32') * m.a[..., 3]
    cv._blend(crescent((0.49, 0.49), 0.19, (0.08, 0.05)), COL['iron_dark'], 0.9)   # тень под рельефом
    cv._blend(crescent((0.50, 0.50), 0.19, (0.08, 0.05)), COL['moon'])
    cv._blend(crescent((0.505, 0.505), 0.17, (0.10, 0.065)), (0.72, 0.74, 0.74), 0.7)   # блик по кромке
    return cv.image("GC_Moon")


def halo_image():
    """Мягкое голубое свечение вокруг руны на доске крышки. Холст: u — Y мира, v — X."""
    cv = H.Canvas(P['tex'] // 2, COL['glow'], alpha=0.0)
    d = np.hypot(cv.U - 0.5, (cv.V - 0.5) * 0.8)
    a = np.exp(-(d / 0.28) ** 2) * 0.9
    cv.a[..., 3] = a.astype('float32')
    return cv.image("GC_Halo")


def tiled_iron(name, img):
    """Железо + картинка-плитка по «UVMap» с повтором (заклёпки на полосах)."""
    m = H.decal_material(name, COL['iron'], img, (0.0, 0.0, 1.0, 1.0), rough=0.6)
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image == img:
            n.extension = 'REPEAT'
    return m


# ------------------------------------------------------------------ геометрия
def strap(bm, uvl, pts, x0, w, t, emb, spacing, mi=0):
    """Полоса по пути pts [(y, z)] внутренней поверхности (касание с деревом); наружу — n = (−tz, ty).
    Сечение: ширина w по X, толщина t (утоплена в дерево на emb). UV лицевой грани: u — поперёк (0..1), v — длина/шаг."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    rows, svals, s = [], [], 0.0
    for i in range(n):
        tg = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        nr = Vector((-tg.y, tg.x))
        if i:
            s += (pts[i] - pts[i - 1]).length
        svals.append(s)
        a = pts[i] - nr * emb
        b = pts[i] + nr * (t - emb)
        row = [bm.verts.new((x0 + dx, p.x, p.y)) for p in (a, b) for dx in (-w / 2, w / 2)]
        rows.append(row)          # [in−, in+, out−, out+]
    faces = []

    def face(vs, uvs):
        f = bm.faces.new(vs)
        f.material_index = mi
        for lp, uv in zip(f.loops, uvs):
            lp[uvl].uv = uv
        faces.append(f)
    off = (-9.0, -9.0)
    for i in range(n - 1):
        r0, r1 = rows[i], rows[i + 1]
        v0, v1 = svals[i] / spacing, svals[i + 1] / spacing
        face((r0[2], r1[2], r1[3], r0[3]), ((0, v0), (0, v1), (1, v1), (1, v0)))      # лицо (наружу)
        face((r0[0], r0[1], r1[1], r1[0]), (off,) * 4)                                  # изнанка
        face((r0[0], r1[0], r1[2], r0[2]), (off,) * 4)                                  # кромки
        face((r0[1], r0[3], r1[3], r1[1]), (off,) * 4)
    face((rows[0][0], rows[0][2], rows[0][3], rows[0][1]), (off,) * 4)
    face((rows[-1][0], rows[-1][1], rows[-1][3], rows[-1][2]), (off,) * 4)
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def arc_corner(c, r, a0, a1, k=3):
    """Точки дуги скругления (y, z) с центром c, радиусом r от угла a0 до a1 (включительно)."""
    return [(c[0] + r * math.cos(a0 + (a1 - a0) * i / k), c[1] + r * math.sin(a0 + (a1 - a0) * i / k)) for i in range(k + 1)]


def set_uv(bm, uvl, verts, fn):
    for f in {f for v in verts for f in v.link_faces}:
        f.normal_update()                  # нормаль после поворота детали (иначе — старая)
        for lp in f.loops:
            lp[uvl].uv = fn(lp.vert.co, f)


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("GrimoireCasket")
    col = sc.collection
    m_woods = [L.material(f"GC_Wood{i}", c, tex="T_wood_beam.jpg", tex_mix=0.7) for i, c in enumerate(COL['wood'])]
    m_end = L.material("GC_WoodEnd", COL['wood_end'], tex="T_wood_beam.jpg", tex_mix=0.7)
    R = P['rune']
    hs = R['halo'] / 2
    m_lidart = H.decal_material("GC_LidHalo", COL['wood'][0], halo_image(), (R['y'] - hs, R['x'] - hs, R['y'] + hs, R['x'] + hs),
                                tex="T_wood_beam.jpg", tex_mix=0.7)
    m_band = tiled_iron("GC_IronBand", rivet_tile())
    K = P['lock']
    LX, LY, zb, wt = P['LX'], P['LY'], P['body_top'], P['wall']
    hx, hy = LX / 2, LY / 2
    pw, pd, ph = K['plate']
    zp = zb - K['plate_gap'] - ph / 2
    m_plate = H.decal_material("GC_Plate", COL['iron'], plate_image(), (-pw / 2, zp - ph / 2, pw / 2, zp + ph / 2), rough=0.6)
    yf = -hy                                   # лицо корпуса
    ypf = yf - pd                              # лицо накладки
    zst = zp - ph / 2 + K['staple_z']          # центр скобы-петли (у нижней кромки накладки)
    ysh = ypf - K['staple_R'] * 0.42           # плоскость дужки
    zap = zst - (K['staple_R'] - K['staple_r']) + K['shackle_r']   # верх дужки лежит на дне петли
    zc = zap - K['shackle_R']
    zd = zc - K['leg'] - K['disc_r'] * 0.9
    dr = K['disc_r'] * 1.02
    m_face = H.decal_material("GC_LockFace", COL['iron'], moon_image(), (-dr, zd - dr, dr, zd + dr), rough=0.6)
    m_iron = H.mottled_material("GC_Iron", COL['iron'], amp=0.15, scale=60, rough=0.6)
    m_corner = H.mottled_material("GC_IronCorner", COL['corner'], amp=0.15, scale=60, rough=0.6)
    m_rune = L.material("GC_Rune", COL['rune'], rough=0.4, emission=COL['rune'])

    wood = []
    lump = P['lump']

    def plank(name, size, loc, grain, mat=None, flat_top=False):
        bm = bmesh.new()
        vs = L.add_cube(bm, size, loc, 0)
        for v in vs:                                   # неровная, «рубленая» доска: углы гуляют поперёк волокон
            if grain != 0:
                v.co.x += rnd.uniform(-lump, lump) * 0.7
            if grain != 1:
                v.co.y += rnd.uniform(-lump, lump) * 0.35
            if grain != 2 and not flat_top:
                v.co.z += rnd.uniform(-lump, lump) * 0.5
        ob = L.new_object(col, name, bm, [mat or rnd.choice(m_woods)])
        wood.append((ob, grain))
        return ob

    # --- перед и зад: доски во всю длину (торцы досок видны на углах) ---
    nk = P['planks']
    phk = zb / nk
    for k in range(nk):
        zc_ = phk * (k + 0.5)
        for sy in (-1, 1):
            plank(f"Plank_F{sy}_{k}", (LX, wt, phk), (0, sy * (hy - wt / 2), zc_), 0, m_woods[(k + (sy > 0)) % 3])
    # --- торцы: филёнка (доски вдоль Y, утоплены) в раме из толстых брусков ---
    E = P['end']
    yi = hy - wt                                   # внутренняя грань перед/зад
    for sx in (-1, 1):
        xo = sx * hx
        xp = xo - sx * (E['t'] + E['inset'] / 2)
        for k in range(nk):
            plank(f"End_P{sx}_{k}", (E['inset'] + 0.01, 2 * yi, phk), (xp - sx * 0.005, 0, phk * (k + 0.5)), 1, m_woods[(k + 1) % 3])
        xs = xo - sx * E['t'] / 2
        for sy in (-1, 1):
            plank(f"End_S{sx}{sy}", (E['t'], E['stile'], zb), (xs, sy * (yi - E['stile'] / 2), zb / 2), 2, m_end)
        ry = 2 * yi - 2 * E['stile']
        plank(f"End_R{sx}_lo", (E['t'], ry, E['rail']), (xs, 0, E['rail'] / 2), 1, m_end)
        plank(f"End_R{sx}_hi", (E['t'], ry, E['rail']), (xs, 0, zb - E['rail'] / 2), 1, m_end)
    # --- крышка: борт + доски сверху, нависает на over ---
    Ld = P['lid']
    o, sk, tt, sd = Ld['over'], Ld['skirt'], Ld['top'], Ld['side']
    z0, z1 = zb, zb + sk
    zt = z1 + tt
    for sy in (-1, 1):
        plank(f"Lid_F{sy}", (LX + 2 * o, sd, sk), (0, sy * (hy + o - sd / 2), (z0 + z1) / 2), 0, m_woods[1])
    for sx in (-1, 1):
        plank(f"Lid_S{sx}", (sd, LY + 2 * o - 2 * sd, sk), (sx * (hx + o - sd / 2), 0, (z0 + z1) / 2), 1, m_end)
    nb = Ld['boards']
    bw = (LY + 2 * o) / nb
    for k in range(nb):
        yc = -(LY / 2 + o) + bw * (k + 0.5)
        mid = k == nb // 2
        plank(f"Lid_T{k}", (LX + 2 * o, bw, tt), (0, yc, (z1 + zt) / 2), 0, m_lidart if mid else m_woods[k % 3], flat_top=True)

    # --- руна: тонкая накладка вровень с крышкой + 1 мм (часть Glow) ---
    bm = bmesh.new()
    zr = zt + R['up'] - R['h'] / 2
    for st in R['strokes']:
        for (ax, ay), (bx, by) in zip(st, st[1:]):
            d = Vector((bx - ax, by - ay))
            L.add_cube(bm, (d.length + R['w'], R['w'], R['h']), (0, 0, 0), 0,
                       matrix=L.rot_matrix(rz=math.atan2(d.y, d.x), loc=(R['x'] + (ax + bx) / 2, R['y'] + (ay + by) / 2, zr)))
    L.new_object(col, "Rune", bm, [m_rune])

    # --- железо ---
    B, C = P['band'], P['corner']
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    r = B['r']
    for sx in (-1, 1):
        x = sx * B['x']
        # нижняя полоса корпуса: перед (снизу вверх) и зад (сверху вниз) — отдельные отрезки
        zb0, zb1 = B['bottom'], zb - 0.003
        strap(bm, uvl, [(yf, zb0), (yf, zb1)], x, B['w'], B['t'], B['emb'], B['spacing'])
        strap(bm, uvl, [(hy, zb1), (hy, zb0)], x, B['w'], B['t'], B['emb'], B['spacing'])
        # полоса крышки: перед борта → скругление → верх → скругление → зад
        yl = hy + o
        pts = [(-yl, z0 + 0.003)]
        pts += arc_corner((-yl + r, zt - r), r, math.pi, math.pi / 2)
        pts += arc_corner((yl - r, zt - r), r, math.pi / 2, 0)
        pts += [(yl, z0 + 0.003)]
        strap(bm, uvl, pts, x, B['w'], B['t'], B['emb'], B['spacing'])
    # уголки на вертикальных рёбрах крышки: L из двух пластин (перед/зад + бок), по высоте борта
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * (hx + o), sy * (LY / 2 + o)
            a, h, t = C['a'], C['h'], C['t']
            zc0 = z0 + 0.004 + h / 2
            L.add_cube(bm, (a, t, h), (cx - sx * a / 2, cy + sy * (t / 2 - 0.001), zc0), 4)
            L.add_cube(bm, (t, a, h), (cx + sx * (t / 2 - 0.001), cy - sy * a / 2, zc0), 4)
    # накладка замка
    vs = L.add_cube(bm, (pw, pd + 0.001, ph), (0, yf - pd / 2 + 0.0005, zp), 1)
    set_uv(bm, uvl, vs, lambda co, f: (co.x, co.z) if f.normal.y < -0.5 else (-9.0, -9.0))
    # скоба-петля: полукольцо в плоскости YZ, выступает вперёд из накладки
    Rs = K['staple_R']
    S.tube(bm, [(0, ypf + 0.002 - Rs * math.sin(a), zst + Rs * math.cos(a)) for a in [math.pi * i / 6 for i in range(7)]],
           K['staple_r'], sides=6, mi=3)
    # дужка: одна непрерывная трубка — ножка, чистая полудуга через петлю, ножка (в корпус замка)
    Rh, zl = K['shackle_R'], zd + K['disc_r'] * 0.6
    arc = [(-Rh * math.cos(math.pi * i / 8), ysh, zc + Rh * math.sin(math.pi * i / 8)) for i in range(9)]
    S.tube(bm, [(-Rh, ysh, zl)] + arc + [(Rh, ysh, zl)], K['shackle_r'], sides=8, mi=3)
    # корпус замка: толстый диск, ось вдоль Y, лицо чуть меньше спинки
    ydc = ysh
    vs = L.add_cyl(bm, K['disc_r'], K['disc_front'], K['disc_t'], (0, 0, 0), seg=K['seg'], mi=2,
                   matrix=Matrix.Translation((0, ydc, zd)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    set_uv(bm, uvl, vs, lambda co, f: (co.x, co.z) if f.normal.y < -0.5 else (-9.0, -9.0))
    L.new_object(col, "Iron", bm, [m_band, m_plate, m_face, m_iron, m_corner])

    for ob, grain in wood:
        L.box_uv(ob, grain=grain)
        L.bevel(ob, P['bevel'], 1)
    return sc, zt


sc, ZT = build()
H.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "GrimoireCasket", P, (), CONCEPT_DIR, target=(0.0, 0, 0.14), dist=P['cam_dist'], views=P['views'],
                  height=P['cam_height'], version=P['version'], export=EXPORT, meta={"collider": "box"},
                  glow_prefixes=("Rune",))
H.clean_versions(CONCEPT_DIR, P['version'])
print("RESULT", result)
