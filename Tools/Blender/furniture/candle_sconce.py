"""Настенный подсвечник-бра. Концепт: Concepts/Furniture/candle_sconce.jpg (папка ArtSource: candle_sconce).

Резная деревянная ветка: задняя доска в форме листа (на ней — расписной зелёный лист и резная кайма),
из неё выходит изогнутый рукав-ветка с бирюзовой полосой, внизу закручивается завитком; на стойке — чаша,
в ней толстая оплывшая свеча с длинными потёками (часть стекает через край чаши).
Настенный предмет: задняя доска прилегает к стене по +Y, начало координат — центр доски на стене, Flame — кончик фитиля.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402

import furn_lib as L  # noqa: E402

importlib.reload(L)

P = dict(
    plate_t=0.022,                            # толщина задней доски
    # контур доски (правая половина, сверху вниз; x, z от центра доски): лист сверху, «ушки», нижняя часть
    plate=[(0.0, 0.139), (0.024, 0.112), (0.037, 0.083), (0.040, 0.060), (0.035, 0.044), (0.041, 0.040), (0.057, 0.060),
           (0.059, 0.032), (0.053, -0.020), (0.047, -0.080), (0.040, -0.115), (0.025, -0.135), (0.0, -0.142)],
    leaf=dict(z0=0.040, z1=0.130, w=0.034),   # расписной лист на доске
    # рукав-ветка: ось в плоскости YZ (y — от стены наружу, отрицательный), радиус по длине
    arm=[(-0.004, 0.0), (-0.050, -0.018), (-0.090, -0.065), (-0.115, -0.135), (-0.135, -0.190), (-0.170, -0.225),
         (-0.215, -0.228), (-0.248, -0.205), (-0.256, -0.172), (-0.240, -0.152), (-0.219, -0.158), (-0.214, -0.178),
         (-0.226, -0.186)],
    arm_r=(0.042, 0.012), arm_flat=1.3, arm_sub=2,      # радиус у доски → у кончика завитка; ширина по X / толщина
    arm_seg=12,
    candle_y=-0.180,                          # ось свечи от стены
    cup=dict(r=0.078, z=-0.128, h=0.048),    # чаша: радиус, низ, высота
    stem_r=(0.036, 0.025, 0.040),            # стойка чаши: низ, середина, верх
    candle=dict(r=0.051, h=0.225),
    drips=8, cup_drips=2, seed=6,
    drip_face=-140, drip_spread=170,          # потёки собраны на видимой стороне (угол вокруг оси свечи, ° от +X)
    wick_h=0.016,
    ink_fine=0.006,
    cam_dist=1.15, cam_height=0.22, views=(-55, -32),
    version="v5",
)
COL = dict(wood=(0.92, 0.64, 0.28), groove=(0.42, 0.25, 0.11), teal=(0.30, 0.54, 0.54), leaf=(0.44, 0.54, 0.24),
           leaf_dark=(0.22, 0.28, 0.12), wax=(0.95, 0.84, 0.68), drip=(1.0, 0.95, 0.85), wick=(0.13, 0.10, 0.09))
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/candle_sconce"


def lathe(bm, prof, seg, mi=0, smooth=True, center=(0, 0)):
    """Тело вращения вокруг вертикали через center=(x, y): prof — [(r, z)], r = 0 — полюс."""
    cx, cy = center
    rings = []
    for r, z in prof:
        if r <= 1e-7:
            rings.append([bm.verts.new((cx, cy, z))])
            continue
        rings.append([bm.verts.new((cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg), z))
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


def drip(bm, center, R, a, z_top, ln, w, mi=0, seg=6):
    """Потёк по боку тела вращения (ось в center): R — радиус или функция R(z); струйка с круглой каплей на конце."""
    rb, rs = w * 0.6, w * 0.42
    ln = max(ln, rb * 1.6)
    prof = [(0.0, -ln - rb), (rb * 0.72, -ln - rb * 0.7), (rb, -ln), (rb * 0.8, -ln + rb * 0.75), (rs, -ln + rb * 1.5)]
    if ln > rb * 2.6:
        prof.append((rs * 1.02, -ln * 0.45))
    prof += [(rs * 1.1, 0.0), (rs * 0.75, rs * 0.55), (0.0, rs * 0.75)]
    vs = lathe(bm, prof, seg, mi)
    c, s = math.cos(a), math.sin(a)
    for v in vs:
        x, y, z = v.co
        r = (R(z_top + z) if callable(R) else R) + x * 0.7 + w * 0.05
        v.co = Vector((center[0] + r * c - y * s, center[1] + r * s + y * c, z_top + z))
    return vs


def catmull(pts, sub=3):
    """Гладкая кривая через точки (Catmull-Rom)."""
    P_ = [Vector(pts[0]) * 2 - Vector(pts[1])] + [Vector(p) for p in pts] + [Vector(pts[-1]) * 2 - Vector(pts[-2])]
    out = []
    for i in range(1, len(P_) - 2):
        p0, p1, p2, p3 = P_[i - 1], P_[i], P_[i + 1], P_[i + 2]
        for k in range(sub):
            t = k / sub
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(Vector(pts[-1]))
    return out


def sweep(bm, path_yz, r0, r1, seg, flat, band_mi):
    """Труба вдоль кривой в плоскости YZ (x = 0), сечение — эллипс (по X шире в flat раз). band_mi(j) — материал полосы j."""
    pts = [Vector((0.0, p.x, p.y)) for p in catmull(path_yz, P['arm_sub'])]
    n = len(pts)
    X = Vector((1, 0, 0))
    rings = []
    for i, c in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        nn = t.cross(X).normalized()
        u = i / (n - 1)
        r = r0 + (r1 - r0) * u ** 0.8
        rings.append([bm.verts.new(c + X * (math.cos(2 * math.pi * j / seg) * r * flat) + nn * (math.sin(2 * math.pi * j / seg) * r))
                      for j in range(seg)])
    faces = []
    for A, B in zip(rings, rings[1:]):
        for j in range(seg):
            k = (j + 1) % seg
            f = bm.faces.new((A[j], A[k], B[k], B[j]))
            f.material_index = band_mi(j)
            f.smooth = True
            faces.append(f)
    for ring, c in ((rings[0], pts[0]), (rings[-1], pts[-1])):
        vc = bm.verts.new(c)
        for j in range(seg):
            f = bm.faces.new((vc, ring[j], ring[(j + 1) % seg]))
            f.material_index = band_mi(j)
            f.smooth = True
            faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("CandleSconce")
    col = sc.collection
    m_wood = L.material("CS_Wood", COL['wood'], tex="T_wood_beam.jpg", tex_mix=0.6)
    m_groove = L.material("CS_Groove", COL['groove'])
    m_teal = L.material("CS_Teal", COL['teal'])
    m_leaf = L.material("CS_Leaf", COL['leaf'])
    m_ldark = L.material("CS_LeafDark", COL['leaf_dark'])
    m_wax = L.material("CS_Wax", COL['wax'], rough=0.55)
    m_wick = L.material("CS_Wick", COL['wick'])
    m_drip = L.material("CS_Drip", COL['drip'], rough=0.4)     # потёки чуть светлее тела — читаются без теней
    T = P['plate_t']

    # ---------------- задняя доска: контур-лист, выдавлен от стены (y = 0) на T ----------------
    half = P['plate']
    outline = half + [(-x, z) for x, z in reversed(half[1:-1])]
    bm = bmesh.new()
    front = [bm.verts.new((x, -T, z)) for x, z in outline]
    back = [bm.verts.new((x, 0.0, z)) for x, z in outline]
    n = len(outline)
    caps = [bm.faces.new(front), bm.faces.new(list(reversed(back)))]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=caps, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    plate = L.new_object(col, "Plate", bm, [m_wood])
    L.box_uv(plate, grain=2, offset=(rnd.random(), rnd.random()))
    L.bevel(plate, 0.004, 2)

    # ---------------- роспись на доске (плоские наклейки лицом в −Y): лист с жилками, резная кайма ----------------
    bm = bmesh.new()
    yl = -T - 0.0006

    def poly(pts, mi, border_mi=None, border=0.0016, lift=0.0):
        cu = sum(p[0] for p in pts) / len(pts)
        cz = sum(p[1] for p in pts) / len(pts)
        vc = bm.verts.new((cu, yl - lift, cz))
        ring = [bm.verts.new((u, yl - lift, z)) for u, z in pts]
        k = len(pts)
        for i in range(k):
            bm.faces.new((vc, ring[i], ring[(i + 1) % k])).material_index = mi
        if border_mi is not None:
            br = []
            for u, z in pts:
                d = math.hypot(u - cu, z - cz) or 1.0
                br.append(bm.verts.new((u + (u - cu) / d * border, yl - lift, z + (z - cz) / d * border)))
            for i in range(k):
                j = (i + 1) % k
                bm.faces.new((ring[i], br[i], br[j], ring[j])).material_index = border_mi

    def line(p0, p1, w, mi, lift=0.0002):
        du, dz = p1[0] - p0[0], p1[1] - p0[1]
        d = math.hypot(du, dz) or 1.0
        nu, nz = -dz / d * w / 2, du / d * w / 2
        vs = [bm.verts.new((p0[0] + nu, yl - lift, p0[1] + nz)), bm.verts.new((p1[0] + nu, yl - lift, p1[1] + nz)),
              bm.verts.new((p1[0] - nu, yl - lift, p1[1] - nz)), bm.verts.new((p0[0] - nu, yl - lift, p0[1] - nz))]
        bm.faces.new(vs).material_index = mi
    Lf = P['leaf']
    zc = (Lf['z0'] + Lf['z1']) / 2
    hl = (Lf['z1'] - Lf['z0']) / 2
    leaf = []
    for i in range(16):
        th = 2 * math.pi * i / 16
        leaf.append((Lf['w'] / 2 * math.sin(th) * (1 + 0.25 * -math.cos(th)) * 0.95, zc - hl * math.cos(th)))
    poly([(u, z) for u, z in leaf], 0, 1, 0.0018)
    line((0, Lf['z0'] + 0.004), (0, Lf['z1'] - 0.008), 0.0018, 1)
    for k in range(4):                                     # жилки ёлочкой
        z = Lf['z0'] + 0.018 + k * 0.018
        for sd in (-1, 1):
            line((0, z), (sd * Lf['w'] * 0.3, z + 0.014), 0.0012, 1)
    # резная кайма по контуру нижней части доски (тёмная бороздка, отступ от края)
    inset = [(x * 0.82, z * 0.9 - 0.004) for x, z in half[6:]]
    for p0, p1 in zip(inset, inset[1:]):
        line(p0, p1, 0.0024, 2)
        line((-p0[0], p0[1]), (-p1[0], p1[1]), 0.0024, 2)
    for f in bm.faces:
        f.normal_update()
    bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.y > 0])     # лицом от стены
    paint =L.new_object(col, "PlatePaint", bm, [m_leaf, m_ldark, m_groove])
    for f in paint.data.polygons:
        f.use_smooth = False

    # ---------------- рукав-ветка с бирюзовой полосой и резными бороздками ----------------
    seg = P['arm_seg']

    def band_mi(j):
        # j — номер грани по окружности: 0 — +X, seg/2 — −X; полосы по бокам (видны с обеих сторон)
        a = (j + 0.5) / seg * 2 * math.pi
        side = abs(math.cos(a))
        if side > 0.8 and math.sin(a) < 0:
            return 2          # бирюзовая полоса — по нижнему краю боков
        if side > 0.8:
            return 1          # тёмная бороздка выше
        return 0
    bm = bmesh.new()
    sweep(bm, P['arm'], P['arm_r'][0], P['arm_r'][1], seg, P['arm_flat'], band_mi)
    arm = L.new_object(col, "Arm", bm, [m_wood, m_groove, m_teal])
    L.box_uv(arm, grain=2, offset=(rnd.random(), rnd.random()))

    # ---------------- стойка и чаша ----------------
    yc = P['candle_y']
    C = P['cup']
    arm_pts = catmull(P['arm'])
    z_arm = min((abs(p.x - yc), p.y) for p in arm_pts)[1]      # высота оси рукава под свечой
    sr = P['stem_r']
    bm = bmesh.new()
    z0 = z_arm
    lathe(bm, [(0, z0 - 0.01), (sr[0], z0 - 0.01), (sr[0] * 0.9, z0 + 0.02), (sr[1], (z0 + C['z']) / 2), (sr[1] * 1.1, C['z'] - 0.012),
               (sr[2], C['z']), (0, C['z'])], 12, 0, center=(0, yc))
    r, z1 = C['r'], C['z'] + C['h']
    lathe(bm, [(0, C['z'] - 0.004), (r * 0.5, C['z'] - 0.004), (r * 0.85, C['z'] + C['h'] * 0.3), (r, C['z'] + C['h'] * 0.75),
               (r * 0.99, z1), (r * 0.9, z1 + 0.002), (r * 0.82, z1 - 0.004), (r * 0.5, z1 - 0.008), (0, z1 - 0.008)], 22, 0,
          center=(0, yc))
    cup = L.new_object(col, "Cup", bm, [m_wood])
    L.box_uv(cup, grain=2, offset=(rnd.random(), rnd.random()))

    # ---------------- свеча: оплывший верх, длинные потёки, лужица, потёки через край чаши ----------------
    Cd = P['candle']
    R, h = Cd['r'], Cd['h']
    zb = z1 - 0.008
    zt = zb + h
    bm = bmesh.new()
    vs = lathe(bm, [(0, zb), (R, zb), (R, zb + h * 0.5), (R * 1.01, zt - 0.012), (R * 0.97, zt - 0.002), (R * 0.88, zt + 0.004),
                    (R * 0.78, zt - 0.004), (R * 0.4, zt - 0.011), (0, zt - 0.012)], 20, 0, center=(0, yc))
    for v in vs:                               # неровный, оплывший верх
        if v.co.z > zt - 0.015:
            a = math.atan2(v.co.y - yc, v.co.x)
            v.co.z += 0.006 * math.sin(2 * a + 1.0) + 0.003 * math.sin(5 * a)
    for k in range(P['drips']):
        a = math.radians(P['drip_face']) + (k / (P['drips'] - 1) - 0.5) * math.radians(P['drip_spread']) + rnd.uniform(-0.12, 0.12)
        ztop = zt - 0.004 + 0.006 * math.sin(2 * a + 1.0)
        drip(bm, (0, yc), R, a, ztop, rnd.uniform(0.05, 0.17), rnd.uniform(0.024, 0.032), 2)
    L.add_blob(bm, (R * 2.5, R * 2.5, 0.016), (0, yc, zb + 0.005), 0, subdiv=1)        # лужица воска в чаше
    # через край чаши: по её боку и дальше по стойке вниз (радиус поверхности по высоте)
    cup_prof = [(sr[1] * 1.1, C['z'] - 0.012), (sr[2], C['z']), (r * 0.5, C['z'] - 0.004 + 0.0001), (r * 0.85, C['z'] + C['h'] * 0.3),
                (r, C['z'] + C['h'] * 0.75), (r * 0.99, z1)]

    def surf(z):
        if z < C['z'] - 0.012:
            return sr[1] * 1.05
        pts = sorted(cup_prof, key=lambda p: p[1])
        for (r0, z0_), (r1_, z1_) in zip(pts, pts[1:]):
            if z0_ <= z <= z1_:
                return r0 + (r1_ - r0) * (z - z0_) / max(z1_ - z0_, 1e-6)
        return r * 0.99
    for a, ln in ((math.radians(-175), 0.05), (math.radians(-120), 0.14))[:P['cup_drips']]:
        drip(bm, (0, yc), surf, a, z1 + 0.004, ln, 0.02, 2)
    L.add_cyl(bm, 0.0028, 0.0023, P['wick_h'] + 0.006, (0, yc, zt - 0.012 + (P['wick_h'] + 0.006) / 2), seg=6, mi=1)
    for f in bm.faces:
        f.smooth = f.material_index != 1
    L.new_object(col, "Candle", bm, [m_wax, m_wick, m_drip])
    flame = (0, yc, zt - 0.012 + P['wick_h'] + 0.006)
    return sc, flame


def tri_count(sc):
    return sum(len(p.vertices) - 2 for o in sc.collection.all_objects if o.type == 'MESH' for p in o.data.polygons)


sc, flame = build()
print("TRIS", tri_count(sc), "(без фасок доски)")
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "CandleSconce", P, (), CONCEPT_DIR, target=(0, -0.12, -0.06), dist=P['cam_dist'], views=P['views'],
                  height=P['cam_height'], version=P['version'], export=EXPORT, origin=(0, 0, 0),
                  meta={"collider": "none", "sockets": {"Flame": flame}})
print("RESULT", result)
