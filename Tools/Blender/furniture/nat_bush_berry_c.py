"""Вариант ягодного куста BushBerry_C (база — nat_bush_berry.py, концепт bush_b): выше и рыхлее, без ягод.
Четыре гладких пучка-облака «башенкой» со сдвигом в стороны; между ними щели, в щелях видны тёмные веточки,
идущие от земли к пучкам. Раскраска пучков — как у базового (атрибут shade + мазки). Тон чуть холоднее и темнее.
Всё тонкое (одна сетка). Все размеры — в P.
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
    dims=(1.0, 1.0, 1.3),
    # пучки: центр, габарит (x, y, z), зерно, множитель shade (нижние темнее)
    tufts=(
        ((0.0, 0.05, 0.24), (0.88, 0.84, 0.52), 51, 0.85),       # нижний, лежит на земле
        ((-0.18, 0.1, 0.78), (0.6, 0.62, 0.44), 52, 1.0),       # средний, сдвинут влево-назад
        ((0.28, -0.14, 0.66), (0.44, 0.44, 0.36), 53, 0.95),     # боковой, вправо-вперёд, ниже среднего
        ((0.06, 0.02, 1.14), (0.46, 0.46, 0.38), 54, 1.0),       # верхний
    ),
    cloud=dict(lumps=14, lump_r=(0.26, 0.42), core=0.7, z_lo=-0.45, k=0.018, amp=0.1, freq=4.5, flat=0.55,
               squash=0.6, res=6),
    shade=(0.0, 1.0), shade_slope=0.8,
    # веточки: точки от земли к пучку (конец — внутри пучка), радиус (низ, верх)
    twigs=(
        (((0.02, 0.0, 0.05), (-0.02, 0.02, 0.4), (-0.14, 0.07, 0.6), (-0.18, 0.1, 0.78)), (0.038, 0.02)),
        (((0.04, -0.02, 0.05), (0.08, -0.05, 0.4), (0.22, -0.12, 0.56), (0.28, -0.14, 0.66)), (0.034, 0.018)),
        (((0.0, 0.02, 0.05), (0.04, -0.03, 0.55), (-0.04, 0.0, 0.86), (0.06, 0.02, 1.12)), (0.036, 0.018)),
        (((-0.03, 0.0, 0.05), (-0.08, -0.04, 0.42), (-0.2, -0.04, 0.6), (-0.3, 0.02, 0.74)), (0.026, 0.014)),
        (((0.05, 0.0, 0.05), (0.1, 0.04, 0.5), (0.16, 0.02, 0.78), (0.12, 0.04, 1.06)), (0.024, 0.013)),
    ),
    twig_seg=5,
    tone=(0.95, -0.02),                  # светлота ×, теплота (+R −B): чуть холоднее
    ink=0.02, ink_fine=0.02,
)
LEAF0 = [(0.0, (0.11, 0.22, 0.24)), (0.3, (0.17, 0.30, 0.31)), (0.45, (0.30, 0.43, 0.38)),
         (0.6, (0.47, 0.57, 0.46)), (0.74, (0.62, 0.70, 0.55))]
BARK = (0.24, 0.2, 0.17)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/bush_b"
VERSION = "C_v3"


def tone(stops, k, warm):
    return [(p, (min(1, c[0] * k + warm), min(1, c[1] * k), max(0, c[2] * k - warm))) for p, c in stops]


LEAF = tone(LEAF0, *P['tone'])


def build():
    sc = L.work_scene("BushBerry_C")
    col = sc.collection
    m_leaf = C.leaf_material("BBC_Leaf", LEAF, scale=7.0, dab_scale=11.0, w_up=0.3, w_noise=0.8, w_dab=0.15, bias=-0.2,
                             attr="shade", w_attr=1.1, stretch=(1.0, 1.0, 0.4))
    m_bark = L.material("BBC_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.35)

    bm = bmesh.new()
    C.shade_layer(bm)
    s0, s1 = P['shade']
    for center, size, seed, mult in P['tufts']:
        vs = C.cloud(bm, center, size, seed=seed, **P['cloud'])
        c, hz = Vector(center), size[2] * 0.5
        C._shade(bm, vs, lambda v, c=c, hz=hz, mult=mult:
                 mult * max(0.0, min(1.0, s0 + (s1 - s0) * (0.5 + P['shade_slope'] * (v.co.z - c.z) / hz))))
    leaves = L.new_object(col, "Leaves", bm, [m_leaf])
    for p in leaves.data.polygons:
        p.use_smooth = True

    bm = bmesh.new()
    for i, (ctrl, r) in enumerate(P['twigs']):
        C.bark_tube(bm, ctrl, r, seg=P['twig_seg'], step=0.1, seed=i)
    L.new_object(col, "Twigs", bm, [m_bark])
    return sc


sc = build()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("FIT", C.fit_bbox(objs, P['dims']))
print("TRIS", FS.tri_count(sc, objs))
A.preview_ao(sc, 0.2)
EXPORT = globals().get("EXPORT") or L.want_export()
H = P['dims'][2]
result = L.finish(sc, "BushBerry_C", P, (), CONCEPT_DIR, target=(0, 0, H * 0.45), dist=4.2, views=(0, 35), height=0.8,
                  version=VERSION, export=EXPORT,
                  meta={"collider": "capsule", "like": "BushBerry", "ink": "nature", "radius": 0.45, "sockets": {}})
print("RESULT", result)
