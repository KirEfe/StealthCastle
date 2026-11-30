"""Плетень — модуль для повторения (концепт: ArtSource/Generated/Props/wattle_fence/concept.jpg). В Unity — «WattleFence».

Секции ставят в ряд вдоль X с шагом step (1,5 м). В модуле толстый столб только слева (x = −step/2) и посередине,
между ними тонкие колья; правый край — это левый столб следующей секции, поэтому прутья доходят ровно до x = +step/2
и кончаются у «соседнего» столба с той стороны, с какой начинается прут соседа (плетение и волна по высоте
периодичны по шагу) — ряд секций без дыр и двойных столбов.
Прутья — плотные ряды почти без зазоров: тонкий контур каждого прута (2 см) в щелях шире ~1 см слился бы в чёрную кашу.
Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import bpy  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
import yard_parts_wattle as W  # noqa: E402
from mathutils import Vector  # noqa: E402

importlib.reload(L)
importlib.reload(S)
importlib.reload(W)

P = dict(
    step=1.5,                              # шаг модуля по X (столб у соседа — на x = +step/2)
    post_r=0.06, post_h=(1.04, 1.10),      # толстые столбы: радиус; высота левого и среднего
    stake_r=0.033, stake_h=(0.99, 0.96),   # тонкие колья между столбами
    post_seg=8, post_tilt=(0.18, 0.25), post_lean=(0.012, -0.015),
    rows=16, z0=0.15, dz=0.052,            # ряды прутьев: число, нижний, шаг по высоте
    rod_r=0.023, rod_sides=5, rod_step=0.094,
    wave=((0.010, 1), (0.006, 2)),         # неровность прута по высоте: (амплитуда, гармоника на шаг)
    moss_rows=(2, 6, 9, 12),               # прутья с мхом (оттенок)
    leaves=((-0.2, 0.86, 0.3), (0.62, 0.92, -0.4), (-0.42, 0.62, 0.9)),   # листья на передних прутьях: x, z, поворот
    leaf_size=(0.14, 0.07),
    seed=3,
    ink=0.05, ink_fine=0.02,
    tile_preview=3,                        # отдельный рендер ряда из стольких секций (проверка стыка), 0 — нет
)
POST = (0.58, 0.54, 0.47)
ROD = (0.53, 0.47, 0.39)
ROD_MOSS = (0.53, 0.51, 0.38)
LEAF = (0.50, 0.56, 0.30)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/wattle_fence"
VERSION = "v3"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("WattleFence")
    col = sc.collection
    m_post = L.material("WF_Post", POST, tex="T_wood_beam.jpg", tex_mix=0.55)
    m_rod = L.material("WF_Rod", ROD, tex="T_bark_stump.jpg", tex_mix=0.5)
    m_moss = L.material("WF_RodMoss", ROD_MOSS, tex="T_bark_moss.jpg", tex_mix=0.5)
    m_leaf = L.material("WF_Leaf", LEAF)

    st = P['step']
    x_l = -st / 2
    pr, sr = P['post_r'], P['stake_r']
    # стойки модуля + столб соседа справа (только для плетения, не строится)
    uprights = [(x_l, 0.0, pr), (x_l + st / 4, 0.0, sr), (0.0, 0.0, pr), (x_l + 3 * st / 4, 0.0, sr), (st / 2, 0.0, pr)]

    bm = bmesh.new()
    for k, (x, h) in enumerate(zip((x_l, 0.0), P['post_h'])):
        W.log_post(bm, x, 0.0, pr, h, seg=P['post_seg'], tilt=P['post_tilt'][k], tilt_dir=rnd.uniform(0, 6.28),
                   lean=(P['post_lean'][k], 0.0), taper=0.92, seed=11 + k)
    post = L.new_object(col, "Post", bm, [m_post])

    bm = bmesh.new()
    for k, (x, h) in enumerate(zip((uprights[1][0], uprights[3][0]), P['stake_h'])):
        W.log_post(bm, x, 0.0, sr, h, seg=6, rings=3, tilt=0.6, tilt_dir=rnd.uniform(0, 6.28), lean=(0.01, 0.0),
                   taper=0.85, seed=21 + k)
    L.new_object(col, "Stakes", bm, [m_post])

    bm = bmesh.new()
    front = []
    for i in range(P['rows']):
        z = P['z0'] + P['dz'] * i
        zf = W.periodic_wave(st, x_l, P['wave'], P['seed'] * 100 + i)
        sign0 = -1 if i % 2 == 0 else 1          # чётные ряды — перед левым столбом
        pts = W.weave_rod_points(uprights, z, x_l, st / 2, sign0, P['rod_r'], step=P['rod_step'],
                                 zfun=lambda x, z=z, zf=zf: z + zf(x))
        mi = 1 if i in P['moss_rows'] else 0
        W.rod(bm, pts, P['rod_r'], sides=P['rod_sides'], mi=mi)
        front.append((sign0, z, zf))
    L.new_object(col, "Rods", bm, [m_rod, m_moss])

    bm = bmesh.new()
    ll, lw = P['leaf_size']
    for x, z, yaw in P['leaves']:
        i = min(range(P['rows']), key=lambda k: abs(P['z0'] + P['dz'] * k - z))
        sign0, zr, zf = front[i]
        y = W.weave_y(x, uprights, sign0, P['rod_r'])
        # лист в плоскости фасада (roll 90° вокруг X), повёрнут в ней на yaw; черешок — у прута
        W.leaf(bm, (x, min(y, 0.0) - P['rod_r'] * 0.9, zr + zf(x) + 0.01), ll, lw, pitch=yaw, roll=math.radians(90), mi=0)
    L.new_object(col, "Leaves", bm, [m_leaf])
    for o in col.objects:
        for p in o.data.polygons:
            p.use_smooth = o.name != "Leaves"
    return sc


sc = build()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
TRIS = S.tri_count(sc, objs)
print("TRIS", TRIS)
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ()          # столбы 13 см: контур 5 см удвоил бы их толщину — всё тонкое (одна сетка, природный 2 см)
result = L.finish(sc, "WattleFence", P, FRAME, CONCEPT_DIR, target=(0, 0, 0.55), dist=3.3, views=(-28, 28), height=0.3,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature", "sockets": {}})
print("RESULT", result)

# проверка стыка: ряд из нескольких секций (только рендер, в выгрузку не идёт — она уже сделана)
if P['tile_preview']:
    dup = []
    for k in range(1, P['tile_preview']):
        for o in objs:
            c = o.copy()
            c.location.x += P['step'] * k
            sc.collection.objects.link(c)
            dup.append(c)
    n = P['tile_preview']
    cx = P['step'] * (n - 1) / 2
    L.render_views(sc, (cx, 0, 0.55), 2.6 * n, [-35], f"{CONCEPT_DIR}/blender_{VERSION}_tile", res=(1600, 900), height=0.3)
    for c in dup:
        bpy.data.objects.remove(c, do_unlink=True)
