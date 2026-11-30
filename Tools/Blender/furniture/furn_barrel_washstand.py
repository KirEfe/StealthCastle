"""Умывальник из бочки. Концепт: Concepts/Furniture/furn_barrel_washstand.jpg (папка ArtSource: furn_barrel_washstand).

Низкая бочка (клёпки с настоящими щелями, два железных обруча, роспись зелёной полосой и бирюзовым зигзагом),
за ней столб с кронштейном: на верёвке висит глиняный кувшин с носиком, на колышке — льняное полотенце.
На краю бочки — дощечка с травяным мылом, в бочке — деревянный ковш.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402

importlib.reload(L)
importlib.reload(S)

P = dict(
    barrel_h=0.56, r_end=0.315, r_mid=0.355,   # бочка: высота, радиус у краёв и в пузе
    staves=16, stave_t=0.032, stave_gap=0.005, rim_jitter=0.016,
    hoops_z=(0.11, 0.40), hoop_h=0.045,
    bottom_z=0.10,                            # дно внутри
    post=(0.27, 0.25), post_wh=(0.12, 0.12), post_h=1.22,
    arm_len=0.52, arm_turn_deg=5, arm_z=1.13,
    jug_at=0.62,                              # где на кронштейне висит кувшин (доля длины от столба)
    jug_scale=1.0, jug_tilt_deg=-26, jug_drop=0.12,   # jug_drop — зазор от кронштейна до горла кувшина
    peg_z=0.98,
    seed=4,
    ink=0.05, ink_fine=0.012,
)
WOOD = (0.82, 0.56, 0.26)
WOOD_POST = (0.80, 0.53, 0.25)
WOOD_INNER = (0.55, 0.35, 0.17)
GREEN_PAINT = (0.55, 0.62, 0.30)
TEAL_PAINT = (0.36, 0.58, 0.55)
IRON = (0.30, 0.27, 0.26)
CLAY = (0.80, 0.50, 0.32)
CLAY_BAND = (0.58, 0.53, 0.47)
LINEN = (0.93, 0.90, 0.82)
LINEN_STRIPE = (0.60, 0.55, 0.48)
ROPE = (0.66, 0.55, 0.38)
SOAP = (0.60, 0.68, 0.42)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/furn_barrel_washstand"


def rprof(z):
    h = P['barrel_h']
    t = (z - h / 2) / (h / 2)
    return P['r_end'] + (P['r_mid'] - P['r_end']) * (1 - t * t)


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("BarrelWashstand")
    col = sc.collection
    m_wood = L.material("BW_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_post = L.material("BW_Post", WOOD_POST, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_green = L.material("BW_Green", GREEN_PAINT, tex="T_wood_beam.jpg", tex_mix=0.4)
    m_teal = L.material("BW_Teal", TEAL_PAINT, tex="T_wood_beam.jpg", tex_mix=0.4)
    m_iron = L.material("BW_Iron", IRON, rough=0.6)
    m_inner = L.material("BW_WoodInner", WOOD_INNER, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_clay = L.material("BW_Clay", CLAY)
    m_band = L.material("BW_ClayBand", CLAY_BAND)
    m_linen = L.material("BW_Linen", LINEN)
    m_stripe = L.material("BW_LinenStripe", LINEN_STRIPE)
    m_rope = L.material("BW_Rope", ROPE)
    m_soap = L.material("BW_Soap", SOAP, rough=0.5)

    # --- клёпки: доска, согнутая по профилю бочки; щели между клёпками настоящие ---
    N, H, T = P['staves'], P['barrel_h'], P['stave_t']
    dz = H / 16
    for i in range(N):
        ac = 2 * math.pi * (i + 0.5) / N
        w = 2 * math.pi * P['r_mid'] / N - P['stave_gap']
        hi = H + rnd.uniform(-P['rim_jitter'], P['rim_jitter'])

        def warp(co, size, ac=ac, hi=hi):
            zz = (co.z + size[2] / 2) * hi / size[2]
            r = rprof(min(zz, H)) - (co.y + size[1] / 2)
            a = ac + co.x / rprof(min(zz, H))
            return Vector((math.cos(a) * r, math.sin(a) * r, zz))
        ob = L.board(col, f"Stave_{i:02d}", (w, T, H), (0, 0, 0), m_wood, cuts=(1, 0, 15), warp=warp)
        ob.data.materials.append(m_green)
        ob.data.materials.append(m_teal)
        ob.data.materials.append(m_inner)
        zig = 4 + (0, 1, 2, 3, 4, 3, 2, 1)[i % 8]                      # бирюзовый зигзаг: полоса через клёпку выше/ниже
        for p in ob.data.polygons:
            c = p.center
            radial = p.normal.dot(Vector((c.x, c.y, 0)).normalized())
            if radial < -0.5:
                p.material_index = 3                        # внутренняя сторона — темнее (в тени)
                continue
            if radial < 0.5:
                continue
            band = int(c.z / dz)
            if band == 13:
                p.material_index = 1
            elif band == zig:
                p.material_index = 2
        L.box_uv(ob, grain=2, offset=(rnd.random(), rnd.random()))

    # --- обручи и дно ---
    bm = bmesh.new()
    hh = P['hoop_h']
    for z in P['hoops_z']:
        r0 = rprof(z) + 0.002
        S.lathe(bm, [(r0, z - hh / 2), (r0 + 0.012, z - hh / 2), (r0 + 0.012, z + hh / 2), (r0, z + hh / 2)], seg=40)
    L.new_object(col, "Hoops", bm, [m_iron])
    bm = bmesh.new()
    L.add_cyl(bm, rprof(P['bottom_z']) - T + 0.004, rprof(P['bottom_z']) - T + 0.004, 0.03, (0, 0, P['bottom_z']), seg=24)
    ob = L.new_object(col, "Bottom", bm, [m_inner])
    L.box_uv(ob, grain=0)

    # --- столб, кронштейн, подкос, лапа ---
    px, py = P['post']
    pw, pd = P['post_wh']
    ph = P['post_h']

    def warp_post(co, size):
        t = (co.z + size[2] / 2) / size[2]
        co.x *= 1.0 + 0.12 * (1 - t)
        co.y *= 1.0 + 0.12 * (1 - t)
        co.x += 0.012 * math.sin(t * 5.0)
        return co
    posts = [L.board(col, "Post", (pw, pd, ph), (px, py, ph / 2), m_post, cuts=(0, 0, 6), warp=warp_post)]
    posts.append(L.board(col, "PostCap", (pw + 0.03, pd + 0.03, 0.05), (px + 0.005, py, ph + 0.02), m_post,
                         rot=(0, math.radians(-3), 0)))
    posts.append(L.board(col, "PostFoot", (0.26, 0.2, 0.07), (px + 0.03, py + 0.02, 0.035), m_post))
    turn = math.radians(P['arm_turn_deg'])
    d = Vector((-math.cos(turn), math.sin(turn), 0))       # от столба влево и вперёд
    al = P['arm_len']
    az = P['arm_z']

    def warp_arm(co, size):
        u = co.x / size[0] + 0.5                         # 0 — свободный конец, 1 — у столба
        co.z += 0.02 * math.sin(math.pi * u)
        if u < 0.14 and co.z > 0:                         # загнутый вверх конец
            co.z += 0.06 * (1 - u / 0.14)
        return co
    arm_c = Vector((px, py, az)) + d * (al / 2 - 0.03)
    posts.append(L.board(col, "Arm", (al, 0.085, 0.08), tuple(arm_c), m_post, cuts=(8, 0, 0), warp=warp_arm,
                         rot=(0, 0, math.atan2(d.y, d.x) + math.pi)))
    bm = bmesh.new()   # подкос дугой
    b0 = Vector((px, py, az - 0.36)) + d * 0.05
    b1 = Vector((px, py, az - 0.04)) + d * 0.26
    S.tube(bm, S.spline([b0, b0.lerp(b1, 0.5) + d * -0.04 + Vector((0, 0, -0.05)), b1], 0.04), 0.03, sides=6)
    posts.append(L.new_object(col, "Brace", bm, [m_post]))
    for ob in posts:
        if ob.name != "Brace":
            L.box_uv(ob, grain=2 if ob.name == "Post" else 0, offset=(rnd.random(), rnd.random()))
            L.bevel(ob, 0.01, 1)
    bm = bmesh.new()   # скоба, держащая бочку у столба
    L.add_cube(bm, (0.16, 0.03, 0.06), (0, 0, 0), matrix=L.rot_matrix(rz=math.atan2(py, px) + math.pi / 2,
                                                                        loc=(px * 0.97, py * 0.97, 0.42)))
    L.new_object(col, "Strap", bm, [m_iron])

    # --- кувшин на верёвке ---
    hang = Vector((px, py, az)) + d * (al * P['jug_at'])
    js = P['jug_scale']
    tilt = math.radians(P['jug_tilt_deg'])
    jug_pos = hang + Vector((0.0, 0.0, -P['jug_drop'] - 0.30 * js))
    M = Matrix.Translation(jug_pos) @ Matrix.Rotation(math.atan2(d.y, d.x) + math.pi, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'Y') \
        @ Matrix.Scale(js, 4)
    bm = bmesh.new()
    lower = [(0.0, 0.0), (0.07, 0.0), (0.1, 0.035), (0.123, 0.095)]
    band = [(0.123, 0.095), (0.128, 0.105), (0.127, 0.14)]
    upper = [(0.127, 0.14), (0.118, 0.17), (0.085, 0.215), (0.058, 0.25), (0.06, 0.28), (0.078, 0.305), (0.07, 0.318),
             (0.05, 0.29), (0.0, 0.262)]
    S.lathe(bm, lower, seg=18, matrix=M)
    S.lathe(bm, band, seg=18, matrix=M, mi=1)
    S.lathe(bm, upper, seg=18, matrix=M)
    # носик (смотрит вниз-влево, к бочке) и ручка-петля с другой стороны
    S.tube(bm, S.spline([(-0.09, 0, 0.075), (-0.15, 0, 0.06), (-0.19, 0, 0.085), (-0.2, 0, 0.1)], 0.02),
           lambda u: 0.032 - 0.013 * u, sides=8, matrix=M)
    S.lathe(bm, [(0.02, -0.004), (0.026, 0.0), (0.024, 0.012)], seg=8,
            matrix=M @ Matrix.Translation((-0.2, 0, 0.1)) @ Matrix.Rotation(-0.6, 4, 'Y'))   # губа носика
    S.tube(bm, S.spline([(0.08, 0, 0.225), (0.15, 0, 0.25), (0.19, 0, 0.18), (0.17, 0, 0.11), (0.115, 0, 0.09)], 0.025),
           0.014, sides=6, matrix=M, flat=0.6)
    L.new_object(col, "Jug", bm, [m_clay, m_band])
    bm = bmesh.new()   # верёвка: от кронштейна к ручке
    grip = M @ Vector((0.16, 0, 0.245))
    top = hang + Vector((0, 0, -0.03))
    S.tube(bm, S.spline([top + Vector((0.025, 0, 0.07)), top + Vector((0.03, 0, -0.04)), top.lerp(grip, 0.5) + Vector((0.02, 0, 0)),
                         grip + Vector((0.0, 0, 0.0))], 0.03), 0.009, sides=5)
    S.tube(bm, [Vector(p) + hang for p in ((0.0, -0.06, 0.06), (0.0, -0.06, -0.06), (0.0, 0.06, -0.06), (0.0, 0.06, 0.06))],
           0.009, sides=5, closed=True)   # петля вокруг кронштейна
    L.new_object(col, "Rope", bm, [m_rope])

    # --- колышек и полотенце ---
    pz = P['peg_z']
    bm = bmesh.new()
    L.add_cyl(bm, 0.018, 0.016, 0.2, (0, 0, 0), seg=8, matrix=L.rot_matrix(ry=math.pi / 2, loc=(px + pw / 2 + 0.09, py - 0.03, pz)))
    L.add_blob(bm, (0.035, 0.035, 0.035), (px + pw / 2 + 0.19, py - 0.03, pz), 0)
    peg = L.new_object(col, "Peg", bm, [m_post])
    tx = px + pw / 2 + 0.1
    ty = py - 0.03
    path = [(tx + 0.03, ty - 0.085, 0.53), (tx + 0.01, ty - 0.07, 0.7), (tx, ty - 0.05, 0.88), (tx, ty - 0.032, pz + 0.008),
            (tx, ty - 0.014, pz + 0.032), (tx, ty + 0.014, pz + 0.032), (tx, ty + 0.032, pz + 0.008), (tx, ty + 0.045, 0.9),
            (tx - 0.01, ty + 0.06, 0.7)]
    path = S.spline(path, 0.05)

    def fold(u, s):
        amp = 0.03 * min(1.0, abs(u - 0.55) * 2.2)
        tip = max(0.0, 0.25 - u) * 4                     # нижний край: один угол свисает ниже (как в концепте)
        return (0.0, amp * math.sin(s * 16.0 + u * 4.0), -0.07 * tip * (s + 0.5))

    def stripes(i, u):
        return 1 if (0.06 < u < 0.085) or (0.11 < u < 0.13) else 0
    bm = bmesh.new()
    S.ribbon(bm, path, (1, 0, 0), 0.17, 0.012, nw=10, mi_fn=stripes, offset_fn=fold)
    L.new_object(col, "Towel", bm, [m_linen, m_stripe])

    # --- дощечка на краю бочки и мыло ---
    pr = math.radians(-35)
    plank_c = (0.12, 0.17, H + P['rim_jitter'] + 0.016)
    pl = L.board(col, "Plank", (0.48, 0.115, 0.03), plank_c, m_wood, cuts=(4, 0, 0),
                 warp=lambda co, size: Vector((co.x, co.y + 0.01 * math.sin(co.x * 8), co.z)), rot=(0, 0, pr))
    L.box_uv(pl, grain=0)
    L.bevel(pl, 0.006, 1)
    bm = bmesh.new()
    sx = plank_c[0] + 0.17 * math.cos(pr)
    sy = plank_c[1] + 0.17 * math.sin(pr)
    S.pillow(bm, (0.11, 0.07, 0.042), (sx, sy, plank_c[2] + 0.015 + 0.021), e_side=0.25, e_top=0.35, nu=12, nv=6,
             matrix=L.rot_matrix(rz=pr + 0.15))
    L.new_object(col, "Soap", bm, [m_soap])

    # --- ковш: полая чаша и длинная ручка через край ---
    bm = bmesh.new()
    lm = Matrix.Translation((-0.13, -0.06, 0.5)) @ Matrix.Rotation(math.radians(165), 4, 'Z') @ Matrix.Rotation(math.radians(-6), 4, 'Y')         @ Matrix.Scale(1.2, 4)
    S.lathe(bm, [(0.0, 0.0), (0.045, 0.006), (0.068, 0.03), (0.072, 0.06), (0.064, 0.062), (0.058, 0.036),
                 (0.038, 0.016), (0.0, 0.012)], seg=14, matrix=lm)
    S.tube(bm, S.spline([(0.062, 0, 0.055), (0.15, 0, 0.09), (0.25, 0, 0.115), (0.33, 0, 0.125)], 0.04),
           lambda u: 0.018 + 0.008 * max(0.0, u - 0.75) * 4, sides=6, matrix=lm, flat=0.7)
    L.new_object(col, "Ladle", bm, [m_wood])
    return sc


sc = build()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("TRIS", S.tri_count(sc, objs))
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "BarrelWashstand", P, ("Post", "Arm"), CONCEPT_DIR, target=(0.05, 0, 0.6), dist=3.3,
                  views=(-28, 28), height=0.68, version="v6", export=EXPORT, meta={"collider": "box"})
print("RESULT", result)
