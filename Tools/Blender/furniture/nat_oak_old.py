"""Старый дуб-ориентир на моховом холме (концепт: ArtSource/Generated/Props/oak_old/concept.jpg), замена OakOld_Hunyuan.

Холм (мох пятнами по земле), корни по склону, толстый перекрученный ствол с дуплом у земли, семь толстых сучьев
и крона из комков-«облаков» с просветами (видно ветви). На двух нижних сучьях — повязанные ленты (охра; красная
и бежевая) и подвески-обереги. Толстый контур — ствол со жгутами и толстые сучья; холм, корни, крона, ленты,
тонкие ветки и мох — тонкий. Габарит старой модели 8,02 × 7,22 × 7,99 м; капсула r 0,9 по стволу над холмом.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import nat_parts_trees as T  # noqa: E402
from mathutils import Vector  # noqa: E402

importlib.reload(L)
importlib.reload(T)

P = dict(
    hill=(2.5, 2.25, 1.0),                  # полуоси холма X, Y и высота
    trunk_xy=(0.0, 0.15),
    # ствол: (z, радиус) — расширен у холма (корневая шейка), над холмом ≈ 0,9 (капсула)
    trunk=((0.5, 1.3), (1.05, 0.95), (1.9, 0.72), (2.7, 0.68), (3.45, 0.85), (4.0, 0.6)),
    trunk_ridges=6, trunk_ridge_amp=0.13, trunk_twist=0.55,
    strands=3, strand_r=0.26, strand_turns=0.55, strand_top=3.75,   # жгуты-«мышцы», обвивающие ствол
    hollow=(0.05, 1.5, 0.30, 0.52),                # дупло спереди: x, z центра, полуширина, полувысота
    # толстые сучья (Frame): контрольные точки, радиус у ствола и на конце; концы прячутся в комках кроны
    limbs=(
        (((-0.5, 0.1, 3.4), (-1.3, -0.05, 3.75), (-2.2, -0.2, 3.85), (-2.8, -0.25, 4.45)), 0.40, 0.14),
        (((0.5, 0.1, 3.45), (1.3, 0.05, 3.8), (2.2, -0.15, 3.9), (2.8, -0.35, 4.5)), 0.38, 0.14),
        (((-0.2, 0.4, 3.7), (-0.95, 0.75, 4.4), (-1.3, 1.2, 5.3)), 0.34, 0.13),
        (((0.25, 0.4, 3.7), (1.05, 0.55, 4.5), (1.7, 0.85, 5.6)), 0.34, 0.13),
        (((0.0, 0.1, 3.8), (0.2, 0.15, 4.9), (-0.1, 0.25, 6.0)), 0.46, 0.16),
        (((-0.25, -0.3, 3.7), (-0.85, -0.95, 4.2), (-1.4, -1.4, 4.75)), 0.33, 0.12),
        (((0.25, -0.35, 3.75), (0.55, -1.2, 4.35), (0.55, -1.85, 5.0)), 0.32, 0.12),
        (((0.35, -0.2, 3.6), (1.1, -0.8, 4.1), (1.6, -1.25, 4.7)), 0.30, 0.11),
        (((0.0, 0.5, 3.7), (0.25, 1.4, 4.3), (0.3, 2.0, 4.85)), 0.32, 0.12),
    ),
    # тонкие ветки (Contents): видны под кронами, как на концепте
    twigs=(
        ((-2.3, -0.2, 3.9), (-3.0, -0.45, 3.75), (-3.4, -0.55, 3.95)),
        ((-1.0, -0.1, 3.7), (-1.3, -0.6, 4.2), (-1.25, -1.0, 4.5)),
        ((2.3, -0.2, 3.95), (3.0, -0.45, 3.85), (3.35, -0.5, 4.05)),
        ((1.6, 0.0, 3.85), (1.85, -0.45, 4.25), (1.9, -0.7, 4.5)),
        ((-0.6, -0.6, 3.95), (-0.55, -1.15, 4.55)),
        ((0.8, 0.5, 4.1), (1.3, 0.8, 4.8)),
    ),
    # комки кроны: (x, y, z, R) — крупные, низ кроны на уровне сучьев (как на концепте)
    crown=((-2.7, -0.3, 4.7, 1.2), (-1.45, -1.5, 5.3, 1.15), (-1.5, 1.5, 5.7, 1.25), (-0.1, 0.2, 6.75, 1.45),
           (0.55, -2.15, 5.85, 1.15), (1.8, 0.9, 6.1, 1.25), (2.6, -0.4, 4.75, 1.15), (0.3, 2.35, 5.2, 1.2),
           (1.65, -1.35, 5.3, 1.05)),
    crown_balls=5,                    # шишки-«облачка» по верху комка (зубчатый край кроны)
    roots=8, root_r=(0.32, 0.07), root_reach=(1.9, 2.4),
    # ленты: (точки пути), ширина, цвет 0 — охра, 1 — красная, 2 — бежевая
    ribbons=(
        (((-2.35, -0.55, 3.70), (-2.3, -0.58, 3.15), (-2.2, -0.6, 2.85), (-2.05, -0.6, 2.76), (-1.9, -0.6, 2.85), (-1.82, -0.58, 3.15), (-1.8, -0.5, 3.65)), 0.15, 0),
        (((-2.4, -0.55, 3.70), (-2.45, -0.6, 3.15), (-2.42, -0.62, 2.65), (-2.5, -0.6, 2.40)), 0.13, 0),
        (((-1.75, -0.5, 3.65), (-1.72, -0.58, 3.05), (-1.76, -0.6, 2.50)), 0.12, 0),
        (((1.5, -0.45, 3.70), (1.5, -0.52, 3.15), (1.45, -0.55, 2.75), (1.5, -0.55, 2.50)), 0.12, 2),
        (((1.85, -0.5, 3.75), (1.95, -0.6, 3.30), (2.1, -0.62, 3.08), (2.28, -0.62, 3.05), (2.42, -0.58, 3.3), (2.5, -0.45, 3.90)), 0.13, 1),
        (((2.5, -0.45, 3.90), (2.52, -0.55, 3.35), (2.48, -0.58, 2.90)), 0.11, 1),
    ),
    ribbon_len=0.75, ribbon_w=0.75,          # доли длины свисания и ширины лент (лента висит от сука вниз)
    wraps=((-2.38, 0), (-1.78, 0), (1.5, 2), (1.85, 2), (2.5, 1), (-0.95, 3)),    # обмотки на сучьях: x, цвет
    charms=((-1.1, 0.75), (1.2, 0.7), (2.75, 0.55)),                               # подвески: x, длина шнурка
    moss=5, tufts=6,
    seed=11,
    ink=0.05, ink_fine=0.02,
)
BARK = (0.40, 0.28, 0.20)
LEAF_DARK = (0.27, 0.29, 0.18)
LEAF_MID = (0.48, 0.49, 0.31)
LEAF_ALT = (0.44, 0.47, 0.27)
LEAF_LIGHT = (0.68, 0.66, 0.43)
MOSS = (0.36, 0.43, 0.17)
MOSS_LIGHT = (0.52, 0.57, 0.24)
SOIL = (0.36, 0.28, 0.20)
RIB = ((0.78, 0.56, 0.26), (0.66, 0.24, 0.16), (0.68, 0.62, 0.48), (0.30, 0.22, 0.16))
HOLLOW = (0.12, 0.08, 0.06)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/oak_old"
VERSION = "v5"


def limb_point(ctrl, x):
    """Точка на сучке (ломаная ctrl) с заданным x и радиус-доля u по длине."""
    pts = T.catmull([Vector(p) for p in ctrl], 40)
    best = min(range(len(pts)), key=lambda i: abs(pts[i].x - x))
    return pts[best], best / (len(pts) - 1), (pts[min(best + 1, 39)] - pts[max(best - 1, 0)]).normalized()


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("OakOld")
    col = sc.collection
    m_bark = L.material("OO_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.62)
    m_leaf = T.foliage_material("OO_Leaves", LEAF_DARK, LEAF_MID, LEAF_LIGHT, patch=0.45, dabs=1.6, light_amt=0.6,
                                alt=LEAF_ALT)
    m_ground = T.ground_material("OO_Ground", MOSS, MOSS_LIGHT, SOIL)
    m_moss = T.foliage_material("OO_Moss", (0.28, 0.34, 0.12), MOSS, MOSS_LIGHT, patch=1.5, dabs=4.0)
    m_rib = [L.material(f"OO_Ribbon{i}", c, rough=0.8) for i, c in enumerate(RIB)]
    m_hollow = L.material("OO_Hollow", HOLLOW)
    hx, hy, hh = P['hill']
    tx, ty = P['trunk_xy']

    def ground(x, y):
        return T.mound_height(x, y, hx, hy, hh)

    # --- холм ---
    bm = bmesh.new()
    T.mound(bm, hx, hy, hh, na=26, nr=6, amp=0.09, seed=P['seed'])
    L.new_object(col, "Hill", bm, [m_ground])

    # --- ствол с жилами ---
    bm = bmesh.new()
    zs = [z for z, _ in P['trunk']]
    ctrl = [Vector((tx + 0.08 * math.sin(z * 1.4), ty + 0.05 * math.cos(z * 1.1), z)) for z in zs]
    pts = T.catmull(ctrl, 14)
    radii = []
    for p in pts:
        for (z0, r0), (z1, r1) in zip(P['trunk'][:-1], P['trunk'][1:]):
            if z0 - 1e-6 <= p.z <= z1 + 1e-6:
                radii.append(r0 + (r1 - r0) * (p.z - z0) / (z1 - z0))
                break
        else:
            radii.append(P['trunk'][-1][1])
    T.rtube(bm, pts, radii, seg=16, ridges=P['trunk_ridges'], ridge_amp=P['trunk_ridge_amp'], twist=P['trunk_twist'],
            uv_scale=0.7, jitter=0.03, seed=1)
    L.new_object(col, "Trunk", bm, [m_bark])

    # жгуты, обвивающие ствол (перекрученный ствол концепта)
    bm = bmesh.new()
    for k in range(P['strands']):
        sp = []
        for i in range(12):
            u = i / 11
            z = 0.75 + (P['strand_top'] - 0.75) * u
            a = 2 * math.pi * k / P['strands'] + 0.6 + u * 2 * math.pi * P['strand_turns']
            rr = 0.82 + 0.45 * (1 - u) ** 3
            sp.append(Vector((tx + math.cos(a) * rr, ty + math.sin(a) * rr, z)))
        T.rtube(bm, sp, [P['strand_r'] * (1.25 - 0.45 * (i / 11)) for i in range(12)], seg=6, uv_scale=0.7, ridges=2,
                ridge_amp=0.15, twist=1.0)
    L.new_object(col, "TrunkStrands", bm, [m_bark])

    # --- толстые сучья ---
    bm = bmesh.new()
    for i, (ctrl, r0, r1) in enumerate(P['limbs']):
        T.limb(bm, ctrl, r0, r1, step=0.38, seg=7, uv_scale=0.7, ridges=3, ridge_amp=0.1, twist=0.8, jitter=0.04, seed=i)
    L.new_object(col, "TrunkLimbs", bm, [m_bark])

    # --- дупло (тёмная арка спереди у земли) ---
    bm = bmesh.new()
    hx_, hz_, hw, hh_ = P['hollow']
    fy = ty - 0.98
    T.ellipsoid(bm, (tx + hx_, fy, hz_), hw, 0.16, hh_, flat=1.0, nu=10, nv=6)
    L.new_object(col, "Hollow", bm, [m_hollow])

    # --- корни по склону холма ---
    bm = bmesh.new()
    n = P['roots']
    for k in range(n):
        a = 2 * math.pi * k / n + rnd.uniform(-0.25, 0.25) - 1.57 + 0.3
        reach = rnd.uniform(*P['root_reach'])
        ctrl = []
        for j, rr in enumerate((0.55, 1.0, 1.5, reach * 0.85, reach)):
            sway = 0.12 * math.sin(j * 1.7 + k)
            x = tx + math.cos(a + sway) * rr
            y = ty + math.sin(a + sway) * rr
            z = ground(x, y) + (0.45 if j == 0 else 0.2 - 0.07 * j) - (0.1 if j == 4 else 0.0)   # конец уходит в землю
            z = max(z, P['root_r'][1] + 0.01)                       # но не ниже z = 0 (низ предмета)
            if j == 0:
                z = 1.45
            ctrl.append((x, y, z))
        T.limb(bm, ctrl, P['root_r'][0], P['root_r'][1], step=0.4, seg=6, uv_scale=0.7, ridges=2, ridge_amp=0.12, seed=k)
        # отросток корня у конца
        if k % 2 == 0:
            p0 = Vector(ctrl[3])
            side = Vector((-math.sin(a), math.cos(a), 0)) * rnd.choice((-1, 1))
            p1 = p0 + side * 0.45 + Vector((math.cos(a), math.sin(a), 0)) * 0.35
            p1.z = max(ground(p1.x, p1.y) - 0.02, 0.05)
            T.limb(bm, (p0, (p0 + p1) / 2 + Vector((0, 0, 0.06)), p1), 0.09, 0.04, n=5, seg=6, seed=k + 9)
    L.new_object(col, "Roots", bm, [m_bark])

    # --- тонкие ветки ---
    bm = bmesh.new()
    for i, ctrl in enumerate(P['twigs']):
        T.limb(bm, ctrl, 0.1, 0.035, step=0.25, seg=6, uv_scale=0.7, seed=20 + i)
    L.new_object(col, "Twigs", bm, [m_bark])

    # --- крона: комки-облака ---
    bm = bmesh.new()
    for i, (x, y, z, R) in enumerate(P['crown']):
        vs = T.clump(bm, (x, y, z), R, n=P['crown_balls'], seed=i + 3, nu=12, nv=6, amp=0.1, spread=0.72)
        tint = rnd.choice((0.0, 0.3, 0.7, 1.0))
        uvl = T.uv_layer(bm)
        for f in {f for v in vs for f in v.link_faces}:
            for lp in f.loops:
                lp[uvl].uv = (tint, 0.5)
    L.new_object(col, "Crown", bm, [m_leaf])

    # --- ленты, обмотки, подвески ---
    bm = bmesh.new()
    for path, w, ci in P['ribbons']:
        ztop = max(p[2] for p in path)
        path = [(x, y, ztop - (ztop - z) * P['ribbon_len']) for x, y, z in path]
        pts = T.catmull(path, max(6, len(path) * 2 + 1))
        T.strip(bm, pts, w * P['ribbon_w'], 0.025, mi=ci, width_fn=lambda u: 1.0 - 0.25 * max(0.0, u - 0.8) / 0.2)
    limbs = P['limbs']
    for x, ci in P['wraps']:
        ctrl = limbs[0][0] if x < 0 else limbs[1][0]
        r0, r1 = (limbs[0][1], limbs[0][2]) if x < 0 else (limbs[1][1], limbs[1][2])
        p, u, t = limb_point(ctrl, x)
        rr = (r0 + (r1 - r0) * u ** 0.8) + 0.03
        q = t.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        L.add_torus(bm, rr, 0.05, center=p, seg=8, ring=4, mi=ci, matrix=q)
    for x, ln in P['charms']:
        ctrl = limbs[0][0] if x < 0 else limbs[1][0]
        p, u, t = limb_point(ctrl, x)
        top = p - Vector((0, 0, 0.25))
        bot = top - Vector((0, 0, ln))
        T.rtube(bm, [top + Vector((0, 0, 0.1)), (top + bot) / 2, bot], 0.012, seg=4, mi=3)
        T.ellipsoid(bm, bot - Vector((0, 0, 0.07)), 0.06, 0.05, 0.09, nu=6, nv=4, mi=3, flat=1.0)
    L.new_object(col, "Ribbons", bm, m_rib)

    # --- мох на сучьях и пучки травы на холме ---
    bm = bmesh.new()
    for i in range(P['moss']):
        ctrl, r0, r1 = limbs[i % 2] if i < 6 else limbs[2 + i % 5]
        pts = T.catmull([Vector(p) for p in ctrl], 20)
        j = rnd.randint(2, 12)
        rr = r0 + (r1 - r0) * (j / 19) ** 0.8
        T.ellipsoid(bm, pts[j] + Vector((0, 0, rr * 0.8)), rnd.uniform(0.2, 0.32), rnd.uniform(0.16, 0.24), 0.08,
                    yaw=rnd.uniform(0, 6.28), nu=7, nv=4, amp=0.2, seed=60 + i, flat=0.6)
    for i in range(P['tufts']):                  # травяные кочки на холме (конусы давали иглы контура)
        a = rnd.uniform(0, 6.28)
        rr = rnd.uniform(1.1, 1.95)
        x, y = tx + math.cos(a) * rr, ty + math.sin(a) * rr
        T.ellipsoid(bm, (x, y, ground(x, y) - 0.02), rnd.uniform(0.15, 0.25), rnd.uniform(0.12, 0.2), 0.13,
                    yaw=rnd.uniform(0, 6.28), nu=7, nv=4, amp=0.3, freq=3.0, seed=80 + i, flat=0.2)
    L.new_object(col, "Moss", bm, [m_moss])
    return sc


sc = build()
importlib.import_module("altar_parts").preview_ao(sc, 1.2)
EXPORT = globals().get("EXPORT") or L.want_export()
ST = T.stats(sc)
ST["by_object"] = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in sc.collection.all_objects if o.type == 'MESH'}
result = L.finish(sc, "OakOld", P, ("Trunk",), CONCEPT_DIR, target=(0.0, 0, 3.9), dist=15.5, views=(-20, 30), height=0.2,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature"}, res=(1100, 1000))
print("RESULT", result, "STATS", ST)
