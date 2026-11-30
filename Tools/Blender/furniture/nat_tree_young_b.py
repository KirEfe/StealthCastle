"""Вариант молодого дерева TreeYoung_B: поросль ~1,8 м (база 2,5 м) — два тонких ствола от одного корня,
расходятся «рогаткой», крона — три облака разного размера на разной высоте (база — два облака на одном стволе).
Тон чуть светлее и желтее базового. Ствол-корень — в начале координат. Всё тонкое (как у базы). Размеры — в P.
"""
import importlib
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as FS  # noqa: E402
import altar_parts as A  # noqa: E402
import nat_parts_crown as C  # noqa: E402

for _m in (L, FS, C):
    importlib.reload(_m)

P = dict(
    # стволы: точки кривой, радиус у земли, у вершины
    trunks=(
        (((0.02, 0.0, -0.01), (0.0, 0.01, 0.5), (-0.12, 0.03, 1.0), (-0.24, 0.05, 1.38)), 0.05, 0.03),   # левый, выше
        (((-0.01, 0.0, -0.01), (0.06, -0.01, 0.45), (0.2, -0.04, 0.85), (0.32, -0.06, 1.12)), 0.045, 0.028),
    ),
    flare=0.025, flare_h=0.08, trunk_seg=8,
    branches=(
        (((-0.09, 0.03, 0.85), (-0.02, 0.12, 1.1), (0.03, 0.22, 1.4)), (0.022, 0.012)),
    ),
    branch_seg=6,
    clouds=(
        dict(center=(-0.26, 0.06, 1.42), size=(0.78, 0.78, 0.74), res=8),
        dict(center=(0.36, -0.07, 1.16), size=(0.6, 0.6, 0.56), res=7, seed=5),
        dict(center=(0.06, 0.26, 1.6), size=(0.5, 0.5, 0.46), res=6, seed=9),
    ),
    cloud=dict(lumps=11, lump_r=(0.28, 0.4), core=0.76, z_lo=-0.4, k=0.03, res=8, amp=0.05, flat=0.6, squash=0.6),
    ink=0.02, ink_fine=0.02,
)
BARK = (0.62, 0.59, 0.51)
LEAF = [(0.0, (0.34, 0.49, 0.36)), (0.35, (0.42, 0.58, 0.42)), (0.5, (0.51, 0.67, 0.47)),
        (0.65, (0.60, 0.74, 0.53)), (0.8, (0.69, 0.80, 0.59))]
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/tree_young"
VERSION = "B_v2"


def build():
    sc = L.work_scene("TreeYoung_B")
    col = sc.collection
    m_bark = L.material("TYB_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.5)
    m_leaf = C.leaf_material("TYB_Leaf", LEAF, scale=3.0, dab_scale=5.0)

    bm = bmesh.new()
    for ctrl, r0, r1 in P['trunks']:
        C.bark_tube(bm, ctrl, lambda u, r0=r0, r1=r1: r0 + (r1 - r0) * u + P['flare'] * max(0.0, 1 - u / P['flare_h']) ** 2,
                    seg=P['trunk_seg'], step=0.1, ridges=3, ridge_amp=0.06, twist=2.0)
    for ctrl, r in P['branches']:
        C.bark_tube(bm, ctrl, r, seg=P['branch_seg'], step=0.08)
    L.new_object(col, "Trunk", bm, [m_bark])

    C.crown(col, "Crown", [dict(c) for c in P['clouds']], m_leaf, defaults=P['cloud'])
    return sc


sc = build()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
lo, hi = C.bbox(objs)
print("BBOX", tuple(round(x, 2) for x in (hi - lo)), "LO", tuple(round(x, 2) for x in lo))
print("TRUNK_R", C.radius_at([sc.collection.objects["Trunk"]], 0.02, 0.3))
print("TRIS", FS.tri_count(sc, objs))
A.preview_ao(sc, 0.3)
EXPORT = globals().get("EXPORT") or L.want_export()
H = hi.z
result = L.finish(sc, "TreeYoung_B", P, (), CONCEPT_DIR, target=(0, 0, H * 0.5), dist=5.0, views=(0, 35), height=0.3,
                  version=VERSION, export=EXPORT, meta={"collider": "capsule", "like": "TreeYoung", "radius": 0.06, "ink": "nature"})
print("RESULT", result)
