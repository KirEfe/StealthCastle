"""Вариант высокого камня (RockTall_B): одна наклонная плита-останец с косой трещиной, мох в трещине.

Тот же тёсаный камень, что в nat_rock_tall.py (nat_parts_rocks.hewn_block: рубленые рёбра и углы, голубой верх,
тёплые бока), но не стопка из трёх плит, а одна высокая плита, вросшая в землю и завалившаяся назад и вбок.
Трещина — плита разрезана косой плоскостью на два куска с щелью: толстый контур верхнего куска ложится на
нижний и рисует трещину; мох — по краю щели и языками вниз. Тон чуть холоднее базового. Одна сетка ("single").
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
    dims=(1.2, 1.6, 1.9),             # наклонная плита (база — стопка 1,55×1,80×2,22)
    slab=(0.62, 1.5, 2.3), seed=41, cuts=(3, 5, 7), edge=(0.07, 0.2), corner=(0.14, 0.34), amp=0.035, freq=1.4,
    chops=8, chop_depth=(0.96, 1.12),  # лишние сколы по углам (доли полуосей эллипсоида; > 1 — режут только углы блока)
    skew=(0.0, 0.07),                 # верх плиты чуть смещён (неровный останец)
    rot=(-6, 19, 6),                  # наклон: чуть назад, вбок (широкая грань плиты смотрит по ±X), поворот вокруг Z (°)
    bury=0.3,                         # на сколько низ ушёл в землю (м, до подгонки габарита)
    crack=((0.0, 0.6, 1.0), 0.1, 0.04),   # трещина: нормаль плоскости (в осях плиты), смещение от центра (м), ширина щели (м)
    moss_crack=(0.1, 0.3, 0.07),     # мох у трещины: выше щели (м), ниже (языки, м), волна
    moss_tongue=(0.3, 0.05, 3.0),    # языки вниз: длина, порог шума, частота
    mottle=(0.08, 2.0), facet=0.025,
    tex_mix=0.12, uv_scale=0.5,
    crack_tex=(0.9, 0.012, 0.35, 0.2),
    ink=0.05, ink_fine=0.02,
)
# чуть холоднее базового
BLUE = (0.55, 0.64, 0.71)
BLUE_DARK = (0.36, 0.44, 0.52)
WARM = (0.62, 0.60, 0.53)
WARM_DARK = (0.44, 0.43, 0.39)
MOSS_DARK = (0.27, 0.32, 0.10)
MOSS = (0.42, 0.46, 0.16)
MOSS_LIGHT = (0.56, 0.58, 0.26)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/rock_tall"


def build():
    import bmesh
    from mathutils import Vector
    sc = L.work_scene("RockTall_B")
    col = sc.collection
    mat = R.rock_material("NRTB_Stone", tex_mix=P['tex_mix'], crack=P['crack_tex'])
    cn, cd, gap = P['crack']
    n = Vector(cn).normalized()
    pieces = []
    for name, sign in (("RockLow", 1), ("RockHigh", -1)):
        bm = R.hewn_block(P['slab'], P['seed'], cuts=P['cuts'], edge=P['edge'], corner=P['corner'],
                          amp=P['amp'], freq=P['freq'], skew=P['skew'])
        R.chop(bm, R.rock_planes(P['slab'], P['seed'], P['chops'], P['chop_depth'], up=0.2))
        R.chop(bm, [(n * sign, cd * sign)])
        R.finalize(bm)
        bm.verts.index_update()
        # расстояние до трещины (со знаком: > 0 — выше щели) — до сдвига и поворота, для раскраски
        dist = [v.co.dot(n) - cd for v in bm.verts]
        if sign < 0:
            for v in bm.verts:
                v.co += n * gap
        rx, ry, rz = (math.radians(a) for a in P['rot'])
        R.place(bm, (0, 0, 0), rx, ry, rz)
        pieces.append((name, bm, dist))
    # в землю: низ на −bury, срез по z = 0
    zmin = min(min(v.co.z for v in bm.verts) for _, bm, _ in pieces)
    for name, bm, dist in pieces:
        for v in bm.verts:
            v.co.z -= zmin + P['bury']
    for name, bm, dist in pieces:
        keep = {v: d for v, d in zip(bm.verts, dist)}
        R.chop(bm, [(Vector((0, 0, -1)), 0.0)])
        R.finalize(bm)
        # раскраске нужны расстояния и для новых вершин среза — пересчёт по ближайшей старой не нужен:
        # срез у земли далеко от трещины, ставим «далеко»
        bm.verts.index_update()
        dist[:] = [keep.get(v, -9.0) for v in bm.verts]
    # габарит → целевой; центр масс (площади граней) → (0, 0)
    lo = [min(min(v.co[i] for v in bm.verts) for _, bm, _ in pieces) for i in range(3)]
    hi = [max(max(v.co[i] for v in bm.verts) for _, bm, _ in pieces) for i in range(3)]
    k = [P['dims'][i] / (hi[i] - lo[i]) for i in range(3)]
    for _, bm, _ in pieces:
        for v in bm.verts:
            for i in range(3):
                v.co[i] = (v.co[i] - (lo[i] if i == 2 else 0.0)) * k[i]
        bm.normal_update()
    sw, sx, sy = 0.0, 0.0, 0.0
    for _, bm, _ in pieces:
        for f in bm.faces:
            a = f.calc_area()
            c = f.calc_center_median()
            sw += a
            sx += a * c.x
            sy += a * c.y
    cx, cy = sx / sw, sy / sw
    objs = []
    for name, bm, dist in pieces:
        for v in bm.verts:
            v.co.x -= cx
            v.co.y -= cy
        bm.normal_update()
        ob = L.new_object(col, name, bm, [mat])
        L.box_uv(ob, grain=2, scale=P['uv_scale'])
        objs.append((ob, dist))

    up_k, down_k, wa = P['moss_crack']
    td, tt, tf = P['moss_tongue']

    def make_paint(dist):
        def paint(p, nn, fi, vi):
            up = R.smooth(0.35, 0.8, nn.z)
            side = 0.6 * R.smooth(0.2, 0.8, -nn.y) * (1 - up)
            blue = max(up, side * 0.85)
            light = R.mix(WARM, BLUE, blue)
            dark = R.mix(WARM_DARK, BLUE_DARK, blue)
            base = R.mix(dark, light, R.smooth(-0.7, 0.3, nn.z - 0.25 * nn.x))
            base = R.scale(base, (1 + P['mottle'][0] * R.n3(p, P['mottle'][1], 3)) * R.face_jitter(fi, P['facet']))
            base = R.scale(base, 0.85 + 0.15 * R.smooth(0.0, 0.8, p.z))
            d = dist[vi]
            w = wa * R.n3(p, 3.0, seed=12)
            tongue = td * R.smooth(tt, tt + 0.2, R.n3((p.x, p.y, 0), tf, seed=7))
            reach = down_k + w + tongue
            m = R.smooth(-reach - 0.04, -reach + 0.04, d) * (1 - R.smooth(up_k + w - 0.03, up_k + w + 0.03, d))
            # мох у земли — клочки на нижнем краю
            m = max(m, R.smooth(0.2, 0.0, p.z) * R.smooth(0.1, 0.4, R.n3(p, 5.0, 8)))
            mc = R.mix(MOSS_DARK, MOSS, R.smooth(-0.3, 0.8, nn.z))
            mc = R.mix(mc, MOSS_LIGHT, 0.45 * max(0.0, R.n3(p, 8.0, 2)))
            m = R.smooth(0.35, 0.6, m + 0.25 * R.n3(p, 6.0, 4))
            return R.mix(base, mc, m), m
        return paint

    for ob, dist in objs:
        R.paint_corners(ob, make_paint(dist))
    return sc


sc = build()
EXPORT = globals().get("EXPORT") or L.want_export()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
tris, dims, lo = R.stats(objs)
print("TRIS", tris, "DIMS", dims, "LO", lo)
A.preview_ao(sc)
result = L.finish(sc, "RockTall_B", P, ("Rock",), CONCEPT_DIR, target=(0, 0, 0.95), dist=6.6,
                  views=(48, -30), height=0.3, version="B_v3", export=EXPORT,
                  meta={"collider": "capsule", "like": "RockTall", "ink": "nature", "single": "frame",
                        "radius": round(0.45 * min(P['dims'][:2]), 2)})
print("RESULT", result)
