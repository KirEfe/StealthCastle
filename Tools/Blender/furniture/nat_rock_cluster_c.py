"""Вариант груды камней (RockCluster_C): россыпь из шести мелких плоских камней, почти вросших в землю (~1,4 × 1,2 × 0,3 м).

Те же камни, что в nat_rock_cluster.py (chunk_rock со сколами, шапки мха цветом, светлая кайма), но низкие и
плоские, утоплены в землю (sink — низ срезан глубоко, самое широкое место у земли), разбросаны с промежутками.
Все камни мельче 0,3 м по высоте — всё тонким контуром (frame_prefixes пусто): толстая кайма у земли слиплась бы
в чёрное. Тон чуть холоднее и светлее базового, мха меньше.
"""
import importlib
import math
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import altar_parts as A  # noqa: E402
import furn_lib as L  # noqa: E402
import nat_parts_rocks as R  # noqa: E402

importlib.reload(L)
importlib.reload(A)
importlib.reload(R)

P = dict(
    dims=(1.4, 1.2, 0.3),             # россыпь (база 1,16×1,13×0,59)
    # камни: размер (X, Y, Z), центр по X/Y, поворот вокруг Z (°), сид, высота края мха (доля высоты камня)
    stones=[
        dict(name="Stone1", size=(0.6, 0.48, 0.3), xy=(-0.3, 0.2), rz=18, seed=61, moss=0.78),
        dict(name="Stone2", size=(0.48, 0.38, 0.22), xy=(0.32, 0.3), rz=-25, seed=62, moss=0.78),
        dict(name="Stone3", size=(0.42, 0.34, 0.19), xy=(0.36, -0.2), rz=40, seed=63, moss=0.85),
        dict(name="Stone4", size=(0.36, 0.28, 0.15), xy=(-0.4, -0.28), rz=-10, seed=64, moss=0.78),
        dict(name="Stone5", size=(0.28, 0.24, 0.12), xy=(-0.02, -0.38), rz=60, seed=65, moss=0.88),
        dict(name="Stone6", size=(0.24, 0.2, 0.1), xy=(0.04, 0.02), rz=5, seed=66, moss=0.95),
    ],
    sink=0.2,                        # насколько камень утоплен (доля высоты заготовки): широкое место у земли
    subdiv=3, amp=0.1, freq=1.3, chops=10, chop_depth=(0.74, 0.86), chop_up=0.3, chop_max_nz=0.85, boxy=2.8,
    belly=0.18, belly_at=-0.5, squash_top=0.0, resample=3,
    moss_wave=(0.07, 5.0), moss_edge=0.03, rim=0.09,    # волна края мха; ширина светлой каймы под мхом (доля высоты)
    mottle=(0.08, 4.0),
    tex_mix=0.15, uv_scale=0.6,
    crack=None,
    ink=0.05, ink_fine=0.02,
)
# чуть холоднее и светлее базового
STONE_DARK = (0.22, 0.24, 0.26)
STONE = (0.32, 0.34, 0.37)
STONE_LIGHT = (0.47, 0.50, 0.53)
MOSS_DARK = (0.28, 0.35, 0.12)
MOSS = (0.38, 0.46, 0.17)
MOSS_LIGHT = (0.50, 0.57, 0.25)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/rock_cluster"


def build():
    sc = L.work_scene("RockCluster_C")
    col = sc.collection
    mat = R.rock_material("NRCC_Stone", tex_mix=P['tex_mix'], crack=P['crack'], moss_fleck=(30.0, 0.3))
    items = []
    for s in P['stones']:
        bm = R.chunk_rock(s['size'], s['seed'], subdiv=P['subdiv'], amp=P['amp'], freq=P['freq'], chops=P['chops'],
                          depth=P['chop_depth'], up=P['chop_up'], max_nz=P['chop_max_nz'], belly=P['belly'],
                          squash_top=P['squash_top'], boxy=P['boxy'], resample=P['resample'], belly_at=P['belly_at'],
                          sink=P['sink'] * s['size'][2])
        # в свой размер (шум и сколы меняют габарит)
        lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
        hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
        for v in bm.verts:
            for i in range(3):
                c = (lo[i] + hi[i]) / 2 if i < 2 else lo[i]
                v.co[i] = (v.co[i] - c) * s['size'][i] / (hi[i] - lo[i])
        R.place(bm, (*s['xy'], 0.0), rz=math.radians(s['rz']))
        items.append((s, bm))
    # общий габарит → старый
    lo = [min(min(v.co[i] for v in bm.verts) for _, bm in items) for i in range(3)]
    hi = [max(max(v.co[i] for v in bm.verts) for _, bm in items) for i in range(3)]
    k = [P['dims'][i] / (hi[i] - lo[i]) for i in range(3)]
    c = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]
    # центр масс (по площади граней) → (0, 0)
    sw = sx = sy = 0.0
    for s, bm in items:
        for f in bm.faces:
            a = f.calc_area() * (s['size'][0] * s['size'][1] * s['size'][2]) ** (1 / 3)   # крупный камень весомее
            ce = f.calc_center_median()
            sw += a
            sx += a * (ce.x - c[0]) * k[0]
            sy += a * (ce.y - c[1]) * k[1]
    c[0] += sx / sw / k[0]
    c[1] += sy / sw / k[1]
    for s, bm in items:
        for v in bm.verts:
            for i in range(3):
                v.co[i] = (v.co[i] - c[i]) * k[i]
        bm.normal_update()
        H = s['size'][2] * k[2]
        ob = L.new_object(col, s['name'], bm, [mat])
        L.box_uv(ob, grain=2, scale=P['uv_scale'])

        def paint(p, n, fi, vi, H=H, s=s):
            t = p.z / H
            base = R.mix(STONE_DARK, STONE, R.smooth(0.0, 0.6, t))
            base = R.mix(base, STONE_LIGHT, 0.35 * R.smooth(0.3, 0.9, n.z))
            base = R.scale(base, 1 + P['mottle'][0] * R.n3(p, P['mottle'][1], s['seed']))
            wa, wf = P['moss_wave']
            zt = s['moss'] + wa * R.n3(p, wf, seed=s['seed'] + 40)
            e = P['moss_edge']
            m = R.smooth(zt - e, zt + e, t) * R.smooth(0.15, 0.5, n.z + 0.25 * R.n3(p, 4.0, s['seed']))
            rim = R.smooth(zt - P['rim'], zt - e, t) * (1 - m)          # светлая кайма камня под мхом
            base = R.mix(base, STONE_LIGHT, 0.6 * rim)
            mc = R.mix(MOSS_DARK, MOSS, R.smooth(0.0, 0.8, n.z))
            mc = R.mix(mc, MOSS_LIGHT, 0.5 * max(0.0, R.n3(p, 7.0, s['seed'] + 2)))
            return R.mix(base, mc, m), m
        R.paint_corners(ob, paint)
    return sc


sc = build()
EXPORT = globals().get("EXPORT") or L.want_export()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
tris, dims, lo = R.stats(objs)
print("TRIS", tris, "DIMS", dims, "LO", lo)
A.preview_ao(sc)
result = L.finish(sc, "RockCluster_C", P, (), CONCEPT_DIR, target=(0, 0, 0.12), dist=3.8,
                  views=(-12, 35), height=0.5, version="C_v2", export=EXPORT,
                  meta={"collider": "capsule", "like": "RockCluster", "ink": "nature",
                        "radius": round(0.45 * min(P['dims'][:2]), 2)})
print("RESULT", result)
