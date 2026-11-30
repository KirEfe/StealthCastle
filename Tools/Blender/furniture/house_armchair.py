"""Кресло-«ушастик» старого дома (концепт: ArtSource/Generated/Props/armchair/concept.jpg). Замена Armchair_Hunyuan.

v8+: мягкий корпус — ОДНО тело: профиль-сечение протянут по U-кривой в плане (спинка → угол → боковина-подлокотник).
Высота сечения меняется вдоль кривой: спинка с аркой → «ухо» → плавный спуск к валику подлокотника. На боковине сечение
несёт валик (выпуклость наружу и внутрь у верха подлокотника), над ним — более тонкое «ухо», чуть разведённое наружу.
Строго симметрично по X: кольца правой половины, левая — их зеркало. Спереди подлокотник закрыт мягким торцом
с «улиткой» (диск + спираль). Сиденье — подушка-короб с выпуклым передом, под ней юбка-основание, ножки-«булки».
Плед (мягкая ткань) перекинут через правый подлокотник (+X), свисает складками, с бахромой. Все размеры — в P.
Контур: толстый — только спрятанное ядро Core (тот же профиль, утоплен на core_inset), всё видимое — тонкий.
"""
import importlib
import math
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
from mathutils import Vector  # noqa: E402
import house_parts_seating as H  # noqa: E402

importlib.reload(L)
importlib.reload(S)
importlib.reload(H)

P = dict(
    leg_h=0.11,                                   # высота ножек = низ обивки
    leg_xy=((0.33, -0.35), (0.30, 0.31)),         # ножки (правые): перед, зад (x, y)
    leg=(0.058, 0.088, 0.03, 0.018),              # брусок: сечение внизу / вверху, заход в корпус, развал наружу
    # --- U-кривая корпуса в плане (средняя линия сечения) ---
    x_side=0.335,                                 # средняя линия боковины по X
    y_back=0.27,                                  # средняя линия спинки по Y
    y_front=-0.42,                                # передний край боковины (до мягкого торца)
    r_corner=0.13,                                # скругление угла спинка/боковина в плане
    n_back=3, n_corner=4, n_side=9,              # кольца: спинка (половина), угол, боковина
    # --- высоты ---
    back_h=1.10, back_arch=0.13,                  # верх спинки в середине, насколько ниже к углам (арка)
    wing_h=1.02, notch=0.03,                      # верх «уха», ложбинка между спинкой и ухом
    arm_h=0.61,                                  # верх валика подлокотника
    wing_y=(-0.08, 0.0), wing_p=3.0,             # перед «уха»: от y1 (полная высота) скруглённым углом вниз к y0
    wing_tail=(0.07, 0.10),                       # мягкий переход «уха» в валик: высота у y0, длина вперёд
    # --- толщины сечения ---
    back_t=0.18,                                  # толщина спинки
    arm_out=0.06, arm_in=0.08,                    # боковина: от средней линии наружу / внутрь
    wing_t=0.10, wing_out=0.0,                    # «ухо»: толщина, наружная сторона (от средней линии) — над внутренней частью валика
    roll_out=0.05, roll_in=0.028, roll_under_wing=0.8,   # под «ухом» валик почти сходит на нет (без вогнутого уступа)                # валик: выпуклость наружу / внутрь у верха подлокотника
    bulge_back=0.03, bulge_side=0.014, bulge_wing=0.012,   # «подушечность» — вспучивание середин панелей
    bot_r=0.025,                                  # скругление низа корпуса
    tilt=0.13, tilt_z=0.5,                        # наклон спинки назад (м на м высоты выше tilt_z)
    flare=0.025, flare_z=(0.7, 1.05),            # «уши» разведены наружу к верху
    front_cap=((0.96, 0.985, 0.012), (0.86, 0.95, 0.024), (0.6, 0.86, 0.032)),   # мягкий торец: (ширина, высота, вынос)
    ring=(7, 6, 7),                               # точек в сечении: наружная сторона, верх, внутренняя сторона
    # --- улитка на торце подлокотника ---
    scroll_r=0.088, scroll_d=0.022, scroll_seg=18, spiral_pitch=0.028, spiral_w=0.006,   # спираль — краской
    # --- сиденье и юбка ---
    seat_z=(0.32, 0.45), seat_front=-0.435, seat_bulge=0.025,
    base_z=0.32, base_front=-0.42, base_bulge=0.015,
    # --- плед ---
    throw_y=(-0.40, -0.11), throw_t=0.022, throw_hang=0.22, throw_seat=(0.25, 0.1),   # уголок на сиденье: длина спереди / сзади
    fringe=0.045, fringe_n=11,                    # бахрома краской: высота полосы, число кисточек
    throw_folds=3, throw_fold_a=0.03, knit_cables=(-0.33, -0.11, 0.11, 0.33),
    core_ring=(4, 3, 4),                          # точек в сечении ядра
    core_wing=(0.09, 0.015),                      # ядро у «ушей»: перед отодвинут назад, доп. утопление
    core_inset=0.025,                             # скрытое ядро (толстый контур) — на столько внутри обивки
    ink=0.05, ink_fine=0.012,
)
FABRIC = (0.40, 0.33, 0.46)
FABRIC_DARK = (0.355, 0.29, 0.41)
FABRIC_SPOT = (0.375, 0.31, 0.435)
FABRIC_LINE = (0.24, 0.19, 0.29)
FRINGE_GAP = (0.50, 0.46, 0.44)
LEG = (0.36, 0.2, 0.12)
KNIT = (0.86, 0.81, 0.72)
KNIT_LINE = (0.64, 0.60, 0.54)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/armchair"
VERSION = "v16"


