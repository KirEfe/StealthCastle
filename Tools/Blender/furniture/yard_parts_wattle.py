"""Общие детали двора (плетень, калитка, колодец): кривые столбы-кругляки, прутья, вплетённые змейкой между стойками,
листья. Пишут в общий bmesh (как L.add_cube / furn_shapes.tube) и возвращают созданные вершины. furn_lib не трогаем.

Плетение: прут проходит у стойки k то спереди, то сзади (знак чередуется по стойкам и по рядам); между стойками —
плавный переход по косинусу, у самой стойки касательная вдоль X. Поэтому модули плетня, поставленные в ряд,
стыкуются концами прутьев без излома: прут кончается у «соседнего» столба с той же стороны, где начинается прут соседа.
"""
import math
import random

import bmesh
from mathutils import Vector, noise

import furn_shapes as S


def log_post(bm, x, y, r, h, z0=0.0, seg=8, rings=4, tilt=0.08, tilt_dir=0.0, jitter=0.08, lean=(0.0, 0.0),
             taper=0.9, seed=0, mi=0, crack=0.25):
    """Столб-кругляк: неровное сечение (шум по углу), лёгкий наклон lean (м на всю высоту), косой срез верха
    (tilt — перепад среза в долях радиуса, tilt_dir — направление уклона, рад) и трещина-ямка в середине среза.
    Развёртка: u — по окружности (м), v — по высоте (м): волокна текстуры идут вдоль столба."""
    rnd = random.Random(seed)
    uvl = S.uv_layer(bm)
    wob = [1.0 + rnd.uniform(-jitter, jitter) for _ in range(seg)]
    wob = [(wob[i - 1] + 2 * wob[i] + wob[(i + 1) % seg]) / 4 for i in range(seg)]
    rows, zs = [], []
    for k in range(rings + 1):
        t = k / rings
        z = z0 + h * t
        rr = r * (1 + (taper - 1) * t)
        cx, cy = x + lean[0] * t, y + lean[1] * t
        row = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            zz = z
            if k == rings:      # косой срез
                zz += r * tilt * math.cos(a - tilt_dir)
            row.append(bm.verts.new((cx + math.cos(a) * rr * wob[j], cy + math.sin(a) * rr * wob[j], zz)))
        rows.append(row)
        zs.append(z)
    faces = []
    circ = 2 * math.pi * r
    for i in range(rings):
        for j in range(seg):
            j1 = (j + 1) % seg
            f = bm.faces.new((rows[i][j], rows[i][j1], rows[i + 1][j1], rows[i + 1][j]))
            f.material_index = mi
            for lp, (uu, vv) in zip(f.loops, ((j, zs[i]), (j + 1, zs[i]), (j + 1, zs[i + 1]), (j, zs[i + 1]))):
                lp[uvl].uv = (circ * uu / seg + seed * 0.37, vv)
            faces.append(f)
    # верх: веер к центру, центр чуть ниже — трещина/выщербина среза
    top = rows[-1]
    c = sum((v.co for v in top), Vector()) / seg
    c.z -= r * crack * 0.3
    cv = bm.verts.new(c)
    for j in range(seg):
        f = bm.faces.new((top[j], top[(j + 1) % seg], cv))
        f.material_index = mi
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.x * 2, lp.vert.co.y * 2)
        faces.append(f)
    bot = rows[0]
    f = bm.faces.new(list(reversed(bot)))
    f.material_index = mi
    faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return [v for row in rows for v in row] + [cv]


def square_post(bm, x, y, w, d, h, z0=0.0, jitter=0.006, seed=0, mi=0, cuts=3):
    """Тёсаная стойка (брус) с лёгкой кривизной граней: куб, разрезанный по высоте, с шумом."""
    rnd = random.Random(seed)
    uvl = S.uv_layer(bm)
    rows = []
    for k in range(cuts + 1):
        z = z0 + h * k / cuts
        ox, oy = rnd.uniform(-jitter, jitter), rnd.uniform(-jitter, jitter)
        row = [bm.verts.new((x + ox + sx * w / 2 * (1 + rnd.uniform(-0.04, 0.04)), y + oy + sy * d / 2, z))
               for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        rows.append(row)
    faces = []
    for i in range(cuts):
        for j in range(4):
            j1 = (j + 1) % 4
            f = bm.faces.new((rows[i][j], rows[i][j1], rows[i + 1][j1], rows[i + 1][j]))
            f.material_index = mi
            off = (0, w, w + d, 2 * w + d)[j]
            ln = w if j % 2 == 0 else d
            for lp, (uu, vv) in zip(f.loops, ((off, i), (off + ln, i), (off + ln, i + 1), (off, i + 1))):
                lp[uvl].uv = (uu + seed * 0.31, z0 + h * vv / cuts)
            faces.append(f)
    for row in (list(reversed(rows[0])), rows[-1]):
        f = bm.faces.new(row)
        f.material_index = mi
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.x, lp.vert.co.y)
        faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return [v for row in rows for v in row]


