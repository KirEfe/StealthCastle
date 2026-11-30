"""Алтарь: деревянный столбик-божница (концепт: Concepts/Altars/altar_wood_shrine.jpg, папка altar_wood_shrine).

Толстый тёсаный столб с «головой»: в голове — настоящая ниша под свечу (стрельчатый проём), сверху двускатная
крыша из крупной дранки; на столбе — выцветшие знаки (солнце охрой, бирюзовые дуги, шевроны), повязанные
ленты с хвостами; у основания — ком мха. Огонь (Flame) — кончик фитиля свечи в нише.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import bpy  # noqa: E402
import altar_parts as A  # noqa: E402
import furn_lib as L  # noqa: E402
from mathutils import Vector  # noqa: E402

importlib.reload(L)
importlib.reload(A)

P = dict(
    # столб: (высота z, полуширина) — расширение к низу, «талия» под лентами
    post_prof=((0.0, 0.195), (0.15, 0.178), (0.4, 0.166), (0.62, 0.158), (0.80, 0.158)),
    head=(0.35, 0.34), head_z=(0.77, 1.33), gable_h=0.15,    # голова: ширина X, глубина Y, низ/верх стен, конёк фронтона
    niche_w=0.19, niche_z=(1.0, 1.25), niche_peak=0.085, niche_d=0.19,
    roof_half=0.31, roof_y=(-0.235, 0.23), roof_t=0.03, rows=3,  # крыша: вынос ската по X, по Y от/до, толщина
    candle_r=0.028, candle_h=0.085, wick_h=0.016,
    bevel=0.035,
    moss_prof=((0.33, 0.0), (0.34, 0.04), (0.30, 0.09), (0.26, 0.15), (0.22, 0.21), (0.2, 0.27), (0.15, 0.33)), moss_side=0.55, moss_lumps=8,
    moss_front=0.45,                 # спереди мох ниже (знаки на столбе видны)
    seed=5,
    ink=0.05, ink_fine=0.012,
)
WOOD = (0.47, 0.49, 0.34)          # выветренное зеленоватое дерево
WOOD_DARK = (0.30, 0.25, 0.26)     # глубина ниши — нарисованная тень
SHINGLE = (0.47, 0.44, 0.38)
MOSS = (0.38, 0.47, 0.22)
OCHRE = (0.80, 0.60, 0.30)
TEAL = (0.32, 0.55, 0.56)
RIB = [(0.66, 0.36, 0.36), (0.55, 0.62, 0.70), (0.80, 0.68, 0.36), (0.60, 0.42, 0.50)]
WAX = (0.93, 0.87, 0.72)
WICK = (0.13, 0.10, 0.08)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/altar_wood_shrine"


def apply_mods(sc, ob):
    """Применить модификаторы (булев вырез ниши) без операторов — фоновый Blender."""
    with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("AltarWoodShrine")
    col = sc.collection
    m_wood = L.material("AWS_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_dark = L.material("AWS_Dark", WOOD_DARK)
    m_sh = L.material("AWS_Shingle", SHINGLE, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_moss = L.material("AWS_Moss", MOSS)
    m_ochre = L.material("AWS_Ochre", OCHRE)
    m_teal = L.material("AWS_Teal", TEAL)
    m_rib = [L.material(f"AWS_Ribbon{i}", c) for i, c in enumerate(RIB)]
    m_wax = L.material("AWS_Wax", WAX, rough=0.6)
    m_wick = L.material("AWS_Wick", WICK)

    prof = P['post_prof']

    def half(z):
        for (z0, h0), (z1, h1) in zip(prof[:-1], prof[1:]):
            if z <= z1:
                t = (z - z0) / (z1 - z0)
                t = t * t * (3 - 2 * t)
                return h0 + (h1 - h0) * t
        return prof[-1][1]

    # --- столб: тёсаный брус, расширяется к земле, чуть кривой ---
    pz = prof[-1][0] + 0.03

    def warp_post(co, size):
        z = co.z + size[2] / 2
        k = half(z) / (size[0] / 2)
        co.x *= k
        co.y *= k
        co.x += 0.012 * math.sin(z * 3.0)
        return co
    post = L.board(col, "Post", (0.3, 0.3, pz), (0, 0, pz / 2), m_wood, cuts=(0, 0, 10), warp=warp_post)
    A.noisy(post.data.vertices, 0.008, freq=3.0, seed=1, axes=(1, 1, 0))

    # --- голова: пятиугольная призма (фронтон под крышу), в ней ниша — булев вырез ---
    hw_, hd = P['head']
    hz0, hz1 = P['head_z']
    gh = P['gable_h']

    def warp_head(co, size):
        if co.z > 0:
            co.z += gh * (1 - abs(co.x) / (size[0] / 2))
        if co.z < -size[2] / 2 + 0.001:      # низ головы чуть уже — переход к столбу
            co.x *= 0.9
            co.y *= 0.9
        return co
    head = L.board(col, "Head", (hw_, hd, hz1 - hz0), (0, 0, (hz0 + hz1) / 2), m_wood, cuts=(1, 0, 0), warp=warp_head)
    A.noisy(head.data.vertices, 0.006, freq=3.0, seed=2, axes=(1, 1, 0.5))
    # резак ниши: стрельчатый проём (прямоугольник + треугольник), вглубь по Y
    nw, (nz0, nz1), npk, nd = P['niche_w'], P['niche_z'], P['niche_peak'], P['niche_d']
    bm = bmesh.new()
    outline = [(-nw / 2, nz0), (nw / 2, nz0), (nw / 2, nz1), (0, nz1 + npk), (-nw / 2, nz1)]
    yf = -hd / 2 - 0.05
    yb = -hd / 2 + nd
    front = [bm.verts.new((x, yf, z)) for x, z in outline]
    back = [bm.verts.new((x, yb, z)) for x, z in outline]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(5):
        j = (i + 1) % 5
        bm.faces.new((front[i], back[i], back[j], front[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    cutter = L.new_object(col, "NicheCutter", bm, [m_dark])
    mb = head.modifiers.new("Niche", 'BOOLEAN')
    mb.operation = 'DIFFERENCE'
    mb.object = cutter
    mb.solver = 'EXACT'
    mb.material_mode = 'TRANSFER'          # стенки ниши получают тёмный материал резака (глубина проёма)
    apply_mods(sc, head)
    bpy.data.objects.remove(cutter, do_unlink=True)
    # стенки ниши — отдельной сеткой с тонким контуром: толстая оболочка каркаса залила бы проём чернилами
    lining = head.copy()
    lining.data = head.data.copy()
    lining.name = "NicheLining"
    col.objects.link(lining)
    for ob, keep_dark in ((head, False), (lining, True)):
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.material_index == 1) != keep_dark], context='FACES')
        bm.to_mesh(ob.data)
        bm.free()
    flame_base = (0.0, -hd / 2 + nd * 0.45, nz0)

    for ob in (post, head):
        L.box_uv(ob, grain=2, offset=(rnd.random(), rnd.random()))
        L.bevel(ob, P['bevel'], 2)
    L.box_uv(lining, grain=2)

    # --- крыша: настил + три ряда крупной дранки на каждом скате + конёк ---
    apex = hz1 + gh
    pitch = math.atan2(gh, hw_ / 2)
    rh = P['roof_half']
    slope_len = rh / math.cos(pitch)
    y0, y1 = P['roof_y']
    rt = P['roof_t']
    bm = bmesh.new()      # настил и конёк — толстый контур
    bs = bmesh.new()      # дранка — тонкий контур (толстые оболочки отдельных дощечек торчали бы полосами в щелях)
    for s in (-1, 1):
        rot = L.rot_matrix(ry=s * pitch)
        # настил: доска по скату, нижняя грань ложится на фронтон
        d = slope_len / 2
        c = Vector((s * d * math.cos(pitch), (y0 + y1) / 2, apex - d * math.sin(pitch))) + rot.to_3x3() @ Vector((0, 0, 0.012))
        L.add_cube(bm, (slope_len, y1 - y0, 0.024), (0, 0, 0), 0, L.rot_matrix(ry=s * pitch, loc=c))
        rows = P['rows']
        for r in range(rows):
            row_len = slope_len / rows + 0.07
            d = slope_len * (r + 0.5) / rows + 0.025
            lift = 0.024 + rt / 2 + (rows - r) * 0.012           # верхние ряды лежат поверх нижних — ступеньки
            n_sh = 3 if r % 2 == 0 else 4
            wy = (y1 - y0) / n_sh
            for k in range(n_sh):
                yy = y0 + wy * (k + 0.5) + rnd.uniform(-0.01, 0.01)
                c = Vector((s * d * math.cos(pitch), yy, apex - d * math.sin(pitch))) + rot.to_3x3() @ Vector((0, 0, lift))
                m = L.rot_matrix(ry=s * pitch + rnd.uniform(-0.04, 0.04), rz=rnd.uniform(-0.03, 0.03), loc=c)
                L.add_cube(bs, (row_len + rnd.uniform(-0.02, 0.02), wy - 0.008, rt), (0, 0, 0), 0, m)
    # конёк: две доски «домиком» и торчащий вперёд брус
    for s in (-1, 1):
        c = Vector((s * 0.035, (y0 + y1) / 2, apex + 0.024 + rt + 0.045))
        L.add_cube(bm, (0.1, y1 - y0 + 0.05, 0.03), (0, 0, 0), 0, L.rot_matrix(ry=s * pitch * 0.8, loc=c))
    L.add_cube(bm, (0.06, y1 - y0 + 0.12, 0.05), (0, 0, 0), 0, L.rot_matrix(loc=(0, (y0 + y1) / 2 - 0.03, apex + 0.024 + rt + 0.075)))
    roof = L.new_object(col, "RoofDeck", bm, [m_sh])
    shingles = L.new_object(col, "Shingles", bs, [m_sh])
    for ob in (roof, shingles):
        L.box_uv(ob, grain=0, offset=(rnd.random(), rnd.random()))
        L.bevel(ob, 0.006, 1)

    # --- свеча в нише ---
    bm = bmesh.new()
    cx, cy, cz = flame_base
    cr, ch = P['candle_r'], P['candle_h']
    L.add_cyl(bm, cr, cr * 0.95, ch, (cx, cy, cz + ch / 2), seg=12)
    L.add_torus(bm, cr - 0.003, 0.006, (cx, cy, cz + ch - 0.003), seg=12, ring=6)
    for k in range(4):
        a = rnd.uniform(-2.8, -0.4)
        ln = rnd.uniform(0.02, 0.05)
        x, y = cx + math.cos(a) * (cr + 0.001), cy + math.sin(a) * (cr + 0.001)
        L.add_cyl(bm, 0.006, 0.006, ln, (x, y, cz + ch - ln / 2), seg=6)
        L.add_blob(bm, (0.016, 0.016, 0.018), (x, y, cz + ch - ln), 0)
    L.add_blob(bm, (0.1, 0.08, 0.016), (cx, cy - 0.01, cz + 0.004), 0)       # лужица воска на полочке
    top = cz + ch - 0.003
    L.add_cyl(bm, 0.0035, 0.003, P['wick_h'], (cx, cy, top + P['wick_h'] / 2), seg=6, mi=1)
    L.new_object(col, "Candle", bm, [m_wax, m_wick])
    flame = (cx, cy, top + P['wick_h'])

    # --- знаки: солнце охрой (перед), бирюзовые дуги с точкой (бок), шевроны/«Y» (низ перед), ромб (бок) ---
    def face_pt(k, u, z, out):
        """Точка на грани k (0 перед −Y, 1 право +X, 2 зад, 3 лево −X) столба/головы на высоте z."""
        hx = (hw_ / 2 if z > hz0 + 0.02 else half(z))
        if k in (0, 2) and z > hz0 + 0.02:
            hx = hd / 2
        p = Vector((u, -(hx + out), z))
        a = k * math.pi / 2
        return Vector((p.x * math.cos(a) - p.y * math.sin(a), p.x * math.sin(a) + p.y * math.cos(a), p.z))

    def nrm(k):
        a = k * math.pi / 2
        return Vector((math.sin(a), -math.cos(a), 0))

    bm = bmesh.new()

    def strip(k, pts, r, mi):
        A.add_tube(bm, [face_pt(k, u, z, 0.0) for u, z in pts], r, ring=4, mi=mi, up=nrm(k), flat=0.4, phase=math.pi / 4)

    def disk(k, u, z, r, mi, seg=14):
        c = face_pt(k, u, z, 0.0)
        m = A.surf_matrix(nrm(k), c)
        L.add_cyl(bm, r, r, 0.012, (0, 0, 0), seg=seg, mi=mi, matrix=m)

    def ray(k, u, z, ang, ln, w, mi):
        c = face_pt(k, u, z, 0.0)
        n = nrm(k)
        side = Vector((n.y, -n.x, 0)) if k in (0, 2) else Vector((-n.y, n.x, 0))
        dirv = (side * math.cos(ang) + Vector((0, 0, 1)) * math.sin(ang)).normalized()
        tip = c + dirv * ln
        b0 = c + dirv.cross(n).normalized() * w
        b1 = c - dirv.cross(n).normalized() * w
        vs = []
        for off in (n * 0.006, -n * 0.004):
            vs.append([bm.verts.new(p + off) for p in (b0, tip, b1)])
        f0 = bm.faces.new(vs[0])
        f1 = bm.faces.new(list(reversed(vs[1])))
        fs = [f0, f1]
        for i in range(3):
            j = (i + 1) % 3
            fs.append(bm.faces.new((vs[0][i], vs[1][i], vs[1][j], vs[0][j])))
        for f in fs:
            f.material_index = mi
        bmesh.ops.recalc_face_normals(bm, faces=fs)

    sz = 0.89
    disk(0, 0.0, sz, 0.055, 0, seg=16)
    for i in range(8):
        a = i * math.pi / 4 + math.pi / 8
        u, z = math.cos(a) * 0.095, sz + math.sin(a) * 0.095
        ray(0, u, z, a, 0.036, 0.012, 0)
    # бок (+X): две бирюзовые дуги и охряная точка
    cz_ = 1.0
    for s in (1, -1):
        arc = [(math.cos(t) * 0.075 * s, cz_ + math.sin(t) * 0.075) for t in [(-1.0 + 2.0 * i / 8) for i in range(9)]]
        strip(1, arc, 0.014, 1)
    disk(1, 0.0, cz_, 0.022, 0)
    for z_ in (cz_ + 0.11, cz_ - 0.11):
        strip(1, [(0.0, z_ - 0.015), (0.0, z_ + 0.015)], 0.012, 1)
    # тот же знак на левом боку (видно с другого ракурса)
    for s in (1, -1):
        arc = [(math.cos(t) * 0.07 * s, cz_ + math.sin(t) * 0.07) for t in [(-1.0 + 2.0 * i / 8) for i in range(9)]]
        strip(3, arc, 0.014, 1)
    disk(3, 0.0, cz_, 0.02, 0)
    # низ перед: бирюзовый шеврон, точка, «Y», охряной шеврон
    strip(0, [(-0.07, 0.53), (0.0, 0.6), (0.07, 0.53)], 0.013, 1)
    disk(0, 0.0, 0.505, 0.014, 0, seg=8)
    strip(0, [(-0.055, 0.475), (0.0, 0.43), (0.055, 0.475)], 0.012, 1)
    strip(0, [(0.0, 0.43), (0.0, 0.37)], 0.012, 1)
    strip(0, [(-0.07, 0.36), (0.0, 0.31), (0.07, 0.36)], 0.013, 0)
    # ромб на правом боку внизу
    disk(1, -0.03, 0.42, 0.035, 1, seg=4)     # ромб — плоской плашкой (замкнутая полоска с острыми углами давала «иглу» контура)
    L.new_object(col, "Signs", bm, [m_ochre, m_teal])

    # --- ленты: две обвязки вокруг «талии», узел на переднем левом углу, хвосты ---
    bm = bmesh.new()

    def loop_pts(z, out, n=24, tilt=0.0):
        pts = []
        for i in range(n + 1):
            a = 2 * math.pi * i / n + math.pi / 4
            # скруглённый квадрат: |x|^4 + |y|^4 = r^4
            cx_, cy_ = math.cos(a), math.sin(a)
            k = (abs(cx_) ** 4 + abs(cy_) ** 4) ** -0.25
            h = half(z) + out
            pts.append((cx_ * k * h * 0.98, cy_ * k * h * 0.98, z + tilt * cx_))
        return pts
    A.add_tube(bm, loop_pts(0.745, 0.01, tilt=0.012), 0.008, ring=4, mi=0, up=(0, 0, 1), flat=4.5, cap=False, phase=math.pi / 4)
    A.add_tube(bm, loop_pts(0.695, 0.012, tilt=-0.01), 0.008, ring=4, mi=1, up=(0, 0, 1), flat=3.5, cap=False, phase=math.pi / 4)
    kx, ky = -half(0.72) * 0.85, -half(0.72) * 0.85       # узел — передний левый угол
    L.add_blob(bm, (0.06, 0.05, 0.06), (kx, ky, 0.72), 0)
    L.add_blob(bm, (0.05, 0.045, 0.05), (kx + 0.01, ky - 0.012, 0.70), 1)

    def tail(pts, w, mi, n=(-0.7, -0.7, 0)):
        A.add_tube(bm, pts, w, ring=4, mi=mi, up=n, flat=0.25, phase=math.pi / 4)
    # хвост, отлетающий влево (как в концепте)
    tail([(kx, ky, 0.71), (kx - 0.08, ky - 0.02, 0.70), (kx - 0.16, ky - 0.02, 0.68), (kx - 0.22, ky, 0.63)], 0.02, 0,
         n=(0, -1, 0.2))
    tail([(kx, ky, 0.70), (kx - 0.06, ky - 0.01, 0.62), (kx - 0.1, ky - 0.03, 0.52), (kx - 0.09, ky - 0.04, 0.44)], 0.02, 1)
    tail([(kx + 0.01, ky - 0.01, 0.69), (kx + 0.02, ky - 0.03, 0.6), (kx + 0.0, ky - 0.04, 0.5)], 0.018, 3)
    # хвосты на передней грани: жёлтый и ржавый
    for u, ln, mi in ((0.0, 0.17, 2), (0.08, 0.21, 3)):
        y = -half(0.6) - 0.012
        A.add_tube(bm, [(u, y, 0.69), (u + 0.005, y - 0.006, 0.6), (u - 0.004, y - 0.004, 0.69 - ln)], 0.018, ring=4, mi=mi,
                   up=(0, -1, 0), flat=0.25, phase=math.pi / 4)
    L.new_object(col, "Ribbons", bm, m_rib)

    # --- мох: бугристый «подол» вокруг основания (тело вращения + шум), справа выше; пара комьев на столбе ---
    from mathutils import noise as nz
    bm = bmesh.new()
    mp = P['moss_prof']
    seg = 32
    rows = []
    for (r, z) in mp:
        row = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            hk = 1 + P['moss_side'] * max(math.cos(a), 0) ** 2 - P['moss_front'] * max(-math.sin(a), 0)  # справа выше, спереди ниже
            rr = r * (1 + 0.22 * nz.noise(Vector((math.cos(a) * 3.5, math.sin(a) * 3.5, z * 5))))
            row.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, z * hk if z > 0 else 0.0)))
        rows.append(row)
    for r0, r1 in zip(rows[:-1], rows[1:]):
        for k in range(seg):
            bm.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]))
    bot = bm.verts.new((0, 0, 0))
    for k in range(seg):
        bm.faces.new((rows[0][(k + 1) % seg], rows[0][k], bot))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])   # верх открыт — он внутри столба
    for v in bm.verts:                               # комковатость
        if v.co.z > 0.005:
            w = min(v.co.z / 0.1, 1.0)          # у земли без шума — иначе складки и «иглы» контура
            d = nz.noise_vector(v.co * 7.0)
            v.co += Vector((d.x, d.y, d.z * 0.8)) * 0.05 * w
    for i, (x, y, z, sx, sy, sz_) in enumerate([(0.15, -0.08, 0.36, 0.1, 0.16, 0.2), (-0.14, -0.13, 0.27, 0.12, 0.12, 0.13),
                                               (0.12, 0.13, 0.33, 0.1, 0.14, 0.16)]):
        A.add_rock(bm, (sx, sy, sz_), (x, y, z), seed=60 + i, subdiv=3, amp=0.15, freq=2.5, flat_bottom=False)
    # комья по краю «подола» — бугристый, «облачный» силуэт, как мазки в концепте
    for i in range(P['moss_lumps']):
        a = 2 * math.pi * (i + rnd.uniform(-0.3, 0.3)) / P['moss_lumps']
        r = rnd.uniform(0.2, 0.28)
        hk = 1 + P['moss_side'] * max(math.cos(a), 0) ** 2 - P['moss_front'] * max(-math.sin(a), 0)
        sz_ = rnd.uniform(0.1, 0.16) * hk
        A.add_rock(bm, (rnd.uniform(0.14, 0.2), rnd.uniform(0.12, 0.17), sz_), (math.cos(a) * r, math.sin(a) * r, sz_ * 0.15),
                   seed=80 + i, subdiv=3, amp=0.2, freq=2.8, matrix=L.rot_matrix(rz=a), flat_bottom=False)
    L.new_object(col, "MossBase", bm, [m_moss])
    return sc, flame


sc, flame = build()
EXPORT = globals().get("EXPORT") or L.want_export()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("TRIS", A.tri_count(objs))
A.preview_ao(sc)
result = L.finish(sc, "AltarWoodShrine", P, ("Post", "Head", "Roof", "MossBase"), CONCEPT_DIR, target=(0, 0, 0.8), dist=3.9,
                  views=(25, -30), height=0.42, version="v6", export=EXPORT,
                  meta={"collider": "box", "sockets": {"Flame": flame}})
print("RESULT", result)
