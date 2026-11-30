"""Старый письменный стол с надстройкой (концепт: Concepts/Furniture/furn_writing_desk.jpg, папка ArtSource: furn_writing_desk).

Столешница на четырёх точёных ножках с расписными «кубиками» сверху, царга с двумя ящиками и расписной филёнкой.
Сзади — надстройка: изогнутые скошенные боковины с зелёной росписью, полка-крыша, по бокам по два ящичка,
в середине открытая ниша со свитками. Сверху и на столе: стопка бумаг, свитки, чернильница с пером, открытая тетрадь,
свеча (точка Flame). Ящики — настоящие коробки с передними стенками. Все размеры — в P.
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
    W=1.2, D=0.58, top_t=0.06, Z=0.78,       # столешница: ширина, глубина, толщина, высота верха
    leg_x=0.52, leg_y=0.245, block=0.09,     # ножки: центры, сечение «кубика»
    block_drop=0.1,
    apron_h=0.13, apron_t=0.025,
    drawer_w=0.27, drawer_h=0.095,           # ящики царги
    hutch_w=1.0, hutch_back=0.31, hutch_front=-0.24, hutch_top=1.05, shelf_t=0.035, side_t=0.035,
    shelf_over=0.07,                         # вынос полки-крыши влево за боковину (как в концепте)
    cubby_x=0.2,                             # граница средней ниши
    seed=21,
    ink=0.05, ink_fine=0.012,
)
WOOD = (0.90, 0.60, 0.28)
WOOD_DARK = (0.55, 0.33, 0.16)
TEAL = (0.42, 0.63, 0.56)
GREEN = (0.46, 0.55, 0.30)
OCHRE = (0.93, 0.64, 0.24)
PAPER = (0.93, 0.88, 0.76)
SCROLL = (0.90, 0.82, 0.64)
INKLINE = (0.45, 0.38, 0.32)
INKPOT = (0.14, 0.24, 0.26)
FEATHER = (0.62, 0.64, 0.66)
NOTEBOOK = (0.30, 0.44, 0.30)
WAX = (0.93, 0.86, 0.66)
WICK = (0.15, 0.12, 0.10)
BRASS = (0.80, 0.62, 0.30)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/furn_writing_desk"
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


def inside(nt, u, v, hu, hv):
    return mth(nt, 'MULTIPLY', mth(nt, 'LESS_THAN', mth(nt, 'ABSOLUTE', u), hu), mth(nt, 'LESS_THAN', mth(nt, 'ABSOLUTE', v), hv))


def panel_material(name, base, hu, hv, fill=None, swap=False, border=0.011, inset=0.014, wave_k=40.0):
    """Расписная филёнка на доске с box_uv (центр в нуле): бирюзовая рамка, по желанию заливка, охристая волна.
    hu, hv — полуразмеры лицевой грани; swap — если в развёртке U/V идут по (Z, X) вместо (X, Z)."""
    m = L.material(name, base, tex="T_wood_beam.jpg", tex_mix=0.6)

    def uvs(u, v):
        return (v, u) if swap else (u, v)

    def frame(nt, u, v):
        u, v = uvs(u, v)
        a = inside(nt, u, v, hu - inset, hv - inset)
        b = inside(nt, u, v, hu - inset - border, hv - inset - border)
        return mth(nt, 'SUBTRACT', a, b)

    def fillm(nt, u, v):
        u, v = uvs(u, v)
        return inside(nt, u, v, hu - inset - border, hv - inset - border)

    def wave(nt, u, v):
        u, v = uvs(u, v)
        amp = min(hv * 0.35, 0.02)
        w = mth(nt, 'LESS_THAN', mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', v, mth(nt, 'MULTIPLY', mth(nt, 'SINE', mth(nt, 'MULTIPLY', u, wave_k)), amp))), 0.006)
        return mth(nt, 'MULTIPLY', w, inside(nt, u, v, hu - inset - border - 0.012, hv - inset - border - 0.004))
    layers = [(TEAL, frame)]
    if fill:
        layers.append((fill, fillm))
    layers.append((OCHRE, wave))
    paint(m, layers)
    return m


def prism_x(bm, pts_yz, x0, x1, mi=0):
    """Боковина по профилю (Y, Z) толщиной x0..x1; профиль может быть вогнутым — грани профиля триангулируются."""
    uvl = uv_layer(bm)
    a = [bm.verts.new((x0, y, z)) for y, z in pts_yz]
    b = [bm.verts.new((x1, y, z)) for y, z in pts_yz]
    caps = [bm.faces.new(list(reversed(a))), bm.faces.new(b)]
    faces = list(caps)
    n = len(pts_yz)
    acc = 0.0
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((a[i], a[j], b[j], b[i]))
        seg = (Vector(pts_yz[j]) - Vector(pts_yz[i])).length
        for lp, uv in zip(f.loops, ((acc, x0), (acc + seg, x0), (acc + seg, x1), (acc, x1))):
            lp[uvl].uv = uv
        acc += seg
        faces.append(f)
    for f in caps:
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.y, lp.vert.co.z)
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    bmesh.ops.triangulate(bm, faces=caps, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    return faces


def melted_candle(bm, rnd, c, r, h, drips=9, mi_wax=0, mi_wick=1):
    x, y, z = c
    L.add_cyl(bm, r, r * 1.05, h, (x, y, z + h / 2), seg=14, mi=mi_wax)
    for k in range(drips):
        a = rnd.uniform(0, 2 * math.pi)
        ln = rnd.uniform(0.25, 0.75) * h
        w = rnd.uniform(0.018, 0.026)
        cx, cy = x + math.cos(a) * (r + w * 0.35), y + math.sin(a) * (r + w * 0.35)
        L.add_cyl(bm, w / 2, w / 2, ln, (cx, cy, z + h - 0.006 - ln / 2), seg=6, mi=mi_wax)
        L.add_blob(bm, (w * 1.5, w * 1.5, w * 1.6), (cx, cy, z + h - 0.006 - ln), mi_wax)
    L.add_blob(bm, (r * 3.0, r * 2.6, 0.02), (x, y, z + 0.005), mi_wax, subdiv=2)
    L.add_cyl(bm, 0.0045, 0.0035, 0.03, (x, y, z + h + 0.012), seg=6, mi=mi_wick)
    return (x, y, z + h + 0.03)


def scroll(bm, length, r, matrix, mi_paper=0, mi_rod=1):
    """Свиток вдоль X: рулон, торцевые палочки с шишечками, отогнутый край."""
    rot = L.rot_matrix(ry=math.pi / 2)
    L.add_cyl(bm, r, r, length, (0, 0, 0), seg=12, mi=mi_paper, matrix=matrix @ rot)
    for s in (-1, 1):
        L.add_cyl(bm, r * 0.35, r * 0.35, 0.03, (0, 0, s * (length / 2 + 0.012)), seg=6, mi=mi_rod, matrix=matrix @ rot)
        L.add_cyl(bm, r * 0.6, r * 0.6, 0.012, (0, 0, s * (length / 2 + 0.03)), seg=8, mi=mi_rod, matrix=matrix @ rot)
    L.add_cube(bm, (length * 0.92, 0.07, 0.003), (0, -r - 0.03, -r + 0.002), mi_paper, matrix)


# ---------------------------------------------------------------- предмет
def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("WritingDesk_Stump")
    col = sc.collection
    m_wood = L.material("WD_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_dark = L.material("WD_WoodDark", WOOD_DARK, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_brass = L.material("WD_Brass", BRASS, rough=0.45)
    wood_objs = []
    Z, T = P['Z'], P['top_t']
    zt0 = Z - T                       # низ столешницы
    za0 = zt0 - P['apron_h']          # низ царги
    lx, ly, bk = P['leg_x'], P['leg_y'], P['block']
    at = P['apron_t']

    # --- столешница ---
    def warp_top(co, size):
        co.z += 0.004 * math.sin(co.x * 6.0) * (1 if co.z > 0 else 0.3)
        if co.y < 0:
            co.y -= 0.006 * math.sin(co.x * 4.0 + 1.0)
        return co
    wood_objs.append(L.board(col, "Top", (P['W'], P['D'], T), (0, 0, zt0 + T / 2), m_wood, cuts=(8, 0, 0), warp=warp_top))

    # --- ножки: расписной «кубик» + точёная ножка с коленом ---
    m_block = L.material("WD_LegBlock", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    hb = P['apron_h'] + P['block_drop']   # квадратный «кубик» ниже царги, как в концепте

    def xmark(nt, u, v):
        k = hb / bk
        x = mth(nt, 'LESS_THAN', mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', mth(nt, 'ABSOLUTE', v), mth(nt, 'MULTIPLY', mth(nt, 'ABSOLUTE', u), k))), 0.012)
        return mth(nt, 'MULTIPLY', x, inside(nt, u, v, bk / 2 - 0.012, hb / 2 - 0.012))

    def diamond(nt, u, v):
        k = hb / bk
        return mth(nt, 'LESS_THAN', mth(nt, 'ADD', mth(nt, 'MULTIPLY', mth(nt, 'ABSOLUTE', u), k), mth(nt, 'ABSOLUTE', v)), 0.03)
    paint(m_block, [(TEAL, xmark), (OCHRE, diamond)])
    for sx in (-1, 1):
        for sy in (-1, 1):
            nm = f"Leg_{'L' if sx < 0 else 'R'}{'F' if sy < 0 else 'B'}"
            ob = L.board(col, nm + "_Block", (bk, bk, hb), (sx * lx, sy * ly, zt0 - hb / 2), m_block)
            L.box_uv(ob, grain=2)
            L.bevel(ob, 0.006, 1)
            bm = bmesh.new()
            zt = zt0 - hb + 0.005
            # профиль (z, радиус) — ступня, щиколотка, икра, колено, шейка
            prof = [(0.0, 0.036), (0.03, 0.043), (0.07, 0.03), (0.16, 0.033), (0.3, 0.05), (0.4, 0.052), (0.48, 0.042),
                    (0.55, 0.033), (zt - 0.03, 0.036), (zt, 0.036)]
            pts, radii = [], []
            for z, r in prof:
                t = z / zt
                bend = 0.035 * (1 - t) ** 3 + 0.008 * math.sin(math.pi * t)     # ступня чуть наружу, ножка почти прямая
                pts.append(Vector((sx * (lx + bend * 0.7), sy * (ly + bend), z)))
                radii.append(r)
            tube(bm, pts, radii, seg=12, uv_twist=0.0, v_scale=1.0)
            ob = L.new_object(col, nm, bm, [m_wood])
            for f in ob.data.polygons:
                f.use_smooth = True
            wood_objs.append(ob)

    # --- царга: спереди ящик | филёнка | ящик, сбоку — расписные филёнки, сзади — гладкая ---
    xi = lx - bk / 2
    ay = -ly - bk / 2 + at / 2 + 0.004           # передняя царга почти заподлицо с «кубиками»
    dw, dh = P['drawer_w'], P['drawer_h']
    zc = za0 + P['apron_h'] / 2
    # полоски над и под ящиками + средняя филёнка
    cw = 2 * xi - 2 * dw
    m_front = panel_material("WD_FrontPanel", WOOD, cw / 2 - 0.01, P['apron_h'] / 2, fill=GREEN, swap=True, wave_k=55.0)
    ob = L.board(col, "Apron_FrontMid", (cw, at, P['apron_h']), (0, ay + 0.01, zc), m_front)
    L.box_uv(ob, grain=0)
    wood_objs.append(ob)
    for s in (-1, 1):
        x = s * (xi - dw / 2)
        wood_objs.append(L.board(col, f"Apron_Rail{s}", (dw, at, (P['apron_h'] - dh) / 2), (x, ay, za0 + (P['apron_h'] - dh) / 4), m_wood))
        wood_objs.append(L.board(col, f"Apron_RailT{s}", (dw, at, (P['apron_h'] - dh) / 2), (x, ay, zt0 - (P['apron_h'] - dh) / 4), m_wood))
    m_side = panel_material("WD_SidePanel", WOOD, ly - bk / 2, P['apron_h'] / 2, fill=GREEN, swap=True, wave_k=45.0)
    for s in (-1, 1):
        ob = L.board(col, f"Apron_Side{s}", (at, 2 * ly - bk, P['apron_h']), (s * (lx - 0.005), 0, zc), m_side)
        L.box_uv(ob, grain=1)
        wood_objs.append(ob)
    wood_objs.append(L.board(col, "Apron_Back", (2 * xi, at, P['apron_h']), (0, ly - 0.005, zc), m_wood))

    # ящики царги: коробка (дно, бока, задник) + лицевая доска с рамкой и ручкой
    m_dfront = panel_material("WD_DrawerFront", WOOD, dw / 2 - 0.006, dh / 2 - 0.004, swap=True, inset=0.01, border=0.008, wave_k=60.0)
    drawers = []

    def drawer(name, cx, cy, cz, w, h, depth, mat, knob_r=0.017):
        bm = bmesh.new()
        t = 0.012
        L.add_cube(bm, (w - 0.01, depth, t), (0, depth / 2, -h / 2 + t / 2), 1)
        for s in (-1, 1):
            L.add_cube(bm, (t, depth, h - 0.012), (s * (w / 2 - 0.005 - t / 2), depth / 2, -0.006), 1)
        L.add_cube(bm, (w - 0.01, t, h - 0.012), (0, depth - t / 2, -0.006), 1)
        L.add_cyl(bm, knob_r, knob_r * 1.1, 0.02, (0, 0, 0), seg=10, mi=2, matrix=L.rot_matrix(rx=math.pi / 2, loc=(0, -0.022, 0)))
        L.add_blob(bm, (knob_r * 2.2, knob_r * 1.6, knob_r * 2.2), (0, -0.035, 0), 2)
        ob = L.new_object(col, name + "_Box", bm, [m_wood, m_dark, m_brass])
        ob.location = (cx, cy, cz)
        front = L.board(col, name, (w, 0.022, h), (cx, cy, cz), mat)
        L.box_uv(front, grain=0)
        L.bevel(front, 0.004, 1)
        drawers.extend([ob, front])
    for s in (-1, 1):
        drawer(f"Drawer_{s}", s * (xi - dw / 2), ay - 0.006, zc, dw - 0.01, dh - 0.006, 0.4, m_dfront)

    # --- надстройка ---
    hy0, hy1, ht = P['hutch_back'], P['hutch_front'], P['hutch_top']
    hw = P['hutch_w']
    st, sdt = P['shelf_t'], P['side_t']
    hz = ht - st
    m_hside = L.material("WD_HutchSide", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    y_top_front = 0.06
    prof = [(hy0, Z), (hy0, hz)]
    for i in range(9):
        t = i / 8
        prof.append((y_top_front - (y_top_front - hy1) * t, Z + 0.025 + (hz - Z - 0.025) * (1 - t) ** 1.8))
    prof.append((hy1, Z))
    prof = list(reversed(prof))
    # роспись боковины: зелёное поле с бирюзовой каймой под кривой и охристый завиток-круг
    yA, zA = hy1 + 0.07, Z + 0.035

    def side_fill(nt, u, v, m=0.022):
        # u = y, v = z; поле: правее передней точки, выше низа, ниже кривой (аппроксимация — прямая) и левее задника
        t = mth(nt, 'DIVIDE', mth(nt, 'SUBTRACT', y_top_front, u), y_top_front - hy1)
        curve = mth(nt, 'ADD', Z + 0.025, mth(nt, 'MULTIPLY', mth(nt, 'POWER', mth(nt, 'MAXIMUM', mth(nt, 'SUBTRACT', 1.0, t), 0.0), 1.8), hz - Z - 0.025))
        a = mth(nt, 'LESS_THAN', v, mth(nt, 'SUBTRACT', curve, m))
        b = mth(nt, 'GREATER_THAN', v, Z + m)
        c = mth(nt, 'LESS_THAN', u, hy0 - m)
        d = mth(nt, 'GREATER_THAN', u, hy1 + m + 0.02)
        return mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', a, b), mth(nt, 'MULTIPLY', c, d))

    def side_inner(nt, u, v):
        return side_fill(nt, u, v, 0.034)

    def swirl(nt, u, v):
        du, dv = mth(nt, 'SUBTRACT', u, 0.15), mth(nt, 'SUBTRACT', v, Z + 0.09)
        d = mth(nt, 'SQRT', mth(nt, 'ADD', mth(nt, 'MULTIPLY', du, du), mth(nt, 'MULTIPLY', dv, dv)))
        return mth(nt, 'LESS_THAN', mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', d, 0.032)), 0.008)
    paint(m_hside, [(TEAL, side_fill), (GREEN, side_inner), (OCHRE, swirl)])
    for s in (-1, 1):
        bm = bmesh.new()
        x0 = s * hw / 2
        prism_x(bm, prof, x0 - sdt / 2, x0 + sdt / 2)
        ob = L.new_object(col, f"HutchSide_{s}", bm, [m_hside])
        L.bevel(ob, 0.006, 1)
        wood_objs.append(ob)
    sw = hw + P['shelf_over'] + 0.06

    def warp_shelf(co, size):
        co.z += 0.004 * math.sin(co.x * 5.0)
        return co
    wood_objs.append(L.board(col, "HutchTop", (sw, hy0 - y_top_front + 0.05, st), (-P['shelf_over'] / 2, (hy0 + y_top_front) / 2 - 0.005, hz + st / 2),
                             m_wood, cuts=(6, 0, 0), warp=warp_shelf, rot=(0, math.radians(-1.2), 0)))
    inner_w = hw - sdt
    wood_objs.append(L.board(col, "HutchBack", (inner_w, 0.02, hz - Z), (0, hy0 - 0.01, (Z + hz) / 2), m_dark))
    cx = P['cubby_x']
    for s in (-1, 1):
        wood_objs.append(L.board(col, f"HutchDiv_{s}", (0.02, hy0 - 0.08, hz - Z), (s * cx, (hy0 + 0.08) / 2, (Z + hz) / 2), m_wood))
    # ящички надстройки: по два слева и справа
    m_sfront = panel_material("WD_SmallFront", WOOD, 0.13, 0.045, swap=True, inset=0.008, border=0.007, wave_k=70.0)
    dz = (hz - Z) / 2
    for s in (-1, 1):
        wx = hw / 2 - sdt / 2 - cx - 0.01
        wood_objs.append(L.board(col, f"HutchShelf_{s}", (wx + 0.01, hy0 - 0.08, 0.012), (s * (cx + wx / 2), (hy0 + 0.08) / 2, Z + dz - 0.006), m_wood))
        for k in range(2):
            drawer(f"SmallDrawer_{s}{k}", s * (cx + wx / 2), 0.075, Z + dz * k + dz / 2, wx - 0.012, dz - 0.014, 0.2, m_sfront, knob_r=0.013)

    for ob in wood_objs:
        if ob.name.startswith("Leg") and not ob.name.endswith("Block"):
            continue
        if not ob.data.uv_layers:
            L.box_uv(ob, grain=0 if not ob.name.startswith("HutchDiv") else 2, offset=(rnd.random(), rnd.random()))
        if not ob.modifiers:
            L.bevel(ob, 0.006, 1)

    # ------------------------------------------------------------ мелочь
    m_paper = L.material("WD_Paper", PAPER)

    def lines(nt, u, v):
        return mth(nt, 'MULTIPLY', mth(nt, 'LESS_THAN', mth(nt, 'FRACT', mth(nt, 'MULTIPLY', v, 60.0)), 0.18),
                   inside(nt, u, v, 0.06, 0.1))
    m_page = L.material("WD_Page", PAPER)
    paint(m_page, [(INKLINE, lines)])
    m_scroll = L.material("WD_Scroll", SCROLL)
    m_rod = L.material("WD_Rod", WOOD_DARK)
    m_inkpot = L.material("WD_Inkpot", INKPOT, rough=0.25)
    m_feather = L.material("WD_Feather", FEATHER)
    m_nb = L.material("WD_Notebook", NOTEBOOK)

    # стопка бумаг и свиток на полке-крыше слева
    bm = bmesh.new()
    zs = ht
    for k in range(9):
        L.add_cube(bm, (0.24, 0.17, 0.006), (0, 0, 0.003), 0,
                   L.rot_matrix(rz=math.radians(rnd.uniform(-12, 12)), loc=(-0.38 + rnd.uniform(-0.015, 0.015), 0.2 + rnd.uniform(-0.01, 0.01), zs + k * 0.0075)))
    L.add_cube(bm, (0.22, 0.15, 0.004), (0, 0, 0.002), 0, L.rot_matrix(rz=math.radians(25), loc=(-0.25, 0.16, zs + 0.01)))
    scroll(bm, 0.2, 0.024, L.rot_matrix(rz=math.radians(-8), loc=(-0.12, 0.22, zs + 0.024)), 1, 2)
    L.new_object(col, "Papers_Top", bm, [m_paper, m_scroll, m_rod])

    # свеча на полке справа
    m_wax = L.material("WD_Wax", WAX, rough=0.6)
    m_wick = L.material("WD_Wick", WICK)
    bm = bmesh.new()
    flame = melted_candle(bm, rnd, (0.33, 0.2, ht), 0.035, 0.13)
    ob = L.new_object(col, "Candle", bm, [m_wax, m_wick])
    for f in ob.data.polygons:
        f.use_smooth = True

    # свитки в нише
    bm = bmesh.new()
    scroll(bm, 0.3, 0.026, L.rot_matrix(rz=math.radians(4), loc=(-0.02, 0.2, Z + 0.026)), 0, 1)
    scroll(bm, 0.28, 0.024, L.rot_matrix(rz=math.radians(-6), loc=(0.0, 0.17, Z + 0.074)), 0, 1)
    L.new_object(col, "Scrolls_Cubby", bm, [m_scroll, m_rod])

    # на столе: свитки с листами слева, чернильница с пером, тетрадь, листы справа
    bm = bmesh.new()
    for k, (x, y, a) in enumerate(((-0.3, -0.12, 20), (-0.24, -0.2, -10), (0.38, 0.02, -15), (0.42, -0.04, 8))):
        L.add_cube(bm, (0.2, 0.15, 0.003), (0, 0, 0.0015), 0, L.rot_matrix(rz=math.radians(a), loc=(x, y, Z + k * 0.0032)))
    scroll(bm, 0.24, 0.027, L.rot_matrix(rz=math.radians(-28), loc=(-0.31, -0.08, Z + 0.033)), 1, 2)
    scroll(bm, 0.22, 0.025, L.rot_matrix(rz=math.radians(-18), loc=(-0.26, -0.2, Z + 0.03)), 1, 2)
    L.new_object(col, "Papers_Desk", bm, [m_paper, m_scroll, m_rod])

    bm = bmesh.new()
    ix, iy = -0.2, 0.0
    L.add_cyl(bm, 0.05, 0.055, 0.06, (ix, iy, Z + 0.03), seg=8, mi=0)            # гранёная чернильница
    L.add_cyl(bm, 0.055, 0.028, 0.02, (ix, iy, Z + 0.07), seg=8, mi=0)
    L.add_cyl(bm, 0.028, 0.03, 0.018, (ix, iy, Z + 0.088), seg=8, mi=0)
    qm = L.rot_matrix(ry=math.radians(22), rz=math.radians(-60), loc=(ix + 0.005, iy, Z + 0.09))
    L.add_cyl(bm, 0.0035, 0.003, 0.32, (0, 0, 0.13), seg=5, mi=1, matrix=qm)
    vs = L.add_blob(bm, (0.06, 0.016, 0.26), (0, 0, 0), 1, subdiv=2)
    for v in vs:
        t = (v.co.z + 0.13) / 0.26
        v.co.y += 0.014 * math.sin(t * math.pi)
        v.co = qm @ (v.co + Vector((0.016, 0, 0.19)))
    L.new_object(col, "Inkpot", bm, [m_inkpot, m_feather])

    # раскрытая тетрадь
    bx, by, brot = 0.08, -0.06, math.radians(-10)
    bw, bd = 0.14, 0.2
    rot = Matrix.Rotation(brot, 4, 'Z')
    for s in (-1, 1):
        def warp(co, size, s=s):
            u = (co.x * s + size[0] / 2) / size[0]
            if co.z > 0:
                co.z += 0.01 * math.sin(math.pi * min(u * 1.25, 1)) - 0.008 * (1 - u) ** 4
            return co
        c = rot @ Vector((bx + s * (bw / 2 + 0.005), by, 0)) + Vector((0, 0, Z + 0.008 + 0.009))
        ob = L.board(col, f"NotebookPages_{s}", (bw, bd - 0.016, 0.018), c, m_page, cuts=(5, 0, 0), warp=warp,
                     rot=(0, s * math.radians(-3), brot))
        L.box_uv(ob, grain=1)
    bm = bmesh.new()
    mb = Matrix.Translation((bx, by, Z)) @ Matrix.Rotation(brot, 4, 'Z')
    for s in (-1, 1):
        L.add_cube(bm, (bw + 0.024, bd + 0.02, 0.01), (s * (bw / 2 + 0.01), 0, 0.005), 0, mb)
    L.add_cube(bm, (0.024, bd + 0.014, 0.012), (0, 0, 0.006), 0, mb)
    L.new_object(col, "NotebookCover", bm, [m_nb])

    # листы справа на столе у надстройки
    bm = bmesh.new()
    for k in range(3):
        L.add_cube(bm, (0.2, 0.15, 0.003), (0, 0, 0.0015), 0,
                   L.rot_matrix(rz=math.radians(rnd.uniform(-20, 5)), loc=(0.3 + k * 0.02, 0.0 - k * 0.012, Z + k * 0.0035)))
    L.new_object(col, "Papers_Right", bm, [m_page])
    return sc, flame


sc, flame = build()
apply_mods(sc)
print("TRIS", tri_count(sc))
EXPORT = globals().get("EXPORT") or L.want_export()
# Толстый контур (0.05) на этом столе не годится: у вогнутых шеек ножек — чёрные полосы, у надстройки — клинья в щелях.
FRAME = ()   # проверено: толстый контур столешницы/полки давал чёрные клинья в щелях надстройки — стол целиком в тонком
result = L.finish(sc, "WritingDesk_Stump", P, FRAME, CONCEPT_DIR, target=(0, 0, 0.5), dist=3.4, views=(-34, 34), height=0.38,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "sockets": {"Flame": flame}})
print("RESULT", result)
