"""Липа, вариант C (старая, кособокая): шире и ниже базовой TreeLinden, перевитый ствол с наклоном,
крона односторонняя — с одной стороны облака «выпали», видна голая толстая ветвь с сучьями.

Тот же вид и стиль (две пряди ствола, облака кроны, раскраска — nat_parts_crown), другой силуэт: низкий широкий
«зонт», сдвинутый в одну сторону. Листва чуть темнее и холоднее. Толстый контур — ствол с толстыми ветвями (Trunk),
сучья и крона — тонкий. Комель — в начале координат (fit_bbox_pivot), крона смещена от него. Все размеры — в P.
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
    dims=(8.0, 7.0, 6.0),               # габарит варианта X × Y × Z
    fork=2.2,                           # высота развилки прядей
    lean=(0.95, -0.1),                   # наклон ствола: смещение развилки от комля (x, y), м
    strand_off=0.3, strand_spread=0.3, turns=0.6,
    strand_r=(0.37, 0.27), flare=0.13, flare_h=0.3,
    ridges=4, ridge_amp=0.2, ridge_base=0.9, ridge_twist=1.6,
    roots=((0.2, 0.9, 0.34), (1.5, 0.7, 0.3), (2.7, 1.0, 0.36), (3.8, 0.75, 0.3), (5.0, 0.85, 0.32)),
    trunk_seg=12, limb_seg=8, twig_seg=6,
    # толстые ветви (от развилки, развилка смещена на lean): точки, радиус (начало, конец)
    limbs=(
        (((0.95, 0.0, 1.75), (1.9, -0.2, 2.6), (2.9, -0.35, 3.1), (3.6, -0.4, 3.35)), (0.26, 0.11)),
        (((0.8, 0.1, 1.9), (1.2, 1.0, 2.8), (1.7, 1.8, 3.4), (2.1, 2.2, 3.7)), (0.24, 0.10)),
        (((0.7, -0.1, 1.9), (0.9, -1.0, 2.8), (1.1, -1.8, 3.4), (1.2, -2.2, 3.6)), (0.24, 0.10)),
        (((0.75, 0.05, 2.0), (0.8, 0.2, 3.0), (0.6, 0.3, 3.9), (0.4, 0.4, 4.4)), (0.24, 0.10)),
        # голая ветвь — в сторону, где выпала крона
        (((0.5, 0.0, 1.7), (-0.5, -0.1, 2.55), (-1.4, -0.45, 2.75), (-2.3, -0.2, 3.3), (-3.1, -0.4, 3.45)), (0.26, 0.07)),
    ),
    # сучья: (номер толстой ветви, доля по ней, конец)
    twigs=((4, 0.5, (-1.6, 0.7, 3.8)), (4, 0.72, (-2.5, -1.1, 3.9)), (4, 0.88, (-3.3, 0.5, 4.0)),
           (4, 0.35, (-0.9, -1.0, 3.4)),
           (0, 0.6, (3.0, 0.7, 4.0)), (1, 0.5, (0.6, 2.4, 4.0)), (3, 0.6, (-0.3, 0.8, 4.6))),
    twig_r=(0.1, 0.035),
    clouds=(
        dict(center=(0.6, 0.3, 4.75), size=(3.4, 3.2, 2.5), res=9),
        dict(center=(3.1, -0.4, 3.85), size=(3.2, 3.0, 2.4), res=9),
        dict(center=(1.6, 2.0, 4.15), size=(3.2, 3.0, 2.4), res=8),
        dict(center=(1.2, -2.0, 3.9), size=(3.1, 2.9, 2.4), res=9),
        dict(center=(3.3, 1.6, 3.55), size=(2.6, 2.6, 2.1), res=7),
        dict(center=(-0.9, 1.2, 4.3), size=(2.6, 2.4, 2.1), res=7),
    ),
    cloud=dict(lumps=13, lump_r=(0.28, 0.4), core=0.78, z_lo=-0.45, k=0.03, res=8, amp=0.035, flat=0.6, squash=0.5),
    ink=0.05, ink_fine=0.02,
)
BARK = (0.47, 0.44, 0.40)
# базовая палитра липы, сдвинутая темнее и холоднее (~−8 % светлоты, синевы чуть больше)
LEAF = [(0.0, (0.17, 0.22, 0.16)), (0.36, (0.24, 0.30, 0.21)), (0.5, (0.30, 0.36, 0.25)),
        (0.66, (0.36, 0.42, 0.29)), (0.82, (0.42, 0.48, 0.33))]
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/tree_linden"
VERSION = "C_v2"


def build():
    sc = L.work_scene("TreeLinden_C")
    col = sc.collection
    m_bark = L.material("TLC_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.6)
    m_leaf = C.leaf_material("TLC_Leaf", LEAF, scale=0.7, dab_scale=1.6)

    bm = bmesh.new()
    F = P['fork']
    lx, ly = P['lean']
    for k in (0, 1):
        sgn = -1 if k == 0 else 1
        ctrl = []
        for i in range(8):
            t = i / 7
            a = (math.pi if k == 0 else 0.0) - P['turns'] * 2 * math.pi * (1 - t) * sgn
            ro = P['strand_off'] * (1 - 0.3 * t)
            lean = t ** 1.5
            ctrl.append(Vector((ro * math.cos(a) + sgn * P['strand_spread'] * t * t + lx * lean,
                                ro * math.sin(a) + ly * lean, F * t - (0.05 if i == 0 else 0))))
        r0, r1 = P['strand_r']

        def rad(u, r0=r0, r1=r1):
            return r0 + (r1 - r0) * u + P['flare'] * max(0.0, 1 - u / P['flare_h']) ** 2
        C.bark_tube(bm, ctrl, rad, seg=P['trunk_seg'], step=0.18, ridges=P['ridges'], ridge_amp=P['ridge_amp'],
                    ridge_fn=lambda u: 0.35 + P['ridge_base'] * max(0.0, 1 - u / 0.2), twist=P['ridge_twist'] * sgn, seed=k + 3)
    for i, (ang, reach, rr) in enumerate(P['roots']):
        d = Vector((math.cos(ang), math.sin(ang), 0))
        ctrl = [d * 0.2 + Vector((0, 0, 0.75)), d * (reach * 0.55) + Vector((0, 0, 0.2)), d * reach + Vector((0, 0, 0.02))]
        C.bark_tube(bm, ctrl, lambda u, rr=rr: rr * (1 - 0.6 * u), seg=8, step=0.2, ridges=2, ridge_amp=0.12, seed=20 + i)
    limb_pts = []
    for ctrl, (ra, rb) in P['limbs']:
        limb_pts.append(C.bark_tube(bm, ctrl, (ra, rb), seg=P['limb_seg'], step=0.2, ridges=3, ridge_amp=0.1, twist=1.5,
                                    cap0=True))
    L.new_object(col, "Trunk", bm, [m_bark])

    bm = bmesh.new()
    for li, u, end in P['twigs']:
        pts = limb_pts[li]
        p0 = pts[int(u * (len(pts) - 1))]
        mid = p0.lerp(Vector(end), 0.5) + Vector((0, 0, 0.2))
        C.bark_tube(bm, [p0, mid, Vector(end)], P['twig_r'], seg=P['twig_seg'], step=0.3)
    L.new_object(col, "Branches", bm, [m_bark])

    C.crown(col, "Crown", [dict(c, seed=i + 11) for i, c in enumerate(P['clouds'])], m_leaf, defaults=P['cloud'])
    return sc


sc = build()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("FIT", C.fit_bbox_pivot(objs, P['dims']))
print("TRUNK_R", C.radius_at([sc.collection.objects["Trunk"]], 0.7, 1.2))
print("TRIS", FS.tri_count(sc, objs))
A.preview_ao(sc, 1.0)
EXPORT = globals().get("EXPORT") or L.want_export()
H = P['dims'][2]
result = L.finish(sc, "TreeLinden_C", P, ("Trunk",), CONCEPT_DIR, target=(0.5, 0, H * 0.5), dist=18.0, views=(0, 35), height=0.3,
                  version=VERSION, export=EXPORT,
                  meta={"collider": "capsule", "like": "TreeLinden", "ink": "nature", "sockets": {}})
print("RESULT", result)
