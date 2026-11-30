"""Груда из четырёх камней с шапками мха (концепт ArtSource/Generated/Props/rock_cluster). Замена RockCluster_Hunyuan.

Крупный камень сзади по центру, средний справа, поменьше слева и маленький спереди. Каждый — округлая масса с
рублеными плоскостями сколов (nat_parts_rocks.chunk_rock), тёмно-серый, сверху — шапка мха (только цвет) со
светлой каймой камня под ней. Толстый контур — два крупных камня (Frame); два мелких — тонкий (Contents): толстая кайма 5 см на камнях
0,3 м сливалась у земли с соседней в чёрное пятно.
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
    dims=(1.16, 1.13, 0.59),          # габарит старой модели X, Y, Z
    # камни: размер (X, Y, Z), центр по X/Y, поворот вокруг Z (°), сид, высота края мха (доля высоты камня)
    stones=[
        dict(name="RockBig", size=(0.66, 0.56, 0.59), xy=(-0.04, 0.26), rz=8, seed=21, moss=0.66),
        dict(name="RockRight", size=(0.58, 0.5, 0.43), xy=(0.31, 0.02), rz=-14, seed=22, moss=0.62),
        dict(name="RockLeft", size=(0.5, 0.44, 0.36), xy=(-0.33, -0.12), rz=20, seed=23, moss=0.62),
        dict(name="RockFront", size=(0.44, 0.38, 0.28), xy=(0.02, -0.37), rz=-6, seed=24, moss=0.6),
    ],
    subdiv=3, amp=0.1, freq=1.3, chops=10, chop_depth=(0.74, 0.86), chop_up=0.3, chop_max_nz=0.85, boxy=2.2,
    belly=0.14, belly_at=-0.25, squash_top=0.3, resample=4,
    moss_wave=(0.07, 5.0), moss_edge=0.03, rim=0.09,    # волна края мха; ширина светлой каймы под мхом (доля высоты)
    mottle=(0.08, 4.0),
    tex_mix=0.15, uv_scale=0.6,
    crack=None,
    ink=0.05, ink_fine=0.02,
)
STONE_DARK = (0.20, 0.21, 0.22)
STONE = (0.29, 0.30, 0.31)
STONE_LIGHT = (0.43, 0.45, 0.45)
MOSS_DARK = (0.28, 0.35, 0.12)
MOSS = (0.38, 0.46, 0.17)
MOSS_LIGHT = (0.50, 0.57, 0.25)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/rock_cluster"


def build():
    sc = L.work_scene("RockCluster")
    col = sc.collection
    mat = R.rock_material("NRC_Stone", tex_mix=P['tex_mix'], crack=P['crack'], moss_fleck=(30.0, 0.3))
    items = []
    for s in P['stones']:
        bm = R.chunk_rock(s['size'], s['seed'], subdiv=P['subdiv'], amp=P['amp'], freq=P['freq'], chops=P['chops'],
                          depth=P['chop_depth'], up=P['chop_up'], max_nz=P['chop_max_nz'], belly=P['belly'],
                          squash_top=P['squash_top'], boxy=P['boxy'], resample=P['resample'], belly_at=P['belly_at'])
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
result = L.finish(sc, "RockCluster", P, ("RockBig", "RockRight"), CONCEPT_DIR, target=(0, 0, 0.27), dist=3.6,
                  views=(-12, 35), height=0.35, version="v3", export=EXPORT,
                  meta={"collider": "box", "ink": "nature"})
print("RESULT", result)
