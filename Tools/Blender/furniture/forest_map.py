"""Карта леса на стене. Концепта нет — по описанию. В Unity — «ForestMap».

Старый пергамент (выделанная шкура) с загнутыми углами, натянут шнуровкой в рамке из кривых палок,
палки на углах связаны бечёвкой крест-накрест; сверху — шнур на деревянном колышке в стене.
Карта нарисована в текстуру (numpy): лес значками деревьев, извилистая река с озером, холмы, отметка дома-пня,
красный пунктир маршрута и красные кресты. Настенный предмет: спина у стены (y = 0, +Y), лицо смотрит в −Y,
начало координат — центр спины. Все размеры — в P.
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
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

importlib.reload(L)
importlib.reload(A)
importlib.reload(S)
importlib.reload(H)

P = dict(
    W=1.4, Hh=1.1, sheet_y=-0.048, sheet_t=0.006,   # пергамент: ширина, высота, плоскость, толщина
    nu=24, nv=18,                                   # сетка пергамента
    curl=(0.30, 0.11),                              # загиб углов: радиус зоны, вынос к зрителю
    edge_wave=0.018,                                # неровный край шкуры
    gap=0.05,                                       # от края пергамента до палки (шнуровка)
    stick_r=0.026, stick_over=0.11,                 # палки: радиус, выход концов за перекрестье
    laces=(5, 4),                                   # шнурков на длинной и короткой стороне
    peg_z=0.88,
    tex=1024, seed=12,
    ink=0.05, ink_fine=0.012,
    version="v2",
)
COL = dict(
    parch=(0.89, 0.79, 0.58), parch_edge=(0.62, 0.45, 0.27), stain=(0.70, 0.55, 0.35),
    ink=(0.30, 0.20, 0.12), tree=(0.40, 0.50, 0.28), tree2=(0.52, 0.58, 0.30), trunk=(0.42, 0.28, 0.16),
    river=(0.38, 0.58, 0.64), river_dark=(0.22, 0.36, 0.42), hill=(0.66, 0.52, 0.32),
    red=(0.74, 0.16, 0.12), stump=(0.58, 0.38, 0.20), roof=(0.38, 0.52, 0.48),
    stick=(0.56, 0.38, 0.22), twine=(0.78, 0.69, 0.52), peg=(0.66, 0.44, 0.22),
)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/forest_map"


# ---------------------------------------------------------------- пергамент
def sheet_point(u, v):
    """Точка пергамента (метры) по параметрам u, v ∈ [0, 1]: неровный край, загнутые к зрителю углы."""
    W, Hh = P['W'], P['Hh']
    ew = P['edge_wave']
    x = (u - 0.5) * W
    z = (v - 0.5) * Hh
    # неровный край шкуры: волна по краю, затухает к середине
    x += ew * (math.sin(v * 11 + 0.4) * (2 * u - 1) ** 5 + 0.6 * math.sin(v * 23 + 2.0) * (2 * u - 1) ** 9)
    z += ew * (math.sin(u * 9 + 1.3) * (2 * v - 1) ** 5 + 0.6 * math.sin(u * 19 + 0.5) * (2 * v - 1) ** 9)
    y = P['sheet_y']
    rr, out = P['curl']
    for cx, cz, k in ((-W / 2, Hh / 2, 1.0), (W / 2, Hh / 2, 0.7), (-W / 2, -Hh / 2, 0.8), (W / 2, -Hh / 2, 1.1)):
        d = math.hypot(x - cx, z - cz)
        t = max(0.0, 1 - d / rr) * k
        if t > 0:
            y -= out * t * t
            x -= (x - cx) * 0.22 * t * t                # угол заворачивается — край подтягивается
            z -= (z - cz) * 0.22 * t * t
    # между шнурками край чуть провисает к зрителю
    y -= 0.008 * max(abs(2 * u - 1), abs(2 * v - 1)) ** 6
    return Vector((x, y, z))


def build_sheet(bm, nu, nv, thick, mi=0):
    """Пергамент с развёрткой: UV = (x / W + ½, z / W + ½) — квадратный холст без растяжения."""
    uvl = S.uv_layer(bm)
    W = P['W']
    grid_f, grid_b, uvs = [], [], []
    for j in range(nv + 1):
        rf, rb, ru = [], [], []
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            p = sheet_point(u, v)
            du = sheet_point(min(u + 0.01, 1), v) - sheet_point(max(u - 0.01, 0), v)
            dv = sheet_point(u, min(v + 0.01, 1)) - sheet_point(u, max(v - 0.01, 0))
            n = dv.cross(du).normalized()             # к зрителю (−Y)
            if n.y > 0:
                n = -n
            rf.append(bm.verts.new(p + n * thick / 2))
            rb.append(bm.verts.new(p - n * thick / 2))
            ru.append(((u - 0.5) + 0.5, (v - 0.5) * P['Hh'] / W + 0.5))
        grid_f.append(rf)
        grid_b.append(rb)
        uvs.append(ru)
    faces = []

    def F(vs, uv):
        f = bm.faces.new(vs)
        f.material_index = mi
        f.smooth = True
        for lp, t in zip(f.loops, uv):
            lp[uvl].uv = t
        faces.append(f)
    for j in range(nv):
        for i in range(nu):
            q = (uvs[j][i], uvs[j][i + 1], uvs[j + 1][i + 1], uvs[j + 1][i])
            F((grid_f[j][i], grid_f[j][i + 1], grid_f[j + 1][i + 1], grid_f[j + 1][i]), q)
            F((grid_b[j][i], grid_b[j + 1][i], grid_b[j + 1][i + 1], grid_b[j][i + 1]), (q[0], q[3], q[2], q[1]))
    ring = [(0, i) for i in range(nu)] + [(j, nu) for j in range(nv)] + [(nv, i) for i in range(nu, 0, -1)] + [(j, 0) for j in range(nv, 0, -1)]
    for k in range(len(ring)):
        (j0, i0), (j1, i1) = ring[k], ring[(k + 1) % len(ring)]
        F((grid_f[j0][i0], grid_b[j0][i0], grid_b[j1][i1], grid_f[j1][i1]), (uvs[j0][i0], uvs[j0][i0], uvs[j1][i1], uvs[j1][i1]))
    bmesh.ops.recalc_face_normals(bm, faces=faces)


# ---------------------------------------------------------------- рисунок карты
def map_image(holes):
    """Карта: координаты рисования — метры пергамента (x, z), перевод в uv того же масштаба, что у развёртки."""
    rnd = random.Random(P['seed'])
    W, Hh = P['W'], P['Hh']
    n = P['tex']
    cv = H.Canvas(n, COL['parch'], alpha=1.0)

    def uv(x, z):
        return (x / W + 0.5, z / W + 0.5)

    def m(d):                                        # метры → доли холста
        return d / W
    cv.mottle(0.10, 6, seed=5)
    cv.mottle(0.05, 30, seed=6)
    # пятна и потёртости
    for _ in range(9):
        cv.disc(uv(rnd.uniform(-0.6, 0.6), rnd.uniform(-0.45, 0.45)), m(rnd.uniform(0.04, 0.12)), COL['stain'], alpha=0.12)
    # тёмный обожжённый край: по расстоянию до края листа
    ex = np.abs(cv.U - 0.5) * W
    ez = np.abs(cv.V - 0.5) * W
    d = np.minimum(W / 2 - ex, Hh / 2 - ez)
    k = np.clip(1 - d / 0.09, 0, 1) ** 1.6 * 0.75
    cv._blend(k, COL['parch_edge'])
    # рамка-кайма от руки
    b = 0.055
    frame = [(-W / 2 + b, -Hh / 2 + b), (W / 2 - b, -Hh / 2 + b), (W / 2 - b, Hh / 2 - b), (-W / 2 + b, Hh / 2 - b)]
    cv.stroke([uv(*p) for p in frame + [frame[0]]], m(0.004), COL['ink'], alpha=0.8)

    # --- река: из верхнего левого угла через середину к озеру справа внизу ---
    river = []
    for i in range(40):
        t = i / 39
        x = -0.62 + 1.0 * t
        z = 0.42 - 0.72 * t + 0.11 * math.sin(t * 9.0) + 0.04 * math.sin(t * 21)
        river.append((x, z))
    lake_c = (0.42, -0.33)
    cv.stroke([uv(*p) for p in river], (m(0.012), m(0.024)), COL['river_dark'])
    cv.stroke([uv(*p) for p in river], (m(0.007), m(0.017)), COL['river'])
    lake = [(lake_c[0] + 0.12 * math.cos(a) + 0.015 * math.sin(3 * a), lake_c[1] + 0.07 * math.sin(a) + 0.01 * math.cos(4 * a))
            for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
    cv.poly([uv(*p) for p in lake], COL['river'], line=COL['river_dark'], line_w=m(0.008))
    for k_ in range(3):                               # рябь на озере
        y_ = lake_c[1] - 0.025 + 0.025 * k_
        cv.stroke([uv(lake_c[0] - 0.06 + 0.02 * k_, y_), uv(lake_c[0] + 0.0 + 0.02 * k_, y_ + 0.004)], m(0.002), COL['river_dark'], alpha=0.6)

    def near_river(x, z, r):
        return any(math.hypot(x - px, z - pz) < r for px, pz in river) or \
            (abs(x - lake_c[0]) < 0.12 + r and abs(z - lake_c[1]) < 0.08 + r)

    # --- холмы в правом верхнем углу ---
    hills = [(0.32, 0.30, 0.09), (0.44, 0.33, 0.07), (0.52, 0.26, 0.08), (0.40, 0.22, 0.06)]
    for hx, hz, s in hills:
        cv.poly([uv(hx - s, hz), uv(hx - s * 0.2, hz + s * 0.9), uv(hx + s * 0.1, hz + s * 0.75), uv(hx + s, hz)], COL['hill'],
                line=COL['ink'], line_w=m(0.004))
        cv.stroke([uv(hx - s * 0.2, hz + s * 0.9), uv(hx + s * 0.15, hz + 0.01)], m(0.002), COL['ink'], alpha=0.5)

    # --- дом-пень: отметка на поляне ---
    house = (0.05, -0.08)
    hxc, hzc = house
    cv.disc(uv(hxc, hzc + 0.02), m(0.095), (0.93, 0.86, 0.66), alpha=0.9)
    cv.poly([uv(hxc - 0.045, hzc - 0.03), uv(hxc + 0.045, hzc - 0.03), uv(hxc + 0.035, hzc + 0.04), uv(hxc - 0.035, hzc + 0.04)],
            COL['stump'], line=COL['ink'], line_w=m(0.005))
    for sx in (-1, 1):                                # корни
        cv.stroke([uv(hxc + sx * 0.04, hzc - 0.025), uv(hxc + sx * 0.07, hzc - 0.045)], m(0.006), COL['ink'])
    cv.poly([uv(hxc - 0.055, hzc + 0.035), uv(hxc + 0.055, hzc + 0.035), uv(hxc, hzc + 0.085)], COL['roof'], line=COL['ink'],
            line_w=m(0.005))
    cv.poly([uv(hxc - 0.012, hzc - 0.03), uv(hxc + 0.012, hzc - 0.03), uv(hxc + 0.012, hzc + 0.005), uv(hxc - 0.012, hzc + 0.005)],
            COL['ink'])
    cv.ring(uv(hxc, hzc + 0.02), m(0.095), m(0.007), COL['red'], alpha=0.9)

    # --- лес: значки деревьев (ели и круглые), не на реке и не у дома ---
    trees = []
    tries = 0
    groves = [(-0.42, 0.05, 0.2), (-0.15, 0.30, 0.17), (0.22, -0.28, 0.2), (0.30, 0.02, 0.15), (-0.45, -0.30, 0.13),
              (0.08, 0.34, 0.1), (-0.02, -0.38, 0.1), (0.53, 0.0, 0.1)]
    while len(trees) < 90 and tries < 8000:
        tries += 1
        x, z = rnd.uniform(-0.6, 0.6), rnd.uniform(-0.44, 0.40)
        dens = sum(math.exp(-((x - gx) ** 2 + (z - gz) ** 2) / (gr * gr)) for gx, gz, gr in groves)
        if rnd.random() > dens * 1.3:                 # лес — рощами, между ними поляны
            continue
        if near_river(x, z, 0.05) or math.hypot(x - hxc, z - hzc - 0.02) < 0.14:
            continue
        if any(abs(x - hx) < s + 0.02 and hz - 0.03 < z < hz + s for hx, hz, s in hills):
            continue
        if any(math.hypot(x - tx, z - tz) < 0.06 for tx, tz, _ in trees):
            continue
        if x > 0.45 and z < -0.3:                     # место под розу ветров
            continue
        trees.append((x, z, rnd.random()))
    for x, z, r in sorted(trees, key=lambda t: -t[1]):
        s = 0.04 + 0.012 * r
        if r < 0.65:                                  # ель: два яруса
            cv.stroke([uv(x, z - s * 0.6), uv(x, z - s * 0.2)], m(0.004), COL['trunk'])
            cv.poly([uv(x - s * 0.6, z - s * 0.25), uv(x + s * 0.6, z - s * 0.25), uv(x, z + s * 0.5)], COL['tree'], line=COL['ink'],
                    line_w=m(0.0045))
            cv.poly([uv(x - s * 0.45, z + s * 0.2), uv(x + s * 0.45, z + s * 0.2), uv(x, z + s * 1.0)], COL['tree'], line=COL['ink'],
                    line_w=m(0.0035))
        else:                                         # лиственное: крона-кружок
            cv.stroke([uv(x, z - s * 0.6), uv(x, z)], m(0.004), COL['trunk'])
            cv.disc(uv(x, z + s * 0.25), m(s * 0.5), COL['ink'])
            cv.disc(uv(x, z + s * 0.25), m(s * 0.5 - 0.0035), COL['tree2'])

    # --- маршрут: красный пунктир от дома к крестам ---
    def dashed(pts, w):
        tot = []
        for i in range(len(pts) - 1):
            (ax, az), (bx, bz) = pts[i], pts[i + 1]
            ln = math.hypot(bx - ax, bz - az)
            k_ = max(1, int(ln / 0.01))
            tot += [(ax + (bx - ax) * j / k_, az + (bz - az) * j / k_) for j in range(k_)]
        dash = []
        for i, p in enumerate(tot):
            if (i // 3) % 2 == 0:
                dash.append(p)
            elif dash:
                if len(dash) > 1:
                    cv.stroke([uv(*q) for q in dash], m(w), COL['red'])
                dash = []
        if len(dash) > 1:
            cv.stroke([uv(*q) for q in dash], m(w), COL['red'])
    crosses = [(-0.46, 0.22), (0.36, 0.14), (-0.30, -0.33)]
    dashed([(hxc - 0.06, hzc + 0.04), (-0.12, 0.06), (-0.28, 0.18), crosses[0]], 0.006)
    dashed([(hxc + 0.07, hzc + 0.05), (0.18, 0.06), (0.30, 0.10), crosses[1]], 0.006)
    dashed([(hxc - 0.05, hzc - 0.04), (-0.12, -0.20), (-0.22, -0.30), crosses[2]], 0.006)
    for cx, cz in crosses:
        cv.disc(uv(cx, cz), m(0.04), (0.93, 0.86, 0.66), alpha=0.8)
        for sx in (-1, 1):
            cv.stroke([uv(cx - 0.028, cz - 0.028 * sx), uv(cx + 0.028, cz + 0.028 * sx)], m(0.009), COL['red'])

    # --- роза ветров в правом нижнем углу ---
    rc = (0.55, -0.40)
    for k_ in range(4):
        a = math.pi / 2 * k_ + math.pi / 2
        tip = (rc[0] + math.cos(a) * 0.065, rc[1] + math.sin(a) * 0.065)
        l_ = (rc[0] + math.cos(a + math.pi / 4) * 0.018, rc[1] + math.sin(a + math.pi / 4) * 0.018)
        r_ = (rc[0] + math.cos(a - math.pi / 4) * 0.018, rc[1] + math.sin(a - math.pi / 4) * 0.018)
        cv.poly([uv(*rc), uv(*l_), uv(*tip)], COL['ink'])
        cv.poly([uv(*rc), uv(*tip), uv(*r_)], COL['red'] if k_ == 0 else COL['hill'], line=COL['ink'], line_w=m(0.003))
    cv.ring(uv(*rc), m(0.035), m(0.003), COL['ink'])

    # дырочки под шнурки
    for x, z in holes:
        cv.disc(uv(x, z), m(0.009), COL['ink'], alpha=0.9)
    return cv.image("FM_Map")


# ---------------------------------------------------------------- рамка и шнуровка
def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("ForestMap")
    col = sc.collection
    W, Hh = P['W'], P['Hh']
    g, sr = P['gap'], P['stick_r']
    xs = W / 2 + g + sr                    # оси вертикальных палок
    zs = Hh / 2 + g + sr                   # оси горизонтальных палок
    yv = -sr - 0.008                       # вертикальные — у стены (с запасом на кривизну)
    yh = -sr - 2 * sr * 0.92               # горизонтальные — поверх
    m_stick = L.material("FM_Stick", COL['stick'], tex="T_bark_stump.jpg", tex_mix=0.5)
    m_twine = L.material("FM_Twine", COL['twine'])
    m_peg = L.material("FM_Peg", COL['peg'], tex="T_wood_beam.jpg", tex_mix=0.5)

    # --- точки шнуровки: на пергаменте у края (u, v) и на палке ---
    laces = []
    nl, ns = P['laces']
    for i in range(nl):
        u = (i + 0.5) / nl
        for v, sz in ((0.035, -1), (0.965, 1)):
            laces.append(((u, v), 'h', sz))
    for j in range(ns):
        v = (j + 0.5) / ns
        for u, sx in ((0.03, -1), (0.97, 1)):
            laces.append(((u, v), 'v', sx))
    holes = []
    for (u, v), _, _ in laces:
        p = sheet_point(u, v)
        holes.append((p.x, p.z))
    m_parch = H.decal_material("FM_Parchment", COL['parch'], map_image(holes), (0, 0, 1, 1), rough=0.9)

    bm = bmesh.new()
    build_sheet(bm, P['nu'], P['nv'], P['sheet_t'])
    L.new_object(col, "Parchment", bm, [m_parch])

    # --- кривые палки ---
    bm = bmesh.new()
    over = P['stick_over']
    for sx in (-1, 1):
        ctrl = [(sx * xs + rnd.uniform(-0.01, 0.01), yv, -zs - over - 0.02), (sx * (xs + 0.012), yv, -zs * 0.3),
                (sx * (xs - 0.01), yv, zs * 0.4), (sx * xs + rnd.uniform(-0.01, 0.01), yv, zs + over)]
        S.branch(bm, ctrl, sr * 1.05, sr * 0.9, sides=7, step=0.08, wobble=0.006, seed=3 + sx)
    for sz in (-1, 1):
        ctrl = [(-xs - over - 0.03, yh, sz * zs + rnd.uniform(-0.01, 0.01)), (-xs * 0.3, yh, sz * (zs - 0.012)),
                (xs * 0.45, yh, sz * (zs + 0.01)), (xs + over, yh, sz * zs + rnd.uniform(-0.01, 0.01))]
        S.branch(bm, ctrl, sr * 0.95, sr * 1.05, sides=7, step=0.08, wobble=0.006, seed=7 + sz)
    sticks = L.new_object(col, "Sticks", bm, [m_stick])

    # --- шнуровка: от дырочки к палке и петля вокруг палки ---
    bm = bmesh.new()
    for ((u, v), kind, s), (hx, hz) in zip(laces, holes):
        p = sheet_point(u, v) + Vector((0, -P['sheet_t'] / 2 - 0.002, 0))
        if kind == 'h':
            c = Vector((hx, yh, s * zs))
            A.add_tube(bm, [p, p + Vector((0, -0.006, s * 0.02)), c + Vector((0, -sr - 0.004, -s * sr * 0.6))], 0.0035, ring=4)
            L.add_torus(bm, sr + 0.004, 0.0035, tuple(c), seg=8, ring=4, matrix=L.rot_matrix(ry=math.pi / 2, rz=0.25 * s))
        else:
            c = Vector((s * xs, yv, hz))
            A.add_tube(bm, [p, p + Vector((s * 0.02, -0.006, 0)), c + Vector((-s * sr * 0.6, -sr - 0.004, 0))], 0.0035, ring=4)
            L.add_torus(bm, sr + 0.004, 0.0035, tuple(c), seg=8, ring=4, matrix=L.rot_matrix(rx=0.25 * s))
    # --- углы: обмотка крест-накрест вокруг обеих палок ---
    yc = (yv + yh) / 2
    for sx in (-1, 1):
        for sz in (-1, 1):
            c = Vector((sx * xs, yc, sz * zs))
            for diag in (1, -1):
                d = Vector((1, 0, diag)).normalized()
                nrm = d.cross(Vector((0, 1, 0)))
                for k in range(2):
                    off = nrm * (k - 0.5) * 0.012
                    mt = Matrix((d * 0.75, Vector((0, 0.82, 0)), nrm)).transposed().to_4x4()
                    mt.translation = c + off
                    L.add_torus(bm, 0.058, 0.0048, (0, 0, 0), seg=10, ring=4, matrix=mt)
    # --- шнур подвеса к колышку ---
    peg = Vector((0, -0.03, P['peg_z']))
    for sx in (-1, 1):
        a = Vector((sx * 0.5, yh, zs + sr * 0.6))
        A.add_tube(bm, [a, (a + peg) / 2 + Vector((0, -0.004, -0.01)), peg + Vector((sx * 0.008, -0.012, 0.008))], 0.004, ring=4)
        L.add_torus(bm, sr + 0.004, 0.004, tuple(Vector((sx * 0.5, yh, zs))), seg=10, ring=4, matrix=L.rot_matrix(ry=math.pi / 2))
    L.new_object(col, "Twine", bm, [m_twine])

    bm = bmesh.new()                          # колышек в стене
    L.add_cyl(bm, 0.014, 0.017, 0.07, (0, 0, 0), seg=8, matrix=L.rot_matrix(rx=math.pi / 2, loc=(0, -0.035, P['peg_z'])))
    L.add_cyl(bm, 0.024, 0.024, 0.016, (0, 0, 0), seg=10, matrix=L.rot_matrix(rx=math.pi / 2, loc=(0, -0.07, P['peg_z'])))
    L.new_object(col, "Peg", bm, [m_peg])
    return sc


sc = build()
H.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
A.preview_ao(sc)
result = L.finish(sc, "ForestMap", P, (), CONCEPT_DIR, target=(0, 0, 0.06), dist=3.0, views=(-20, 16), height=0.3,
                  version=P['version'], export=EXPORT, meta={"collider": "none", "sockets": {}})
print("RESULT", result)
