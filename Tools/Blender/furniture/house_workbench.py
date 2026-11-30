"""Верстак старого дома (концепт: ArtSource/Generated/Props/workbench/concept.jpg). Замена Workbench_Hunyuan.

Массивная столешница из трёх толстых плах с щелями и сколотыми торцами, царги, четыре тёсаных ноги с нагелями,
низкие боковые проножки и передняя продольная перекладина. Спереди — железные тиски (губка, винт, деревянный
вороток вниз). На столешнице: киянка, рубанок с торчащей железкой, ножовка, стружка-завитки. Все размеры — в P.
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
    W=1.28, D=0.7, top_t=0.16, Z=0.82,
    planks=3, gap=0.014, plank_w=(1.0, 1.15, 0.95),
    top_lump=0.01, end_rough=0.03, top_bevel=0.018, len_jit=0.04, top_jit=0.006,
    top_cuts=(6, 2, 1), leg_cuts=(0, 0, 4), core_in=(0.035, 0.03, 0.03),
    leg=0.15, leg_x=0.44, leg_y=0.2, flare=0.025, leg_lump=0.008,
    apron_h=0.09, apron_t=0.045, apron_in=0.015, aprons="FBLR",
    rails=(("side", 0.2, 0.095, 0.075), ("front", 0.32, 0.09, 0.075)),
    pegs=True,
    vise_x=-0.24, vise_jaw=(0.24, 0.09, 0.3), vise_handle=0.36,
    mallet=(-0.36, 0.08, 74.0), plane=(0.0, 0.13, 0.0), saw=(0.33, 0.12, -12.0),
    shav_area=(-0.52, 0.42, -0.25, 0.2), shav_n=9,
    lift=0.012,                               # плахи неровные — мелочь чуть выше номинального верха
    seed=5,
    ink=0.05, ink_fine=0.012,
)
TOP = (0.66, 0.45, 0.27)
LEG = (0.62, 0.42, 0.25)
PEG = (0.38, 0.24, 0.13)
IRON = (0.26, 0.25, 0.26)
BLADE = (0.46, 0.46, 0.48)
TOOL = (0.74, 0.52, 0.31)
TOOL_DARK = (0.50, 0.32, 0.18)
SHAV = (0.92, 0.80, 0.62)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/workbench"
VERSION = "v3"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("Workbench")
    col = sc.collection
    m_top = T.wood("WB_Top", TOP)
    m_leg = T.wood("WB_Leg", LEG)
    m_peg = T.wood("WB_Peg", PEG)
    T.table_base(col, P, m_top, m_leg, m_peg, seed=P['seed'])
    Z, D = P['Z'], P['D']
    m_iron = L.material("WB_Iron", IRON, rough=0.5)
    m_tool = T.wood("WB_Tool", TOOL, mix=0.4)

    bm = bmesh.new()
    jaw = P['vise_jaw']
    T.vise(bm, (P['vise_x'], -D / 2, Z - jaw[2] / 2 + 0.01), 0, 1, jaw=jaw, handle=P['vise_handle'])
    ob = L.new_object(col, "Vise", bm, [m_iron, m_tool])
    for f in ob.data.polygons:
        f.use_smooth = True

    bm = bmesh.new()
    Zs = Z + P['lift']
    x, y, a = P['mallet']
    T.mallet(bm, (x, y, Zs), math.radians(a), 0, 3, head=(0.2, 0.11, 0.11), handle=0.28)
    x, y, a = P['plane']
    T.hand_plane(bm, (x, y, Zs), math.radians(a), 0, 1, length=0.34)
    x, y, a = P['saw']
    T.saw(bm, (x, y, Zs), math.radians(a), 2, 3, length=0.52, w0=0.09, w1=0.15)
    ob = L.new_object(col, "Tools", bm, [m_tool, m_iron, L.material("WB_Blade", BLADE, rough=0.4), T.wood("WB_ToolDark", TOOL_DARK, mix=0.4)])
    L.box_uv(ob, grain=0)

    bm = bmesh.new()
    T.shavings(bm, rnd, P['shav_area'], Z + P['lift'], P['shav_n'])
    L.new_object(col, "Shavings", bm, [L.material("WB_Shavings", SHAV)])
    return sc


sc = build()
T.apply_mods(sc)
T.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Core",)          # толстый контур — только спрятанное ядро столешницы; плахи, ноги, тиски, инструмент — тонкий
result = L.finish(sc, "Workbench", P, FRAME, CONCEPT_DIR, target=(0, -0.05, 0.45), dist=4.4, views=(-30, 30), height=0.5,
                  version=VERSION, export=EXPORT, meta={"collider": "box"}, res=(1200, 950))
T.clean_versions(CONCEPT_DIR, VERSION)
print("RESULT", result)
