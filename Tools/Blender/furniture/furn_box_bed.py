"""Кровать-альков (концепт: Concepts/Furniture/furn_box_bed.jpg, папка ArtSource: furn_box_bed).

Деревянный альков: четыре толстых столба, навес-плита сверху, глухие боковины и задняя стенка из досок,
спереди — открытый проём (ниша настоящая, внутри кровать). Кровать: короб с двумя ящиками, бортик
с загнутыми концами, матрас, лоскутное одеяло, две круглые подушки. Занавеска слева подвязана верёвкой
к столбу, справа на задней стенке — полочка в арочной нише со свечой и книгой. Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import furn_lib as L  # noqa: E402

importlib.reload(L)

P = dict(
    L=1.95, D=1.15,                  # альков: длина (X), глубина (Y)
    post=0.17, post_h=1.64,         # столбы: сечение, высота до навеса
    canopy=(2.22, 1.34, 0.14),      # навес-плита
    header_h=0.23, header_arch=0.09,  # верхняя планка проёма и её дуга снизу
    wall_t=0.06,                    # боковины и задняя стенка
    back_planks=6,
    base_h=0.40, rail_h=0.17,       # короб кровати и бортик над ним
    rail_foot_rise=0.08, rail_head_rise=0.22,
    mattress_top=0.58,
    quilt_x=(-0.86, 0.22), quilt_patches=(5, 4),
    pillow_r=0.16, pillow_t=0.17,
    shelf_z=1.0, shelf_x=(0.47, 0.84),
    tie_z=0.78,                     # высота подвязки занавески
    seed=11,
    ink=0.05, ink_fine=0.012,
)
WOOD = (0.86, 0.55, 0.24)
WOOD_DARK = (0.50, 0.30, 0.16)
WOOD_SIDE = (0.72, 0.45, 0.22)
NICHE = (0.30, 0.18, 0.10)
GREEN = (0.44, 0.52, 0.30)
OCHRE = (0.80, 0.62, 0.30)
TEAL = (0.36, 0.50, 0.50)
CURTAIN = (0.47, 0.60, 0.56)
CURTAIN_BAND = (0.78, 0.55, 0.47)
ROPE = (0.62, 0.52, 0.38)
SHEET = (0.86, 0.77, 0.64)
PILLOW = (0.68, 0.57, 0.53)
PATCHES = [(0.70, 0.36, 0.33), (0.82, 0.62, 0.40), (0.45, 0.55, 0.66), (0.80, 0.70, 0.52),
           (0.58, 0.42, 0.46), (0.62, 0.66, 0.48), (0.74, 0.50, 0.38)]
WAX = (0.94, 0.88, 0.72)
CLAY = (0.48, 0.36, 0.28)
BOOK = (0.42, 0.26, 0.17)
PAPER = (0.88, 0.80, 0.62)
CONCEPT = "C:/Unity_Projects/StealthCastle/Concepts/Furniture/furn_box_bed.jpg"
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/furn_box_bed"
VERSION = "v8"


# ---------------------------------------------------------------- свои помощники (furn_lib не трогаем)
def add_sheet(bm, fn, nu, nv, thick, mi_fn=lambda i, j: 0):
    """Ткань: параметрическая поверхность fn(u, v) → (x, y, z), утолщённая в замкнутую пластину."""
    pts = [[Vector(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]

    def nrm(i, j):
        du = pts[min(i + 1, nu)][j] - pts[max(i - 1, 0)][j]
        dv = pts[i][min(j + 1, nv)] - pts[i][max(j - 1, 0)]
        n = du.cross(dv)
        return n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))
    F = [[bm.verts.new(pts[i][j] + nrm(i, j) * thick / 2) for j in range(nv + 1)] for i in range(nu + 1)]
    B = [[bm.verts.new(pts[i][j] - nrm(i, j) * thick / 2) for j in range(nv + 1)] for i in range(nu + 1)]
    faces = []

    def quad(vs, mi):
        f = bm.faces.new(vs)
        f.material_index = mi
        faces.append(f)
    for i in range(nu):
        for j in range(nv):
            mi = mi_fn(i, j)
            quad((F[i][j], F[i + 1][j], F[i + 1][j + 1], F[i][j + 1]), mi)
            quad((B[i][j], B[i][j + 1], B[i + 1][j + 1], B[i + 1][j]), mi)
    for i in range(nu):
        quad((F[i][0], B[i][0], B[i + 1][0], F[i + 1][0]), mi_fn(i, 0))
        quad((F[i][nv], F[i + 1][nv], B[i + 1][nv], B[i][nv]), mi_fn(i, nv - 1))
    for j in range(nv):
        quad((F[0][j], F[0][j + 1], B[0][j + 1], B[0][j]), mi_fn(0, j))
        quad((F[nu][j], B[nu][j], B[nu][j + 1], F[nu][j + 1]), mi_fn(nu - 1, j))
    # обход граней задан явно (без recalc: на складках он путал стороны → шипы контура)


def add_prism(bm, pts2d, y0, y1, mi=0, matrix=None):
    """Плоская фигура в плоскости XZ (контур против часовой), выдавленная по Y от y0 до y1."""
    front = [bm.verts.new((x, y0, z)) for x, z in pts2d]
    back = [bm.verts.new((x, y1, z)) for x, z in pts2d]
    if matrix is not None:
        for v in front + back:
            v.co = matrix @ v.co
    faces = [bm.faces.new(front), bm.faces.new(list(reversed(back)))]
    n = len(pts2d)
    for k in range(n):
        faces.append(bm.faces.new((front[k], back[k], back[(k + 1) % n], front[(k + 1) % n])))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def arch_pts(x0, x1, z0, z1, seg=10):
    """Прямоугольник с полукруглым верхом (ниша, арка)."""
    r = (x1 - x0) / 2
    cx, zc = (x0 + x1) / 2, z1 - r
    pts = [(x0, z0), (x1, z0)]
    for k in range(seg + 1):
        a = math.pi * k / seg
        pts.append((cx + r * math.cos(a), zc + r * math.sin(a)))
    return pts


def leaf_pts(w, h, n=4):
    """Листик-«линза» в плоскости XZ (роспись): ширина w по X, высота h по Z."""
    right = [(w / 2 * math.sin(math.pi * k / n), -h / 2 + h * k / n) for k in range(n + 1)]
    left = [(-w / 2 * math.sin(math.pi * k / n), -h / 2 + h * k / n) for k in range(n - 1, 0, -1)]
    return right + left


def add_leaf(bm, w, h, center, mi, rot_y=0.0, rz=0.0, t=0.008):
    pts = leaf_pts(w, h)
    m = L.rot_matrix(ry=rot_y, rz=rz, loc=center)
    add_prism(bm, [(x, z) for x, z in pts], -t / 2, t / 2, mi, m)


def count_tris(objs, sc):
    with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
        dg = bpy.context.evaluated_depsgraph_get()
    n = 0
    for ob in objs:
        md = ob.modifiers.get("InkPreview")
        if md:
            md.show_viewport = False
    dg.update()
    for ob in objs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        n += sum(len(p.vertices) - 2 for p in me.polygons)
        ev.to_mesh_clear()
    for ob in objs:
        md = ob.modifiers.get("InkPreview")
        if md:
            md.show_viewport = True
    return n


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("BoxBed")
    col = sc.collection
    m_wood = L.material("BB_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_side = L.material("BB_WoodSide", WOOD_SIDE, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_dark = L.material("BB_WoodDark", WOOD_DARK, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_niche = L.material("BB_Niche", NICHE)
    m_green = L.material("BB_Green", GREEN)
    m_ochre = L.material("BB_Ochre", OCHRE)
    m_teal = L.material("BB_Teal", TEAL)
    m_curt = L.material("BB_Curtain", CURTAIN)
    m_band = L.material("BB_CurtainBand", CURTAIN_BAND)
    m_rope = L.material("BB_Rope", ROPE)
    m_sheet = L.material("BB_Sheet", SHEET)
    m_pillow = L.material("BB_Pillow", PILLOW)
    m_patch = [L.material(f"BB_Patch{i}", c) for i, c in enumerate(PATCHES)]
    m_wax = L.material("BB_Wax", WAX, rough=0.6)
    m_clay = L.material("BB_Clay", CLAY)
    m_book = L.material("BB_Book", BOOK)
    m_paper = L.material("BB_Paper", PAPER)
    m_wick = L.material("BB_Wick", (0.12, 0.10, 0.08))
    wood = []

    Lx, D, T, PH = P['L'], P['D'], P['post'], P['post_h']
    yf = -D / 2                     # передняя грань столбов
    wt = P['wall_t']
    xin = Lx / 2 - T                # внутренняя грань столбов по X
    side_in = Lx / 2 - T / 2 - wt / 2   # внутренняя грань боковины
    back_in = D / 2 - T / 2 - wt / 2    # внутренняя грань задней стенки

    # --- столбы: чуть кривые и толще книзу ---
    for sx in (-1, 1):
        for sy in (-1, 1):
            ph = rnd.uniform(0, 6)

            def warp(co, size, ph=ph):
                t = (co.z + size[2] / 2) / size[2]
                co.x *= 1 + 0.10 * (1 - t) ** 2
                co.y *= 1 + 0.10 * (1 - t) ** 2
                co.x += 0.012 * math.sin(t * 5 + ph)
                return co
            wood.append(L.board(col, f"Post_{'L' if sx < 0 else 'R'}{'F' if sy < 0 else 'B'}", (T, T, PH),
                                (sx * (Lx / 2 - T / 2), sy * (D / 2 - T / 2), PH / 2), m_wood, cuts=(0, 0, 6), warp=warp))

    # --- навес-плита ---
    cw, cd, ct = P['canopy']

    def warp_top(co, size):
        co.z += 0.012 * math.sin(co.x * 4.0) * (1 if co.z > 0 else 0.3)
        if co.y < 0:
            co.y -= 0.015 * math.sin(co.x * 3.0 + 1.0)
        if co.x < 0 and co.z > 0:
            co.z += 0.01
        return co
    wood.append(L.board(col, "Canopy", (cw, cd, ct), (0, -0.03, PH + ct / 2 - 0.01), m_wood, cuts=(10, 4, 0), warp=warp_top))

    # --- верхняя планка проёма с дугой снизу (по краям — «кронштейны») ---
    hh = P['header_h']

    def warp_header(co, size):
        if co.z < 0:
            u = co.x / size[0] + 0.5
            e = min(u, 1 - u)
            co.z += P['header_arch'] * min(e / 0.12, 1.0) ** 0.6
        return co
    wood.append(L.board(col, "Header", (2 * xin + 0.03, 0.07, hh), (0, yf + 0.02 + 0.035, PH - hh / 2), m_wood,
                        cuts=(16, 0, 0), warp=warp_header))
    # такая же планка сзади и по бокам под навесом — альков закрыт сверху
    wood.append(L.board(col, "Ceiling", (2 * side_in + 0.02, 2 * back_in + 0.1, 0.03), (0, 0.0, PH - 0.015), m_dark))

    # --- боковины (доски) ---
    side_h = PH - 0.05
    ny = 3
    span = D - 2 * T + 0.02
    for sx in (-1, 1):
        for k in range(ny):
            w = span / ny
            y = -span / 2 + w * (k + 0.5)
            wood.append(L.board(col, f"Side_{'L' if sx < 0 else 'R'}{k}", (wt, w - 0.006, side_h),
                                (sx * (Lx / 2 - T / 2), y, 0.03 + side_h / 2), m_side))
    # --- задняя стенка (вертикальные доски, темнее) ---
    nb = P['back_planks']
    bspan = Lx - 2 * T + 0.02
    back = []
    for k in range(nb):
        w = bspan / nb
        x = -bspan / 2 + w * (k + 0.5)
        back.append(L.board(col, f"Back_{k}", (w - 0.008, wt, side_h), (x, D / 2 - T / 2, 0.03 + side_h / 2), m_dark))

    # --- короб кровати: передняя панель, ящики, средняя стойка ---
    bh = P['base_h']
    y_base = yf + 0.05
    wood.append(L.board(col, "Base", (2 * xin + 0.02, 0.05, bh - 0.03), (0, y_base + 0.025, 0.03 + (bh - 0.03) / 2), m_wood))
    drawers = []
    bm = bmesh.new()
    dw = (2 * xin - 0.26) / 2
    for s in (-1, 1):
        cx = s * (dw / 2 + 0.07)
        L.add_cube(bm, (dw, 0.025, 0.25), (cx, y_base - 0.008, 0.21), 0)
        # полукруглая выемка-ручка сверху
        pts = [(cx - 0.1 + 0.2 * k / 12, 0.335 - 0.07 * math.sin(math.pi * k / 12)) for k in range(13)]
        add_prism(bm, list(reversed(pts)), y_base - 0.025, y_base - 0.018, 1)
    L.add_cube(bm, (0.12, 0.035, bh - 0.05), (0, y_base - 0.012, 0.04 + (bh - 0.05) / 2), 0)   # стойка
    drawers.append(L.new_object(col, "Drawers", bm, [m_wood, m_niche]))

    # --- бортик кровати: концы загнуты вверх (у изголовья выше) ---
    rh = P['rail_h']

    def warp_rail(co, size):
        if co.z > 0:
            u = co.x / size[0] + 0.5
            co.z += P['rail_foot_rise'] * max(0.0, 1 - u / 0.13) ** 1.5
            co.z += P['rail_head_rise'] * max(0.0, 1 - (1 - u) / 0.2) ** 1.6
        return co
    rail = L.board(col, "Rail", (2 * xin + 0.02, 0.07, rh), (0, y_base + 0.035, bh + rh / 2 - 0.005), m_wood,
                   cuts=(24, 0, 0), warp=warp_rail)
    wood.append(rail)

    # --- матрас, лоскутное одеяло, отворот, подушки ---
    soft = []
    mt = P['mattress_top']
    y_m0, y_m1 = y_base + 0.07, back_in
    bm = bmesh.new()
    vs = L.add_cube(bm, (2 * side_in, y_m1 - y_m0, mt - bh + 0.02), (0, (y_m0 + y_m1) / 2, (mt + bh - 0.02) / 2), 0)
    soft.append(L.new_object(col, "Mattress", bm, [m_sheet]))

    qx0, qx1 = P['quilt_x']
    npx, npy = P['quilt_patches']
    y_back, y_front = y_m1 - 0.04, y_base + 0.08
    drop = 0.06
    run = (y_back - y_front) + drop
    patch_cols = [[rnd.randrange(len(PATCHES)) for _ in range(npy)] for _ in range(npx)]
    for i in range(npx):            # соседние лоскуты — разного цвета
        for j in range(npy):
            while (i and patch_cols[i][j] == patch_cols[i - 1][j]) or (j and patch_cols[i][j] == patch_cols[i][j - 1]):
                patch_cols[i][j] = rnd.randrange(len(PATCHES))

    def quilt(u, v):
        x = qx0 + (qx1 - qx0) * u
        s = v * run                 # v = 0 — у стены, v = 1 — край, свисающий через бортик
        top = mt + 0.05 + 0.018 * math.sin(u * 17) * math.sin(v * 11)
        if s <= y_back - y_front:
            y = y_back - s
            z = top + 0.02 * math.sin(math.pi * min(s / (y_back - y_front), 1)) - 0.0
        else:
            k = (s - (y_back - y_front)) / drop
            y = y_front - 0.03 * math.sin(k * math.pi / 2)
            z = top - drop * k
        return (x, y, z)
    nu, nv = npx * 3, npy * 3
    bm = bmesh.new()
    add_sheet(bm, quilt, nu, nv, 0.035, mi_fn=lambda i, j: patch_cols[i // 3][min(j // 3, npy - 1)])
    soft.append(L.new_object(col, "Quilt", bm, m_patch))

    bm = bmesh.new()  # отворот простыни у изголовья (валик поперёк кровати)
    L.add_cyl(bm, 0.045, 0.045, y_back - y_front + 0.02, (0, 0, 0), seg=10, mi=0,
              matrix=L.rot_matrix(rx=math.pi / 2, loc=(qx1 + 0.04, (y_back + y_front) / 2, mt + 0.045)))
    soft.append(L.new_object(col, "SheetFold", bm, [m_sheet]))

    bm = bmesh.new()
    pr, ptk = P['pillow_r'], P['pillow_t']
    for k, (x, y, rz, tilt) in enumerate([(0.40, y_m1 - 0.17, -0.45, 0.65), (0.68, y_m1 - 0.27, -0.7, 0.75)]):
        m = L.rot_matrix(rx=-tilt, rz=rz, loc=(x, y, mt + pr * 0.7))
        # круглая подушка: диск, торцом к стене, с пуговицей и складками-«дольками»
        L.add_blob(bm, (2 * pr, ptk, 2 * pr), (0, 0, 0), 0, matrix=m, subdiv=2)
        L.add_blob(bm, (0.045, 0.03, 0.045), tuple(m @ Vector((0, -ptk / 2 + 0.01, 0)))[:3], 0, subdiv=1)
        L.add_torus(bm, pr * 0.93, 0.022, (0, 0, 0), seg=18, ring=5, mi=0, matrix=m @ L.rot_matrix(rx=math.pi / 2))
    soft.append(L.new_object(col, "Pillows", bm, [m_pillow]))

    # --- ниша с полочкой на задней стенке (справа) ---
    sx0, sx1 = P['shelf_x']
    sz = P['shelf_z']
    bm = bmesh.new()
    add_prism(bm, arch_pts(sx0 + 0.02, sx1 - 0.02, sz - 0.02, sz + 0.40), back_in - 0.006, back_in + 0.002, 0)
    niche = L.new_object(col, "NicheShadow", bm, [m_niche])
    bm = bmesh.new()
    cxn, rn = (sx0 + sx1) / 2, (sx1 - sx0) / 2
    L.add_torus(bm, rn, 0.022, (0, 0, 0), seg=12, ring=6, arc=math.pi,
                matrix=L.rot_matrix(rx=math.pi / 2, loc=(cxn, back_in - 0.02, sz + 0.40 - rn + 0.02)))
    for s in (-1, 1):
        L.add_cube(bm, (0.04, 0.04, 0.40 - rn + 0.02), (cxn + s * rn, back_in - 0.02, sz + (0.40 - rn + 0.02) / 2), 0)
    L.add_cube(bm, (sx1 - sx0 + 0.06, 0.17, 0.035), ((sx0 + sx1) / 2, back_in - 0.085, sz - 0.0175), 0)   # полка
    for s in (-1, 1):            # кронштейны-треугольники
        bx = (sx0 + sx1) / 2 + s * 0.13
        # треугольный кронштейн: профиль в плоскости YZ (x как толщина)
        add_prism(bm, [(-0.11, 0), (0, 0), (0, -0.10)], -0.015, 0.015, 0,
                  L.rot_matrix(rz=math.pi / 2, loc=(bx, back_in, sz - 0.035)))
    shelf = L.new_object(col, "Shelf", bm, [m_wood])
    L.box_uv(shelf, grain=0)

    bm = bmesh.new()   # свеча в глиняном подсвечнике
    cx, cy = sx0 + 0.09, back_in - 0.09
    L.add_cyl(bm, 0.05, 0.055, 0.02, (cx, cy, sz + 0.01), seg=12, mi=1)
    L.add_torus(bm, 0.022, 0.007, (cx + 0.06, cy, sz + 0.016), seg=8, ring=4, mi=1, matrix=None)
    L.add_cyl(bm, 0.022, 0.021, 0.08, (cx, cy, sz + 0.06), seg=10, mi=0)
    for k in range(3):
        a = rnd.uniform(0, 6.28)
        L.add_blob(bm, (0.014, 0.014, 0.04), (cx + math.cos(a) * 0.021, cy + math.sin(a) * 0.021, sz + 0.075), 0)
    L.add_cyl(bm, 0.003, 0.003, 0.02, (cx, cy, sz + 0.11), seg=5, mi=2)
    flame = (cx, cy, sz + 0.13)
    # книга лёжа
    m = L.rot_matrix(rz=math.radians(-6), loc=(sx1 - 0.11, back_in - 0.085, sz + 0.03))
    L.add_cube(bm, (0.17, 0.12, 0.05), (0, 0, 0), 3, m)
    L.add_cube(bm, (0.16, 0.112, 0.04), (0.004, 0.002, 0), 4, m @ L.rot_matrix(loc=(0, -0.006, 0)))
    soft.append(L.new_object(col, "ShelfItems", bm, [m_wax, m_clay, m_wick, m_book, m_paper]))

    # --- занавеска: от верха проёма, подвязана у левого столба, ниже подвязки расходится ---
    top_z = PH - hh + 0.02
    tie = P['tie_z']
    bot_z = 0.18
    xl = -xin - 0.01

    def right_edge(z):
        if z >= tie:
            t = (z - tie) / (top_z - tie)
            return -xin + 0.12 + (0.58) * t ** 1.4
        t = (tie - z) / (tie - bot_z)
        return -xin + 0.12 + 0.30 * t ** 0.8

    def curtain(u, v):
        z = top_z - (top_z - bot_z) * v
        xr = right_edge(z)
        x = xl + (xr - xl) * u
        w = xr - xl
        amp = 0.032 * (w / 0.7) ** 2
        y = yf + 0.075 + amp * math.sin(u * 2 * math.pi * 2.5)
        if z < tie:
            y -= 0.07 * (tie - z) / (tie - bot_z)
        if z < bot_z + 0.03:
            z -= 0.02 * math.sin(u * 2 * math.pi * 2.5)
        return (x, y, z)
    nvv = 16

    def curt_mi(i, j):
        return 1 if j in (4, nvv - 2) else 0      # вышитые полосы: под верхом и у подола
    bm = bmesh.new()
    add_sheet(bm, curtain, 16, nvv, 0.014, mi_fn=curt_mi)
    soft.append(L.new_object(col, "Curtain", bm, [m_curt, m_band]))

    bm = bmesh.new()   # верёвка: два витка вокруг столба и занавески
    for k, dz in enumerate((0.0, -0.05)):
        m = L.rot_matrix(rx=math.radians(4 - 8 * k), loc=(-Lx / 2 + 0.17, yf + 0.07, tie + dz)) @ Matrix.Diagonal((1.0, 0.55, 1.0, 1.0))
        L.add_torus(bm, 0.21, 0.026, (0, 0, 0), seg=16, ring=5, mi=0, matrix=m)
    soft.append(L.new_object(col, "Rope", bm, [m_rope]))

    # --- роспись: зелёные полосы и листики (тонкие пластины поверх дерева) ---
    bm = bmesh.new()
    yp = yf + 0.02 - 0.004
    L.add_cube(bm, (2 * xin - 0.22, 0.008, 0.09), (0, yp, PH - 0.075), 0)            # полоса на планке
    for s in (-1, 1):
        for k in range(2):
            m = L.rot_matrix(ry=s * math.radians(35 + 30 * k), loc=(s * (xin - 0.22 - 0.12 * k), yp - 0.004, PH - 0.075))
            add_leaf(bm, 0.03, 0.09, tuple(m.translation), 1, rot_y=s * math.radians(55 + 30 * k))
    ypf = yf - 0.003
    for s in (-1, 1):            # столбы: полоса, лист, ромб
        x = s * (Lx / 2 - T / 2)
        L.add_cube(bm, (0.04, 0.006, 0.32), (x, ypf, 0.92 + 0.08 * (s > 0) * 0), 0)
        add_leaf(bm, 0.06, 0.13, (x, ypf, 1.22), 0)
        L.add_cube(bm, (0.06, 0.006, 0.06), (0, 0, 0), 0, L.rot_matrix(ry=math.pi / 4, loc=(x, ypf, 0.35)))
    # бортик у изголовья: завиток
    L.add_torus(bm, 0.07, 0.018, (0, 0, 0), seg=10, ring=4, mi=0, arc=math.pi * 1.5,
                matrix=L.rot_matrix(rx=math.pi / 2, loc=(xin - 0.25, y_base - 0.004, bh + 0.11)))
    add_leaf(bm, 0.04, 0.12, (xin - 0.5, y_base - 0.004, bh + 0.09), 0, rot_y=math.pi / 2)
    # боковина снаружи: зелёная арка-фриз сверху, ромб снизу
    for s in (-1, 1):
        xs = s * (Lx / 2 - T / 2 + wt / 2 + 0.003)
        m = L.rot_matrix(rz=math.pi / 2, loc=(xs, 0, 0))
        add_prism(bm, [(-0.45, PH - 0.22), (0.45, PH - 0.22), (0.45, PH - 0.05), (-0.45, PH - 0.05)], -0.004, 0.004, 0, m)
        L.add_torus(bm, 0.42, 0.025, (0, 0, 0), seg=12, ring=4, mi=2, arc=math.pi,
                    matrix=L.rot_matrix(rx=math.pi / 2, rz=math.pi / 2, loc=(xs + s * 0.004, 0, PH - 0.62)))
        L.add_cube(bm, (0.008, 0.6, 0.06), (xs, 0, 0.42), 0)
        L.add_cube(bm, (0.008, 0.09, 0.09), (0, 0, 0), 1, L.rot_matrix(rx=math.pi / 4, loc=(xs + s * 0.004, 0, 0.25)))
    soft.append(L.new_object(col, "Paint", bm, [m_green, m_ochre, m_teal]))

    for ob in wood:
        L.box_uv(ob, grain=2 if ob.name.startswith(("Post", "Side")) else 0, offset=(rnd.random(), rnd.random()))
        L.bevel(ob, 0.01, 1 if ob.name == "Rail" else 2)
    for ob in back:
        L.box_uv(ob, grain=2, offset=(rnd.random(), rnd.random()))
        L.bevel(ob, 0.004, 1)
    for ob in drawers:
        L.box_uv(ob, grain=0, offset=(rnd.random(), rnd.random()))
        L.bevel(ob, 0.006, 1)
    return sc, flame


sc, flame = build()
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Post", "Canopy", "Side", "Back", "Header", "Base")
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("TRIS", count_tris(objs, sc))
result = L.finish(sc, "BoxBed", P, FRAME, CONCEPT_DIR, target=(0.0, 0, 0.85), dist=4.9, views=(-38, 28), height=0.2,
                  version=VERSION, export=EXPORT, res=(1100, 900),
                  meta={"collider": "box", "sockets": {"Flame": flame}})
print("RESULT", result)
