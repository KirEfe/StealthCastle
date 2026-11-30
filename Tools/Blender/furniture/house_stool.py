"""Табурет старого дома (концепт: ArtSource/Generated/Props/stool/concept.jpg). Замена Stool_Hunyuan.

Толстое круглое сиденье-спил с трещинами (нарисованы в цвет, без лишнего контура), под ним четыре тёсаные гранёные ножки,
расставленные врозь. Предмет мелкий (< 0,5 м) — контур везде тонкий. Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
import house_parts_seating as H  # noqa: E402

importlib.reload(L)
importlib.reload(S)
importlib.reload(H)

P = dict(
    H=0.45,                          # верх сиденья
    seat_r=0.205, seat_t=0.10, seat_round=0.018, seat_seg=28,
    seat_wobble=0.006,               # неровность края (не идеальный круг)
    # трещины по сиденью (рисуются в цвет): (вдоль оси, положение, ширина, от, до, волна), м
    cracks=(('x', -0.075, 0.008, -0.21, -0.02, 0.004), ('x', 0.07, 0.008, -0.05, 0.21, 0.004),
            ('x', 0.01, 0.006, 0.08, 0.21, 0.003)),
    leg_angles=(-80, 10, 100, 190),  # направления ножек в плане (град, 0 = +X)
    leg_top_r=0.13, leg_bot_r=0.186,  # расстояние ножки от центра: под сиденьем и на полу
    leg_thick=(0.044, 0.04),        # толщина ножки: низ, верх
    leg_sides=7,
    seed=4,
    ink=0.05, ink_fine=0.012,
)
SEAT = (0.64, 0.42, 0.26)
LEG = (0.52, 0.33, 0.20)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/stool"
VERSION = "v6"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("Stool")
    col = sc.collection
    m_seat = H.wood("ST_Seat", SEAT)
    m_leg = H.wood("ST_Leg", LEG)
    R, T, Z, rr = P['seat_r'], P['seat_t'], P['H'], P['seat_round']
    z0 = Z - T
    prof = [(0.0, z0), (R - rr * 1.2, z0), (R - rr * 0.3, z0 + rr * 0.4), (R, z0 + rr * 1.2), (R, Z - rr * 1.1),
            (R - rr * 0.35, Z - rr * 0.3), (R - rr * 1.3, Z), (0.0, Z)]
    ph = [rnd.uniform(0, 6.28) for _ in range(3)]

    def seat(bm):
        S.lathe(bm, prof, seg=P['seat_seg'])
        for v in bm.verts:
            a = math.atan2(v.co.y, v.co.x)
            k = 1 + P['seat_wobble'] / R * (math.sin(3 * a + ph[0]) + 0.6 * math.sin(5 * a + ph[1]))
            v.co.x *= k
            v.co.y *= k
    bm = bmesh.new()
    seat(bm)
    ob = L.new_object(col, "Seat", bm, [m_seat])
    H.round_uv(ob)
    H.cracks(m_seat, P['cracks'])

    bm = bmesh.new()
    b0, b1 = P['leg_thick']
    for i, a in enumerate(P['leg_angles']):
        a = math.radians(a)
        d = (math.cos(a), math.sin(a))
        p0 = (d[0] * P['leg_bot_r'], d[1] * P['leg_bot_r'], 0.0)
        p1 = (d[0] * P['leg_top_r'], d[1] * P['leg_top_r'], z0 + 0.03)
        H.leg(bm, p0, p1, b0, b1, sides=P['leg_sides'], bend=(rnd.uniform(-0.008, 0.008), rnd.uniform(-0.008, 0.008), 0),
              spin=rnd.uniform(0, 1))
    for v in bm.verts:              # торцы ножек срезаны по полу
        v.co.z = max(v.co.z, 0.0)
    H.poke_ngons(bm)
    H.swap_uv(L.new_object(col, "Legs", bm, [m_leg]))   # волокна вдоль ножки
    return sc


H.prep_ink()
sc = build()
H.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "Stool", P, (), CONCEPT_DIR, target=(0.0, 0, 0.24), dist=1.6, views=(-22, 35), height=0.45,
                  version=VERSION, export=EXPORT, meta={"collider": "box"})
print("RESULT", result)
