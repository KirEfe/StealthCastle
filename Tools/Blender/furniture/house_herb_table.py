"""Травяной столик старого дома (концепт: ArtSource/Generated/Props/herb_table/concept.jpg). Замена HerbTable_Hunyuan.

Небольшой стол: столешница из четырёх плах с щелями, царги, четыре тёсаные ноги, низкие боковые проножки
и задняя перекладина. На столе: каменная ступка с пестиком и травой внутри, две глиняные бутылки с пробками,
три пучка трав, перевязанные красной нитью (шалфей, полынь, зелёный), рулоны ткани — один конец свисает
с переднего края. Все размеры — в P.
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
    W=0.92, D=0.66, top_t=0.075, Z=0.64,
    top_cuts=(5, 1, 1), leg_cuts=(0, 0, 3),
    planks=4, gap=0.011, plank_w=(1.0, 1.1, 0.95, 1.05),
    top_lump=0.008, end_rough=0.025, top_bevel=0.012, len_jit=0.03, top_jit=0.005,
    core_in=(0.03, 0.03, 0.016),
    leg=0.095, leg_x=0.36, leg_y=0.24, flare=0.015, leg_lump=0.006,
    apron_h=0.085, apron_t=0.035, apron_in=0.012, aprons="FBLR",
    rails=(("side", 0.16, 0.065, 0.05), ("back", 0.27, 0.065, 0.05)),
    pegs=False,
    mortar=(-0.13, 0.13), mortar_r=0.15, mortar_h=0.15, pestle=0.28,
    bottles=((0.12, 0.23, 0.06, 0.14, 0.42), (0.25, 0.25, 0.062, 0.22, 0.5)),   # x, y, r, h, пузо
    roll_a=(0.27, 0.13, 12.0), roll_b=(0.1, -0.15, 4.0), roll_r=0.045, roll_w=0.15,
    seed=11,
    ink=0.05, ink_fine=0.012,
)
TOP = (0.46, 0.31, 0.22)
LEG = (0.43, 0.29, 0.21)
STONE = (0.56, 0.56, 0.54)
SAGE = (0.58, 0.68, 0.52)
WORM = (0.58, 0.60, 0.38)
GREEN = (0.36, 0.55, 0.28)
STEM = (0.50, 0.50, 0.30)
STRING = (0.78, 0.33, 0.25)
CLAY = (0.64, 0.51, 0.38)
CORK = (0.68, 0.48, 0.30)
CLOTH = (0.92, 0.84, 0.74)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/herb_table"
VERSION = "v6"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("HerbTable")
    col = sc.collection
    m_top = T.wood("HT_Top", TOP)
    m_leg = T.wood("HT_Leg", LEG)
    T.table_base(col, P, m_top, m_leg, m_leg, seed=P['seed'])
    Z = P['Z']

    m_stone = L.material("HT_Stone", STONE, rough=0.95)
    m_sage = L.material("HT_Sage", SAGE)
    m_worm = L.material("HT_Worm", WORM)
    m_green = L.material("HT_Green", GREEN)
    m_stem = L.material("HT_Stem", STEM)
    m_string = L.material("HT_String", STRING)

    bm = bmesh.new()
    T.mortar(bm, rnd, (*P['mortar'], Z), P['mortar_r'], P['mortar_h'], mi_stone=0, mi_herb=1, pestle_len=P['pestle'],
             pestle_dir=(0.8, 0.4))
    ob = L.new_object(col, "Mortar", bm, [m_stone, m_worm])
    for f in ob.data.polygons:
        f.use_smooth = True

    bm = bmesh.new()
    T.herb_bundle(bm, rnd, (0.02, -0.15, Z + 0.006), math.radians(188), 0.42, 0, 1, 2, leaf=(0.15, 0.055), stems=5, per=4, fan=0.6)
    T.herb_bundle(bm, rnd, (-0.22, 0.2, Z + 0.008), math.radians(170), 0.32, 3, 1, 2, leaf=(0.11, 0.04), stems=5, per=4, fan=0.6)
    T.herb_bundle(bm, rnd, (-0.02, 0.06, Z + 0.006), math.radians(12), 0.38, 4, 1, 2, leaf=(0.11, 0.035), stems=5, per=4, fan=0.55)
    L.new_object(col, "Herbs", bm, [m_sage, m_stem, m_string, m_worm, m_green])

    bm = bmesh.new()
    for (x, y, r, h, belly) in P['bottles']:
        T.clay_bottle(bm, (x, y, Z), r, h, 0, 1, belly=belly, neck=0.38)
    ob = L.new_object(col, "Bottles", bm, [L.material("HT_Clay", CLAY, rough=0.85), L.material("HT_Cork", CORK)])
    for f in ob.data.polygons:
        f.use_smooth = True

    bm = bmesh.new()
    rr, rw = P['roll_r'], P['roll_w']
    x, y, a = P['roll_a']
    T.cloth_roll(bm, (x, y, Z), math.radians(a), rr, rw, 0)
    x, y, a = P['roll_b']
    ye = -P['D'] / 2
    tail = [(x, y - rr * 0.6, Z + 0.016), (x + 0.01, (y + ye) / 2, Z + 0.016), (x + 0.015, ye + 0.012, Z + 0.014),
            (x + 0.02, ye - 0.016, Z - 0.03), (x + 0.03, ye - 0.01, Z - 0.13)]
    T.cloth_roll(bm, (x, y, Z), math.radians(a), rr * 1.1, rw, 0, tail=tail, tail_w=rw * 0.85)
    L.new_object(col, "Cloth", bm, [L.material("HT_Cloth", CLOTH)])
    return sc


sc = build()
T.apply_mods(sc)
T.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Core",)          # толстый контур — только спрятанное ядро столешницы; плахи, ноги, мелочь — тонкий
result = L.finish(sc, "HerbTable", P, FRAME, CONCEPT_DIR, target=(0, 0, 0.4), dist=3.6, views=(-30, 30), height=0.5,
                  version=VERSION, export=EXPORT, meta={"collider": "box"}, res=(1200, 1000))
T.clean_versions(CONCEPT_DIR, VERSION)
print("RESULT", result)
