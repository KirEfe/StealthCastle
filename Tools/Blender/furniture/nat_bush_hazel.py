"""Лещина (концепт: ArtSource/Generated/Props/bush_hazel/concept.jpg) — замена BushHazel_Hunyuan.

Куст из многих прутьев-стволов: от общего наплыва у земли 8 изогнутых прутьев расходятся веером, перекрещиваются,
наверху — короткие веточки к облакам. Крона — 3 крупных облака как на концепте (большое по центру сверху, слева, справа)
и одно сзади (объём в глубину). Прутья тонкие — толстый контур съел бы их, поэтому всё тонкое (одна сетка).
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
from mathutils import Vector  # noqa: E402

for _m in (L, FS, C):
    importlib.reload(_m)

P = dict(
    dims=(1.76, 1.76, 1.98),            # габарит старой модели X × Y × Z
    base=((0.0, 0.0, -0.01), (0.0, 0.0, 0.07), (0.0, 0.0, 0.14)), base_r=(0.14, 0.08),   # общий наплыв у земли
    # прутья: точки кривой (от земли к кроне), радиус (низ, верх)
    stems=(
        (((-0.05, 0.03, 0.03), (-0.14, 0.08, 0.45), (-0.34, 0.2, 0.85), (-0.46, 0.32, 1.12)), (0.05, 0.03)),
        (((-0.06, -0.01, 0.03), (-0.2, -0.06, 0.42), (-0.28, 0.0, 0.75), (-0.62, 0.2, 1.1)), (0.045, 0.026)),
        (((0.0, 0.05, 0.03), (0.1, 0.02, 0.45), (-0.1, 0.06, 0.9), (0.0, 0.06, 1.3)), (0.05, 0.03)),
        (((0.03, -0.04, 0.03), (-0.08, -0.07, 0.5), (0.12, -0.04, 0.94), (0.16, 0.0, 1.32)), (0.05, 0.03)),
        (((0.06, 0.0, 0.03), (0.15, 0.0, 0.45), (0.3, -0.18, 0.82), (0.48, -0.36, 1.02)), (0.048, 0.028)),
        (((0.05, -0.05, 0.03), (0.22, -0.07, 0.5), (0.44, -0.12, 0.78), (0.68, -0.3, 1.02)), (0.042, 0.024)),
        (((0.0, 0.06, 0.03), (0.06, 0.2, 0.45), (0.16, 0.4, 0.82), (0.2, 0.56, 1.05)), (0.045, 0.026)),
        (((0.0, -0.06, 0.03), (-0.06, -0.18, 0.5), (0.03, -0.3, 0.86), (-0.06, -0.36, 1.12)), (0.045, 0.026)),
    ),
    # веточки у верха: (номер прута, доля по нему, конец)
    twigs=((0, 0.75, (-0.62, 0.28, 1.22)), (4, 0.7, (0.55, -0.22, 1.14)), (2, 0.7, (-0.25, -0.05, 1.36)),
           (3, 0.75, (0.36, 0.15, 1.42)), (6, 0.7, (0.0, 0.52, 1.2))),
    twig_r=(0.026, 0.014), stem_seg=6, twig_seg=5,
    clouds=(
        dict(center=(0.12, 0.0, 1.56), size=(1.0, 0.95, 0.8), res=9),            # центр, самое высокое
        dict(center=(-0.45, 0.3, 1.3), size=(0.86, 0.84, 0.72), res=9),          # слева
        dict(center=(0.5, -0.38, 1.18), size=(0.8, 0.8, 0.64), res=8),           # справа, ниже
        dict(center=(0.15, 0.55, 1.25), size=(0.78, 0.75, 0.6), res=7),          # сзади — глубина
    ),
    cloud=dict(lumps=20, lump_r=(0.18, 0.28), core=0.82, z_lo=-0.45, k=0.015, res=8, amp=0.06, freq=3.5, flat=0.62,
               squash=0.7),
    ink=0.02, ink_fine=0.02,
)
BARK = (0.52, 0.50, 0.47)
LEAF = [(0.0, (0.36, 0.36, 0.14)), (0.34, (0.46, 0.46, 0.19)), (0.5, (0.56, 0.55, 0.24)),
        (0.65, (0.65, 0.64, 0.30)), (0.8, (0.74, 0.72, 0.38))]
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/bush_hazel"
VERSION = "v3"


def build():
    sc = L.work_scene("BushHazel")
    col = sc.collection
    m_bark = L.material("BH_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.45)
    m_leaf = C.leaf_material("BH_Leaf", LEAF, scale=3.0, dab_scale=5.0, w_up=0.6, bias=0.08)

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
result = L.finish(sc, "BushHazel", P, (), CONCEPT_DIR, target=(0, 0, H * 0.5), dist=4.8, views=(0, 35), height=0.3,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature", "sockets": {}})
print("RESULT", result)
