"""Оболочка дома в пне (L9.3) — фоновый Blender.

    blender -b --factory-startup --python Tools/Blender/build_stump_shell.py -- <папка_вывода> [папка_текстур]

Размеры — как в HomeStump3D (Unity) и LEVEL_DESIGN_RULES («Дом v5»): комната R 5, кора до R 6, пол +0,45,
стена 3,2 до карниза, цоколь 0,64; дверь 270° (юг) 1,8 × 2,2 аркой, дверь в пристройку 0° 1,8 × 2,1; окна 200° и 240°;
обломанный край пня — северо-восток. Оси Blender: X — восток, Y — север, Z — вверх; центр пня в (0, 0, 0), земля — z 0.
Части (объекты) — по тому, как дом прячется в игре (Д9, Д19):
  Ring_Near_Base / Ring_Near_Upper — опускаемая дуга 135–30° (ближняя к камере и восток у пристройки) (цоколь и верх: верх скрывается, когда героиня внутри),
  Ring_Far_Base / Ring_Far_Upper — дальняя дуга 30–135° с обломком (всегда видна), Roots — корни и наплыв у земли, Roof — шатёр из дранки.
У каждой части — копия «<часть>_Outline» (один слот Outline) для контура в Unity.
Слоты материалов по смыслу — Unity (HomeStump3D) раздаёт по ним M_*:
  Bark, BarkMoss, Logs, EndGrain, Heartwood, Trim, Roof, RoofMoss, Glass, Fungus.
Выход: StumpShell.fbx, снимки check_stump_game.png (ракурс игры) и check_stump_side.png.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
OUT = args[0]
TEX = args[1] if len(args) > 1 else ""
os.makedirs(OUT, exist_ok=True)
random.seed(20261126)

# --- Размеры (те же, что HomeStump3D) -------------------------------------------------------
RIN, ROUT, FLOOR, WALL_H, PLINTH = 5.0, 6.0, 0.45, 3.2, 0.64
SPLIT = FLOOR + PLINTH                       # Граница цоколя и верха
LOW_FROM, LOW_TO = 135.0, 30.0               # Опускаемая дуга: ближняя к камере и восток до 30° (иначе закрывает пристройку)
STEP = 0.75                                  # Шаг колонок, градусы (0,08 м по коре)
DOORS = [(270.0, 1.8, 2.2), (0.0, 1.8, 2.1)]          # угол, ширина, высота над полом
WINDOWS = [(200.0, 0.9, 1.1, 2.3), (240.0, 0.9, 1.1, 2.3)]  # угол, ширина, низ, верх (над полом)
ROOF_EAVE_R, ROOF_EAVE_Z = 6.35, FLOOR + 3.1
ROOF_APEX = Vector((0.0, -1.0, FLOOR + 9.6))     # Круче (~45°): силуэт «шляпы», как на арте
SLOTS = ["Bark", "BarkMoss", "Logs", "EndGrain", "Heartwood", "Trim", "Roof", "RoofMoss", "Glass", "Fungus"]

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


def rad(d):
    return math.radians(d)


def smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def ang_dist(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


def near_half(deg):
    return (deg - LOW_FROM) % 360.0 < (LOW_TO - LOW_FROM) % 360.0


# --- Форма -----------------------------------------------------------------------------------------

def top_at(deg):
    """Высота верха стены: по кругу — карниз (под шатром), на северо-востоке — обломанный край пня выше крыши со щепой"""
    a = deg if deg <= 200.0 else deg - 360.0
    t = (a - 5.0) / 115.0                       # 5°…120°: один обломок за шатром
    bump = math.sin(t * math.pi) ** 1.5 if 0.0 <= t <= 1.0 else 0.0
    th = rad(deg)
    rag = 0.35 * math.sin(th * 17) + 0.25 * math.sin(th * 41 + 1.3)
    spikes = 1.1 * max(0.0, math.sin(th * 23 + 0.7)) ** 6 + 0.8 * max(0.0, math.sin(th * 37 + 2.1)) ** 8 + 0.5 * max(0.0, math.sin(th * 61)) ** 10
    return FLOOR + WALL_H + bump * (3.4 + rag + spikes * 1.2 * bump) + 0.1 * math.sin(th * 5)


def r_out(deg, z):
    """Кора: вертикальные борозды, крупные наплывы, расширение к земле"""
    th = rad(deg)
    a = th * 54 + 0.5 * math.sin(z * 1.3 + th * 3) + 0.3 * math.sin(z * 3.1 + th * 11)
    ridge = abs(math.sin(a)) ** 0.5
    lumps = 0.10 * math.sin(th * 3 + 1.0) * math.sin(z * 0.7 + th * 2) + 0.06 * math.sin(th * 7 + z * 0.9)
    flare = 0.7 * smooth(0.0, 1.0, (1.0 - z) / 1.25) ** 2
    taper = -0.12 * smooth(FLOOR + WALL_H, FLOOR + WALL_H + 3.0, z)   # Обломок к верху тоньше
    return ROUT - 0.06 + 0.11 * ridge + lumps + flare + taper


def arch(s, w, h, rise=0.6):
    t = min(1.0, abs(s) / (w * 0.5))
    return h - rise + rise * math.sqrt(max(0.0, 1.0 - t * t))


def is_open(deg, z, r):
    for a, w, h in DOORS:
        s = rad(ang_dist(deg, a)) * r
        if abs(s) < w * 0.5 and z < FLOOR + arch(s, w, h):
            return True
    for a, w, lo, hi in WINDOWS:
        s = rad(ang_dist(deg, a)) * r
        if abs(s) < w * 0.5 and FLOOR + lo < z < FLOOR + arch(s, w, hi, 0.35):
            return True
    return False


def P(deg, r, z):
    th = rad(deg)
    return Vector((math.cos(th) * r, math.sin(th) * r, z))


# --- Сборка сеток по «ведрам»-объектам -------------------------------------------------------------

class Bucket:
    def __init__(self, name):
        self.name, self.v, self.f, self.uv, self.mat = name, [], [], [], []

    def face(self, pts, uvs, slot):
        base = len(self.v)
        self.v.extend(pts)
        self.f.append(list(range(base, base + len(pts))))
        self.uv.append(uvs)
        self.mat.append(SLOTS.index(slot))

    def oriented(self, pts, uvs, slot, toward):
        """Грань лицом к направлению toward (порядок вершин — против часовой с лица)"""
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if n.dot(toward) < 0:
            pts, uvs = list(reversed(pts)), list(reversed(uvs))
        self.face(pts, uvs, slot)


B = {n: Bucket(n) for n in ["Ring_Near_Base", "Ring_Near_Upper", "Ring_Far_Base", "Ring_Far_Upper", "Roots", "Roof"]}


def ring_bucket(deg, z):
    return B[("Ring_Near_" if near_half(deg) else "Ring_Far_") + ("Base" if z < SPLIT else "Upper")]


def build_ring():
    n = int(round(360.0 / STEP))
    base_out = [-0.25, 0.1, 0.45, 0.75, SPLIT]
    base_in = [FLOOR, 0.77, SPLIT]
    for i in range(n):
        d0, d1 = i * STEP, (i + 1) * STEP
        dm = (d0 + d1) * 0.5
        t0, t1 = top_at(d0), top_at(d1)
        rows = 26
        up0 = [SPLIT + (t0 - SPLIT) * k / rows for k in range(rows + 1)]
        up1 = [SPLIT + (t1 - SPLIT) * k / rows for k in range(rows + 1)]
        for zs0, zs1 in ((base_out, base_out), (up0, up1)):
            for j in range(len(zs0) - 1):
                za, zb, zc, zd = zs0[j], zs1[j], zs1[j + 1], zs0[j + 1]
                zm = (za + zb + zc + zd) * 0.25
                if is_open(dm, zm, ROUT):
                    continue
                pts = [P(d0, r_out(d0, za), za), P(d1, r_out(d1, zb), zb), P(d1, r_out(d1, zc), zc), P(d0, r_out(d0, zd), zd)]
                u0, u1 = rad(d0) * ROUT / 3.0, rad(d1) * ROUT / 3.0
                uvs = [(u0, za / 3.0), (u1, zb / 3.0), (u1, zc / 3.0), (u0, zd / 3.0)]
                ring_bucket(dm, zm).face(pts, uvs, "BarkMoss" if zm < 1.0 else "Bark")
        rows_in = 8
        upi0 = [SPLIT + (t0 - SPLIT) * k / rows_in for k in range(rows_in + 1)]
        upi1 = [SPLIT + (t1 - SPLIT) * k / rows_in for k in range(rows_in + 1)]
        for zs0, zs1 in ((base_in, base_in), (upi0, upi1)):
            for j in range(len(zs0) - 1):
                za, zb, zc, zd = zs0[j], zs1[j], zs1[j + 1], zs0[j + 1]
                zm = (za + zb + zc + zd) * 0.25
                if is_open(dm, zm, RIN):
                    continue
                pts = [P(d1, RIN, zb), P(d0, RIN, za), P(d0, RIN, zd), P(d1, RIN, zc)]
                u0, u1 = rad(d0) * RIN / 2.0, rad(d1) * RIN / 2.0
                uvs = [(u1, zb / 2.0), (u0, za / 2.0), (u0, zd / 2.0), (u1, zc / 2.0)]
                above = zm > FLOOR + WALL_H + 0.3   # Обломок над крышей: изнутри видна древесина, а не обшивка
                ring_bucket(dm, zm).face(pts, uvs, "Heartwood" if above else "Logs")
        # Верх — срез с годичными кольцами (по плану, кольца от центра)
        def gu(p):
            return (p.x / (ROUT * 2.15) + 0.5, p.y / (ROUT * 2.15) + 0.5)
        cap = [P(d0, RIN, t0), P(d0, r_out(d0, t0), t0), P(d1, r_out(d1, t1), t1), P(d1, RIN, t1)]
        ring_bucket(dm, max(t0, t1)).oriented(cap, [gu(p) for p in cap], "EndGrain", Vector((0, 0, 1)))
        # Срез цоколя (виден, когда верх ближней дуги опущен)
        if near_half(dm) and not is_open(dm, SPLIT - 0.05, ROUT):
            c2 = [P(d0, RIN, SPLIT), P(d0, r_out(d0, SPLIT), SPLIT), P(d1, r_out(d1, SPLIT), SPLIT), P(d1, RIN, SPLIT)]
            B["Ring_Near_Base"].oriented(c2, [gu(p) for p in c2], "EndGrain", Vector((0, 0, 1)))


def outline(kind, a, w, lo, hi, n=24):
    """Контур проёма в координатах (s вдоль стены, z): дверь — от пола, окно — замкнутый"""
    pts = []
    rise = 0.6 if kind == "door" else 0.35
    zbot = FLOOR + lo
    pts.append((-w * 0.5, zbot))
    pts.append((-w * 0.5, FLOOR + hi - rise))
    for k in range(1, n):
        s = -w * 0.5 + w * k / n
        pts.append((s, FLOOR + arch(s, w, hi, rise)))
    pts.append((w * 0.5, FLOOR + hi - rise))
    pts.append((w * 0.5, zbot))
    if kind == "window":
        pts.append((-w * 0.5, zbot))
    return pts


def at_wall(a, s, z, r):
    return P(a + math.degrees(s / r), r, z)


def build_openings():
    items = [("door", a, w, 0.0, h) for a, w, h in DOORS] + [("window", a, w, lo, hi) for a, w, lo, hi in WINDOWS]
    for kind, a, w, lo, hi in items:
        line = outline(kind, a, w, lo, hi)
        zc = FLOOR + (lo + hi) * 0.5
        for k in range(len(line) - 1):
            (s0, z0), (s1, z1) = line[k], line[k + 1]
            zm, dm = (z0 + z1) * 0.5, a
            bucket = ring_bucket(dm, zm)
            mid = at_wall(a, (s0 + s1) * 0.5, zm, (RIN + ROUT) * 0.5)
            center = at_wall(a, 0.0, zc, (RIN + ROUT) * 0.5)
            inward = center - mid
            # Откос проёма (толщина пня)
            rev = [at_wall(a, s0, z0, RIN), at_wall(a, s1, z1, RIN), at_wall(a, s1, z1, ROUT + 0.12), at_wall(a, s0, z0, ROUT + 0.12)]
            bucket.oriented(rev, [(0, 0), (abs(s1 - s0) + abs(z1 - z0), 0), (abs(s1 - s0) + abs(z1 - z0), 0.5), (0, 0.5)], "Heartwood", inward)
            # Резная рама снаружи и простая — изнутри
            seg = Vector((s1 - s0, z1 - z0)).normalized()
            out2 = Vector((seg.y, -seg.x))                                   # Вбок от проёма в плоскости стены
            if Vector((s0 + s1, (z0 + z1) - 2 * zc)).dot(out2) < 0:
                out2 = -out2
            for (r_face, r_back, wdt, toward) in ((ROUT + 0.30, ROUT + 0.05, 0.24, 1.0), (RIN - 0.10, RIN + 0.02, 0.16, -1.0)):
                e0 = (s0, z0); e1 = (s1, z1)
                f0 = (s0 + out2.x * wdt, z0 + out2.y * wdt); f1 = (s1 + out2.x * wdt, z1 + out2.y * wdt)
                radial = (at_wall(a, 0, zm, 1.0) - Vector((0, 0, zm))).normalized() * toward
                front = [at_wall(a, e0[0], e0[1], r_face), at_wall(a, e1[0], e1[1], r_face), at_wall(a, f1[0], f1[1], r_face), at_wall(a, f0[0], f0[1], r_face)]
                L = abs(s1 - s0) + abs(z1 - z0)
                bucket.oriented(front, [(0, 0), (L, 0), (L, wdt), (0, wdt)], "Trim", radial)
                side_in = [at_wall(a, e0[0], e0[1], r_back), at_wall(a, e1[0], e1[1], r_back), at_wall(a, e1[0], e1[1], r_face), at_wall(a, e0[0], e0[1], r_face)]
                bucket.oriented(side_in, [(0, 0), (L, 0), (L, 0.1), (0, 0.1)], "Trim", inward)
                side_out = [at_wall(a, f0[0], f0[1], r_back), at_wall(a, f1[0], f1[1], r_back), at_wall(a, f1[0], f1[1], r_face), at_wall(a, f0[0], f0[1], r_face)]
                bucket.oriented(side_out, [(0, 0), (L, 0), (L, 0.1), (0, 0.1)], "Trim", -inward)
        if kind == "window":
            # Стекло (горит ночью — MI_WindowGlass_House), с обеих сторон
            ring = [at_wall(a, s, z, (RIN + ROUT) * 0.5) for s, z in line[:-1]]
            c = at_wall(a, 0.0, zc, (RIN + ROUT) * 0.5)
            radial = (P(a, 1.0, 0) - P(a, 0.0, 0)).normalized()
            for k in range(len(ring)):
                p0, p1 = ring[k], ring[(k + 1) % len(ring)]
                for toward in (radial, -radial):
                    off = toward * 0.01
                    ring_bucket(a, zc).oriented([c + off, p0 + off, p1 + off], [(0.5, 0.5), (0, 0), (1, 0)], "Glass", toward)


def build_fungus():
    """Трутовики полками на коре — у двери справа (как на арте) и по дальней дуге"""
    spots = [(300, 2.7, 0.42), (306, 2.25, 0.32), (296, 2.0, 0.26), (312, 2.9, 0.22), (52, 3.4, 0.4), (60, 2.9, 0.3), (38, 2.2, 0.28),
             (168, 1.9, 0.3), (175, 2.3, 0.22), (120, 4.2, 0.35), (128, 3.8, 0.25), (20, 4.6, 0.3), (226, 2.6, 0.24)]
    for deg, z, size in spots:
        if is_open(deg, z, ROUT):
            continue
        r0 = r_out(deg, z) - 0.05
        radial = P(deg, 1.0, 0)
        tang = Vector((-radial.y, radial.x, 0))
        base = P(deg, r0, FLOOR * 0 + z)
        k = 14
        top, bot = [], []
        for i in range(k + 1):
            ph = math.pi * i / k - math.pi * 0.5
            lip = 1.0 + 0.08 * math.sin(i * 2.3)
            p = base + radial * (math.cos(ph) * size * 0.8 * lip) + tang * (math.sin(ph) * size * lip)
            top.append(p + Vector((0, 0, 0.03)))
            bot.append(p - Vector((0, 0, 0.05)))
        dome = base + radial * size * 0.25 + Vector((0, 0, 0.09))
        under = base + radial * size * 0.2 - Vector((0, 0, 0.07))
        bk = ring_bucket(deg, z)
        for i in range(k):
            bk.oriented([dome, top[i], top[i + 1]], [(0.5, 0.5), (0, 0), (1, 0)], "Fungus", Vector((0, 0, 1)))
            bk.oriented([under, bot[i], bot[i + 1]], [(0.5, 0.5), (0, 0), (1, 0)], "Fungus", Vector((0, 0, -1)))
            rim_out = ((top[i] + top[i + 1]) * 0.5 - base).normalized()
            bk.oriented([bot[i], bot[i + 1], top[i + 1], top[i]], [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], "Fungus", rim_out)


def build_roots():
    """Корни: расходятся от наплыва по земле; два больших обнимают крыльцо, между ними у двери — ниша с котлом"""
    roots = [(212, 2.4, 0.95), (248, 2.9, 1.15), (293, 2.7, 1.1), (322, 2.2, 0.9), (30, 2.0, 0.85), (70, 2.4, 0.95), (112, 2.2, 0.9), (160, 2.5, 1.0)]
    for idx, (a, L, thick) in enumerate(roots):
        n, sides = 16, 10
        path, rads = [], []
        drift = 9.0 if a in (250,) else -9.0 if a in (292,) else 5.0 * math.sin(idx * 1.7)
        for i in range(n + 1):
            t = i / n
            rr = 5.3 + t * L
            ang = a + drift * t * t
            z = 1.7 * (1 - t) ** 2.2 - 0.1 * t + 0.05 * math.sin(t * 7 + idx)        # Начинается высоко на наплыве и стекает в землю
            path.append(P(ang, rr, z))
            rads.append(thick * (1 - 0.82 * t) ** 1.1)
        rings = []
        for i, p in enumerate(path):
            tan = (path[min(i + 1, n)] - path[max(i - 1, 0)]).normalized()
            side = tan.cross(Vector((0, 0, 1))).normalized()
            up = side.cross(tan).normalized()
            ring = []
            for k in range(sides):
                ph = 2 * math.pi * k / sides
                wob = 1.0 + 0.12 * math.sin(k * 2.1 + i * 0.9 + idx)
                ring.append(p + side * math.cos(ph) * rads[i] * wob * 1.15 + up * math.sin(ph) * rads[i] * 0.55 * wob)   # Плоский, шире, чем выше
            rings.append(ring)
        for i in range(n):
            for k in range(sides):
                k2 = (k + 1) % sides
                q = [rings[i][k], rings[i + 1][k], rings[i + 1][k2], rings[i][k2]]
                c = (q[0] + q[1] + q[2] + q[3]) * 0.25
                out = c - (path[i] + path[i + 1]) * 0.5
                nrm_up = out.normalized().z
                uvs = [(k / sides * 1.2, i * 0.35), (k / sides * 1.2, (i + 1) * 0.35), (k2 / sides * 1.2 if k2 else 1.2, (i + 1) * 0.35), (k2 / sides * 1.2 if k2 else 1.2, i * 0.35)]
                B["Roots"].oriented(q, uvs, "BarkMoss" if nrm_up > 0.45 else "Bark", out)
        tip = path[-1] + (path[-1] - path[-2]).normalized() * 0.12   # Тупой конец, уходит в землю
        for k in range(sides):
            k2 = (k + 1) % sides
            B["Roots"].oriented([rings[-1][k], rings[-1][k2], tip], [(0, 0), (1, 0), (0.5, 0.4)], "Bark", tip - path[-2])


def build_roof():
    """Шатёр: ступенчатые ряды дранки (текстура — 2 нарисованных ряда на ряд сетки), провис ската, кривой шпиль, пятна мха"""
    rows = 15
    tmax = 0.84
    n = 96

    def cone(deg, t):
        e = Vector((math.cos(rad(deg)) * ROOF_EAVE_R, math.sin(rad(deg)) * ROOF_EAVE_R, ROOF_EAVE_Z + 0.12 * math.sin(rad(deg) * 3)))
        p = e.lerp(ROOF_APEX, t)
        sag = 0.45 * math.sin(math.pi * t) * (1 - t)
        dirc = (p - Vector((ROOF_APEX.x, ROOF_APEX.y, p.z)))
        if dirc.length > 1e-4:
            p = p - dirc.normalized() * sag * 0.3
        return p - Vector((0, 0, sag))

    def nrm(deg, t):
        a = cone(deg, t); b = cone(deg + 1.0, t); c = cone(deg, t + 0.01)
        return (b - a).cross(c - a).normalized()

    moss = [(random.uniform(0, 360), random.uniform(0.05, 0.6), random.uniform(6, 12)) for _ in range(9)]
    for k in range(rows):
        t0 = k / rows * tmax
        t1 = min(tmax, (k + 1.5) / rows * tmax)
        for i in range(n):
            d0, d1 = i * 360.0 / n, (i + 1) * 360.0 / n
            dm = (d0 + d1) * 0.5
            lift = 0.09
            a0 = cone(d0, t0) + nrm(d0, t0) * lift; a1 = cone(d1, t0) + nrm(d1, t0) * lift
            b0 = cone(d0, t1); b1 = cone(d1, t1)
            g0 = cone(d0, t0); g1 = cone(d1, t0)
            arc = 2 * math.pi * (ROOF_EAVE_R * (1 - t0)) / n
            u0, u1 = i * arc / 2.0, (i + 1) * arc / 2.0
            v0, v1 = 0.0, 0.25 * (t1 - t0) / (tmax / rows)
            mossy = False  # Мох тёмной текстурой коры на дранке читался дырами — пятна мха на крыше позже отдельной текстурой
            slot = "RoofMoss" if mossy else "Roof"
            B["Roof"].oriented([a0, a1, b1, b0], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], slot, nrm(dm, t0))
            # Торец ряда — толщина дранки видна сверху ступенькой
            B["Roof"].oriented([g0, g1, a1, a0], [(u0, 0), (u1, 0), (u1, 0.03), (u0, 0.03)], "Roof", -nrm(dm, t0) + Vector((0, 0, -1)) * 0.2 + (g0 - ROOF_APEX).normalized())
    # Шпиль: от верхнего ряда — тонкий, с надломом к востоку
    tip = ROOF_APEX + Vector((0.9, 0.35, 1.8))
    ring = [cone(i * 360.0 / 24, tmax) for i in range(24)]
    midr = [ROOF_APEX.lerp(p, 0.35) + Vector((0.25, 0.1, 0.55)) for p in ring]
    for i in range(24):
        j = (i + 1) % 24
        B["Roof"].oriented([ring[i], ring[j], midr[j], midr[i]], [(i / 6, 0), ((i + 1) / 6, 0), ((i + 1) / 6, 0.4), (i / 6, 0.4)], "Roof", ring[i] - ROOF_APEX)
        B["Roof"].oriented([midr[i], midr[j], tip], [(i / 6, 0.4), ((i + 1) / 6, 0.4), (i / 6 + 0.08, 0.8)], "Roof", midr[i] - ROOF_APEX)
    # Подшивка карниза снизу (изнутри дома скрыт весь шатёр — это вид снаружи снизу)
    for i in range(n):
        d0, d1 = i * 360.0 / n, (i + 1) * 360.0 / n
        p0, p1 = cone(d0, 0.0), cone(d1, 0.0)
        q0, q1 = cone(d0, 0.12), cone(d1, 0.12)
        B["Roof"].oriented([p0, p1, q1, q0], [(0, 0), (0.2, 0), (0.2, 0.2), (0, 0.2)], "Trim", Vector((0, 0, -1)))
    # Слуховое окно к камере (юго-запад, 225°)
    dc = cone(225.0, 0.42)
    nd = nrm(225.0, 0.42)
    face_dir = Vector((math.cos(rad(225)), math.sin(rad(225)), 0))
    right = Vector((0, 0, 1)).cross(face_dir).normalized()
    w, h, d = 0.75, 0.8, 1.0
    base = dc + face_dir * 0.25
    fl = [base - right * w + Vector((0, 0, -0.1)), base + right * w + Vector((0, 0, -0.1)), base + right * w + Vector((0, 0, h)), base - right * w + Vector((0, 0, h))]
    B["Roof"].oriented(fl, [(0, 0), (1, 0), (1, 1), (0, 1)], "Trim", face_dir)
    peak = base + Vector((0, 0, h + 0.5))
    B["Roof"].oriented([fl[3], fl[2], peak], [(0, 0), (1, 0), (0.5, 0.5)], "Trim", face_dir)
    back = -face_dir * d
    for sgn in (-1, 1):
        e0 = base + right * w * sgn + Vector((0, 0, h)); e1 = peak
        B["Roof"].oriented([e0 + face_dir * 0.15, e1 + face_dir * 0.15, e1 + back, e0 + back], [(0, 0), (0.5, 0), (0.5, 1), (0, 1)], "Roof",
                           right * sgn + Vector((0, 0, 0.8)))
    glass = [fl[0] + face_dir * 0.02 + right * 0.15 + Vector((0, 0, 0.2)), fl[1] + face_dir * 0.02 - right * 0.15 + Vector((0, 0, 0.2)),
             fl[2] + face_dir * 0.02 - right * 0.15 - Vector((0, 0, 0.1)), fl[3] + face_dir * 0.02 + right * 0.15 - Vector((0, 0, 0.1))]
    B["Roof"].oriented(glass, [(0, 0), (1, 0), (1, 1), (0, 1)], "Glass", face_dir)


# --- В Blender ------------------------------------------------------------------------------------

def make_object(bucket, mats):
    me = bpy.data.meshes.new(bucket.name)
    me.from_pydata([tuple(v) for v in bucket.v], [], bucket.f)
    me.update()
    uvl = me.uv_layers.new(name="UVMap")
    li = 0
    for fi, poly in enumerate(me.polygons):
        for k, loop in enumerate(poly.loop_indices):
            uvl.data[loop].uv = bucket.uv[fi][k]
    for m in mats:
        me.materials.append(m)
    for fi, poly in enumerate(me.polygons):
        poly.material_index = bucket.mat[fi]
    ob = bpy.data.objects.new(bucket.name, me)
    bpy.context.scene.collection.objects.link(ob)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0008)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    try:
        me.set_sharp_from_angle(angle=math.radians(50))
    except AttributeError:
        pass
    return ob


def materials():
    files = {"Bark": "T_bark_stump", "BarkMoss": "T_bark_moss", "Logs": "T_wall_logs_warm", "EndGrain": "T_end_grain",
             "Roof": "T_roof_shingles_warm", "RoofMoss": "T_bark_moss", "Trim": "T_wood_beam", "Heartwood": "T_floor_planks_warm"}
    colors = {"Glass": (0.95, 0.7, 0.35, 1), "Fungus": (0.62, 0.42, 0.24, 1), "Trim": (0.45, 0.3, 0.18, 1), "Heartwood": (0.72, 0.52, 0.32, 1)}
    out = []
    for name in SLOTS:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Roughness"].default_value = 0.9
        path = os.path.join(TEX, files.get(name, "") + ".jpg") if TEX and name in files else ""
        if path and os.path.exists(path):
            img = m.node_tree.nodes.new("ShaderNodeTexImage")
            img.image = bpy.data.images.load(path, check_existing=True)
            m.node_tree.links.new(img.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = colors.get(name, (0.5, 0.4, 0.3, 1))
        if name == "Glass":
            bsdf.inputs["Emission Color"].default_value = (1.0, 0.65, 0.3, 1)
            bsdf.inputs["Emission Strength"].default_value = 2.0
        out.append(m)
    return out


build_ring()
build_openings()
build_fungus()
build_roots()
build_roof()
mats = materials()
objs = [make_object(b, mats) for b in B.values() if b.v]


def make_outline(ob):
    """Копия части для контура («вывернутая оболочка», шейдер StealthCastle/Outline3D в Unity): один слот Outline,
    все грани гладкие, без острых рёбер — нормаль непрерывна, раздутая оболочка не рвётся по швам"""
    me = ob.data.copy()
    me.name = ob.name + "_Outline"
    me.materials.clear()
    ink = bpy.data.materials.get("Outline") or bpy.data.materials.new("Outline")
    me.materials.append(ink)
    for poly in me.polygons:
        poly.material_index = 0
        poly.use_smooth = True
    for e in me.edges:
        e.use_edge_sharp = False
    for attr in ("sharp_edge", "sharp_face"):
        if attr in me.attributes:
            me.attributes.remove(me.attributes[attr])
    out = bpy.data.objects.new(ob.name + "_Outline", me)
    bpy.context.scene.collection.objects.link(out)
    out.hide_render = True          # В снимках Blender контур не нужен — его рисует Unity
    return out


outlines = [make_outline(o) for o in objs]
stats = {o.name: len(o.data.polygons) for o in objs}
print("FACES", stats, "TOTAL", sum(stats.values()))

# --- Экспорт ---------------------------------------------------------------------------------------
bpy.ops.object.select_all(action="DESELECT")
for o in objs + outlines:
    o.select_set(True)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "StumpShell.fbx"), use_selection=True, object_types={"MESH"},
                         mesh_smooth_type="FACE", apply_scale_options="FBX_SCALE_ALL", path_mode="STRIP", bake_space_transform=True)

# --- Снимки для сравнения с артом ----------------------------------------------------------------------
scene = bpy.context.scene
try:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
except TypeError:
    scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
world = bpy.data.worlds.new("W"); scene.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.32, 0.42, 0.42, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
ground = bpy.data.meshes.new("Ground")
ground.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)])
gm = bpy.data.materials.new("G"); gm.use_nodes = True
gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.28, 0.34, 0.16, 1)
ground.materials.append(gm)
scene.collection.objects.link(bpy.data.objects.new("Ground", ground))
sun = bpy.data.lights.new("Sun", "SUN"); sun.energy = 3.2; sun.angle = math.radians(8)
so = bpy.data.objects.new("Sun", sun); so.rotation_euler = (math.radians(50), 0, math.radians(-35)); scene.collection.objects.link(so)
cam = bpy.data.cameras.new("Cam"); cam.lens_unit = "FOV"; cam.angle_y = math.radians(35); cam.sensor_fit = "VERTICAL"
co = bpy.data.objects.new("Cam", cam); scene.collection.objects.link(co); scene.camera = co


def shot(name, yaw_deg, pitch_deg, dist, target):
    # Камера игры смотрит на северо-восток (yaw 45°) под 38°
    fwd = Vector((math.sin(rad(yaw_deg)) * math.cos(rad(pitch_deg)), math.cos(rad(yaw_deg)) * math.cos(rad(pitch_deg)), -math.sin(rad(pitch_deg))))
    co.location = target - fwd * dist
    co.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)


shot("check_stump_game.png", 45, 38, 30, Vector((0, 0, 3)))
shot("check_stump_side.png", 45, 18, 26, Vector((0, 0, 3.5)))
shot("check_stump_back.png", 225, 30, 28, Vector((0, 0, 3.5)))
print("DONE")
