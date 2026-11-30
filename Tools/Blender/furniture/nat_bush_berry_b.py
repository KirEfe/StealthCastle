"""Вариант ягодного куста BushBerry_B (база — nat_bush_berry.py, концепт bush_b): низкий и широкий, вытянут по X,
один конец выше и толще, другой сходит на нет — «наплыв» вдоль земли. Облака — те же гладкие (nat_parts_crown.cloud),
разложены по вытянутому эллипсоиду; ягод меньше. Тон чуть теплее и светлее базового. Всё тонкое (одна сетка).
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
    dims=(1.5, 1.2, 0.7),               # X × Y × Z: низкий, вытянут по X
    fill=dict(center=(0.05, 0.0, 0.2), size=(1.0, 0.75, 0.38), res=4, lumps=6, lump_r=(0.35, 0.45), seed=3),
    # облака по вытянутому эллипсоиду (спираль Фибоначчи): rx/ry — полуоси по горизонтали, rv — по вертикали;
    # tilt — подъём к +X (доля rv на краю), taper — на −X облака мельче (доля размера)
    shell=dict(n=9, rx=0.46, ry=0.3, rv=0.24, cz=0.3, z_min=-0.5, size=(0.62, 0.56, 0.46), res=5,
               tilt=0.7, taper=0.45),
    cloud=dict(lumps=9, lump_r=(0.32, 0.45), core=0.72, z_lo=-0.4, k=0.025, amp=0.07, freq=4.0, flat=0.5, squash=0.45),
    shade=(0.0, 1.0), shade_slope=0.8, ring_dark=(0.85, 1.0),
    # ягод меньше: (угол, высота луча, кол-во)
    berry_groups=((-1.2, 0.45, 2), (-2.1, 0.36, 1), (0.6, 0.5, 2)),
    berry_r=0.026, berry_sink=0.45, berry_seg=(8, 6), seed=7,
    tone=(1.03, 0.03),                   # светлота ×, теплота (+R −B)
    ink=0.02, ink_fine=0.02,
)
LEAF0 = [(0.0, (0.11, 0.22, 0.24)), (0.3, (0.17, 0.30, 0.31)), (0.45, (0.30, 0.43, 0.38)),
         (0.6, (0.47, 0.57, 0.46)), (0.74, (0.62, 0.70, 0.55))]
BERRY = (0.46, 0.07, 0.13)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/bush_b"
VERSION = "B_v3"


def tone(stops, k, warm):
    return [(p, (min(1, c[0] * k + warm), min(1, c[1] * k), max(0, c[2] * k - warm))) for p, c in stops]


LEAF = tone(LEAF0, *P['tone'])


def add_cloud(bm, center, size, mult, **kw):
    vs = C.cloud(bm, center, size, **kw)
    c, hz = Vector(center), size[2] * 0.5
    s0, s1 = P['shade']
    C._shade(bm, vs, lambda v: mult * max(0.0, min(1.0, s0 + (s1 - s0) * (0.5 + P['shade_slope'] * (v.co.z - c.z) / hz))))


def build():
    sc = L.work_scene("BushBerry_B")
    col = sc.collection
    m_leaf = C.leaf_material("BBB_Leaf", LEAF, scale=7.0, dab_scale=11.0, w_up=0.3, w_noise=0.8, w_dab=0.15, bias=-0.2,
                             attr="shade", w_attr=1.1, stretch=(1.0, 1.0, 0.4))
    m_berry = L.material("BBB_Berry", BERRY, rough=0.5)

    bm = bmesh.new()
    C.shade_layer(bm)
    vs = C.cloud(bm, **P['fill'])
    C._shade(bm, vs, 0.0)
    sh = P['shell']
    ga = math.pi * (3 - math.sqrt(5))
    for i in range(sh['n']):
        z = 1.0 - (i + 0.5) / sh['n'] * (1.0 - sh['z_min'])
        rr = math.sqrt(max(0.0, 1 - z * z))
        ux, uy = math.cos(i * ga) * rr, math.sin(i * ga) * rr
        k = 1.0 + sh['taper'] * 0.5 * ux                   # +X крупнее, −X мельче
        c = (ux * sh['rx'], uy * sh['ry'], sh['cz'] + z * sh['rv'] * k + sh['tilt'] * sh['rv'] * ux * max(z, 0.0))
        size = tuple(s * k for s in sh['size'])
        add_cloud(bm, c, size, P['ring_dark'][0 if z < 0 else 1], **dict(P['cloud'], res=sh['res'], seed=40 + i))
    leaves = L.new_object(col, "Leaves", bm, [m_leaf])
    for p in leaves.data.polygons:
        p.use_smooth = True

    bm_l = bmesh.new()
    bm_l.from_mesh(leaves.data)
    bvh = BVHTree.FromBMesh(bm_l)
    rnd = random.Random(P['seed'])
    bm = bmesh.new()
    r0 = P['berry_r']
    for a, z, cnt in P['berry_groups']:
        target = Vector((0, 0, z * 0.6))
        origin = Vector((math.cos(a), math.sin(a), 0.0)) * 2.0 + Vector((0, 0, z + 0.2))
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
result = L.finish(sc, "BushBerry_B", P, (), CONCEPT_DIR, target=(0, 0, H * 0.4), dist=4.2, views=(0, 35), height=0.8,
                  version=VERSION, export=EXPORT,
                  meta={"collider": "capsule", "like": "BushBerry", "ink": "nature", "radius": 0.55, "sockets": {}})
print("RESULT", result)
