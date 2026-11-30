"""Вариант сухого дерева DeadTree_B: обломанный сухостой ~3 м (база 5 м с гнездом и кроной сучьев).
Тот же серый перекрученный ствол со жгутами и корнями-лапами, но вершина обломана и расщеплена на три острых
щепы, по бокам 2–3 коротких сука (один обломан тупо), спереди дупло. Гнезда нет. Ствол — в начале координат.
Толстый контур — ствол и жгуты; щепы, сучья, корни — тонкий. Тон чуть теплее и темнее базового. Размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import nat_parts_trees as T  # noqa: E402
import nat_parts_crown as C  # noqa: E402
from mathutils import Vector  # noqa: E402

for _m in (L, T, C):
    importlib.reload(_m)

P = dict(
    trunk=((0.0, 0.55), (0.35, 0.37), (1.0, 0.27), (1.5, 0.25), (2.1, 0.27)),   # (z, радиус) сердцевины
    trunk_ridges=5, trunk_ridge_amp=0.12, trunk_twist=0.9,
    strands=3, strand_r=(0.23, 0.15), strand_turns=0.5, strand_z=(0.15, 2.05), strand_ring=(0.26, 0.22),
    hollow=(0.05, 0.95, 0.12, 0.32),               # дупло спереди: dx от оси, z, полуширина, полувысота
    # щепы расщеплённой вершины (начинаются внутри ствола и закрывают его торец): точки, r0, r1
    shards=(
        (((-0.1, 0.0, 1.85), (-0.26, -0.02, 2.45), (-0.42, -0.04, 2.8), (-0.5, -0.05, 3.02)), 0.21, 0.025),
        (((0.13, 0.0, 1.85), (0.3, -0.02, 2.3), (0.46, -0.03, 2.5), (0.54, -0.04, 2.58)), 0.2, 0.03),
        (((0.0, 0.14, 1.85), (0.04, 0.26, 2.25), (0.06, 0.34, 2.4)), 0.18, 0.04),
    ),
    # короткие сучья: точки, r0, r1 (r1 крупный — тупой облом)
    branches=(
        (((-0.15, 0.0, 1.35), (-0.6, -0.03, 1.55), (-0.98, -0.06, 1.86), (-1.12, -0.07, 2.2), (-1.08, -0.07, 2.4)), 0.15, 0.025),
        (((-0.72, -0.04, 1.63), (-0.98, -0.12, 1.58), (-1.2, -0.18, 1.68)), 0.06, 0.02),
        (((0.18, 0.0, 1.62), (0.6, -0.02, 1.8), (0.92, -0.05, 1.9)), 0.14, 0.08),
        (((0.0, 0.2, 1.05), (0.08, 0.55, 1.22), (0.12, 0.74, 1.42)), 0.11, 0.03),
    ),
    roots=((-80, 0.9), (-135, 0.95), (175, 0.85), (125, 0.8), (70, 0.85), (20, 0.95), (-30, 0.9)),
    root_r=(0.2, 0.05),
    seed=8,
    ink=0.05, ink_fine=0.02,
)
WOOD = (0.66, 0.62, 0.55)
HOLLOW = (0.16, 0.13, 0.11)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/dead_tree"
VERSION = "B_v2"


def radius_at(table, z):
    for (z0, r0), (z1, r1) in zip(table[:-1], table[1:]):
        if z0 - 1e-6 <= z <= z1 + 1e-6:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return table[-1][1] if z > table[-1][0] else table[0][1]


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("DeadTree_B")
    col = sc.collection
    m_wood = L.material("DTB_Wood", WOOD, tex="T_bark_stump.jpg", tex_mix=0.5)
    m_hollow = L.material("DTB_Hollow", HOLLOW)

    # --- ствол-сердцевина ---
    bm = bmesh.new()
    zs = [z for z, _ in P['trunk']]
    ctrl = [Vector((0.05 * math.sin(z * 1.3), 0.04 * math.sin(z * 1.7), z)) for z in zs]
    pts = T.catmull(ctrl, 10)
    T.rtube(bm, pts, [radius_at(P['trunk'], p.z) for p in pts], seg=16, ridges=P['trunk_ridges'],
            ridge_amp=P['trunk_ridge_amp'], twist=P['trunk_twist'], uv_scale=0.7, jitter=0.03, seed=1)
    L.new_object(col, "Trunk", bm, [m_wood])

    # --- жгуты вокруг ствола ---
    bm = bmesh.new()
    z0, z1 = P['strand_z']
    for k in range(P['strands']):
        sp = []
        for i in range(10):
            u = i / 9
            z = z0 + (z1 - z0) * u
            a = 2 * math.pi * k / P['strands'] - 0.6 + u * 2 * math.pi * P['strand_turns']
            rr = P['strand_ring'][0] + (P['strand_ring'][1] - P['strand_ring'][0]) * u + 0.3 * (1 - u) ** 4
            sp.append(Vector((math.cos(a) * rr, math.sin(a) * rr, z)))
        r0, r1 = P['strand_r']
        T.rtube(bm, sp, [r0 + (r1 - r0) * i / 9 for i in range(10)], seg=7, uv_scale=0.7, ridges=2, ridge_amp=0.12,
                twist=1.0)
    L.new_object(col, "TrunkStrands", bm, [m_wood])

    # --- дупло спереди ---
    bm = bmesh.new()
    dx, hz, hw, hh = P['hollow']
    T.ellipsoid(bm, (dx, -radius_at(P['trunk'], hz) - 0.08, hz), hw, 0.2, hh, flat=1.0, nu=10, nv=6)
    L.new_object(col, "Hollow", bm, [m_hollow])

    # --- щепы вершины и сучья ---
    bm = bmesh.new()
    for i, (c, r0, r1) in enumerate(P['shards']):
        T.limb(bm, c, r0, r1, step=0.22, seg=7, uv_scale=0.7, ridges=2, ridge_amp=0.14, twist=0.6, jitter=0.08,
               seed=20 + i)
    L.new_object(col, "Shards", bm, [m_wood])
    bm = bmesh.new()
    for i, (c, r0, r1) in enumerate(P['branches']):
        T.limb(bm, c, r0, r1, step=0.24, seg=8, uv_scale=0.7, ridges=2, ridge_amp=0.1, twist=0.8, jitter=0.04,
               seed=10 + i)
    L.new_object(col, "Branches", bm, [m_wood])

    # --- корни-лапы ---
    bm = bmesh.new()
    for k, (ang, reach) in enumerate(P['roots']):
        a = math.radians(ang + rnd.uniform(-6, 6))
        c = []
        for rr, z in ((0.18, 0.7), (0.48, 0.34), (0.78, 0.14), (reach * 0.88, 0.07), (reach, 0.04)):
            sway = 0.1 * math.sin(rr * 2.3 + k)
            c.append((math.cos(a + sway) * rr, math.sin(a + sway) * rr, z))
        T.limb(bm, c, P['root_r'][0] * rnd.uniform(0.85, 1.1), P['root_r'][1], step=0.22, seg=8, uv_scale=0.7, ridges=2,
               ridge_amp=0.14, seed=30 + k)
    L.new_object(col, "Roots", bm, [m_wood])
    return sc


sc = build()
importlib.import_module("altar_parts").preview_ao(sc, 0.8)
EXPORT = globals().get("EXPORT") or L.want_export()
ST = T.stats(sc)
ST["trunk_r"] = C.radius_at([sc.collection.objects["Trunk"], sc.collection.objects["TrunkStrands"]], 0.05, 0.4)
result = L.finish(sc, "DeadTree_B", P, ("Trunk",), CONCEPT_DIR, target=(0.0, 0, 1.5), dist=8.0, views=(-20, 30), height=0.42,
                  version=VERSION, export=EXPORT, meta={"collider": "capsule", "like": "DeadTree", "ink": "nature"},
                  res=(1000, 1100))
print("RESULT", result, "STATS", ST)
