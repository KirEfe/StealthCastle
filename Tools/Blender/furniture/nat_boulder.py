"""Валун с шапкой мха (концепт ArtSource/Generated/Props/boulder_round). Замена Boulder_Hunyuan.

Круглая масса, низ чуть шире (осел), бока — крупные рубленые плиты с тёмными трещинами, сверху — комковатая
шапка мха с языком вниз по лицу и крапинами под ней. Одна сетка: мох — вздутие той же массы (толстый контур
обводит общий силуэт, ничего не торчит), цвет мха — в раскраске.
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
    dims=(1.36, 1.3, 1.24),           # итоговый габарит X, Y, Z: старая модель 1,28×1,29×1,29, концепт ниже и шире (±10 %)
    rock=(1.0, 1.0, 1.22), subdiv=4, amp=0.12, freq=1.1, belly=0.16, belly_at=-0.15, squash_top=0.0, boxy=2.25, resample=5,
    chops=7, chop_depth=(0.86, 0.95), chop_up=0.0, chop_max_nz=0.3, seed=4,
    mottle=(0.07, 2.2),               # пятна тона гуашью: сила, частота
    moss_z=0.76, moss_edge=0.07, moss_sharp=4.0, moss_wave=(0.07, 2.6), moss_thick=0.05, moss_lump=(0.06, 5.0),
    moss_tongue=(0.08, -0.5, 0.18),   # язык мха вниз по лицу: X, глубина спуска (доля высоты), полуширина
    fleck_band=0.16,                  # полоса крапин лишайника под шапкой (доля высоты)
    tex_mix=0.18, uv_scale=0.3,
    crack=(1.35, 0.02, 0.22, 0.25),   # трещины: масштаб Voronoi, ширина, темнота, кривизна
    ink=0.05, ink_fine=0.02,
)
STONE_TOP = (0.53, 0.57, 0.63)
STONE_MID = (0.42, 0.46, 0.52)
STONE_LOW = (0.30, 0.33, 0.39)
MOSS_DARK = (0.24, 0.32, 0.13)
MOSS = (0.35, 0.44, 0.19)
MOSS_LIGHT = (0.52, 0.60, 0.36)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/boulder_round"


def moss_mask(p, H):
    """1 — шапка мха, 0 — камень; порог по высоте с волной и языком вниз спереди."""
    wa, wf = P['moss_wave']
    zt = P['moss_z'] * H + wa * H * R.n3(p, wf, seed=11)
    tx, td, tw = P['moss_tongue']
    if p.y < 0:   # язык мха по лицу (−Y)
        zt += td * H * 0.35 * math.exp(-((p.x - tx) / tw) ** 2) * min(1.0, -p.y / (0.3 * H))
    return R.smooth(zt - P['moss_edge'] * H, zt + P['moss_edge'] * H, p.z)


def build():
    sc = L.work_scene("Boulder")
    col = sc.collection
    bm = R.chunk_rock(P['rock'], P['seed'], subdiv=P['subdiv'], amp=P['amp'], freq=P['freq'], chops=P['chops'],
                      depth=P['chop_depth'], up=P['chop_up'], max_nz=P['chop_max_nz'], belly=P['belly'], squash_top=P['squash_top'],
                      boxy=P['boxy'], resample=P['resample'], belly_at=P['belly_at'])
    # в габарит
    lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
    hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
    tgt = list(P['dims'])
    tgt[2] -= P['moss_thick'] * 0.7          # шапка добавит высоты
    for v in bm.verts:
        for i in range(3):
            c = (lo[i] + hi[i]) / 2 if i < 2 else lo[i]
            v.co[i] = (v.co[i] - c) * tgt[i] / (hi[i] - lo[i])
    bm.normal_update()
    H = tgt[2]
    # шапка мха: вздутие по нормали с комками
    la, lf = P['moss_lump']
    bm.verts.index_update()
    masks = [moss_mask(v.co, H) for v in bm.verts]     # маска — до вздутия (раскраска совпадает с формой)
    for v in bm.verts:
        m = masks[v.index]
        if m > 0:
            k = P['moss_thick'] * m + la * m * (0.5 + 0.5 * R.n3(v.co, lf, seed=5))
            v.co += v.normal * k
    zt = max(v.co.z for v in bm.verts)
    for v in bm.verts:                         # высота с шапкой — ровно по габариту
        v.co.z *= P['dims'][2] / zt
    ob = L.new_object(col, "Boulder", bm, [R.rock_material("NB_Stone", tex_mix=P['tex_mix'], crack=P['crack'])])
    L.box_uv(ob, grain=2, scale=P['uv_scale'])

    fb = P['fleck_band'] * H

    def paint(p, n, fi, vi):
        t = p.z / H
        base = R.mix(STONE_LOW, STONE_MID, R.smooth(0.0, 0.55, t))
        base = R.mix(base, STONE_TOP, R.smooth(0.5, 0.9, t) * 0.8)
        base = R.scale(base, 1 + P['mottle'][0] * R.n3(p, P['mottle'][1], 3))
        m = R.smooth(0.0, 1.0, (masks[vi] - 0.5) * P['moss_sharp'] + 0.5)
        mc = R.mix(MOSS_DARK, MOSS, R.smooth(-0.2, 0.9, n.z))
        mc = R.mix(mc, MOSS_LIGHT, 0.35 * max(0.0, R.n3(p, 9.0, 2)))
        # крапины лишайника под шапкой
        zt = P['moss_z'] * H
        band = R.smooth(zt - fb, zt - fb * 0.3, p.z)
        fleck = band * R.smooth(0.35, 0.45, R.n3(p, 7.0, 9))
        m = max(m, fleck)
        return R.mix(base, mc, m), m
    R.paint_corners(ob, paint)
    return sc


sc = build()
EXPORT = globals().get("EXPORT") or L.want_export()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
tris, dims, lo = R.stats(objs)
print("TRIS", tris, "DIMS", dims, "LO", lo)
A.preview_ao(sc)
result = L.finish(sc, "Boulder", P, ("Boulder",), CONCEPT_DIR, target=(0, 0, 0.62), dist=4.6,
                  views=(-20, 30), height=0.3, version="v11", export=EXPORT,
                  meta={"collider": "box", "ink": "nature", "single": "frame"})
print("RESULT", result)
