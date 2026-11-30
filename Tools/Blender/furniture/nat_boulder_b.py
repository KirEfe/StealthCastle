"""Вариант валуна (Boulder_B): плоский широкий валун, мох шапкой только с одного бока (+X, к свету).

Тот же приём, что nat_boulder.py (рубленая масса + вздутие мха одной сеткой), но масса низкая и широкая (лежит,
а не стоит), сколы крупнее, мох не по кругу, а языком-шапкой на правом плече и вниз по правому боку.
Тон — чуть теплее серый. Одна сетка, толстый контур ("single": "frame").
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
    dims=(1.8, 1.4, 0.8),             # плоский широкий валун (база 1,36×1,30×1,24)
    rock=(1.3, 1.0, 0.62), subdiv=4, amp=0.14, freq=1.0, belly=0.1, belly_at=-0.3, squash_top=0.25, boxy=2.4, resample=5,
    chops=8, chop_depth=(0.82, 0.93), chop_up=0.1, chop_max_nz=0.5, seed=17,
    mottle=(0.08, 2.0),
    # мох: шапка на стороне +X — порог по высоте опускается к +X (side: центр, ширина перехода в долях полуоси X)
    moss_z=0.5, moss_side=(0.1, 0.6), moss_drop=0.55, moss_edge=0.07, moss_sharp=4.0, moss_wave=(0.08, 2.4),
    moss_thick=0.06, moss_lump=(0.07, 4.5),
    fleck_band=0.14,
    tex_mix=0.18, uv_scale=0.3,
    crack=(1.5, 0.018, 0.26, 0.2),
    ink=0.05, ink_fine=0.02,
)
# чуть теплее базового (у базы голубовато-серый)
STONE_TOP = (0.53, 0.55, 0.58)
STONE_MID = (0.42, 0.44, 0.48)
STONE_LOW = (0.29, 0.31, 0.35)
MOSS_DARK = (0.25, 0.32, 0.12)
MOSS = (0.37, 0.45, 0.18)
MOSS_LIGHT = (0.54, 0.60, 0.34)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/boulder_round"


def moss_mask(p, H, hx):
    """1 — мох, 0 — камень: порог по высоте ниже на стороне +X (шапка на одном плече, без мха слева)."""
    wa, wf = P['moss_wave']
    sc_, sw = P['moss_side']
    side = R.smooth(sc_ - sw, sc_ + sw, p.x / hx)                 # 0 слева … 1 справа
    zt = H * (1.15 - (1.15 - P['moss_z']) * side) - P['moss_drop'] * H * 0.5 * side * R.smooth(0.6, 1.0, p.x / hx)
    zt += wa * H * R.n3(p, wf, seed=11)
    return R.smooth(zt - P['moss_edge'] * H, zt + P['moss_edge'] * H, p.z)


def build():
    sc = L.work_scene("Boulder_B")
    col = sc.collection
    bm = R.chunk_rock(P['rock'], P['seed'], subdiv=P['subdiv'], amp=P['amp'], freq=P['freq'], chops=P['chops'],
                      depth=P['chop_depth'], up=P['chop_up'], max_nz=P['chop_max_nz'], belly=P['belly'], squash_top=P['squash_top'],
                      boxy=P['boxy'], resample=P['resample'], belly_at=P['belly_at'])
    lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
    hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
    tgt = list(P['dims'])
    tgt[2] -= P['moss_thick'] * 0.7
    for v in bm.verts:
        for i in range(3):
            c = (lo[i] + hi[i]) / 2 if i < 2 else lo[i]
            v.co[i] = (v.co[i] - c) * tgt[i] / (hi[i] - lo[i])
    bm.normal_update()
    H = tgt[2]
    hx = tgt[0] / 2
    la, lf = P['moss_lump']
    bm.verts.index_update()
    masks = [moss_mask(v.co, H, hx) for v in bm.verts]
    for v in bm.verts:
        m = masks[v.index]
        if m > 0:
            k = P['moss_thick'] * m + la * m * (0.5 + 0.5 * R.n3(v.co, lf, seed=5))
            v.co += v.normal * k
    zt = max(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z *= P['dims'][2] / zt
    ob = L.new_object(col, "Boulder", bm, [R.rock_material("NBB_Stone", tex_mix=P['tex_mix'], crack=P['crack'])])
    L.box_uv(ob, grain=2, scale=P['uv_scale'])

    fb = P['fleck_band'] * H

    def paint(p, n, fi, vi):
        t = p.z / H
        base = R.mix(STONE_LOW, STONE_MID, R.smooth(0.0, 0.55, t))
        base = R.mix(base, STONE_TOP, R.smooth(0.5, 0.95, t) * 0.8)
        base = R.scale(base, 1 + P['mottle'][0] * R.n3(p, P['mottle'][1], 3))
        m = R.smooth(0.0, 1.0, (masks[vi] - 0.5) * P['moss_sharp'] + 0.5)
        mc = R.mix(MOSS_DARK, MOSS, R.smooth(-0.2, 0.9, n.z))
        mc = R.mix(mc, MOSS_LIGHT, 0.35 * max(0.0, R.n3(p, 9.0, 2)))
        # крапины лишайника у края шапки (только со стороны мха)
        band = R.smooth(0.0, 0.5, p.x / hx) * R.smooth(P['moss_z'] * H - fb * 2, P['moss_z'] * H - fb * 0.6, p.z)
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
result = L.finish(sc, "Boulder_B", P, ("Boulder",), CONCEPT_DIR, target=(0, 0, 0.4), dist=5.0,
                  views=(-20, 30), height=0.45, version="B_v2", export=EXPORT,
                  meta={"collider": "capsule", "like": "Boulder", "ink": "nature", "single": "frame",
                        "radius": round(0.45 * min(P['dims'][:2]), 2)})
print("RESULT", result)
