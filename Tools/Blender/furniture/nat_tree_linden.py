"""Липа (концепт: ArtSource/Generated/Props/tree_linden/concept.jpg) — замена TreeLinden_Hunyuan.

Перекрученный ствол из двух прядей, сплетённых на полвитка, на высоте развилки — 4 толстые ветви (2 наружу, 2 вверх),
от них тонкие ветки; крона — 7 крупных облаков (модуль nat_parts_crown). Толстый контур — только ствол с толстыми
ветвями (Trunk), тонкие ветки и крона — тонкий. Габарит подгоняется под старую модель (fit_bbox). Все размеры — в P.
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
    dims=(7.05, 6.68, 7.0),             # габарит старой модели X × Y × Z
    fork=2.6,                           # высота развилки прядей
    strand_off=0.3, strand_spread=0.34, turns=0.7,   # пряди: отступ от оси, расхождение к развилке, закрутка (витков)
    strand_r=(0.36, 0.26), flare=0.12, flare_h=0.3,  # радиус пряди низ→верх, наплыв у земли (+м) и его высота (доля)
    ridges=4, ridge_amp=0.2, ridge_base=0.9, ridge_twist=1.6,
    # корни-наплывы у земли: угол (рад), вынос (м), радиус у ствола
    roots=((0.3, 0.85, 0.34), (1.6, 0.7, 0.3), (2.6, 0.9, 0.34), (3.7, 0.72, 0.3), (5.0, 0.8, 0.32)),
    trunk_seg=12, limb_seg=8, twig_seg=6,
    # толстые ветви: точки кривой, радиус (начало, конец)
    limbs=(
        (((-0.42, 0.0, 1.95), (-1.1, -0.15, 2.75), (-1.75, -0.3, 3.3), (-2.15, -0.4, 3.6)), (0.25, 0.11)),
        (((-0.48, 0.0, 2.15), (-0.6, -0.3, 3.1), (-0.35, -0.95, 3.9), (-0.1, -1.4, 4.25)), (0.24, 0.10)),
        (((0.48, 0.0, 2.15), (0.68, 0.25, 3.15), (0.55, 0.45, 4.1), (0.3, 0.5, 5.0)), (0.24, 0.10)),
        (((0.42, 0.0, 1.95), (1.2, -0.15, 2.85), (1.8, -0.3, 3.35), (2.15, -0.4, 3.6)), (0.25, 0.11)),
    ),
    # тонкие ветки: (номер толстой ветви, доля по ней, конец)
    twigs=((0, 0.55, (-2.0, 0.55, 4.9)), (3, 0.55, (1.9, 0.55, 4.95)), (2, 0.45, (0.2, 2.0, 4.3)),
           (1, 0.5, (-0.5, 0.4, 5.4)), (0, 0.8, (-2.6, -0.9, 3.7)), (3, 0.8, (2.6, -0.9, 3.7))),
    twig_r=(0.11, 0.045),
    # облака кроны: центр, полный размер
    clouds=(
        dict(center=(-0.25, 0.45, 5.6), size=(3.2, 3.0, 2.8), res=9),
        dict(center=(-2.0, 0.55, 5.05), size=(2.8, 2.6, 2.45), res=7),
        dict(center=(1.95, 0.55, 5.1), size=(2.8, 2.6, 2.45), res=7),
        dict(center=(-2.1, -0.5, 4.05), size=(3.0, 2.8, 2.6), res=9),
        dict(center=(0.1, -1.65, 4.6), size=(3.1, 2.8, 2.6), res=9),
        dict(center=(2.1, -0.5, 4.0), size=(3.0, 2.8, 2.6), res=9),
        dict(center=(0.15, 1.95, 4.5), size=(3.0, 2.7, 2.6), res=6),
    ),
    cloud=dict(lumps=13, lump_r=(0.28, 0.4), core=0.78, z_lo=-0.45, k=0.03, res=8, amp=0.035, flat=0.6, squash=0.5),
    ink=0.05, ink_fine=0.02,
)
BARK = (0.50, 0.46, 0.40)
LEAF = [(0.0, (0.20, 0.24, 0.15)), (0.36, (0.28, 0.32, 0.19)), (0.5, (0.35, 0.39, 0.23)),
        (0.66, (0.41, 0.45, 0.27)), (0.82, (0.47, 0.51, 0.31))]
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/tree_linden"
VERSION = "v7"


def build():
    sc = L.work_scene("TreeLinden")
    col = sc.collection
    m_bark = L.material("TL_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.6)
    m_leaf = C.leaf_material("TL_Leaf", LEAF, scale=0.7, dab_scale=1.6)

    # --- ствол: две пряди, перевитые на полвитка, расходятся к развилке ---
    bm = bmesh.new()
    F = P['fork']
    for k in (0, 1):
        sgn = -1 if k == 0 else 1
        ctrl = []
        for i in range(8):
            t = i / 7
            a = (math.pi if k == 0 else 0.0) - P['turns'] * 2 * math.pi * (1 - t) * sgn
            ro = P['strand_off'] * (1 - 0.3 * t)
            ctrl.append(Vector((ro * math.cos(a) + sgn * P['strand_spread'] * t * t, ro * math.sin(a), F * t - (0.05 if i == 0 else 0))))
        r0, r1 = P['strand_r']

        def rad(u, r0=r0, r1=r1):
            return r0 + (r1 - r0) * u + P['flare'] * max(0.0, 1 - u / P['flare_h']) ** 2
        C.bark_tube(bm, ctrl, rad, seg=P['trunk_seg'], step=0.18, ridges=P['ridges'], ridge_amp=P['ridge_amp'],
                    ridge_fn=lambda u: 0.35 + P['ridge_base'] * max(0.0, 1 - u / 0.2), twist=P['ridge_twist'] * sgn, seed=k)
    for i, (ang, reach, rr) in enumerate(P['roots']):
        d = Vector((math.cos(ang), math.sin(ang), 0))
        ctrl = [d * 0.2 + Vector((0, 0, 0.75)), d * (reach * 0.55) + Vector((0, 0, 0.2)), d * reach + Vector((0, 0, 0.02))]
        C.bark_tube(bm, ctrl, lambda u, rr=rr: rr * (1 - 0.6 * u), seg=8, step=0.2, ridges=2, ridge_amp=0.12, seed=10 + i)
    limb_pts = []
    for ctrl, (ra, rb) in P['limbs']:
        limb_pts.append(C.bark_tube(bm, ctrl, (ra, rb), seg=P['limb_seg'], step=0.2, ridges=3, ridge_amp=0.1, twist=1.5,
                                    cap0=True))
    L.new_object(col, "Trunk", bm, [m_bark])

    # --- тонкие ветки ---
    bm = bmesh.new()
    for li, u, end in P['twigs']:
        pts = limb_pts[li]
        p0 = pts[int(u * (len(pts) - 1))]
        mid = p0.lerp(Vector(end), 0.5) + Vector((0, 0, 0.25))
        C.bark_tube(bm, [p0, mid, Vector(end)], P['twig_r'], seg=P['twig_seg'], step=0.3)
    L.new_object(col, "Branches", bm, [m_bark])

    # --- крона ---
    C.crown(col, "Crown", [dict(c) for c in P['clouds']], m_leaf, defaults=P['cloud'])
    return sc


sc = build()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("FIT", C.fit_bbox(objs, P['dims']))
print("TRUNK_R", C.radius_at([sc.collection.objects["Trunk"]], 0.7, 1.2))
print("TRIS", FS.tri_count(sc, objs))
A.preview_ao(sc, 1.0)
EXPORT = globals().get("EXPORT") or L.want_export()
H = P['dims'][2]
result = L.finish(sc, "TreeLinden", P, ("Trunk",), CONCEPT_DIR, target=(0, 0, H * 0.48), dist=17.0, views=(0, 35), height=0.3,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature", "sockets": {}})
print("RESULT", result)