def weave_y(x, uprights, sign0, r_rod, gap=0.003):
    """Смещение прута по Y у координаты x. uprights — [(x, y, r), ...] по возрастанию x; у стойки k прут
    касается её с той стороны, что sign0·(−1)^k. Между стойками — переход по косинусу (касательная у стойки вдоль X)."""
    n = len(uprights)

    def at(k):
        ux, uy, ur = uprights[k]
        s = sign0 * (1 if k % 2 == 0 else -1)
        return ux, uy + s * (ur + r_rod + gap)
    if x <= uprights[0][0]:
        return at(0)[1]
    if x >= uprights[-1][0]:
        return at(n - 1)[1]
    for k in range(n - 1):
        x0, y0 = at(k)
        x1, y1 = at(k + 1)
        if x0 <= x <= x1:
            t = (x - x0) / (x1 - x0)
            c = 0.5 * (1 - math.cos(math.pi * t))
            return y0 + (y1 - y0) * c
    return at(n - 1)[1]


def weave_rod_points(uprights, z, x0, x1, sign0, r_rod, step=0.09, zfun=None):
    """Точки прута от x0 до x1: обязательно проходят через каждую стойку (там Y экстремален) и середины пролётов."""
    xs = {x0, x1}
    for ux, _, _ in uprights:
        if x0 < ux < x1:
            xs.add(ux)
    xs = sorted(xs)
    pts = []
    for a, b in zip(xs[:-1], xs[1:]):
        n = max(2, int(math.ceil((b - a) / step)))
        for i in range(n):
            pts.append(a + (b - a) * i / n)
    pts.append(xs[-1])
    out = []
    for x in pts:
        zz = zfun(x) if zfun else z
        out.append(Vector((x, weave_y(x, uprights, sign0, r_rod), zz)))
    return out


def periodic_wave(period, x_start, terms, seed):
    """Плавная неровность прута по высоте, периодическая по длине модуля (стык с соседним модулем без ступеньки).
    terms — [(амплитуда, гармоника), ...]."""
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 2 * math.pi) for _ in terms]

    def f(x):
        u = (x - x_start) / period
        return sum(a * math.sin(2 * math.pi * k * u + p) for (a, k), p in zip(terms, ph))
    return f


def rod(bm, pts, r, sides=5, mi=0, cap=True):
    """Прут-трубка постоянной толщины (на стыке модулей торцы совпадают)."""
    return S.tube(bm, pts, r, sides=sides, mi=mi, cap=cap)


def leaf(bm, center, length, width, yaw=0.0, pitch=0.0, roll=0.0, mi=0, thick=0.006):
    """Лист: плоская капля-ромб из 6 вершин по контуру (вдоль локальной X), чуть выгнут."""
    from mathutils import Matrix
    m = Matrix.Translation(Vector(center)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(pitch, 4, 'Y') @ Matrix.Rotation(roll, 4, 'X')
    prof = [(0.0, 0.0), (0.3, 0.42), (0.7, 0.36), (1.0, 0.0), (0.7, -0.36), (0.3, -0.42)]
    top, bot = [], []
    for u, v in prof:
        bend = -0.12 * length * (u - 0.5) ** 2 * 4 + 0.12 * length
        p = Vector((u * length, v * width, bend * 0.3))
        top.append(bm.verts.new(m @ (p + Vector((0, 0, thick / 2)))))
        bot.append(bm.verts.new(m @ (p - Vector((0, 0, thick / 2)))))
    faces = [bm.faces.new(top), bm.faces.new(list(reversed(bot)))]
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        faces.append(bm.faces.new((top[i], bot[i], bot[j], top[j])))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return top + bot


def noisy(vs, amp, freq=3.0, seed=0):
    off = Vector((seed * 1.7, seed * 4.1, seed * 2.9))
    for v in vs:
        d = noise.noise_vector(v.co * freq + off)
        v.co += d * amp
