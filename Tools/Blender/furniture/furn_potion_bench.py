"""Зельеварный верстак (концепт: Concepts/Furniture/furn_potion_bench.jpg, папка ArtSource: furn_potion_bench).

Тяжёлый верстак: столешница из трёх толстых досок, четыре столба-ноги с расширением книзу и нагелями, нижние
перекладины и полка (на ней ящик с бутылками, мешки, свёрток, колбы), царга с двумя расписными ящиками,
на правом торце — тиски (деревянная губка, железный винт с воротком) и торцевой брус.
Сверху: перегонный куб (стеклянная колба на треноге над латунной горелкой, точка Flame — фитиль горелки),
круглые колбы и бутылки с цветными зельями, ступка с пестиком, весы, стопка мисок, плошки с травами,
пучки трав, раскрытая книга, рассыпанные листики. Все размеры — в P.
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
    W=1.6, D=0.62, top_t=0.09, Z=0.9,        # столешница
    planks=3, gap=0.012,
    leg=(0.12, 0.14), leg_x=0.62, leg_y=0.22, leg_flare=0.035,
    shelf_z=0.24, shelf_t=0.04,
    apron_h=0.17, drawer_w=0.44, drawer_h=0.14, drawers_x=(-0.22, 0.26),
    seed=33,
    ink=0.05, ink_fine=0.012,
)
WOOD = (0.88, 0.58, 0.30)
WOOD_DARK = (0.50, 0.30, 0.15)
TEAL = (0.42, 0.63, 0.56)
OCHRE = (0.93, 0.64, 0.24)
IRON = (0.42, 0.42, 0.44)
BRASS = (0.80, 0.62, 0.28)
GLASS = (0.60, 0.66, 0.62)
CORK = (0.66, 0.46, 0.28)
STONE = (0.62, 0.62, 0.60)
BOWL = (0.48, 0.52, 0.46)
SACK = (0.62, 0.50, 0.36)
CLOTH = (0.55, 0.52, 0.34)
HERB = (0.45, 0.55, 0.25)
HERB2 = (0.88, 0.58, 0.24)
PAPER = (0.92, 0.84, 0.66)
LEATHER = (0.30, 0.36, 0.30)
WICK = (0.15, 0.12, 0.10)
POTIONS = [(0.92, 0.45, 0.16), (0.48, 0.72, 0.66), (0.96, 0.70, 0.22), (0.86, 0.36, 0.18), (0.62, 0.70, 0.40)]
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/furn_potion_bench"
VERSION = "v5"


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
        k = sum(len(p.vertices) - 2 for p in me.polygons)
        n += k
        if k > 300:
            print("  tris", o.name, k)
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


def lathe(bm, prof, c, seg=12, mat_fn=None, cap0=True, cap1=True, smooth=True):
    """Тело вращения: prof — [(z, r)] снизу вверх (z от c.z); mat_fn(z_mid) → индекс материала полосы."""
    cx, cy, cz = c
    rows = []
    for z, r in prof:
        rows.append([bm.verts.new((cx + math.cos(2 * math.pi * j / seg) * r, cy + math.sin(2 * math.pi * j / seg) * r, cz + z))
                     for j in range(seg)])
    faces = []
    for i in range(len(rows) - 1):
        mi = mat_fn((prof[i][0] + prof[i + 1][0]) / 2) if mat_fn else 0
        for j in range(seg):
            j1 = (j + 1) % seg
            f = bm.faces.new((rows[i][j], rows[i][j1], rows[i + 1][j1], rows[i + 1][j]))
            f.material_index = mi
            f.smooth = smooth
            faces.append(f)
    for flag, row, z in ((cap0, rows[0], prof[0][0]), (cap1, rows[-1], prof[-1][0])):
        if flag and prof[[0, -1][row is rows[-1]]][1] > 1e-4:
            f = bm.faces.new(row)
            f.material_index = mat_fn(z) if mat_fn else 0
            faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


def round_flask(bm, c, r, level, neck_r, neck_h, liq_mi, glass_mi=0, cork_mi=1, seg=10):
    """Круглая колба: шар (низ приплюснут) с жидкостью до уровня level (доля высоты шара), горлышко, пробка."""
    prof = []
    n = 7
    for i in range(n + 1):
        a = -math.pi / 2 + math.pi * i / n
        z = r + math.sin(a) * r
        rr = max(math.cos(a) * r, neck_r if i == n else 0.0)
        if i == 0:
            rr = r * 0.45
            z = 0.0
        prof.append((z, rr))
    prof[-1] = (prof[-1][0] - r * 0.05, neck_r)
    prof.append((2 * r + neck_h, neck_r * 0.95))
    prof.append((2 * r + neck_h + 0.006, neck_r * 1.25))
    zl = 2 * r * level
    lathe(bm, prof, c, seg=seg, mat_fn=lambda z: liq_mi if z < zl else glass_mi, cap1=False)
    x, y, z0 = c
    L.add_cyl(bm, neck_r * 1.1, neck_r * 1.25, 0.03, (x, y, z0 + 2 * r + neck_h + 0.012), seg=8, mi=cork_mi)
    return (x, y, z0 + 2 * r + neck_h + 0.03)


def bottle(bm, c, r, h, neck_r, neck_h, level, liq_mi, glass_mi=0, cork_mi=1, seg=8):
    """Бутылка: цилиндр с плечиками, горлышко, пробка; жидкость — нижняя часть тела."""
    prof = [(0.0, r * 0.92), (0.01, r), (h * 0.72, r), (h * 0.86, r * 0.75), (h, neck_r), (h + neck_h, neck_r), (h + neck_h + 0.005, neck_r * 1.2)]
    zl = h * level
    lathe(bm, prof, c, seg=seg, mat_fn=lambda z: liq_mi if z < zl else glass_mi, cap1=False)
    x, y, z0 = c
    L.add_cyl(bm, neck_r * 1.05, neck_r * 1.3, 0.035, (x, y, z0 + h + neck_h + 0.015), seg=8, mi=cork_mi)


def herb_bundle(bm, rnd, c, ang, length, leaf_mi, stem_mi):
    """Пучок трав лежит на столе: стебли веером, перевязка, листья на концах."""
    m = L.rot_matrix(rz=ang, loc=c)
    for k in range(5):
        a = (k - 2) * 0.12
        ln = length * rnd.uniform(0.8, 1.0)
        mm = m @ L.rot_matrix(rz=a)
        L.add_cyl(bm, 0.004, 0.003, ln, (0, 0, 0), seg=4, mi=stem_mi, matrix=mm @ L.rot_matrix(ry=math.pi / 2, loc=(ln / 2, 0, 0.006)))
        for t in (0.6, 0.8, 1.0):
            L.add_blob(bm, (0.055, 0.026, 0.01), (0, 0, 0), leaf_mi, subdiv=0,
                       matrix=mm @ L.rot_matrix(rz=rnd.uniform(-0.6, 0.6), loc=(ln * t, rnd.uniform(-0.01, 0.01), 0.012)))
    L.add_cyl(bm, 0.016, 0.016, 0.018, (0, 0, 0), seg=8, mi=stem_mi, matrix=m @ L.rot_matrix(ry=math.pi / 2, loc=(length * 0.2, 0, 0.01)))


# ---------------------------------------------------------------- предмет
def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("PotionBench")
    col = sc.collection
    m_wood = L.material("PB_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_dark = L.material("PB_WoodDark", WOOD_DARK, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_iron = L.material("PB_Iron", IRON, rough=0.5)
    m_brass = L.material("PB_Brass", BRASS, rough=0.4)
    wood_objs = []
    W, D, T, Z = P['W'], P['D'], P['top_t'], P['Z']
    zt0 = Z - T
    lw, ld = P['leg']
    lx, ly = P['leg_x'], P['leg_y']

    # --- столешница: три толстые доски с щелями, неровные торцы ---
    n = P['planks']
    pw = (D - (n - 1) * P['gap']) / n
    for k in range(n):
        y = -D / 2 + pw / 2 + k * (pw + P['gap'])
        dz = rnd.uniform(-0.006, 0.006)
        ph = rnd.uniform(0, 6)

        def warp(co, size, ph=ph):
            co.z += 0.005 * math.sin(co.x * 4.0 + ph) * (1 if co.z > 0 else 0.3)
            if abs(co.x) > size[0] / 2 - 0.001:
                co.x += math.copysign(0.02 * math.sin(co.y * 30 + ph), co.x)   # неровный торец
            return co
        wood_objs.append(L.board(col, f"Top_{k}", (W + rnd.uniform(-0.03, 0.03), pw, T), (rnd.uniform(-0.015, 0.015), y, zt0 + T / 2 + dz),
                                 m_wood, cuts=(6, 1, 0), warp=warp))

    # --- ноги-столбы с расширением книзу и нагелями ---
    for sx in (-1, 1):
        for sy in (-1, 1):
            def warp_leg(co, size, sx=sx):
                t = (co.z + size[2] / 2) / size[2]
                co.x += math.copysign(P['leg_flare'] * (1 - t) ** 2, co.x) if co.x * sx > 0 else 0.0
                return co
            wood_objs.append(L.board(col, f"Leg_{sx}{sy}", (lw, ld, zt0), (sx * lx, sy * ly, zt0 / 2), m_wood, cuts=(0, 0, 6), warp=warp_leg))
    # нагели (торчащие шипы на ногах) — на передних гранях
    bm = bmesh.new()
    for sx in (-1, 1):
        for zz in (0.13, zt0 - 0.08):
            L.add_cube(bm, (0.035, 0.02, 0.05), (sx * lx, -ly - ld / 2 - 0.006, zz), 0)
    pegs = L.new_object(col, "Pegs", bm, [m_dark])

    # --- перекладины и нижняя полка ---
    for sx in (-1, 1):
        wood_objs.append(L.board(col, f"Rail_End{sx}", (0.07, 2 * ly - ld + 0.02, 0.09), (sx * lx, 0, 0.11), m_wood))
        wood_objs.append(L.board(col, f"Rail_EndTop{sx}", (0.06, 2 * ly - ld + 0.02, P['apron_h']), (sx * lx, 0, zt0 - P['apron_h'] / 2), m_wood))
    for sy in (-1, 1):
        wood_objs.append(L.board(col, f"Rail_Long{sy}", (2 * lx - lw + 0.02, 0.06, 0.08), (0, sy * ly, P['shelf_z'] - P['shelf_t'] - 0.04), m_wood))
    sh_planks = 3
    spw = (2 * ly + ld - 0.04) / sh_planks
    for k in range(sh_planks):
        y = -ly - ld / 2 + 0.02 + spw * (k + 0.5)
        wood_objs.append(L.board(col, f"Shelf_{k}", (2 * lx - lw - 0.004, spw - 0.008, P['shelf_t']), (0, y, P['shelf_z'] - P['shelf_t'] / 2), m_wood))

    # --- царга с двумя ящиками ---
    ah = P['apron_h']
    ay = -ly - ld / 2 + 0.012                # царга почти заподлицо с ногами — ящики видны из-под столешницы
    dw, dh = P['drawer_w'], P['drawer_h']
    m_df = L.material("PB_DrawerFront", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)

    def zig(nt, u, v, col_off=0.0):
        # u = x (м), v = z (м) на лицевой грани (box_uv grain=2): зигзаг по горизонтали, только в поле ящика
        tri = mth(nt, 'MULTIPLY', mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', mth(nt, 'FRACT', mth(nt, 'MULTIPLY', u, 12.0)), 0.5)), 2.0)
        zz = mth(nt, 'SUBTRACT', v, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', tri, 0.5), 0.03))
        line = mth(nt, 'LESS_THAN', mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', zz, col_off)), 0.0055)
        return mth(nt, 'MULTIPLY', line, mth(nt, 'MULTIPLY', mth(nt, 'LESS_THAN', mth(nt, 'ABSOLUTE', u), dw / 2 - 0.09),
                                              mth(nt, 'LESS_THAN', mth(nt, 'ABSOLUTE', v), dh / 2 - 0.01)))

    def knob_gap(nt, u, v):
        return mth(nt, 'LESS_THAN', mth(nt, 'ABSOLUTE', u), 0.05)
    paint(m_df, [(TEAL, lambda nt, u, v: mth(nt, 'MULTIPLY', zig(nt, u, v, 0.0), mth(nt, 'GREATER_THAN', mth(nt, 'ABSOLUTE', u), 0.05))),
                 (OCHRE, lambda nt, u, v: mth(nt, 'MULTIPLY', zig(nt, u, v, 0.022), mth(nt, 'GREATER_THAN', mth(nt, 'ABSOLUTE', u), 0.05)))])
    xs = sorted(P['drawers_x'])
    xl, xr = -lx + lw / 2, lx - lw / 2
    edges = [xl] + [e for x in xs for e in (x - dw / 2, x + dw / 2)] + [xr]
    for i in range(0, len(edges), 2):
        a, b = edges[i], edges[i + 1]
        if b - a > 0.005:
            wood_objs.append(L.board(col, f"Apron_F{i}", (b - a, 0.03, ah), ((a + b) / 2, ay, zt0 - ah / 2), m_wood))
    for x in xs:
        for zz in ((ah - dh) / 4, ah - (ah - dh) / 4):
            wood_objs.append(L.board(col, f"Apron_R{x}{zz:.2f}", (dw, 0.03, (ah - dh) / 2), (x, ay, zt0 - zz), m_wood))
    wood_objs.append(L.board(col, "Apron_Back", (2 * lx - lw, 0.03, ah), (0, ly, zt0 - ah / 2), m_wood))
    drawers = []
    for i, x in enumerate(xs):
        bm = bmesh.new()
        t = 0.014
        depth = 0.42
        L.add_cube(bm, (dw - 0.02, depth, t), (0, depth / 2, -dh / 2 + t / 2), 0)
        for s in (-1, 1):
            L.add_cube(bm, (t, depth, dh - 0.01), (s * (dw / 2 - 0.01 - t / 2), depth / 2, 0), 0)
        L.add_cube(bm, (dw - 0.02, t, dh - 0.01), (0, depth - t / 2, 0), 0)
        L.add_cyl(bm, 0.02, 0.024, 0.02, (0, 0, 0), seg=10, mi=1, matrix=L.rot_matrix(rx=math.pi / 2, loc=(0, -0.028, 0)))
        L.add_blob(bm, (0.05, 0.035, 0.05), (0, -0.045, 0), 1)
        ob = L.new_object(col, f"DrawerBox_{i}", bm, [m_dark, m_wood])
        ob.location = (x, ay - 0.016, zt0 - ah / 2)
        fr = L.board(col, f"Drawer_{i}", (dw - 0.008, 0.03, dh - 0.006), (x, ay - 0.022, zt0 - ah / 2), m_df)
        L.box_uv(fr, grain=2)
        L.bevel(fr, 0.005, 1)
        drawers.append(fr)

    # --- тиски на правом торце и торцевой брус ---
    ex = W / 2 + 0.03
    wood_objs.append(L.board(col, "Top_EndCap", (0.1, D + 0.04, 0.13), (ex + 0.02, 0, Z - 0.13 / 2 + 0.03), m_wood))
    # передние тиски у правой ноги: деревянная губка, винт к зрителю (−Y), вороток вниз
    bm = bmesh.new()
    vx, vy = lx + 0.04, -ly - ld / 2
    zv = Z - 0.13 - 0.12
    L.add_cube(bm, (0.17, 0.08, 0.3), (vx, vy - 0.04, zv), 0)
    L.add_cyl(bm, 0.05, 0.05, 0.02, (0, 0, 0), seg=12, mi=1, matrix=L.rot_matrix(rx=math.pi / 2, loc=(vx, vy - 0.09, zv - 0.03)))
    L.add_cyl(bm, 0.022, 0.022, 0.1, (0, 0, 0), seg=10, mi=1, matrix=L.rot_matrix(rx=math.pi / 2, loc=(vx, vy - 0.14, zv - 0.03)))
    L.add_cyl(bm, 0.036, 0.036, 0.05, (0, 0, 0), seg=10, mi=1, matrix=L.rot_matrix(rx=math.pi / 2, loc=(vx, vy - 0.2, zv - 0.03)))
    L.add_cyl(bm, 0.012, 0.012, 0.3, (vx, vy - 0.215, zv - 0.08), seg=8, mi=1)               # вороток
    for zz in (zv + 0.07, zv - 0.23):
        L.add_blob(bm, (0.035, 0.035, 0.035), (vx, vy - 0.215, zz), 1)
    L.add_cube(bm, (0.025, 0.04, 0.05), (ex + 0.02, 0.15, Z - 0.03), 0)                              # нагель бруса
    vise = L.new_object(col, "Vise", bm, [m_wood, m_iron])

    for ob in wood_objs:
        L.box_uv(ob, grain=0 if not ob.name.startswith(("Leg", "Rail_End")) else 2, offset=(rnd.random(), rnd.random()))
        L.bevel(ob, 0.008, 1)
    L.box_uv(vise, grain=2)

    # ------------------------------------------------------------ стекло и зелья
    m_glass = L.material("PB_Glass", GLASS, rough=0.3)
    m_cork = L.material("PB_Cork", CORK)
    m_liq = [L.material(f"PB_Potion{i}", c, rough=0.25, emission=tuple(x * 0.12 for x in c)) for i, c in enumerate(POTIONS)]
    mats_glass = [m_glass, m_cork] + m_liq
    zt = Z
    bm = bmesh.new()
    round_flask(bm, (-0.68, -0.12, zt), 0.1, 0.68, 0.026, 0.06, 2 + 0)
    bottle(bm, (-0.58, 0.07, zt), 0.045, 0.14, 0.018, 0.05, 0.6, 2 + 1)
    round_flask(bm, (-0.08, -0.06, zt), 0.085, 0.65, 0.024, 0.08, 2 + 3)
    round_flask(bm, (0.07, 0.03, zt), 0.08, 0.62, 0.022, 0.09, 2 + 1)
    round_flask(bm, (0.2, 0.1, zt), 0.09, 0.66, 0.028, 0.12, 2 + 2)
    bottle(bm, (0.3, 0.2, zt), 0.05, 0.2, 0.02, 0.06, 0.75, 2 + 0)
    # под полкой
    zs = P['shelf_z']
    round_flask(bm, (0.32, -0.05, zs), 0.075, 0.62, 0.022, 0.06, 2 + 2)
    round_flask(bm, (0.48, 0.02, zs), 0.07, 0.62, 0.02, 0.06, 2 + 0)
    bottle(bm, (0.2, -0.1, zs), 0.032, 0.12, 0.014, 0.04, 0.7, 2 + 4)
    L.new_object(col, "Glassware", bm, mats_glass)

    # --- перегонный куб: колба на треноге над горелкой, отводная трубка ---
    ax, ay2 = -0.36, 0.02
    bm = bmesh.new()
    round_flask(bm, (ax, ay2, zt + 0.17), 0.1, 0.5, 0.03, 0.06, 5 + 2, glass_mi=0, cork_mi=3)
    flame = (ax, ay2, zt + 0.095)
    L.add_torus(bm, 0.085, 0.008, (ax, ay2, zt + 0.17), seg=16, ring=5, mi=1)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        p0 = Vector((ax + math.cos(a) * 0.085, ay2 + math.sin(a) * 0.085, zt + 0.17))
        p1 = Vector((ax + math.cos(a) * 0.13, ay2 + math.sin(a) * 0.13, zt))
        pts = [p0.lerp(p1, t / 4) for t in range(5)]
        tube(bm, pts, [0.007] * 5, seg=5, mi=1)
    lathe(bm, [(0, 0.05), (0.04, 0.055), (0.055, 0.04), (0.065, 0.015), (0.075, 0.012)], (ax, ay2, zt), seg=12,
          mat_fn=lambda z: 2)                                                                               # латунная горелка
    L.add_cyl(bm, 0.004, 0.003, 0.02, (ax, ay2, zt + 0.085), seg=5, mi=4)   # фитиль горелки
    tp = catmull([Vector((ax, ay2, zt + 0.43)), Vector((ax + 0.02, ay2, zt + 0.52)), Vector((ax + 0.12, ay2 - 0.01, zt + 0.5)),
                  Vector((ax + 0.3, ay2 - 0.03, zt + 0.42))], 10)
    tube(bm, tp, [0.016 - 0.007 * i / 9 for i in range(10)], seg=8, mi=1)
    L.new_object(col, "Alembic", bm, [m_glass, m_iron, m_brass, m_cork, L.material("PB_Wick", WICK)] + m_liq)

    # --- ступка, весы, миски ---
    m_stone = L.material("PB_Stone", STONE, rough=0.9)
    m_bowl = L.material("PB_Bowl", BOWL, rough=0.8)
    m_dirt = L.material("PB_Powder", (0.42, 0.30, 0.20))
    bm = bmesh.new()
    mx, my = 0.33, -0.1
    lathe(bm, [(0, 0.06), (0.02, 0.075), (0.07, 0.092), (0.095, 0.095), (0.1, 0.085), (0.075, 0.07)], (mx, my, zt), seg=12,
          mat_fn=lambda z: 0, cap1=False)
    L.add_cyl(bm, 0.07, 0.07, 0.005, (mx, my, zt + 0.075), seg=14, mi=2)
    L.add_cyl(bm, 0.02, 0.028, 0.2, (0, 0, 0), seg=8, mi=0, matrix=L.rot_matrix(ry=math.radians(35), loc=(mx + 0.05, my + 0.02, zt + 0.14)))
    for (bx, by, r) in ((-0.2, -0.2, 0.055), (0.0, -0.19, 0.05)):
        lathe(bm, [(0, 0.03), (0.01, 0.045), (0.035, r)], (bx, by, zt), seg=12, mat_fn=lambda z: 1, cap1=False)
        L.add_cyl(bm, r * 0.85, r * 0.85, 0.004, (bx, by, zt + 0.028), seg=10, mi=2)
    for k in range(4):                                                                                   # стопка мисок
        lathe(bm, [(0, 0.05), (0.012, 0.07), (0.035, 0.085)], (0.5, 0.2, zt + k * 0.03), seg=10, mat_fn=lambda z: 1,
              cap1=(k == 3))
    L.new_object(col, "Stoneware", bm, [m_stone, m_bowl, m_dirt])

    bm = bmesh.new()
    sx_, sy_ = 0.64, 0.12
    L.add_cyl(bm, 0.08, 0.09, 0.025, (sx_, sy_, zt + 0.0125), seg=14, mi=0)
    L.add_cyl(bm, 0.012, 0.016, 0.33, (sx_, sy_, zt + 0.19), seg=8, mi=0)
    L.add_blob(bm, (0.035, 0.035, 0.05), (sx_, sy_, zt + 0.37), 0)
    L.add_cyl(bm, 0.002, 0.012, 0.05, (sx_, sy_, zt + 0.415), seg=6, mi=0)
    L.add_cube(bm, (0.36, 0.012, 0.012), (sx_, sy_, zt + 0.33), 0)
    for s in (-1, 1):
        px = sx_ + s * 0.17
        for k in range(3):
            a = 2 * math.pi * k / 3
            p0 = Vector((px, sy_, zt + 0.33))
            p1 = Vector((px + math.cos(a) * 0.06, sy_ + math.sin(a) * 0.06, zt + 0.17))
            tube(bm, [p0, p0.lerp(p1, 0.5), p1], [0.0025] * 3, seg=4, mi=0, smooth=False)
        lathe(bm, [(0, 0.03), (0.01, 0.05), (0.025, 0.07)], (px, sy_, zt + 0.15), seg=14, mat_fn=lambda z: 0, cap1=False)
    L.new_object(col, "Scales", bm, [m_brass])

    # --- книга, травы, листики ---
    m_paper = L.material("PB_Paper", PAPER)
    m_leather = L.material("PB_Leather", LEATHER)
    m_herb = L.material("PB_Herb", HERB)
    m_herb2 = L.material("PB_Herb2", HERB2)
    m_stem = L.material("PB_Stem", (0.55, 0.50, 0.30))
    bm = bmesh.new()
    mb = L.rot_matrix(rz=math.radians(-12), loc=(0.48, -0.02, zt))
    L.add_cube(bm, (0.26, 0.18, 0.01), (0, 0, 0.005), 1, mb)
    for s in (-1, 1):
        L.add_cube(bm, (0.115, 0.165, 0.018), (s * 0.06, 0, 0.018), 0, mb @ L.rot_matrix(ry=s * math.radians(-4)))
    herb_bundle(bm, rnd, (-0.52, -0.2, zt), math.radians(-15), 0.24, 2, 4)
    herb_bundle(bm, rnd, (0.6, -0.12, zt), math.radians(160), 0.22, 3, 4)
    for k in range(10):
        x = rnd.uniform(-0.6, 0.65)
        y = rnd.uniform(-0.28, -0.12)
        L.add_blob(bm, (0.04, 0.022, 0.005), (x, y, zt + 0.003), 2 if rnd.random() < 0.7 else 3, matrix=L.rot_matrix(rz=rnd.uniform(0, 6.28)), subdiv=0)
    for (bx, by) in ((-0.2, -0.2), (0.0, -0.19)):                                                     # травы в плошках
        for k in range(4):
            L.add_blob(bm, (0.04, 0.02, 0.012), (bx + rnd.uniform(-0.02, 0.02), by + rnd.uniform(-0.02, 0.02), zt + 0.035), 2,
                       matrix=L.rot_matrix(rz=rnd.uniform(0, 6.28), ry=0.3), subdiv=0)
    L.new_object(col, "Herbs", bm, [m_paper, m_leather, m_herb, m_herb2, m_stem])

    # --- под полкой: ящик с бутылками, мешки, свёрток ---
    m_sack = L.material("PB_Sack", SACK)
    m_cloth = L.material("PB_Cloth", CLOTH)
    bm = bmesh.new()
    cx, cy, cw, cd, ch = -0.38, 0.0, 0.34, 0.28, 0.17
    cm = L.rot_matrix(rz=math.radians(4), loc=(cx, cy, zs))
    L.add_cube(bm, (cw, cd, 0.014), (0, 0, 0.007), 0, cm)
    for s in (-1, 1):
        for zz in (0.04, 0.12):
            L.add_cube(bm, (cw, 0.016, 0.065), (0, s * (cd / 2 - 0.008), zz), 0, cm)
            L.add_cube(bm, (0.016, cd, 0.065), (s * (cw / 2 - 0.008), 0, zz), 0, cm)
    for k, (bx, by) in enumerate(((-0.09, 0.03), (0.0, -0.04), (0.08, 0.05))):
        p = cm @ Vector((bx, by, 0.014))
        bottle(bm, tuple(p), 0.03, 0.16, 0.012, 0.04, 0.8, 3 + k % 2, glass_mi=2, cork_mi=1)
    L.new_object(col, "Crate", bm, [m_dark, m_cork, m_glass] + m_liq[:2])
    bm = bmesh.new()
    for (sx2, sy2, s) in ((0.02, 0.04, 1.0), (0.16, 0.1, 0.85)):
        L.add_blob(bm, (0.2 * s, 0.17 * s, 0.17 * s), (sx2, sy2, zs + 0.08 * s), 0, subdiv=2)
        L.add_cyl(bm, 0.03 * s, 0.045 * s, 0.05 * s, (sx2, sy2, zs + 0.18 * s), seg=8, mi=0)
        L.add_torus(bm, 0.032 * s, 0.008, (sx2, sy2, zs + 0.165 * s), seg=10, ring=4, mi=1)
    L.add_cyl(bm, 0.05, 0.05, 0.3, (0, 0, 0), seg=10, mi=1, matrix=L.rot_matrix(ry=math.pi / 2, rz=math.radians(20), loc=(-0.12, -0.08, zs + 0.05)))
    ob = L.new_object(col, "Sacks", bm, [m_sack, m_cloth])
    for f in ob.data.polygons:
        f.use_smooth = True
    return sc, flame


sc, flame = build()
apply_mods(sc)
print("TRIS", tri_count(sc))
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Top", "Leg")
result = L.finish(sc, "PotionBench", P, FRAME, CONCEPT_DIR, target=(0.05, 0, 0.5), dist=3.9, views=(-30, 30), height=0.62,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "sockets": {"Flame": flame}})
print("RESULT", result)
