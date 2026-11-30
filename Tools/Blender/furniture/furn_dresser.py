"""Кухонный буфет (концепт: Concepts/Furniture/furn_dresser.jpg, папка ArtSource: furn_dresser). В Unity — «Dresser».

Низ — тумба с двумя филёнчатыми дверцами (петли, ручки-скобы), сверху столешница; над ней — открытая горка
с двумя полками, фигурными боковинами и аркой, кривой карниз. На полках — глиняные тарелки, чашки, миски,
кувшины, банки под тряпичными крышками; сбоку на гвозде — связка чеснока.
Расписные полосы (зелёная волна с охристыми точками) — текстура на планках, не отдельные тела (иначе контур
каждой полоски стал бы толстой чёрной змейкой). Все размеры — в P.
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
    W=1.04, D=0.46, base_h=0.86,            # тумба: ширина по боковинам, глубина, высота боковин
    side_t=0.075, side_flare=0.05, foot_arch=0.085,   # боковины тумбы: толщина, расширение книзу, вырез между ножками
    counter=(1.14, 0.52, 0.06),            # столешница
    rail_lo=(0.085, 0.165), rail_hi=(0.775, 0.86),     # нижняя и верхняя царги спереди (z от/до)
    door_t=0.035, door_gap=0.012,
    hutch_y=(-0.07, 0.23), hutch_h=0.9,   # горка: глубина (y от/до), высота боковин над столешницей
    hside_t=0.065, hside_flare=0.085,     # боковины горки: толщина, вынос фигурного низа вперёд
    shelf_tops=(1.19, 1.45), shelf_t=0.035,
    apron=(1.67, 1.805), apron_arch=0.05,
    cornice=(1.2, 0.42, 0.075), cornice_tilt_deg=-3.8, molding=(1.12, 0.36, 0.035),
    back_planks=5, back_t=0.02,
    lean=0.012,
    seed=5,
    ink=0.05, ink_fine=0.012,
)
WOOD = (0.86, 0.56, 0.24)
WOOD_BACK = (0.52, 0.31, 0.15)
WOOD_PANEL = (0.86, 0.58, 0.26)
IRON = (0.24, 0.21, 0.19)
ORN_GREEN = (0.40, 0.58, 0.44)
ORN_OCHRE = (0.88, 0.64, 0.26)
CLAY = (0.68, 0.38, 0.24)
CLAY_DARK = (0.48, 0.28, 0.19)
CREAM = (0.86, 0.80, 0.68)
TEALGREY = (0.56, 0.63, 0.57)
OLIVE = (0.55, 0.56, 0.36)
HONEY = (0.55, 0.32, 0.18)
RAG = (0.80, 0.72, 0.52)
GARLIC = (0.93, 0.89, 0.80)
STRAW = (0.72, 0.62, 0.40)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/furn_dresser"


# ---------------------------------------------------------------- свои помощники (furn_lib не трогаем)
def lathe(bm, prof, center=(0, 0, 0), seg=12, mi=0, matrix=None, mi_list=None, smooth=True):
    """Тело вращения вокруг локальной Z: prof — [(r, z), ...] снизу вверх (r=0 — точка на оси). Замкнутое."""
    rings = []
    for r, z in prof:
        if r < 1e-5:
            pts = [Vector((0, 0, z))]
        else:
            pts = [Vector((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)]
        ring = []
        for p in pts:
            if matrix is not None:
                p = matrix @ p
            ring.append(bm.verts.new(p + Vector(center)))
        rings.append(ring)
    faces = []
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        m = mi_list[i] if mi_list else mi
        fs = []
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            fs = [bm.faces.new((a[0], b[(k + 1) % seg], b[k])) for k in range(seg)]
        elif len(b) == 1:
            fs = [bm.faces.new((a[k], a[(k + 1) % seg], b[0])) for k in range(seg)]
        else:
            fs = [bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k])) for k in range(seg)]
        for f in fs:
            f.material_index = m
        faces += fs
    for ring, m in ((rings[0], mi_list[0] if mi_list else mi), (rings[-1], mi_list[-1] if mi_list else mi)):
        if len(ring) > 1:
            f = bm.faces.new(ring)
            f.material_index = m
            faces.append(f)
    for f in faces:
        f.smooth = smooth
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def flat_poly(bm, pts, matrix, thick, mi=0):
    lo = [bm.verts.new(matrix @ Vector((x, y, 0.0))) for x, y in pts]
    hi = [bm.verts.new(matrix @ Vector((x, y, thick))) for x, y in pts]
    faces = [bm.faces.new(hi), bm.faces.new(list(reversed(lo)))]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        faces.append(bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def ornament_material(name, size_m, base, waves, line_w=0.012, dots=True):
    """Планка с росписью: дерево (полосы волокон) + зелёная волна + охристые точки — в одной картинке.
    size_m — (ширина, высота) лицевой грани в метрах; картинка ложится на неё целиком (planar_uv)."""
    import numpy as np
    w = 1024
    h = max(32, int(w * size_m[1] / size_m[0]))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h
    rng = np.random.default_rng(3)
    streak = np.interp(v[:, 0], np.linspace(0, 1, 40), rng.uniform(0.85, 1.1, 40))[:, None]
    grain = 0.93 + 0.07 * np.sin(u * 60 + np.sin(v * 9) * 3) * 0.5
    img = np.ones((h, w, 4), np.float32)
    for c in range(3):
        img[:, :, c] = base[c] * streak * grain
    xm, ym = u * size_m[0], v * size_m[1]
    amp = size_m[1] * 0.18
    wave = size_m[1] * 0.5 + amp * np.sin(2 * math.pi * waves * u)
    mask = np.abs(ym - wave) < line_w / 2
    img[mask, :3] = ORN_GREEN
    if dots:
        for k in range(int(waves * 2)):
            cx = (k + 0.75) / (waves * 2)
            cy = size_m[1] * 0.5 - amp * math.sin(2 * math.pi * waves * cx) * 0.95 * (1 if k % 2 == 0 else 1)
            d = (xm - cx * size_m[0]) ** 2 + (ym - cy) ** 2
            img[d < (line_w * 0.75) ** 2, :3] = ORN_OCHRE
    im = bpy.data.images.get(name) or bpy.data.images.new(name, w, h, alpha=False)
    if im.size[0] != w or im.size[1] != h:
        im.scale(w, h)
    im.pixels.foreach_set(img.ravel())
    im.pack()
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = 0.85
    tn = nt.nodes.new('ShaderNodeTexImage')
    tn.image = im
    nt.links.new(tn.outputs['Color'], bs.inputs['Base Color'])
    nt.links.new(bs.outputs[0], out.inputs[0])
    m.diffuse_color = (*L.srgb(base), 1)
    return m


def planar_uv(ob, size):
    """Развёртка «на лицо» (XZ): вся лицевая грань — квадрат 0..1 картинки."""
    me = ob.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    for p in me.polygons:
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co.x / size[0] + 0.5, co.z / size[1] + 0.5)


def face_matrix(origin, x_axis, up, normal):
    m = Matrix((x_axis, up, normal)).transposed().to_4x4()
    m.translation = Vector(origin)
    return m


# ---------------------------------------------------------------- посуда
PLATE = [(0, 0.0), (0.06, 0.0), (0.1, 0.012), (0.108, 0.02), (0.1, 0.019), (0.062, 0.007), (0, 0.007)]
PLATE_MI = [1, 1, 0, 0, 0, 1, 1]           # 0 — край (обод), 1 — середина
BOWL = [(0, 0), (0.04, 0), (0.075, 0.025), (0.085, 0.052), (0.077, 0.053), (0.066, 0.028), (0.034, 0.01), (0, 0.01)]
CUP = [(0, 0), (0.033, 0), (0.04, 0.012), (0.043, 0.065), (0.037, 0.066), (0.034, 0.012), (0, 0.012)]
MUG = [(0, 0), (0.036, 0), (0.038, 0.09), (0.032, 0.09), (0.03, 0.012), (0, 0.012)]
JAR = [(0, 0), (0.045, 0), (0.062, 0.04), (0.06, 0.1), (0.042, 0.135), (0.046, 0.15), (0.04, 0.156), (0.03, 0.15), (0, 0.15)]
VASE = [(0, 0), (0.045, 0), (0.07, 0.05), (0.072, 0.12), (0.05, 0.17), (0.052, 0.19), (0.044, 0.195), (0.036, 0.19), (0, 0.18)]
POT = [(0, 0), (0.05, 0), (0.065, 0.02), (0.066, 0.11), (0.06, 0.125), (0.062, 0.135), (0, 0.135)]


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("Dresser")
    col = sc.collection
    m_wood = L.material("DR_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_back = L.material("DR_WoodBack", WOOD_BACK, tex="T_wall_planks.jpg")
    m_panel = L.material("DR_Panel", WOOD_PANEL, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_iron = L.material("DR_Iron", IRON, rough=0.6)
    W, D, Hb = P['W'], P['D'], P['base_h']
    T = P['side_t']
    xi = W / 2 - T
    yf = -D / 2
    frame, wood = [], []

    # --- боковины тумбы: толще книзу, снизу вырез между ножками ---
    for s in (-1, 1):
        def warp(co, size, s=s):
            t = (co.z + size[2] / 2) / size[2]
            if co.x * s > 0:
                co.x += s * P['side_flare'] * max(0.0, 0.3 - t) ** 2 / 0.09
            if t < 0.2:                       # вырез между ножками: низ и нижние ряды поднимаются, порядок рядов не ломается
                u = co.y / size[1] + 0.5
                if 0.16 < u < 0.84:
                    co.z += P['foot_arch'] * max(0.0, math.sin(math.pi * (u - 0.16) / 0.68)) ** 0.6 * (1 - t / 0.2)
            return co
        ob = L.board(col, f"Side_{'L' if s < 0 else 'R'}", (T, D, Hb), (s * (W / 2 - T / 2), 0, Hb / 2), m_wood, cuts=(0, 8, 7), warp=warp)
        frame.append(ob)

    # --- спереди: царги, средняя стойка, дверцы с филёнками ---
    r0, r1 = P['rail_lo']

    def warp_lo(co, size):
        if co.z < 0:
            co.z += 0.03 * math.sin(math.pi * (co.x / size[0] + 0.5))
        return co
    wood.append(L.board(col, "RailLo", (2 * xi + 0.01, 0.04, r1 - r0), (0, yf + 0.025, (r0 + r1) / 2), m_wood, cuts=(10, 0, 0), warp=warp_lo))
    h0, h1 = P['rail_hi']
    orn_size = (2 * xi + 0.01, h1 - h0)
    m_orn = ornament_material("DR_OrnRail", orn_size, WOOD, waves=4.5)
    rail_hi = L.board(col, "RailHi", (orn_size[0], 0.04, orn_size[1]), (0, yf + 0.025, (h0 + h1) / 2), m_orn)
    planar_uv(rail_hi, orn_size)
    wood.append(L.board(col, "Mullion", (0.045, 0.04, h0 - r1), (0, yf + 0.025, (r1 + h0) / 2), m_wood))
    wood.append(L.board(col, "Bottom", (2 * xi + 0.01, D - 0.04, 0.03), (0, 0.01, r1 - 0.015), m_wood))
    wood.append(L.board(col, "Back_Low", (2 * xi + 0.01, 0.025, Hb - r0), (0, D / 2 - 0.0125, (Hb + r0) / 2), m_back))

    bm_d = bmesh.new()       # дверцы и филёнки — одно тело (тонкий контур)
    bm_i = bmesh.new()       # петли и ручки
    dw = xi - 0.0225 - P['door_gap']
    dh = h0 - r1 - 2 * P['door_gap']
    dz = (r1 + h0) / 2
    dt = P['door_t']
    for s in (-1, 1):
        cx = s * (0.0225 + P['door_gap'] / 2 + dw / 2)
        L.add_cube(bm_d, (dw, dt, dh), (cx, yf + 0.03, dz), 0)
        # приподнятая филёнка: восьмиугольник с подрезанными углами
        pw, ph, c = dw - 0.11, dh - 0.12, 0.045
        pts = [(-pw / 2 + c, -ph / 2), (pw / 2 - c, -ph / 2), (pw / 2, -ph / 2 + c), (pw / 2, ph / 2 - c),
               (pw / 2 - c, ph / 2), (-pw / 2 + c, ph / 2), (-pw / 2, ph / 2 - c), (-pw / 2, -ph / 2 + c)]
        fm = face_matrix((cx, yf + 0.03 - dt / 2, dz), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)))
        flat_poly(bm_d, pts, fm, 0.012, 1)
        # петли на внешней кромке, ручка-скоба у средней стойки
        ex = s * (xi - 0.004)
        for z in (dz - dh * 0.33, dz + dh * 0.33):
            L.add_cube(bm_i, (0.03, 0.012, 0.075), (ex, yf + 0.03 - dt / 2 - 0.006, z), 0)
            L.add_cyl(bm_i, 0.009, 0.009, 0.085, (ex, yf + 0.03 - dt / 2 - 0.012, z), seg=6, mi=0)
        hx = s * 0.075
        L.add_torus(bm_i, 0.045, 0.008, (hx, yf + 0.03 - dt / 2 - 0.002, dz + 0.02), seg=10, ring=5, mi=0,
                    matrix=L.rot_matrix(rz=math.pi) @ L.rot_matrix(ry=math.pi / 2), arc=math.pi)
    wood.append(L.new_object(col, "Doors", bm_d, [m_wood, m_panel]))
    L.new_object(col, "Hardware", bm_i, [m_iron])

    # --- столешница ---
    cw, cd, ct = P['counter']

    def warp_c(co, size):
        co.z += 0.005 * math.sin(co.x * 6.0) * (1 if co.z > 0 else 0.5)
        if co.y < 0:
            co.y -= 0.008 * math.sin(co.x * 4.0 + 1.0)
        return co
    frame.append(L.board(col, "Counter", (cw, cd, ct), (0, -0.015, Hb + ct / 2), m_wood, cuts=(8, 0, 0), warp=warp_c))
    zc = Hb + ct

    # --- горка: фигурные боковины, задник, полки, арка, карниз ---
    hy0, hy1 = P['hutch_y']
    hd = hy1 - hy0
    HT = P['hside_t']
    hxo = xi + 0.03                                   # внешняя грань боковины горки
    hh = P['hutch_h']
    for s in (-1, 1):
        def warp_h(co, size, s=s):
            t = (co.z + size[2] / 2) / size[2]
            if co.y < 0:
                bump = P['hside_flare'] * max(0.0, 1 - t / 0.22) ** 1.6       # фигурный «завиток» внизу
                top = 0.04 * max(0.0, (t - 0.8) / 0.2) ** 2                    # расширение к арке
                co.y -= bump + top - 0.012 * math.sin(t * 7.0)
            if co.x * s > 0:
                co.x += s * 0.006 * math.sin(t * 5.0)
            return co
        frame.append(L.board(col, f"HSide_{'L' if s < 0 else 'R'}", (HT, hd, hh), (s * (hxo - HT / 2), (hy0 + hy1) / 2, zc + hh / 2), m_wood,
                             cuts=(0, 2, 14), warp=warp_h))
    hxi = hxo - HT
    n = P['back_planks']
    pw = 2 * hxi / n
    for i in range(n):
        frame.append(L.board(col, f"Back_{i}", (pw - 0.004, P['back_t'], hh), (-hxi + pw * (i + 0.5), hy1 - P['back_t'] / 2, zc + hh / 2), m_back))
    st = P['shelf_t']
    for i, z in enumerate(P['shelf_tops']):
        wood.append(L.board(col, f"Shelf_{i}", (2 * hxi + 0.01, hd - 0.03, st), (0, hy0 + hd / 2 + 0.005, z - st / 2), m_wood,
                            rot=(0, math.radians(rnd.uniform(-0.8, 0.8)), 0)))
    a0, a1 = P['apron']
    ap_size = (2 * hxi + 0.01, a1 - a0)
    m_orn2 = ornament_material("DR_OrnApron", ap_size, WOOD, waves=3.5)

    def warp_ap(co, size):
        if co.z < 0:
            u = co.x / size[0] + 0.5
            co.z += P['apron_arch'] * (max(0.0, math.sin(math.pi * u)) ** 0.7) * 0.9 + 0.012 * math.sin(u * 18)
        return co
    apron = L.board(col, "Apron", (ap_size[0], 0.035, ap_size[1]), (0, hy0 - 0.005, (a0 + a1) / 2), m_orn2, cuts=(14, 0, 0), warp=warp_ap)
    planar_uv(apron, ap_size)
    mw, md, mt = P['molding']
    zt = zc + hh
    frame.append(L.board(col, "Cornice_Mold", (mw, md, mt), (0, hy0 + md / 2 - 0.05, zt + mt / 2), m_wood))
    kw, kd, kt = P['cornice']

    def warp_k(co, size):
        co.z += 0.008 * math.sin(co.x * 5.0 + 0.5) * (1 if co.z > 0 else 0.3)
        if co.y < 0:
            co.y -= 0.015 * math.sin(co.x * 3.0)
        return co
    frame.append(L.board(col, "Cornice", (kw, kd, kt), (0.02, hy0 + kd / 2 - 0.08, zt + mt + kt / 2 + 0.012), m_wood, cuts=(10, 0, 0),
                         warp=warp_k, rot=(0, math.radians(P['cornice_tilt_deg']), 0)))

    # --- посуда ---
    mats_d = [L.material("DR_Cream", CREAM, rough=0.5), L.material("DR_Clay", CLAY, rough=0.6), L.material("DR_ClayDark", CLAY_DARK, rough=0.6),
              L.material("DR_TealGrey", TEALGREY, rough=0.5), L.material("DR_Olive", OLIVE, rough=0.6), L.material("DR_Honey", HONEY, rough=0.4),
              L.material("DR_Rag", RAG), L.material("DR_Straw", STRAW), L.material("DR_Garlic", GARLIC, rough=0.7)]
    mats_d += [L.material("DR_PlateMid", (0.66, 0.48, 0.36), rough=0.5), L.material("DR_PlateMid2", (0.72, 0.64, 0.54), rough=0.5)]
    CR, CL, CD, TG, OL, HO, RG, ST, GA, PM, PM2 = range(11)
    bm = bmesh.new()

    def plate(x, z0, rim, mid, tilt=12, y=None, r=0.92):
        y = hy1 - 0.035 if y is None else y
        a = math.radians(90 - tilt)
        m = L.rot_matrix(rx=a, rz=math.radians(rnd.uniform(-4, 4)))
        prof = [(pr * r, pz) for pr, pz in PLATE]
        lathe(bm, prof, (x, y, z0 + 0.108 * r * math.cos(math.radians(tilt)) + 0.004), seg=12, matrix=m,
              mi_list=[rim if k == 0 else mid for k in PLATE_MI])

    def cup(x, y, z0, mi, prof=CUP, handle_side=1):
        lathe(bm, prof, (x, y, z0), seg=10, mi=mi)
        hz = prof[-3][1] * 0.55
        rr = prof[2][0]
        L.add_torus(bm, 0.022, 0.0065, (x + handle_side * (rr + 0.006), y, z0 + hz), seg=8, ring=4, mi=mi,
                    matrix=L.rot_matrix(rx=math.pi / 2) @ L.rot_matrix(rz=-math.pi / 2 * handle_side), arc=math.pi)

    def band(x, y, z, r, mi):
        L.add_torus(bm, r, 0.008, (x, y, z), seg=12, ring=3, mi=mi)

    # верхняя полка
    z0 = P['shelf_tops'][1]
    lathe(bm, JAR, (-0.33, hy1 - 0.12, z0), seg=12, mi=OL)
    band(-0.33, hy1 - 0.12, z0 + 0.07, 0.062, CL)
    plate(-0.18, z0, CR, PM)
    cup(-0.165, hy1 - 0.15, z0, CL)
    plate(0.02, z0, CL, PM2)
    cup(0.065, hy1 - 0.16, z0, TG, handle_side=1)
    plate(0.22, z0, CR, PM)
    lathe(bm, VASE, (0.33, hy1 - 0.11, z0), seg=12, mi=CL, matrix=L.rot_matrix(rz=0.3))
    # средняя полка
    z0 = P['shelf_tops'][0]
    for k in range(2):
        lathe(bm, BOWL, (-0.32, hy1 - 0.14, z0 + k * 0.045), seg=12, mi=CL if k == 0 else CD)
        band(-0.32, hy1 - 0.14, z0 + k * 0.045 + 0.038, 0.081, TG)
    plate(-0.17, z0, CL, PM)
    cup(-0.12, hy1 - 0.16, z0, CL, handle_side=1)
    plate(0.04, z0, TG, PM2)
    cup(0.14, hy1 - 0.15, z0, TG, prof=MUG, handle_side=1)
    plate(0.25, z0, CR, PM)
    cup(0.32, hy1 - 0.16, z0, OL, prof=MUG, handle_side=1)
    # на столешнице
    z0 = zc
    lathe(bm, VASE, (-0.3, 0.08, z0), seg=12, mi=CL, matrix=Matrix.Diagonal((1.05, 1.05, 1.15, 1)))
    band(-0.3, 0.08, z0 + 0.11, 0.08, TG)
    band(-0.3, 0.08, z0 + 0.15, 0.072, OL)
    for k in range(3):
        lathe(bm, [(pr * 1.05, pz) for pr, pz in PLATE], (-0.08 + k * 0.006, 0.0, z0 + k * 0.022), seg=12,
              mi_list=[CL if v == 0 else CD for v in PLATE_MI])
    for x, mi, sz in ((0.1, HO, 0.85), (0.27, OL, 1.08)):
        prof = [(r * sz, z * sz * 1.05) for r, z in POT]
        lathe(bm, prof, (x, 0.04, z0), seg=12, mi=mi)
        top = z0 + 0.135 * sz * 1.05
        L.add_blob(bm, (0.15 * sz, 0.15 * sz, 0.03), (x, 0.04, top + 0.004), RG, subdiv=1)        # тряпичная крышка
        L.add_cyl(bm, 0.066 * sz + 0.006, 0.066 * sz + 0.006, 0.02, (x, 0.04, top - 0.018), seg=12, mi=RG)  # свисающий край
        band(x, 0.04, top - 0.012, 0.068 * sz + 0.006, ST)
        band(x, 0.04, z0 + 0.06 * sz, 0.066 * sz + 0.003, OL if mi == HO else HO)
    dishes = L.new_object(col, "Dishes", bm, mats_d)

    # --- связка чеснока на гвозде сбоку ---
    bm = bmesh.new()
    gx, gy, gz = hxo + 0.012, hy0 + 0.04, zc + 0.62
    L.add_cyl(bm, 0.006, 0.006, 0.05, (gx + 0.02, gy, gz), seg=6, mi=CD, matrix=None)
    for k in range(5):                                       # пучок стеблей от гвоздя вниз
        a = (k - 2) * 0.08
        L.add_cyl(bm, 0.006, 0.006, 0.2, (0, 0, -0.1), seg=5, mi=ST, matrix=L.rot_matrix(ry=a * 0.5, rx=a, loc=(gx + 0.04, gy, gz + 0.02)))
    L.add_torus(bm, 0.022, 0.008, (gx + 0.04, gy, gz - 0.04), seg=10, ring=4, mi=ST)
    GB = [(0, 0), (0.02, 0.004), (0.031, 0.02), (0.03, 0.036), (0.02, 0.05), (0.008, 0.062), (0.004, 0.078), (0, 0.08)]
    L.add_cyl(bm, 0.009, 0.006, 0.32, (gx + 0.05, gy, gz - 0.2), seg=6, mi=ST)     # косичка из стеблей
    zz = gz - 0.07
    for k in range(8):                    # головки шеей вверх, «ёлочкой» вперёд-назад и наружу
        side = 1 if k % 2 else -1
        x = gx + 0.05 + 0.02 * (k % 3 == 1) + rnd.uniform(-0.006, 0.006)
        y = gy + side * 0.045 + rnd.uniform(-0.008, 0.008)
        m = L.rot_matrix(rx=side * 0.45 + rnd.uniform(-0.15, 0.15), ry=rnd.uniform(0.0, 0.4))
        lathe(bm, [(r * 1.55, z * 1.3) for r, z in GB], (x, y, zz - 0.1), seg=6, mi=GA, matrix=m)
        zz -= 0.042
    L.new_object(col, "Garlic", bm, mats_d)

    for ob in frame + wood:
        if ob.name in ("RailHi", "Apron"):
            continue
        grain = 2 if ob.name.startswith(("Side", "HSide", "Back", "Mullion", "Doors")) else 0
        L.box_uv(ob, grain=grain, offset=(rnd.random(), rnd.random()))
    for ob in frame + wood + [rail_hi, apron]:
        if not ob.name.startswith("Back"):
            L.bevel(ob, 0.007, 1)
    for ob in col.all_objects:                     # общий крен (как shear_all, но матрица — из location/rotation)
        if ob.type != 'MESH':
            continue
        mw = Matrix.LocRotScale(ob.location, ob.rotation_euler, ob.scale)
        inv = mw.inverted()
        for v in ob.data.vertices:
            w = mw @ v.co
            w.x += P['lean'] * w.z
            v.co = inv @ w
    return sc


sc = build()
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Side", "Counter", "HSide", "Back", "Cornice")
result = L.finish(sc, "Dresser", P, FRAME, CONCEPT_DIR, target=(0.05, 0, 0.98), dist=3.75, views=(-28, 28), height=0.3,
                  version="v1", export=EXPORT, meta={"collider": "box", "sockets": {}})
L.set_ink([o for o in sc.collection.all_objects if o.type == 'MESH'], False)
dg = bpy.context.evaluated_depsgraph_get()
tris = sum(sum(len(p.vertices) - 2 for p in o.evaluated_get(dg).to_mesh().polygons) for o in sc.collection.all_objects if o.type == 'MESH')
print("RESULT", result, "TRIS", tris)
