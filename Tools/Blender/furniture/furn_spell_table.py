"""Стол для заклинаний (концепт: Concepts/Furniture/furn_spell_table.jpg, папка ArtSource: furn_spell_table).

Круглая толстая столешница из трёх досок (щели — настоящие) с росписью (бирюзовое кольцо, охристые листики)
на одной толстой перекрученной ноге-корне с раскинутыми корнями-лапами и мхом.
Сверху: раскрытая книга заклинаний, две оплывшие свечи (точки Flame, Flame2), чернильница с пером, кристалл, сухие цветы.
Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import bpy  # noqa: E402
import furn_lib as L  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

importlib.reload(L)

P = dict(
    H=0.8,                           # верх столешницы
    top_r=0.45, top_t=0.12,           # радиус и толщина столешницы
    planks=(-0.45, -0.14, 0.17, 0.45),  # границы досок по Y (щели между ними)
    gap=0.009,
    trunk_r=(0.1, 0.085, 0.15),      # нога: под столешницей, в талии, у земли
    roots=5, root_reach=0.34,        # корни-лапы: число и вылет от центра
    ridge_amp=0.35, ridges=6, twist=7.0,
    seed=11,
    ink_fine=0.012,               # стол невелик — контур тонкий везде
)
WOOD = (0.90, 0.60, 0.35)
ROOT = (0.78, 0.50, 0.27)
MOSS = (0.42, 0.50, 0.20)
TEAL = (0.42, 0.64, 0.60)
OCHRE = (0.96, 0.60, 0.22)
LEATHER = (0.42, 0.24, 0.15)
PAGE = (0.93, 0.84, 0.62)
INKLINE = (0.45, 0.36, 0.28)
GOLD = (0.85, 0.64, 0.26)
WAX = (0.93, 0.86, 0.66)
WICK = (0.15, 0.12, 0.10)
INKPOT = (0.13, 0.16, 0.18)
FEATHER = (0.66, 0.58, 0.50)
CRYSTAL = (0.82, 0.74, 0.90)
PETAL1 = (0.92, 0.52, 0.42)
PETAL2 = (0.74, 0.58, 0.86)
STEM = (0.45, 0.55, 0.30)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/furn_spell_table"
VERSION = "v7"


# ---------------------------------------------------------------- помощники (свои, furn_lib не трогаем)
def catmull(ctrl, n):
    c = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
    segs = len(ctrl) - 1
    out = []
    for i in range(n):
        t = i / (n - 1) * segs
        k = min(int(t), segs - 1)
        u = t - k
        p0, p1, p2, p3 = c[k], c[k + 1], c[k + 2], c[k + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return out


def uv_layer(bm):
    return bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")


def tube(bm, pts, radii, seg=10, mi=0, ridges=0, ridge_amp=0.0, twist=0.0, jitter=0.0, rnd=None,
         cap0=True, cap1=True, uv_twist=0.0, v_scale=1.0, smooth=True):
    """Трубка вдоль ломаной pts (радиусы по точкам): корень, ветка, ножка. Жилы ridges закручиваются на twist рад/м.
    Развёртка своя: U — вокруг (0..1), V — вдоль (метры × v_scale)."""
    uvl = uv_layer(bm)
    n = len(pts)
    tans = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    ref = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = tans[0].cross(ref).normalized()
    rows, svals, s = [], [], 0.0
    for i in range(n):
        if i > 0:
            ax = tans[i - 1].cross(tans[i])
            if ax.length > 1e-6:
                nrm = Matrix.Rotation(tans[i - 1].angle(tans[i]), 3, ax.normalized()) @ nrm
            s += (pts[i] - pts[i - 1]).length
        bn = tans[i].cross(nrm)
        row = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            fade = min(1.0, i / 2, (n - 1 - i) / 2)     # к концам жилы гаснут: ровный торец без шипов контура
            r = radii[i] * (1 + fade * ridge_amp * math.cos(ridges * a + twist * s))
            if jitter and rnd and 0 < i < n - 1:
                r *= 1 + rnd.uniform(-jitter, jitter)
            row.append(bm.verts.new(pts[i] + (nrm * math.cos(a) + bn * math.sin(a)) * r))
        rows.append(row)
        svals.append(s)
    faces = []
    for i in range(n - 1):
        for j in range(seg):
            j1 = (j + 1) % seg
            f = bm.faces.new((rows[i][j], rows[i][j1], rows[i + 1][j1], rows[i + 1][j]))
            f.material_index = mi
            f.smooth = smooth
            s0, s1 = svals[i], svals[i + 1]
            for lp, uv in zip(f.loops, ((j / seg + uv_twist * s0, s0 * v_scale), ((j + 1) / seg + uv_twist * s0, s0 * v_scale),
                                        ((j + 1) / seg + uv_twist * s1, s1 * v_scale), (j / seg + uv_twist * s1, s1 * v_scale))):
                lp[uvl].uv = uv
            faces.append(f)
    for flag, row in ((cap0, rows[0]), (cap1, rows[-1])):
        if flag:
            f = bm.faces.new(row)
            f.material_index = mi
            res = bmesh.ops.poke(bm, faces=[f])           # торец веером: плоский n-угольник давал шипы контура
            faces.extend(res['faces'])
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return [v for row in rows for v in row]


def mth(nt, op, a, b=None):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            nt.links.new(x, n.inputs[i])
    return n.outputs[0]


def paint(m, layers):
    """Роспись поверх цвета материала (до умножения на текстуру): layers — [(цвет sRGB, fn(nt, u, v) → маска 0..1)].
    Запекается в атлас вместе с цветом — в Unity придёт готовой текстурой."""
    nt = m.node_tree
    mul = next((n for n in nt.nodes if n.type == 'MIX_RGB' and n.blend_type == 'MULTIPLY'), None)
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    target = mul.inputs['Color1'] if mul else bs.inputs['Base Color']
    rgb = nt.nodes.new('ShaderNodeRGB')
    rgb.outputs[0].default_value = tuple(target.default_value)
    cur = rgb.outputs[0]
    uvn = nt.nodes.new('ShaderNodeUVMap')
    uvn.uv_map = "UVMap"
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(uvn.outputs['UV'], sep.inputs[0])
    u, v = sep.outputs[0], sep.outputs[1]
    for col, fn in layers:
        mix = nt.nodes.new('ShaderNodeMixRGB')
        mix.blend_type = 'MIX'
        nt.links.new(fn(nt, u, v), mix.inputs['Fac'])
        nt.links.new(cur, mix.inputs['Color1'])
        mix.inputs['Color2'].default_value = (*L.srgb(col), 1.0)
        cur = mix.outputs['Color']
    nt.links.new(cur, target)


def tri_count(sc):
    with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
        dg = bpy.context.evaluated_depsgraph_get()
    n = 0
    for o in sc.collection.all_objects:
        if o.type != 'MESH':
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        n += sum(len(p.vertices) - 2 for p in me.polygons)
        ev.to_mesh_clear()
    return n


def apply_mods(sc):
    """Фаски (Bevel) — в сетку до finish: фоновое запекание берёт depsgraph чужой сцены и модификаторы теряет."""
    with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
        dg = bpy.context.evaluated_depsgraph_get()
        objs = [o for o in sc.collection.all_objects if o.type == 'MESH' and o.modifiers]
        new = [bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg) for o in objs]
    for o, me in zip(objs, new):
        o.modifiers.clear()
        o.data = me


def noise_mask(nt, u, v, scale, thresh, detail=3.0):
    """Пятна (мох) по шуму от UV: 1 там, где шум выше порога."""
    cmb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(u, cmb.inputs[0])
    nt.links.new(v, cmb.inputs[1])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = detail
    nt.links.new(cmb.outputs[0], nz.inputs['Vector'])
    return mth(nt, 'GREATER_THAN', nz.outputs['Fac'], thresh)


def slab(bm, pts2d, z0, z1, mi=0, smooth_side=False):
    """Плита по выпуклому контуру (XY) от z0 до z1; развёртка верха/низа — плоская в метрах (X, Y), бока — (длина, Z)."""
    uvl = uv_layer(bm)
    lo = [bm.verts.new((x, y, z0)) for x, y in pts2d]
    hi = [bm.verts.new((x, y, z1)) for x, y in pts2d]
    faces = [bm.faces.new(hi), bm.faces.new(list(reversed(lo)))]
    n = len(pts2d)
    acc = 0.0
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        f.smooth = smooth_side
        seg = (Vector(pts2d[j]) - Vector(pts2d[i])).length
        for lp, uv in zip(f.loops, ((acc, z0), (acc + seg, z0), (acc + seg, z1), (acc, z1))):
            lp[uvl].uv = uv
        acc += seg
        faces.append(f)
    for f in faces[:2]:
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.x, lp.vert.co.y)
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


def melted_candle(bm, rnd, c, r, h, drips=10, mi_wax=0, mi_wick=1):
    """Оплывшая свеча: тело, оплывший край, потёки с каплями, лужица воска, фитиль. Возвращает кончик фитиля."""
    x, y, z = c
    vs = L.add_cyl(bm, r, r * 1.04, h, (x, y, z + h / 2), seg=14, mi=mi_wax)
    for v in vs:
        if v.co.z > z + h - 0.001:
            v.co.z -= rnd.uniform(0, 0.006)
    for k in range(drips):
        a = rnd.uniform(0, 2 * math.pi)
        ln = rnd.uniform(0.25, 0.75) * h
        w = rnd.uniform(0.02, 0.03)
        cx, cy = x + math.cos(a) * (r + w * 0.4), y + math.sin(a) * (r + w * 0.4)
        L.add_cyl(bm, w / 2, w / 2, ln, (cx, cy, z + h - 0.006 - ln / 2), seg=6, mi=mi_wax)
        L.add_blob(bm, (w * 1.5, w * 1.5, w * 1.6), (cx, cy, z + h - 0.006 - ln), mi_wax)
    L.add_blob(bm, (r * 3.2, r * 2.8, 0.018), (x + 0.01, y - 0.005, z + 0.004), mi_wax, subdiv=2)
    L.add_cyl(bm, 0.0045, 0.0035, 0.03, (x, y, z + h - 0.01 + 0.015), seg=6, mi=mi_wick)
    return (x, y, z + h + 0.02)


# ---------------------------------------------------------------- предмет
def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("SpellTable")
    col = sc.collection
    m_wood = L.material("ST_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_root = L.material("ST_Root", ROOT, tex="T_bark_stump.jpg", tex_mix=0.7)
    H, R, T = P['H'], P['top_r'], P['top_t']
    zb = H - T

    # --- роспись столешницы: бирюзовое кольцо у края и охристые «листики» группами по три ---
    def ring(nt, u, v):
        d = mth(nt, 'SQRT', mth(nt, 'ADD', mth(nt, 'MULTIPLY', u, u), mth(nt, 'MULTIPLY', v, v)))
        return mth(nt, 'LESS_THAN', mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', d, R * 0.83)), 0.011)

    def leaves(nt, u, v):
        # полярные координаты: 8 групп по кругу на радиусе 0.7R, в группе 3 вытянутых листика веером
        ang = mth(nt, 'ARCTAN2', v, u)
        d = mth(nt, 'SQRT', mth(nt, 'ADD', mth(nt, 'MULTIPLY', u, u), mth(nt, 'MULTIPLY', v, v)))
        grp = mth(nt, 'SUBTRACT', mth(nt, 'FRACT', mth(nt, 'MULTIPLY', ang, 8 / (2 * math.pi))), 0.5)  # −0.5..0.5 в группе
        out = None
        for off in (-0.22, 0.0, 0.22):
            du = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', grp, off), 2 * math.pi * R * 0.7 / 8)   # метры по дуге
            dr = mth(nt, 'SUBTRACT', d, R * 0.7 - abs(off) * 0.05)
            e = mth(nt, 'ADD', mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', du, 1 / 0.016), mth(nt, 'MULTIPLY', du, 1 / 0.016)),
                    mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', dr, 1 / 0.045), mth(nt, 'MULTIPLY', dr, 1 / 0.045)))
            m = mth(nt, 'LESS_THAN', e, 1.0)
            out = m if out is None else mth(nt, 'MAXIMUM', out, m)
        # только в передней половине и по бокам (как в концепте — не под предметами)
        return mth(nt, 'MULTIPLY', out, mth(nt, 'LESS_THAN', v, 0.05))
    paint(m_wood, [(TEAL, ring), (OCHRE, leaves)])
    paint(m_root, [(MOSS, lambda nt, u, v: noise_mask(nt, u, v, 3.0, 0.57))])

    # --- столешница: три доски, круг с неровным краем и сколами ---
    seg = 48
    rad = []
    for j in range(seg):
        a = 2 * math.pi * j / seg
        r = R * (1 + 0.018 * math.sin(3 * a + 1) + 0.01 * math.sin(7 * a + 2))
        if rnd.random() < 0.15:
            r -= rnd.uniform(0.006, 0.016)    # скол
        rad.append(r)
    bounds = P['planks']
    for k in range(len(bounds) - 1):
        y0 = bounds[k] + (P['gap'] / 2 if k > 0 else -0.1)
        y1 = bounds[k + 1] - (P['gap'] / 2 if k < len(bounds) - 2 else -0.1)
        # контур доски = круг ∩ полоса y0..y1: точки дуги внутри полосы + точные точки пересечения с краями полосы
        ring_pts = [(math.cos(2 * math.pi * j / seg) * rad[j], math.sin(2 * math.pi * j / seg) * rad[j]) for j in range(seg)]
        pts = []
        for j in range(seg):
            p0, p1 = ring_pts[j], ring_pts[(j + 1) % seg]
            if y0 <= p0[1] <= y1:
                pts.append(p0)
            for yb in (y0, y1):
                if (p0[1] - yb) * (p1[1] - yb) < 0:
                    t = (yb - p0[1]) / (p1[1] - p0[1])
                    pts.append((p0[0] + (p1[0] - p0[0]) * t, yb))
        bm = bmesh.new()
        dz = 0.006 * (k - 1)                               # доски чуть разной высоты
        slab(bm, pts, zb + dz * 0.5, H + dz)
        ob = L.new_object(col, f"Top_{k}", bm, [m_wood])
        L.bevel(ob, 0.012, 2)
        ob.rotation_euler.z = math.radians(-12)

    # --- нога: перекрученный ствол, ветка-подпорка и корни-лапы ---
    bm = bmesh.new()
    r_top, r_mid, r_bot = P['trunk_r']
    ctrl = [Vector((0, 0, zb + 0.02)), Vector((0.02, 0.0, zb - 0.15)), Vector((-0.015, 0.01, 0.38)),
            Vector((0.01, -0.01, 0.18)), Vector((0, 0, -0.01))]
    n = 16
    pts = catmull(ctrl, n)
    radii = []
    for i in range(n):
        t = i / (n - 1)
        r = r_top + (r_mid - r_top) * min(t / 0.45, 1) if t < 0.45 else r_mid + (r_bot - r_mid) * ((t - 0.45) / 0.55) ** 1.6
        if t < 0.12:
            r += 0.04 * (1 - t / 0.12)            # раструб под столешницей
        radii.append(r)
    tube(bm, pts, radii, seg=24, ridges=P['ridges'], ridge_amp=P['ridge_amp'], twist=P['twist'], uv_twist=0.6, v_scale=1.0,
         cap0=False)
    # ветка-подпорка слева
    bp = catmull([Vector((-0.05, 0.0, zb - 0.2)), Vector((-0.12, -0.02, zb - 0.1)), Vector((-0.17, -0.03, zb + 0.01))], 7)
    tube(bm, bp, [0.035, 0.032, 0.03, 0.028, 0.027, 0.028, 0.032], seg=8, ridges=3, ridge_amp=0.15, twist=6, uv_twist=0.5)
    nr = P['roots']
    for k in range(nr):
        ang = 2 * math.pi * k / nr + 0.35 + rnd.uniform(-0.2, 0.2)
        d = Vector((math.cos(ang), math.sin(ang), 0))
        sd = Vector((-d.y, d.x, 0)) * rnd.uniform(-0.06, 0.06)
        reach = P['root_reach'] * rnd.uniform(0.85, 1.1)
        # плавная четверть дуги (радиус изгиба больше толщины корня — без складок), дальше по полу к кончику
        rc = [Vector((0, 0, 0.3)) + d * 0.05, Vector((0, 0, 0.19)) + d * 0.09 + sd * 0.3, Vector((0, 0, 0.1)) + d * 0.17 + sd * 0.7,
              Vector((0, 0, 0.05)) + d * 0.26 + sd, Vector((0, 0, 0.03)) + d * reach + sd * 0.6,
              Vector((0, 0, 0.035)) + d * (reach + 0.06)]
        nn = 14
        rp = catmull(rc, nn)
        rr = [0.09 * (1 - 0.68 * (i / (nn - 1)) ** 1.2) + 0.008 * math.sin(i * 1.7 + k) for i in range(nn)]
        tube(bm, rp, rr, seg=12, ridges=3, ridge_amp=0.25, twist=8 * (1 if k % 2 else -1), jitter=0.02, rnd=rnd,
             uv_twist=0.8, v_scale=1.0)
    ob = L.new_object(col, "Leg", bm, [m_root])
    for f in ob.data.polygons:
        f.use_smooth = True

    zt = H
    # --- книга заклинаний ---
    m_leather = L.material("ST_Leather", LEATHER)
    m_page = L.material("ST_Page", PAGE)

    def page_lines(nt, u, v):
        lines = mth(nt, 'LESS_THAN', mth(nt, 'FRACT', mth(nt, 'MULTIPLY', v, 55.0)), 0.22)
        inside = mth(nt, 'MULTIPLY', mth(nt, 'LESS_THAN', mth(nt, 'ABSOLUTE', u), 0.05), mth(nt, 'LESS_THAN', mth(nt, 'ABSOLUTE', v), 0.085))
        return mth(nt, 'MULTIPLY', lines, inside)
    paint(m_page, [(INKLINE, page_lines)])
    m_gold = L.material("ST_Gold", GOLD, rough=0.45)
    bx, by, brot = -0.05, -0.1, math.radians(-8)
    bw, bd = 0.17, 0.24                       # одна страница: ширина, глубина
    book = []
    rot = Matrix.Rotation(brot, 4, 'Z')
    for s in (-1, 1):
        def warp(co, size, s=s):
            u = (co.x * s + size[0] / 2) / size[0]          # 0 у корешка … 1 у края
            if co.z > 0:
                co.z += 0.016 * math.sin(math.pi * min(u * 1.25, 1)) - 0.01 * (1 - u) ** 4
            return co
        c = rot @ Vector((bx + s * (bw / 2 + 0.006), by, zt + 0.012 + 0.012))
        ob = L.board(col, f"BookPages_{'L' if s < 0 else 'R'}", (bw, bd - 0.02, 0.024), c, m_page, cuts=(6, 0, 0), warp=warp,
                     rot=(0, s * math.radians(-3), brot))
        L.box_uv(ob, grain=1)
        book.append(ob)
    bm = bmesh.new()
    mb = Matrix.Translation((bx, by, zt)) @ Matrix.Rotation(brot, 4, 'Z')
    for s in (-1, 1):
        L.add_cube(bm, (bw + 0.03, bd + 0.03, 0.014), (s * (bw / 2 + 0.014), 0, 0.007), 0, mb)
        for yy in (-1, 1):
            L.add_cube(bm, (0.035, 0.035, 0.014), (s * (bw + 0.008), yy * (bd / 2 - 0.006), 0.007), 1, mb)   # уголки
    L.add_cube(bm, (0.03, bd + 0.01, 0.014), (0, 0, 0.007), 0, mb)                                       # корешок
    L.add_cube(bm, (0.05, 0.12, 0.006), (bw + 0.045, -0.02, 0.004), 0, mb)                               # ремешок-застёжка
    L.add_cube(bm, (0.018, 0.026, 0.008), (bw + 0.07, -0.02, 0.006), 1, mb)
    L.new_object(col, "BookCover", bm, [m_leather, m_gold])

    # --- свечи ---
    m_wax = L.material("ST_Wax", WAX, rough=0.6)
    m_wick = L.material("ST_Wick", WICK)
    bm = bmesh.new()
    f1 = melted_candle(bm, rnd, (-0.25, 0.17, zt), 0.042, 0.17)
    f2 = melted_candle(bm, rnd, (-0.12, 0.2, zt), 0.038, 0.11)
    ob = L.new_object(col, "Candles", bm, [m_wax, m_wick])
    for f in ob.data.polygons:
        f.use_smooth = True

    # --- чернильница и перо ---
    m_ink = L.material("ST_Inkpot", INKPOT, rough=0.25)
    m_feather = L.material("ST_Feather", FEATHER)
    bm = bmesh.new()
    ix, iy = 0.2, 0.2
    L.add_cyl(bm, 0.042, 0.04, 0.05, (ix, iy, zt + 0.025), seg=14, mi=0)
    L.add_cyl(bm, 0.04, 0.022, 0.014, (ix, iy, zt + 0.057), seg=14, mi=0)
    L.add_cyl(bm, 0.024, 0.024, 0.014, (ix, iy, zt + 0.07), seg=14, mi=0)
    qm = L.rot_matrix(ry=math.radians(28), rz=math.radians(-35), loc=(ix + 0.005, iy, zt + 0.07))
    L.add_cyl(bm, 0.0035, 0.003, 0.3, (0, 0, 0.13), seg=5, mi=1, matrix=qm)
    vs = L.add_blob(bm, (0.06, 0.016, 0.26), (0, 0, 0), 1, subdiv=2)
    for v in vs:                                   # опахало пера: изогнутое, шире к кончику
        t = (v.co.z + 0.1) / 0.2
        v.co.y += 0.012 * math.sin(t * math.pi)
        v.co = qm @ (v.co + Vector((0.016, 0, 0.19)))
    L.new_object(col, "Inkpot", bm, [m_ink, m_feather])

    # --- кристалл ---
    m_cr = L.material("ST_Crystal", CRYSTAL, rough=0.2)
    bm = bmesh.new()
    cm = L.rot_matrix(ry=math.radians(78), rz=math.radians(25), loc=(0.27, 0.05, zt + 0.034))
    L.add_cyl(bm, 0.034, 0.03, 0.06, (0, 0, 0), seg=6, mi=0, matrix=cm)
    L.add_cyl(bm, 0.03, 0.002, 0.05, (0, 0, 0.055), seg=6, mi=0, matrix=cm)       # острый конец
    L.add_cyl(bm, 0.002, 0.034, 0.025, (0, 0, -0.0425), seg=6, mi=0, matrix=cm)  # тупой конец
    L.new_object(col, "Crystal", bm, [m_cr])

    # --- сухие цветы: стебель лежит на столе, головка из пяти лепестков ---
    m_p1 = L.material("ST_Petal1", PETAL1)
    m_p2 = L.material("ST_Petal2", PETAL2)
    m_stem = L.material("ST_Stem", STEM)
    bm = bmesh.new()
    for (fx, fy, a, mi) in ((-0.32, -0.03, 0.4, 0), (0.0, 0.24, -0.3, 1), (-0.02, 0.19, 0.6, 0), (0.22, -0.12, 0.2, 1)):
        m = L.rot_matrix(rz=a, loc=(fx, fy, zt + 0.004))
        L.add_cyl(bm, 0.003, 0.003, 0.1, (0, 0, 0.05), seg=4, mi=2, matrix=m @ L.rot_matrix(ry=math.pi / 2))
        L.add_blob(bm, (0.035, 0.012, 0.006), (0.05, 0.012, 0.002), 2, matrix=L.rot_matrix(rz=a + 0.5))
        head = m @ Vector((0.1, 0, 0.004))
        for k in range(5):
            pa = 2 * math.pi * k / 5
            L.add_blob(bm, (0.032, 0.017, 0.006), head + Vector((math.cos(pa) * 0.016, math.sin(pa) * 0.016, 0.003)), mi,
                       matrix=L.rot_matrix(rz=pa))
        L.add_blob(bm, (0.01, 0.01, 0.008), head + Vector((0, 0, 0.005)), 2)
    L.new_object(col, "Flowers", bm, [m_p1, m_p2, m_stem])
    return sc, f1, f2


sc, f1, f2 = build()
apply_mods(sc)
print("TRIS", tri_count(sc))
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "SpellTable", P, (), CONCEPT_DIR, target=(0, 0, 0.45), dist=2.7, views=(-28, 28), height=0.62,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "sockets": {"Flame": f1, "Flame2": f2}})
print("RESULT", result)
