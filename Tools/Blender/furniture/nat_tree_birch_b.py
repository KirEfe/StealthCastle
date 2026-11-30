"""Берёза, вариант B (двуствольная): два белых ствола из одного комля расходятся «рогаткой», у каждого своя
«шапка» кроны из 3 облаков, между шапками — просвет.

Тот же вид и стиль, что у TreeBirch (береста узлами, облака-«шапки» с плоским низом — nat_parts_crown), другой силуэт:
широкая двугорбая крона вместо одной башни. Листва чуть темнее и холоднее базовой. Толстый контур — стволы с комлем
(Trunk), ветви и крона — тонкий. Комель — в начале координат (fit_bbox_pivot). Все размеры — в P.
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
    dims=(5.4, 4.6, 6.4),               # габарит варианта X × Y × Z
    butt=((0.0, 0.0, -0.02), (0.0, 0.0, 0.45), (0.0, 0.0, 0.8)), butt_r=(0.5, 0.36), butt_flare=0.1,
    # стволы: точки, радиус (низ, верх)
    stems=(
        (((-0.1, 0.0, 0.1), (-0.3, 0.0, 1.2), (-0.8, 0.05, 2.5), (-1.15, 0.1, 3.8), (-1.25, 0.1, 4.9)), (0.29, 0.14)),
        (((0.1, 0.0, 0.1), (0.32, -0.02, 1.1), (0.85, -0.05, 2.2), (1.2, -0.05, 3.2), (1.3, 0.0, 3.9)), (0.26, 0.13)),
    ),
    trunk_seg=12,
    branches=(
        (((-0.75, 0.05, 2.4), (-1.25, -0.4, 3.0), (-1.6, -0.7, 3.55)), (0.1, 0.05)),
        (((-1.05, 0.08, 3.3), (-0.75, 0.65, 3.75), (-0.6, 1.1, 4.0)), (0.09, 0.045)),
        (((0.8, -0.05, 2.1), (1.25, -0.45, 2.6), (1.6, -0.75, 2.95)), (0.09, 0.045)),
        (((1.1, -0.05, 2.9), (0.95, 0.55, 3.2), (0.85, 1.05, 3.35)), (0.09, 0.045)),
    ),
    branch_seg=7,
    clouds=(
        # шапка левого ствола
        dict(center=(-1.2, 0.2, 5.0), size=(2.75, 2.6, 2.2), res=8),
        dict(center=(-1.7, -0.8, 3.95), size=(2.4, 2.3, 2.0), res=7),
        dict(center=(-0.75, 1.15, 4.05), size=(2.3, 2.2, 1.95), res=7),
        # шапка правого ствола
        dict(center=(1.3, -0.05, 4.05), size=(2.6, 2.5, 2.1), res=8),
        dict(center=(1.7, -0.85, 3.05), size=(2.2, 2.1, 1.85), res=7),
        dict(center=(0.85, 1.1, 3.2), size=(2.1, 2.0, 1.8), res=7),
    ),
    cloud=dict(lumps=12, lump_r=(0.28, 0.42), core=0.75, z_lo=-0.2, k=0.03, res=8, amp=0.04, flat=0.4, squash=0.35,
               droop=0.12),
    ink=0.05, ink_fine=0.02,
)
# базовая палитра берёзы, темнее (~−8 %) и холоднее (зелень без желтизны)
LEAF = [(0.0, (0.40, 0.53, 0.42)), (0.34, (0.50, 0.63, 0.48)), (0.48, (0.60, 0.72, 0.53)),
        (0.62, (0.71, 0.79, 0.57)), (0.78, (0.80, 0.84, 0.62))]
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/tree_birch"
VERSION = "B_v2"


def build():
    sc = L.work_scene("TreeBirch_B")
    col = sc.collection
    m_bark = C.birch_bark_material("TBB_Bark", dark=(0.2, 0.2, 0.21), dash_scale=(1.3, 5.0), dash=0.56, streak=0.63, base_h=0.55, base_noise=0.8)
    m_leaf = C.leaf_material("TBB_Leaf", LEAF, scale=0.8, dab_scale=1.8, w_up=0.6, bias=0.12)

    bm = bmesh.new()
    b0, b1 = P['butt_r']
    C.bark_tube(bm, P['butt'], lambda u: b0 + (b1 - b0) * u + P['butt_flare'] * max(0.0, 1 - u / 0.4) ** 2,
                seg=P['trunk_seg'], step=0.15, ridges=2, ridge_amp=0.1, twist=0.0)
    for i, (ctrl, r) in enumerate(P['stems']):
        C.bark_tube(bm, ctrl, r, seg=P['trunk_seg'], step=0.2, ridges=3, ridge_amp=0.05, twist=0.4, seed=i)
    L.new_object(col, "Trunk", bm, [m_bark])

    bm = bmesh.new()
    for ctrl, r in P['branches']:
        C.bark_tube(bm, ctrl, r, seg=P['branch_seg'], step=0.2)
    L.new_object(col, "Branches", bm, [m_bark])

    C.crown(col, "Crown", [dict(c, seed=i + 21) for i, c in enumerate(P['clouds'])], m_leaf, defaults=P['cloud'])
    return sc


sc = build()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("FIT", C.fit_bbox_pivot(objs, P['dims']))
print("TRUNK_R", C.radius_at([sc.collection.objects["Trunk"]], 0.05, 0.6))
print("TRIS", FS.tri_count(sc, objs))
A.preview_ao(sc, 1.0)
EXPORT = globals().get("EXPORT") or L.want_export()
H = P['dims'][2]
result = L.finish(sc, "TreeBirch_B", P, ("Trunk",), CONCEPT_DIR, target=(0, 0, H * 0.48), dist=15.5, views=(0, 35), height=0.3,
                  version=VERSION, export=EXPORT,
                  meta={"collider": "capsule", "like": "TreeBirch", "ink": "nature", "sockets": {}})
print("RESULT", result)
