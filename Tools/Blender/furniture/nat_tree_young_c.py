"""Вариант молодого дерева TreeYoung_C: ~3 м (база 2,5 м), ствол наклонён и выгнут в сторону +X, крона
односторонняя — облака уходят от ствола к свету, с другой стороны только короткая голая ветка.
Тон чуть темнее и холоднее базового. Корень ствола — в начале координат. Всё тонкое (как у базы). Размеры — в P.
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
    trunk=((0.0, 0.0, -0.01), (0.06, 0.0, 0.8), (0.22, -0.02, 1.55), (0.46, -0.04, 2.1), (0.68, -0.05, 2.4)),
    trunk_r=(0.085, 0.04), flare=0.025, flare_h=0.06, trunk_seg=10,
    branches=(
        (((0.2, -0.02, 1.5), (0.5, 0.05, 1.7), (0.85, 0.08, 1.86), (1.02, 0.08, 1.98)), (0.035, 0.018)),       # к нижнему облаку
        (((0.33, -0.03, 1.8), (0.24, 0.1, 2.1), (0.2, 0.18, 2.35)), (0.028, 0.015)),        # назад-вверх
        (((0.12, 0.0, 1.25), (-0.1, -0.02, 1.42), (-0.24, -0.03, 1.62)), (0.025, 0.008)),   # голая ветка в тень
    ),
    branch_seg=6,
    clouds=(
        dict(center=(0.78, -0.05, 2.5), size=(1.1, 0.95, 0.9), res=9),
        dict(center=(1.12, 0.08, 2.0), size=(0.7, 0.7, 0.62), res=8, seed=5),
        dict(center=(0.28, 0.2, 2.45), size=(0.62, 0.62, 0.58), res=7, seed=8),
    ),
    cloud=dict(lumps=12, lump_r=(0.28, 0.4), core=0.76, z_lo=-0.4, k=0.03, res=8, amp=0.04, flat=0.6, squash=0.6),
    ink=0.02, ink_fine=0.02,
)
BARK = (0.57, 0.56, 0.51)
LEAF = [(0.0, (0.28, 0.43, 0.36)), (0.35, (0.35, 0.51, 0.42)), (0.5, (0.43, 0.59, 0.48)),
        (0.65, (0.52, 0.66, 0.54)), (0.8, (0.60, 0.72, 0.60))]
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/tree_young"
VERSION = "C_v2"


def build():
    sc = L.work_scene("TreeYoung_C")
    col = sc.collection
    m_bark = L.material("TYC_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.5)
    m_leaf = C.leaf_material("TYC_Leaf", LEAF, scale=3.0, dab_scale=5.0)

    bm = bmesh.new()
    r0, r1 = P['trunk_r']
    C.bark_tube(bm, P['trunk'], lambda u: r0 + (r1 - r0) * u + P['flare'] * max(0.0, 1 - u / P['flare_h']) ** 2,
                seg=P['trunk_seg'], step=0.12, ridges=3, ridge_amp=0.06, twist=2.0)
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
result = L.finish(sc, "TreeYoung_C", P, (), CONCEPT_DIR, target=((lo.x + hi.x) / 2, 0, H * 0.5), dist=7.0, views=(0, 35),
                  height=0.3, version=VERSION, export=EXPORT,
                  meta={"collider": "capsule", "like": "TreeYoung", "ink": "nature"})
print("RESULT", result)
