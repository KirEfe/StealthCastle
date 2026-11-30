"""Письменный стол старого дома (концепт: ArtSource/Generated/Props/writing_desk/concept.jpg). Замена WritingDesk_Hunyuan.
(Не путать с WritingDesk_Stump — другой предмет, furn_writing_desk.py.)

Тёмный стол: столешница из четырёх плах с щелями и чернильными пятнами, царги, четыре тёсаные ноги с сильным
расширением к низу, низкие боковые проножки и задняя перекладина. Сзади — надстройка: изогнутые боковины,
полка-крыша, задник, перегородки — четыре ниши (в крайних — полочки). Мелочь: стопки листов, свитки с красными
сургучными печатями, раскрытая книга, чернильница с пером. Все размеры — в P.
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
    W=1.18, D=0.64, top_t=0.08, Z=0.66,
    planks=4, gap=0.011, plank_w=(1.1, 1.0, 0.95, 1.05),
    top_lump=0.008, end_rough=0.025, top_bevel=0.014, len_jit=0.03, top_jit=0.005,
    top_cuts=(4, 1, 1), leg_cuts=(0, 0, 3), core_in=(0.03, 0.03, 0.018),
    leg=0.13, leg_x=0.465, leg_y=0.22, flare=0.035, leg_lump=0.007,
    apron_h=0.09, apron_t=0.04, apron_in=0.014, aprons="FBLR",
    rails=(("side", 0.15, 0.075, 0.06), ("back", 0.28, 0.075, 0.06)),
    pegs=False,
    lift=0.01,                                   # мелочь чуть выше номинального верха (плахи неровные)
    hutch_w=1.04, hutch_y=(0.03, 0.315), hutch_top=0.9, hutch_side_t=0.05, hutch_front_y=-0.15,
    shelf_t=0.045, shelf_over=0.015, dividers=(-0.2, 0.17, 0.33), div_y=0.1,
    side_shelves=((-0.349, 0.29), (0.414, 0.15)),     # полочки в крайних нишах: (центр x, ширина)
    stains=((-0.12, -0.21, 0.036), (0.05, -0.26, 0.026), (0.21, -0.18, 0.04), (-0.06, -0.02, 0.026),
            (0.44, -0.16, 0.028), (0.15, -0.05, 0.02), (-0.44, -0.08, 0.024)),
    seed=13,
    ink=0.05, ink_fine=0.012,
)
WOOD = (0.39, 0.27, 0.21)
WOOD_IN = (0.30, 0.21, 0.16)
PAPER = (0.92, 0.85, 0.70)
SCROLL = (0.93, 0.86, 0.72)
SEAL = (0.70, 0.18, 0.14)
INKPOT = (0.10, 0.10, 0.12)
FEATHER = (0.58, 0.58, 0.60)
COVER = (0.34, 0.23, 0.16)
STAIN = (0.09, 0.08, 0.09)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/writing_desk"
VERSION = "v4"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("WritingDesk")
    col = sc.collection
    m_wood = T.wood("WK_Wood", WOOD)
    m_in = T.wood("WK_WoodIn", WOOD_IN)
    base = T.table_base(col, P, m_wood, m_wood, m_wood, seed=P['seed'])
    T.stains(base['top'], P['stains'], STAIN, prefix="WK_Stain")
    Z = P['Z']
    Zs = Z + P['lift']

    # --- надстройка ---
    y0, y1 = P['hutch_y']
    ht, st = P['hutch_top'], P['shelf_t']
    hz = ht - st
    hw, sdt = P['hutch_w'], P['hutch_side_t']
    yf = P['hutch_front_y']
    prof = [(y1, Z - 0.005), (y1, hz + 0.002)]
    for i in range(9):
        t = i / 8
        prof.append((y0 - (y0 - yf) * t ** 2, hz + 0.002 - (hz + 0.002 - Z + 0.005) * t))
    prof = list(reversed(prof))
    for s in (-1, 1):
        bm = bmesh.new()
        T.prism_x(bm, prof, s * hw / 2 - sdt / 2, s * hw / 2 + sdt / 2)
        ob = L.new_object(col, f"HutchSide_{'L' if s < 0 else 'R'}", bm, [m_wood])
        L.bevel(ob, 0.008, 1)
    T.beam(col, "HutchTop", (hw + sdt + 2 * P['shelf_over'], y1 - y0 + 0.03, st), (0, (y0 + y1) / 2 - 0.01, hz + st / 2), m_wood, axis=0,
           seed=31, lump=0.005, end_rough=0.015, bend=0.004, cuts=(4, 1, 1), bevel=0.01)
    T.beam(col, "HutchBack", (hw - sdt, 0.025, hz - Z), (0, y1 - 0.0125, (hz + Z) / 2), m_in, axis=0, seed=32, lump=0.0, bevel=0.004)
    dy = P['div_y']
    for i, x in enumerate(P['dividers']):
        T.beam(col, f"HutchDiv_{i}", (0.025, y1 - dy, hz - Z), (x, (y1 + dy) / 2, (hz + Z) / 2), m_wood, axis=2, seed=40 + i, lump=0.0,
               bevel=0.005)
    zm = (Z + hz) / 2
    for i, (x, w) in enumerate(P['side_shelves']):
        T.beam(col, f"HutchShelf_{i}", (w, y1 - dy, 0.02), (x, (y1 + dy) / 2, zm), m_wood, axis=0, seed=50 + i, lump=0.0, bevel=0.004)

    # --- мелочь ---
    m_paper = L.material("WK_Paper", PAPER)
    m_scroll = L.material("WK_Scroll", SCROLL)
    m_seal = L.material("WK_Seal", SEAL, rough=0.5)
    bm = bmesh.new()
    T.paper_stack(bm, rnd, (-0.33, 0.17, ht), math.radians(8), 0.26, 0.19, 5, 0, spread=12, sag=0.012)       # на крыше
    T.scroll(bm, (0.24, 0.19, ht), math.radians(-4), 0.32, 0.028, 1, 2)
    T.paper_stack(bm, rnd, (-0.37, 0.2, zm + 0.01), math.radians(-3), 0.22, 0.16, 3, 0, spread=5)              # в нише
    T.scroll(bm, (-0.01, 0.19, Zs), math.radians(4), 0.3, 0.036, 1)                                             # свитки в нише
    T.scroll(bm, (0.0, 0.15, Zs + 0.07), math.radians(-8), 0.26, 0.032, 1, tilt=0.0)
    T.paper_stack(bm, rnd, (-0.3, -0.13, Zs), math.radians(14), 0.27, 0.2, 5, 0, spread=10, sag=0.01)          # на столе
    T.paper_stack(bm, rnd, (0.36, -0.11, Zs), math.radians(-6), 0.24, 0.18, 1, 0, spread=0)
    T.scroll(bm, (0.38, -0.07, Zs + 0.004), math.radians(-6), 0.3, 0.034, 1, 2)
    L.new_object(col, "Papers", bm, [m_paper, m_scroll, m_seal])

    bm = bmesh.new()
    T.open_book(bm, (0.02, -0.1, Zs), math.radians(-3), 0.3, 0.22, 0.026, mi_cover=0, mi_page=1)
    L.new_object(col, "Book", bm, [L.material("WK_Cover", COVER), m_paper])

    bm = bmesh.new()
    T.inkpot(bm, (0.27, -0.055, Zs), 0, 1, r=0.05, quill_dir=(-0.5, 0.6), quill_len=0.22)
    ob = L.new_object(col, "Inkpot", bm, [L.material("WK_Inkpot", INKPOT, rough=0.25), L.material("WK_Feather", FEATHER)])
    for f in ob.data.polygons:
        f.use_smooth = True
    return sc


sc = build()
T.apply_mods(sc)
T.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Core",)          # толстый контур — только спрятанное ядро столешницы; надстройка, ноги, мелочь — тонкий
result = L.finish(sc, "WritingDesk", P, FRAME, CONCEPT_DIR, target=(0, 0, 0.47), dist=4.0, views=(-30, 30), height=0.7,
                  version=VERSION, export=EXPORT, meta={"collider": "box"}, res=(1200, 1000))
T.clean_versions(CONCEPT_DIR, VERSION)
print("RESULT", result)
