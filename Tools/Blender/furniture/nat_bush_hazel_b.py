"""Вариант лещины BushHazel_B (база — nat_bush_hazel.py, концепт bush_hazel): меньше прутьев (5), веер шире,
крона из двух облаков — большое слева выше, второе справа ниже, между ними щель, в щели виден средний прут.
Тон чуть холоднее и темнее базового. Всё тонкое (одна сетка). Все размеры — в P.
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
    dims=(2.3, 2.0, 1.8),
    base=((0.0, 0.0, -0.01), (0.0, 0.0, 0.07), (0.0, 0.0, 0.14)), base_r=(0.15, 0.09),
    # прутья: точки кривой (от земли к кроне), радиус (низ, верх) — веер шире базового
    stems=(
        (((-0.06, 0.03, 0.03), (-0.2, 0.1, 0.4), (-0.48, 0.3, 0.75), (-0.78, 0.42, 1.05)), (0.058, 0.032)),
        (((-0.04, -0.03, 0.03), (-0.08, -0.08, 0.45), (-0.3, -0.02, 0.85), (-0.38, 0.12, 1.18)), (0.055, 0.03)),
        (((0.0, 0.04, 0.03), (0.1, 0.06, 0.5), (0.0, 0.0, 0.85), (0.26, -0.14, 1.14)), (0.05, 0.028)),
        (((0.05, -0.03, 0.03), (0.2, -0.04, 0.42), (0.36, -0.2, 0.72), (0.52, -0.3, 0.98)), (0.055, 0.03)),
        (((0.06, 0.02, 0.03), (0.28, 0.06, 0.36), (0.62, -0.12, 0.66), (0.92, -0.36, 0.86)), (0.05, 0.028)),
    ),
    twigs=((0, 0.7, (-1.0, 0.3, 1.12)), (2, 0.7, (-0.22, 0.18, 1.3)), (3, 0.7, (0.75, -0.08, 1.0)),
           (1, 0.75, (-0.55, 0.45, 1.25))),
    twig_r=(0.028, 0.015), stem_seg=6, twig_seg=5,
    clouds=(
        dict(center=(-0.52, 0.3, 1.38), size=(1.3, 1.28, 0.96), res=9, seed=11),     # слева, выше
        dict(center=(0.62, -0.3, 1.16), size=(1.12, 1.22, 0.86), res=9, seed=12),    # справа, ниже
    ),
    cloud=dict(lumps=22, lump_r=(0.17, 0.27), core=0.82, z_lo=-0.45, k=0.015, res=8, amp=0.06, freq=3.5, flat=0.62,
               squash=0.7),
    tone=(0.94, -0.02),                  # светлота ×, теплота (+R −B)
    ink=0.02, ink_fine=0.02,
)
BARK = (0.50, 0.48, 0.46)
LEAF0 = [(0.0, (0.36, 0.36, 0.14)), (0.34, (0.46, 0.46, 0.19)), (0.5, (0.56, 0.55, 0.24)),
         (0.65, (0.65, 0.64, 0.30)), (0.8, (0.74, 0.72, 0.38))]
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/bush_hazel"
VERSION = "B_v2"


def tone(stops, k, warm):
    return [(p, (min(1, c[0] * k + warm), min(1, c[1] * k), max(0, c[2] * k - warm))) for p, c in stops]


LEAF = tone(LEAF0, *P['tone'])


def build():
    sc = L.work_scene("BushHazel_B")
    col = sc.collection
    m_bark = L.material("BHB_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.45)
    m_leaf = C.leaf_material("BHB_Leaf", LEAF, scale=3.0, dab_scale=5.0, w_up=0.6, bias=0.08)

    bm = bmesh.new()
    C.bark_tube(bm, P['base'], P['base_r'], seg=10, step=0.06, ridges=4, ridge_amp=0.18, twist=3.0)
    stem_pts = []
    for i, (ctrl, r) in enumerate(P['stems']):
        stem_pts.append(C.bark_tube(bm, ctrl, r, seg=P['stem_seg'], step=0.09, cap0=False, seed=i))
    for si, u, end in P['twigs']:
        pts = stem_pts[si]
        p0 = pts[int(u * (len(pts) - 1))]
        mid = p0.lerp(Vector(end), 0.5) + Vector((0, 0, 0.06))
        C.bark_tube(bm, [p0, mid, Vector(end)], P['twig_r'], seg=P['twig_seg'], step=0.1)
    L.new_object(col, "Stems", bm, [m_bark])

    C.crown(col, "Crown", [dict(c) for c in P['clouds']], m_leaf, defaults=P['cloud'])
    return sc


sc = build()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("FIT", C.fit_bbox(objs, P['dims']))
print("BASE_R", C.radius_at([sc.collection.objects["Stems"]], 0.02, 0.15))
print("TRIS", FS.tri_count(sc, objs))
A.preview_ao(sc, 0.3)
EXPORT = globals().get("EXPORT") or L.want_export()
H = P['dims'][2]
result = L.finish(sc, "BushHazel_B", P, (), CONCEPT_DIR, target=(0, 0, H * 0.5), dist=5.6, views=(0, 35), height=0.3,
                  version=VERSION, export=EXPORT,
                  meta={"collider": "capsule", "like": "BushHazel", "ink": "nature", "sockets": {}})
print("RESULT", result)
