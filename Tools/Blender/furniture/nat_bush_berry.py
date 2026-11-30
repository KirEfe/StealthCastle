"""Ягодный куст (концепт: ArtSource/Generated/Props/bush_b/concept.jpg) — замена BushBerry_Hunyuan.

Приплюснутый купол из 10 гладких объёмных облаков (как крона липы, nat_parts_crown.cloud), разложенных спиралью
по приплюснутой полусфере; нижние садятся на землю сплошным силуэтом; внутри тёмное ядро-заливка. «Перистость» — раскраской: атрибут «shade» (верхняя половина каждого облака светлая, нижняя и щели
тёмные) + крупные мазки 5–10 см, вытянутые вниз (свисающие листья). Ягоды — гладкие шарики парами-тройками в щелях
между облаками, утоплены наполовину. Всё тонкое (одна сетка). Самый массовый предмет (~900 шт.) — ≤ 6 тыс. треуг.
Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as FS  # noqa: E402
import altar_parts as A  # noqa: E402
import nat_parts_crown as C  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

for _m in (L, FS, C):
    importlib.reload(_m)

P = dict(
    # старая модель 1,10 × 1,10 × 1,09; купол шире высоты (концепт ~1,3:1), в допуске ±10 %
    dims=(1.18, 1.18, 0.98),
    fill=dict(center=(0.0, 0.0, 0.3), size=(0.85, 0.85, 0.6), res=4, lumps=6, lump_r=(0.35, 0.45), seed=1),
    # облака по приплюснутой полусфере (спираль Фибоначчи): сколько, радиус по горизонтали и вертикали, высота центра,
    # нижняя граница направлений, размер облака, частота сетки
    shell=dict(n=10, rh=0.34, rv=0.36, cz=0.45, z_min=-0.45, size=(0.6, 0.6, 0.5), res=5),
    cloud=dict(lumps=9, lump_r=(0.32, 0.45), core=0.72, z_lo=-0.4, k=0.025, amp=0.07, freq=4.0, flat=0.5, squash=0.45),
    # раскраска облака: shade = s0 + (s1 − s0)·(0,5 + slope·z_норм), z_норм = −1 (низ) … 1 (макушка)
    shade=(0.0, 1.0), shade_slope=0.8, ring_dark=(0.85, 1.0),       # множитель shade: нижние облака, верхние
    # ягоды: группы (угол, высота луча, кол-во), радиус, насколько утоплены (доля радиуса)
    berry_groups=((-1.3, 0.62, 3), (-2.2, 0.5, 2), (-0.4, 0.75, 2), (0.9, 0.58, 2), (2.6, 0.66, 2), (-1.9, 0.85, 2)),
    berry_r=0.022, berry_sink=0.5, berry_seg=(8, 6), seed=4,
    ink=0.02, ink_fine=0.02,
)
LEAF = [(0.0, (0.11, 0.22, 0.24)), (0.3, (0.17, 0.30, 0.31)), (0.45, (0.30, 0.43, 0.38)),
        (0.6, (0.47, 0.57, 0.46)), (0.74, (0.62, 0.70, 0.55))]
BERRY = (0.46, 0.07, 0.13)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/bush_b"
VERSION = "v17"


def add_cloud(bm, center, size, mult, **kw):
    vs = C.cloud(bm, center, size, **kw)
    c, hz = Vector(center), size[2] * 0.5
    s0, s1 = P['shade']
    C._shade(bm, vs, lambda v: mult * max(0.0, min(1.0, s0 + (s1 - s0) * (0.5 + P['shade_slope'] * (v.co.z - c.z) / hz))))


def build():
    sc = L.work_scene("BushBerry")
    col = sc.collection
    m_leaf = C.leaf_material("BB_Leaf", LEAF, scale=7.0, dab_scale=11.0, w_up=0.3, w_noise=0.8, w_dab=0.15, bias=-0.2,
                             attr="shade", w_attr=1.1, stretch=(1.0, 1.0, 0.4))
    m_berry = L.material("BB_Berry", BERRY, rough=0.5)

    bm = bmesh.new()
    C.shade_layer(bm)
    vs = C.cloud(bm, **P['fill'])
    C._shade(bm, vs, 0.0)
    sh = P['shell']
    ga = math.pi * (3 - math.sqrt(5))
    for i in range(sh['n']):
        z = 1.0 - (i + 0.5) / sh['n'] * (1.0 - sh['z_min'])
        rr = math.sqrt(max(0.0, 1 - z * z))
        c = (math.cos(i * ga) * rr * sh['rh'], math.sin(i * ga) * rr * sh['rh'], sh['cz'] + z * sh['rv'])
        add_cloud(bm, c, sh['size'], P['ring_dark'][0 if z < 0 else 1], **dict(P['cloud'], res=sh['res'], seed=20 + i))
    leaves = L.new_object(col, "Leaves", bm, [m_leaf])
    for p in leaves.data.polygons:
        p.use_smooth = True

    # ягоды: луч снаружи к оси куста между облаками → точка на листве, шарики утоплены
    bm_l = bmesh.new()
    bm_l.from_mesh(leaves.data)
    bvh = BVHTree.FromBMesh(bm_l)
    rnd = random.Random(P['seed'])
    bm = bmesh.new()
    r0 = P['berry_r']
    for a, z, cnt in P['berry_groups']:
        target = Vector((0, 0, z * 0.7))
        origin = Vector((math.cos(a), math.sin(a), 0.0)) * 2.0 + Vector((0, 0, z + 0.3))
        hit, nrm, _, _ = bvh.ray_cast(origin, (target - origin).normalized())
        if hit is None:
            continue
        side = nrm.cross(Vector((0, 0, 1))).normalized()
        upv = side.cross(nrm).normalized()
        for j in range(cnt):
            r = r0 * rnd.uniform(0.9, 1.1)
            ang = 2 * math.pi * j / cnt + rnd.uniform(-0.3, 0.3)
            off = (side * math.cos(ang) + upv * math.sin(ang)) * (r * 1.05 if cnt > 1 else 0.0)
            res = bmesh.ops.create_uvsphere(bm, u_segments=P['berry_seg'][0], v_segments=P['berry_seg'][1], radius=r)
            for v in res['verts']:
                v.co += hit + off + nrm * (r * (1 - 2 * P['berry_sink']))
    bm_l.free()
    ob = L.new_object(col, "Berries", bm, [m_berry])
    for p in ob.data.polygons:
        p.use_smooth = True
    return sc


sc = build()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("FIT", C.fit_bbox(objs, P['dims']))
print("TRIS", FS.tri_count(sc, objs))
A.preview_ao(sc, 0.2)
EXPORT = globals().get("EXPORT") or L.want_export()
H = P['dims'][2]
# камера — с игровой высоты (сверху ~38°)
result = L.finish(sc, "BushBerry", P, (), CONCEPT_DIR, target=(0, 0, H * 0.4), dist=3.6, views=(0, 35), height=0.8,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature", "sockets": {}})
print("RESULT", result)
