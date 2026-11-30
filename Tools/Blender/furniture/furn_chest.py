"""Сундук (концепт: Concepts/Furniture/furn_chest.jpg, папка ArtSource: furn_chest). В Unity — «Chest_Stump».

Деревянный сундук: угловые стойки с расширением к ножкам, филёнки из досок, полукруглая крышка из клёпок,
две толстые железные ленты по шву, железные дуги на крышке, большой навесной замок,
выцветшая роспись (бирюзовые листья, охристые солнца), сверху — сложенная холстина. Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

importlib.reload(L)

P = dict(
    L=0.9, D=0.56,                       # длина (X) и глубина (Y) корпуса по стойкам
    post=0.075, post_flare=0.022,        # сечение угловой стойки и вынос ножки наружу
    body_top=0.27,                       # верх стоек (дальше — железные ленты)
    panel_t=0.03, panel_inset=0.012,     # толщина досок филёнки и их отступ за стойки
    rail=(0.025, 0.085),                 # нижняя царга: от и до по высоте
    planks=3,
    band_low=(0.245, 0.297, 0.016),      # нижняя лента: z от, z до, вынос за стойки
    band_up=(0.297, 0.352, 0.024),       # верхняя лента (на крышке) — чуть крупнее
    lid_zc=0.335, lid_ry=0.27, lid_rz=0.265, lid_t=0.035, staves=6,   # крышка: ось дуги, полуоси снаружи
    strap_w=0.085, strap_t=0.024, strap_in=0.012,                    # железные дуги: ширина, толщина, отступ от торца
    lock_z=0.12, lock_size=(0.19, 0.06, 0.17),
    cloth_x=(-0.22, 0.30), cloth_s=(0.85, 2.75), cloth_fold=0.04,
    seed=11,
    ink=0.05, ink_fine=0.012,
)
WOOD = (0.86, 0.56, 0.24)
WOOD_END = (0.80, 0.50, 0.22)
IRON = (0.27, 0.25, 0.24)
TEAL = (0.40, 0.58, 0.55)
OCHRE = (0.86, 0.62, 0.25)
CLOTH = (0.86, 0.80, 0.66)
MOSS = (0.52, 0.55, 0.30)
HOLE = (0.05, 0.04, 0.04)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/furn_chest"


# ---------------------------------------------------------------- свои помощники (furn_lib не трогаем)
def _place(p, center, matrix):
    v = Vector(p)
    if matrix is not None:
        v = matrix @ v
    return v + Vector(center)


def ring_prism(bm, ry, rz, zc, t, x0, x1, s0, s1, seg, mi=0, s_list=None, mi_list=None):
    """Полоса эллиптического кольца (снаружи полуоси ry, rz; толщина t внутрь) вдоль X.
    s — угол: 0 сзади (+Y), π/2 сверху, π спереди (−Y). s_list/mi_list — свои углы и материал каждого участка
    (щели между клёпками — тёмным материалом в той же сетке, без отдельного контура)."""
    ss = s_list or [s0 + (s1 - s0) * i / seg for i in range(seg + 1)]
    seg = len(ss) - 1
    rows = []
    for s in ss:
        c, sn = math.cos(s), math.sin(s)
        row = []
        for r1, r2 in ((ry - t, rz - t), (ry, rz)):
            for x in (x0, x1):
                row.append(bm.verts.new((x, r1 * c, zc + r2 * sn)))
        rows.append(row)          # [in_x0, in_x1, out_x0, out_x1]
    faces = []
    for i in range(seg):
        a, b = rows[i], rows[i + 1]
        fo = bm.faces.new((a[2], b[2], b[3], a[3]))
        fo.material_index = mi_list[i] if mi_list else mi
        fs = [bm.faces.new((a[0], a[1], b[1], b[0])), bm.faces.new((a[0], b[0], b[2], a[2])), bm.faces.new((a[1], a[3], b[3], b[1]))]
        for f in fs:
            f.material_index = mi
        faces += [fo] + fs
    for r in (rows[0], rows[-1]):
        f = bm.faces.new((r[0], r[2], r[3], r[1]))
        f.material_index = mi
        faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def half_disc(bm, ry, rz, zc, x0, x1, seg, mi=0):
    """Торец крышки: полуэллипс в плоскости YZ толщиной x0..x1."""
    rows = []
    for i in range(seg + 1):
        s = math.pi * i / seg
        rows.append([bm.verts.new((x, ry * math.cos(s), zc + rz * math.sin(s))) for x in (x0, x1)])
    faces = [bm.faces.new([r[0] for r in rows]), bm.faces.new([r[1] for r in reversed(rows)])]
    for i in range(seg):
        a, b = rows[i], rows[i + 1]
        faces.append(bm.faces.new((a[0], a[1], b[1], b[0])))
    faces.append(bm.faces.new((rows[-1][0], rows[-1][1], rows[0][1], rows[0][0])))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def flat_poly(bm, pts, matrix, thick, mi=0):
    """Плоская выпуклая фигура (роспись, лист) в локальной XY, толщина по локальной Z; matrix ставит на место."""
    lo = [bm.verts.new(matrix @ Vector((x, y, 0.0))) for x, y in pts]
    hi = [bm.verts.new(matrix @ Vector((x, y, thick))) for x, y in pts]
    faces = [bm.faces.new(hi), bm.faces.new(list(reversed(lo)))]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        faces.append(bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def leaf_pts(ln, w, n=8):
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((ln * (t - 0.5), w / 2 * math.sin(math.pi * t) ** 0.8))
    for i in range(n - 1, 0, -1):
        t = i / n
        pts.append((ln * (t - 0.5), -w / 2 * math.sin(math.pi * t) ** 0.8))
    return pts


def circle_pts(r, n=14, a0=0.0, a1=2 * math.pi, closed=True):
    m = n if closed else n + 1
    return [(r * math.cos(a0 + (a1 - a0) * i / n), r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(m)]


def rbox(bm, size, center=(0, 0, 0), mi=0, matrix=None, p=3.0, n=2, jitter=0.0, rnd=None):
    """Скруглённый брусок (куб-сфера с p-нормой): p≈2.5 — галька, p≈5 — почти брус."""
    vmap = {}

    def V(i, j, k):
        key = (i, j, k)
        if key not in vmap:
            c = [2 * i / n - 1, 2 * j / n - 1, 2 * k / n - 1]
            nn = sum(abs(x) ** p for x in c) ** (1 / p)
            c = [x / nn for x in c]
            if jitter and rnd:
                c = [x * (1 + rnd.uniform(-jitter, jitter)) for x in c]
            vmap[key] = bm.verts.new(_place((c[0] * size[0] / 2, c[1] * size[1] / 2, c[2] * size[2] / 2), center, matrix))
        return vmap[key]
    faces = []
    for ax in range(3):
        for side in (0, n):
            for u in range(n):
                for w in range(n):
                    def idx(a, b):
                        k = [0, 0, 0]
                        o = [i for i in range(3) if i != ax]
                        k[ax] = side
                        k[o[0]] = a
                        k[o[1]] = b
                        return V(*k)
                    faces.append(bm.faces.new((idx(u, w), idx(u + 1, w), idx(u + 1, w + 1), idx(u, w + 1))))
    for f in faces:
        f.material_index = mi
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def sheet(bm, f, nu, nv, thick, mi=0):
    """Ткань: поверхность f(u, v) → (точка, нормаль), с толщиной (замкнутая)."""
    top, bot = [], []
    for j in range(nv + 1):
        rt, rb = [], []
        for i in range(nu + 1):
            p, nrm = f(i / nu, j / nv)
            rt.append(bm.verts.new(p + nrm * thick / 2))
            rb.append(bm.verts.new(p - nrm * thick / 2))
        top.append(rt)
        bot.append(rb)
    faces = []
    for j in range(nv):
        for i in range(nu):
            faces.append(bm.faces.new((top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i])))
            faces.append(bm.faces.new((bot[j][i], bot[j + 1][i], bot[j + 1][i + 1], bot[j][i + 1])))
    edge = [(0, i) for i in range(nu)] + [(j, nu) for j in range(nv)] + [(nv, i) for i in range(nu, 0, -1)] + [(j, 0) for j in range(nv, 0, -1)]
    ring_t = [top[j][i] for j, i in edge]
    ring_b = [bot[j][i] for j, i in edge]
    for k in range(len(ring_t)):
        k2 = (k + 1) % len(ring_t)
        faces.append(bm.faces.new((ring_t[k], ring_b[k], ring_b[k2], ring_t[k2])))
    for fc in faces:
        fc.material_index = mi
        fc.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def rect_ring(bm, bx, by, t, z0, z1, mi=0):
    """Замкнутая прямоугольная рамка (железная лента вокруг корпуса): одно тело — контур не торчит «плавниками»."""
    def ring(hx_, hy_, z):
        return [bm.verts.new(c) for c in ((-hx_, -hy_, z), (hx_, -hy_, z), (hx_, hy_, z), (-hx_, hy_, z))]
    ob, ot = ring(bx, by, z0), ring(bx, by, z1)
    ib, it = ring(bx - t, by - t, z0), ring(bx - t, by - t, z1)
    faces = []
    for i in range(4):
        j = (i + 1) % 4
        faces += [bm.faces.new((ob[i], ob[j], ot[j], ot[i])), bm.faces.new((ib[j], ib[i], it[i], it[j])),
                  bm.faces.new((ot[i], ot[j], it[j], it[i])), bm.faces.new((ob[j], ob[i], ib[i], ib[j]))]
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def face_matrix(origin, x_axis, up, normal):
    m = Matrix((x_axis, up, normal)).transposed().to_4x4()
    m.translation = Vector(origin)
    return m


# ---------------------------------------------------------------- сундук
def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("ChestStump")
    col = sc.collection
    m_wood = L.material("CH_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_end = L.material("CH_WoodEnd", WOOD_END, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_iron = L.material("CH_Iron", IRON, rough=0.7)
    m_teal = L.material("CH_Teal", TEAL)
    m_ochre = L.material("CH_Ochre", OCHRE)
    m_cloth = L.material("CH_Cloth", CLOTH, rough=0.95)
    m_moss = L.material("CH_Moss", MOSS)
    m_hole = L.material("CH_Hole", HOLE)
    m_seam = L.material("CH_Seam", (0.33, 0.19, 0.09))
    wood = []

    Ln, D, pt = P['L'], P['D'], P['post']
    hx, hy = Ln / 2, D / 2
    zb = P['body_top']

    # --- угловые стойки: ножки расширяются наружу книзу ---
    for sx in (-1, 1):
        for sy in (-1, 1):
            def warp(co, size, sx=sx, sy=sy):
                t = (co.z + size[2] / 2) / size[2]
                k = P["post_flare"] * max(0.0, 1 - t) ** 2.2
                if co.x * sx > 0:
                    co.x += sx * k
                if co.y * sy > 0:
                    co.y += sy * k * 0.6
                return co
            wood.append(L.board(col, f"Post_{sx}{sy}", (pt, pt, zb), (sx * (hx - pt / 2), sy * (hy - pt / 2), zb / 2), m_wood,
                                cuts=(0, 0, 4), warp=warp))

    # --- филёнки из досок между стойками (спереди/сзади — вдоль X, по бокам — вдоль Y) ---
    r0, r1 = P['rail']
    ptk, ins = P['panel_t'], P['panel_inset']
    z_lo, z_hi = r1, P['band_low'][0] + 0.01
    ph = (z_hi - z_lo) / P['planks']
    for sy in (-1, 1):
        y = sy * (hy - ins - ptk / 2)
        for k in range(P['planks']):
            wood.append(L.board(col, f"Panel_F{sy}_{k}", (2 * (hx - pt) + 0.01, ptk, ph - 0.004), (0, y, z_lo + ph * (k + 0.5)), m_wood,
                                rot=(0, math.radians(rnd.uniform(-0.6, 0.6)), 0)))
        wood.append(L.board(col, f"Rail_F{sy}", (2 * (hx - pt) + 0.01, pt * 0.8, r1 - r0), (0, sy * (hy - pt * 0.4), (r0 + r1) / 2), m_wood,
                            cuts=(4, 0, 0)))
    for sx in (-1, 1):
        x = sx * (hx - ins - ptk / 2)
        for k in range(P['planks']):
            wood.append(L.board(col, f"Panel_S{sx}_{k}", (ptk, 2 * (hy - pt) + 0.01, ph - 0.004), (x, 0, z_lo + ph * (k + 0.5)), m_wood))
        wood.append(L.board(col, f"Rail_S{sx}", (pt * 0.8, 2 * (hy - pt) + 0.01, r1 - r0), (sx * (hx - pt * 0.4), 0, (r0 + r1) / 2), m_wood))
    wood.append(L.board(col, "Panel_Bottom", (2 * hx - 0.04, 2 * hy - 0.04, 0.025), (0, 0, r0 + 0.0125), m_wood))
    # скрытый короб внутри: только ради толстого внешнего контура корпуса (выпуклое тело — без «плавников»)
    cx_, cy_ = hx - P['ink'] + 0.008, hy - P['ink'] + 0.008
    core = L.board(col, "Core", (2 * cx_, 2 * cy_, P['band_up'][1] - 0.06), (0, 0, 0.03 + (P['band_up'][1] - 0.06) / 2), m_seam)

    # --- две железные ленты по шву крышки ---
    iron = []
    for nm, (za, zz, out) in (("Band_Low", P['band_low']), ("Band_Up", P['band_up'])):
        bm = bmesh.new()
        rect_ring(bm, hx + out, hy + out, 0.045, za, zz)
        iron.append(L.new_object(col, nm, bm, [m_iron]))

    # --- крышка: клёпки по дуге, торцы-полуэллипсы ---
    zc, ry, rz, lt = P['lid_zc'], P['lid_ry'], P['lid_rz'], P['lid_t']
    bm = bmesh.new()
    n = P['staves']
    gap = 0.012
    ss, mis = [0.0], []
    for k in range(n):
        a, b = math.pi * k / n, math.pi * (k + 1) / n
        for i in range(1, 4):
            ss.append(a + (b - a) * i / 4 - (gap if i == 3 and k < n - 1 else 0) * 0)
            mis.append(0)
        ss.append(b)
        mis.append(0)
        if k < n - 1:          # щель между клёпками: узкий участок тёмного материала
            ss[-1] = b - gap
            ss.append(b)
            mis.append(1)
    ring_prism(bm, ry, rz, zc, lt, -hx + 0.004, hx - 0.004, 0, math.pi, 1, 0, s_list=ss, mi_list=mis)
    lid = L.new_object(col, "Lid_Staves", bm, [m_wood, m_seam])
    wood.append(lid)
    bm = bmesh.new()
    for sx in (-1, 1):
        x0, x1 = sorted((sx * (hx - 0.045), sx * (hx - 0.001)))
        half_disc(bm, ry - 0.006, rz - 0.006, zc, x0, x1, 16, 0)
    ends = L.new_object(col, "Lid_Ends", bm, [m_end])
    wood.append(ends)
    bm = bmesh.new()
    for sx in (-1, 1):
        xa = sx * (hx - P['strap_in'])
        xb = sx * (hx - P['strap_in'] - P['strap_w'])
        ring_prism(bm, ry + P['strap_t'], rz + P['strap_t'], zc, P['strap_t'] + 0.01, min(xa, xb), max(xa, xb), 0, math.pi, 18, 0)
    straps = L.new_object(col, "Strap", bm, [m_iron])
    iron.append(straps)

    # --- замок: накладка с заклёпками, скоба, навесной замок со скважиной ---
    bm = bmesh.new()
    yf = -(hy + P['band_up'][2])
    L.add_cube(bm, (0.16, 0.016, 0.105), (0, yf - 0.008, 0.31), 0)
    for x in (-0.058, 0.058):
        for z in (0.282, 0.34):
            L.add_blob(bm, (0.016, 0.008, 0.016), (x, yf - 0.016, z), 0)
    L.add_torus(bm, 0.028, 0.01, (0, yf - 0.03, 0.258), seg=12, ring=5, mi=0, matrix=L.rot_matrix(ry=math.pi / 2))
    lw, ld, lh = P['lock_size']
    lz = P['lock_z']
    ly = yf - 0.045
    L.add_torus(bm, 0.052, 0.016, (0, ly, lz + lh * 0.38), seg=12, ring=6, mi=0, matrix=L.rot_matrix(rx=math.pi / 2), arc=math.pi)
    rbox(bm, (lw, ld, lh), (0, ly, lz), 0, p=3.2)
    for x in (-0.065, 0.065):
        for z in (lz - 0.058, lz + 0.058):
            L.add_blob(bm, (0.013, 0.006, 0.013), (x, ly - ld / 2 + 0.004, z), 0)
    fm = face_matrix((0, ly - ld / 2 + 0.002, lz + 0.005), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)))
    flat_poly(bm, circle_pts(0.02, 10), fm, 0.004, 1)
    flat_poly(bm, [(-0.011, -0.058), (0.011, -0.058), (0.006, 0), (-0.006, 0)], fm, 0.004, 1)
    lock = L.new_object(col, "Lock", bm, [m_iron, m_hole])
    for poly in lock.data.polygons:
        poly.use_smooth = False

    # --- роспись: листья, солнца, треугольники ---
    bm = bmesh.new()
    front = lambda x, z, a=0.0: face_matrix((x, -(hy - ins) - 0.001, z), Vector((math.cos(a), 0, math.sin(a))),
                                            Vector((-math.sin(a), 0, math.cos(a))), Vector((0, -1, 0)))
    for x, z, ln, w, a in ((-0.24, 0.12, 0.16, 0.07, 0.6), (-0.15, 0.2, 0.07, 0.03, 0.2), (0.27, 0.15, 0.17, 0.075, 2.2),
                           (0.30, 0.215, 0.07, 0.03, 0.9)):
        flat_poly(bm, leaf_pts(ln, w), front(x, z, a), 0.003, 0)
    for x, z, a in ((-0.12, 0.1, 0.3), (0.1, 0.09, 2.0), (-0.32, 0.2, 1.2), (0.17, 0.2, 4.0), (-0.05, 0.215, 3.0)):
        flat_poly(bm, [(-0.02, -0.013), (0.02, -0.013), (0, 0.022)], front(x, z, a), 0.003, 1)
    # солнце на боковой филёнке
    for sx in (-1, 1):
        xs = sx * (hx - ins) + sx * 0.001
        for (cy, cz, r) in ((0.0, 0.16, 0.055),):
            fm = face_matrix((xs, cy, cz), Vector((0, -sx, 0)), Vector((0, 0, 1)), Vector((sx, 0, 0)))
            flat_poly(bm, circle_pts(r, 14), fm, 0.003, 1)
            for k in range(6):
                a = k * math.pi / 3 + 0.3
                rm = fm @ L.rot_matrix(rz=a)
                flat_poly(bm, [(r + 0.014, -0.02), (r + 0.014, 0.02), (r + 0.055, 0)], rm, 0.003, 1)
            for cy2, a in ((-0.17, 1.2), (0.17, 1.9)):
                flat_poly(bm, leaf_pts(0.1, 0.045), face_matrix((xs, cy2, 0.15), Vector((0, -sx * math.cos(a), math.sin(a))),
                                                              Vector((0, sx * math.sin(a), math.cos(a))), Vector((sx, 0, 0))), 0.003, 0)
    # торцы крышки: бирюзовое поле с восходящим солнцем
        xe = sx * (hx - 0.001) + sx * 0.0005
        fm = face_matrix((xe, 0, zc + 0.012), Vector((0, -sx, 0)), Vector((0, 0, 1)), Vector((sx, 0, 0)))
        flat_poly(bm, [(ry * 0.78 * math.cos(math.pi * i / 14), rz * 0.74 * math.sin(math.pi * i / 14)) for i in range(15)], fm, 0.002, 0)
        flat_poly(bm, circle_pts(0.075, 12, 0, math.pi, closed=False), fm @ L.rot_matrix(loc=(0, 0, 0.002)), 0.003, 1)
        for k in range(5):
            a = math.pi * (k + 0.5) / 5
            flat_poly(bm, [(0.09, -0.016), (0.09, 0.016), (0.14, 0)], fm @ L.rot_matrix(rz=a, loc=(0, 0, 0.002)), 0.003, 1)
    # листья и бирюзовый круг на крышке
    for x, s, ln, w, a in ((-0.3, 2.25, 0.13, 0.055, 0.4), (0.37, 2.05, 0.12, 0.05, -0.8), (0.05, 2.45, 0.14, 0.09, 0.0)):
        c, sn = math.cos(s), math.sin(s)
        pnt = Vector((x, ry * c, zc + rz * sn))
        nrm = Vector((0, rz * c, ry * sn)).normalized()
        up = Vector((0, ry * sn, -rz * c)).normalized()
        xa = Vector((1, 0, 0))
        fm = face_matrix(pnt + nrm * 0.0005, xa * math.cos(a) + up * math.sin(a), -xa * math.sin(a) + up * math.cos(a), nrm)
        flat_poly(bm, leaf_pts(ln, w) if w < 0.08 else circle_pts(0.06, 12), fm, 0.003, 0)
    # мох у ножек и на крышке
    for x, y, z, ln in ((hx - 0.03, -hy - 0.003, 0.08, 0.13), (-hx + 0.035, -hy - 0.003, 0.05, 0.08)):
        fm = face_matrix((x, y, z), Vector((0, 0, 1)), Vector((-1, 0, 0)), Vector((0, -1, 0)))
        flat_poly(bm, leaf_pts(ln, 0.035, 6), fm, 0.004, 2)
    paint = L.new_object(col, "Paint", bm, [m_teal, m_ochre, m_moss])

    # --- холстина, переброшенная через крышку ---
    x0, x1 = P['cloth_x']
    s0, s1 = P['cloth_s']

    def cloth(u, v):
        x = x0 + (x1 - x0) * u
        s = s0 + (s1 - s0) * v
        c, sn = math.cos(s), math.sin(s)
        nrm = Vector((0, rz * c, ry * sn)).normalized()
        p = Vector((x, ry * c, zc + rz * sn))
        fold = P['cloth_fold'] * v ** 1.1 * (0.5 + 0.5 * math.sin(u * 11.0 + v * 2.0)) + 0.012 * math.sin(u * 23 + 1.0) * v
        lump = 0.05 * math.exp(-((u - 0.3) / 0.2) ** 2 - ((v - 0.45) / 0.22) ** 2)
        p = p + nrm * (0.012 + fold + lump)
        if v > 0.97:
            p.z += 0.012 * math.sin(u * 23.0)        # рваный край
        if u < 0.03 or u > 0.97:
            p.x += 0.008 * math.sin(v * 17.0)
        p.x += 0.02 * v * v * math.sin(u * 3.0)
        return p, nrm
    bm = bmesh.new()
    sheet(bm, cloth, 22, 18, 0.007, 0)

    def cloth2(u, v):                              # второй (подогнутый) слой поверх — холстина сложена
        p, nrm = cloth(0.08 + 0.78 * u, 0.05 + 0.62 * v)
        return p + nrm * (0.018 + 0.012 * math.sin(u * 7.0)), nrm
    sheet(bm, cloth2, 16, 12, 0.007, 0)
    L.new_object(col, "Cloth", bm, [m_cloth])

    for ob in wood:
        if ob.name.startswith("Lid_Staves"):
            L.box_uv(ob, grain=0, offset=(rnd.random(), rnd.random()))
            continue
        grain = 2 if ob.name.startswith("Post") else (1 if ob.name.startswith("Panel_S") or ob.name.startswith("Rail_S") else 0)
        L.box_uv(ob, grain=grain, offset=(rnd.random(), rnd.random()))
        if not ob.name.startswith("Lid"):
            L.bevel(ob, 0.006, 1)
    for ob in iron:
        L.bevel(ob, 0.005, 1)
    return sc


sc = build()
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Core", "Lid_Staves")   # толстый контур — только выпуклые внешние тела; стойки, ленты, дуги — тонкий
result = L.finish(sc, "Chest_Stump", P, FRAME, CONCEPT_DIR, target=(0.0, 0, 0.29), dist=2.25, views=(-30, 30), height=0.32,
                  version="v1", export=EXPORT, meta={"collider": "box", "sockets": {}})
import bpy  # noqa: E402
L.set_ink([o for o in sc.collection.all_objects if o.type == 'MESH'], False)
dg = bpy.context.evaluated_depsgraph_get()
tris = sum(sum(len(p.vertices) - 2 for p in o.evaluated_get(dg).to_mesh().polygons) for o in sc.collection.all_objects if o.type == 'MESH')
print("RESULT", result, "TRIS", tris)
