"""Высокий камень-стопка (концепт ArtSource/Generated/Props/rock_tall). Замена RockTall_Hunyuan.

Три тёсаных плиты одна на другой: широкое основание с отколотым боком слева, средний блок и верхняя плита с
наклоном. Грани рубленые (плоские сколы), верх и торцы голубовато-серые, лица тёплые серо-бежевые; мох — в швах
между плитами и языками вниз. Все плиты — выпуклые массы: толстый контур на всех, одна сетка ("single": "frame").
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
    dims=(1.55, 1.8, 2.22),           # старая модель 1,69×1,97×2,22; след на −9 % уже — стопка стройнее, как на концепте
    # плиты: размер (X, Y, Z), центр, поворот (rx, ry, rz) в градусах, сид, срез рёбер, срез углов, перекос боков
    blocks=[
        dict(name="RockBase", size=(1.4, 1.65, 0.95), loc=(0.1, 0.14, 0.475), rot=(0, 0, 4), seed=3,
             edge=(0.08, 0.2), corner=(0.12, 0.28), skew=(0.0, 0.0)),
        dict(name="RockSide", size=(1.0, 0.36, 0.82), loc=(-0.12, -0.74, 0.41), rot=(-4, 0, -6), seed=8,
             edge=(0.06, 0.14), corner=(0.08, 0.18), skew=(0.0, 0.0)),
        dict(name="RockMid", size=(0.85, 1.38, 0.56), loc=(-0.12, -0.22, 1.22), rot=(-3, 2, -6), seed=5,
             edge=(0.06, 0.16), corner=(0.1, 0.22), skew=(0.0, 0.0)),
        dict(name="RockTop", size=(0.82, 1.42, 0.46), loc=(-0.05, -0.02, 1.76), rot=(10, -4, 5), seed=11,
             edge=(0.07, 0.18), corner=(0.12, 0.26), skew=(0.0, 0.0)),
    ],
    cuts=(5, 5, 3), amp=0.025, freq=1.6,
    seams=(0.95, 1.49),               # высоты швов между плитами (до подгонки габарита), м
    moss_below=0.2, moss_above=0.07, moss_wave=(0.08, 3.0), moss_tongue=(0.22, 0.25, 2.2),  # язык: глубина, порог шума, частота
    mottle=(0.08, 2.0), facet=0.025,   # пятна тона; свой оттенок у каждой грани (мазок)
    tex_mix=0.12, uv_scale=0.5,
    crack=(0.9, 0.012, 0.35, 0.2),
    ink=0.05, ink_fine=0.02,
)
BLUE = (0.57, 0.65, 0.70)
BLUE_DARK = (0.38, 0.45, 0.52)
WARM = (0.66, 0.61, 0.51)
WARM_DARK = (0.47, 0.44, 0.38)
MOSS_DARK = (0.27, 0.32, 0.10)
MOSS = (0.42, 0.46, 0.16)
MOSS_LIGHT = (0.56, 0.58, 0.26)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/rock_tall"


def build():
    sc = L.work_scene("RockTall")
    col = sc.collection
    mat = R.rock_material("NRT_Stone", tex_mix=P['tex_mix'], crack=P['crack'])
    bms = []
    for b in P['blocks']:
        bm = R.hewn_block(b['size'], b['seed'], cuts=P['cuts'], edge=b['edge'], corner=b['corner'],
                          amp=P['amp'], freq=P['freq'], skew=b['skew'])
        rx, ry, rz = (math.radians(a) for a in b['rot'])
        R.place(bm, b['loc'], rx, ry, rz)
        bms.append((b['name'], bm))
    # общий габарит → старый (масштаб по осям, низ на z = 0)
    lo = [min(min(v.co[i] for v in bm.verts) for _, bm in bms) for i in range(3)]
    hi = [max(max(v.co[i] for v in bm.verts) for _, bm in bms) for i in range(3)]
    k = [P['dims'][i] / (hi[i] - lo[i]) for i in range(3)]
    c = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]
    objs = []
    for name, bm in bms:
        for v in bm.verts:
            for i in range(3):
                v.co[i] = (v.co[i] - c[i]) * k[i]
        bm.normal_update()
        ob = L.new_object(col, name, bm, [mat])
        L.box_uv(ob, grain=2, scale=P['uv_scale'])
        objs.append(ob)
    seams = [s * k[2] for s in P['seams']]

    def moss_amount(p, n):
        wa, wf = P['moss_wave']
        best = 0.0
        for s in seams:
            w = wa * R.n3(p, wf, seed=int(s * 10))
            below = s - p.z
            td, tt, tf = P['moss_tongue']
            tongue = td * R.smooth(tt, tt + 0.2, R.n3((p.x, p.y, 0), tf, seed=7))   # языки мха вниз
            reach = P['moss_below'] + w + tongue
            m = R.smooth(-P['moss_above'], -P['moss_above'] + 0.04, below) * (1 - R.smooth(reach - 0.05, reach + 0.03, below))
            best = max(best, m)
        return best * R.smooth(-0.6, -0.2, n.z)

    def paint(p, n, fi, vi):
        up = R.smooth(0.35, 0.8, n.z)
        side = 0.6 * R.smooth(0.2, 0.8, -n.y) * (1 - up)   # торцы к лицу (−Y) голубые, длинные бока тёплые
        blue = max(up, side * 0.85)
        light = R.mix(WARM, BLUE, blue)
        dark = R.mix(WARM_DARK, BLUE_DARK, blue)
        base = R.mix(dark, light, R.smooth(-0.7, 0.3, n.z - 0.25 * n.x))
        base = R.scale(base, (1 + P['mottle'][0] * R.n3(p, P['mottle'][1], 3)) * R.face_jitter(fi, P['facet']))
        base = R.scale(base, 0.85 + 0.15 * R.smooth(0.0, 0.6, p.z))
        m = moss_amount(p, n)
        mc = R.mix(MOSS_DARK, MOSS, R.smooth(-0.3, 0.8, n.z))
        mc = R.mix(mc, MOSS_LIGHT, 0.45 * max(0.0, R.n3(p, 8.0, 2)))
        m = R.smooth(0.35, 0.6, m + 0.25 * R.n3(p, 6.0, 4))
        return R.mix(base, mc, m), m

    for ob in objs:
        R.paint_corners(ob, paint)
    return sc


sc = build()
EXPORT = globals().get("EXPORT") or L.want_export()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
tris, dims, lo = R.stats(objs)
print("TRIS", tris, "DIMS", dims, "LO", lo)
A.preview_ao(sc)
result = L.finish(sc, "RockTall", P, ("Rock",), CONCEPT_DIR, target=(0, 0, 1.1), dist=7.4,
                  views=(48, -30), height=0.22, version="v4", export=EXPORT,
                  meta={"collider": "box", "ink": "nature", "single": "frame"})
print("RESULT", result)
