"""Прялка старого дома — ключевой предмет пролога (концепт: ArtSource/Generated/Props/spinning_wheel/concept.jpg).
Замена SpinningWheel_Hunyuan.

Наклонная массивная станина-скамья с прорезью под колесо на трёх разведённых ногах с распорками; над её левым концом — большое колесо (≈ 2/3 высоты, низ уходит в прорезь):
обод из шести косяков с тёмными стыками, восемь точёных спиц с просветами, ступица на оси между двумя
стойками, болт спереди; сзади — кривошип и шатун к педали у пола. На правом конце — две стойки с навершиями и веретено
с толстым мотком пряжи (кудель), шкив; нить тянется к серому полотну, переброшенному через станину. Все размеры — в P.
Толстый контур — только у спрятанного ядра станины (Core); сама станина, колесо, спицы и всё мелкое — тонкий.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
import house_parts_storage as H  # noqa: E402

importlib.reload(L)
importlib.reload(S)
importlib.reload(H)

P = dict(
    # станина: длина, ширина, толщина; центр по X; верх плиты у колеса (x = wheel_x); наклон (подъём к +X)
    table=(0.90, 0.25, 0.075), table_x=0.05, table_top=0.43, tilt_deg=10.0,
    slot=(-0.355, 0.175, 0.08),        # прорезь под колесо в станине: x от, x до, ширина по Y (колесо проходит сквозь неё)
    end_block=0.045,                   # перемычка на левом торце, замыкающая вилку
    core_in=(0.025, 0.02),             # спрятанное ядро (толстый контур) утоплено в станину: по бокам, по высоте
    leg_w=0.075,
    # ноги: (верх x, y) → (низ x, y)
    legs=(((-0.33, -0.085), (-0.38, -0.2)), ((-0.33, 0.085), (-0.45, 0.25)), ((0.42, 0.0), (0.51, 0.06))),
    # колесо: центр x, z; средний радиус обода, полуширина обода (радиальная), полутолщина (по оси)
    wheel_x=-0.14, wheel_z=0.72, rim_R=0.318, rim_r=0.052, rim_axial=0.03,
    felloes=6, felloe_gap=0.014,       # косяков в ободе, ширина нарисованного стыка (м)
    spokes=8, spoke_r=0.016, hub=(0.07, 0.085),
    post=(0.09, 0.04), post_y=0.07, post_lean=-0.11, post_over=0.075,   # стойки колеса: сечение, y, наклон верха по X, выше оси на
    treadle=(0.30, 0.11, 0.025), treadle_z=0.07,
    # прялочный узел справа: стойки x, высота верха; веретено z; моток: центр x, длина, радиус
    flyer_posts=(0.27, 0.47), flyer_post_w=0.048, flyer_top=0.86, spindle_z=0.76,
    yarn=(0.385, 0.15, 0.056), whorl=(0.30, 0.042),
    cloth_x=(0.18, 0.45), cloth_hang=0.12, cloth_back=-0.035,
    seed=4,
    ink=0.05, ink_fine=0.012,
)
WOOD = (0.47, 0.43, 0.38)
WOOD_DARK = (0.38, 0.34, 0.30)
CLOTH = (0.44, 0.45, 0.46)
YARN = (0.85, 0.79, 0.64)
YARN_DARK = (0.80, 0.73, 0.58)
IRON = (0.22, 0.21, 0.20)
JOINT = (0.20, 0.18, 0.16)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/spinning_wheel"
VERSION = "v9"


def ztop(x):
    """Верх станины в точке x (плита наклонена: к +X выше)."""
    return P['table_top'] + (x - P['wheel_x']) * math.tan(math.radians(P['tilt_deg']))


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("SpinningWheel")
    col = sc.collection
    m_wood = H.wood("SW_Wood", WOOD)
    m_dark = H.wood("SW_WoodDark", WOOD_DARK)
    m_iron = L.material("SW_Iron", IRON, rough=0.6)
    tl, tw, tt = P['table']
    tx = P['table_x']
    tilt = math.radians(P['tilt_deg'])
    # --- станина: наклонная скамья с прорезью-вилкой под колесо (низ колеса уходит в неё, как на концепте).
    #     Видимые части — тонкий контур; толстый — только у спрятанного ядра Core (утоплено на core_in),
    #     иначе оболочка 5 см торчала чёрной плитой по низу и бокам скамьи ---
    x0t, x1t = tx - tl / 2, tx + tl / 2
    sx0, sx1, sw = P['slot']
    rw = (tw - sw) / 2                                     # ширина плеча вилки
    eb = P['end_block']
    ci, cz = P['core_in']
    x0t = sx0 - eb                                         # левый торец: перемычка шириной eb замыкает вилку
    pieces = [("RailF", x0t, sx1 + 0.02, -(sw / 2 + rw / 2), rw), ("RailB", x0t, sx1 + 0.02, sw / 2 + rw / 2, rw),
              ("End", x0t, sx0, 0.0, tw), ("Block", sx1, x1t, 0.0, tw)]
    for name, xa_, xb_, yc, wy in pieces:
        xc = (xa_ + xb_) / 2
        ln = xb_ - xa_
        zc = ztop(xc) - tt / 2 / math.cos(tilt)
        if name != "End":
            H.plank(col, f"Table_{name}", (ln, wy, tt), (xc, yc, zc), m_wood, rot=(0, -tilt, 0), lump=0.005,
                    seed=rnd.randrange(99), bevel=0.012, grain=0)
        else:
            H.plank(col, f"Table_{name}", (ln + 0.01, wy, tt), (xc, yc, zc), m_wood, rot=(0, -tilt, 0), lump=0.004,
                    seed=rnd.randrange(99), bevel=0.012, grain=1)
        if name in ("RailF", "RailB", "Block"):
            core = L.board(col, f"Core_{name}", (ln - 2 * ci, wy - 2 * ci, tt - 2 * cz), (xc, yc, zc), m_dark, rot=(0, -tilt, 0))
            L.box_uv(core, grain=0)
    # --- ноги и распорки ---
    bm = bmesh.new()
    lw = P['leg_w']
    tops = []
    for k, ((x0, y0), (x1, y1)) in enumerate(P['legs']):
        zt0 = ztop(x0) - tt + 0.02
        H.beam_bm(bm, (x1, y1, 0.0), (x0, y0, zt0), lw, lw, lump=0.06, seed=k)
        tops.append(((x0, y0, zt0), (x1, y1, 0.0)))

    def at(k, t):
        (a, b) = tops[k]
        return Vector(b).lerp(Vector(a), t)
    H.beam_bm(bm, at(1, 0.33), at(2, 0.36), 0.045, 0.04, lump=0.05, seed=7)        # длинная распорка
    H.beam_bm(bm, at(0, 0.16), at(1, 0.16), 0.04, 0.035, lump=0.05, seed=8)        # поперечина под педалью
    L.new_object(col, "Legs", bm, [m_dark])

    # --- колесо: обод — замкнутая трубка (сечение сплюснуто по оси), стыки косяков нарисованы тёмными полосами ---
    wx, wz = P['wheel_x'], P['wheel_z']
    R, rr, ra = P['rim_R'], P['rim_r'], P['rim_axial']
    n = P['felloes']
    bm = bmesh.new()
    a0 = rnd.uniform(0, 1)
    H.rim_ring(bm, R, rr, ra, (wx, 0, wz), joints=[a0 + k * 2 * math.pi / n for k in range(n)], joint_w=P['felloe_gap'],
               seg=48, ring=8, wobble=0.003, square=0.55)
    L.new_object(col, "Rim", bm, [m_wood, L.material("SW_Joint", JOINT)])
    # --- спицы: точёные, тонкие; между ними — настоящие просветы ---
    bm = bmesh.new()
    hr, hl = P['hub']
    sr = P['spoke_r']
    for k in range(P['spokes']):
        a = a0 * 0.5 + k * 2 * math.pi / P['spokes'] + math.pi / P['spokes']
        d = Vector((math.cos(a), 0, math.sin(a)))
        p0 = Vector((wx, 0, wz)) + d * (hr * 0.8)
        p1 = Vector((wx, 0, wz)) + d * (R - rr * 0.7)
        pts = [p0.lerp(p1, i / 10) for i in range(11)]

        def rad(u):
            bead = 0.45 * math.exp(-((u - 0.22) / 0.05) ** 2) + 0.35 * math.exp(-((u - 0.62) / 0.06) ** 2)
            return sr * (1.0 + 0.25 * math.sin(math.pi * u) + bead)
        S.tube(bm, pts, rad, sides=6)
    L.new_object(col, "Spokes", bm, [m_wood])
    # --- ступица, ось, болт, кривошип ---
    bm = bmesh.new()
    axY = L.rot_matrix(rx=math.pi / 2)
    S.lathe(bm, [(0.0, -hl / 2), (hr * 0.8, -hl / 2), (hr, -hl * 0.3), (hr, hl * 0.3), (hr * 0.8, hl / 2), (0.0, hl / 2)], seg=12,
            matrix=axY, center=(wx, 0, wz))
    L.add_cyl(bm, 0.016, 0.016, 0.3, (0, 0, 0), seg=8, matrix=L.rot_matrix(rx=math.pi / 2, loc=(wx, -0.0, wz)))
    pe = P['post_y'] + P['post'][1] / 2
    L.new_object(col, "Hub", bm, [m_dark])
    bm = bmesh.new()
    L.add_cyl(bm, 0.024, 0.02, 0.025, (0, 0, 0), seg=8, matrix=L.rot_matrix(rx=-math.pi / 2, loc=(wx, -pe - 0.008, wz)))  # болт спереди
    crank_y = pe + 0.04            # кривошип и шатун — сзади колеса: спереди они заслоняли спицы длинной палкой
    L.add_cube(bm, (0.065, 0.014, 0.03), (wx + 0.025, crank_y, wz), 1)
    pin = Vector((wx + 0.05, crank_y + 0.014, wz))
    L.add_cyl(bm, 0.008, 0.008, 0.03, (0, 0, 0), seg=6, mi=1, matrix=L.rot_matrix(rx=math.pi / 2, loc=pin))
    L.new_object(col, "Crank", bm, [m_dark, m_iron])
    # --- стойки колеса (спереди и сзади), сверху чуть наклонены к оси ---
    bm = bmesh.new()
    pw, pd = P['post']
    for k, s in enumerate((-1, 1)):
        y = s * P['post_y']
        bx = wx - P['post_lean']
        H.beam_bm(bm, (bx, y, ztop(bx) - 0.03), (wx - 0.005 * s, y, wz + P['post_over']), pw, pd, lump=0.05, seed=20 + k,
                  up=(0, 1, 0))
    L.new_object(col, "Posts", bm, [m_wood])
    # --- педаль и шатун ---
    bm = bmesh.new()
    trl, trw, trt = P['treadle']
    p_bar = at(0, 0.16).lerp(at(1, 0.16), 0.35)
    tm = L.rot_matrix(ry=math.radians(-7), loc=(p_bar.x + trl / 2 - 0.03, crank_y - 0.0, P['treadle_z']))
    L.add_cube(bm, (trl, trw, trt), (0, 0, 0), 0, tm)
    L.add_cube(bm, (0.03, trw + 0.02, 0.02), (trl / 2 - 0.03, 0, trt / 2 + 0.01), 0, tm)          # упор для ноги
    foot = tm @ Vector((-trl / 2 + 0.04, -trw / 2 + 0.02, trt / 2))
    foot = Vector((pin.x - 0.01, pin.y, foot.z))
    S.tube(bm, [foot, pin], 0.0065, sides=5, mi=0)
    L.new_object(col, "Treadle", bm, [m_dark])

    # --- прялочный узел: две стойки с навершиями, веретено, моток пряжи, шкив ---
    bm = bmesh.new()
    fw = P['flyer_post_w']
    for k, x in enumerate(P['flyer_posts']):
        z0 = ztop(x) - 0.02
        H.beam_bm(bm, (x, 0, z0), (x, 0, P['flyer_top']), fw, fw, lump=0.04, seed=30 + k)
        S.lathe(bm, [(fw * 0.62, 0.0), (fw * 0.75, 0.012), (fw * 0.55, 0.03), (fw * 0.6, 0.05), (fw * 0.3, 0.075), (0.0, 0.085)],
                seg=8, center=(x, 0, P['flyer_top'] - 0.004))
        L.add_cyl(bm, 0.009, 0.009, fw + 0.03, (0, 0, 0), seg=6, mi=1, matrix=L.rot_matrix(rx=math.pi / 2, loc=(x, 0, P['spindle_z'] + 0.05)))
    xa, xb = P['flyer_posts']
    sz = P['spindle_z']
    L.add_cyl(bm, 0.011, 0.011, xb - xa + 0.03, (0, 0, 0), seg=6, matrix=L.rot_matrix(ry=math.pi / 2, loc=((xa + xb) / 2, 0, sz)))
    wxp, wr = P['whorl']
    S.lathe(bm, [(0.012, -0.014), (wr, -0.012), (wr * 0.8, 0.0), (wr, 0.012), (0.012, 0.014)], seg=12,
            matrix=L.rot_matrix(ry=math.pi / 2), center=(wxp, 0, sz))
    # натяжной колок на правом торце станины
    xe = tx + tl / 2
    S.lathe(bm, [(0.0, 0.0), (0.022, 0.0), (0.026, 0.05), (0.032, 0.075), (0.02, 0.1), (0.0, 0.105)], seg=8,
            matrix=L.rot_matrix(ry=math.pi / 2), center=(xe - 0.03, 0.0, ztop(xe) + 0.025))
    L.new_object(col, "Flyer", bm, [m_wood, m_iron])
    # моток: толстый неровный ролик, по нему — витки нити
    bm = bmesh.new()
    yx, yl, yr = P['yarn']
    prof = [(0.0, -yl / 2), (yr * 0.45, -yl / 2), (yr * 0.85, -yl * 0.38), (yr, -yl * 0.15), (yr, yl * 0.15), (yr * 0.88, yl * 0.36),
            (yr * 0.5, yl / 2), (0.0, yl / 2)]
    vs = S.lathe(bm, prof, seg=14, matrix=L.rot_matrix(ry=math.pi / 2), center=(yx, 0, sz))
    for v in vs:
        d = v.co - Vector((v.co.x, 0, sz))
        if d.length > 1e-4:
            a = math.atan2(d.z, d.y)
            v.co += d.normalized() * (0.006 * math.sin(a * 3 + v.co.x * 60) + 0.004 * math.sin(a * 5 - v.co.x * 90))
    for k in range(2):                                        # перекрещённые витки поверх мотка
        pts = []
        ph = k * 2.1
        for i in range(25):
            u = i / 24
            x = yx - yl * 0.38 + yl * 0.76 * u
            a = ph + u * math.pi * 3.2 * (1 if k % 2 == 0 else -1)
            rad = yr * (1.0 - 0.5 * (2 * u - 1) ** 4) + 0.003
            pts.append((x, math.cos(a) * rad, sz + math.sin(a) * rad))
        S.tube(bm, pts, 0.008, sides=5, mi=1)
    # нить от мотка вниз к полотну
    S.tube(bm, S.spline([(yx - 0.04, -yr * 0.7, sz - yr * 0.6), (yx - 0.07, -0.09, sz - 0.16), (0.24, -0.08, ztop(0.24) + 0.03)], 0.03),
           0.0035, sides=4, mi=1)
    H.smooth(bm, {0})
    L.new_object(col, "Yarn", bm, [L.material("SW_Yarn", YARN), L.material("SW_YarnDark", YARN_DARK)])

    # --- полотно: лежит на станине и свисает спереди почти до пола, складками ---
    bm = bmesh.new()
    cx0, cx1 = P['cloth_x']
    y_back, y_edge = P['cloth_back'], -tw / 2
    hang = P['cloth_hang']
    ph = rnd.uniform(0, 6)

    def cloth(u, v):
        x = cx0 + (cx1 - cx0) * u
        zt0 = ztop(x) + 0.012
        if v < 0.3:                                        # на станине
            t = v / 0.3
            y = y_back + (y_edge - y_back) * t
            z = zt0 + 0.006 * math.sin(u * 13 + ph) * t
        elif v < 0.4:                                      # перегиб через край
            t = (v - 0.3) / 0.1
            a = t * math.pi / 2
            y = y_edge - math.sin(a) * 0.02
            z = zt0 - (1 - math.cos(a)) * 0.02
        else:                                              # свисает складками, низ неровный
            t = (v - 0.4) / 0.6
            bottom = hang + 0.04 * math.sin(u * 7 + ph) + 0.05 * (1 - u) ** 2
            z = (zt0 - 0.02) - (zt0 - 0.02 - bottom) * t
            # складки: крупная волна + мелкая (иглы контура от мелкой были только в предпросмотре — см. H.ink_no_even)
            fold = (0.032 * math.sin(u * 15 + ph) + 0.012 * math.sin(u * 33 + 2 * ph)) * min(1.0, t * 1.4)
            y = y_edge - 0.02 - 0.03 * t + fold
            x += 0.015 * t * math.sin(u * 9)
        return (x, y, z)
    H.sheet(bm, cloth, 26, 18, 0.016)
    H.smooth(bm)
    L.new_object(col, "Cloth", bm, [L.material("SW_Cloth", CLOTH)])
    return sc


H.prep_ink()
H.ink_no_even({"Cloth"})
sc = build()
H.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "SpinningWheel", P, ("Core",), CONCEPT_DIR, target=(0.0, 0, 0.55), dist=3.2,
                  views=(-12, 35), height=0.42, version=VERSION, export=EXPORT, res=(1000, 1000), meta={"collider": "box"})
print("RESULT", result)
