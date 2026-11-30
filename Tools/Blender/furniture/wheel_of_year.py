"""Колесо Года — резное деревянное колесо на каменной стене трубы над очагом. Концепта нет — по описанию.
В Unity — «WheelOfYear».

Толстый обод, 8 спиц, ступица — резная веточка омелы. Между спицами — четыре плашки-четверти, расписанные
временами года (каждое — одна из сестёр): весна — зелёная с цветами, лето — золотая с солнцем,
осень — рябиново-красная с ягодами, зима — бледно-голубая со снежинкой. Знак сезона — на круглом медальоне
посреди четверти (на диагональной спице). Внизу на шнурках — обереги.
Настенный предмет: спина — плоская, y = 0 (к стене, +Y), лицо смотрит в −Y; начало координат — центр спины.
Роспись нарисована в текстуру (numpy), без отдельных тел. Все размеры — в P.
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
import house_parts_small as H  # noqa: E402
from mathutils import Vector  # noqa: E402

importlib.reload(L)
importlib.reload(A)
importlib.reload(S)
importlib.reload(H)

P = dict(
    R=0.65, rim_in=0.53, rim_t=0.065,          # обод: внешний и внутренний радиус, толщина (глубина от стены)
    plaque_r=(0.12, 0.545), plaque_t=0.034,    # плашки: радиусы, толщина
    spoke_w=(0.068, 0.052), spoke_t=0.056,     # спицы: ширина (прямые, диагональные), толщина
    hub_r=0.165, hub_t=0.074,                  # ступица
    medal_r=0.105, medal_at=0.345, medal_t=0.072,   # медальоны знаков сезона: радиус, где на спице, вынос
    seg=56, tex=1024, seed=4,
    charms=True,
    ink=0.05, ink_fine=0.012,
    version="v3",
)
WOOD = (0.84, 0.55, 0.25)
WOOD_DARK = (0.70, 0.43, 0.20)
COL = dict(
    spring=(0.55, 0.68, 0.40), summer=(0.92, 0.72, 0.32), autumn=(0.74, 0.30, 0.20), winter=(0.64, 0.78, 0.84),
    line=(0.33, 0.20, 0.11), cream=(0.94, 0.88, 0.72), teal=(0.36, 0.56, 0.54), ochre=(0.86, 0.62, 0.25),
    petal=(0.96, 0.86, 0.86), petal_c=(0.90, 0.66, 0.26), leaf=(0.36, 0.52, 0.30), sun=(0.95, 0.60, 0.20),
    sun_core=(0.98, 0.82, 0.38), berry=(0.78, 0.16, 0.12), berry_hi=(0.95, 0.45, 0.30), snow=(0.97, 0.98, 1.0),
    snow_dot=(0.86, 0.93, 0.97), mistle=(0.55, 0.63, 0.36), mistle_berry=(0.95, 0.93, 0.84),
    twine=(0.76, 0.68, 0.52), bead_red=(0.70, 0.18, 0.14), brass=(0.80, 0.62, 0.28), feather=(0.62, 0.60, 0.58),
)
# четверти: (сезон, центральный угол в плоскости XZ, °) — зима вверху слева, по часовой: весна, лето, осень
QUARTERS = (("winter", 135), ("spring", 45), ("summer", -45), ("autumn", -135))
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/wheel_of_year"


# ---------------------------------------------------------------- геометрия
def ring_y(bm, r0, r1, y0, y1, seg, a0=0.0, a1=2 * math.pi, mi=0, wob=None):
    """Кольцо (или сектор a0..a1) в плоскости XZ, толщина по Y от y0 до y1. Углы — в плоскости XZ (0 = +X, π/2 = +Z)."""
    full = a1 - a0 >= 2 * math.pi - 1e-6
    n = seg if full else seg + 1
    rows = []
    for i in range(n):
        a = a0 + (a1 - a0) * i / seg
        c, s = math.cos(a), math.sin(a)
        k = wob(a) if wob else 1.0
        rows.append([bm.verts.new((r * k * c, y, r * k * s)) for r, y in ((r0, y0), (r1, y0), (r1, y1), (r0, y1))])
    faces = []
    for i in range(n if full else n - 1):
        a, b = rows[i], rows[(i + 1) % n]
        for j in range(4):
            j1 = (j + 1) % 4
            f = bm.faces.new((a[j], b[j], b[j1], a[j1]))
            f.material_index = mi
            faces.append(f)
    if not full:
        for row in (rows[0], rows[-1]):
            f = bm.faces.new(row)
            f.material_index = mi
            faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def disc_y(bm, r, y0, y1, seg, center=(0, 0), mi=0, chamfer=0.0):
    """Диск-бобышка вдоль Y (лицо к −Y) с фаской chamfer на лицевой кромке."""
    cx, cz = center
    prof = [(0, y1), (r, y1), (r, y0 + chamfer), (r - chamfer, y0), (0, y0)] if chamfer else [(0, y1), (r, y1), (r, y0), (0, y0)]
    S.lathe(bm, [(rr, yy) for rr, yy in prof], seg=seg, center=(cx, 0, cz), mi=mi, matrix=L.rot_matrix(rx=-math.pi / 2))


def spoke(col, name, a, r0, r1, w, t, mat):
    """Спица по радиусу под углом a: чуть тоньше посередине, раздаётся к ободу (резьба)."""
    ln = r1 - r0

    def warp(co, size):
        u = co.x / size[0] + 0.5
        k = 1.0 - 0.18 * math.sin(math.pi * u) + 0.22 * max(0.0, u - 0.82) / 0.18
        co.z *= k
        return co
    rm = (r0 + r1) / 2
    ob = L.board(col, name, (ln, t, w), (rm * math.cos(a), -t / 2 - 0.004, rm * math.sin(a)), mat, cuts=(6, 0, 0), warp=warp,
                 rot=(0, -a, 0))
    return ob


# ---------------------------------------------------------------- роспись
def to_uv(x, z):
    R = P['R']
    return (x / (2 * R) + 0.5, z / (2 * R) + 0.5)


def polar_uv(r, a):
    return to_uv(r * math.cos(a), r * math.sin(a))


def sector_pts(r0, r1, a0, a1, n=24):
    return [polar_uv(r1, a0 + (a1 - a0) * i / n) for i in range(n + 1)] + [polar_uv(r0, a1 - (a1 - a0) * i / n) for i in range(n + 1)]


def flower(cv, c, s, petal, center, line):
    """Пятилепестковый цветок; c — центр (uv), s — радиус (uv)."""
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        cv.disc((c[0] + math.cos(a) * s * 0.55, c[1] + math.sin(a) * s * 0.55), s * 0.48, petal)
    cv.disc(c, s * 0.3, center)
    cv.ring(c, s * 0.3, s * 0.08, line, alpha=0.6)


def sun(cv, c, s, ray, core, line):
    for k in range(12):
        a = 2 * math.pi * k / 12
        tip = (c[0] + math.cos(a) * s * 1.45, c[1] + math.sin(a) * s * 1.45)
        b0 = (c[0] + math.cos(a - 0.2) * s * 0.85, c[1] + math.sin(a - 0.2) * s * 0.85)
        b1 = (c[0] + math.cos(a + 0.2) * s * 0.85, c[1] + math.sin(a + 0.2) * s * 0.85)
        cv.poly([b0, tip, b1], ray)
    cv.disc(c, s, core)
    cv.ring(c, s, s * 0.09, line, alpha=0.7)
    cv.disc(c, s * 0.45, ray, alpha=0.6)


def snowflake(cv, c, s, col, line_w):
    for k in range(6):
        a = math.pi / 2 + k * math.pi / 3
        d = (math.cos(a), math.sin(a))
        tip = (c[0] + d[0] * s, c[1] + d[1] * s)
        cv.stroke([c, tip], line_w, col)
        for f in (0.45, 0.72):
            m = (c[0] + d[0] * s * f, c[1] + d[1] * s * f)
            for sgn in (-1, 1):
                b = a + sgn * 0.75
                cv.stroke([m, (m[0] + math.cos(b) * s * 0.28, m[1] + math.sin(b) * s * 0.28)], line_w * 0.8, col)
    cv.disc(c, line_w * 1.6, col)


def berries(cv, c, s, rnd, leaf=True):
    if leaf:
        for a in (2.2, 0.9):
            L_ = [(c[0] + math.cos(a) * s * t, c[1] + math.sin(a) * s * t) for t in (0.2, 1.6)]
            nx, ny = -math.sin(a) * s * 0.28, math.cos(a) * s * 0.28
            m = ((L_[0][0] + L_[1][0]) / 2, (L_[0][1] + L_[1][1]) / 2)
            cv.poly([L_[0], (m[0] + nx, m[1] + ny), L_[1], (m[0] - nx, m[1] - ny)], COL['leaf'])
    pts = [(0, 0)] + [(math.cos(2 * math.pi * k / 6) * 0.42, math.sin(2 * math.pi * k / 6) * 0.42) for k in range(6)] + \
          [(math.cos(2 * math.pi * k / 5 + 0.4) * 0.8, math.sin(2 * math.pi * k / 5 + 0.4) * 0.8 - 0.15) for k in range(5)]
    for x, y in pts:
        p = (c[0] + x * s, c[1] + y * s)
        cv.disc(p, s * 0.26, COL['line'], alpha=0.8)
        cv.disc(p, s * 0.2, COL['berry'])
        cv.disc((p[0] - s * 0.06, p[1] + s * 0.06), s * 0.06, COL['berry_hi'])


def plaque_image():
    """Четыре поля сезонов, знак сезона в медальоне посреди каждой четверти, мелкие мотивы по полю."""
    rnd = random.Random(P['seed'])
    cv = H.Canvas(P['tex'], COL['cream'], alpha=1.0)
    R2 = 2 * P['R']
    r0, r1 = P['plaque_r']
    for season, deg in QUARTERS:
        a = math.radians(deg)
        cv.poly(sector_pts(0.0, r1 + 0.02, a - math.pi / 4, a + math.pi / 4), COL[season])
    cv.mottle(0.12, 10, seed=3)
    s_med = P['medal_r'] / R2
    for season, deg in QUARTERS:
        a = math.radians(deg)
        a0, a1 = a - math.pi / 4, a + math.pi / 4
        # кайма поля — тёмная обводка по краю четверти
        cv.stroke([polar_uv(r1 - 0.012, a0 + (a1 - a0) * i / 30) for i in range(31)], 0.004, COL['line'], alpha=0.7)
        cv.stroke([polar_uv(r0 + 0.03, a0 + (a1 - a0) * i / 12) for i in range(13)], 0.004, COL['line'], alpha=0.7)
        # мелкие мотивы по обе стороны от диагональной спицы
        spots = [(0.24, a - 0.42), (0.24, a + 0.42), (0.45, a - 0.5), (0.45, a + 0.5), (0.47, a - 0.2), (0.47, a + 0.2),
                 (0.33, a - 0.62), (0.33, a + 0.62)]
        for rr, aa in spots:
            c = polar_uv(rr, aa)
            sm = 0.032 / R2 * (1.0 + 0.2 * rnd.random())
            if season == "spring":
                flower(cv, c, sm, COL['petal'], COL['petal_c'], COL['line'])
            elif season == "summer":
                sun(cv, c, sm * 0.55, COL['sun'], COL['sun_core'], COL['line'])
            elif season == "autumn":                 # охристый листик с ягодкой — читается на красном поле
                la = rnd.uniform(0, 2 * math.pi)
                tip = (c[0] + math.cos(la) * sm * 1.1, c[1] + math.sin(la) * sm * 1.1)
                tail = (c[0] - math.cos(la) * sm * 1.1, c[1] - math.sin(la) * sm * 1.1)
                nx, ny = -math.sin(la) * sm * 0.5, math.cos(la) * sm * 0.5
                cv.poly([tail, (c[0] + nx, c[1] + ny), tip, (c[0] - nx, c[1] - ny)], COL['ochre'], line=COL['line'], line_w=0.002)
                cv.stroke([tail, tip], 0.0012, COL['line'], alpha=0.7)
                cv.disc((tail[0] + nx * 0.4, tail[1] + ny * 0.4), sm * 0.3, COL['line'])
                cv.disc((tail[0] + nx * 0.4, tail[1] + ny * 0.4), sm * 0.24, (0.92, 0.38, 0.22))
            else:
                snowflake(cv, c, sm * 1.1, COL['snow'], 0.0022)
        # медальон: светлый круг с цветной каймой и большим знаком
        c = polar_uv(P['medal_at'], a)
        cv.disc(c, s_med, COL['cream'])
        cv.ring(c, s_med * 0.86, s_med * 0.16, COL[season])
        cv.ring(c, s_med * 0.98, s_med * 0.05, COL['line'], alpha=0.85)
        cv.ring(c, s_med * 0.74, s_med * 0.03, COL['line'], alpha=0.6)
        if season == "spring":
            flower(cv, c, s_med * 0.62, COL['petal'], COL['petal_c'], COL['line'])
            for k in range(5):                       # обводка лепестков
                aa = 2 * math.pi * k / 5 + 0.3
                cv.ring((c[0] + math.cos(aa) * s_med * 0.34, c[1] + math.sin(aa) * s_med * 0.34), s_med * 0.3, s_med * 0.035,
                        COL['line'], alpha=0.45)
        elif season == "summer":
            sun(cv, c, s_med * 0.36, COL['sun'], COL['sun_core'], COL['line'])
        elif season == "autumn":
            berries(cv, c, s_med * 0.3, rnd, leaf=True)
        else:
            snowflake(cv, c, s_med * 0.6, (0.42, 0.62, 0.74), 0.0045)
    return cv.image("WY_Plaques")


def rim_image():
    """Обод: бирюзовые полосы по краям, между ними охристые точки и бирюзовые листики (прозрачно вне обода)."""
    cv = H.Canvas(P['tex'], (0, 0, 0), alpha=0.0)
    R, ri = P['R'], P['rim_in']
    rm = (R + ri) / 2
    for r in (ri + 0.014, R - 0.016):
        cv.ring((0.5, 0.5), r / (2 * R), 0.0045, COL['teal'], alpha=0.85)
    n = 32
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        if k % 2 == 0:
            cv.disc(polar_uv(rm, a), 0.011 / (2 * R), COL['ochre'], alpha=0.9)
        else:
            p0, p1 = polar_uv(rm - 0.02, a), polar_uv(rm + 0.02, a)
            m = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
            dx, dy = -math.sin(a) * 0.0075, math.cos(a) * 0.0075
            cv.poly([p0, (m[0] + dx, m[1] + dy), p1, (m[0] - dx, m[1] - dy)], COL['teal'], alpha=0.85)
    return cv.image("WY_RimPaint")


# ---------------------------------------------------------------- колесо
def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("WheelOfYear")
    col = sc.collection
    R = P['R']
    rect = (-R, -R, R, R)
    m_rim = H.decal_material("WY_Rim", WOOD, rim_image(), rect, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_wood = L.material("WY_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_spoke = L.material("WY_Spoke", WOOD_DARK, tex="T_wood_beam.jpg", tex_mix=0.6)
    plaque_img = plaque_image()
    m_plq = H.decal_material("WY_Plaque", WOOD, plaque_img, rect)
    m_mistle = L.material("WY_Mistle", COL['mistle'])
    m_mberry = L.material("WY_MistleBerry", COL['mistle_berry'], rough=0.5)
    m_stem = L.material("WY_Stem", (0.62, 0.55, 0.30))
    m_twine = L.material("WY_Twine", COL['twine'])
    m_bead = L.material("WY_Bead", COL['bead_red'], rough=0.5)
    m_brass = L.material("WY_Brass", COL['brass'], rough=0.4)
    m_fea = L.material("WY_Feather", COL['feather'])
    m_berry = L.material("WY_Berry", COL['berry'], rough=0.5)

    # --- обод: толстое кольцо, чуть неровное ---
    bm = bmesh.new()
    ring_y(bm, P['rim_in'], R, -P['rim_t'], 0.0, P['seg'], wob=lambda a: 1 + 0.006 * math.sin(3 * a + 0.7) + 0.004 * math.sin(7 * a))
    rim = L.new_object(col, "Rim", bm, [m_rim])
    L.box_uv(rim, grain=2)
    L.bevel(rim, 0.008, 1)

    # --- плашки-четверти (одним кольцом; стыки скрыты прямыми спицами) ---
    bm = bmesh.new()
    r0, r1 = P['plaque_r']
    for _, deg in QUARTERS:
        a = math.radians(deg)
        ring_y(bm, r0, r1, -P['plaque_t'], 0.0, 14, a - math.pi / 4, a + math.pi / 4)
    plq = L.new_object(col, "Plaques", bm, [m_plq])
    H.planar_uv(plq, axes=(0, 2))

    # --- спицы: 4 прямые (по стыкам четвертей) и 4 диагональные ---
    spokes = []
    for k in range(8):
        a = k * math.pi / 4
        w = P['spoke_w'][k % 2]
        spokes.append(spoke(col, f"Spoke_{k}", a, P['hub_r'] - 0.03, P['rim_in'] + 0.02, w, P['spoke_t'] - (0.006 if k % 2 else 0), m_spoke))
    for ob in spokes:
        L.box_uv(ob, grain=0, offset=(rnd.random(), rnd.random()))
        L.bevel(ob, 0.006, 1)

    # --- медальоны знаков сезона на диагональных спицах ---
    bm = bmesh.new()
    for _, deg in QUARTERS:
        a = math.radians(deg)
        disc_y(bm, P['medal_r'], -P['medal_t'], -0.01, 24, center=(P['medal_at'] * math.cos(a), P['medal_at'] * math.sin(a)),
               chamfer=0.01)
    medal = L.new_object(col, "Medallions", bm, [m_plq])
    H.planar_uv(medal, axes=(0, 2))

    # --- ступица и омела ---
    bm = bmesh.new()
    disc_y(bm, P['hub_r'], -P['hub_t'], -0.004, 28, chamfer=0.018)
    hub = L.new_object(col, "Hub", bm, [m_wood])
    L.box_uv(hub, grain=2)

    bm = bmesh.new()
    yf = -P['hub_t'] - 0.002
    for k in range(3):                                 # три развилки по две пары листьев
        a = math.pi / 2 + 2 * math.pi * k / 3 + 0.25
        d = Vector((math.cos(a), 0, math.sin(a)))
        A.add_tube(bm, [Vector((0, yf, 0)), d * 0.05 + Vector((0, yf - 0.004, 0))], 0.008, ring=5, mi=2)
        for sgn in (-1, 1):
            b = a + sgn * 0.42
            e = Vector((math.cos(b), 0, math.sin(b)))
            c = d * 0.05 + e * 0.058 + Vector((0, yf - 0.006, 0))
            L.add_blob(bm, (0.115, 0.016, 0.042), tuple(c), 0, L.rot_matrix(ry=-b), subdiv=2)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.6
        L.add_blob(bm, (0.03, 0.026, 0.03), (math.cos(a) * 0.022, yf - 0.012, math.sin(a) * 0.022), 1, subdiv=2)
    L.add_blob(bm, (0.032, 0.028, 0.032), (0, yf - 0.016, 0), 1, subdiv=2)
    L.new_object(col, "Mistletoe", bm, [m_mistle, m_mberry, m_stem])

    # --- скрытое ядро: толстый контур силуэта колеса ---
    bm = bmesh.new()
    disc_y(bm, R - P['ink'] + 0.008, -0.028, -0.004, 40)
    L.new_object(col, "Core", bm, [m_wood])

    # --- обереги на шнурках снизу ---
    if P['charms']:
        bm = bmesh.new()
        yc = -0.03
        for k, (deg, ln) in enumerate(((-110, 0.07), (-90, 0.10), (-70, 0.06))):
            a = math.radians(deg)
            top = Vector((R * 0.99 * math.cos(a), yc, R * 0.99 * math.sin(a)))
            bot = Vector((top.x, yc - 0.008, top.z - ln))
            A.add_tube(bm, [top + Vector((0, 0, 0.02)), top - Vector((0, 0, 0.01)), bot], 0.0028, ring=4, mi=0)
            L.add_torus(bm, 0.02, 0.005, tuple(top + Vector((0, 0, 0.01))), seg=8, ring=4, mi=0,
                        matrix=L.rot_matrix(rx=math.pi / 2, rz=math.pi / 2))      # петля вокруг обода
            if k == 0:                                   # красная бусина и кисточка
                L.add_blob(bm, (0.05, 0.05, 0.046), tuple(bot + Vector((0, 0, -0.018))), 1, subdiv=2)
                L.add_blob(bm, (0.036, 0.036, 0.024), tuple(bot + Vector((0, 0, -0.05))), 0, subdiv=2)
                for j in range(5):
                    A.add_tube(bm, [bot + Vector((0, 0, -0.05)), bot + Vector(((j - 2) * 0.008, 0, -0.11))], 0.0035, ring=4, mi=1)
            elif k == 1:                                 # латунный колокольчик
                S.lathe(bm, [(0.0, -0.085), (0.048, -0.082), (0.045, -0.07), (0.032, -0.042), (0.026, -0.012), (0.012, 0.0), (0, 0.002)],
                        seg=14, center=tuple(bot), mi=2)
                L.add_blob(bm, (0.02, 0.02, 0.02), tuple(bot + Vector((0, 0, -0.09))), 2)
            else:                                        # пучок рябины
                for j in range(9):
                    aa = j * 2.4
                    rr = 0.012 + 0.01 * (j % 3)
                    L.add_blob(bm, (0.028, 0.028, 0.028), tuple(bot + Vector((math.cos(aa) * rr, -0.006, -0.02 - 0.012 * (j % 4)))), 4)
        L.new_object(col, "Charms", bm, [m_twine, m_bead, m_brass, m_fea, m_berry])
    return sc


sc = build()
H.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
A.preview_ao(sc)
result = L.finish(sc, "WheelOfYear", P, ("Core",), CONCEPT_DIR, target=(0, 0, -0.03), dist=3.2, views=(-22, 18), height=0.3,
                  version=P['version'], export=EXPORT, meta={"collider": "none", "sockets": {}})
print("RESULT", result)
