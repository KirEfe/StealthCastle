"""Поленница (концепт: ArtSource/Generated/Props/woodpile/concept.jpg) — замена Woodpile_Hunyuan.

Поленья лежат вдоль Y (торцы к лицу, −Y), рядами: круглые, половинки, трети и четвертушки вперемешку, клинья
то остриём вверх, то вниз — каждое ложится на верх уже уложенных. Кора тёмная с пятнами мха, раскол и торцы светлые
(кольца T_end_grain вокруг сердцевины). Пара сучков торчит из верхнего и правого поленьев.
Толстый контур — спрятанное ядро Core (тёмное, по силуэту кучи, чуть внутрь); поленья и сучки — тонкий.
Габарит — как у старой модели (1,29 × 1,21 × 1,20). Все размеры — в P.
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
    # плотная укладка: ячейки-круги радиуса cell_r, ряды через dz; чётные ряды — 4 ячейки, нечётные — 3 и по краям
    # половинки корой наружу. Ячейка: (вид, куда смотрит кора, град); R — круглое, H — половинка,
    # T — треть, Q — четверть. Полено вписывается в ячейку (fill — запас).
    cell_r=0.158, dz=0.29, fill=1.13, edge_x=0.5, edge_r=0.15,
    rows=(
        (("H", 90), ("R", 0), ("H", 95), ("H", 85)),
        (("T", 90), ("R", 0), ("T", 270)),
        (("R", 0), ("T", 270), ("H", 200), ("T", 90)),
        (("R", 0), ("H", 270), ("Q", 60)),
    ),
    jit=0.008,
    length=1.1, len_jit=0.05, off_jit=0.06, end_tilt=(0.08, 0.06),
    core_inset=0.035, core_y_in=0.07,
    # сучки: точки (мир), радиус у основания → у конца
    twigs=(((-0.25, 0.2, 1.06), (-0.33, 0.33, 1.17), (-0.45, 0.42, 1.22)),
           ((0.6, -0.12, 0.42), (0.66, -0.17, 0.3), (0.68, -0.2, 0.2))),
    twig_r=(0.03, 0.02),
    moss_cover=0.35,
    end_uv_r=0.49,                     # кольца торца: больше — шире тёмная кайма коры по краю
    seed=7,
    ink=0.05, ink_fine=0.02,
)
BARK = (0.42, 0.35, 0.29)
SPLIT = (0.86, 0.72, 0.52)
END = (0.90, 0.77, 0.58)
CORE = (0.19, 0.14, 0.10)
MOSS = (0.62, 0.58, 0.24)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/woodpile"
VERSION = "v5"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("Woodpile")
    col = sc.collection
    m_bark = L.material("YWP_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.7)
    W.moss_paint(m_bark, MOSS, scale=3.0, cover=P['moss_cover'], z_lo=2.0, z_hi=3.0)
    m_split = L.material("YWP_Split", SPLIT, tex="T_wood_beam.jpg", tex_mix=0.45)
    m_end = L.material("YWP_End", END, tex="T_end_grain.jpg", tex_mix=0.7)
    m_core = L.material("YWP_Core", CORE)

    cr, dz = P['cell_r'], P['dz']
    dx = 2 * cr
    placed = []
    for k, row in enumerate(P['rows']):
        z = cr + k * dz
        n = len(row)
        for j, (kind, mid) in enumerate(row):
            x = (j - (n - 1) / 2) * dx
            mid = mid + rnd.uniform(-10, 10)
            c = (x + rnd.uniform(-P['jit'], P['jit']), z + rnd.uniform(-P['jit'], P['jit']))
            r, pith = U.fit_piece(kind, mid, c, cr, P['fill'])
            if k == 0:                                  # нижний ряд — на земле
                zmin = min(q[1] for q in U.piece_poly(kind, r, mid, 36, 0.0)[0])
                pith = (pith[0], -zmin)
            placed.append((kind, r, mid, pith))
        if n % 2 == 1 and k < len(P['rows']) - 1:      # верхний ряд уже — куча горкой                                  # края нечётного ряда — половинки плоским боком наружу
            for sgn in (-1, 1):
                placed.append(("H", P['edge_r'], 90 - sgn * 90 + rnd.uniform(-6, 6), (sgn * P['edge_x'], z)))
    bm = bmesh.new()
    polys = []
    Ln = P['length']
    for i, (kind, r, mid, pith) in enumerate(placed):
        ln = Ln + rnd.uniform(-P['len_jit'], P['len_jit'])
        off = rnd.uniform(-P['off_jit'], P['off_jit'])
        poly = U.log_piece(bm, kind, r, pith, -ln / 2 + off, ln / 2 + off, mid=mid, mi=(0, 1, 2),
                           seed=P['seed'] + i * 7, tilt=P['end_tilt'], uv_r=P['end_uv_r'])
        polys.append(poly)
    logs = L.new_object(col, "Logs", bm, [m_bark, m_split, m_end])

    bm = bmesh.new()
    for k, pts in enumerate(P['twigs']):
        sp = S.spline(pts, 0.04)
        n = len(sp)
        r0, r1 = P['twig_r']
        W.tube(bm, sp, [r0 + (r1 - r0) * i / (n - 1) for i in range(n)], seg=7, mi=0, mi_end=1, uv_s=1.6, cap0=False,
               tip1=0.01, barkf=lambda a, s, k=k: W.bark(a, s, k, amp=0.05))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    W.smooth(L.new_object(col, "Twigs", bm, [m_bark, m_end]))

    # ядро: по силуэту кучи, чуть внутрь — даёт толстый контур и тёмные щели между поленьями
    sec = U.core_section(polys, inset=P['core_inset'], zmin=0.0)
    bm = bmesh.new()
    yi = Ln / 2 - P['core_y_in']
    U.extrude_xz(bm, sec, -yi, yi)
    L.new_object(col, "Core", bm, [m_core])
    return sc


sc = build()
W.report(sc)
A.preview_ao(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "Woodpile", P, ("Core",), CONCEPT_DIR, target=(0.0, 0.0, 0.55), dist=4.0, views=(-32, 30), height=0.38,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature"}, res=(1200, 1000))
print("RESULT", result)
