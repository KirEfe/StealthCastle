"""Липа, вариант B (молодая): выше и уже базовой TreeLinden, один прямой ствол, крона — вытянутый вверх овал из 6 облаков.

Тот же вид и стиль (кора, облака кроны, раскраска — nat_parts_crown), другой силуэт: узкий и высокий против широкого
«гриба» базовой. Листва чуть светлее и желтее (молодая). Толстый контур — только ствол (Trunk), ветви и крона — тонкий.
Ствол — в начале координат (fit_bbox_pivot). Все размеры — в P.
"""
import importlib
import math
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
    dims=(5.4, 5.0, 8.0),               # габарит варианта X × Y × Z
    trunk=((0.0, 0.0, -0.05), (0.09, 0.02, 1.5), (-0.07, 0.04, 3.0), (0.05, 0.08, 4.6), (0.0, 0.05, 6.4)),
    trunk_r=(0.34, 0.11), flare=0.16, flare_h=0.14, trunk_seg=12,
    ridges=4, ridge_amp=0.12, ridge_base=0.6, ridge_twist=0.8,
    # корни-наплывы: угол (рад), вынос (м), радиус у ствола
    roots=((0.4, 0.6, 0.2), (2.1, 0.55, 0.18), (3.6, 0.6, 0.2), (5.1, 0.5, 0.17)),
    # ветви: точки кривой, радиус (начало, конец)
    limbs=(
        (((0.0, 0.0, 2.7), (-0.7, -0.2, 3.4), (-1.3, -0.3, 4.2)), (0.13, 0.05)),
        (((0.0, 0.0, 3.0), (0.75, -0.2, 3.7), (1.35, -0.35, 4.4)), (0.13, 0.05)),
        (((0.0, 0.02, 3.5), (-0.2, 0.9, 4.3), (-0.4, 1.4, 5.1)), (0.12, 0.05)),
        (((0.0, 0.04, 4.1), (0.55, 0.4, 5.0), (0.9, 0.5, 5.8)), (0.11, 0.045)),
        (((0.0, 0.04, 4.4), (-0.5, -0.4, 5.2), (-0.9, -0.6, 5.9)), (0.11, 0.045)),
    ),
    limb_seg=7,
    clouds=(
        dict(center=(0.05, 0.1, 7.0), size=(2.5, 2.4, 2.2), res=8),
        dict(center=(-1.2, 0.95, 5.75), size=(2.5, 2.5, 2.25), res=8),
        dict(center=(1.2, 0.85, 5.85), size=(2.5, 2.5, 2.25), res=8),
        dict(center=(0.0, -1.45, 5.55), size=(2.6, 2.5, 2.3), res=8),
        dict(center=(-1.35, -0.75, 4.2), size=(2.4, 2.3, 2.1), res=7),
        dict(center=(1.4, -0.7, 4.3), size=(2.4, 2.3, 2.1), res=7),
    ),
    cloud=dict(lumps=12, lump_r=(0.28, 0.4), core=0.78, z_lo=-0.45, k=0.03, res=8, amp=0.035, flat=0.6, squash=0.5),
    ink=0.05, ink_fine=0.02,
)
BARK = (0.52, 0.48, 0.41)
# базовая палитра липы, сдвинутая светлее и желтее (~+8 % светлоты, R чуть больше, B чуть меньше)
LEAF = [(0.0, (0.24, 0.27, 0.14)), (0.36, (0.34, 0.37, 0.18)), (0.5, (0.42, 0.44, 0.22)),
        (0.66, (0.49, 0.51, 0.26)), (0.82, (0.57, 0.58, 0.30))]
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/tree_linden"
VERSION = "B_v2"


def build():
    sc = L.work_scene("TreeLinden_B")
    col = sc.collection
    m_bark = L.material("TLB_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.6)
    m_leaf = C.leaf_material("TLB_Leaf", LEAF, scale=0.7, dab_scale=1.6)

    bm = bmesh.new()
    r0, r1 = P['trunk_r']

    def rad(u):
        return r0 + (r1 - r0) * u + P['flare'] * max(0.0, 1 - u / P['flare_h']) ** 2
    C.bark_tube(bm, P['trunk'], rad, seg=P['trunk_seg'], step=0.18, ridges=P['ridges'], ridge_amp=P['ridge_amp'],
                ridge_fn=lambda u: 0.35 + P['ridge_base'] * max(0.0, 1 - u / 0.2), twist=P['ridge_twist'], seed=1)
    for i, (ang, reach, rr) in enumerate(P['roots']):
        d = Vector((math.cos(ang), math.sin(ang), 0))
        ctrl = [d * 0.12 + Vector((0, 0, 0.5)), d * (reach * 0.55) + Vector((0, 0, 0.14)), d * reach + Vector((0, 0, 0.02))]
        C.bark_tube(bm, ctrl, lambda u, rr=rr: rr * (1 - 0.6 * u), seg=7, step=0.2, ridges=2, ridge_amp=0.1, seed=10 + i)
    L.new_object(col, "Trunk", bm, [m_bark])

    bm = bmesh.new()
    for ctrl, r in P['limbs']:
        C.bark_tube(bm, ctrl, r, seg=P['limb_seg'], step=0.25)
    L.new_object(col, "Branches", bm, [m_bark])

    C.crown(col, "Crown", [dict(c) for c in P['clouds']], m_leaf, defaults=P['cloud'])
    return sc


sc = build()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("FIT", C.fit_bbox_pivot(objs, P['dims']))
print("TRUNK_R", C.radius_at([sc.collection.objects["Trunk"]], 0.7, 1.2))
print("TRIS", FS.tri_count(sc, objs))
A.preview_ao(sc, 1.0)
EXPORT = globals().get("EXPORT") or L.want_export()
H = P['dims'][2]
result = L.finish(sc, "TreeLinden_B", P, ("Trunk",), CONCEPT_DIR, target=(0, 0, H * 0.48), dist=18.0, views=(0, 35), height=0.3,
                  version=VERSION, export=EXPORT,
                  meta={"collider": "capsule", "like": "TreeLinden", "ink": "nature", "radius": 0.4, "sockets": {}})
print("RESULT", result)
