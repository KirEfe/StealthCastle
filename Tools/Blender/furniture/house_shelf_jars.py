"""Полка с банками старого дома (концепт: ArtSource/Generated/Props/shelf_jars/concept.jpg). Замена ShelfJars_Hunyuan.

Две массивные боковины (каждая — из двух брусьев), толстая верхняя доска между ними, средняя и нижняя полки
с настоящими пустотами, тёмная задняя стенка. Наверху — банки с травами (стекло + содержимое, пробки, этикетки)
и оплывшая свеча; внизу — стопка лежачих книг, две наклонные книги, бутыль и банка. Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
from mathutils import Matrix  # noqa: E402
import house_parts_storage as H  # noqa: E402

importlib.reload(L)
importlib.reload(S)
importlib.reload(H)

P = dict(
    W=1.20, D=0.41, Hs=1.20,           # габарит по боковинам
    side_t=0.14, side_split=0.55,      # толщина боковины; доля глубины переднего бруса боковины
    top_t=0.11, top_z=1.15,            # верхняя доска: толщина, верх
    shelf_tops=(0.18, 0.64), shelf_t=(0.07, 0.075),
    back_planks=4, back_t=0.025,
    lump=0.007,
    seed=5,
    # банки наверху: (x, y, r, h, стекло, содержимое)
    jars_top=((-0.33, -0.03, 0.09, 0.29, 'green', 'herb'), (-0.22, 0.09, 0.08, 0.33, 'green', 'herb_d'),
              (-0.09, -0.04, 0.10, 0.25, 'olive', 'herb_o'), (0.12, -0.02, 0.09, 0.31, 'amber', 'amber_f')),
    candle=(0.30, -0.07, 0.045, 0.19),
    ink=0.05, ink_fine=0.012,
)
WOOD = (0.40, 0.29, 0.23)
WOOD_BACK = (0.27, 0.18, 0.14)
COL = dict(
    paper=(0.86, 0.79, 0.62), cork=(0.56, 0.41, 0.29), wax=(0.92, 0.88, 0.76),
    green=(0.47, 0.60, 0.52), olive=(0.58, 0.60, 0.38), amber=(0.66, 0.40, 0.18), brown=(0.45, 0.32, 0.24),
    herb=(0.38, 0.47, 0.32), herb_d=(0.36, 0.40, 0.28), herb_o=(0.50, 0.52, 0.28), amber_f=(0.52, 0.32, 0.17),
    sand=(0.62, 0.52, 0.36),
    b_red=(0.52, 0.22, 0.22), b_navy=(0.24, 0.27, 0.38), b_ochre=(0.70, 0.52, 0.28), b_purple=(0.33, 0.30, 0.45),
    edge=(0.84, 0.77, 0.60), band=(0.62, 0.48, 0.26),
)
MI = {k: i for i, k in enumerate(COL)}
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/shelf_jars"
VERSION = "v4"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("ShelfJars")
    col = sc.collection
    m_wood = H.wood("SJ_Wood", WOOD)
    m_back = H.wood("SJ_Back", WOOD_BACK, tex="T_wall_planks.jpg", mix=0.5)
    W, D, T, Hs = P['W'], P['D'], P['side_t'], P['Hs']
    xi = W / 2 - T
    # --- боковины: два бруса (передний и задний) с неровными гранями ---
    df = D * P['side_split']
    for s in (-1, 1):
        for k, (dd, yc) in enumerate(((df, -D / 2 + df / 2), (D - df - 0.006, D / 2 - (D - df - 0.006) / 2))):
            H.plank(col, f"Side_{'L' if s < 0 else 'R'}{k}", (T - 0.006 * k, dd, Hs - 0.012 * k),
                    (s * (W / 2 - T / 2), yc, (Hs - 0.012 * k) / 2), m_wood, lump=P['lump'], seed=rnd.randrange(99), bevel=0.012)
    # --- верхняя доска между боковинами ---
    tt = P['top_t']
    H.plank(col, "Top", (2 * xi + 0.02, D - 0.01, tt), (0, 0, P['top_z'] - tt / 2), m_wood, lump=P['lump'], bend=-0.008,
            seed=rnd.randrange(99), bevel=0.012)
    # --- полки ---
    for i, (z, st) in enumerate(zip(P['shelf_tops'], P['shelf_t'])):
        H.plank(col, f"Shelf_{i}", (2 * xi + 0.02, D - 0.04, st), (0, -0.01, z - st / 2), m_wood, lump=0.005, bend=-0.008,
                seed=rnd.randrange(99), bevel=0.01, bseg=1)
    # --- задняя стенка ---
    n = P['back_planks']
    pw = 2 * xi / n
    for i in range(n):
        zb = P['shelf_tops'][0] - P['shelf_t'][0]
        hb = P['top_z'] - tt - zb + 0.02
        ob = L.board(col, f"Back_{i}", (pw - 0.005, P['back_t'], hb), (-xi + pw * (i + 0.5), D / 2 - P['back_t'] / 2 - 0.004, zb + hb / 2),
                     m_back)
        L.box_uv(ob, grain=2, offset=(rnd.random(), rnd.random()))
        L.bevel(ob, 0.004, 1)

    mats = [L.material(f"SJ_{k}", c, rough=0.5 if k in ('green', 'olive', 'amber', 'brown') else 0.85) for k, c in COL.items()]
    # --- верхняя полка: банки и свеча ---
    z1 = P['shelf_tops'][1]
    bm = bmesh.new()
    for x, y, r, h, g, f in P['jars_top']:
        H.jar(bm, L.rot_matrix(rz=rnd.uniform(-0.3, 0.3), loc=(x, y, z1)), r, h, MI[g], MI[f], MI['cork'], MI['paper'])
    L.new_object(col, "Jars_Top", bm, mats)
    bm = bmesh.new()
    cx, cy, cr, ch = P['candle']
    H.candle(bm, L.rot_matrix(loc=(cx, cy, z1)), cr, ch, rnd, MI['wax'], None, drips=7, puddle=2.2)
    L.new_object(col, "Candle", bm, mats)
    # --- нижняя полка: стопка книг, наклонные книги, бутыль, банка ---
    z0 = P['shelf_tops'][0]
    bm = bmesh.new()
    zz = z0
    x_stack = -xi + 0.17
    for ci, t, w, d, rz in (('b_ochre', 0.065, 0.31, 0.24, 3), ('b_navy', 0.06, 0.29, 0.22, -4), ('b_red', 0.065, 0.27, 0.21, 6)):
        M = L.rot_matrix(rz=math.radians(rz), loc=(x_stack, -0.02, zz))
        H.book_lying(bm, M, t, d, w, MI[ci], MI['edge'], MI['band'])
        L.add_cube(bm, (w - 0.02, 0.01, t - 0.026), (0, -d / 2 - 0.003, t / 2), MI['edge'], M)   # обрез страниц спереди
        zz += t
    x = x_stack + 0.165
    for ci, t, h, a in (('b_purple', 0.055, 0.3, 24), ('b_ochre', 0.045, 0.26, 18)):
        M, wdt = H.lean_matrix(x, -0.03, t, h, math.radians(a), -1)
        H.book(bm, Matrix.Translation((0, 0, z0)) @ M, t, 0.2, h, MI[ci], MI['edge'], MI['band'])
        x += wdt * 0.55
    L.new_object(col, "Books", bm, mats)
    bm = bmesh.new()
    H.bottle(bm, L.rot_matrix(loc=(0.22, 0.09, z0)), 0.065, 0.3, MI['brown'], MI['cork'])
    H.jar(bm, L.rot_matrix(loc=(0.33, -0.04, z0)), 0.09, 0.27, MI['green'], MI['sand'], MI['cork'], MI['paper'], fill_k=0.6)
    L.new_object(col, "Jars_Bottom", bm, mats)
    return sc


H.prep_ink()
sc = build()
H.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "ShelfJars", P, ("Side",), CONCEPT_DIR, target=(0.0, 0, 0.6), dist=3.1,
                  views=(-28, 28), height=0.3, version=VERSION, export=EXPORT, res=(1000, 1000), meta={"collider": "box"})
print("RESULT", result)
