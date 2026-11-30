"""Полукруглый стеллаж (концепт: Concepts/Furniture/furn_curved_shelves.jpg, папка ArtSource: furn_curved_shelves).

Широкие полки изогнуты под круглую стену пня: вогнутая сторона смотрит в комнату (−Y), концы с резными
столбами выдвинуты вперёд, середина уходит назад. Три толстые полки (верхняя — крышка), задняя стенка
из досок, фартук под нижней полкой; на полках — банки с травами, склянки, книги, свечи, рогатый череп.
Все размеры — в P.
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
    R=1.7, mid_y=0.12,                 # радиус средней линии дуги; где середина дуги по Y
    half_w=0.92,                       # полуширина полок по X (на средней линии)
    shelf_front=0.17, shelf_back=0.19,  # от средней линии вперёд / назад
    shelf_tops=(0.40, 0.82, 1.26), shelf_t=(0.10, 0.07, 0.08),
    back_t=0.03, back_planks=9, back_z0=0.20,
    apron=(0.20, 0.30), apron_arch=0.05,   # фартук под нижней полкой (z низа, z верха) и дуга снизу
    post_w=0.27, post_d=0.42,          # столбы: ширина, глубина
    post_turn=0.5,                    # доля поворота столба вслед за дугой (1 — лицом к центру дуги)
    post_blocks=((0.0, 0.38, 0.92), (0.38, 0.44, 0.74), (0.44, 1.04, 1.0), (1.04, 1.10, 0.74), (1.10, 1.56, 1.04)),
    item_r=-0.05,                      # линия расстановки предметов относительно средней линии (− вперёд)
    seed=21,
    ink=0.05, ink_fine=0.012,
)
WOOD = (0.86, 0.56, 0.24)
WOOD_BACK = (0.50, 0.31, 0.16)
CARVE = (0.42, 0.24, 0.12)
ITEM_COLORS = dict(
    glass=(0.70, 0.76, 0.68), cork=(0.74, 0.56, 0.36), paper=(0.90, 0.84, 0.66), herb=(0.52, 0.62, 0.40),
    amber=(0.80, 0.54, 0.24), blue=(0.48, 0.64, 0.72), bottle=(0.38, 0.47, 0.26), wax=(0.93, 0.89, 0.78),
    bone=(0.91, 0.87, 0.77), dark=(0.16, 0.12, 0.10), b_green=(0.33, 0.50, 0.40), b_brown=(0.56, 0.34, 0.20),
    b_purple=(0.42, 0.37, 0.53), b_red=(0.62, 0.28, 0.22), b_teal=(0.30, 0.48, 0.46), b_mustard=(0.72, 0.57, 0.26),
    gold=(0.86, 0.67, 0.30), orange=(0.86, 0.60, 0.25), lav=(0.50, 0.50, 0.72), olive=(0.62, 0.62, 0.30),
)
MI = {k: i for i, k in enumerate(ITEM_COLORS)}
CONCEPT = "C:/Unity_Projects/StealthCastle/Concepts/Furniture/furn_curved_shelves.jpg"
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/furn_curved_shelves"
VERSION = "v5"


# ---------------------------------------------------------------- свои помощники (furn_lib не трогаем)
def yc():
    return P['mid_y'] - P['R']          # центр дуги (впереди предмета)


def arc_pt(r, th, z=0.0):
    return Vector((r * math.sin(th), yc() + r * math.cos(th), z))


def add_arc_slab(bm, r0, r1, z0, z1, th0, th1, seg, mi=0, zf=None):
    """Изогнутая доска: кольцевой сектор r0..r1 (r0 — передняя, вогнутая сторона), z0..z1, угол th0..th1.
    zf(th, r, z, is_top) → z — неровность."""
    rows = []
    for k in range(seg + 1):
        th = th0 + (th1 - th0) * k / seg
        row = []
        for (r, z, top) in ((r0, z0, False), (r1, z0, False), (r1, z1, True), (r0, z1, True)):
            zz = zf(th, r, z, top) if zf else z
            row.append(bm.verts.new(arc_pt(r, th, zz)))
        rows.append(row)
    faces = []
    for k in range(seg):
        a, b = rows[k], rows[k + 1]
        for j in range(4):
            faces.append(bm.faces.new((a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j])))
    faces.append(bm.faces.new(rows[0]))
    faces.append(bm.faces.new(list(reversed(rows[-1]))))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def add_tube(bm, pts, radii, seg=8, mi=0):
    pts = [Vector(p) for p in pts]
    rings = []
    for k, p in enumerate(pts):
        t = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        a = Vector((1, 0, 0)) if abs(t.x) < 0.9 else Vector((0, 1, 0))
        u = t.cross(a).normalized()
        v = t.cross(u)
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * j / seg) + v * math.sin(2 * math.pi * j / seg)) * radii[k])
                      for j in range(seg)])
    faces = []
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for j in range(seg):
            faces.append(bm.faces.new((r0[j], r0[(j + 1) % seg], r1[(j + 1) % seg], r1[j])))
    faces.append(bm.faces.new(list(reversed(rings[0]))))
    faces.append(bm.faces.new(rings[-1]))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def count_tris(objs, sc):
    with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
        dg = bpy.context.evaluated_depsgraph_get()
    for ob in objs:
        md = ob.modifiers.get("InkPreview")
        if md:
            md.show_viewport = False
    dg.update()
    n = 0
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


# ---------------------------------------------------------------- предметы (локально: низ z = 0, лицо к −Y)
def jar(bm, M, r, h, fill, lid="cork", label=True):
    L.add_cyl(bm, r, r, h * 0.72, (0, 0, h * 0.36), seg=12, mi=MI[fill], matrix=M)          # содержимое за стеклом
    L.add_cyl(bm, r, r * 0.9, h * 0.16, (0, 0, h * 0.8), seg=12, mi=MI['glass'], matrix=M)  # пустое стекло, плечо
    L.add_cyl(bm, r * 0.78, r * 0.78, h * 0.06, (0, 0, h * 0.91), seg=12, mi=MI['glass'], matrix=M)
    L.add_cyl(bm, r * 0.74, r * 0.8, h * 0.12, (0, 0, h * 0.99), seg=12, mi=MI[lid], matrix=M)  # пробка/крышка
    if label:
        L.add_cube(bm, (r * 1.1, 0.006, h * 0.28), (0, -r + 0.001, h * 0.42), MI['paper'], M)


def add_sphere(bm, r, center, mi, seg=10, rings=6, scale=(1, 1, 1)):
    """Низкополигональный шар (UV): колбы, череп."""
    res = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    for v in res['verts']:
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2])) + Vector(center)
    for f in {f for v in res['verts'] for f in v.link_faces}:
        f.material_index = mi


def flask(bm, M, r, liquid, label=False):
    """Круглая колба с горлышком."""
    add_sphere(bm, r, tuple(M @ Vector((0, 0, r * 0.95)))[:3], MI[liquid], scale=(1, 1, 0.95))
    L.add_cyl(bm, r * 0.28, r * 0.24, r * 0.9, (0, 0, r * 2.1), seg=8, mi=MI['glass'], matrix=M)
    L.add_cyl(bm, r * 0.27, r * 0.3, r * 0.35, (0, 0, r * 2.65), seg=8, mi=MI['cork'], matrix=M)
    if label:
        L.add_cube(bm, (r * 0.9, 0.006, r * 0.6), (0, -r * 0.93, r * 0.9), MI['paper'], M)


def bottle(bm, M, r, h, glass, label=False):
    """Высокая бутыль: цилиндр, плечо, горлышко, пробка."""
    L.add_cyl(bm, r, r, h * 0.6, (0, 0, h * 0.3), seg=10, mi=MI[glass], matrix=M)
    L.add_cyl(bm, r, r * 0.35, h * 0.14, (0, 0, h * 0.67), seg=10, mi=MI[glass], matrix=M)
    L.add_cyl(bm, r * 0.32, r * 0.3, h * 0.2, (0, 0, h * 0.84), seg=8, mi=MI[glass], matrix=M)
    L.add_cyl(bm, r * 0.33, r * 0.36, h * 0.08, (0, 0, h * 0.97), seg=8, mi=MI['cork'], matrix=M)
    if label:
        L.add_cube(bm, (r * 1.2, 0.006, h * 0.22), (0, -r + 0.001, h * 0.33), MI['paper'], M)


def candle(bm, M, r, h, rnd):
    L.add_cyl(bm, r, r * 0.95, h, (0, 0, h / 2), seg=10, mi=MI['wax'], matrix=M)
    for k in range(5):
        a = rnd.uniform(0, 2 * math.pi)
        p = M @ Vector((math.cos(a) * r, math.sin(a) * r, h * rnd.uniform(0.5, 0.85)))
        L.add_blob(bm, (0.022, 0.022, h * rnd.uniform(0.3, 0.6)), tuple(p), MI['wax'])
    L.add_blob(bm, (r * 3.2, r * 2.8, 0.02), tuple(M @ Vector((0.01, 0, 0.006))), MI['wax'])
    L.add_cyl(bm, 0.004, 0.003, 0.03, (0, 0, h + 0.012), seg=5, mi=MI['dark'], matrix=M)


def book(bm, M, t, d, h, color, rnd):
    """Книга корешком к −Y (низ на z = 0): блок страниц, обложка, корешок, полоски тиснения."""
    ci = MI[color]
    L.add_cube(bm, (t - 0.008, d - 0.008, h - 0.012), (0, 0.004, h / 2), MI['paper'], M)
    L.add_cube(bm, (0.005, d, h), (-t / 2 + 0.0025, 0, h / 2), ci, M)
    L.add_cube(bm, (0.005, d, h), (t / 2 - 0.0025, 0, h / 2), ci, M)
    L.add_cube(bm, (t, 0.008, h), (0, -d / 2 + 0.004, h / 2), ci, M)
    if rnd.random() < 0.8:
        for zz in (h * 0.2, h * 0.8):
            L.add_cube(bm, (t + 0.002, 0.01, 0.012), (0, -d / 2 + 0.003, zz), MI['gold'], M)


def skull(bm, M):
    """Рогатый звериный череп мордой вперёд-вправо."""
    add_sphere(bm, 0.065, tuple(M @ Vector((0, 0.02, 0.06))), MI['bone'], scale=(1, 1, 0.8))
    L.add_cyl(bm, 0.035, 0.05, 0.13, (0, 0, 0), seg=8, mi=MI['bone'], matrix=M @ L.rot_matrix(rx=math.radians(100), loc=(0, -0.08, 0.04)))
    for s in (-1, 1):
        L.add_blob(bm, (0.03, 0.02, 0.028), tuple(M @ Vector((s * 0.035, -0.045, 0.075))), MI['dark'])
        pts = [M @ Vector((s * 0.05, 0.02, 0.09)), M @ Vector((s * 0.11, 0.03, 0.11)), M @ Vector((s * 0.15, 0.0, 0.15))]
        add_tube(bm, pts, [0.018, 0.012, 0.004], seg=6, mi=MI['bone'])


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("CurvedShelves")
    col = sc.collection
    m_wood = L.material("CS_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_back = L.material("CS_Back", WOOD_BACK, tex="T_wall_planks.jpg")
    m_carve = L.material("CS_Carve", CARVE)
    mats_items = [L.material(f"CS_{k}", c, rough=0.5 if k in ('glass', 'blue', 'bottle', 'amber') else 0.85)
                  for k, c in ITEM_COLORS.items()]
    R = P['R']
    rf, rb = R - P['shelf_front'], R + P['shelf_back']
    th_s = math.asin(P['half_w'] / R)
    pw, pd = P['post_w'], P['post_d']
    th_p = th_s + (pw / 2 - 0.03) / R           # центр столба: полки заходят в столб на 3 см
    wood, back = [], []

    # --- полки (дуги) ---
    seg = 16
    for i, (z, t) in enumerate(zip(P['shelf_tops'], P['shelf_t'])):
        ph = rnd.uniform(0, 6)

        def zf(th, r, zz, top, ph=ph, i=i):
            if top:
                zz += 0.008 * math.sin(th * 9 + ph)
            if r < R and top:                   # передняя кромка чуть скруглена вниз
                zz -= 0.01
            return zz
        bm = bmesh.new()
        th_e = th_s + 0.06 / R                  # конец полки спрятан в столбе
        add_arc_slab(bm, rf - (0.02 if i == 2 else 0.0), rb, z - t, z, -th_e, th_e, seg, 0, zf)
        wood.append(L.new_object(col, "Top" if i == 2 else f"Shelf_{i}", bm, [m_wood]))

    # --- фартук под нижней полкой: дуга снизу (середина выше) ---
    a0, a1 = P['apron']

    def zf_apron(th, r, zz, top):
        if not top:
            u = th / th_s
            zz += P['apron_arch'] * max(0.0, 1 - u * u)
        return zz
    bm = bmesh.new()
    add_arc_slab(bm, rf + 0.02, rf + 0.06, a0, a1 + 0.01, -th_e, th_e, seg, 0, zf_apron)
    wood.append(L.new_object(col, "Apron", bm, [m_wood]))

    # --- задняя стенка из вертикальных досок ---
    nb = P['back_planks']
    th_b = th_s + 0.03 / R               # задняя стенка — только до внутренней грани столбов
    z0b, z1b = P['back_z0'], P['shelf_tops'][2] - 0.02
    for k in range(nb):
        t0 = -th_b + 2 * th_b * k / nb + 0.002
        t1 = -th_b + 2 * th_b * (k + 1) / nb - 0.002
        bm = bmesh.new()
        add_arc_slab(bm, rb - P['back_t'], rb, z0b, z1b, t0, t1, 2, 0)
        back.append(L.new_object(col, f"Back_{k}", bm, [m_back]))

    # --- столбы: три блока с перехватами, резьба (арка-«подкова» сверху, филёнка посередине) ---
    posts = []
    carve = bmesh.new()
    for s in (-1, 1):
        th = s * th_p
        c = arc_pt(R, th)
        rot = (0, 0, -th * P['post_turn'])
        for k, (z0, z1, sc_) in enumerate(P['post_blocks']):
            ph = rnd.uniform(0, 6)
            h = z1 - z0

            def warp(co, size, ph=ph, k=k):
                t = co.z / size[2] + 0.5
                if k == 0:                       # нога расширяется книзу
                    co.x *= 1 + 0.10 * (1 - t)
                    co.y *= 1 + 0.06 * (1 - t)
                co.x += 0.006 * math.sin(t * 6 + ph)
                return co
            ob = L.board(col, f"Post_{'L' if s < 0 else 'R'}{k}", (pw * sc_, pd * sc_, h + 0.004), (c.x, c.y, z0 + h / 2), m_wood,
                         cuts=(0, 0, 3 if h > 0.2 else 0), warp=warp, rot=rot)
            posts.append(ob)
        Mf = L.rot_matrix(rz=-th * P['post_turn'], loc=tuple(c))
        yfront = -pd * 1.04 / 2 - 0.004
        ztop, htop = P['post_blocks'][4][0], P['post_blocks'][4][1] - P['post_blocks'][4][0]
        zmid, hmid = P['post_blocks'][2][0], P['post_blocks'][2][1] - P['post_blocks'][2][0]
        # «подкова» на верхнем блоке
        L.add_torus(carve, 0.07, 0.02, (0, 0, 0), seg=10, ring=4, mi=0, arc=math.pi,
                    matrix=Mf @ L.rot_matrix(rx=math.pi / 2, loc=(0, yfront, ztop + 0.6 * htop)))
        for sx in (-1, 1):
            L.add_cube(carve, (0.04, 0.01, 0.16), (0, 0, 0), 0, Mf @ L.rot_matrix(ry=sx * 0.12, loc=(sx * 0.07, yfront, ztop + 0.6 * htop - 0.08)))
        # филёнка на среднем блоке
        L.add_cube(carve, (pw * 0.62, 0.01, hmid * 0.78), (0, -pd / 2 - 0.004, zmid + hmid / 2), 0, Mf)
        L.add_cube(carve, (pw * 0.42, 0.014, hmid * 0.64), (0, -pd / 2 - 0.006, zmid + hmid / 2), 1, Mf)
        # трещины на ноге и верхушке
        for (zz, ln) in ((0.18, 0.12), (ztop + htop - 0.08, 0.08)):
            L.add_cube(carve, (0.012, 0.01, ln), (0, 0, 0), 0,
                       Mf @ L.rot_matrix(ry=rnd.uniform(-0.3, 0.3), loc=(rnd.uniform(-0.06, 0.06), -pd * (0.96 if zz < 0.5 else 1.04) / 2 - 0.005, zz)))
    carve_ob = L.new_object(col, "Carving", carve, [m_carve, m_wood])

    # --- предметы ---
    ri = R + P['item_r']

    def place(u, z, r_off=0.0, rz=0.0):
        th = u * th_s * 0.93
        p = arc_pt(ri + r_off, th, z)
        return L.rot_matrix(rz=-th + rz, loc=tuple(p))
    tops = P['shelf_tops']
    items = []
    bm = bmesh.new()
    # верх
    zt = tops[2]
    jar(bm, place(-0.93, zt), 0.085, 0.24, 'herb')
    jar(bm, place(-0.74, zt, 0.02), 0.10, 0.28, 'herb')
    bottle(bm, place(-0.58, zt, 0.02), 0.035, 0.17, 'amber', label=True)
    jar(bm, place(-0.48, zt, 0.04), 0.065, 0.13, 'herb', lid='b_teal', label=False)
    bottle(bm, place(-0.55, zt, -0.07), 0.028, 0.11, 'b_red')
    candle(bm, place(0.25, zt, -0.02), 0.038, 0.09, rnd)
    flask(bm, place(0.44, zt), 0.085, 'amber')
    flask(bm, place(0.60, zt, 0.0), 0.06, 'blue')
    bottle(bm, place(0.72, zt, 0.04), 0.05, 0.34, 'bottle', label=True)
    bottle(bm, place(0.86, zt, -0.02), 0.045, 0.28, 'blue')
    # середина
    zm = tops[1]
    jar(bm, place(-0.93, zm), 0.05, 0.16, 'orange', label=False)
    flask(bm, place(-0.77, zm), 0.08, 'amber', label=True)
    jar(bm, place(-0.56, zm), 0.085, 0.19, 'orange')
    x = -0.40
    for col_, t, h, lean in (('b_green', 0.06, 0.30, 0), ('b_brown', 0.055, 0.31, 0), ('b_purple', 0.04, 0.27, -0.22)):
        book(bm, place(x, zm, 0.04) @ L.rot_matrix(ry=lean), t, 0.2, h, col_, rnd)
        x += (t + 0.006) / (th_s * 0.93 * ri) + (0.03 if lean else 0)
    for k, (col_, t) in enumerate((('b_red', 0.05), ('b_teal', 0.045))):
        # лёжа: корешок вперёд, длина книги — вдоль полки
        book(bm, place(-0.07, zm + 0.05 * k + t / 2, 0.04, rz=0.1 - 0.2 * k) @ L.rot_matrix(ry=math.pi / 2) @ L.rot_matrix(loc=(0, 0, -0.11)),
             t, 0.17, 0.22, col_, rnd)
    candle(bm, place(0.15, zm), 0.035, 0.14, rnd)
    skull(bm, place(0.38, zm, -0.02, rz=0.45))
    x = 0.62
    for col_, t, h, lean in (('olive', 0.035, 0.25, 0.25), ('b_red', 0.055, 0.30, 0.12), ('b_teal', 0.05, 0.31, 0.05)):
        book(bm, place(x, zm, 0.04) @ L.rot_matrix(ry=lean), t, 0.2, h, col_, rnd)
        x += 0.09
    # низ
    zb = tops[0]
    x = -0.93
    for col_, t, h, lean in (('b_purple', 0.06, 0.31, 0), ('b_green', 0.06, 0.30, 0), ('b_red', 0.055, 0.29, -0.3)):
        book(bm, place(x, zb, 0.04) @ L.rot_matrix(ry=lean), t, 0.2, h, col_, rnd)
        x += 0.085 + (0.04 if lean else 0)
    jar(bm, place(-0.45, zb), 0.085, 0.2, 'lav')
    candle(bm, place(0.02, zb, -0.03), 0.04, 0.09, rnd)
    candle(bm, place(0.15, zb), 0.042, 0.2, rnd)
    bottle(bm, place(0.40, zb, 0.02), 0.04, 0.18, 'blue')
    flask(bm, place(0.57, zb), 0.075, 'herb', label=True)
    flask(bm, place(0.78, zb), 0.075, 'olive')
    items.append(L.new_object(col, "Items", bm, mats_items))

    for ob in wood + posts:
        L.box_uv(ob, grain=2 if ob.name.startswith("Post") else 0, offset=(rnd.random(), rnd.random()))
        thin = ob.name.startswith("Post") and ob.dimensions.z < 0.1
        L.bevel(ob, 0.006 if thin else 0.012, 1 if thin else 2)
    for ob in back:
        L.box_uv(ob, grain=2, offset=(rnd.random(), rnd.random()))
    return sc


sc = build()
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Post", "Top", "Back", "Apron")
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("TRIS", count_tris(objs, sc))
result = L.finish(sc, "CurvedShelves", P, FRAME, CONCEPT_DIR, target=(0.0, 0, 0.85), dist=5.0, views=(0, 30), height=0.3,
                  version=VERSION, export=EXPORT, res=(1200, 900), meta={"collider": "box"})
print("RESULT", result)
