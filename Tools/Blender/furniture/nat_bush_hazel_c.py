"""Вариант лещины BushHazel_C (база — nat_bush_hazel.py, концепт bush_hazel): молодая лещина ~1,2 м — пучок из пяти
тонких прутьев почти вертикально, лёгкий веер, наверху одно облако. Тон чуть светлее и зеленее базового. Всё тонкое (одна сетка). Все размеры — в P.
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
    dims=(0.95, 0.9, 1.2),               # молодая лещина: низкая и узкая
    base=((0.0, 0.0, -0.01), (0.0, 0.0, 0.05), (0.0, 0.0, 0.1)), base_r=(0.08, 0.05),
    # прутья: тонкие, почти прямые, лёгкий веер; верх — внутри облака
    stems=(
        (((-0.02, 0.01, 0.02), (-0.08, 0.04, 0.3), (-0.08, 0.1, 0.56), (-0.2, 0.12, 0.84)), (0.03, 0.017)),
        (((0.02, 0.01, 0.02), (0.07, -0.01, 0.3), (0.0, 0.04, 0.58), (0.06, 0.02, 0.92)), (0.03, 0.017)),
        (((0.02, -0.02, 0.02), (0.06, -0.08, 0.3), (0.18, -0.08, 0.56), (0.24, -0.16, 0.82)), (0.028, 0.016)),
        (((-0.01, -0.02, 0.02), (-0.02, -0.08, 0.34), (-0.1, -0.1, 0.6), (-0.08, -0.2, 0.86)), (0.026, 0.015)),
        (((0.0, 0.02, 0.02), (0.06, 0.08, 0.3), (0.06, 0.18, 0.58), (0.16, 0.22, 0.84)), (0.024, 0.014)),
    ),
    twigs=((0, 0.7, (-0.34, 0.04, 0.88)), (2, 0.7, (0.34, -0.06, 0.88))),
    twig_r=(0.016, 0.009), stem_seg=5, twig_seg=4,
    clouds=(
        dict(center=(0.04, 0.0, 0.9), size=(0.92, 0.88, 0.76), res=8, seed=21),
    ),
    cloud=dict(lumps=14, lump_r=(0.24, 0.34), core=0.78, z_lo=-0.45, k=0.015, res=8, amp=0.06, freq=3.0, flat=0.5,
               squash=0.7),
    tone=(1.06, -0.015),                 # светлота ×, теплота (+R −B): молодая листва чуть светлее и зеленее
    ink=0.02, ink_fine=0.02,
)
BARK = (0.50, 0.48, 0.46)
LEAF0 = [(0.0, (0.36, 0.36, 0.14)), (0.34, (0.46, 0.46, 0.19)), (0.5, (0.56, 0.55, 0.24)),
         (0.65, (0.65, 0.64, 0.30)), (0.8, (0.74, 0.72, 0.38))]
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/bush_hazel"
VERSION = "C_v2"


def tone(stops, k, warm):
    return [(p, (min(1, c[0] * k + warm), min(1, c[1] * k), max(0, c[2] * k - warm))) for p, c in stops]


LEAF = tone(LEAF0, *P['tone'])


def build():
    sc = L.work_scene("BushHazel_C")
    col = sc.collection
    m_bark = L.material("BHC_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.45)
    m_leaf = C.leaf_material("BHC_Leaf", LEAF, scale=3.0, dab_scale=5.0, w_up=0.6, bias=0.08)

    bm = bmesh.new()
    C.bark_tube(bm, P['base'], P['base_r'], seg=8, step=0.06, ridges=4, ridge_amp=0.18, twist=3.0)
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
result = L.finish(sc, "BushHazel_C", P, (), CONCEPT_DIR, target=(0, 0, H * 0.5), dist=3.8, views=(0, 35), height=0.3,
                  version=VERSION, export=EXPORT,
                  meta={"collider": "capsule", "like": "BushHazel", "ink": "nature", "radius": 0.38, "sockets": {}})
print("RESULT", result)
