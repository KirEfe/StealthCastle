"""Скамья старого дома (концепт: ArtSource/Generated/Props/bench/concept.jpg). Замена Bench_Hunyuan.

Тяжёлое сиденье из двух толстых плах (расколотое бревно: щель между плахами, передний низ скруглён, остатки
коры, торцы с годовыми кольцами) на четырёх коротких ногах-чурбаках, расширенных к низу, у ног — мох.
Пустота под сиденьем настоящая. Все размеры — в P.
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
import house_parts_seating as H  # noqa: E402

importlib.reload(L)
importlib.reload(S)
importlib.reload(H)

P = dict(
    W=0.86, Z=0.42,                  # длина и верх сиденья
    top_t=0.165,                       # толщина плах
    planks=(0.175, 0.165), gap=0.012,  # ширина плах (задняя, передняя) и щель между ними
    belly=0.07,                       # скругление переднего низа (бревно)
    cracks=(('x', -0.03, 0.006, -0.4, 0.05, 0.006), ('x', 0.035, 0.005, -0.1, 0.42, 0.005),
            ('x', 0.0, 0.005, 0.15, 0.38, 0.004)),
    core_inset=0.025,                 # скрытое ядро сиденья (толстый контур) — на столько внутри плах
    leg_x=0.27, leg_y=0.062,          # ноги: центр по X и Y
    leg_r=(0.08, 0.056), leg_flare=0.55, leg_ridges=5, leg_sides=10,
    moss=11,
    seed=21,
    ink=0.05, ink_fine=0.012,
)
TOP = (0.54, 0.49, 0.43)
TOP_BACK = (0.51, 0.46, 0.41)
LEG = (0.48, 0.43, 0.38)
BARK = (0.36, 0.29, 0.23)
END = (0.66, 0.58, 0.48)
MOSS = (0.42, 0.48, 0.20)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/bench"
VERSION = "v6"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("Bench")
    col = sc.collection
    m_top = H.wood("BE_Top", TOP)
    m_top2 = H.wood("BE_TopBack", TOP_BACK)
    m_leg = H.wood("BE_Leg", LEG, tex="T_bark_stump.jpg", mix=0.35)
    m_end = H.wood("BE_End", END, tex="T_end_grain.jpg", mix=0.5)
    m_moss = L.material("BE_Moss", MOSS, rough=1.0)
    W, Z, T = P['W'], P['Z'], P['top_t']
    wb, wf = P['planks']
    g = P['gap']
    span = wb + wf + g
    y_front = -span / 2 + wf / 2
    y_back = span / 2 - wb / 2
    # --- плахи сиденья: задняя чуть ниже и уже, передняя — с округлым низом и корой ---
    back = H.plank(col, "Plank_Back", (W - 0.02, wb, T - 0.01), (0.005, y_back, Z - (T - 0.01) / 2 - 0.004), m_top2,
                   bend=0.004, lump=0.005, cuts=(12, 5, 5), seed=rnd.randrange(99), bevel=0.012, belly=(1, P['belly'] * 0.6))
    front = H.plank(col, "Plank_Front", (W, wf, T), (0, y_front, Z - T / 2), m_top, bend=0.006, bow=-0.006, lump=0.006,
                    cuts=(12, 5, 5), seed=rnd.randrange(99), bevel=0.012, belly=(-1, P['belly']))
    # кора: пятнами на переднем боку, гуще к низу (рисуется в цвет — без лишних тел и контура)
    for m in (m_top, m_top2):       # трещины вдоль волокон (координаты плахи, м)
        H.cracks(m, P['cracks'], color=(0.25, 0.21, 0.18))
    H.patches(m_top, BARK, scale=7.0, level=0.62, z_grad=4.0, z_mid=0.0)
    # скрытое ядро сиденья — толстый контур на одну выпуклую массу (у каждой плахи толстая оболочка
    # дала бы чёрную стенку в щели между ними); сами плахи — тонкий контур
    ci = P['core_inset']
    H.plank(col, "Top_Core", (W - 2 * ci, span - 2 * ci, T - 2 * ci), (0, 0, Z - T / 2), m_top2, cuts=(6, 4, 4),
            bevel=0, uv=False, belly=(-1, max(P['belly'] - ci, 0.01)))
    for ob in (back, front):
        H.end_grain(ob, m_end, axis=0, scale=1.15)

    # --- ноги-чурбаки: шире к низу, корневые жилы у основания ---
    bm = bmesh.new()
    r_top, r_bot = P['leg_r']
    fl, nr = P['leg_flare'], P['leg_ridges']
    h_leg = Z - T + 0.03
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * P['leg_x'] + rnd.uniform(-0.01, 0.01), sy * P['leg_y']
            lean = Vector((sx * 0.012, sy * 0.006, 0))
            pts = [Vector((cx, cy, 0)) + lean, Vector((cx, cy, h_leg * 0.5)) + lean * 0.4, Vector((cx, cy, h_leg))]
            pts = S.spline(pts, 0.04)
            vs = S.tube(bm, pts, lambda u: r_bot + (r_top - r_bot) * u ** 0.7, sides=P['leg_sides'])
            ph = rnd.uniform(0, 6)
            for v in vs:
                t = max(0.0, 1 - v.co.z / (h_leg * 0.55))
                d = Vector((v.co.x - cx, v.co.y - cy, 0))
                a = math.atan2(d.y, d.x)
                k = 1 + fl * t ** 2 * max(0.0, math.cos(nr * a + ph)) + 0.05 * math.sin(3 * a + ph + v.co.z * 9)
                v.co.x, v.co.y = cx + d.x * k, cy + d.y * k
                v.co.z = max(v.co.z, 0.0)
    H.poke_ngons(bm)
    legs = L.new_object(col, "Legs", bm, [m_leg])
    # --- мох у ног ---
    bm = bmesh.new()
    for sx in (-1, 1):
        for sy in (-1, 1):
            H.tuft(bm, (sx * P['leg_x'], sy * P['leg_y'] - 0.02 * (sy < 0), 0.0), r_bot * 1.3, P['moss'], rnd, h=0.045)
    L.new_object(col, "Moss", bm, [m_moss])
    return sc


H.prep_ink()
sc = build()
H.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
if __name__ != "__probe__":
  result = L.finish(sc, "Bench", P, ("Top_Core",), CONCEPT_DIR, target=(0.0, 0, 0.2), dist=2.3, views=(-32, 30), height=0.6,
                  version=VERSION, export=EXPORT, res=(1100, 900), meta={"collider": "box"})
  print("RESULT", result)
