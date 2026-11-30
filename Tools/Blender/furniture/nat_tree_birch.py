"""Берёза (концепт: ArtSource/Generated/Props/tree_birch/concept.jpg) — замена TreeBirch_Hunyuan.

Толстый белый ствол с лёгким наклоном и тёмным низом (береста — узлами материала по развёртке ствола, без тел),
две ветви вбок к нижним облакам, крона — 6 облаков-«шапок» (плоский низ со свисающей кромкой, светлый верх).
Толстый контур — ствол (Trunk), ветви и крона — тонкий. Габарит — под старую модель (fit_bbox). Все размеры — в P.
"""
import importlib
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as FS  # noqa: E402
import altar_parts as A  # noqa: E402
import nat_parts_crown as C  # noqa: E402
from mathutils import Vector  # noqa: E402

for _m in (L, FS, C):
    importlib.reload(_m)

P = dict(
    dims=(4.43, 4.59, 6.01),            # габарит старой модели X × Y × Z
    trunk=((-0.15, 0.0, -0.02), (0.0, 0.0, 1.2), (0.3, 0.0, 2.6), (0.35, 0.1, 3.8), (0.15, 0.2, 4.8)),
    trunk_r=(0.47, 0.26), flare=0.12, flare_h=0.15, trunk_seg=14,
    # ветви: точки, радиус (начало, конец)
    branches=(
        (((0.05, 0.0, 1.95), (-0.5, -0.1, 2.35), (-0.9, -0.3, 2.65)), (0.17, 0.08)),
        (((0.25, 0.0, 1.55), (0.8, -0.05, 1.85), (1.15, -0.1, 2.1)), (0.14, 0.07)),
        (((0.3, 0.05, 3.0), (-0.4, 0.3, 3.5), (-1.0, 0.5, 3.8)), (0.12, 0.06)),
        (((0.32, 0.05, 2.7), (0.3, 0.8, 2.9), (0.2, 1.5, 3.1)), (0.12, 0.06)),
    ),
    branch_seg=8,
    clouds=(
        dict(center=(-0.05, 0.3, 4.85), size=(2.75, 2.6, 2.35), res=9),
        dict(center=(0.85, -0.5, 3.75), size=(2.75, 2.5, 2.3), res=9),
        dict(center=(-0.95, -0.4, 2.8), size=(2.65, 2.4, 2.25), res=9),
        dict(center=(1.25, -0.15, 2.3), size=(2.0, 1.9, 1.8), res=8),
        dict(center=(-1.15, 0.6, 3.9), size=(2.0, 1.9, 1.7), res=7),
        dict(center=(0.2, 1.6, 3.3), size=(2.2, 2.0, 1.9), res=6),
    ),
    cloud=dict(lumps=12, lump_r=(0.28, 0.42), core=0.75, z_lo=-0.2, k=0.03, res=8, amp=0.04, flat=0.4, squash=0.35,
               droop=0.12),
    ink=0.05, ink_fine=0.02,
)
LEAF = [(0.0, (0.46, 0.58, 0.44)), (0.34, (0.57, 0.68, 0.49)), (0.48, (0.68, 0.78, 0.53)),
        (0.62, (0.80, 0.85, 0.57)), (0.78, (0.89, 0.89, 0.62))]
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/tree_birch"
VERSION = "v5"


def build():
    sc = L.work_scene("TreeBirch")
    col = sc.collection
    m_bark = C.birch_bark_material("TB_Bark", dark=(0.2, 0.2, 0.21), dash_scale=(1.3, 5.0), dash=0.56, streak=0.63, base_h=0.55, base_noise=0.8)
    m_leaf = C.leaf_material("TB_Leaf", LEAF, scale=0.8, dab_scale=1.8, w_up=0.6, bias=0.12)

    bm = bmesh.new()
    r0, r1 = P['trunk_r']

    def rad(u):
        return r0 + (r1 - r0) * u + P['flare'] * max(0.0, 1 - u / P['flare_h']) ** 2
    C.bark_tube(bm, P['trunk'], rad, seg=P['trunk_seg'], step=0.2, ridges=3, ridge_amp=0.06, twist=0.4)
    L.new_object(col, "Trunk", bm, [m_bark])

    bm = bmesh.new()
    for ctrl, r in P['branches']:
        C.bark_tube(bm, ctrl, r, seg=P['branch_seg'], step=0.2)
    L.new_object(col, "Branches", bm, [m_bark])

    C.crown(col, "Crown", [dict(c) for c in P['clouds']], m_leaf, defaults=P['cloud'])
    return sc


sc = build()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("FIT", C.fit_bbox(objs, P['dims']))
print("TRUNK_R", C.radius_at([sc.collection.objects["Trunk"]], 0.05, 0.6))
print("TRIS", FS.tri_count(sc, objs))
A.preview_ao(sc, 1.0)
EXPORT = globals().get("EXPORT") or L.want_export()
H = P['dims'][2]
result = L.finish(sc, "TreeBirch", P, ("Trunk",), CONCEPT_DIR, target=(0, 0, H * 0.48), dist=14.5, views=(0, 35), height=0.3,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature", "sockets": {}})
print("RESULT", result)
