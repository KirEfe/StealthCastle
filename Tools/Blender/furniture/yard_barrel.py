"""Бочка (концепт: ArtSource/Generated/Props/barrel/concept.jpg) — замена Barrel_Hunyuan.

Пузатая бочка из серо-бурых клёпок с настоящими щелями, верхние концы клёпок неровные (уторы выше крышки),
два широких тёмных железных обруча; крышка из досок утоплена, на ней пятна мха, понизу спереди — мох по клёпкам.
Корпус — одно замкнутое тело (Body): плоские клёпки через одну чуть разного тона, между ними тёмные полосы-щели
с мелкой бороздкой, неровный утор с фасками и внутренняя стенка до крышки. Толстый контур — корпус; обручи и крышка — тонкий. Отдельные клёпки
(даже с тонким контуром) и глубокие бороздки давали «клетку» чёрных плавников по рёбрам — поэтому одно тело без острых изломов. Габарит — как у старой модели (0,82 × 0,82 × 0,90). Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import altar_parts as A  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
import nat_parts_wood as W  # noqa: E402
import yard_parts_utensils as U  # noqa: E402

importlib.reload(L)
importlib.reload(W)
importlib.reload(U)

P = dict(
    H=0.885, r_end=0.335, r_mid=0.392,          # высота клёпок, радиус у краёв и в пузе
    staves=18, stave_t=0.035, stave_gap=0.006, groove=0.002, rim_jitter=0.006, cuts_z=10,
    hoops_z=(0.2, 0.635), hoop_h=0.078, hoop_t=0.013,
    head_drop=0.032, head_t=0.03, head_planks=4,  # крышка: насколько ниже края клёпок, толщина, число досок
    moss_low=(0.0, 0.25, 0.42),                  # мох понизу: от z (полный), до z (нет), доля площади
    moss_head=0.3,
    seed=9,
    ink=0.05, ink_fine=0.02,
)
WOOD = (0.52, 0.45, 0.36)
WOOD2 = (0.47, 0.41, 0.33)
GAP = (0.22, 0.18, 0.15)
WOOD_INNER = (0.30, 0.25, 0.20)
HEAD = (0.50, 0.44, 0.35)
IRON = (0.22, 0.21, 0.21)
MOSS = (0.47, 0.55, 0.20)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/barrel"
VERSION = "v5"


def rprof(z):
    h = P['H']
    t = (z - h / 2) / (h / 2)
    return P['r_end'] + (P['r_mid'] - P['r_end']) * (1 - t * t)


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("Barrel")
    col = sc.collection
    m_wood = L.material("YBR_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    W.moss_paint(m_wood, MOSS, scale=4.0, cover=P['moss_low'][2], z_lo=P['moss_low'][0], z_hi=P['moss_low'][1],
                 side=(0.3, -1.0), side_rng=(-0.1, 0.3))
    m_wood2 = L.material("YBR_Wood2", WOOD2, tex="T_wood_beam.jpg", tex_mix=0.6)
    W.moss_paint(m_wood2, MOSS, scale=4.0, cover=P['moss_low'][2], z_lo=P['moss_low'][0], z_hi=P['moss_low'][1],
                 side=(0.3, -1.0), side_rng=(-0.1, 0.3))
    m_gap = L.material("YBR_Gap", GAP)
    m_inner = L.material("YBR_Inner", WOOD_INNER, tex="T_wood_beam.jpg", tex_mix=0.5)
    m_head = L.material("YBR_Head", HEAD, tex="T_wood_beam.jpg", tex_mix=0.6)
    W.moss_paint(m_head, MOSS, scale=3.0, cover=P['moss_head'], z_lo=2.0, z_hi=3.0)
    m_iron = L.material("YBR_Iron", IRON, rough=0.85)

    N, H, T = P['staves'], P['H'], P['stave_t']
    zt = H - P['head_drop']
    # --- корпус: клёпки одним телом (толстый контур), бороздки между ними, неровный утор ---
    tops = [H + rnd.uniform(-P['rim_jitter'], P['rim_jitter']) for _ in range(N)]
    bm = bmesh.new()
    U.stave_body(bm, rprof, N, T, zt - P['head_t'] - 0.003, tops, groove=P['groove'], gap=P['stave_gap'],
                 nz=P['cuts_z'], mi_a=0, mi_b=1, mi_gap=2, mi_in=3)
    ob = L.new_object(col, "Body", bm, [m_wood, m_wood2, m_gap, m_inner])
    for p in ob.data.polygons:
        p.use_smooth = False

    # --- обручи: лента по профилю бочки ---
    bm = bmesh.new()
    hh, ht = P['hoop_h'], P['hoop_t']
    for z in P['hoops_z']:
        za, zb = z - hh / 2, z + hh / 2
        ra, rb = rprof(za) + 0.002, rprof(zb) + 0.002
        S.lathe(bm, [(ra - 0.004, za), (ra + ht * 0.7, za + 0.004), (ra + ht, za + 0.012), (rb + ht, zb - 0.012),
                     (rb + ht * 0.7, zb - 0.004), (rb - 0.004, zb), (ra - 0.004, za)], seg=40)
    ob = L.new_object(col, "Hoops", bm, [m_iron])
    for p in ob.data.polygons:
        p.use_smooth = True

    # --- крышка из досок, утоплена ---
    bm = bmesh.new()
    U.disk_planks(bm, rprof(zt) - T + 0.004, P['head_planks'], zt - P['head_t'], zt, gap=0.006, jitter=0.004, seed=P['seed'])
    ob = L.new_object(col, "Head", bm, [m_head])
    L.box_uv(ob, grain=1, offset=(rnd.random(), rnd.random()))
    return sc


sc = build()
W.report(sc)
A.preview_ao(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "Barrel", P, ("Body",), CONCEPT_DIR, target=(0.0, 0.0, 0.42), dist=3.2, views=(-20, 30), height=0.45,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature"}, res=(1000, 1100))
print("RESULT", result)
