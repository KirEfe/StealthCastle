"""Берёза, вариант C (тонкая высокая): узкий наклонный ствол, видный почти до верха, редкая крона из 5 небольших
облаков-«шапок» на тонких ветвях, с просветами.

Тот же вид и стиль, что у TreeBirch (береста узлами, облака с плоским низом — nat_parts_crown), другой силуэт:
высокая лёгкая «свеча» вместо плотной башни. Листва чуть светлее и желтее базовой. Толстый контур — ствол (Trunk),
ветви и крона — тонкий. Комель — в начале координат (fit_bbox_pivot). Все размеры — в P.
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
    dims=(3.5, 3.2, 7.0),               # габарит варианта X × Y × Z
    trunk=((0.0, 0.0, -0.02), (0.12, 0.0, 1.5), (0.42, 0.04, 3.0), (0.72, 0.08, 4.5), (0.88, 0.1, 5.8), (0.92, 0.1, 6.5)),
    trunk_r=(0.27, 0.07), flare=0.09, flare_h=0.12, trunk_seg=12,
    # ветви: точки, радиус (начало, конец)
    branches=(
        (((0.45, 0.04, 3.1), (0.0, -0.25, 3.6), (-0.25, -0.5, 3.95)), (0.08, 0.04)),
        (((0.62, 0.07, 4.0), (1.15, -0.25, 4.5), (1.55, -0.4, 5.0)), (0.07, 0.035)),
        (((0.7, 0.08, 4.6), (0.35, 0.45, 4.95), (0.05, 0.6, 5.2)), (0.07, 0.035)),
        (((0.66, 0.07, 3.9), (1.1, 0.45, 4.05), (1.45, 0.7, 4.2)), (0.06, 0.03)),
        (((0.86, 0.1, 5.5), (0.6, -0.2, 5.75), (0.45, -0.3, 5.95)), (0.06, 0.03)),
    ),
    branch_seg=6,
    clouds=(
        dict(center=(0.95, 0.1, 6.35), size=(2.1, 2.0, 1.65), res=8),
        dict(center=(1.7, -0.45, 5.35), size=(1.9, 1.8, 1.55), res=7),
        dict(center=(-0.1, 0.6, 5.45), size=(1.9, 1.8, 1.55), res=7),
        dict(center=(-0.2, -0.6, 4.2), size=(1.8, 1.7, 1.5), res=7),
        dict(center=(1.55, 0.75, 4.45), size=(1.7, 1.6, 1.4), res=7),
    ),
    cloud=dict(lumps=10, lump_r=(0.3, 0.44), core=0.75, z_lo=-0.2, k=0.03, res=7, amp=0.04, flat=0.4, squash=0.35,
               droop=0.12),
    ink=0.05, ink_fine=0.02,
)
# базовая палитра берёзы, светлее (~+6 %) и желтее
LEAF = [(0.0, (0.50, 0.60, 0.43)), (0.34, (0.62, 0.71, 0.48)), (0.48, (0.73, 0.81, 0.52)),
        (0.62, (0.85, 0.88, 0.56)), (0.78, (0.93, 0.92, 0.60))]
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/tree_birch"
VERSION = "C_v2"


def build():
    sc = L.work_scene("TreeBirch_C")
    col = sc.collection
    m_bark = C.birch_bark_material("TBC_Bark", dark=(0.2, 0.2, 0.21), dash_scale=(1.6, 5.5), dash=0.57, streak=0.63, base_h=0.45, base_noise=0.8)
    m_leaf = C.leaf_material("TBC_Leaf", LEAF, scale=0.8, dab_scale=1.8, w_up=0.6, bias=0.12)

    bm = bmesh.new()
    r0, r1 = P['trunk_r']

    def rad(u):
        return r0 + (r1 - r0) * u + P['flare'] * max(0.0, 1 - u / P['flare_h']) ** 2
    C.bark_tube(bm, P['trunk'], rad, seg=P['trunk_seg'], step=0.2, ridges=3, ridge_amp=0.05, twist=0.4)
    L.new_object(col, "Trunk", bm, [m_bark])

    bm = bmesh.new()
    for ctrl, r in P['branches']:
        C.bark_tube(bm, ctrl, r, seg=P['branch_seg'], step=0.2)
    L.new_object(col, "Branches", bm, [m_bark])

    C.crown(col, "Crown", [dict(c, seed=i + 31) for i, c in enumerate(P['clouds'])], m_leaf, defaults=P['cloud'])
    return sc


sc = build()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("FIT", C.fit_bbox_pivot(objs, P['dims']))
print("TRUNK_R", C.radius_at([sc.collection.objects["Trunk"]], 0.05, 0.6))
print("TRIS", FS.tri_count(sc, objs))
A.preview_ao(sc, 1.0)
EXPORT = globals().get("EXPORT") or L.want_export()
H = P['dims'][2]
result = L.finish(sc, "TreeBirch_C", P, ("Trunk",), CONCEPT_DIR, target=(0.6, 0, H * 0.48), dist=15.5, views=(0, 35), height=0.3,
                  version=VERSION, export=EXPORT,
                  meta={"collider": "capsule", "like": "TreeBirch", "ink": "nature", "radius": 0.36, "sockets": {}})
print("RESULT", result)
