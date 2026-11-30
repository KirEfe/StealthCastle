"""Ручной фонарь. Концепт: Concepts/Furniture/lantern_hand.jpg (папка ArtSource: lantern_hand).

Старый шестигранный фонарь: массивная тёмная железная рама, кольцо-ручка сверху, тёплые светящиеся стёкла,
толстая свеча внутри, вырезанное солнце на куполе, пучок трав, привязанный к ручке.
Стёкла непрозрачные (тёплый янтарь) — свеча сквозь них «видна» как роспись-силуэт на каждом стекле.
Ручной предмет: начало координат префаба — хват (верх кольца), Flame — кончик фитиля свечи внутри, коллайдера нет.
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
    scale=1.08,                              # общий масштаб (размеры ниже — по пропорциям концепта)
    base=dict(r=0.081, h=0.026),             # цоколь (радиус по углам шестигранника)
    body=dict(r_bot=0.077, r_top=0.083, z1=0.175, post=0.013),   # рама со стёклами: низ/верх, толщина стоек
    glass_in=0.006,                          # стекло утоплено внутрь рамы
    eave=dict(r=0.092, h=0.026),             # карниз над стёклами
    dome=dict(h=0.040, r_top=0.030),         # шестигранный купол
    cap=dict(r=0.030, h=0.011), neck=dict(r=0.0125, h=0.021),
    ring=dict(R=0.034, r=0.0075, sink=0.005),   # кольцо-ручка (радиус оси, толщина, насколько заходит в шейку)
    candle=dict(r=0.024, h=0.07, decal_w=0.019),
    wick_h=0.012,
    sun=dict(zf=0.45, r=0.0095, ray_in=0.0128, ray_out=0.0205, rays=8),    # zf — доля высоты купола
    herbs=dict(stems=5, leaves=6, leaf_n=6, leaf=0.02, leaf_w=0.13, stem_len=(0.13, 0.16), seed=9),
    glass_glow=0.5,                          # сила свечения стекла в предпросмотре (в игре — цвет атласа)
    ink_fine=0.006,
    cam_dist=0.85, cam_height=0.12, views=(-5, 30),
    version="v5",
)
COL = dict(
    iron=(0.27, 0.22, 0.19), iron_dark=(0.12, 0.10, 0.09), glass=(1.0, 0.74, 0.36), wax=(0.99, 0.88, 0.64), wax_line=(0.62, 0.40, 0.20),
    flame=(1.0, 0.93, 0.62), sun=(0.52, 0.37, 0.23), herb=(0.42, 0.55, 0.26), sage=(0.42, 0.60, 0.55),
    twine=(0.80, 0.70, 0.52), stem=(0.36, 0.42, 0.22), herb_dark=(0.17, 0.25, 0.12), wick=(0.13, 0.10, 0.09),
)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/lantern_hand"
HEX0 = 0.0      # углы шестигранника: 0°, 60°… → грань смотрит в −Y (лицо)


def lathe(bm, prof, seg, mi=0, smooth=True, a0=0.0):
    """Тело вращения вокруг Z: prof — [(r, z)] снизу вверх, r = 0 — полюс; seg = 6 — шестигранник."""
    rings = []
    for r, z in prof:
        if r <= 1e-7:
            rings.append([bm.verts.new((0, 0, z))])
            continue
        rings.append([bm.verts.new((r * math.cos(a0 + 2 * math.pi * i / seg), r * math.sin(a0 + 2 * math.pi * i / seg), z))
                      for i in range(seg)])
    faces = []
    for A, B in zip(rings, rings[1:]):
        if len(A) == 1 and len(B) == 1:
            continue
        for i in range(seg):
            j = (i + 1) % seg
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


def ellipsoid(bm, size, center, matrix=None, seg=4, rows=1, mi=0):
    """Вытянутое по X тельце (листик): size = (длина, ширина по Y, толщина по Z)."""
    lx, lw, lt = size
    prof = [(0.0, -lx / 2)] + [(math.sin(math.pi * k / (rows + 1)) ** 0.8, -lx / 2 + lx * k / (rows + 1)) for k in range(1, rows + 1)]
    prof.append((0.0, lx / 2))
    vs = lathe(bm, prof, seg, mi)
    for v in vs:
        x, y, z = v.co
        co = Vector((z, x * lw / 2, y * lt / 2))
        if matrix is not None:
            co = matrix @ co
        v.co = co + Vector(center)
    return vs


def decal_poly(bm, pts, place, mi, border_mi=None, border=0.0012, lift=0.0006):
    """Плоская наклейка-многоугольник (веер от центра), place(u, z, lift) → точка на поверхности. Своего контура нет."""
    cu = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    vc = bm.verts.new(place(cu, cz, lift))
    ring = [bm.verts.new(place(u, z, lift)) for u, z in pts]
    n = len(pts)
    for i in range(n):
        bm.faces.new((vc, ring[i], ring[(i + 1) % n])).material_index = mi
    if border_mi is not None:
        br = []
        for u, z in pts:
            du, dz = u - cu, z - cz
            d = math.hypot(du, dz) or 1.0
            br.append(bm.verts.new(place(u + du / d * border, z + dz / d * border, lift)))
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((ring[i], br[i], br[j], ring[j])).material_index = border_mi


def face_out(bm, faces):
    """Односторонние наклейки — лицом наружу от оси фонаря."""
    flip = []
    for f in faces:
        f.normal_update()
        cc = f.calc_center_median()
        if f.normal.x * cc.x + f.normal.y * cc.y < 0:
            flip.append(f)
    if flip:
        bmesh.ops.reverse_faces(bm, faces=flip)


def interp(prof, z):
    """Радиус профиля на высоте z (линейно)."""
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        if z0 <= z <= z1 and z1 > z0:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return prof[-1][0]


def build():
    rnd = random.Random(P['herbs']['seed'])
    sc = L.work_scene("LanternHand")
    col = sc.collection
    m_iron = L.material("LH_Iron", COL['iron'], rough=0.6)
    m_dark = L.material("LH_IronDark", COL['iron_dark'], rough=0.8)
    m_glass = L.material("LH_Glass", COL['glass'], rough=0.25, emission=COL['glass'])
    m_glass.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = P['glass_glow']
    m_wax = L.material("LH_Wax", COL['wax'], rough=0.6)
    m_wline = L.material("LH_WaxLine", COL['wax_line'])
    m_flame = L.material("LH_Flame", COL['flame'], emission=COL['flame'])
    m_flame.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.0
    m_sun = L.material("LH_Sun", COL['sun'])
    m_wick = L.material("LH_Wick", COL['wick'])
    m_herb = L.material("LH_Herb", COL['herb'])
    m_sage = L.material("LH_Sage", COL['sage'])
    m_twine = L.material("LH_Twine", COL['twine'])
    m_stem = L.material("LH_Stem", COL['stem'])
    m_hdark = L.material("LH_HerbDark", COL['herb_dark'])
    m_wglow = L.material("LH_WaxGlow", COL['wax'], emission=COL['wax'])
    m_wglow.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = P['glass_glow']
    c30 = math.cos(math.pi / 6)

    B, Bo, E, D = P['base'], P['body'], P['eave'], P['dome']
    z0, z1 = B['h'], Bo['z1']
    # ---------------- железо: цоколь, рама, карниз, купол, крышка, шейка, кольцо ----------------
    bm = bmesh.new()
    rb = B['r']
    lathe(bm, [(0, 0), (rb - 0.004, 0), (rb, 0.004), (rb, B['h'] * 0.42), (rb - 0.005, B['h'] * 0.52), (rb - 0.006, B['h']),
               (0, B['h'])], 6, 0, smooth=False)
    # нижняя и верхняя обвязка рамы
    lathe(bm, [(0, z0 - 0.002), (Bo['r_bot'] + 0.003, z0 - 0.002), (Bo['r_bot'] + 0.003, z0 + 0.013), (0, z0 + 0.013)], 6, 0, smooth=False)
    lathe(bm, [(0, z1 - 0.014), (Bo['r_top'] + 0.003, z1 - 0.014), (Bo['r_top'] + 0.003, z1), (0, z1)], 6, 0, smooth=False)
    # стойки по углам (чуть расходятся кверху)
    pz0, pz1 = z0 + 0.01, z1 - 0.01
    dr = Bo['r_top'] - Bo['r_bot']
    tilt = math.atan2(dr, pz1 - pz0)
    for k in range(6):
        a = HEX0 + k * math.pi / 3
        rm = (Bo['r_bot'] + Bo['r_top']) / 2
        m = Matrix.Translation((rm * math.cos(a), rm * math.sin(a), (pz0 + pz1) / 2)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'Y')
        L.add_cube(bm, (Bo['post'] * 1.1, Bo['post'], pz1 - pz0 + 0.004), (0, 0, 0), 0, m)
    # карниз
    re = E['r']
    ze = z1 + E['h']
    lathe(bm, [(0, z1), (re - 0.006, z1), (re, z1 + 0.006), (re, ze - 0.007), (re - 0.006, ze), (0, ze)], 6, 0, smooth=False)
    # купол
    rd0 = re - 0.008
    zt = ze + D['h']
    dome = [(rd0, ze)]
    for k in range(1, 6):
        t = k / 6
        dome.append((D['r_top'] + (rd0 - D['r_top']) * math.cos(t * math.pi / 2) ** 0.9, ze + D['h'] * math.sin(t * math.pi / 2) ** 1.2))
    dome.append((D['r_top'], zt))
    lathe(bm, [(0, ze)] + dome + [(0, zt)], 6, 0, smooth=True)
    # крышка, шейка, кольцо
    C, N, R = P['cap'], P['neck'], P['ring']
    lathe(bm, [(0, zt - 0.002), (C['r'], zt - 0.002), (C['r'], zt + C['h'] * 0.6), (C['r'] - 0.004, zt + C['h']), (0, zt + C['h'])], 12, 0)
    zn = zt + C['h']
    lathe(bm, [(0, zn - 0.002), (N['r'], zn - 0.002), (N['r'] * 0.9, zn + N['h'] * 0.75), (N['r'] * 0.6, zn + N['h']), (0, zn + N['h'] + 0.002)], 10, 0)
    zr = zn + N['h'] + R['R'] - R['sink']
    L.add_torus(bm, R['R'], R['r'], (0, 0, zr), seg=20, ring=8, mi=0, matrix=L.rot_matrix(rx=math.pi / 2))
    iron = L.new_object(col, "Iron", bm, [m_iron, m_dark])

    # ---------------- стёкла и свеча-силуэт на них ----------------
    bm = bmesh.new()
    gi = P['glass_in']
    gprof = [(0, z0 + 0.008), (Bo['r_bot'] - gi, z0 + 0.008), (Bo['r_top'] - gi, z1 - 0.008), (0, z1 - 0.008)]
    lathe(bm, gprof, 6, 0, smooth=False)
    side = [(Bo['r_bot'] - gi, z0 + 0.008), (Bo['r_top'] - gi, z1 - 0.008)]
    Cd = P['candle']
    zc0, zc1 = z0 + 0.006, z0 + 0.006 + Cd['h']
    cw = Cd['decal_w']
    # силуэт свечи: оплывший верх, два потёка, лужица у основания; пламя-капля над ним
    wax = [(-cw * 1.35, zc0 + 0.004), (-cw, zc0 + 0.01), (-cw, zc1 - 0.008), (-cw * 0.7, zc1 - 0.002), (-cw * 0.2, zc1 - 0.006),
           (cw * 0.4, zc1), (cw, zc1 - 0.004), (cw * 1.02, zc1 - 0.03), (cw * 1.1, zc1 - 0.036), (cw, zc1 - 0.04), (cw, zc0 + 0.01),
           (cw * 1.4, zc0 + 0.003)]
    flame = [(0, zc1 + 0.032), (0.004, zc1 + 0.018), (0.005, zc1 + 0.010), (0.0025, zc1 + 0.004), (-0.0025, zc1 + 0.004),
             (-0.005, zc1 + 0.010), (-0.004, zc1 + 0.018)]
    for k in range(6):
        fa = HEX0 + math.pi / 6 + k * math.pi / 3          # центр грани
        d = Vector((math.cos(fa), math.sin(fa), 0))
        t = Vector((-math.sin(fa), math.cos(fa), 0))

        def place(u, z, lift, d=d, t=t):
            return d * (interp(side, z) * c30 + lift) + t * u + Vector((0, 0, z))
        decal_poly(bm, wax, place, 1, 4, 0.0011)
        decal_poly(bm, flame, place, 2, None, lift=0.0008)
        decal_poly(bm, [(-0.0008, zc1 - 0.004), (0.0008, zc1 - 0.004), (0.0008, zc1 + 0.006), (-0.0008, zc1 + 0.006)], place, 3,
                   lift=0.0009)
    face_out(bm, [f for f in bm.faces if f.material_index > 0])
    glass = L.new_object(col, "Glass", bm, [m_glass, m_wglow, m_flame, m_wick, m_wline])

    # ---------------- свеча внутри (настоящая: на ней точка огня) ----------------
    bm = bmesh.new()
    lathe(bm, [(0, zc0), (Cd['r'], zc0), (Cd['r'], zc1 - 0.004), (Cd['r'] * 0.8, zc1), (0, zc1 - 0.003)], 12, 0)
    L.add_cyl(bm, 0.0022, 0.0018, P['wick_h'] + 0.004, (0, 0, zc1 - 0.003 + (P['wick_h'] + 0.004) / 2), seg=6, mi=1)
    L.new_object(col, "Candle", bm, [m_wax, m_wick])
    flame_pt = (0, 0, zc1 - 0.003 + P['wick_h'] + 0.004 - 0.002)

    # ---------------- солнце на лицевой грани купола: наклейки по профилю грани ----------------
    bm = bmesh.new()
    S = P['sun']
    dprof = [(r * c30, z) for r, z in dome]

    def on_dome(u, z, lift):
        return Vector((u, -(interp(dprof, z) + lift), z))
    n = 16
    S = dict(S, z=ze + D['h'] * S['zf'])
    disc = [(math.cos(2 * math.pi * i / n) * S['r'], S['z'] + math.sin(2 * math.pi * i / n) * S['r'] * 0.85) for i in range(n)]
    decal_poly(bm, disc, on_dome, 0, 1, 0.0013)
    for k in range(S['rays']):
        a = 2 * math.pi * k / S['rays'] + math.pi / 8
        ca, sa = math.cos(a), math.sin(a)
        w = 0.0042
        tri = [(ca * S['ray_in'] - sa * w, S['z'] + (sa * S['ray_in'] + ca * w) * 0.85),
               (ca * S['ray_out'], S['z'] + sa * S['ray_out'] * 0.85),
               (ca * S['ray_in'] + sa * w, S['z'] + (sa * S['ray_in'] - ca * w) * 0.85)]
        decal_poly(bm, tri, on_dome, 0, 1, 0.0011)
    face_out(bm, bm.faces[:])
    sun = L.new_object(col, "Sun", bm, [m_sun, m_dark])

    # ---------------- пучок трав на кольце: перевязка, стебли, листики ----------------
    bm = bmesh.new()
    H = P['herbs']
    a_tie = math.radians(-35)                      # точка привязки на кольце (справа-снизу)
    tie = Vector((R['R'] * math.cos(a_tie), -0.001, zr + R['R'] * math.sin(a_tie)))
    for k in range(3):                             # витки бечёвки вокруг кольца и пучка
        L.add_torus(bm, R['r'] + 0.0035, 0.0018, tie + Vector((0.0, 0, 0)), seg=10, ring=4, mi=2,
                    matrix=L.rot_matrix(rx=0, ry=math.radians(-55), rz=0) @ L.rot_matrix(rz=0.0) @ Matrix.Translation((0, 0, (k - 1) * 0.004)))
    tips = []
    for s in range(H['stems']):
        ang = math.radians(-58 + s * 6 + rnd.uniform(-2, 2))
        ln = rnd.uniform(*H['stem_len'])
        tips.append((ang, ln, rnd.uniform(-0.012, 0.004)))
    # Листья и стебли — плоские односторонние «карточки» лицом вперёд (−Y): у тонких тел контур Outline3D
    # (толщина 1–2 см) превращал пучок в чёрный ёж; кайма темнее — нарисованный контур, как на травяной свече.
    def card(pts, mi, border_mi=None, border=0.0011):
        cc = sum(pts, Vector()) / len(pts)
        vc = bm.verts.new(cc)
        ring = [bm.verts.new(p) for p in pts]
        n = len(pts)
        fs = [bm.faces.new((vc, ring[i], ring[(i + 1) % n])) for i in range(n)]
        for f in fs:
            f.material_index = mi
        if border_mi is not None:
            br = [bm.verts.new(cc + (p - cc) * (1 + border / max((p - cc).length, 1e-6))) for p in pts]
            for i in range(n):
                f = bm.faces.new((ring[i], br[i], br[(i + 1) % n], ring[(i + 1) % n]))
                f.material_index = border_mi
                fs.append(f)
        return fs
    cards = []
    for s, (ang, ln, dy) in enumerate(tips):
        p0 = tie + Vector((0.002, -0.006 - 0.0015 * s, -0.004))
        dirv = Vector((math.cos(ang), 0, math.sin(ang)))
        perp = Vector((dirv.z, 0, -dirv.x))
        w = 0.0016
        cards += card([p0 + perp * w, p0 + dirv * ln + perp * w * 0.5, p0 + dirv * ln - perp * w * 0.5, p0 - perp * w], 3)
        mi = 1 if s in (1, 4) else 0
        for i in range(H['leaves']):
            t = 0.3 + 0.7 * i / (H['leaves'] - 1)
            c = p0 + dirv * ln * t + Vector((0, -0.0004, 0))
            sz = H['leaf'] * (1.1 - 0.45 * t)
            for sd in (-1, 1):
                lv = (perp * sd * 0.7 + dirv * 0.7).normalized()
                lp = Vector((lv.z, 0, -lv.x))
                outline = []
                for k in range(H['leaf_n']):
                    th = 2 * math.pi * k / H['leaf_n']
                    x = (math.cos(th) + 1) / 2 * sz
                    wd = sz * H['leaf_w'] * math.sin(th) * (1 + 0.3 * math.cos(th))
                    outline.append(c + lv * x + lp * wd)
                cards += card(outline, mi, 4)
            cards += card([c + dirv * sz * 0.9 + perp * 0.002 * j for j in (0,)] + [c + dirv * (sz * 0.2) + perp * 0.003,
                                                                                    c + dirv * (sz * 0.2) - perp * 0.003], mi, 4)                 if i == H['leaves'] - 1 else []
    for dx, dz in ((0.026, 0.016), (0.03, 0.002)):     # свободные концы бечёвки — тоже карточки
        q0 = tie + Vector((0.004, -0.009, 0.002))
        dv = Vector((dx, 0, dz))
        pv = Vector((dz, 0, -dx)).normalized() * 0.0013
        cards += card([q0 + pv, q0 + dv + pv * 1.4, q0 + dv * 1.08, q0 + dv - pv * 1.2, q0 - pv], 2)
    for f in cards:
        f.normal_update()
    bmesh.ops.reverse_faces(bm, faces=[f for f in cards if f.normal.y > 0])
    herbs = L.new_object(col, "Herbs", bm, [m_herb, m_sage, m_twine, m_stem, m_hdark])
    for p in herbs.data.polygons:
        p.use_smooth = False
    grip = Vector((0, 0, zr + R['R']))
    k = P['scale']
    for ob in sc.collection.all_objects:
        if ob.type == 'MESH':
            ob.data.transform(Matrix.Scale(k, 4))
    return sc, tuple(grip * k), tuple(Vector(flame_pt) * k), (iron, glass, sun)


def tri_count(sc):
    return sum(len(p.vertices) - 2 for o in sc.collection.all_objects if o.type == 'MESH' for p in o.data.polygons)


sc, grip, flame, _ = build()
print("TRIS", tri_count(sc))
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "LanternHand", P, (), CONCEPT_DIR, target=(0, 0, 0.17 * P['scale']), dist=P['cam_dist'], views=P['views'],
                  height=P['cam_height'], version=P['version'], export=EXPORT, origin=grip,
                  meta={"collider": "none", "sockets": {"Flame": flame, "Grip": grip}})
print("RESULT", result)
