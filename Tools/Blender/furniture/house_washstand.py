"""Умывальник старого дома (концепт: ArtSource/Generated/Props/washstand/concept.jpg). Замена Washstand_Hunyuan.

Тяжёлый столик: столешница из трёх толстых досок со щелями, четыре бруса-ноги (шире книзу), царги под
столешницей, нижняя полка из досок. Справа — перекладина для полотенца на двух кронштейнах, на ней полотенце.
На столешнице — оловянный таз и кувшин с ручкой, на нижней полке — плошка и две баночки. Все размеры — в P.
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
    top=(0.68, 0.60, 0.075), top_z=0.645, top_planks=(0.36, 0.15, 0.16), top_gap=0.02,
    leg=0.095, leg_flare=0.018, leg_x=0.255, leg_y=0.215,      # брус ноги, раздача книзу, центры ног
    apron_h=0.11,
    shelf_z=0.17, shelf_t=0.04,
    rail_z=0.49, rail_out=0.085, rail_r=0.022,                 # перекладина: высота, вынос за ногу, радиус
    basin=(-0.13, -0.03, 0.18), jug=(0.19, 0.13),             # таз: x, y, радиус; кувшин: x, y
    lump=0.006,
    seed=3,
    ink=0.05, ink_fine=0.012,
)
WOOD = (0.52, 0.34, 0.22)
WOOD_DARK = (0.44, 0.29, 0.19)
PEWTER = (0.40, 0.46, 0.52)
PEWTER_IN = (0.35, 0.41, 0.47)
LINEN = (0.88, 0.83, 0.70)
CLAY = (0.66, 0.58, 0.52)
BRASS = (0.72, 0.58, 0.30)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/washstand"
VERSION = "v4"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("Washstand")
    col = sc.collection
    m_wood = H.wood("WS_Wood", WOOD)
    m_dark = H.wood("WS_WoodDark", WOOD_DARK)
    tw, td, tt = P['top']
    zt = P['top_z']
    # --- столешница: одна плита с врезанными швами между досками (отдельные доски давали чёрные плиты
    #     толстого контура в щелях); доски чуть разной высоты ---
    ws = P['top_planks']
    scale = tw / sum(ws)
    seams, x = [], -tw / 2
    for w in ws[:-1]:
        x += w * scale
        seams.append(x)
    gw, gd = P['top_gap'], 0.012
    ph = rnd.uniform(0, 6)

    def warp_top(co, s):
        k = sum(1 for xs in seams if co.x > xs)               # номер доски
        if co.z > 0:
            co.z += (-0.004, 0.003, -0.002)[k % 3] + 0.004 * math.sin(co.y * 9 + k * 2 + ph)
        if co.y < 0:
            co.y -= 0.006 * math.sin(co.x * 13 + ph)
        for xs in seams:
            d = abs(co.x - xs)
            if d < gw:
                f = 1 - d / gw
                if co.z > 0:
                    co.z -= gd * f
                if abs(co.y) > s[1] / 2 - 0.02:
                    co.y -= math.copysign(0.008 * f, co.y)
        return co
    top = L.board(col, "Top", (tw, td, tt), (0, 0, zt - tt / 2), m_wood, cuts=(26, 3, 1), warp=warp_top)
    L.box_uv(top, grain=1, offset=(rnd.random(), rnd.random()))
    for d in top.data.uv_layers.active.data:
        d.uv = (d.uv[1], d.uv[0])
    L.bevel(top, 0.014, 2)
    # --- ноги-брусья ---
    lg, lx, ly = P['leg'], P['leg_x'], P['leg_y']
    hl = zt - tt + 0.01
    for sx in (-1, 1):
        for sy in (-1, 1):
            H.plank(col, f"Leg_{sx}{sy}", (lg, lg, hl), (sx * lx, sy * ly, hl / 2), m_wood, lump=0.005,
                    flare=(0, -1, P['leg_flare']), rot=(0, 0, 0 if sx > 0 else math.pi), seed=rnd.randrange(99), bevel=0.01)
    # --- царги ---
    ah = P['apron_h']
    za = zt - tt - ah / 2
    for sy in (-1, 1):
        H.plank(col, f"ApronX_{sy}", (2 * lx - lg + 0.01, 0.035, ah), (0, sy * (ly + lg / 2 - 0.03), za), m_dark, lump=0.003,
                seed=rnd.randrange(99), bevel=0.006, bseg=1)
    for sx in (-1, 1):
        H.plank(col, f"ApronY_{sx}", (0.035, 2 * ly - lg + 0.01, ah), (sx * (lx + lg / 2 - 0.03), 0, za), m_dark, lump=0.003,
                seed=rnd.randrange(99), bevel=0.006, bseg=1)
    # --- нижняя полка: две доски вдоль X, концы чуть выходят за ноги ---
    zs, st = P['shelf_z'], P['shelf_t']
    for k, (yc, w) in enumerate(((-0.1, 0.2), (0.1, 0.19))):
        H.plank(col, f"Shelf_{k}", (2 * lx + lg - 0.02, w, st), (0.0, yc, zs - st / 2), m_dark, lump=0.004, bend=-0.004,
                seed=rnd.randrange(99), bevel=0.008, bseg=1)
    # --- перекладина для полотенца (справа, +X) ---
    bm = bmesh.new()
    rz, ro, rr = P['rail_z'], P['rail_out'], P['rail_r']
    xr = lx + lg / 2 + ro - 0.02
    for sy in (-1, 1):
        L.add_cube(bm, (ro + 0.02, 0.05, 0.06), (lx + lg / 2 + (ro + 0.02) / 2 - 0.02, sy * ly, rz), 0)
    yl = 2 * ly + 0.12
    L.add_cyl(bm, rr, rr, yl, (0, 0, 0), seg=8, matrix=L.rot_matrix(rx=math.pi / 2, loc=(xr, 0, rz)))
    for sy in (-1, 1):
        L.add_blob(bm, (0.05, 0.035, 0.05), (xr, sy * (yl / 2 + 0.008), rz), 0)
    L.new_object(col, "Rail", bm, [m_dark])
    # --- полотенце через перекладину ---
    bm = bmesh.new()
    y0, y1 = -ly - 0.05, -ly + 0.25

    def towel(u, v):
        y = y0 + (y1 - y0) * u
        # v: 0 — низ внутренней половины, 0.5 — на перекладине, 1 — низ наружной половины
        fold = 0.012 * math.sin(u * 17 + v * 2)
        if v < 0.5:
            t = v / 0.5
            z = 0.30 + (rz + rr - 0.30) * t ** 0.6
            x = xr - rr - 0.006 + fold * (1 - t)
        else:
            t = (v - 0.5) / 0.5
            hang = 0.17 + 0.02 * math.sin(u * 4 + 1)         # наружная половина длиннее, нижний край неровный
            z = rz + rr - (rz + rr - hang) * t ** 0.6
            x = xr + rr + 0.006 + fold * t + 0.012 * t
        if 0.4 < v < 0.6:
            a = (v - 0.4) / 0.2 * math.pi                  # перегиб через верх перекладины
            x = xr - math.cos(a) * (rr + 0.006)
            z = rz + math.sin(a) * (rr + 0.006)
        return (x, y, z)
    H.sheet(bm, towel, 10, 16, 0.008)
    L.new_object(col, "Towel", bm, [L.material("WS_Linen", LINEN)])

    # --- таз на столешнице ---
    m_pew = L.material("WS_Pewter", PEWTER, rough=0.45)
    m_pin = L.material("WS_PewterIn", PEWTER_IN, rough=0.4)
    bx, by, br = P['basin']
    bm = bmesh.new()
    # широкий плоский таз: низкая стенка и широкий отогнутый край (как на концепте)
    S.lathe(bm, [(0.0, 0.0), (br * 0.62, 0.0), (br * 0.78, 0.035), (br * 0.84, 0.055), (br * 0.98, 0.062), (br, 0.072),
                 (br * 0.97, 0.08)], seg=22, mi=0, center=(bx, by, zt))
    S.lathe(bm, [(br * 0.97, 0.08), (br * 0.86, 0.072), (br * 0.8, 0.062), (br * 0.72, 0.03), (br * 0.5, 0.014), (0.0, 0.012)],
            seg=22, mi=1, center=(bx, by, zt))
    H.smooth(bm)
    L.new_object(col, "Basin", bm, [m_pew, m_pin])
    # --- кувшин: пузатый, горло с раструбом, носик, ручка справа ---
    jx, jy = P['jug']
    bm = bmesh.new()
    prof = [(0.0, 0.0), (0.08, 0.0), (0.108, 0.035), (0.124, 0.1), (0.121, 0.16), (0.104, 0.22), (0.087, 0.265), (0.087, 0.305),
            (0.096, 0.335), (0.084, 0.338), (0.076, 0.31), (0.072, 0.27), (0.0, 0.245)]
    vs = S.lathe(bm, prof, seg=20, mi=0, center=(jx, jy, zt))
    S.tube(bm, S.spline([(jx + 0.075, jy, zt + 0.295), (jx + 0.165, jy, zt + 0.295), (jx + 0.19, jy, zt + 0.225),
                         (jx + 0.165, jy, zt + 0.15), (jx + 0.115, jy, zt + 0.115)], 0.025), 0.02, sides=6, mi=0, flat=0.75)
    H.smooth(bm)
    L.new_object(col, "Jug", bm, [m_pew])
    # --- нижняя полка: плошка и две баночки с медным пояском ---
    m_clay = L.material("WS_Clay", CLAY)
    m_brass = L.material("WS_Brass", BRASS, rough=0.5)
    bm = bmesh.new()
    S.lathe(bm, [(0.0, 0.0), (0.05, 0.0), (0.075, 0.03), (0.08, 0.045), (0.07, 0.045), (0.055, 0.02), (0.0, 0.014)], seg=14,
            center=(-0.13, -0.08, zs))
    for k, (x, y, r, h) in enumerate(((0.02, 0.06, 0.04, 0.12), (0.07, -0.1, 0.035, 0.07))):
        S.lathe(bm, [(0.0, 0.0), (r, 0.0), (r, h * 0.35)], seg=12, mi=1, center=(x, y, zs))
        S.lathe(bm, [(r, h * 0.35), (r, h * 0.55)], seg=12, mi=2, center=(x, y, zs))
        S.lathe(bm, [(r, h * 0.55), (r * 0.95, h), (0.0, h)], seg=12, mi=1, center=(x, y, zs))
    L.new_object(col, "Pots", bm, [m_clay, m_pew, m_brass])
    return sc


H.prep_ink()
sc = build()
H.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "Washstand", P, ("Top",), CONCEPT_DIR, target=(0.02, 0, 0.47), dist=2.7,
                  views=(40, -35), height=0.32, version=VERSION, export=EXPORT, res=(1000, 1000), meta={"collider": "box"})
print("RESULT", result)
