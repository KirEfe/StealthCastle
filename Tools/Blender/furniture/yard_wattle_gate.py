"""Калитка плетня (концепт: ArtSource/Generated/Props/wattle_gate/concept.jpg). В Unity — «WattleGate».

Два толстых столба (правый выше), между ними створка того же плетения, что у плетня (yard_parts_wattle):
рама из кольев-стоек, прутья змейкой; слева — железные петли, справа — деревянная щеколда (планка, засов, кольцо);
на левом столбе — подвязанный верёвкой пучок сухой травы. Толстый контур — только столбы, остальное — тонкий.
Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
import yard_parts_wattle as W  # noqa: E402
from mathutils import Vector  # noqa: E402

importlib.reload(L)
importlib.reload(S)
importlib.reload(W)

P = dict(
    posts=((-0.62, 0.085, 1.24, 0.2), (0.62, 0.085, 1.40, 0.15)),   # столбы: x, радиус, высота, срез
    # стойки створки: x, радиус, низ, верх
    uprights=((-0.40, 0.034, 0.06, 1.15), (-0.13, 0.024, 0.04, 1.21), (0.14, 0.024, 0.04, 1.21), (0.40, 0.04, 0.05, 1.18)),
    rows=17, z0=0.12, dz=0.056, rod_r=0.02, rod_sides=5, rod_step=0.08,
    rod_x=(-0.45, 0.43),                     # прутья: от (торцы торчат за левую стойку) и до
    wave=((0.008, 1), (0.005, 3)),
    moss_rows=(3, 8, 13),
    hinges=(0.3, 0.95), hinge_r=0.026,
    latch_board=(0.075, 0.028, 0.27), latch_z=0.72, latch_peg=(0.022, 0.27),   # планка; засов: радиус, длина
    herb_z=(0.95, 0.42), herb_x=-0.69, herb_y=-0.15, herb_n=10, herb_heads=7, herb_fan=0.3,   # пучок: верх-низ, положение, стебли
    post_noise=0.012,                       # неровность столбов (м)
    seed=7,
    ink=0.05, ink_fine=0.02,
)
POST = (0.58, 0.54, 0.47)
ROD = (0.53, 0.47, 0.39)
ROD_MOSS = (0.53, 0.51, 0.38)
IRON = (0.22, 0.22, 0.24)
LATCH = (0.62, 0.55, 0.44)
STRAW = (0.76, 0.66, 0.43)
STRAW_DARK = (0.62, 0.54, 0.34)
ROPE = (0.76, 0.66, 0.46)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/wattle_gate"
VERSION = "v5"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("WattleGate")
    col = sc.collection
    m_post = L.material("WG_Post", POST, tex="T_wood_beam.jpg", tex_mix=0.55)
    m_rod = L.material("WG_Rod", ROD, tex="T_bark_stump.jpg", tex_mix=0.5)
    m_moss = L.material("WG_RodMoss", ROD_MOSS, tex="T_bark_moss.jpg", tex_mix=0.5)
    m_iron = L.material("WG_Iron", IRON, rough=0.6)
    m_latch = L.material("WG_Latch", LATCH, tex="T_wood_beam.jpg", tex_mix=0.55)
    m_straw = L.material("WG_Straw", STRAW)
    m_straw2 = L.material("WG_StrawDark", STRAW_DARK)
    m_rope = L.material("WG_Rope", ROPE)

    # --- столбы (толстый контур) ---
    bm = bmesh.new()
    for k, (x, r, h, tilt) in enumerate(P['posts']):
        vs = W.log_post(bm, x, 0.0, r, h, seg=9, rings=5, tilt=tilt, tilt_dir=rnd.uniform(0, 6.28), lean=(0.0, 0.0),
                        taper=0.93, jitter=0.1, seed=31 + k)
        W.noisy([v for v in vs if 0.02 < v.co.z < h - 0.05], P['post_noise'], freq=4.0, seed=k)
    L.new_object(col, "Post", bm, [m_post])

    # --- створка: стойки и прутья ---
    bm = bmesh.new()
    for k, (x, r, z0, z1) in enumerate(P['uprights']):
        W.log_post(bm, x, 0.0, r, z1 - z0, z0=z0, seg=6, rings=3, tilt=0.5, tilt_dir=rnd.uniform(0, 6.28),
                   lean=(rnd.uniform(-0.01, 0.01), 0.0), taper=0.85, seed=41 + k)
    L.new_object(col, "Stiles", bm, [m_post])

    ups = [(x, 0.0, r) for x, r, _, _ in P['uprights']]
    x0, x1 = P['rod_x']
    bm = bmesh.new()
    for i in range(P['rows']):
        z = P['z0'] + P['dz'] * i
        zf = W.periodic_wave(x1 - x0, x0, P['wave'], P['seed'] * 100 + i)
        sign0 = -1 if i % 2 == 0 else 1
        pts = W.weave_rod_points(ups, z, x0 + rnd.uniform(0, 0.02), x1, sign0, P['rod_r'], step=P['rod_step'],
                                 zfun=lambda x, z=z, zf=zf: z + zf(x))
        W.rod(bm, pts, P['rod_r'], sides=P['rod_sides'], mi=1 if i in P['moss_rows'] else 0)
    L.new_object(col, "Rods", bm, [m_rod, m_moss])

    # --- петли: железная скоба от столба к стойке, кольцо на стойке ---
    bm = bmesh.new()
    xp, rp = P['posts'][0][0], P['posts'][0][1]
    xs, rs = P['uprights'][0][0], P['uprights'][0][1]
    hr = P['hinge_r']
    for z in P['hinges']:
        L.add_cyl(bm, hr, hr, 0.07, (xs - rs - 0.01, 0.0, z), seg=8)                      # шарнир
        L.add_cube(bm, (xs - xp - rp + 0.02, 0.05, 0.03), ((xp + rp + xs) / 2 - 0.01, 0.0, z + 0.015))  # скоба в столб
        L.add_torus(bm, rs + 0.008, 0.01, (xs, 0.0, z - 0.035), seg=10, ring=4)            # обхват стойки
    # --- щеколда: планка на правой стойке, засов в правый столб, кольцо ---
    L.new_object(col, "Hinges", bm, [m_iron])
    bm = bmesh.new()
    xr = P['uprights'][-1][0]
    bw, bd, bh = P['latch_board']
    zl = P['latch_z']
    yb = -(P['uprights'][-1][1] + P['rod_r'] * 2 + bd / 2)
    L.add_cube(bm, (bw, bd, bh), (xr - 0.04, yb, zl))
    pr, pl = P['latch_peg']
    xpost = P['posts'][1][0]
    L.add_cyl(bm, pr, pr * 0.9, pl, (0, 0, 0), seg=8, matrix=L.rot_matrix(ry=math.pi / 2, loc=(xpost - pl / 2 + 0.02, yb - bd / 2 - pr, zl + 0.02)))
    L.add_cube(bm, (0.035, 0.03, 0.06), (xr - 0.12, yb - bd / 2 - pr, zl - 0.02))   # упор-крючок под засов
    latch = L.new_object(col, "Latch", bm, [m_latch])
    L.box_uv(latch, grain=2)
    bm = bmesh.new()
    L.add_torus(bm, 0.04, 0.009, (xr - 0.07, yb - bd / 2 - pr, zl - 0.01), seg=12, ring=4, matrix=L.rot_matrix(ry=math.pi / 2))
    L.new_object(col, "LatchRing", bm, [m_iron])

    # --- пучок сухой травы на левом столбе: обвязка столба, верёвка, стебли с метёлками ---
    bm = bmesh.new()
    zt, zb = P['herb_z']
    hx, hy = P['herb_x'], P['herb_y']
    neck = Vector((hx, hy, zt - 0.08))
    zr = zt + 0.04
    L.add_torus(bm, rp + 0.008, 0.009, (xp, 0.0, zr), seg=14, ring=4, mi=2, matrix=L.rot_matrix(rx=0.08, ry=-0.12))
    S.tube(bm, S.spline([(xp + 0.02, -rp - 0.005, zr - 0.01), (hx + 0.06, hy + 0.02, zt - 0.02), neck + Vector((0.01, 0, 0.01))], 0.04),
           0.009, sides=4, mi=2)
    L.add_torus(bm, 0.03, 0.01, neck, seg=8, ring=4, mi=2)
    for k in range(P['herb_n']):
        a = 2 * math.pi * k / P['herb_n'] + rnd.uniform(-0.2, 0.2)
        spread = rnd.uniform(0.08, 0.16)
        top = neck + Vector((math.cos(a) * 0.02, math.sin(a) * 0.015, rnd.uniform(0.06, 0.12)))
        low = neck + Vector((math.cos(a) * spread, math.sin(a) * spread * 0.55 - 0.01, -(neck.z - zb) * rnd.uniform(0.7, 1.0)))
        mid = neck.lerp(low, 0.45) + Vector((math.cos(a) * 0.02, 0, 0))
        S.tube(bm, S.spline([top, neck, mid, low], 0.07), lambda u: 0.007 * (1 - 0.5 * u), sides=4, mi=k % 2)
    for k in range(P['herb_heads']):
        a = rnd.uniform(0, 2 * math.pi)
        f = k / (P['herb_heads'] - 1) - 0.5                       # веер слева направо
        t = rnd.uniform(0.55, 0.85) - abs(f) * 0.15
        dz = (neck.z - zb) * t
        c = neck + Vector((f * P['herb_fan'] * t, -0.03 + rnd.uniform(-0.025, 0.025), -dz))
        L.add_blob(bm, (rnd.uniform(0.08, 0.1), rnd.uniform(0.06, 0.075), rnd.uniform(0.2, 0.26)), c, mi=rnd.choice((0, 1)),
                   matrix=L.rot_matrix(ry=-f * 0.9))
    herbs = L.new_object(col, "Herbs", bm, [m_straw, m_straw2, m_rope])

    for o in col.objects:
        for p in o.data.polygons:
            p.use_smooth = o.name in ("Post", "Stiles", "Rods", "Herbs", "LatchRing")
    return sc


sc = build()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("TRIS", S.tri_count(sc, objs))
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Post",)        # толстые (20 см) выпуклые столбы — толстый контур; створка, железо, пучок — тонкий
result = L.finish(sc, "WattleGate", P, FRAME, CONCEPT_DIR, target=(0, 0, 0.66), dist=3.4, views=(-28, 28), height=0.3,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature", "sockets": {}})
print("RESULT", result)
