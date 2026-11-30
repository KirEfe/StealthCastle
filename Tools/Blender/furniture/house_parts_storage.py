"""Общие детали для предметов старого дома «хранение и прялка»
(house_bookcase, house_shelf_jars, house_washstand, house_spinning_wheel).

Неровная доска/брус, книги (стоячий ряд, наклонные, стопка), банки и склянки (тела вращения), свеча с наплывами,
горшок-череп, ткань-полотно, подсчёт треугольников и уборка старых версий.
furn_lib / furn_shapes не трогаем — всё своё здесь.
"""
import glob
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

import furn_lib as L
import furn_shapes as S


# ---------------------------------------------------------------- материалы, служебное
def wood(name, color, tex="T_wood_beam.jpg", mix=0.6):
    """Дерево: тон — цветом, текстура даёт только волокна."""
    return L.material(name, color, tex=tex, tex_mix=mix)


def prep_ink():
    """Контур-предпросмотр не отбрасывает тень (толстая оболочка затеняла бы верх доски в рендере Blender)."""
    ink = bpy.data.materials.get("FL_InkPreview") or bpy.data.materials.new("FL_InkPreview")
    ink.use_nodes = True
    ink.use_backface_culling_shadow = True
    return ink


def ink_no_even(names):
    """Контур-предпросмотр без «ровной толщины» (use_even_offset) у объектов names: у ткани на тонкой кромке
    ровная толщина давала в Blender иглы до 0,4 м. В игре контур — сдвиг вдоль нормалей, ровной толщины нет,
    так предпросмотр ближе к игре. furn_lib не меняем: оборачиваем L.ink_preview на время запуска."""
    orig = getattr(L.ink_preview, "_orig", L.ink_preview)

    def ink_preview(objs, width, *a, **kw):
        orig(objs, width, *a, **kw)
        for ob in objs:
            md = ob.modifiers.get("InkPreview") if ob.name in names else None
            if md:
                md.use_even_offset = False
    ink_preview._orig = orig
    L.ink_preview = ink_preview


