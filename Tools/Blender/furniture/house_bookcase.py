"""Книжный шкаф старого дома (концепт: ArtSource/Generated/Props/bookcase/concept.jpg). Замена Bookcase_Hunyuan.

Толстые неровные боковины-брусья, тяжёлая столешница из двух плах с нависанием, четыре отсека с настоящими
пустотами, задняя стенка из тёмных досок, цоколь. В отсеках — группы книг у стенок (стоячий ряд + наклонные),
в третьем сверху — свеча и горшок-череп. Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
from mathutils import Vector  # noqa: E402
import house_parts_storage as H  # noqa: E402

importlib.reload(L)
importlib.reload(S)
importlib.reload(H)

P = dict(
    W=1.32, D=0.42,                    # корпус по наружным граням боковин; глубина боковин
    side_t=0.13, side_flare=0.025,     # толщина боковины и раздача книзу
    top=(1.48, 0.49, 0.12), top_y=-0.02,  # столешница (две плахи), сдвиг вперёд
    shelf_tops=(0.15, 0.58, 1.01, 1.43), shelf_t=0.065, ceiling=1.85,
    back_planks=5, back_t=0.025,
    kick_h=0.085,
    lump=0.007,
    book_t=(0.055, 0.075), band_p=0.7,   # толщина книг (чанки), доля книг с полосками на корешке
    candle=(0.036, 0.14),
    seed=11,
    ink=0.05, ink_fine=0.012,
)
WOOD = (0.50, 0.33, 0.22)
WOOD_SHELF = (0.46, 0.30, 0.20)
WOOD_BACK = (0.31, 0.20, 0.14)
BOOKS = [(0.52, 0.28, 0.25), (0.42, 0.48, 0.38), (0.33, 0.22, 0.20), (0.62, 0.38, 0.31), (0.48, 0.53, 0.42), (0.44, 0.27, 0.24)]
PAPER = (0.86, 0.80, 0.64)
BAND = (0.30, 0.22, 0.16)
WAX = (0.92, 0.88, 0.76)
BONE = (0.88, 0.83, 0.74)
DARK = (0.18, 0.13, 0.10)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/bookcase"
VERSION = "v6"
CANDLE_XY = (0.06, -0.06)


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("Bookcase")
    col = sc.collection
    m_wood = H.wood("BC_Wood", WOOD)
    m_shelf = H.wood("BC_Shelf", WOOD_SHELF)
    m_back = H.wood("BC_Back", WOOD_BACK, tex="T_wall_planks.jpg", mix=0.5)
    W, D, T = P['W'], P['D'], P['side_t']
    xi = W / 2 - T
    zc = P['ceiling']
    # --- боковины-брусья: шире книзу, грани неровные ---
    for s in (-1, 1):
        H.plank(col, f"Side_{'L' if s < 0 else 'R'}", (T, D, zc), (s * (W / 2 - T / 2), 0, zc / 2), m_wood,
                lump=P['lump'], flare=(0, -1, P['side_flare']) if s > 0 else None, seed=rnd.randrange(99), bevel=0.012)
    # --- столешница: две плахи (передняя и задняя) ---
    tw, td, tt = P['top']
    for k, (dy, dz) in enumerate(((-td / 4, 0.0), (td / 4, -0.008))):
        H.plank(col, f"Top_{k}", (tw - 0.02 * k, td / 2 - 0.004, tt), (0.005 * k, P['top_y'] + dy, zc + tt / 2 + dz), m_wood,
                lump=P['lump'] * 1.2, bend=-0.006, seed=rnd.randrange(99), bevel=0.016)
    # --- полки: толстые доски, слегка неровные, не выходят за край боковин ---
    st = P['shelf_t']
    for i, z in enumerate(P['shelf_tops']):
        H.plank(col, f"Shelf_{i}", (2 * xi + 0.02, D - 0.05, st), (0, -0.01, z - st / 2), m_shelf, lump=0.004,
                bend=-0.006, rot=(0, math.radians(rnd.uniform(-0.6, 0.6)), 0), seed=rnd.randrange(99), bevel=0.01, bseg=1)
    # --- цоколь под нижней полкой ---
    kh = P['kick_h']
    H.plank(col, "Kick", (2 * xi + 0.02, 0.04, kh), (0, -D / 2 + 0.04, P['shelf_tops'][0] - st - kh / 2 + 0.002), m_shelf,
            lump=0.004, seed=rnd.randrange(99), bevel=0.008)
    # --- задняя стенка из досок ---
    n = P['back_planks']
    pw = 2 * xi / n
    for i in range(n):
        ob = L.board(col, f"Back_{i}", (pw - 0.005, P['back_t'], zc - 0.02), (-xi + pw * (i + 0.5), D / 2 - P['back_t'] / 2 - 0.004, zc / 2),
                     m_back)
        L.box_uv(ob, grain=2, offset=(rnd.random(), rnd.random()))
        L.bevel(ob, 0.004, 1)

    # --- книги ---
    m_paper = L.material("BC_Paper", PAPER)
    m_band = L.material("BC_Band", BAND)
    m_books = [L.material(f"BC_Book{i}", c) for i, c in enumerate(BOOKS)]
    mats = [m_paper, m_band] + m_books
    covers = list(range(2, 2 + len(BOOKS))) + [3, 6]   # зелёных — чаще (как на концепте)
    yf = -D / 2 + 0.05
    tops = P['shelf_tops']
    ceils = [z - st for z in tops[1:]] + [zc]
    for i, (z0, zt) in enumerate(zip(tops, ceils)):
        clear = zt - z0
        bm = bmesh.new()
        xl = H.book_group(bm, rnd, -xi + 0.008, 0.0, z0, yf, clear, covers, 0, 1, side=1, n=(3, 5), lean=(1, 2),
                             t=P['book_t'], band_p=P['band_p'])
        if i == 1:
            # третий отсек сверху (второй снизу): справа — свеча и горшок-череп
            continue_right = False
        else:
            continue_right = True
        if continue_right:
            H.book_group(bm, rnd, xi - 0.008, xl + 0.12, z0, yf, clear, covers, 0, 1, side=-1, n=(3, 4), lean=(1, 1),
                         t=P['book_t'], band_p=P['band_p'])
        L.new_object(col, f"Books_{i}", bm, mats)
    # свеча и череп во втором снизу отсеке
    z0 = tops[1]
    m_wax = L.material("BC_Wax", WAX, rough=0.6)
    m_dark = L.material("BC_Dark", DARK)
    m_bone = L.material("BC_Bone", BONE)
    bm = bmesh.new()
    H.candle(bm, L.rot_matrix(loc=CANDLE_XY + (z0,)), P['candle'][0], P['candle'][1], rnd, 0, None, drips=5)
    L.new_object(col, "Candle", bm, [m_wax, m_dark])
    bm = bmesh.new()
    H.skull_pot(bm, L.rot_matrix(rz=math.radians(-12), loc=(0.30, -0.02, z0)), 0.075, 0, 1)
    L.new_object(col, "Skull", bm, [m_bone, m_dark])
    return sc


H.prep_ink()
sc = build()
H.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "Bookcase", P, ("Side", "Top", "Back"), CONCEPT_DIR, target=(0.0, 0, 0.98), dist=4.3,
                  views=(-28, 28), height=0.3, version=VERSION, export=EXPORT, meta={"collider": "box", "sockets": {"Flame": (CANDLE_XY[0], CANDLE_XY[1], P['shelf_tops'][1] + P['candle'][1] + 0.03)}})
print("RESULT", result)
