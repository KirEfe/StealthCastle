"""Напольный подсвечник (концепт: ArtSource/Generated/Props/candlestick/concept.jpg). В Unity — «Candlestick».

Кованое железо: четыре ножки-волюты (плоская полоса, завиток на полу и завиток у ступицы), ступица, точёный стержень
с пояском, широкая чаша с четырьмя шипами-держателями; толстая оплывшая свеча, воск перелился через край чаши
и стёк по стержню. Массивной части нет (стержень и чаши тонкие) — весь контур тонкий.
Flame — кончик фитиля (огонь подключит Unity).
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
import house_parts_small as H  # noqa: E402

importlib.reload(L)
importlib.reload(H)

P = dict(
    feet=4, foot_w=0.024, foot_t=0.015,              # полоса ножки: полуширина (поперёк), полутолщина
    foot_r=0.195, curl_R=0.046, curl_turns=0.9,      # вынос ножки (центр завитка на полу), завиток
    top_curl=dict(r=0.118, z=0.215, R=0.034),        # верхний завиток у ступицы (центр, радиус)
    step=0.03,                                      # шаг точек по ножке (меньше — глаже, больше треугольников)
    hub=dict(r=0.085, z0=0.17, z1=0.31),
    column=dict(z0=0.31, z1=0.96, r_bot=0.062, r_mid=0.048, r_top=0.054, collar_z=0.62, collar_r=0.068, collar_h=0.05),
    dish=dict(z=0.975, r=0.175, h=0.05, lip=0.014),
    spikes=dict(n=4, r=0.1, h=0.13, base=0.028),
    candle=dict(r=0.08, h=0.28, drips=7, seed=5),
    wick_h=0.02,
    spill=[(math.radians(-120), 0.12), (math.radians(-35), 0.075), (math.radians(140), 0.095)],   # переливы воска: угол, длина стёка
    ink_fine=0.012,
    cam_dist=3.2, cam_height=0.3, views=(-25, 30),
    version="v5",
)
COL = dict(iron=(0.30, 0.29, 0.30), iron_dark=(0.17, 0.16, 0.17), wax=(0.93, 0.86, 0.70), wick=(0.12, 0.10, 0.09))
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/candlestick"


def spiral(c, R, a0, turns, shrink, n, sign=1):
    """Завиток в плоскости (радиус, высота): центр c, начальный угол a0, sign = +1 — против часовой."""
    return [(c[0] + math.cos(a0 + sign * 2 * math.pi * turns * k / n) * R * (1 - shrink * k / n),
             c[1] + math.sin(a0 + sign * 2 * math.pi * turns * k / n) * R * (1 - shrink * k / n)) for k in range(n + 1)]


def to_world(pts, a):
    ca, sa = math.cos(a), math.sin(a)
    return [Vector((r * ca, r * sa, z)) for r, z in pts]


def foot_path(a):
    """Ножка-волюта: из-под ступицы аркой вниз к полу, по полу наружу и завиток вверх-внутрь."""
    F = P
    R = F['curl_R']
    rc = F['foot_r']
    t = F['foot_t']
    hb = P['hub']
    pts = [(hb['r'] * 0.5, hb['z0'] + 0.03), (hb['r'] * 1.15, hb['z0'] + 0.005), (rc - R * 1.1, hb['z0'] * 0.55),
           (rc - R * 0.55, t + 0.006)]
    pts += spiral((rc, R + t * 0.3), R, -math.pi / 2, F['curl_turns'], 0.5, 12)[1:]
    return to_world(pts, a)


def top_curl_path(a):
    """Верхний завиток у ступицы: от боковины наружу и вниз, закручен внутрь."""
    T = P['top_curl']
    hb = P['hub']
    pts = [(hb['r'] * 0.7, T['z'] + T['R'])]
    pts += spiral((T['r'], T['z']), T['R'], math.pi / 2, 0.85, 0.5, 10, sign=-1)
    return to_world(pts, a)


def build():
    rnd = random.Random(P['candle']['seed'])
    sc = L.work_scene("Candlestick")
    col = sc.collection
    m_iron = H.mottled_material("CS_Iron", COL['iron'], amp=0.2, scale=12, rough=0.6)
    m_dark = L.material("CS_IronDark", COL['iron_dark'])
    m_wax = H.mottled_material("CS_Wax", COL['wax'], amp=0.06, scale=10, rough=0.55)
    m_wick = L.material("CS_Wick", COL['wick'])

    # ---------------- железо ----------------
    bm = bmesh.new()
    for i in range(P['feet']):
        a = -math.pi / 2 + i * 2 * math.pi / P['feet']
        pts = S.spline(foot_path(a), P['step'])
        H.bar(bm, pts, (-math.sin(a), math.cos(a), 0), P['foot_w'], P['foot_t'], mi=0)
        H.bar(bm, S.spline(top_curl_path(a), P['step']), (-math.sin(a), math.cos(a), 0), P['foot_w'] * 0.85, P['foot_t'] * 0.9, mi=0)
    Hb, C, Dd = P['hub'], P['column'], P['dish']
    S.lathe(bm, [(0, Hb['z0']), (Hb['r'] * 0.8, Hb['z0']), (Hb['r'], Hb['z0'] + 0.02), (Hb['r'], Hb['z1'] - 0.035),
                 (Hb['r'] * 1.08, Hb['z1'] - 0.025), (Hb['r'] * 1.08, Hb['z1'] - 0.01), (Hb['r'] * 0.82, Hb['z1']), (0, Hb['z1'])], seg=8, mi=0)
    zc = C['collar_z']
    prof = [(C['r_bot'], C['z0'] - 0.005), (C['r_bot'] * 0.95, C['z0'] + 0.08), (C['r_mid'], zc - 0.1), (C['r_mid'] * 1.05, zc - C['collar_h'] / 2),
            (C['collar_r'], zc - C['collar_h'] / 2 + 0.006), (C['collar_r'], zc + C['collar_h'] / 2 - 0.006), (C['r_mid'] * 1.05, zc + C['collar_h'] / 2),
            (C['r_mid'] * 0.95, zc + 0.12), (C['r_top'] * 0.9, C['z1'] - 0.09), (C['r_top'] * 1.25, C['z1'] - 0.06),
            (C['r_top'] * 1.25, C['z1'] - 0.04), (C['r_top'] * 0.95, C['z1'] - 0.03), (C['r_top'] * 1.3, C['z1'] + 0.01)]
    S.lathe(bm, [(0, prof[0][1])] + prof + [(0, prof[-1][1])], seg=10, mi=0)
    # чаша: низ-воронка, широкий край с бортиком, плоское дно внутри
    z, r, h, lp = Dd['z'], Dd['r'], Dd['h'], Dd['lip']
    S.lathe(bm, [(0, z - 0.012), (C['r_top'] * 1.2, z - 0.012), (r * 0.55, z + h * 0.35), (r * 0.97, z + h * 0.7), (r, z + h),
                 (r - lp, z + h + 0.003), (r - lp * 1.4, z + h * 0.62), (0, z + h * 0.6)], seg=16, mi=0)
    # шипы-держатели
    Sp = P['spikes']
    zf = z + h * 0.6
    for k in range(Sp['n']):
        a = math.pi / 4 + k * 2 * math.pi / Sp['n']
        L.add_cyl(bm, Sp['base'], 0.002, Sp['h'], (0, 0, 0), seg=4, mi=0,
                  matrix=Matrix.Translation((math.cos(a) * Sp['r'], math.sin(a) * Sp['r'], zf + Sp['h'] / 2)) @ Matrix.Rotation(a + math.pi / 4, 4, 'Z')
                  @ Matrix.Diagonal((1.0, 0.45, 1.0, 1.0)) @ Matrix.Rotation(math.pi / 4, 4, 'Z'))
    iron = L.new_object(col, "Iron", bm, [m_iron, m_dark])

    # ---------------- свеча с наплывами ----------------
    Cd = P['candle']
    bm = bmesh.new()
    z0 = zf
    ch = Cd['h']
    top = z0 + ch
    vs = S.lathe(bm, [(0, z0), (Cd['r'] * 1.02, z0), (Cd['r'], z0 + ch * 0.5), (Cd['r'] * 0.99, top - 0.03), (Cd['r'] * 0.95, top - 0.008),
                      (Cd['r'] * 0.8, top), (Cd['r'] * 0.5, top - 0.008), (0, top - 0.01)], seg=14, mi=0)
    for v in vs:
        if v.co.z > z0 + 0.01:
            v.co.x += rnd.uniform(-0.003, 0.003)
            v.co.y += rnd.uniform(-0.003, 0.003)
        if v.co.z > top - 0.009:
            v.co.z -= rnd.uniform(0, 0.01)
    # потёки через верхний край: трубка от края по стенке вниз, капля на конце
    for k in range(Cd['drips']):
        a = 2 * math.pi * k / Cd['drips'] + rnd.uniform(-0.3, 0.3)
        ln = rnd.uniform(0.05, 0.14)
        w = rnd.uniform(0.009, 0.013)
        ca, sa = math.cos(a), math.sin(a)
        rr = Cd['r']
        path = [Vector((ca * rr * 0.75, sa * rr * 0.75, top - 0.004)), Vector((ca * (rr + 0.002), sa * (rr + 0.002), top - 0.01)),
                Vector((ca * (rr + 0.004), sa * (rr + 0.004), top - 0.035)), Vector((ca * (rr + 0.003), sa * (rr + 0.003), top - ln))]
        S.tube(bm, S.spline(path, 0.02), lambda u, w=w: w * (1.0 - 0.25 * math.sin(u * math.pi)), sides=6, mi=0)
        L.add_blob(bm, (w * 2.3, w * 2.3, w * 2.8), (ca * (rr + 0.002), sa * (rr + 0.002), top - ln - w * 0.6), 0, subdiv=1)
    # переливы: лужа на чаше → через край → стёк вниз по стенке чаши/стержню
    for a, ln in P['spill']:
        ca, sa = math.cos(a), math.sin(a)
        # лужа от свечи к краю и толстый наплыв, перевалившийся через бортик
        L.add_blob(bm, (0.11, 0.07, 0.04), (ca * (Cd['r'] + 0.035), sa * (Cd['r'] + 0.035), zf + 0.014), 0, subdiv=1,
                   matrix=Matrix.Rotation(a, 3, 'Z'))
        rim = Vector((ca * (r + 0.004), sa * (r + 0.004), z + h - 0.004))
        L.add_blob(bm, (0.05, 0.06, 0.05), tuple(rim + Vector((0, 0, -0.006))), 0, subdiv=1, matrix=Matrix.Rotation(a, 3, 'Z'))
        # два-три стёка с каплями на концах, свисают с края чаши
        for k, (da, lk) in enumerate(((-0.12, 1.0), (0.1, 0.6), (0.0, 0.35))):
            c2, s2 = math.cos(a + da), math.sin(a + da)
            p0 = Vector((c2 * (r + 0.002), s2 * (r + 0.002), z + h * 0.8))
            p1 = Vector((c2 * (r + 0.008), s2 * (r + 0.008), z + h * 0.8 - ln * lk))
            rr = 0.022 if k == 0 else 0.017
            S.tube(bm, S.spline([p0, (p0 + p1) / 2 + Vector((c2 * 0.004, s2 * 0.004, 0)), p1], 0.03),
                   lambda u, rr=rr: rr * (1.0 - 0.2 * math.sin(u * math.pi)), sides=8, mi=0)
            L.add_blob(bm, (rr * 2.6, rr * 2.6, rr * 2.9), tuple(p1 + Vector((0, 0, -rr * 0.4))), 0, subdiv=1)
    wick_z0 = top - 0.012
    L.add_cyl(bm, 0.0035, 0.0028, P['wick_h'], (0, 0, wick_z0 + P['wick_h'] / 2), seg=6, mi=1)
    candle = L.new_object(col, "Candle", bm, [m_wax, m_wick])
    H.smooth_shade(candle)
    L.bevel(iron, 0.003, 1).angle_limit = math.radians(50)
    return sc, (0.0, 0.0, wick_z0 + P['wick_h'])


sc, flame = build()
H.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "Candlestick", P, (), CONCEPT_DIR, target=(0, 0, 0.66), dist=P['cam_dist'], views=P['views'],
                  height=P['cam_height'], version=P['version'], export=EXPORT,
                  meta={"collider": "box", "sockets": {"Flame": flame}})
print("RESULT", result)
