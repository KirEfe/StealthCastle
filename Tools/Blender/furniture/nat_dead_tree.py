"""Сухое дерево с гнездом (концепт: ArtSource/Generated/Props/dead_tree/concept.jpg), замена DeadTree_Hunyuan.

Серый выбеленный ствол из перекрученных жгутов с дуплом-щелью спереди, корни-лапы по земле, развилка на высоте
~2,4 м: левый сук (длинный, ветви влево и завиток вправо), центральный за гнездом, правый с вилкой вверх и
нижней веткой вправо. В развилке — гнездо: чаша + прутья кольцами и торчащие наружу.
Асимметрия как у старой модели: X от −2,27 до +1,54, ствол (капсула) в X ≈ 0,2, Y ≈ 0,07.
Толстый контур — ствол со жгутами и нижние части главных сучьев; ветви, корни, гнездо — тонкий.
Продолжение сука (Contents) начинается внутри конца толстого сука и толще его — кайма толстого контура спрятана.
Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import nat_parts_trees as T  # noqa: E402
from furn_shapes import lathe  # noqa: E402
from mathutils import Vector  # noqa: E402

importlib.reload(L)
importlib.reload(T)

P = dict(
    trunk_xy=(0.2, 0.07),
    trunk=((0.0, 0.62), (0.35, 0.4), (1.0, 0.27), (1.8, 0.26), (2.35, 0.32), (2.6, 0.24)),   # (z, радиус) сердцевины
    trunk_ridges=5, trunk_ridge_amp=0.12, trunk_twist=0.9,
    strands=3, strand_r=(0.28, 0.19), strand_turns=0.62, strand_z=(0.15, 2.45), strand_ring=(0.33, 0.28),
    hollow=(-0.1, 1.25, 0.17, 0.52),             # дупло-щель спереди: dx от оси, z, полуширина, полувысота
    # толстые нижние части главных сучьев (Frame): точки, r у ствола, r на конце
    limbs=(
        (((0.02, 0.05, 1.9), (-0.5, 0.0, 2.5), (-0.97, -0.05, 2.9)), 0.3, 0.18),          # левый
        (((0.35, 0.1, 1.9), (0.7, 0.14, 2.5), (0.88, 0.17, 2.95)), 0.29, 0.17),           # правый
    ),
    # ветви (Contents): точки, r0, r1 — сняты с концепта. Первые две начинаются внутри конца толстого сука
    # (r0 больше его конца: кайма толстого контура спрятана внутри)
    branches=(
        (((-0.8, -0.04, 2.8), (-1.26, -0.05, 3.46), (-1.55, -0.02, 3.95), (-1.79, 0.0, 4.38), (-1.84, 0.0, 4.63),
          (-1.7, 0.02, 4.82)), 0.27, 0.02),                                                   # левый вверх
        (((0.83, 0.16, 2.8), (1.05, 0.18, 3.46), (0.96, 0.15, 3.95), (0.84, 0.1, 4.38), (0.9, 0.08, 4.75),
          (0.78, 0.06, 4.96)), 0.26, 0.02),                                                   # правый вверх
        (((1.04, 0.18, 3.42), (1.2, 0.25, 3.75), (1.43, 0.3, 4.08), (1.55, 0.32, 4.45), (1.5, 0.32, 4.72)), 0.14, 0.02),
        (((-1.26, -0.05, 3.42), (-1.14, -0.08, 3.89), (-0.91, -0.12, 4.1), (-0.62, -0.15, 4.05), (-0.38, -0.18, 4.23),
          (-0.36, -0.18, 4.32)), 0.12, 0.02),                                                 # завиток
        (((-0.92, -0.04, 2.88), (-1.35, -0.1, 2.88), (-1.67, -0.15, 2.85), (-1.92, -0.18, 2.95), (-1.99, -0.2, 3.1)), 0.12, 0.02),
        (((-1.1, -0.06, 2.95), (-1.5, -0.3, 2.72), (-1.8, -0.4, 2.72), (-1.95, -0.42, 2.85)), 0.09, 0.028),
        (((0.3, 0.3, 2.2), (0.43, 0.4, 3.15), (0.46, 0.38, 3.77), (0.38, 0.32, 4.26), (0.35, 0.3, 4.6)), 0.19, 0.02),   # центр
        (((0.55, 0.0, 2.25), (1.02, -0.08, 2.48), (1.3, -0.14, 2.5), (1.48, -0.2, 2.68), (1.55, -0.22, 2.84)), 0.13, 0.02),
        (((0.05, 0.5, 2.45), (-0.2, 1.0, 3.05), (-0.36, 1.35, 3.55), (-0.3, 1.45, 3.9)), 0.13, 0.02),     # назад
        (((0.0, -0.3, 2.4), (0.08, -0.85, 2.85), (0.0, -1.15, 3.3), (-0.12, -1.22, 3.5)), 0.11, 0.02),    # вперёд
    ),
    # корни: (угол от +X, градусы; вылет от оси, м)
    roots=((-80, 1.5), (-130, 1.45), (-170, 1.5), (140, 1.3), (90, 1.4), (40, 1.3), (-5, 1.4), (-45, 1.3)),
    root_r=(0.24, 0.05),
    # гнездо: центр чаши x, y; низ, верх обода; радиус обода и пуза
    nest=(-0.1, 0.0, 2.78, 3.4, 0.66, 0.8),
    nest_rings=24, nest_spikes=12, stick_r=0.045,
    seed=5,
    ink=0.05, ink_fine=0.02,
)
WOOD = (0.70, 0.67, 0.61)
HOLLOW = (0.17, 0.14, 0.12)
NEST = (0.40, 0.38, 0.31)
NEST_IN = (0.34, 0.33, 0.27)
STICKS = ((0.55, 0.52, 0.44), (0.42, 0.40, 0.33), (0.33, 0.31, 0.26))
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/dead_tree"
VERSION = "v5"


def radius_at(table, z):
    for (z0, r0), (z1, r1) in zip(table[:-1], table[1:]):
        if z0 - 1e-6 <= z <= z1 + 1e-6:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return table[-1][1] if z > table[-1][0] else table[0][1]


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("DeadTree")
    col = sc.collection
    m_wood = L.material("DT_Wood", WOOD, tex="T_bark_stump.jpg", tex_mix=0.5)
    m_hollow = L.material("DT_Hollow", HOLLOW)
    m_nest = [L.material("DT_Nest", NEST, tex="T_bark_stump.jpg", tex_mix=0.4), L.material("DT_NestIn", NEST_IN)]
    m_sticks = [L.material(f"DT_Stick{i}", c, rough=0.9) for i, c in enumerate(STICKS)]
    tx, ty = P['trunk_xy']

    # --- ствол-сердцевина ---
    bm = bmesh.new()
    zs = [z for z, _ in P['trunk']]
    ctrl = [Vector((tx + 0.06 * math.sin(z * 1.3), ty + 0.04 * math.cos(z * 1.7), z)) for z in zs]
    pts = T.catmull(ctrl, 12)
    T.rtube(bm, pts, [radius_at(P['trunk'], p.z) for p in pts], seg=16, ridges=P['trunk_ridges'],
            ridge_amp=P['trunk_ridge_amp'], twist=P['trunk_twist'], uv_scale=0.7, jitter=0.03, seed=1)
    L.new_object(col, "Trunk", bm, [m_wood])

    # --- жгуты, перекрученные вокруг ствола ---
    bm = bmesh.new()
    z0, z1 = P['strand_z']
    for k in range(P['strands']):
        sp = []
        for i in range(12):
            u = i / 11
            z = z0 + (z1 - z0) * u
            a = 2 * math.pi * k / P['strands'] - 0.9 + u * 2 * math.pi * P['strand_turns']
            rr = P['strand_ring'][0] + (P['strand_ring'][1] - P['strand_ring'][0]) * u + 0.35 * (1 - u) ** 4
            sp.append(Vector((tx + math.cos(a) * rr, ty + math.sin(a) * rr, z)))
        r0, r1 = P['strand_r']
        T.rtube(bm, sp, [r0 + (r1 - r0) * i / 11 for i in range(12)], seg=7, uv_scale=0.7, ridges=2, ridge_amp=0.12,
                twist=1.0)
    L.new_object(col, "TrunkStrands", bm, [m_wood])

    # --- толстые нижние сучья ---
    bm = bmesh.new()
    for i, (c, r0, r1) in enumerate(P['limbs']):
        T.limb(bm, c, r0, r1, step=0.3, seg=10, uv_scale=0.7, ridges=3, ridge_amp=0.1, twist=0.7, jitter=0.03, seed=i)
    L.new_object(col, "TrunkLimbs", bm, [m_wood])

    # --- дупло-щель спереди ---
    bm = bmesh.new()
    dx, hz, hw, hh = P['hollow']
    T.ellipsoid(bm, (tx + dx, ty - radius_at(P['trunk'], hz) - 0.05, hz), hw, 0.2, hh, flat=1.0, nu=10, nv=6)
    L.new_object(col, "Hollow", bm, [m_hollow])

    # --- ветви ---
    bm = bmesh.new()
    for i, (c, r0, r1) in enumerate(P['branches']):
        T.limb(bm, c, r0, r1, step=0.28, seg=8, uv_scale=0.7, ridges=2, ridge_amp=0.1, twist=0.8, jitter=0.04,
               seed=10 + i)
    L.new_object(col, "Branches", bm, [m_wood])

    # --- корни-лапы по земле ---
    bm = bmesh.new()
    for k, (ang, reach) in enumerate(P['roots']):
        a = math.radians(ang + rnd.uniform(-6, 6))
        c = []
        for rr, z in ((0.2, 0.8), (0.55, 0.38), (0.9, 0.16), (reach * 0.85, 0.08), (reach, 0.05)):
            sway = 0.1 * math.sin(rr * 2.3 + k)
            c.append((tx + math.cos(a + sway) * rr, ty + math.sin(a + sway) * rr, z))
        T.limb(bm, c, P['root_r'][0] * rnd.uniform(0.85, 1.1), P['root_r'][1], step=0.25, seg=8, uv_scale=0.7, ridges=2,
               ridge_amp=0.14, seed=30 + k)
    L.new_object(col, "Roots", bm, [m_wood])

    # --- гнездо: чаша ---
    nx, ny, nb, nt_, rr_, rb = P['nest']
    bm = bmesh.new()
    prof = [(0.0, nb), (rb * 0.55, nb + 0.03), (rb * 0.9, nb + 0.2), (rb, nb + (nt_ - nb) * 0.62), (rr_ * 1.04, nt_ - 0.04),
            (rr_ * 0.9, nt_), (rr_ * 0.72, nt_ - 0.06), (rr_ * 0.5, nt_ - 0.34), (0.0, nt_ - 0.42)]
    vs = lathe(bm, prof, seg=18, center=(nx, ny, 0))
    for f in {f for v in vs for f in v.link_faces}:
        cen = f.calc_center_median()
        inner = math.hypot(cen.x - nx, cen.y - ny) < rr_ * 0.85 and cen.z > nb + 0.25
        f.material_index = 1 if inner else 0
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list({f for v in vs for f in v.link_faces}))
    L.new_object(col, "Nest", bm, m_nest)

    # --- прутья: кольца по чаше и торчащие наружу ---
    bm = bmesh.new()
    sr = P['stick_r']

    def prof_r(z):
        t = (z - nb) / (nt_ - nb)
        return rb * (0.55 + 0.45 * math.sin(min(1.0, t * 1.25) * math.pi / 2)) if t < 0.8 else rr_ * 1.04 + (rb - rr_ * 1.04) * (1 - t) / 0.2
    for k in range(P['nest_rings']):
        z = nb + 0.08 + (nt_ - nb - 0.08) * (k / (P['nest_rings'] - 1)) ** 0.7
        a0 = rnd.uniform(0, 6.28)
        span = rnd.uniform(2.2, 3.6)
        n = 9
        pts = []
        for i in range(n):
            a = a0 + span * i / (n - 1)
            zz = z + 0.07 * math.sin(i * 1.3 + k) + rnd.uniform(-0.02, 0.02)
            r = prof_r(min(max(zz, nb + 0.05), nt_)) + 0.025
            pts.append((nx + math.cos(a) * r, ny + math.sin(a) * r, zz))
        T.rtube(bm, pts, sr * rnd.uniform(0.8, 1.2), seg=4, mi=k % 3, smooth=False)
    for k in range(P['nest_spikes']):
        a = 2 * math.pi * k / P['nest_spikes'] + rnd.uniform(-0.3, 0.3)
        z = rnd.uniform(nb + 0.3, nt_ - 0.02)
        r = prof_r(z)
        out = rnd.uniform(0.25, 0.45)
        ta = a + rnd.uniform(0.5, 0.9) * rnd.choice((-1, 1))      # прут идёт по касательной, конец торчит
        p0 = Vector((nx + math.cos(a) * (r - 0.05), ny + math.sin(a) * (r - 0.05), z))
        p1 = p0 + Vector((math.cos(ta), math.sin(ta), rnd.uniform(-0.15, 0.25))) * out
        T.rtube(bm, [p0, (p0 + p1) / 2, p1], [sr, sr * 0.9, sr * 0.6], seg=4, mi=k % 3, smooth=False)
    L.new_object(col, "NestSticks", bm, m_sticks)
    return sc


sc = build()
importlib.import_module("altar_parts").preview_ao(sc, 0.8)
EXPORT = globals().get("EXPORT") or L.want_export()
ST = T.stats(sc)
ST["by_object"] = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in sc.collection.all_objects if o.type == 'MESH'}
result = L.finish(sc, "DeadTree", P, ("Trunk",), CONCEPT_DIR, target=(0.0, 0, 2.5), dist=11.0, views=(-20, 30), height=0.42,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature"}, res=(1000, 1100))
print("RESULT", result, "STATS", ST)
