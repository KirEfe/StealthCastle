"""Колодец (концепт: ArtSource/Generated/Props/well/concept.jpg). В Unity — «Well».

Круглый сруб из тёсаных серых камней (три ряда + венец из крупных плит сверху) на тёмной сердцевине-«растворе»
(она даёт швы между камнями и толстый контур сруба), внутри — тёмная вода. Две толстые стойки уходят в кладку
и держат двускатную крышу из дранки (скаты к лицу и к спине, фронтоны слева и справа: затяжка и причелины).
Между стойками — ворот-бревно с намотанной верёвкой, справа — рукоять; на верёвке — деревянное ведро с обручами.
Толстый контур — сердцевина сруба и плита-основа крыши; камни, дранка, стойки и мелочь — тонкий. Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import bpy  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
import yard_parts_wattle as W  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

importlib.reload(L)
importlib.reload(S)
importlib.reload(W)

P = dict(
    ring_r=0.72, inner_r=0.47, rim_h=0.82,      # сруб: внешний радиус по камням, радиус проёма, верх венца
    rows=(0.2, 0.2, 0.22), row_n=(14, 13, 14),  # ряды камней снизу: высоты и число камней по кругу
    stone_d=0.14, gap=0.016, cap_h=0.2, cap_n=12, cap_out=0.03,   # толщина камня, шов; венец: высота, число, свес
    water_z=0.5,
    post_x=0.56, post_wd=(0.145, 0.13), post_z0=0.35,   # стойки: |x|, сечение (X, Y), низ (утоплен в кладку)
    eave=(0.54, 1.6), ridge_z=2.21, roof_t=0.06, roof_x=0.77,   # крыша: свес по Y и высота свеса, конёк, толщина, полудлина по X
    shingle=(0.22, 0.27, 0.035), shingle_rows=5, shingle_tilt=0.16,   # дранка: ширина, длина по скату, толщина; ряды; подъём низа (рад)
    ridge_board=(0.13, 0.035),
    tie_z=1.55, tie=(0.12, 0.11),               # затяжка фронтона (по Y): высота, сечение
    barge=(0.07, 0.1),                          # причелины вдоль ската: толщина по X, высота
    winch_z=1.2, winch_r=0.085, rope_r=0.013, coils=6,
    crank_x=0.84, crank_drop=0.15,
    bucket_z=0.74, bucket=(0.09, 0.112, 0.19),  # ведро: низ; радиус дна, верха, высота
    seed=5,
    ink=0.05, ink_fine=0.02,
)
STONES = [(0.42, 0.43, 0.44), (0.37, 0.38, 0.39), (0.47, 0.47, 0.46), (0.40, 0.41, 0.40)]
STONE_MOSS = (0.42, 0.45, 0.36)
MORTAR = (0.24, 0.25, 0.26)
WATER = (0.10, 0.13, 0.14)
WOOD = (0.47, 0.43, 0.36)
SHINGLE = (0.52, 0.47, 0.39)
SHINGLE_MOSS = (0.47, 0.49, 0.36)
ROPE = (0.56, 0.46, 0.33)
BUCKET = (0.62, 0.48, 0.32)
IRON = (0.24, 0.24, 0.26)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/well"
VERSION = "v8"


def rbox(bm, size, mi=0, matrix=None, p=3.0, n=2, jitter=0.0, rnd=None):
    """Скруглённый брусок-камень (куб-сфера с p-нормой), 48 треугольников; matrix ставит на место."""
    vmap = {}

    def V(i, j, k):
        key = (i, j, k)
        if key not in vmap:
            c = [2 * i / n - 1, 2 * j / n - 1, 2 * k / n - 1]
            nn = sum(abs(x) ** p for x in c) ** (1 / p)
            c = [x / nn for x in c]
            if jitter and rnd:
                c = [x * (1 + rnd.uniform(-jitter, jitter)) for x in c]
            co = Vector((c[0] * size[0] / 2, c[1] * size[1] / 2, c[2] * size[2] / 2))
            vmap[key] = bm.verts.new(matrix @ co if matrix is not None else co)
        return vmap[key]
    faces = []
    for ax in range(3):
        o = [i for i in range(3) if i != ax]
        for side in (0, n):
            for u in range(n):
                for w in range(n):
                    def idx(a, b):
                        k = [0, 0, 0]
                        k[ax], k[o[0]], k[o[1]] = side, a, b
                        return V(*k)
                    faces.append(bm.faces.new((idx(u, w), idx(u + 1, w), idx(u + 1, w + 1), idx(u, w + 1))))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def frame_at(ang, r, z):
    """Матрица камня на окружности: X — по касательной, Y — наружу, Z — вверх."""
    rad = Vector((math.cos(ang), math.sin(ang), 0))
    tan = Vector((-math.sin(ang), math.cos(ang), 0))
    m = Matrix((tan, rad, Vector((0, 0, 1)))).transposed().to_4x4()
    m.translation = rad * r + Vector((0, 0, z))
    return m


def prism_x(bm, section, x0, x1, mi=0):
    """Тело вдоль X по сечению section [(y, z), ...] (обход по контуру), торцы — веером из центра."""
    a = [bm.verts.new((x0, y, z)) for y, z in section]
    b = [bm.verts.new((x1, y, z)) for y, z in section]
    n = len(section)
    faces = [bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])) for i in range(n)]
    for ring, x in ((a, x0), (b, x1)):
        cy = sum(y for y, _ in section) / n
        cz = sum(z for _, z in section) / n
        c = bm.verts.new((x, cy, cz))
        faces += [bm.faces.new((ring[i], ring[(i + 1) % n], c)) for i in range(n)]
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("Well")
    col = sc.collection
    m_st = [L.material(f"WL_Stone{i}", c, tex="T_wall_stone.jpg", tex_mix=0.35) for i, c in enumerate(STONES)]
    m_st.append(L.material("WL_StoneMoss", STONE_MOSS, tex="T_wall_stone.jpg", tex_mix=0.35))
    W_ST = [1, 1, 1, 0.8, 0.2]
    m_mortar = L.material("WL_Mortar", MORTAR)
    m_water = L.material("WL_Water", WATER, rough=0.2)
    m_wood = L.material("WL_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_sh = L.material("WL_Shingle", SHINGLE, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_shm = L.material("WL_ShingleMoss", SHINGLE_MOSS, tex="T_wood_beam.jpg", tex_mix=0.5)
    m_rope = L.material("WL_Rope", ROPE)
    m_bucket = L.material("WL_Bucket", BUCKET, tex="T_wood_beam.jpg", tex_mix=0.5)
    m_iron = L.material("WL_Iron", IRON, rough=0.55)

    R, Ri, Hr = P['ring_r'], P['inner_r'], P['rim_h']
    sd, gap = P['stone_d'], P['gap']
    ch = P['cap_h']
    z_cap = Hr - ch

    # --- сердцевина сруба: кольцо (раствор), внутри — тёмная вода ---
    bm = bmesh.new()
    rc = R - sd * 0.75
    S.lathe(bm, [(Ri + 0.02, 0.0), (rc, 0.0), (rc, z_cap + 0.02), (Ri + 0.02, z_cap + 0.02), (Ri + 0.02, 0.0)], seg=24)
    core = L.new_object(col, "Core", bm, [m_mortar])
    bm = bmesh.new()
    L.add_cyl(bm, Ri + 0.03, Ri + 0.03, 0.04, (0, 0, P['water_z']), seg=16)
    L.new_object(col, "Water", bm, [m_water])

    # --- камни: ряды по кругу со сдвигом, сверху венец из крупных плит ---
    bm = bmesh.new()
    z = 0.0
    for k, (h, n) in enumerate(zip(P['rows'], P['row_n'])):
        off = rnd.uniform(0, 2 * math.pi / n) + (math.pi / n if k % 2 else 0)
        edges = sorted(off + 2 * math.pi * (i + rnd.uniform(-0.18, 0.18)) / n for i in range(n))
        for i in range(n):
            a0, a1 = edges[i], edges[(i + 1) % n] + (2 * math.pi if i == n - 1 else 0)
            am = (a0 + a1) / 2
            w = (a1 - a0) * (R - sd / 2) - gap
            hh = h - gap
            m = frame_at(am, R - sd / 2 + rnd.uniform(-0.008, 0.008), z + h / 2 + rnd.uniform(-0.01, 0.01)) @ \
                Matrix.Rotation(rnd.uniform(-0.05, 0.05), 4, 'Y')
            rbox(bm, (w, sd * rnd.uniform(0.9, 1.1), hh * rnd.uniform(0.88, 1.0)), mi=rnd.choices(range(5), W_ST)[0],
                 matrix=m, p=rnd.uniform(2.3, 2.9), jitter=0.07, rnd=rnd)
        z += h
    # венец: плиты от проёма до свеса, по две дуги между стойками
    px = P['post_x']
    pw = P['post_wd'][0]
    half_gap = math.asin((P['post_wd'][1] / 2 + 0.02) / px)
    depth = R + P['cap_out'] - Ri
    for a_start in (0.0, math.pi):
        a0, a1 = a_start + half_gap, a_start + math.pi - half_gap
        n = P['cap_n'] // 2
        for i in range(n):
            b0 = a0 + (a1 - a0) * i / n
            b1 = a0 + (a1 - a0) * (i + 1) / n
            am = (b0 + b1) / 2
            rm = Ri + depth / 2
            w = (b1 - b0) * (R - 0.05) - gap
            m = frame_at(am, rm, z_cap + ch / 2 + rnd.uniform(0, 0.012))
            rbox(bm, (w, depth, ch - gap), mi=rnd.choices(range(5), [1, 1, 1, 0.8, 0.6])[0], matrix=m,
                 p=rnd.uniform(2.6, 3.2), jitter=0.05, rnd=rnd)
    stones = L.new_object(col, "Stones", bm, m_st)
    L.box_uv(stones, grain=2, scale=0.8, offset=(rnd.random(), rnd.random()))

    # --- крыша: геометрия скатов ---
    ye, ze = P['eave']
    zr = P['ridge_z']
    th = math.atan2(zr - ze, ye)
    Ls = math.hypot(ye, zr - ze)
    t = P['roof_t']
    RX = P['roof_x']
    dz_t = t / math.cos(th)

    def plane_frame(s, u, v, lift=0.0):
        """Точка на верхней грани ската s (−1 — передний), u — вдоль X, v — от свеса к коньку; оси (X, вверх по скату, нормаль)."""
        n = Vector((0, s * math.sin(th), math.cos(th)))
        D = Vector((0, -s * math.cos(th), math.sin(th)))
        X = Vector((-s, 0, 0))
        p = Vector((u, s * (ye - v * math.cos(th)), ze + v * math.sin(th))) + n * lift
        m = Matrix((X, D, n)).transposed().to_4x4()
        m.translation = p
        return m

    # плита-основа (толстый контур): V-образное сечение
    bm = bmesh.new()
    sec = [(-ye, ze), (0.0, zr), (ye, ze), (ye - 0.0, ze - dz_t), (0.0, zr - dz_t), (-ye, ze - dz_t)]
    prism_x(bm, sec, -RX + 0.02, RX - 0.02)
    roof = L.new_object(col, "Roof", bm, [m_sh])
    L.box_uv(roof, grain=0)

    # дранка: ряды снизу вверх, каждый следующий перекрывает предыдущий; низ дощечки приподнят
    bm = bmesh.new()
    sw, sl, stt = P['shingle']
    nr = P['shingle_rows']
    step = (Ls - sl * 0.35) / nr
    for s in (-1, 1):
        for row in range(nr):
            v = step * row + sl / 2
            n_x = int(round(2 * RX / sw))
            shift = (sw / 2) * (row % 2)
            for i in range(n_x + (row % 2)):
                u = -RX + sw / 2 + i * sw - shift
                w = sw - 0.012
                if u - w / 2 < -RX:
                    w -= (-RX - (u - w / 2))
                    u = -RX + w / 2
                if u + w / 2 > RX:
                    w -= (u + w / 2 - RX)
                    u = RX - w / 2
                if w < 0.06:
                    continue
                m = plane_frame(s, u, v + rnd.uniform(-0.015, 0.015), lift=stt / 2 + 0.004 + row * 0.002) @ \
                    Matrix.Rotation(-P['shingle_tilt'] + rnd.uniform(-0.02, 0.02), 4, 'X') @ Matrix.Rotation(rnd.uniform(-0.04, 0.04), 4, 'Z')
                L.add_cube(bm, (w, sl * rnd.uniform(0.95, 1.05), stt), mi=1 if rnd.random() < 0.3 else 0, matrix=m)
    sh = L.new_object(col, "Shingles", bm, [m_sh, m_shm])
    L.box_uv(sh, grain=1, offset=(rnd.random(), rnd.random()))

    # конёк: две доски домиком
    bm = bmesh.new()
    rbw, rbt = P['ridge_board']
    for s in (-1, 1):
        m = plane_frame(s, 0.0, Ls - rbw / 2 + 0.03, lift=stt + 0.012 + rbt / 2)
        L.add_cube(bm, (2 * RX + 0.04, rbw, rbt), matrix=m)
    # причелины (по скатам на торцах) и затяжки фронтонов
    bw, bh = P['barge']
    for e in (-1, 1):
        for s in (-1, 1):
            m = plane_frame(s, e * (RX - bw / 2 - 0.01), Ls / 2, lift=-t - bh / 2 + 0.01)
            L.add_cube(bm, (bw, Ls + 0.02, bh), matrix=m)
        L.add_cube(bm, (P['tie'][0], 2 * ye - 0.12, P['tie'][1]), (e * px, 0.0, P['tie_z']))
    # стойки
    pd = P['post_wd'][1]
    for e in (-1, 1):
        W.square_post(bm, e * px, 0.0, pw, pd, zr - dz_t - P['post_z0'] + 0.01, z0=P['post_z0'], seed=3 + e)
    beams = L.new_object(col, "Beams", bm, [m_wood])
    L.box_uv(beams, grain=2, offset=(rnd.random(), rnd.random()))

    # --- ворот: бревно, ось через правую стойку, рукоять ---
    bm = bmesh.new()
    wz, wr = P['winch_z'], P['winch_r']
    L.add_cyl(bm, wr, wr * 0.95, 2 * px - pw + 0.02, (0, 0, 0), seg=10, matrix=L.rot_matrix(ry=math.pi / 2, loc=(0, 0, wz)))
    L.add_cyl(bm, 0.028, 0.028, pw + 0.12, (0, 0, 0), seg=6, matrix=L.rot_matrix(ry=math.pi / 2, loc=(px + 0.04, 0, wz)))
    cx = px + pw / 2 + 0.06
    cd = P['crank_drop']
    L.add_cube(bm, (0.045, 0.05, cd + 0.06), (cx, 0.0, wz - cd / 2))
    L.add_cyl(bm, 0.022, 0.022, P['crank_x'] - cx, (0, 0, 0), seg=6,
              matrix=L.rot_matrix(ry=math.pi / 2, loc=((P['crank_x'] + cx) / 2, 0.0, wz - cd)))
    winch = L.new_object(col, "Winch", bm, [m_wood])
    L.box_uv(winch, grain=0)

    # --- верёвка: витки на вороте и отвес к ведру ---
    bm = bmesh.new()
    rr = P['rope_r']
    for i in range(P['coils']):
        L.add_torus(bm, wr + rr * 0.8, rr, (-0.06 + i * rr * 2.1, 0, wz), seg=12, ring=5,
                    matrix=L.rot_matrix(ry=math.pi / 2, rz=0.06))
    bz = P['bucket_z']
    r0, r1, bh_ = P['bucket']
    hz = bz + bh_ + r1 + 0.01
    x_r = -0.06 + (P['coils'] - 1) * rr * 2.1
    S.tube(bm, S.spline([(x_r, -wr - rr, wz), (x_r * 0.6, -0.06, wz - 0.06), (0.0, -0.02, hz + 0.05), (0.0, -0.02, hz)], 0.04),
           rr, sides=5)
    L.add_blob(bm, (0.04, 0.04, 0.05), (0.0, -0.02, hz + 0.06))
    L.new_object(col, "Rope", bm, [m_rope])

    # --- ведро: клёпки (тело вращения), обручи, дужка ---
    bm = bmesh.new()
    S.lathe(bm, [(0.0, 0.0), (r0, 0.0), (r1, bh_), (r1 - 0.012, bh_), (r1 - 0.016, bh_ - 0.03), (0.0, bh_ - 0.03)], seg=12,
            center=(0, -0.02, bz))
    bucket = L.new_object(col, "Bucket", bm, [m_bucket])
    bm = bmesh.new()
    for f in (0.15, 0.8):
        L.add_torus(bm, r0 + (r1 - r0) * f + 0.004, 0.009, (0, -0.02, bz + bh_ * f), seg=12, ring=4)
    L.add_torus(bm, r1, 0.008, (0, -0.02, bz + bh_), seg=12, ring=4, matrix=L.rot_matrix(rx=math.pi / 2), arc=math.pi)
    L.new_object(col, "BucketIron", bm, [m_iron])
    for o in (bucket, core):
        for p in o.data.polygons:
            p.use_smooth = o is bucket
    for p in stones.data.polygons:
        p.use_smooth = True
    for o in col.objects:
        if o.name in ("Rope", "Winch", "BucketIron"):
            for p in o.data.polygons:
                p.use_smooth = True
    return sc


sc = build()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("TRIS", S.tri_count(sc, objs))
lo = Vector((1e9, 1e9, 1e9))
hi = -lo
for o in objs:
    for v in o.data.vertices:
        w = o.matrix_world @ v.co
        lo = Vector(map(min, lo, w))
        hi = Vector(map(max, hi, w))
print("SIZE", tuple(round(x, 3) for x in hi - lo), "LO", tuple(round(x, 3) for x in lo), "HI", tuple(round(x, 3) for x in hi))
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Core", "Roof")   # сердцевина сруба и плита крыши — толстый контур; камни, дранка, стойки, ворот, ведро — тонкий
result = L.finish(sc, "Well", P, FRAME, CONCEPT_DIR, target=(0, 0, 1.15), dist=5.6, views=(-28, 28), height=0.14,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature", "sockets": {}})
print("RESULT", result)
