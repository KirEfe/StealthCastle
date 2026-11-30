"""Первая свеча (пролог, в руке героини). Концепт: Concepts/Furniture/candle_first.jpg (папка ArtSource: candle_first).

Самодельная восковая свеча с наплывами и обвязкой из нити в глиняном подсвечнике с кольцом-ручкой и широкой чашей.
Ручной предмет: начало координат префаба — хват (кольцо ручки), точка Flame — кончик фитиля, коллайдера нет.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402

importlib.reload(L)

P = dict(
    dish_r=0.088, dish_h=0.026,          # чаша-поддон
    cup_r=0.043, cup_h=0.045,            # стакан под свечу
    candle_r=0.037, candle_h=0.15,       # свеча (над краем поддона)
    wick_h=0.018,
    handle_R=0.033, handle_r=0.012,      # кольцо-ручка справа
    drips=9, seed=3,
    ink_fine=0.006,                      # предпросмотр контура (тонкий — предмет крошечный)
)
CLAY = (0.42, 0.31, 0.24)
WAX = (0.82, 0.56, 0.26)
TWINE = (0.76, 0.68, 0.52)
WICK = (0.15, 0.12, 0.10)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/candle_first"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("CandleFirst")
    col = sc.collection
    m_clay = L.material("CF_Clay", CLAY, rough=0.9)
    m_wax = L.material("CF_Wax", WAX, rough=0.55)
    m_twine = L.material("CF_Twine", TWINE)
    m_wick = L.material("CF_Wick", WICK)

    # --- подсвечник: чаша (низкий конус с бортиком), стакан, кольцо-ручка ---
    bm = bmesh.new()
    dr, dh = P['dish_r'], P['dish_h']
    L.add_cyl(bm, dr * 0.72, dr, dh * 0.55, (0, 0, dh * 0.275), seg=24)                 # дно и стенка
    L.add_torus(bm, dr - 0.006, 0.007, (0, 0, dh * 0.6), seg=28, ring=6)                 # бортик
    cr, ch = P['cup_r'], P['cup_h']
    L.add_cyl(bm, cr, cr * 0.96, ch, (0, 0, dh * 0.5 + ch / 2), seg=20)
    L.add_torus(bm, cr - 0.002, 0.005, (0, 0, dh * 0.5 + ch), seg=20, ring=6)
    hx = cr + P['handle_R'] + 0.002
    hz = dh * 0.5 + ch * 0.75
    L.add_torus(bm, P['handle_R'], P['handle_r'], (hx, 0, hz), seg=18, ring=6, matrix=L.rot_matrix(rx=math.pi / 2))
    holder = L.new_object(col, "Holder", bm, [m_clay])

    # --- свеча: неровный цилиндр, наплывы, лужица у стакана, фитиль ---
    bm = bmesh.new()
    z0 = dh * 0.5 + ch - 0.01
    h = P['candle_h']
    vs = L.add_cyl(bm, P['candle_r'], P['candle_r'] * 0.97, h, (0, 0, z0 + h / 2), seg=16)
    for v in vs:                                    # вмятины и чуть оплывший верх
        v.co.x += rnd.uniform(-0.002, 0.002)
        v.co.y += rnd.uniform(-0.002, 0.002)
        if v.co.z > z0 + h - 0.001:
            v.co.z -= rnd.uniform(0, 0.008)
    top = z0 + h - 0.004
    L.add_torus(bm, P['candle_r'] - 0.003, 0.0075, (0, 0, top), seg=18, ring=8)   # оплывший бортик сверху
    for k in range(P['drips']):
        # потёк: столбик с круглой каплей на конце (не шип)
        a = rnd.uniform(0, 2 * math.pi)
        ln = rnd.uniform(0.02, 0.06)
        w = rnd.uniform(0.011, 0.016)
        cx, cy = math.cos(a) * (P['candle_r'] + 0.001), math.sin(a) * (P['candle_r'] + 0.001)
        L.add_cyl(bm, w / 2, w / 2, ln, (cx, cy, top - ln / 2), seg=8)
        L.add_blob(bm, (w * 1.05, w * 0.9, w * 1.2), (cx * 0.985, cy * 0.985, top - ln), 0, subdiv=2)   # капля прижата к свече
    for k in range(3):                              # наплывы через край стакана
        a = rnd.uniform(-2.2, -0.6)
        L.add_blob(bm, (0.014, 0.012, 0.026), (math.cos(a) * (cr + 0.001), math.sin(a) * (cr + 0.001), dh * 0.5 + ch - 0.004), 0, subdiv=2)
    L.add_cyl(bm, 0.0035, 0.0028, P['wick_h'], (0, 0, z0 + h - 0.004 + P['wick_h'] / 2), seg=6, mi=1)
    candle = L.new_object(col, "Candle", bm, [m_wax, m_wick])

    # --- обвязка нитью с узлом ---
    bm = bmesh.new()
    zt = z0 + h * 0.36
    for k, dz in enumerate((0.0, 0.009)):
        L.add_torus(bm, P['candle_r'] + 0.003, 0.0028, (0, 0, zt + dz), seg=20, ring=5,
                    matrix=L.rot_matrix(rx=math.radians(4 - k * 6)))
    L.add_blob(bm, (0.012, 0.009, 0.011), (P['candle_r'] * 0.75, -P['candle_r'] * 0.75, zt + 0.004), 0)
    for k in range(2):
        L.add_cyl(bm, 0.0025, 0.002, 0.022, (P['candle_r'] * 0.78 + k * 0.004, -P['candle_r'] * 0.78, zt - 0.01), seg=5,
                  matrix=L.rot_matrix(ry=math.radians(10 - 20 * k)))
    twine = L.new_object(col, "Twine", bm, [m_twine])
    return sc, (hx, 0, hz), (0, 0, z0 + h + P['wick_h'])


sc, grip, flame = build()
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "CandleFirst", P, (), CONCEPT_DIR, target=(0.02, 0, 0.085), dist=0.62, views=(-25, 25), height=0.45,
                  version="v3", export=EXPORT, origin=grip,
                  meta={"collider": "none", "sockets": {"Flame": flame, "Grip": grip}})
print("RESULT", result)