def sstep(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def clamp01(x):
    return min(max(x, 0.0), 1.0)


# ---------------------------------------------------------------- U-кривая и сечение
def path_len():
    xa = P['x_side'] - P['r_corner']
    return xa, math.pi / 2 * P['r_corner'], P['y_back'] - P['r_corner'] - P['y_front']


def path_at(s):
    """Точка средней линии (правая половина), s — метры от середины спинки. → (cx, cy, nx, ny, w): n — наружу, w — доля «боковины»."""
    LA, LB, LC = path_len()
    rc, xs, yb = P['r_corner'], P['x_side'], P['y_back']
    if s <= LA:
        return s, yb, 0.0, 1.0, 0.0
    if s <= LA + LB:
        th = math.pi / 2 - (s - LA) / rc
        return LA + rc * math.cos(th), yb - rc + rc * math.sin(th), math.cos(th), math.sin(th), sstep(0, 1, 1 - th / (math.pi / 2))
    return xs, yb - rc - (s - LA - LB), 1.0, 0.0, 1.0


def samples():
    LA, LB, LC = path_len()
    out = [LA * k / P['n_back'] for k in range(P['n_back'] + 1)]
    out += [LA + LB * k / P['n_corner'] for k in range(1, P['n_corner'] + 1)]
    side = [LC * k / P['n_side'] for k in range(1, P['n_side'] + 1)]
    y0, y1 = P['wing_y']                     # гуще колец у переда «уха»
    side += [P['y_back'] - P['r_corner'] - y for y in (y0 + 0.06, y0 + 0.035, y0 + 0.02, y0 + 0.008, y0 - 0.005, y0 - 0.025, y0 - 0.055)]
    side = sorted(side)
    keep = [side[0]]
    for v in side[1:]:
        if v - keep[-1] > 0.01:
            keep.append(v)
    keep[-1] = LC
    return out + [LA + LB + v for v in keep]


def side_top(y, p=None):
    """Верх боковины по глубине y: «ухо» почти отвесным передом, скруглённый верхний угол, мягкий переход в валик."""
    y0, y1 = P['wing_y']
    d = (y1 - y) / (y1 - y0)
    p = p or P['wing_p']
    f = (1 - clamp01(d) ** p) ** (1 / p) if d < 1 else 0.0
    th, tl = P['wing_tail']
    tail = th * (1 - clamp01((y0 - y) / tl)) ** 2 if y < y0 + 0.03 else th
    return P['arm_h'] + max((P['wing_h'] - P['arm_h']) * f, tail * (1 - sstep(0.4, 1.0, 1 - d)) if d > 0.4 else 0.0)


def section(s, inset=0.0):
    """Параметры сечения в точке s: функции наружной/внутренней стороны n(z), верх, низ."""
    cx, cy, nx, ny, w = path_at(s)
    xs = P['x_side']
    z_back = P['back_h'] - P['back_arch'] * (cx / xs) ** 2
    z_side = side_top(cy - P['core_wing'][0] * (inset > 0))   # ядро: перед «уха» отодвинут назад
    zt = lerp(z_back, z_side, w) - P['notch'] * 4 * w * (1 - w)
    za = P['arm_h']
    zb = P['leg_h']
    bt = P['back_t'] / 2
    ho = lerp(bt, P['arm_out'], w)
    hi_lo = lerp(bt, P['arm_in'], w)
    hi_hi = lerp(bt, P['wing_t'] - P['wing_out'], w)
    seat = P['seat_z'][1]
    wx = math.cos(math.pi / 2 * min(1.0, cx / xs))
    zt_sh = lerp(z_back, side_top(cy), w) - P['notch'] * 4 * w * (1 - w)
    wing_k = sstep(za + 0.06, za + 0.22, zt_sh)       # у низкого перехода в валик — без уступа; у ядра — как у обивки

    def ex(z):      # ядро у «ушей» утоплено глубже — его контур не проступает у кромки
        return P['core_wing'][1] * w * wing_k * sstep(za - 0.06, za + 0.06, z) if inset else 0.0

    def roll(z):
        return sstep(za - 0.22, za - 0.13, z) * (1 - sstep(za - 0.01, za + 0.08, z))

    def n_out(z):
        b = (1 - w) * 0.015 * math.sin(math.pi * clamp01((z - zb) / (zt - zb)))
        b += w * P['bulge_side'] * math.sin(math.pi * clamp01((z - zb) / (za - 0.14 - zb)))
        b -= w * wing_k * (P['arm_out'] - P['wing_out']) * sstep(za, za + 0.1, z)     # «ухо» — над внутренней частью валика
        return ho + w * w * P['roll_out'] * (1 - P['roll_under_wing'] * wing_k) * roll(z) + b - inset - ex(z)

    def n_in(z):
        h = lerp(hi_lo, lerp(hi_lo, hi_hi, wing_k), sstep(za, za + 0.08, z))
        b = (1 - w) * P['bulge_back'] * wx * math.sin(math.pi * clamp01((z - seat) / (zt - seat)))
        if zt > za + 0.1:
            b += w * P['bulge_wing'] * math.sin(math.pi * clamp01((z - za - 0.05) / (zt - za - 0.05)))
        return -(h + w * w * P['roll_in'] * roll(z) + b) + inset + ex(z)
    return dict(c=(cx, cy), n=(nx, ny), w=w, zt=zt - inset - (P['core_wing'][1] * w if inset else 0.0), zb=zb + inset,
                n_out=n_out, n_in=n_in)


def resample(pts, wfn, n):
    """Ломаную pts → n+1 точек (с концами) по взвешенной длине (wfn(p) — плотность)."""
    acc = [0.0]
    for i in range(1, len(pts)):
        d = math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
        acc.append(acc[-1] + d * wfn(pts[i]))
    out = []
    j = 0
    for k in range(n + 1):
        t = acc[-1] * k / n
        while j < len(acc) - 2 and acc[j + 1] < t:
            j += 1
        f = (t - acc[j]) / max(acc[j + 1] - acc[j], 1e-9)
        out.append((lerp(pts[j][0], pts[j + 1][0], f), lerp(pts[j][1], pts[j + 1][1], f)))
    return out


def contour(sec, counts):
    """Замкнутое сечение (n, z): низ → наружная сторона вверх → скруглённый верх → внутренняя сторона вниз."""
    n2, n3, n4 = counts
    zb, zt, fo, fi = sec['zb'], sec['zt'], sec['n_out'], sec['n_in']
    rb = P['bot_r']
    r = 0.07
    for _ in range(4):
        zc = zt - r
        r = (fo(zc) - fi(zc)) / 2
    zc = zt - r
    za = P['arm_h']

    def dens(p):                                   # гуще точек у валика
        return 1.0 + 2.0 * math.exp(-((p[1] - (za - 0.08)) / 0.09) ** 2)
    a, b = fi(zb), fo(zb)
    pts = [(fi(zb + rb), zb + rb), (a + rb * 0.29, zb + rb * 0.29), (a + rb, zb), (b - rb, zb), (b - rb * 0.29, zb + rb * 0.29)]
    # низ боковины — на одних и тех же высотах во всех кольцах (иначе у отвесного переда «уха» кольца складываются)
    z0 = zb + rb
    zs = min(za - 0.2, zc - 0.06)
    klo = n2 // 2
    pts += [(fo(z0 + (zs - z0) * k / klo), z0 + (zs - z0) * k / klo) for k in range(klo)]
    hi = [(fo(zs + (zc - zs) * k / 80), zs + (zc - zs) * k / 80) for k in range(81)]
    pts += resample(hi, dens, n2 + 1 - klo)
    nc = (fo(zc) + fi(zc)) / 2
    pts += [(nc + r * math.cos(math.pi * k / (n3 + 1)), zc + r * math.sin(math.pi * k / (n3 + 1))) for k in range(1, n3 + 2)]
    klo = n4 // 2
    hi = [(fi(zc - (zc - zs) * k / 80), zc - (zc - zs) * k / 80) for k in range(81)]
    inner = resample(hi, dens, n4 + 1 - klo)
    inner += [(fi(zs - (zs - z0) * k / klo), zs - (zs - z0) * k / klo) for k in range(1, klo + 1)]
    pts += inner[1:-1]
    return pts


def deform(p, w):
    """Наклон спинки назад и развод «ушей» наружу (для правой половины, x ≥ 0)."""
    x, y, z = p
    y += P['tilt'] * (1 - 0.8 * w) * max(0.0, z - P['tilt_z'])
    x += P['flare'] * w * sstep(P['flare_z'][0], P['flare_z'][1], z)
    return Vector((x, y, z))


def place(sec, n, z):
    (cx, cy), (nx, ny) = sec['c'], sec['n']
    return deform((cx + n * nx, cy + n * ny, z), sec['w'])


def shell(bm, counts, inset=0.0, every=1):
    """Мягкий корпус одним телом: кольца по U-кривой (правая половина + зеркало), мягкие торцы спереди."""
    ss = samples()
    if every > 1:
        ss = ss[::every] if (len(ss) - 1) % every == 0 else ss[::every] + [ss[-1]]
    if inset:
        ss[-1] -= inset                          # ядро: торец отодвинут назад, как и остальная поверхность
    half = []
    for s in ss:
        sec = section(s, inset)
        half.append([place(sec, n, z) for n, z in contour(sec, counts)])
    # мягкий торец: кольца сжимаются к центру и выходят вперёд
    sec = section(ss[-1], inset)
    ring = contour(sec, counts)
    ncen = sum(p[0] for p in ring) / len(ring)
    zmid = (sec['zb'] + sec['zt']) / 2
    caps = []
    for fw, fh, dy in P['front_cap']:
        caps.append([place(sec, ncen + (n - ncen) * fw, z if z < zmid else zmid + (z - zmid) * fh) - Vector((0, dy, 0))
                     for n, z in ring])
    tip = place(sec, ncen, zmid + (sec['zt'] - zmid) * 0.6) - Vector((0, P['front_cap'][-1][2] + 0.006, 0))
    half_rings = half + caps

    def mirror(r):
        return [Vector((-p.x, p.y, p.z)) for p in r]
    rings = [mirror(r) for r in reversed(half_rings[1:])] + half_rings
    vr = [[bm.verts.new(p) for p in r] for r in rings]
    N = len(vr[0])
    faces = []
    for i in range(len(vr) - 1):
        a, b = vr[i], vr[i + 1]
        for j in range(N):
            faces.append(bm.faces.new((a[j], a[(j + 1) % N], b[(j + 1) % N], b[j])))
    for r, t in ((vr[0], Vector((-tip.x, tip.y, tip.z))), (vr[-1], tip)):
        c = bm.verts.new(t)
        for j in range(N):
            faces.append(bm.faces.new((r[j], r[(j + 1) % N], c)))
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    for f in faces:
        f.smooth = True
    return sec, ring, ncen, zmid


def smooth_all(bm):
    for f in bm.faces:
        f.smooth = True


# ---------------------------------------------------------------- роспись узлами (запекается в атлас)
def overlay(m, mask, color):
    """Смешать цвет color поверх текущего цвета материала по маске mask (сокет)."""
    nt = m.node_tree
    mul = next((n for n in nt.nodes if n.type == 'MIX_RGB' and n.blend_type == 'MULTIPLY'), None)
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    target = mul.inputs['Color1'] if mul else bs.inputs['Base Color']
    if target.is_linked:
        src = target.links[0].from_socket
    else:
        rgb = nt.nodes.new('ShaderNodeRGB')
        rgb.outputs[0].default_value = tuple(target.default_value)
        src = rgb.outputs[0]
    mix = nt.nodes.new('ShaderNodeMixRGB')
    nt.links.new(mask, mix.inputs['Fac'])
    nt.links.new(src, mix.inputs['Color1'])
    mix.inputs['Color2'].default_value = (*L.srgb(color), 1.0)
    nt.links.new(mix.outputs['Color'], target)


def coords(nt):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sn = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Normal'], sn.inputs[0])
    return sep.outputs, sn.outputs


def paint_spiral(m, cx, cz, R, y_max, color):
    """Спираль «улитки» линией на торцах подлокотников (|x| — обе стороны зеркально)."""
    nt = m.node_tree
    M = lambda op, a, b=None: H._math(nt, op, a, b)  # noqa: E731
    (X, Y, Z), (NX, NY, NZ) = coords(nt)
    ax = M('SUBTRACT', M('ABSOLUTE', X), cx)
    az = M('SUBTRACT', Z, cz)
    r = M('SQRT', M('ADD', M('MULTIPLY', ax, ax), M('MULTIPLY', az, az)))
    t = M('ADD', M('DIVIDE', M('ARCTAN2', az, ax), 2 * math.pi), 0.5)
    q = M('SUBTRACT', M('DIVIDE', r, P['spiral_pitch']), t)
    d = M('ABSOLUTE', M('SUBTRACT', M('FRACT', q), 0.5))
    mask = M('LESS_THAN', d, P['spiral_w'] / P['spiral_pitch'] / 2)
    mask = M('MULTIPLY', mask, M('LESS_THAN', r, R * 0.86))
    mask = M('MULTIPLY', mask, M('GREATER_THAN', r, R * 0.1))
    mask = M('MULTIPLY', mask, M('LESS_THAN', NY, -0.5))
    mask = M('MULTIPLY', mask, M('LESS_THAN', Y, y_max))
    overlay(m, mask, color)


def paint_fringe(m, y0, y1, color):
    """Бахрома краской: кисточки — светлые полосы с тёмными просветами поперёк края."""
    nt = m.node_tree
    M = lambda op, a, b=None: H._math(nt, op, a, b)  # noqa: E731
    (X, Y, Z), _ = coords(nt)
    k = P['fringe_n'] / (y1 - y0)
    f = M('FRACT', M('MULTIPLY', M('SUBTRACT', Y, y0), k))
    mask = M('GREATER_THAN', M('ABSOLUTE', M('SUBTRACT', f, 0.5)), 0.3)
    overlay(m, mask, color)


# ---------------------------------------------------------------- сборка
def build():
    sc = L.work_scene("Armchair")
    col = sc.collection
    m_fab = L.material("AC_Fabric", FABRIC, rough=1.0)
    m_dark = L.material("AC_FabricDark", FABRIC_DARK, rough=1.0)
    H.patches(m_fab, FABRIC_SPOT, scale=4.0, level=0.58, side_only=False)    # мазки гуаши: обивка неровно выцвела
    H.patches(m_dark, FABRIC_SPOT, scale=4.0, level=0.6, side_only=False)
    m_leg = H.wood("AC_Leg", LEG)
    m_knit = L.material("AC_Knit", KNIT, rough=1.0)
    z0 = P['leg_h']
    xs = P['x_side']

    # --- корпус: спинка + уши + подлокотники одним телом ---
    bm = bmesh.new()
    sec_f, ring_f, ncen, zmid = shell(bm, P['ring'])
    # улитка на торцах: гладкий круглый диск; спираль — краской (геометрия давала свою чёрную кайму)
    zc_roll = max(z for _, z in ring_f) - P['scroll_r'] * 0.95
    n_roll = (sec_f['n_out'](zc_roll) + sec_f['n_in'](zc_roll)) / 2
    yfr = P['y_front'] - P['front_cap'][0][2] - 0.012
    R, D = P['scroll_r'], P['scroll_d']
    for sx in (1, -1):
        vs = S.lathe(bm, [(0.0, -D), (R * 0.9, -D), (R, -D * 0.4), (R * 0.97, D * 0.2), (R * 0.8, D * 0.42), (0.0, D * 0.5)],
                     seg=P['scroll_seg'], matrix=L.rot_matrix(rx=math.pi / 2), center=(xs + n_roll, yfr, zc_roll))
        for v in vs:
            v.co = deform(v.co, 1.0)
            if sx < 0:
                v.co.x = -v.co.x
    paint_spiral(m_fab, xs + n_roll, zc_roll, R, yfr + 0.03, FABRIC_LINE)
    H.poke_ngons(bm)
    smooth_all(bm)
    L.new_object(col, "Shell", bm, [m_fab])

    # --- юбка-основание под подушкой ---
    x_in = xs - P['arm_in']
    yb_in = P['y_back'] - P['back_t'] / 2
    bm = bmesh.new()
    bz = P['base_z']
    bf = P['base_front']
    vs = S.pillow(bm, (2 * x_in + 0.03, yb_in + 0.04 - bf, bz - z0), (0, (bf + yb_in + 0.04) / 2, (z0 + bz) / 2),
                  e_side=0.18, e_top=0.25, nu=12, nv=5)
    for v in vs:
        if v.co.y < 0:
            v.co.y -= P['base_bulge'] * max(0.0, 1 - (v.co.x / x_in) ** 2) * clamp01((-v.co.y - 0.2) / 0.2)
    smooth_all(bm)
    L.new_object(col, "Base", bm, [m_dark])

    # --- подушка сиденья: толстый короб с выпуклым передом ---
    bm = bmesh.new()
    s0, s1 = P['seat_z']
    sf = P['seat_front']
    cw = 2 * x_in + 0.012
    vs = S.pillow(bm, (cw, yb_in + 0.02 - sf, s1 - s0), (0, (sf + yb_in + 0.02) / 2, (s0 + s1) / 2), e_side=0.22, e_top=0.4,
                  nu=16, nv=7, sag=0.012)
    for v in vs:
        if v.co.y < 0:
            v.co.y -= P['seat_bulge'] * max(0.0, 1 - (v.co.x / (cw / 2)) ** 2) * clamp01((-v.co.y - 0.15) / 0.2)
    smooth_all(bm)
    L.new_object(col, "Cushion", bm, [m_fab])

    # --- ножки: сужающиеся книзу бруски тёмного дерева, чуть врозь ---
    bm = bmesh.new()
    b0, b1, emb, spl = P['leg']
    h = z0 + emb
    for lx, ly in P['leg_xy']:
        for sx in (1, -1):
            sy = 1 if ly > 0 else -1
            vs = L.add_cube(bm, (b1, b1, h), (0, 0, h / 2))
            for v in vs:
                t = v.co.z / h
                k = b0 / b1 + (1 - b0 / b1) * t
                v.co.x = v.co.x * k + sx * (lx + spl * (1 - t))
                v.co.y = v.co.y * k + ly + sy * spl * 0.8 * (1 - t)
    legs = L.new_object(col, "Legs", bm, [m_leg])
    L.box_uv(legs, grain=2)
    L.bevel(legs, 0.008, 1)

    # --- скрытое ядро: тот же корпус, утопленный внутрь, + блок сиденья ---
    ci = P['core_inset']
    bm = bmesh.new()
    shell(bm, P['core_ring'], inset=ci)
    cf = P['base_front'] + ci + 0.01
    S.pillow(bm, (2 * xs, yb_in - cf, s1 - z0 - 2 * ci), (0, (cf + yb_in) / 2, (z0 + s1) / 2),
             e_side=0.2, e_top=0.3, nu=12, nv=5)
    L.new_object(col, "Core", bm, [m_dark])

    # --- плед через правый подлокотник ---
    build_throw(col, m_knit, L.material("AC_Fringe", KNIT, rough=1.0))
    return sc


def throw_path(y, seat_len):
    """Путь пледа поперёк подлокотника (x, z) на глубине y: с сиденья вверх по внутренней стороне, через валик, вниз снаружи."""
    LA, LB, LC = path_len()
    s = LA + LB + (P['y_back'] - P['r_corner'] - y)
    sec = section(s)
    ring = contour(sec, (40, 24, 40))
    off = P['throw_t'] / 2 + 0.007
    nc = sum(p[0] for p in ring) / len(ring)
    zc = sum(p[1] for p in ring) / len(ring)
    pts = []
    for i, p in enumerate(ring):
        q0, q1 = ring[i - 1], ring[(i + 1) % len(ring)]
        tx, tz = q1[0] - q0[0], q1[1] - q0[1]
        ln = math.hypot(tx, tz) or 1
        nx, nz = tz / ln, -tx / ln
        if nx * (p[0] - nc) + nz * (p[1] - zc) < 0:
            nx, nz = -nx, -nz
        pts.append((p[0] + nx * off, p[1] + nz * off))
    # индексы: низ (5) → наружная сторона вверх → верх → внутренняя вниз; плед идёт обратно: изнутри вверх → наружу вниз
    top_i = max(range(len(pts)), key=lambda i: pts[i][1])
    inner = [p for p in pts[top_i + 1:] if p[1] > P['seat_z'][1] + 0.012]
    outer = [p for p in pts[5:top_i] if p[1] > P['throw_hang']]
    seq = list(reversed(inner)) + [pts[top_i]] + list(reversed(outer))
    seq = [(xs_ + P['x_side'], z) for xs_, z in seq]
    x0 = seq[0][0]
    st = P['seat_z'][1]
    seat = [(x0 - seat_len, st + 0.012), (x0 - seat_len * 0.55, st + 0.03), (x0 - 0.03, st + 0.022)]
    return seat + seq


def build_throw(col, m_knit, m_fringe):
    y0, y1 = P['throw_y']
    nu, nv = 16, 6
    fr = P['fringe']
    paths = []
    for j in range(nv + 1):
        y = lerp(y0, y1, j / nv)
        pp = resample(throw_path(y, lerp(*P['throw_seat'], j / nv)), lambda p: 1.0, nu - 1)
        pp.append((pp[-1][0] + 0.004, pp[-1][1] - fr))                    # последний ряд — полоса бахромы
        paths.append((y, pp))
    zr = P['arm_h']

    def fn(u, v):
        y = lerp(y0, y1, v)
        pp = paths[round(v * nv)][1]
        i = round(u * nu)
        x, z = pp[i]
        hang = sstep(zr - 0.06, zr - 0.25, z) if x > P['x_side'] else 0.0   # свисающая часть
        x += P['throw_fold_a'] * hang * (0.5 - 0.5 * math.cos(2 * math.pi * P['throw_folds'] * v + 0.6))
        y += (v - 0.5) * 0.05 * hang
        z -= 0.03 * hang * (0.5 + 0.5 * math.sin(2 * math.pi * v * 1.3 + 0.4)) * sstep(0.6, 0.9, u)
        if x < P['x_side'] - 0.12:                                          # уголок на сиденье — смят
            z += 0.012 * math.sin(math.pi * v)
        return deform((x, y, z), 1.0)
    bm = bmesh.new()
    H.sheet(bm, fn, nu, nv, P['throw_t'], mi_fn=lambda i, j: 1 if i >= nu - 1 else 0)
    smooth_all(bm)
    H.cracks(m_knit, [('x', lerp(y0, y1, 0.5 + c), 0.007, -1.0, 1.0, sg * 0.009) for c in P['knit_cables'] for sg in (1, -1)],
             color=KNIT_LINE)
    paint_fringe(m_fringe, y0, y1, FRINGE_GAP)
    L.new_object(col, "Throw", bm, [m_knit, m_fringe])


H.prep_ink()
sc = build()
H.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Core",)
if __name__ != "__probe__":
    result = L.finish(sc, "Armchair", P, FRAME, CONCEPT_DIR, target=(0.0, 0, 0.5), dist=3.3, views=(28, -30), height=0.22,
                      version=VERSION, export=EXPORT, meta={"collider": "box"})
    print("RESULT", result)
