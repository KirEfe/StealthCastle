"""Стол старого дома (концепт: ArtSource/Generated/Props/table/concept.jpg). Замена Table_Hunyuan.

Тяжёлая столешница из пяти толстых плах с настоящими щелями и сколотыми торцами, царги, четыре тёсаные ноги
с расширением к низу, H-образная проножка (боковые перекладины низко, средняя — по центру), нагели на ногах.
На столе: раскрытая книга с латунными уголками, свеча на чёрном блюдце (точка Flame), глиняная миска.
Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
import house_parts_tables as T  # noqa: E402

importlib.reload(L)
importlib.reload(S)
importlib.reload(T)

P = dict(
    W=1.14, D=0.68, top_t=0.1, Z=0.66,          # столешница: длина, глубина, толщина, высота верха
    planks=5, gap=0.012, plank_w=(1.0, 1.15, 0.9, 1.2, 1.0),
    top_lump=0.012, end_rough=0.035, top_bevel=0.016, len_jit=0.05, top_jit=0.008,
    leg=0.125, leg_x=0.4, leg_y=0.215, flare=0.02, leg_lump=0.006,
    apron_h=0.1, apron_t=0.04, apron_in=0.015, aprons="FBLR",
    rails=(("side", 0.16, 0.085, 0.065), ("mid", 0.215, 0.08, 0.06)),
    pegs=True,
    book=(-0.16, -0.07, -10.0), book_size=(0.44, 0.3),
    candle=(0.13, 0.19), candle_h=0.075,
    bowl=(0.36, 0.15), bowl_r=0.13, bowl_h=0.115,
    seed=7,
    ink=0.05, ink_fine=0.012,
)
TOP = (0.47, 0.34, 0.25)
LEG = (0.44, 0.32, 0.24)
PEG = (0.22, 0.15, 0.10)
COVER = (0.42, 0.24, 0.14)
PAGE = (0.90, 0.83, 0.66)
BRASS = (0.74, 0.52, 0.26)
WAX = (0.94, 0.87, 0.68)
DISH = (0.20, 0.19, 0.20)
WICK = (0.12, 0.10, 0.09)
BOWL = (0.34, 0.29, 0.25)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/table"
VERSION = "v4"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("Table")
    col = sc.collection
    m_top = T.wood("TB_Top", TOP)
    m_leg = T.wood("TB_Leg", LEG)
    m_peg = T.wood("TB_Peg", PEG)
    T.table_base(col, P, m_top, m_leg, m_peg, seed=P['seed'])
    Z = P['Z']

    m_cover = L.material("TB_Cover", COVER)
    m_page = L.material("TB_Page", PAGE)
    m_brass = L.material("TB_Brass", BRASS, rough=0.45)
    bm = bmesh.new()
    bx, by, ba = P['book']
    T.open_book(bm, (bx, by, Z), math.radians(ba), *P['book_size'], mi_cover=0, mi_page=1, mi_corner=2)
    L.new_object(col, "Book", bm, [m_cover, m_page, m_brass])

    bm = bmesh.new()
    cx, cy = P['candle']
    flame = T.candle_dish(bm, rnd, (cx, cy, Z), h=P['candle_h'], mi_wax=0, mi_dish=1, mi_wick=2)
    ob = L.new_object(col, "Candle", bm, [L.material("TB_Wax", WAX, rough=0.6), L.material("TB_Dish", DISH, rough=0.5),
                                          L.material("TB_Wick", WICK)])
    for f in ob.data.polygons:
        f.use_smooth = True

    bm = bmesh.new()
    T.bowl(bm, (*P['bowl'], Z), P['bowl_r'], P['bowl_h'])
    ob = L.new_object(col, "Bowl", bm, [L.material("TB_Bowl", BOWL, rough=0.8)])
    for f in ob.data.polygons:
        f.use_smooth = True
    return sc, flame


sc, flame = build()
T.apply_mods(sc)
T.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Core",)          # толстый контур — только спрятанное ядро столешницы; плахи, царги, ноги, мелочь — тонкий
result = L.finish(sc, "Table", P, FRAME, CONCEPT_DIR, target=(0, 0, 0.34), dist=4.3, views=(-30, 30), height=0.45,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "sockets": {"Flame": flame}}, res=(1200, 900))
T.clean_versions(CONCEPT_DIR, VERSION)
print("RESULT", result)
