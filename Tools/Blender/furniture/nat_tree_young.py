"""Молодое дерево (концепт: ArtSource/Generated/Props/tree_young/concept.jpg) — замена TreeYoung_Hunyuan.

Тонкий прямой ствол с развилкой под кроной (ветка вправо), крона — два облака: большое сверху-слева и меньшее справа.
Ствол тонкий (капсула r 0,08) — толстый контур съел бы его, поэтому всё тонкое (frame_prefixes пустой, одна сетка).
Габарит — под старую модель (fit_bbox). Все размеры — в P.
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
    dims=(1.28, 1.10, 2.5),             # габарит старой модели X × Y × Z
    trunk=((0.0, 0.0, -0.01), (0.01, 0.0, 0.8), (-0.02, 0.0, 1.45), (-0.12, 0.02, 1.85)),
    trunk_r=(0.074, 0.045), flare=0.02, flare_h=0.06, trunk_seg=10,
    branches=(
        (((0.0, 0.0, 1.22), (0.14, -0.03, 1.45), (0.3, -0.08, 1.7)), (0.035, 0.02)),
        (((-0.03, 0.0, 1.5), (0.05, 0.0, 1.62), (0.12, 0.02, 1.8)), (0.025, 0.015)),
    ),
    branch_seg=6,
    clouds=(
        dict(center=(-0.15, 0.08, 1.98), size=(1.0, 1.15, 1.05), res=9),
        dict(center=(0.3, -0.14, 1.78), size=(0.68, 0.68, 0.72), res=8, seed=5),
    ),
    cloud=dict(lumps=12, lump_r=(0.28, 0.4), core=0.76, z_lo=-0.4, k=0.03, res=8, amp=0.04, flat=0.6, squash=0.6),
    ink=0.02, ink_fine=0.02,
)
BARK = (0.60, 0.58, 0.52)
LEAF = [(0.0, (0.31, 0.46, 0.36)), (0.35, (0.39, 0.55, 0.42)), (0.5, (0.48, 0.64, 0.48)),
        (0.65, (0.57, 0.71, 0.54)), (0.8, (0.65, 0.77, 0.60))]
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/tree_young"
VERSION = "v3"


def build():
    sc = L.work_scene("TreeYoung")
    col = sc.collection
    m_bark = L.material("TY_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.5)
    m_leaf = C.leaf_material("TY_Leaf", LEAF, scale=3.0, dab_scale=5.0)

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
print("FIT", C.fit_bbox(objs, P['dims']))
print("TRUNK_R", C.radius_at([sc.collection.objects["Trunk"]], 0.02, 0.3))
print("TRIS", FS.tri_count(sc, objs))
A.preview_ao(sc, 0.3)
EXPORT = globals().get("EXPORT") or L.want_export()
H = P['dims'][2]
result = L.finish(sc, "TreeYoung", P, (), CONCEPT_DIR, target=(0, 0, H * 0.5), dist=6.0, views=(0, 35), height=0.3,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature", "sockets": {}})
print("RESULT", result)
