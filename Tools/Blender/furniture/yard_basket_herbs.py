"""Корзина с травами (концепт: ArtSource/Generated/Props/basket_herbs/concept.jpg). В Unity — «BasketHerbs».

Круглая плетёная корзина-миска: стенки — тело вращения рядами плетения (рисунок лент и стоек — текстура, нарисованная
кодом, каждый ряд чуть выпуклый), по кромке — витой жгут из двух прядей, высокая витая ручка (просвет под ней настоящий).
Внутри — тёмная подстилка из трав, слева — пучок широких лопастных листьев (шалфей/дубок), посередине — стебли
с лиловыми цветами, справа — перистый пучок; пучки перетянуты бечёвкой; спереди справа — два гриба.
Толстый контур — только наружная стенка (Body); кромка, ручка, травы, грибы — тонкий. Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
import nat_parts_wood as NW  # noqa: E402
import yard_parts_woven as Y  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

importlib.reload(L)
importlib.reload(S)
importlib.reload(Y)

P = dict(
    r_bot=0.165, r_top=0.248, h=0.262, round_bot=0.03,   # стенка: радиус у дна, у кромки, высота, скругление дна
    rows=7, stakes=28, seg=32, bump=0.006,              # ряды лент, стойки по кругу, сегменты, выпуклость ряда
    wall=0.018, inner_floor=0.07,                        # толщина стенки, дно внутри
    rim_r=0.026, rim_pitch=0.085,                        # кромка-жгут: радиус пряди, шаг витка
    handle_r=0.02, handle_pitch=0.095, handle_top=0.565, handle_yaw=-1.36, handle_sq=0.75,   # ручка: верх, поворот, «квадратность»
    fan_yaw=math.radians(-28),                         # пучки — веером в плоскости, обращённой к основному ракурсу
    bed_z=0.2,                                          # верх подстилки из трав
    tie_l=(-0.07, -0.05, 0.25), left_n=7, left_fan=(112, 178), left_leaf=(0.2, 0.105),   # левый пучок: узел, листья, веер (град)
    tie_r=(0.03, 0.02, 0.25), right_n=6, right_fan=(15, 70), right_leaf=(0.23, 0.08), right_sharp=0.42,   # правый пучок: перистые вайи
    flowers=((-0.1, 0.05, 0.43), (-0.03, 0.08, 0.46), (-0.08, -0.02, 0.37)), flower_r=0.03,
    mush=(((0.02, -0.06, 0.2), (0.1, -0.55, 0.83), 0.12, 0.062), ((0.1, -0.03, 0.21), (0.3, -0.5, 0.8), 0.14, 0.068)),
    seed=7,
    ink=0.05, ink_fine=0.02,
)
STRAND = (0.72, 0.55, 0.33)
STAKE = (0.63, 0.47, 0.28)
GAP = (0.22, 0.14, 0.07)
ROPE = (0.70, 0.53, 0.31)
LEAF = [(0.45, 0.56, 0.41), (0.38, 0.49, 0.35), (0.53, 0.62, 0.45)]
STEM = (0.40, 0.48, 0.29)
BED = (0.28, 0.33, 0.22)
FLOWER = (0.56, 0.40, 0.76)
EYE = (0.92, 0.86, 0.52)
TWINE = (0.55, 0.41, 0.25)
CAP = (0.44, 0.32, 0.23)
MSTEM = (0.83, 0.75, 0.60)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/basket_herbs"
VERSION = "v7"


def rfun(z):
    t = max(0.0, min(1.0, z / P['h']))
    return P['r_bot'] + (P['r_top'] - P['r_bot']) * (1 - (1 - t) ** 2) - P['round_bot'] * (1 - t) ** 10


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("BasketHerbs")
    col = sc.collection
    wtex = Y.weave_tex("T_yard_weave", strand=STRAND, stake=STAKE, gap=GAP, seed=P['seed'])
    m_weave = Y.tex_material("BH_Weave", wtex)
    m_inner = Y.tex_material("BH_WeaveIn", wtex, tint=(0.72, 0.68, 0.64))
    m_rope = L.material("BH_Rope", ROPE, tex="T_wood_beam.jpg", tex_mix=0.45)
    m_leaf = [L.material(f"BH_Leaf{i}", c, rough=0.9) for i, c in enumerate(LEAF)]
    m_stem = L.material("BH_Stem", STEM)
    m_bed = L.material("BH_Bed", BED)
    Y.patches(m_bed, [(LEAF[1], 18.0, 0.45, 1), (LEAF[0], 26.0, 0.25, 2)])
    m_flower = L.material("BH_Flower", FLOWER, rough=0.8)
    m_eye = L.material("BH_Eye", EYE)
    m_twine = L.material("BH_Twine", TWINE)
    m_cap = L.material("BH_Cap", CAP, rough=0.75)
    m_mstem = L.material("BH_MStem", MSTEM)

    h, rows = P['h'], P['rows']
    # --- наружная стенка (толстый контур) и внутренняя ---
    bm = bmesh.new()
    Y.woven_shell(bm, rfun, 0.0, h, rows, seg=P['seg'], sub=2, bump=P['bump'], stakes=P['stakes'], close_bottom=True)
    L.new_object(col, "Body", bm, [m_weave])
    bm = bmesh.new()
    Y.woven_shell(bm, lambda z: rfun(z) - P['wall'], P['inner_floor'], h, rows - 2, seg=P['seg'], sub=1, bump=0.0,
                  stakes=P['stakes'], close_bottom=True, inward=True)
    L.new_object(col, "Inner", bm, [m_inner])

    # --- кромка: витой жгут по верху стенки ---
    bm = bmesh.new()
    Rr = P['r_top'] - P['wall'] / 2
    ring = [(math.cos(2 * math.pi * i / 48) * Rr, math.sin(2 * math.pi * i / 48) * Rr, h + 0.004) for i in range(48)]
    Y.twisted_tube(bm, ring, P['rim_r'], P['rim_pitch'], strands=2, depth=0.3, sides=8, closed=True)
    # ручка: арка в плоскости, повёрнутой на handle_yaw, ноги уходят под кромку
    ht, sq = P['handle_top'] - P['handle_r'] * 2, P['handle_sq']
    rot = Matrix.Rotation(P['handle_yaw'], 4, 'Z')
    pts = []
    for i in range(25):
        th = math.pi * i / 24
        c, s = math.cos(th), math.sin(th)
        x = math.copysign(abs(c) ** sq, c) * Rr       # ноги ручки уходят в жгут кромки (не протыкают стенку)
        z = h + (ht - h) * (abs(s) ** sq)
        pts.append(rot @ Vector((x, 0.0, z)))
    Y.twisted_tube(bm, pts, P['handle_r'], P['handle_pitch'], strands=2, depth=0.3, sides=8)
    # обмотка у основания ручки
    for e in (pts[2], pts[-3]):
        for k in range(3):
            L.add_torus(bm, P['handle_r'] * 1.15, 0.006, (e.x, e.y, e.z + 0.012 + k * 0.014), seg=10, ring=4)
    rope_ob = L.new_object(col, "Rim", bm, [m_rope])

    # --- подстилка из трав внутри (закрывает дно) ---
    bm = bmesh.new()
    rb = 2 * (rfun(P['bed_z'] - 0.04) - P['wall'] - 0.035)     # с контуром (2 см) не выходит за стенку
    vs = L.add_blob(bm, (rb, rb, 0.08), (0, 0, P['bed_z'] - 0.035), subdiv=2)
    Y_noise(vs, 0.012, 9.0, 3)
    L.new_object(col, "Bed", bm, [m_bed])

    # --- травы ---
    bm = bmesh.new()
    # левый пучок: крупные лопастные листья веером вверх-влево, лицом к зрителю (мелкие листья контур съест)
    tie_l = Vector(P['tie_l'])
    n_l = P['left_n']
    rgt, fwd = Vector((math.cos(P['fan_yaw']), math.sin(P['fan_yaw']), 0)), Vector((-math.sin(P['fan_yaw']), math.cos(P['fan_yaw']), 0))
    for k in range(n_l):
        t = k / (n_l - 1)
        a = math.radians(P['left_fan'][0] + (P['left_fan'][1] - P['left_fan'][0]) * t + rnd.uniform(-5, 5))
        d = (rgt * math.cos(a) + Vector((0, 0, math.sin(a))) + fwd * rnd.uniform(-0.1, 0.25)).normalized()
        up = -fwd + Vector((rnd.uniform(-0.15, 0.15), 0, 0.2))
        ln = P['left_leaf'][0] * rnd.uniform(0.85, 1.1)
        base = tie_l + d * rnd.uniform(0.03, 0.06) + fwd * (0.025 * ((k % 3) - 1))
        S.tube(bm, [tie_l - d * 0.06, base], 0.006, sides=4, mi=3)
        Y.leaf(bm, base, d, up, ln, P['left_leaf'][1], lobes=4, curl=0.1, mi=k % 3, sharp=0.38, thick=0.006)
    # правый пучок: перистые вайи (одна пластина с частыми зубцами) вверх-вправо-назад
    tie_r = Vector(P['tie_r'])
    n_r = P['right_n']
    for k in range(n_r):
        t = k / (n_r - 1)
        a = math.radians(P['right_fan'][0] + (P['right_fan'][1] - P['right_fan'][0]) * t + rnd.uniform(-5, 5))
        d = (rgt * math.cos(a) + Vector((0, 0, math.sin(a))) + fwd * rnd.uniform(0.1, 0.4)).normalized()
        up = -fwd + Vector((rnd.uniform(-0.15, 0.15), 0, 0.2))
        ln = P['right_leaf'][0] * rnd.uniform(0.85, 1.1)
        base = tie_r + d * rnd.uniform(0.03, 0.06) + fwd * (0.025 * ((k % 3) - 1))
        S.tube(bm, [tie_r - d * 0.06, base], 0.005, sides=4, mi=3)
        Y.leaf(bm, base, d, up, ln, P['right_leaf'][1], lobes=5, curl=0.15, mi=(k + 1) % 3, sharp=P['right_sharp'], thick=0.008)
    # стебли с цветами посередине
    fl = []
    for k, (dx, dy, top) in enumerate(P['flowers']):
        base = Vector((dx * 0.4, dy * 0.4, P['bed_z'] - 0.03))
        tip = Vector((dx, dy, top))
        Y.sprig(bm, base, [base.lerp(tip, 0.5) + Vector((0.01, 0, 0)), tip], n_leaves=0, leaf_len=0.05, leaf_w=0.022,
                r_stem=0.0045, mi_stem=3, mi_leaf=2, lobes=1, seed=40 + k, tip=False, spread=1.2, sharp=0.0,
                up=(0, -1, 0.3))
        fl.append((tip, (tip - base).normalized()))
    for k, (tip, d) in enumerate(fl):
        n = (d * 0.4 + Vector((-0.3, -1.0, 0.3))).normalized()
        Y.flower(bm, tip + d * 0.004, n, P['flower_r'], petals=5, mi=4, mi_eye=5)
    # бечёвка на пучках
    for tie, ax in ((tie_l, Vector((-0.75, 0.0, 0.65))), (tie_r, Vector((0.5, 0.2, 0.85)))):
        for k in range(2):
            L.add_torus(bm, 0.022, 0.0055, tie + ax.normalized() * (k * 0.014 - 0.005), seg=10, ring=4, mi=6,
                        matrix=NW.align_z(ax).to_3x3().to_4x4())
    herbs = L.new_object(col, "Herbs", bm, m_leaf + [m_stem, m_flower, m_eye, m_twine])

    # --- грибы спереди справа ---
    bm = bmesh.new()
    for base, up, hh, rc in P['mush']:
        vs = NW.mushroom(bm, Vector(base), Vector(up), hh, rc, mi=1, seg=12)
        upn = Vector(up).normalized()
        for f in {f for v in vs for f in v.link_faces}:
            hgt = sum(((v.co - Vector(base)).dot(upn) for v in f.verts)) / len(f.verts)
            f.material_index = 0 if hgt > hh * 0.6 else 1
    mush = L.new_object(col, "Mushrooms", bm, [m_cap, m_mstem])
    for o in (herbs, mush, rope_ob):
        NW.smooth(o)
    for f in mush.data.polygons:
        f.use_smooth = True
    return sc


def Y_noise(vs, amp, freq, seed):
    from mathutils import noise
    off = Vector((seed * 1.7, seed * 4.1, seed * 2.9))
    for v in vs:
        v.co += noise.noise_vector(v.co * freq + off) * amp


sc = build()
Y.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Body",)   # наружная стенка — толстый контур; кромка, ручка, травы, грибы — тонкий
result = L.finish(sc, "BasketHerbs", P, FRAME, CONCEPT_DIR, target=(0, 0, 0.27), dist=2.0, views=(-28, 28), height=0.36,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature", "sockets": {}})
print("RESULT", result)