def bbox(objs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = -lo
    for ob in objs:
        for v in ob.data.vertices:
            w = ob.matrix_world @ v.co
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def report(sc):
    """Треугольники (с фасками, без контура) и габарит — в лог запуска."""
    objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
    sc.view_layers[0].update()                     # matrix_world новых объектов
    lo, hi = bbox(objs)
    print("TRIS", S.tri_count(sc, objs))
    print("BBOX", tuple(round(x, 3) for x in (hi - lo)), "LO", tuple(round(x, 3) for x in lo))


def clean_versions(concept_dir, keep):
    """Промежуточные рендеры/листы удаляем, оставляем версию keep."""
    for f in glob.glob(concept_dir + "/blender_v*_*.png") + glob.glob(concept_dir + "/cmp_v*.jpg"):
        base = os.path.basename(f)
        if not (base.startswith(f"blender_{keep}_") or base == f"cmp_{keep}.jpg"):
            os.remove(f)


def smooth(bm, mis=None):
    """Гладкое затенение граней (тела вращения: кувшин, таз, банки) — без граней-«карандаша»."""
    for f in bm.faces:
        if mis is None or f.material_index in mis:
            f.smooth = True


def poke_ngons(bm, min_sides=5):
    """Плоские n-угольники (торцы) → веер: на них контур давал шипы."""
    ng = [f for f in bm.faces if len(f.verts) >= min_sides]
    if ng:
        bmesh.ops.poke(bm, faces=ng)


# ---------------------------------------------------------------- доски и брусья
def plank(col, name, size, loc, mat, rot=(0, 0, 0), lump=0.0, bend=0.0, flare=None, cuts=None, seed=0,
          bevel=0.008, grain=None, step=0.2, bseg=2):
    """Неровная доска/брус. Длинная ось — grain (по умолчанию самая длинная сторона).
    lump — волнистость граней (м), bend — прогиб к середине вдоль grain (по оси «вверх» доски, м),
    flare=(ось, сторона ±1, м) — раздача к концу (брус шире книзу)."""
    g = grain if grain is not None else max(range(3), key=lambda i: size[i])
    a, b = [i for i in range(3) if i != g]
    up = 2 if g != 2 else 1
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    if cuts is None:
        cuts = [1, 1, 1]
        cuts[g] = max(2, int(size[g] / step))
        cuts = tuple(cuts)

    def warp(co, s):
        u = co[g] / s[g]
        if flare:
            ax, side, amt = flare
            t = max(0.0, (u * side) + 0.5)                # 0 … 1 к концу side
            if co[ax] > 0:
                co[ax] += amt * t ** 2
        if lump:
            sa = 1 if co[a] > 0 else -1
            sb = 1 if co[b] > 0 else -1
            co[a] += sa * lump * math.sin(u * 7.3 + ph[0] + sb) * (0.6 + 0.4 * math.sin(u * 3 + ph[1]))
            co[b] += sb * lump * math.sin(u * 6.1 + ph[2] + sa) * (0.6 + 0.4 * math.sin(u * 4 + ph[3]))
        if bend:
            co[up] += bend * (1 - (2 * u) ** 2)
        return co
    ob = L.board(col, name, size, loc, mat, cuts=cuts, warp=warp, rot=rot)
    # у T_wood_beam волокна вдоль U: L.box_uv кладёт V вдоль grain — меняем местами (как в house_parts_seating)
    L.box_uv(ob, grain=g, offset=(rnd.random(), rnd.random()))
    uv = ob.data.uv_layers.active.data
    for d in uv:
        d.uv = (d.uv[1], d.uv[0])
    if bevel:
        L.bevel(ob, bevel, bseg)
    return ob


def beam_bm(bm, p0, p1, w, d, mi=0, lump=0.0, seed=0, up=(0, 0, 1)):
    """Тёсаный брус от p0 к p1 (сечение w × d) в общий bmesh: ножки, распорки, стойки."""
    p0, p1 = Vector(p0), Vector(p1)
    ax = p1 - p0
    ln = ax.length
    z = ax.normalized()
    x = Vector(up).cross(z)
    if x.length < 1e-4:
        x = Vector((1, 0, 0)).cross(z)
    x.normalize()
    y = z.cross(x)
    M = Matrix((x, y, z)).transposed().to_4x4()
    M.translation = (p0 + p1) / 2
    n = max(2, int(ln / 0.15))
    rnd = random.Random(seed)
    ph = rnd.uniform(0, 6)
    rows = []
    for i in range(n + 1):
        u = i / n
        k = 1 + lump * math.sin(u * 7 + ph)
        row = []
        for cx, cy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            row.append(bm.verts.new(M @ Vector((cx * w / 2 * k, cy * d / 2 * (2 - k), (u - 0.5) * ln))))
        rows.append(row)
    faces = []
    for i in range(n):
        r0, r1 = rows[i], rows[i + 1]
        for j in range(4):
            faces.append(bm.faces.new((r0[j], r0[(j + 1) % 4], r1[(j + 1) % 4], r1[j])))
    faces.append(bm.faces.new(list(reversed(rows[0]))))
    faces.append(bm.faces.new(rows[-1]))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


# ---------------------------------------------------------------- колесо
def rim_ring(bm, R, rr, ra, center, joints=(), joint_w=0.01, seg=48, ring=8, mi=0, mi_joint=1, wobble=0.0, square=1.0):
    """Обод колеса в плоскости XZ (ось — Y): замкнутая трубка радиуса R, сечение rr (по радиусу) × ra (по оси).
    joints — углы стыков косяков (рад): у них — узкая полоса материала mi_joint шириной joint_w (м).
    Стык нарисован, а не щелью: щель давала просвет и рвала контур; цельная трубка — одна оболочка контура.
    wobble — лёгкая неровность толщины косяков (м); square < 1 — сечение ближе к прямоугольнику (плоский обод)."""
    jw = joint_w / R / 2
    angs = [2 * math.pi * i / seg for i in range(seg)]
    for j in joints:
        j %= 2 * math.pi
        angs = [a for a in angs if min(abs(a - j), 2 * math.pi - abs(a - j)) > jw * 1.5]
        angs += [(j - jw) % (2 * math.pi), (j + jw) % (2 * math.pi)]
    angs.sort()
    cx, cy, cz = center
    rows = []
    for a in angs:
        k = 1.0 + wobble * math.sin(a * 6 + 1.3) / rr
        row = []
        for b in range(ring):
            t = 2 * math.pi * b / ring
            ct = math.copysign(abs(math.cos(t)) ** square, math.cos(t))
            st = math.copysign(abs(math.sin(t)) ** square, math.sin(t))
            r = R + ct * rr * k
            row.append(bm.verts.new((cx + math.cos(a) * r, cy + st * ra, cz + math.sin(a) * r)))
        rows.append(row)
    faces = []
    n = len(rows)
    for i in range(n):
        a0, a1 = angs[i], angs[(i + 1) % n] + (2 * math.pi if i == n - 1 else 0)
        am = (a0 + a1) / 2
        is_j = any(min(abs(am - j % (2 * math.pi)), 2 * math.pi - abs(am - j % (2 * math.pi))) < jw for j in joints)
        r0, r1 = rows[i], rows[(i + 1) % n]
        for b in range(ring):
            f = bm.faces.new((r0[b], r1[b], r1[(b + 1) % ring], r0[(b + 1) % ring]))
            f.material_index = mi_joint if is_j else mi
            faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


# ---------------------------------------------------------------- книги
def book(bm, M, t, d, h, ci, paper, band=None, pages=False):
    """Книга корешком к −Y, низ на z = 0 (локально): цельный блок обложки. Полоски тиснения — не отдельные тела
    (их контур давал «скобки»), а пояски корешка другого материала на том же блоке."""
    zs = [0.0, h * 0.13, h * 0.17, h * 0.83, h * 0.87, h] if band is not None else [0.0, h]
    cs = ((-t / 2, -d / 2), (t / 2, -d / 2), (t / 2, d / 2), (-t / 2, d / 2))
    rows = [[bm.verts.new(M @ Vector((x, y, z))) for x, y in cs] for z in zs]
    faces = []
    for i in range(len(rows) - 1):
        for j in range(4):
            f = bm.faces.new((rows[i][j], rows[i][(j + 1) % 4], rows[i + 1][(j + 1) % 4], rows[i + 1][j]))
            f.material_index = band if (band is not None and j == 0 and i in (1, 3)) else ci
            faces.append(f)
    for row in (list(reversed(rows[0])), rows[-1]):
        f = bm.faces.new(row)
        f.material_index = ci
        faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    if pages:
        L.add_cube(bm, (t - 0.01, 0.01, h - 0.012), (0, d / 2 + 0.002, h / 2), paper, M)


def lean_matrix(x_touch, y, t, h, a, side):
    """Наклонная книга: опирается на ряд, граница которого x_touch; side=−1 — верх влево (ряд слева),
    +1 — верх вправо (ряд справа). Возвращает (матрица, ширина по X)."""
    w = h * math.sin(a) + t * math.cos(a)
    xc = x_touch - side * (t / 2 * math.cos(a) + h * math.sin(a))
    lift = t / 2 * math.sin(a)
    return L.rot_matrix(ry=side * a, loc=(xc, y, lift)), w


def book_group(bm, rnd, x_wall, x_limit, z0, y_front, clear, cover_mis, paper, band, side=1, n=(4, 6), lean=(1, 2),
               d=(0.2, 0.25), hk=(0.72, 0.92), t=(0.04, 0.06), band_p=0.5):
    """Группа книг от стенки x_wall в сторону side (+1 вправо, −1 влево): ряд стоячих, затем 1–2 наклонных,
    опирающихся на ряд (как на концепте). Возвращает x конца группы."""
    x = x_wall
    for _ in range(rnd.randint(*n)):
        tt = rnd.uniform(*t)
        if (x_limit - x - tt) * side < 0:
            break
        h = clear * rnd.uniform(*hk)
        dd = rnd.uniform(*d)
        M = L.rot_matrix(rz=math.radians(rnd.uniform(-4, 4)), loc=(x + side * tt / 2, y_front + dd / 2 + rnd.uniform(0, 0.03), z0))
        book(bm, M, tt, dd, h, rnd.choice(cover_mis), paper, band if rnd.random() < band_p else None)
        x += side * (tt + 0.002)
    for _ in range(rnd.randint(*lean)):
        tt = rnd.uniform(*t)
        h = clear * rnd.uniform(0.72, 0.85)
        dd = rnd.uniform(*d)
        a = math.radians(rnd.uniform(16, 28))
        # книга опирается верхним углом на ряд: её верх клонится к стенке (−side)
        M, w = lean_matrix(x, y_front + dd / 2, tt, h, a, -side)
        if (x_limit - (x + side * w)) * side < 0:
            break
        M = Matrix.Translation((0, 0, z0)) @ M
        book(bm, M, tt, dd, h, rnd.choice(cover_mis), paper, band if rnd.random() < band_p else None)
        x += side * (w + 0.004)
    return x


def book_lying(bm, M, t, d, w, ci, paper, band=None):
    """Лежащая книга: толщина t по Z, ширина обложки w по X, корешок к −Y. Низ на z = 0."""
    book(bm, M @ L.rot_matrix(ry=math.pi / 2, loc=(0, 0, t / 2)) @ Matrix.Translation((0, 0, -w / 2)),
         t, d, w, ci, paper, band)


# ---------------------------------------------------------------- банки, склянки, свечи
def jar(bm, M, r, h, glass, fill, cork, label=None, fill_k=0.7, seg=14):
    """Банка: нижняя часть — с содержимым (fill), плечо и горло — стекло, пробка. Этикетка — не отдельное тело
    (контур делал из неё коробку), а грани корпуса спереди (−Y) в материале label."""
    hf = h * fill_k
    zl0, zl1 = h * 0.3, h * 0.58
    vs = S.lathe(bm, [(0.0, 0.0), (r * 0.92, 0.0), (r, h * 0.05), (r, zl0), (r, zl1), (r, hf)], seg=seg, mi=fill, matrix=M)
    if label is not None:
        bm.normal_update()
        fwd = (M.to_3x3() @ Vector((0, -1, 0))).normalized()
        zc0 = (M @ Vector((0, 0, zl0))).z
        zc1 = (M @ Vector((0, 0, zl1))).z
        for f in {f for v in vs for f in v.link_faces}:
            c = f.calc_center_median()
            if zc0 < c.z < zc1 and f.normal.dot(fwd) > 0.85:
                f.material_index = label
    S.lathe(bm, [(r, hf), (r, h * 0.78), (r * 0.82, h * 0.86), (r * 0.7, h * 0.88), (r * 0.72, h * 0.92), (r * 0.7, h * 0.92)],
            seg=seg, mi=glass, matrix=M)
    S.lathe(bm, [(r * 0.66, h * 0.9), (r * 0.7, h * 0.92), (r * 0.74, h), (r * 0.6, h * 1.03), (0.0, h * 1.035)],
            seg=seg, mi=cork, matrix=M)


def bottle(bm, M, r, h, glass, cork, seg=12):
    """Бутыль: тело, плечо, горлышко, пробка."""
    S.lathe(bm, [(0.0, 0.0), (r, 0.0), (r, h * 0.62), (r * 0.6, h * 0.74), (r * 0.32, h * 0.8), (r * 0.3, h * 0.92), (r * 0.36, h * 0.93)],
            seg=seg, mi=glass, matrix=M, close_top=True)
    S.lathe(bm, [(r * 0.3, h * 0.92), (r * 0.34, h), (0.0, h * 1.01)], seg=8, mi=cork, matrix=M)


def candle(bm, M, r, h, rnd, wax, wick, drips=6, puddle=2.8):
    """Свеча с наплывами воска по бокам и лужицей у основания; низ на z = 0."""
    S.lathe(bm, [(0.0, 0.0), (r, 0.0), (r * 0.98, h * 0.9), (r * 0.9, h), (r * 0.5, h * 0.97), (0.0, h * 0.96)], seg=12,
            mi=wax, matrix=M)
    for _ in range(drips):
        a = rnd.uniform(0, 2 * math.pi)
        ln = h * rnd.uniform(0.25, 0.6)
        p = M @ Vector((math.cos(a) * r * 0.95, math.sin(a) * r * 0.95, h - ln / 2 - 0.01))
        L.add_blob(bm, (r * 0.55, r * 0.55, ln), tuple(p), wax)
    if puddle:
        L.add_blob(bm, (r * puddle, r * puddle * 0.85, r * 0.5), tuple(M @ Vector((r * 0.3, 0, r * 0.1))), wax)
    if wick is not None:          # фитиль — только у крупных свечей: у мелкого контур делает из него чёрный шар
        L.add_cyl(bm, 0.0022, 0.0018, 0.016, (0, 0, h * 0.96 + 0.008), seg=4, mi=wick, matrix=M)


def skull_pot(bm, M, r, bone, dark):
    """Горшок-череп: шар без макушки (открытый сверху), глазницы, нос, челюсть; лицом к −Y, низ на z = 0."""
    prof = [(0.0, 0.0)]
    for k in range(1, 9):
        a = -math.pi / 2 + math.pi * 0.82 * k / 8
        prof.append((r * math.cos(a), r + r * math.sin(a)))
    top = prof[-1]
    prof += [(top[0] * 0.8, top[1]), (top[0] * 0.8, top[1] - r * 0.3), (0.0, top[1] - r * 0.3)]
    S.lathe(bm, prof, seg=14, mi=bone, matrix=M)
    for s in (-1, 1):
        L.add_blob(bm, (r * 0.5, r * 0.3, r * 0.45), tuple(M @ Vector((s * r * 0.38, -r * 0.82, r * 1.05))), dark)
    L.add_blob(bm, (r * 0.22, r * 0.2, r * 0.3), tuple(M @ Vector((0, -r * 0.95, r * 0.68))), dark)
    L.add_cube(bm, (r * 1.1, r * 0.6, r * 0.32), (0, -r * 0.55, r * 0.22), bone, M)


# ---------------------------------------------------------------- ткань
def sheet(bm, fn, nu, nv, thick, mi_fn=lambda i, j: 0):
    """Ткань: поверхность fn(u, v) → (x, y, z), утолщённая в замкнутую пластину."""
    uvl = S.uv_layer(bm)
    pts = [[Vector(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]

    def nrm(i, j):
        du = pts[min(i + 1, nu)][j] - pts[max(i - 1, 0)][j]
        dv = pts[i][min(j + 1, nv)] - pts[i][max(j - 1, 0)]
        n = du.cross(dv)
        return n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))
    F = [[bm.verts.new(pts[i][j] + nrm(i, j) * thick / 2) for j in range(nv + 1)] for i in range(nu + 1)]
    B = [[bm.verts.new(pts[i][j] - nrm(i, j) * thick / 2) for j in range(nv + 1)] for i in range(nu + 1)]
    faces = []

    def quad(vs, mi, uvs=None):
        f = bm.faces.new(vs)
        f.material_index = mi
        if uvs:
            for lp, t in zip(f.loops, uvs):
                lp[uvl].uv = t
        faces.append(f)
    for i in range(nu):
        for j in range(nv):
            mi = mi_fn(i, j)
            uvs = [(i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)]
            quad((F[i][j], F[i + 1][j], F[i + 1][j + 1], F[i][j + 1]), mi, uvs)
            quad((B[i][j], B[i][j + 1], B[i + 1][j + 1], B[i + 1][j]), mi, [uvs[0], uvs[3], uvs[2], uvs[1]])
    for i in range(nu):
        quad((F[i][0], B[i][0], B[i + 1][0], F[i + 1][0]), mi_fn(i, 0))
        quad((F[i][nv], F[i + 1][nv], B[i + 1][nv], B[i][nv]), mi_fn(i, nv - 1))
    for j in range(nv):
        quad((F[0][j], F[0][j + 1], B[0][j + 1], B[0][j]), mi_fn(0, j))
        quad((F[nu][j], B[nu][j], B[nu][j + 1], F[nu][j + 1]), mi_fn(nu - 1, j))
    bmesh.ops.recalc_face_normals(bm, faces=faces)
