"""Котёл зельевара — станция в пристройке дома ведьмы (концепт: ArtSource/Generated/Props/cauldron_station/concept.jpg).
В Unity — «Cauldron» (заменяет прежний котёл двора на месте).

Круглый низкий очаг: два ряда скруглённых камней-«булок» по кольцу (верхний ряд вразбежку), внутри — угли (светятся)
и два колотых полена. На трёх коротких ножках — пузатый чугунный котёл: толстый завёрнутый край, пояс рун (руны —
в текстуре), два тяжёлых кольца-ручки на приливах, ржавчина пятнами. Варево — чуть ниже края, мшисто-зелёное, с
пузырями (светится). Из котла торчит деревянное весло. Сзади справа из очага поднимается кривой кованый столб с
кронштейном: на нём два пучка сухих трав и половник.

Контур: толстый — спрятанное ядро очага (Core, утоплено в камни) и корпус котла (Body); камни, ножки, кольца, весло,
столб, травы, половник, поленья — тонкий; варево и угли — часть Glow (без контура). Все размеры — в P.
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
import nat_parts_wood as NW  # noqa: E402
import yard_parts_utensils as U  # noqa: E402
import yard_parts_woven as Y  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

importlib.reload(L)
importlib.reload(S)
importlib.reload(Y)
importlib.reload(U)

P = dict(
    # --- очаг: кольцо камней (два ряда), ядро ---
    n_stones=10,                                    # камней в ряду
    row_rc=(0.585, 0.578), row_z=(0.0, 0.095),      # радиус середины ряда, низ ряда (ряды заходят друг на друга)
    row_a0=(-72.0, -90.0),                          # угол первого камня ряда (град); спереди (−90°) — шов нижнего ряда
    gap_top=(-90.0,),                               # углы камней верхнего ряда, которых нет: проём к огню
    stone=((0.395, 0.25, 0.145), (0.385, 0.235, 0.14)),   # длина по дуге, глубина, высота (нижний, верхний ряд)
    stone_e=(0.85, 0.8), stone_nu=12, stone_nv=5,   # «квадратность» в плане/по высоте (1 — эллипсоид), сетка
    stone_jit=(0.05, 0.05, 0.07), stone_noise=0.006, stone_tilt=0.04, stone_bulge=0.018,
    core=(0.515, 0.652, 0.19, 0.03), core_seg=30,   # ядро: внутр. радиус, наружн. радиус, верх, скругление
    core_notch=(0.095, 14.0, 26.0),                 # ядро в проёме: верх, полная глубина до ±град, сходит на нет к ±град
    # --- угли и поленья ---
    n_embers=10, ember_area=0.32, ember_size=((0.18, 0.27), (0.14, 0.2), (0.08, 0.13)), ash=((0.0, 0.05), (0.3, 0.04), (0.52, 0.0)),
    logs=((-108.0, 0.24, 0.48, 0.074), (-70.0, 0.23, 0.46, 0.07)),   # направление (град), центр от оси, длина, радиус
    # --- котёл ---
    prof=((0.0, 0.270), (0.14, 0.275), (0.26, 0.300), (0.35, 0.345), (0.41, 0.410), (0.443, 0.490), (0.455, 0.570),
          (0.452, 0.650), (0.432, 0.730), (0.402, 0.800), (0.372, 0.860), (0.356, 0.902), (0.360, 0.925),
          (0.385, 0.938), (0.405, 0.956), (0.411, 0.976), (0.399, 0.994), (0.376, 1.003), (0.353, 0.997),
          (0.342, 0.981)),
    inner=((0.342, 0.981), (0.336, 0.955), (0.331, 0.920), (0.322, 0.895)),
    band=(0.475, 0.630), band_out=0.016, runes_around=16, rune_tile=8, rune_line=(0.045, 0.03, 0.62),   # руны: толщина, сдвиг кромки, ширина знака
    seg=26,
    brew_z=0.930, brew_r=0.336,
    bubbles=((0.10, -0.06, 0.048), (-0.03, -0.17, 0.036), (0.19, 0.08, 0.032), (-0.17, -0.02, 0.026)),
    ear_z=0.715, ear_R=0.085, ear_r=0.024, ear_gap=0.012,
    legs=(90.0, -30.0, -150.0), leg_r=(0.20, 0.235, 0.27), leg_z=(0.33, 0.17, 0.0), leg_th=(0.058, 0.014),
    # --- весло ---
    paddle=((-0.11, 0.09, 0.83), (-0.24, 0.05, 1.13), (-0.42, -0.01, 1.50)), paddle_r=(0.033, 0.05), paddle_flat=0.42, paddle_hole=(0.075, 0.013),
    # --- столб с кронштейном ---
    post_a=36.0, post_rc=0.595, post_top=1.73, post_r=(0.036, 0.024), post_wob=0.025,
    arm_z=1.585, arm_x=(0.0, 0.73), arm_r=0.021, brace=((1.30,), (0.25,)), brace_r=0.015,
    herbs=((0.205, 0.14, 'green'), (0.36, 0.12, 'dry')),   # x на кронштейне, длина подвеса, вид
    herb_leaf=(0.27, 0.05), herb_n=10, herb_lobes=2, herb_fan=50.0,
    ladle_x=0.655, ladle_len=0.48, ladle_bowl=0.058,
    iron_hl=0.45, rust=(4.5, 0.38, 0.6, 0.85), rust_low=(0.32, 0.64), rust_rim=(0.95, 0.975),   # блик; ржавчина: шум, порог, сила; низ; край
    glow_preview=0.15, seed=11,
    ink=0.05, ink_fine=0.012,
    views=(-15, 30), cam_dist=4.1, cam_h=0.5, target=(0.08, 0.0, 0.86),
)
IRON = (0.24, 0.22, 0.22)
IRON_HL = (0.50, 0.38, 0.28)
IRON_IN = (0.14, 0.13, 0.14)
RUST = (0.52, 0.31, 0.18)
RUST_SOFT = (0.40, 0.29, 0.22)
ASH = (0.30, 0.25, 0.22)
STONE = [(0.73, 0.62, 0.48), (0.67, 0.57, 0.44), (0.77, 0.66, 0.52)]
STONE_TEAL = (0.42, 0.58, 0.56)
STONE_WARM = (0.80, 0.55, 0.32)
MORTAR = (0.34, 0.27, 0.21)
EMBER = (1.0, 0.60, 0.18)
EMBER_HOT = (1.0, 0.86, 0.46)
EMBER_DARK = (0.62, 0.20, 0.07)
BREW = (0.57, 0.67, 0.30)
BUBBLE = (0.70, 0.79, 0.42)
BARK = (0.42, 0.31, 0.22)
SPLIT = (0.80, 0.64, 0.42)
END = (0.78, 0.62, 0.40)
PADDLE = (0.66, 0.48, 0.27)
HOLE = (0.12, 0.08, 0.06)
POST = (0.25, 0.22, 0.21)
LADLE = (0.52, 0.52, 0.55)
HERB_G = [(0.45, 0.58, 0.30), (0.38, 0.50, 0.26), (0.52, 0.62, 0.34)]
HERB_D = [(0.74, 0.60, 0.30), (0.66, 0.52, 0.26), (0.80, 0.66, 0.36)]
FLOWER = (0.93, 0.58, 0.20)
STEM = (0.48, 0.45, 0.25)
TWINE = (0.62, 0.48, 0.30)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/cauldron_station"
VERSION = "v8"


def outward(bm, vs, center_z=None):
    """Нормали незамкнутого тела вращения — наружу (от оси): по грани с наибольшим радиусом."""
    fs = list({f for v in vs for f in v.link_faces})
    f0 = max(fs, key=lambda f: Vector((f.calc_center_median().x, f.calc_center_median().y)).length)
    c = f0.calc_center_median()
    if f0.normal.dot(Vector((c.x, c.y, 0)).normalized()) < 0:
        for f in fs:
            f.normal_flip()
    return fs


def lathe_band(bm, prof, seg, band, out, mi_band):
    """Пояс рун: кольца в полосе band выдвинуты на out, развёртка «по поясу» (u — доля оборота × тайлы, v — 0..1)."""
    def r_at(z):
        for (ra, za), (rb, zb) in zip(prof, prof[1:]):
            if za <= z <= zb and zb > za:
                return ra + (rb - ra) * (z - za) / (zb - za)
        return prof[-1][0]
    e = 0.006
    zs = [band[0], band[0] + e] + [z for r, z in prof if band[0] + e < z < band[1] - e] + [band[1] - e, band[1]]
    full = [(r_at(band[0]) - 0.004, band[0])] + [(r_at(z) + out, z) for z in zs[1:-1]] + [(r_at(band[1]) - 0.004, band[1])]
    vs = S.lathe(bm, full, seg=seg)
    uvl = S.uv_layer(bm)
    b0, b1 = band[0] + e, band[1] - e
    for f in {f for v in vs for f in v.link_faces}:
        f.smooth = True
        zz = [v.co.z for v in f.verts]
        if min(zz) >= b0 - 1e-4 and max(zz) <= b1 + 1e-4:
            f.material_index = mi_band
        angs = [math.atan2(v.co.y, v.co.x) / (2 * math.pi) % 1.0 for v in f.verts]
        if max(angs) - min(angs) > 0.5:
            angs = [a + 1.0 if a < 0.5 else a for a in angs]
        for lp, a in zip(f.loops, angs):
            lp[uvl].uv = (a * P['runes_around'] / P['rune_tile'], min(1.0, max(0.0, (lp.vert.co.z - b0) / (b1 - b0))))
    outward(bm, vs)
    return vs


def glow_mat(name, color):
    """Свечение: в атлас идёт только цвет (в Unity излучение даёт часть Glow); здесь — слабое свечение для предпросмотра."""
    m = L.material(name, color, rough=0.5, emission=color)
    bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Emission Strength'].default_value = P['glow_preview']
    return m


def iron_material(name):
    """Чугун: тёмный, тёплый блик на гранях, смотрящих вверх (плечо, край); ржавчина — мягкие разводы шумом
    только по нижней половине и по краю. Всё узлами — запекается в атлас (Z в Unity не меняется)."""
    m = L.material(name, IRON, rough=0.5)
    nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')

    def mrange(src, a, b, lo=0.0, hi=1.0):
        n = nt.nodes.new('ShaderNodeMapRange')
        n.inputs['From Min'].default_value, n.inputs['From Max'].default_value = a, b
        n.inputs['To Min'].default_value, n.inputs['To Max'].default_value = lo, hi
        nt.links.new(src, n.inputs['Value'])
        return n.outputs['Result']

    def math_(op, a, b):
        n = nt.nodes.new('ShaderNodeMath')
        n.operation = op
        nt.links.new(a, n.inputs[0])
        nt.links.new(b, n.inputs[1])
        return n.outputs[0]

    tc = nt.nodes.new('ShaderNodeTexCoord')
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sp = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sp.inputs[0])
    sn = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Normal'], sn.inputs[0])
    hl = mrange(sn.outputs['Z'], 0.3, 0.9, 0.0, P['iron_hl'])
    mix1 = nt.nodes.new('ShaderNodeMixRGB')
    nt.links.new(hl, mix1.inputs['Fac'])
    mix1.inputs['Color1'].default_value = (*L.srgb(IRON), 1)
    mix1.inputs['Color2'].default_value = (*L.srgb(IRON_HL), 1)
    sc_, a, b, amt = P['rust']
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = sc_
    nz.inputs['Detail'].default_value = 3.0
    nz.inputs['Roughness'].default_value = 0.55
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    spots = mrange(nz.outputs['Fac'], a, b, 0.0, amt)
    low = mrange(sp.outputs['Z'], P['rust_low'][0], P['rust_low'][1], 1.0, 0.0)
    rim = mrange(sp.outputs['Z'], P['rust_rim'][0], P['rust_rim'][1], 0.0, 1.0)
    fac = math_('MULTIPLY', spots, math_('MAXIMUM', low, rim))
    mix2 = nt.nodes.new('ShaderNodeMixRGB')
    nt.links.new(fac, mix2.inputs['Fac'])
    nt.links.new(mix1.outputs['Color'], mix2.inputs['Color1'])
    mix2.inputs['Color2'].default_value = (*L.srgb(RUST), 1)
    nt.links.new(mix2.outputs['Color'], bs.inputs['Base Color'])
    return m


# руны: к знакам yard_parts_woven — старшие руны (ᚠ ᚢ ᛊ ᛏ ᚹ ᛗ ᚱ), координаты знака в квадрате 0..1, y — вверх
EXTRA_RUNES = (
    [((0.3, 0.1), (0.3, 0.9)), ((0.3, 0.9), (0.75, 0.7)), ((0.3, 0.6), (0.75, 0.4))],
    [((0.25, 0.1), (0.25, 0.9)), ((0.25, 0.9), (0.75, 0.7)), ((0.75, 0.7), (0.75, 0.1))],
    [((0.68, 0.9), (0.32, 0.62)), ((0.32, 0.62), (0.68, 0.4)), ((0.68, 0.4), (0.32, 0.1))],
    [((0.5, 0.1), (0.5, 0.9)), ((0.5, 0.9), (0.22, 0.62)), ((0.5, 0.9), (0.78, 0.62))],
    [((0.3, 0.1), (0.3, 0.9)), ((0.3, 0.9), (0.7, 0.7)), ((0.7, 0.7), (0.3, 0.5))],
    [((0.2, 0.1), (0.2, 0.9)), ((0.8, 0.1), (0.8, 0.9)), ((0.2, 0.9), (0.8, 0.5)), ((0.8, 0.9), (0.2, 0.5))],
    [((0.3, 0.1), (0.3, 0.9)), ((0.3, 0.9), (0.7, 0.72)), ((0.7, 0.72), (0.3, 0.55)), ((0.3, 0.55), (0.72, 0.1))],
)



def rune_band_tex(name, size, n, base, groove, lip, line_w, lip_off, glyph_w, seed):
    """Пояс рун (свой вариант Y.rune_tex: знаки в равном масштабе по обеим осям, без повторов подряд):
    n знаков на тайл, выбитая тёмная бороздка, светлая кромка над ней. Единицы line_w / lip_off — доли высоты пояса."""
    import numpy as np
    W_, H_ = size
    ys, xs = np.mgrid[0:H_, 0:W_].astype(np.float32)
    u, v = (xs + 0.5) / W_, 1 - (ys + 0.5) / H_
    X = u * (W_ / H_)
    cell = W_ / H_ / n
    glyphs = list(EXTRA_RUNES) + [Y.RUNES[i] for i in (0, 3, 4, 5)]
    rnd = random.Random(seed)
    order = []
    while len(order) < n:
        bag = list(range(len(glyphs)))
        rnd.shuffle(bag)
        order += [g for g in bag if not order or g != order[-1]]
    d = np.full(u.shape, 9.0, np.float32)
    dl = np.full(u.shape, 9.0, np.float32)
    for i in range(n):
        for (ax, ay), (bx, by) in glyphs[order[i]]:
            a0, a1 = (i + 0.5 + (ax - 0.5) * glyph_w) * cell, 0.12 + ay * 0.76
            b0, b1 = (i + 0.5 + (bx - 0.5) * glyph_w) * cell, 0.12 + by * 0.76
            for dd, off in ((d, 0.0), (dl, lip_off)):
                uu, vv = X - a0, v - a1 - off
                ex, ey = b0 - a0, b1 - a1
                t = np.clip((uu * ex + vv * ey) / (ex * ex + ey * ey or 1e-9), 0, 1)
                np.minimum(dd, np.hypot(uu - t * ex, vv - t * ey), out=dd)
    noise = Y._streaks(u, v, 7, seed, 'u') * 0.04
    out = np.broadcast_to(np.asarray(base, np.float32), u.shape + (3,)) * (1 + noise)[..., None]
    out = np.where(((dl < line_w) & (d >= line_w))[..., None], np.asarray(lip, np.float32), out)
    out = np.where((d < line_w)[..., None], Y._lerp(groove, base, np.clip(d / line_w, 0, 1) ** 3), out)
    edge = np.minimum(v, 1 - v)
    out = out * (0.6 + 0.4 * np.clip(edge / 0.07, 0, 1))[..., None]
    return Y._save(name, out)


def ring_stone(bm, rc, ang, zc, size, rnd, mi):
    """Камень-«булка»: суперэллипсоид, изогнутый по дуге кольца (x — по дуге, y — по радиусу)."""
    jl, jd, jh = P['stone_jit']
    sz = (size[0] * rnd.uniform(1 - jl, 1 + jl * 0.4), size[1] * rnd.uniform(1 - jd, 1 + jd * 0.5),
          size[2] * rnd.uniform(1 - jh, 1 + jh * 0.5))
    vs = S.pillow(bm, sz, (0, 0, 0), e_side=P['stone_e'][0], e_top=P['stone_e'][1], nu=P['stone_nu'], nv=P['stone_nv'], mi=mi)
    A.noisy(vs, P['stone_noise'], freq=7.0, seed=rnd.randrange(1000))
    tilt = rnd.uniform(-P['stone_tilt'], P['stone_tilt'])
    dr = rnd.uniform(-0.012, 0.012)
    for v in vs:
        x, y, z = v.co
        z += x * tilt
        a = ang + x / rc
        r = rc + dr + y + P['stone_bulge'] * max(0.0, y / (sz[1] / 2)) * (1 - min(1.0, abs(2 * x / sz[0])) ** 2)
        v.co = Vector((math.cos(a) * r, math.sin(a) * r, max(0.0, zc + z)))
    return vs


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("Cauldron")
    col = sc.collection
    # --- материалы ---
    m_stones = []
    for i, c in enumerate(STONE):
        m = L.material(f"CS_Stone{i}", c, tex="T_wall_stone.jpg", tex_mix=0.35)
        Y.patches(m, [(STONE_TEAL, 3.5, 0.10, 3 + i), (STONE_WARM, 4.5, 0.08, 7 + i)])
        m_stones.append(m)
    m_core = L.material("CS_Mortar", MORTAR)
    m_iron = iron_material("CS_Iron")
    rtex = rune_band_tex("T_house_cauldron_runes", (2048, 256), P['rune_tile'], base=(0.30, 0.27, 0.26),
                         groove=(0.07, 0.06, 0.06), lip=(0.70, 0.60, 0.48), line_w=P['rune_line'][0],
                         lip_off=P['rune_line'][1], glyph_w=P['rune_line'][2], seed=9)
    m_rune = Y.tex_material("CS_Runes", rtex, rough=0.7)
    m_in = L.material("CS_Inside", IRON_IN, rough=0.8)
    m_ring = m_iron
    m_brew = glow_mat("CS_Brew", BREW)
    m_bub = glow_mat("CS_Bubble", BUBBLE)
    m_ember = glow_mat("CS_Ember", EMBER)
    Y.patches(m_ember, [(EMBER_DARK, 6.0, 0.14, 2), (EMBER_HOT, 6.0, 0.24, 4)])
    m_ash = L.material("CS_Ash", ASH)
    Y.patches(m_ash, [(EMBER_DARK, 7.0, 0.2, 9)])
    m_bark = L.material("CS_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.7)
    m_split = L.material("CS_Split", SPLIT, tex="T_wood_beam.jpg", tex_mix=0.45)
    m_end = L.material("CS_End", END, tex="T_end_grain.jpg", tex_mix=0.7)
    m_paddle = L.material("CS_Paddle", PADDLE, tex="T_wood_beam.jpg", tex_mix=0.5)
    m_hole = L.material("CS_Hole", HOLE)
    m_post = L.material("CS_Post", POST, rough=0.7)
    Y.patches(m_post, [(RUST, 6.0, 0.12, 8)])
    m_ladle = L.material("CS_Ladle", LADLE, rough=0.45)
    m_herb_g = [L.material(f"CS_HerbG{i}", c) for i, c in enumerate(HERB_G)]
    m_herb_d = [L.material(f"CS_HerbD{i}", c) for i, c in enumerate(HERB_D)]
    m_flower = L.material("CS_Flower", FLOWER)
    m_stem = L.material("CS_Stem", STEM)
    m_twine = L.material("CS_Twine", TWINE)

    # --- очаг: камни двумя рядами (верхний — вразбежку), спереди в верхнем ряду — проём к огню ---
    bm = bmesh.new()
    n = P['n_stones']
    for row in range(2):
        rc, z0 = P['row_rc'][row], P['row_z'][row]
        size = P['stone'][row]
        for k in range(n):
            deg = P['row_a0'][row] + 360.0 * k / n
            if row == 1 and any(abs((deg - g + 180) % 360 - 180) < 1 for g in P['gap_top']):
                continue
            ang = math.radians(deg) + rnd.uniform(-0.025, 0.025)
            zc = z0 + size[2] / 2 - (0.012 if row == 0 else 0.0)
            ring_stone(bm, rc, ang, zc, size, rnd, rnd.randrange(3))
    # Камень гнётся в кадре «дуга × радиус × вверх» — это левая тройка осей, грани выходят вывернутыми внутрь:
    # в Unity контур (оболочка по обратным граням) заливал камни чёрным. Нормали — наружу (2026-11-30)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    stones = L.new_object(col, "Stones", bm, m_stones)
    NW.smooth(stones)
    # ядро — кольцо, утопленное в камни (толстый контур; в щелях — как раствор)
    ri, ro, zt, cr = P['core']
    bm = bmesh.new()
    vs = S.lathe(bm, [(ro, 0.0), (ro, zt - cr), (ro - cr, zt), (ri + cr, zt), (ri, zt - cr), (ri, 0.0)], seg=P['core_seg'])
    outward(bm, vs)
    nz, d0, d1 = P['core_notch']     # в проёме ядро ниже нижнего ряда — иначе его край виден в проёме
    for v in vs:
        dd = abs((math.degrees(math.atan2(v.co.y, v.co.x)) - P['gap_top'][0] + 180) % 360 - 180)
        w = 1.0 if dd <= d0 else max(0.0, 1 - (dd - d0) / (d1 - d0))
        v.co.z *= 1 - w * (1 - nz / zt)
    L.new_object(col, "Core", bm, [m_core])

    # --- угли (Glow) ---
    bm = bmesh.new()
    (sx0, sx1), (sy0, sy1), (sz0, sz1) = P['ember_size']
    for k in range(P['n_embers']):
        a = 2 * math.pi * k / P['n_embers'] + rnd.uniform(-0.3, 0.3)
        r = P['ember_area'] * (0.25 + 0.65 * rnd.random()) if k else 0.0
        size = (rnd.uniform(sx0, sx1), rnd.uniform(sy0, sy1), rnd.uniform(sz0, sz1))
        A.add_rock(bm, size, (math.cos(a) * r, math.sin(a) * r, size[2] * 0.22), seed=k + 3, subdiv=1, amp=0.3,
                   matrix=Matrix.Rotation(rnd.uniform(0, math.pi), 4, 'Z'))
    for v in bm.verts:
        v.co.z = max(0.0, v.co.z)
    embers = L.new_object(col, "Embers", bm, [m_ember])
    NW.smooth(embers)
    # --- колотые поленья на углях, торцами наружу ---
    bm = bmesh.new()
    for k, (deg, dist, ln, r) in enumerate(P['logs']):
        a = math.radians(deg)
        mat = (Matrix.Translation((math.cos(a) * dist, math.sin(a) * dist, 0.025)) @ Matrix.Rotation(a - math.pi / 2, 4, 'Z')
               @ Matrix.Rotation(-0.08, 4, 'X'))
        U.log_piece(bm, 'H', r, (0.0, 0.0), -ln / 2, ln / 2, mid=90.0, mi=(0, 1, 2), n=12, seed=21 + k, matrix=mat)
    # подстилка из золы под углями (не светится): пологий купол во всю чашу очага
    S.lathe(bm, list(P['ash']), seg=16, mi=3)
    L.new_object(col, "Logs", bm, [m_bark, m_split, m_end, m_ash])

    # --- котёл: корпус (толстый контур) ---
    bm = bmesh.new()
    vs = S.lathe(bm, list(P['prof']), seg=P['seg'])
    outward(bm, vs)
    for f in {f for v in vs for f in v.link_faces}:
        f.smooth = True
    L.new_object(col, "Body", bm, [m_iron])
    # пояс рун — отдельное кольцо поверх корпуса (тонкий контур)
    bm = bmesh.new()
    lathe_band(bm, P['prof'], P['seg'], P['band'], P['band_out'], 1)
    L.new_object(col, "Band", bm, [m_iron, m_rune])
    # внутренняя стенка над варевом: нормали к оси
    bm = bmesh.new()
    vs = S.lathe(bm, list(reversed(P['inner'])), seg=24)
    fs = outward(bm, vs)
    for f in fs:
        f.normal_flip()
        f.smooth = True
    L.new_object(col, "Inside", bm, [m_in])
    # кольца-ручки на приливах (плоскость кольца — радиальная, XZ)
    bm = bmesh.new()
    ez, eR, er = P['ear_z'], P['ear_R'], P['ear_r']

    def r_body(z):
        pr = P['prof']
        for (ra, za), (rb, zb) in zip(pr, pr[1:]):
            if za <= z <= zb:
                return ra + (rb - ra) * (z - za) / (zb - za)
        return pr[-1][0]
    for s in (-1, 1):
        rb = r_body(ez + eR)
        L.add_blob(bm, (0.075, 0.07, 0.06), (s * (rb + 0.012), 0, ez + eR), subdiv=1)
        cx = r_body(ez) + eR - P['ear_gap']
        L.add_torus(bm, eR, er, (s * cx, 0, ez), seg=11, ring=5, matrix=L.rot_matrix(rx=math.pi / 2))
    # ножки: из днища вниз-наружу, сужаются к острию
    for a in P['legs']:
        d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        t0, t1 = P['leg_th']
        S.tube(bm, S.spline([d * r + Vector((0, 0, z)) for r, z in zip(P['leg_r'], P['leg_z'])], 0.05),
                lambda u: t0 + (t1 - t0) * u ** 1.4, sides=6)
    for v in bm.verts:
        v.co.z = max(0.0, v.co.z)
    rings = L.new_object(col, "Rings", bm, [m_ring])
    NW.smooth(rings)

    # --- варево и пузыри (Glow) ---
    bm = bmesh.new()
    bz, br = P['brew_z'], P['brew_r']
    S.lathe(bm, [(0.0, bz + 0.006), (br * 0.5, bz + 0.004), (br, bz)], seg=P['seg'])
    for x, y, r in P['bubbles']:
        S.lathe(bm, [(r, bz - 0.004), (r * 0.8, bz + r * 0.6), (r * 0.4, bz + r * 0.92), (0.0, bz + r)], seg=8, center=(x, y, 0), mi=1)
    brew = L.new_object(col, "Brew", bm, [m_brew, m_bub])
    NW.smooth(brew)

    # --- весло ---
    bm = bmesh.new()
    pts = S.spline([Vector(p) for p in P['paddle']], 0.06)
    pr0, pr1 = P['paddle_r']
    S.tube(bm, pts, lambda u: pr0 + (pr1 - pr0) * max(0.0, (u - 0.75) / 0.25) - 0.008 * max(0.0, (u - 0.95) / 0.05),
           sides=6, flat=P['paddle_flat'])
    # дырка в рукояти: тёмный штырёк поперёк лопасти (ось — тонкое направление трубки, как в S.tube)
    t = (pts[-1] - pts[-2]).normalized()
    a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
    nrm = Vector((0, 0, 0))
    for i in range(len(pts)):
        ti = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        nrm = (a if i == 0 else nrm) - ti * (a if i == 0 else nrm).dot(ti)
        nrm.normalize()
    off, hr = P['paddle_hole']
    th = pr1 * P['paddle_flat'] + 0.003
    L.add_cyl(bm, hr, hr, 2 * th, (0, 0, 0), seg=8, mi=1,
              matrix=Matrix.Translation(pts[-1] - t * off) @ NW.align_z(nrm))
    paddle = L.new_object(col, "Paddle", bm, [m_paddle, m_hole])
    NW.smooth(paddle)

    # --- столб с кронштейном ---
    bm = bmesh.new()
    pa = math.radians(P['post_a'])
    px, py = math.cos(pa) * P['post_rc'], math.sin(pa) * P['post_rc']
    w = P['post_wob']
    az = P['arm_z']
    ctrl = [(px, py, 0.0), (px + w * 0.4, py, 0.35), (px - w * 0.6, py + w * 0.3, 0.75), (px + w * 0.5, py - w * 0.2, 1.1),
            (px - w * 0.3, py, 1.4), (px, py, az), (px + 0.005, py, P['post_top'])]
    S.tube(bm, S.spline(ctrl, 0.12), lambda u: P['post_r'][0] + (P['post_r'][1] - P['post_r'][0]) * u
           - 0.012 * max(0.0, (u - 0.96) / 0.04), sides=5)
    x0, x1 = P['arm_x']
    arm = [(x0 + 0.06, py, az - 0.075), (x0 - 0.01, py, az - 0.06), (x0 - 0.035, py, az - 0.02), (x0 + 0.01, py, az + 0.002),
           (x0 + 0.12, py, az), (px, py, az + 0.002), (x1 - 0.08, py, az), (x1, py, az + 0.02), (x1 + 0.01, py, az + 0.07),
           (x1 - 0.025, py, az + 0.085)]
    S.tube(bm, S.spline(arm, 0.05), lambda u: P['arm_r'] * (1 - 0.35 * max(abs(u - 0.5) * 2 - 0.7, 0) / 0.3), sides=6)
    (bz0,), (bx1,) = P['brace']
    S.tube(bm, S.spline([(px - 0.01, py, bz0), (px - 0.12, py, bz0 + 0.14), (bx1, py, az - 0.005)], 0.05),
           P['brace_r'], sides=5)
    post = L.new_object(col, "Post", bm, [m_post])
    NW.smooth(post)

    # --- половник на крюке кронштейна ---
    bm = bmesh.new()
    lx, ar = P['ladle_x'], P['arm_r']
    hook = [(lx, py + 0.03, az - 0.015), (lx, py + 0.016, az + ar + 0.012), (lx, py - 0.02, az + ar + 0.008),
            (lx, py - 0.032, az - 0.03), (lx, py - 0.034, az - 0.2), (lx + 0.004, py - 0.036, az - P['ladle_len'])]
    hp = S.spline(hook, 0.06)
    S.tube(bm, hp, lambda u: 0.009 + 0.004 * u, sides=4)
    bw = P['ladle_bowl']
    bc = Vector(hp[-1]) + Vector((0, -0.012, -bw * 0.95))
    S.lathe(bm, [(0.0, -bw * 0.75), (bw * 0.55, -bw * 0.66), (bw * 0.9, -bw * 0.32), (bw, 0.0), (bw * 0.86, 0.0),
                 (bw * 0.72, -bw * 0.3), (0.0, -bw * 0.5)], seg=10, center=bc, matrix=L.rot_matrix(rx=math.pi / 2 + 0.25))
    ladle = L.new_object(col, "Ladle", bm, [m_ladle])
    NW.smooth(ladle)

    # --- два пучка трав: подвес бечёвкой, стебли вверх, листья веером вниз ---
    bm = bmesh.new()
    lw = P['herb_leaf']
    for hx, hang, kind in P['herbs']:
        top = Vector((hx, py, az - ar))
        tie = top - Vector((0, 0, hang))
        L.add_torus(bm, ar + 0.005, 0.0045, (hx, py, az), seg=6, ring=3, mi=5, matrix=L.rot_matrix(ry=math.pi / 2))
        S.tube(bm, [top, tie], 0.004, sides=4, mi=5)
        L.add_torus(bm, 0.022, 0.006, tie, seg=8, ring=4, mi=5)
        for j in range(4):   # обрезанные стебли над узлом
            o = Vector((rnd.uniform(-0.012, 0.012), rnd.uniform(-0.01, 0.01), 0))
            S.tube(bm, [tie + o - Vector((0, 0, 0.02)), tie + o * 1.6 + Vector((0, 0, 0.05))], 0.005, sides=4, mi=3)
        nl = P['herb_n']
        tips = []
        for j in range(nl):
            t = j / (nl - 1)
            a = math.radians(-90 + (t - 0.5) * P['herb_fan'] + rnd.uniform(-5, 5))
            d = Vector((math.cos(a), rnd.uniform(-0.25, 0.25), math.sin(a))).normalized()
            up = Vector((rnd.uniform(-0.15, 0.15), -1.0, 0.0))
            ln = lw[0] * rnd.uniform(0.8, 1.08) * (1.0 - 0.18 * abs(t - 0.5) * 2)
            base = tie + d * 0.01 + Vector((0, 0.012 * ((j % 3) - 1), 0))
            mi = j % 3
            Y.leaf(bm, base, d, up, ln, lw[1] * (0.9 if kind == 'dry' else 1.0), lobes=P['herb_lobes'], curl=0.12, mi=mi,
                   sharp=0.42 if kind == 'green' else 0.3, thick=0.007)
            tips.append(base + d * ln * 0.8)
        if kind == 'dry':
            for j in range(1, nl, 3):
                Y.flower(bm, tips[j] + Vector((0, -0.012, 0)), (0.1, -1.0, -0.2), 0.026, petals=5, mi=4)
    herbs = L.new_object(col, "Herbs", bm, m_herb_g + [m_stem, m_flower, m_twine])
    # сухой пучок — свои цвета: грани листьев ближе к сухому пучку → сухие материалы
    me = herbs.data
    for m in m_herb_d:
        me.materials.append(m)
    xd = next(x for x, _, k in P['herbs'] if k == 'dry')
    xg = next(x for x, _, k in P['herbs'] if k == 'green')
    for p in me.polygons:
        if p.material_index < 3 and abs(p.center.x - xd) < abs(p.center.x - xg):
            p.material_index += 6
    NW.smooth(herbs)
    return sc


sc = build()
Y.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Core", "Body")   # ядро очага и корпус котла — толстый контур; остальное тонкое; варево и угли — Glow
GLOW = ("Brew", "Embers")
result = L.finish(sc, "Cauldron", P, FRAME, CONCEPT_DIR, target=P['target'], dist=P['cam_dist'], views=P['views'],
                  height=P['cam_h'], version=VERSION, export=EXPORT, glow_prefixes=GLOW,
                  meta={"collider": "box", "sockets": {"Flame": (0.0, 0.0, 0.07), "Steam": (0.0, 0.0, P['brew_z'])}})
print("RESULT", result)
