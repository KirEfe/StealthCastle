"""Точки сбора ресурсов (02 §13, В11): девять видов, у каждого два состояния — полная (`Res<Kind>`) и собранная
(`Res<Kind>_Empty`). Собранная — то же место «после рук»: срезанные стебли, пустое дупло, ободранная береста.
Почему не пусто: игрок видит, что здесь было и что вырастет к новым суткам (02 §13 «точка пустеет и вырастает»).

Семейство в одном скрипте (как candle_tiers.py): общая роспись и части. Запуск — один вид и одно состояние:
    blender -b --factory-startup --python res_points.py -- <kind> <full|empty> [--export]
kind — имя ResourceKind3D: Nettle, Wax, Wood, Herb, Mushroom, Resin, Berry, Birchbark, Clay. Можно `all`.
Лицо смотрит в −Y, низ z = 0, центр по X/Y около 0. Размеры — в P. Цвет — атрибут "col" по углам граней
(R.paint_corners) + мазки шумом в материале; у сот A атрибута — маска ячеек (Voronoi).
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import altar_parts as A  # noqa: E402
import furn_lib as L  # noqa: E402
import nat_parts_crown as C  # noqa: E402
import nat_parts_rocks as R  # noqa: E402
import nat_parts_trees as T  # noqa: E402

for _m in (L, A, C, R, T):
    importlib.reload(_m)

P = dict(
    nettle=dict(stalks=7, h=(0.55, 0.78), spread=0.16, leaf=(0.12, 0.055), pairs=5, stub=(0.07, 0.13), seed=3),
    wax=dict(r=0.42, h=1.25, top_cut=0.18, hole_z=(0.42, 1.0), hole_w=0.44, comb_out=0.09, seed=5),
    wood=dict(sticks=13, len=(0.7, 1.1), r=(0.028, 0.05), pile=(0.5, 0.36), stray=3, seed=7),
    herb=dict(stems=9, h=(0.3, 0.46), tuft=(0.42, 0.42, 0.2), flower=0.03, stub=0.08, seed=11),
    mushroom=dict(caps=((0.02, 0.0, 0.21, 0.075), (-0.12, 0.04, 0.15, 0.058), (0.12, -0.05, 0.12, 0.05),
                        (-0.04, -0.09, 0.08, 0.036)), moss=(0.32, 0.24, 0.05), seed=13),
    resin=dict(r=0.28, h=0.85, drips=8, seed=17),
    berry=dict(size=(0.72, 0.72, 0.6), clusters=18, berry_r=0.034, seed=19),
    birchbark=dict(len=1.6, r=0.21, curls=4, strip=(0.15, 0.85), seed=23),
    clay=dict(size=(1.05, 0.8, 0.22), lumps=4, pit=(0.34, 0.24, 0.09), seed=29),
    strokes=(26.0, 0.10),            # мазки: масштаб шума (1/м), сила ±
    cells=(34.0, 0.18),              # ячейки сот: масштаб Voronoi, ширина перемычки (доля)
    ink=0.03, ink_fine=0.012,
)
COL = dict(
    leaf_dk=(0.13, 0.24, 0.17), leaf=(0.25, 0.40, 0.24), leaf_lt=(0.45, 0.58, 0.33), nettle=(0.20, 0.36, 0.22),
    stem=(0.36, 0.42, 0.22), cut=(0.72, 0.74, 0.50),
    bark=(0.36, 0.29, 0.22), bark_dk=(0.20, 0.16, 0.13), wood_in=(0.74, 0.58, 0.38), hollow=(0.07, 0.05, 0.05),
    comb=(0.95, 0.70, 0.22), comb_dk=(0.70, 0.42, 0.10), crumb=(0.80, 0.62, 0.30),
    twig=(0.70, 0.64, 0.56), twig_dk=(0.42, 0.36, 0.30),
    flower=(0.96, 0.82, 0.30), flower2=(0.92, 0.90, 0.82), flower3=(0.62, 0.50, 0.78),
    cap=(0.50, 0.30, 0.17), cap_lt=(0.66, 0.43, 0.24), stipe=(0.93, 0.88, 0.74), moss=(0.32, 0.44, 0.20),
    spruce=(0.33, 0.26, 0.21), resin=(0.98, 0.66, 0.16), resin_dk=(0.78, 0.40, 0.08), scrape=(0.80, 0.66, 0.44),
    berry=(0.86, 0.13, 0.17), berry_dk=(0.55, 0.06, 0.10), berry_green=(0.62, 0.70, 0.36),
    birch=(0.93, 0.92, 0.87), birch_dk=(0.16, 0.16, 0.17), birch_in=(0.82, 0.52, 0.30),
    clay=(0.70, 0.50, 0.36), clay_lt=(0.82, 0.64, 0.48), clay_wet=(0.42, 0.32, 0.27),
)
KINDS = ("Nettle", "Wax", "Wood", "Herb", "Mushroom", "Resin", "Berry", "Birchbark", "Clay")
OUT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/res_points"


# --------------------------------------------------------------------------------------------------- материал, роспись
def paint_material():
    """Цвет — атрибут "col"; где альфа > 0 — ячейки сот (тёмные перемычки Voronoi); мазки гуашью — шум."""
    m = bpy.data.materials.get("RP_Paint")
    if m:
        return m
    m = bpy.data.materials.new("RP_Paint")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    ln = nt.links.new
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = 0.85
    ln(bs.outputs[0], out.inputs[0])
    at = nt.nodes.new('ShaderNodeAttribute')
    at.attribute_type = 'GEOMETRY'
    at.attribute_name = "col"
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    vo = nt.nodes.new('ShaderNodeTexVoronoi')
    vo.feature = 'DISTANCE_TO_EDGE'
    vo.inputs['Scale'].default_value = P['cells'][0]
    ln(geo.outputs['Position'], vo.inputs['Vector'])
    edge = nt.nodes.new('ShaderNodeMapRange')         # 1 на перемычке
    edge.inputs['From Min'].default_value = P['cells'][1] * 0.5
    edge.inputs['From Max'].default_value = P['cells'][1] * 0.2
    ln(vo.outputs['Distance'], edge.inputs['Value'])
    mk = nt.nodes.new('ShaderNodeMath')
    mk.operation = 'MULTIPLY'
    ln(edge.outputs['Result'], mk.inputs[0])
    ln(at.outputs['Alpha'], mk.inputs[1])
    dk = nt.nodes.new('ShaderNodeMix')
    dk.data_type = 'RGBA'
    dk.blend_type = 'MULTIPLY'
    ln(mk.outputs[0], dk.inputs['Factor'])
    ln(at.outputs['Color'], dk.inputs[6])
    dk.inputs[7].default_value = (0.45, 0.32, 0.2, 1)
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = P['strokes'][0]
    nz.inputs['Detail'].default_value = 2.0
    ln(geo.outputs['Position'], nz.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = 1 - P['strokes'][1]
    mr.inputs['To Max'].default_value = 1 + P['strokes'][1]
    ln(nz.outputs['Fac'], mr.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMix')
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    ln(dk.outputs[2], mul.inputs[6])
    ln(mr.outputs['Result'], mul.inputs[7])
    ln(mul.outputs[2], bs.inputs['Base Color'])
    return m


def obj(col, name, bm, fn, smooth=True):
    """bmesh → объект с росписью fn(p, n, fi) → (rgb, cells)."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    ob = L.new_object(col, name, bm, [paint_material()])
    for p in ob.data.polygons:
        p.use_smooth = smooth
    L.box_uv(ob, grain=2, scale=4.0)
    R.paint_corners(ob, lambda p, n, fi, vi: fn(p, n, fi))
    return ob


def grad(lo, hi, z0, z1, jit=0.06, light=0.12, seed=0):
    """Роспись «снизу темнее, сверху светлее» + свет слева-сверху + мазок на грань."""
    def fn(p, n, fi):
        t = R.smooth(z0, z1, p.z)
        c = R.mix(lo, hi, t)
        k = (1 + light * max(-1.0, min(1.0, -n.x * 0.6 + n.z * 0.8 - 0.3))) * R.face_jitter(fi, jit, seed)
        return R.scale(c, k), 0.0
    return fn


def flat(c, jit=0.05, seed=0):
    return lambda p, n, fi: (R.scale(c, R.face_jitter(fi, jit, seed) * (1 + 0.1 * n.z)), 0.0)


def leaf(bm, at, d, length, width, droop=0.3, thick=0.22):
    """Лист — плоский эллипсоид от точки at в направлении d (горизонтальная проекция + подъём)."""
    d = Vector(d).normalized()
    yaw = math.atan2(d.y, d.x)
    tilt = -math.asin(max(-1.0, min(1.0, d.z)))
    c = Vector(at) + d * (length * 0.5)
    T.ellipsoid(bm, c, length * 0.5, width * 0.5, width * thick, yaw=yaw, tilt=tilt, droop=length * droop * 0.3,
                flat=1.0, nu=8, nv=4, taper=0.5)


def stalk(bm, base, h, lean, r=0.008, seg=5, bend=0.25):
    """Стебель: от base вверх на h, наклон lean (вектор XY, доля h), к макушке гнётся сильнее."""
    lx, ly = lean
    pts = [Vector(base) + Vector((lx * h * (t ** (1 + bend)), ly * h * (t ** (1 + bend)), h * t)) for t in (0, 0.35, 0.7, 1.0)]
    T.rtube(bm, pts, [r, r * 0.9, r * 0.75, r * 0.5], seg=seg, cap1=True)
    return pts


def ground_scrap(bm, rnd, n, R0, size=(0.03, 0.05)):
    """Крошки на земле (воск, кора, глина) — низкие камешки."""
    for i in range(n):
        a = rnd.uniform(0, 6.28)
        r = rnd.uniform(0.3, 1.0) * R0
        s = rnd.uniform(*size)
        A.add_rock(bm, (s, s * 0.8, s * 0.45), (math.cos(a) * r, math.sin(a) * r, s * 0.15), seed=rnd.randint(0, 99),
                   subdiv=1, amp=0.25)


# --------------------------------------------------------------------------------------------------------------- виды
def nettle(sc, full):
    """Куст крапивы: высокие прямые стебли, листва ярусами — узкие тёмные сине-зелёные облака вдоль стебля,
    макушки никнут (силуэт «свечками», не круглый куст). Острые листья не геометрией: под контуром они
    становятся чёрными шипами (07 §5). Собранная: срезанные косо пеньки и низкая листва у земли."""
    q, col, rnd = P['nettle'], sc.collection, random.Random(P['nettle']['seed'])
    bs, bl = bmesh.new(), bmesh.new()
    C.shade_layer(bl)
    for i in range(q['stalks']):
        a = i * 2.4 + rnd.uniform(-0.3, 0.3)
        rr = q['spread'] * math.sqrt((i + 0.5) / q['stalks'])
        base = (math.cos(a) * rr, math.sin(a) * rr, -0.01)
        lean = (math.cos(a) * 0.16, math.sin(a) * 0.16)
        h = rnd.uniform(*q['h']) if full else rnd.uniform(*q['stub'])
        pts = stalk(bs, base, h, lean, r=0.01)
        if full:
            tiers = 4
            for k in range(tiers):
                t = 0.3 + 0.7 * k / (tiers - 1)
                p = pts[0].lerp(pts[-1], t)
                w = q['leaf'][0] * (1.5 - 0.8 * t)
                if k == tiers - 1:     # никнущая макушка
                    p = p + Vector((lean[0], lean[1], 0)) * 0.35 + Vector((0, 0, -0.02))
                C.cloud(bl, p, (w * 1.6, w * 1.6, w * 1.5), seed=i * 7 + k, lumps=6, lump_r=(0.32, 0.45), res=3,
                        amp=0.12, freq=6.0, flat=0.6, squash=0.6)
    if not full:
        C.cloud(bl, (0, 0, 0.08), (0.42, 0.38, 0.2), seed=4, lumps=8, lump_r=(0.3, 0.42), res=5, amp=0.12, freq=6.0)
    H = max(q['h']) if full else 0.15
    obj(col, "Stalks", bs, grad(R.scale(COL['stem'], 0.7), COL['stem'], 0, H) if full else
        (lambda p, n, fi: ((COL['cut'] if n.z > 0.6 and p.z > 0.04 else COL['stem']), 0.0)))
    obj(col, "Leaves", bl, grad(COL['leaf_dk'], COL['nettle'], 0, H, light=0.25, jit=0.1))


def wax(sc, full):
    """Обломок старого дуплистого ствола: тёмная кора, рваный верх, дупло к зрителю. Полная — в дупле золотые
    соты, чуть наружу; собранная — дупло пустое, на земле восковые крошки."""
    q, col, rnd = P['wax'], sc.collection, random.Random(P['wax']['seed'])
    bm = bmesh.new()
    seg, nz = 20, 12
    z0, z1 = q['hole_z']
    hw = q['hole_w'] / q['r']                          # полуугол дупла (рад) ≈ ширина / радиус

    def zf(a, t):
        top = q['h'] - q['top_cut'] * (0.5 + 0.5 * math.sin(a * 3 + 1.0)) * (0.6 + 0.4 * math.sin(a * 7))
        return -0.02 + t * (top + 0.02)

    def rf(a, z):
        r = q['r'] * (1.0 + 0.28 * max(0.0, 0.25 - z) / 0.25)          # комель шире
        r *= 1 + 0.05 * math.sin(a * 5 + z * 3)
        da = math.atan2(math.sin(a + math.pi / 2), math.cos(a + math.pi / 2))   # 0 — к зрителю (−Y)
        if abs(da) < hw and z0 < z < z1:               # дупло — вдавлено
            e = (1 - (da / hw) ** 2) * (1 - ((z - (z0 + z1) / 2) / ((z1 - z0) / 2)) ** 2)
            r *= 1 - 0.55 * max(0.0, e) ** 0.5
        return r
    W = importlib.import_module("nat_parts_wood")
    rows, _ = W.column(bm, seg * 2, nz * 2, zf, rf)
    W.fan(bm, rows[-1], Vector((0, 0, q['h'] - q['top_cut'] * 0.6)))
    hole_c = Vector((0, -q['r'] * 0.45, (z0 + z1) / 2))

    def bark(p, n, fi):
        d = Vector((p.x, p.y + 0.0, 0))
        da = math.atan2(p.x, -p.y)
        inside = abs(da) < hw * 0.95 and z0 + 0.02 < p.z < z1 - 0.02 and d.length < q['r'] * 0.93
        if inside:
            return COL['hollow'], 0.0
        if p.z > q['h'] - q['top_cut'] * 1.2 and n.z > 0.5:
            return R.scale(COL['wood_in'], 0.8 * R.face_jitter(fi, 0.08)), 0.0
        streak = 0.85 + 0.15 * R.n3((p.x * 3, p.y * 3, p.z * 0.6), 4.0)
        return R.scale(R.mix(COL['bark_dk'], COL['bark'], R.smooth(0, 0.6, p.z)), streak * R.face_jitter(fi, 0.06)), 0.0
    obj(col, "Trunk", bm, bark)
    if full:    # соты — три вертикальные пластины-капли в дупле, нижняя свисает наружу; ячейки в материале
        bc = bmesh.new()
        hz = (z1 - z0)
        for k, (dx, dz, w, hh) in enumerate(((-0.1, 0.06, 0.62, 0.8), (0.1, 0.02, 0.55, 0.72), (0.0, -0.1, 0.5, 0.75))):
            A.add_rock(bc, (q['hole_w'] * w, 0.11, hz * hh), hole_c + Vector((dx, -q['comb_out'] - 0.03 * k, dz)),
                       seed=2 + k, subdiv=2, amp=0.12, flat_bottom=False)
        obj(col, "Comb", bc, lambda p, n, fi: (R.scale(R.mix(COL['comb_dk'], COL['comb'], min(1.0, 0.6 + 0.4 * n.z - 0.3 * n.y)),
                                                        R.face_jitter(fi, 0.05)), 1.0))
    else:
        bg = bmesh.new()
        ground_scrap(bg, rnd, 5, 0.55, (0.025, 0.04))
        for v in bg.verts:
            v.co.y -= 0.3
        obj(col, "Crumbs", bg, flat(COL['crumb']))


def wood(sc, full):
    """Сухие ветки: куча сучьев крест-накрест (светло-серо-бурые, обломанные концы). Собранная — пара
    тонких прутиков и труха."""
    q, col, rnd = P['wood'], sc.collection, random.Random(P['wood']['seed'])
    bm = bmesh.new()
    n = q['sticks'] if full else q['stray']
    for i in range(n):
        ang = rnd.uniform(-0.9, 0.9) + (0 if i % 2 else math.pi / 2) * (1 if full else 0.3)
        ln = rnd.uniform(*q['len']) * (1 if full else 0.6)
        r = rnd.uniform(*q['r']) * (1 if full else 0.6)
        c = Vector((rnd.uniform(-1, 1) * q['pile'][0] * 0.4, rnd.uniform(-1, 1) * q['pile'][1] * 0.4, 0))
        if not full:
            c *= 2.0
        z = r + (i // 3) * 0.045 * (1 if full else 0)
        d = Vector((math.cos(ang), math.sin(ang), 0))
        side = Vector((-d.y, d.x, 0))
        pts = [c - d * ln / 2 + Vector((0, 0, z + 0.02 * (i % 2))), c + side * 0.03 * rnd.uniform(-1, 1) + Vector((0, 0, z + 0.04)),
               c + d * ln / 2 + side * 0.05 * rnd.uniform(-1, 1) + Vector((0, 0, z + 0.01))]
        T.rtube(bm, pts, [r, r * 0.95, r * 0.7], seg=6)
        if full and rnd.random() < 0.6:   # сучок-отросток
            b = pts[1] + d * ln * 0.12
            T.rtube(bm, [b, b + (d + side * rnd.choice((-1, 1))) * 0.14 + Vector((0, 0, 0.04))], [r * 0.6, r * 0.3], seg=5)
    obj(col, "Sticks", bm, lambda p, n, fi: (R.scale(R.mix(COL['twig_dk'], COL['twig'], 0.5 + 0.5 * n.z),
                                                     R.face_jitter(fi, 0.1, 3)), 0.0))
    if not full:
        bg = bmesh.new()
        ground_scrap(bg, rnd, 6, 0.35, (0.02, 0.035))
        obj(col, "Crumbs", bg, flat(COL['twig_dk']))


def herb(sc, full):
    """Травы: пучок светлой травы с цветками (зверобой — жёлтый, ромашка — белый, душица — лиловый).
    Собранная — низкий пучок и срезанные стебли без цветов."""
    q, col, rnd = P['herb'], sc.collection, random.Random(P['herb']['seed'])
    bt = bmesh.new()
    C.shade_layer(bt)
    s = q['tuft']
    C.cloud(bt, (0, 0, s[2] * 0.35), (s[0], s[1], s[2] * (1 if full else 0.85)), seed=3, lumps=9, lump_r=(0.3, 0.45),
            res=5, amp=0.12, freq=5.0)
    obj(col, "Tuft", bt, grad(COL['leaf'], COL['leaf_lt'], 0, s[2]))
    bs, bf = bmesh.new(), bmesh.new()
    flowers = []
    for i in range(q['stems']):
        a = i * 2.4 + rnd.uniform(-0.3, 0.3)
        rr = s[0] * 0.3 * math.sqrt((i + 0.5) / q['stems'])
        base = (math.cos(a) * rr, math.sin(a) * rr, s[2] * 0.3)
        h = rnd.uniform(*q['h']) - s[2] * 0.3 if full else q['stub']
        pts = stalk(bs, base, h, (math.cos(a) * 0.2, math.sin(a) * 0.2), r=0.006, seg=5)
        if full:
            kind = i % 3
            top = pts[-1]
            f = q['flower'] * rnd.uniform(0.85, 1.15)
            if kind == 1:   # ромашка: белый диск + жёлтая серединка
                A.add_rock(bf, (f * 2.2, f * 2.2, f * 0.5), top, seed=i, subdiv=1, amp=0.1, flat_bottom=False)
                flowers.append((top, f * 1.1, 'flower2'))
                A.add_rock(bf, (f * 0.9, f * 0.9, f * 0.6), top + Vector((0, 0, f * 0.3)), seed=i + 50, subdiv=1, amp=0.05,
                           flat_bottom=False)
                flowers.append((top + Vector((0, 0, f * 0.3)), f * 0.5, 'flower'))
            else:          # зонтик зверобоя / метёлка душицы — комок
                A.add_rock(bf, (f * 1.8, f * 1.8, f * 1.3), top, seed=i, subdiv=1, amp=0.25, flat_bottom=False)
                flowers.append((top, f * 0.95, 'flower' if kind == 0 else 'flower3'))
    obj(col, "Stems", bs, lambda p, n, fi: ((COL['cut'] if (not full and n.z > 0.6) else COL['stem']), 0.0))
    if full:
        def fl(p, n, fi):
            best = min(flowers, key=lambda f: (p - f[0]).length - f[1])
            return R.scale(COL[best[2]], R.face_jitter(fi, 0.06) * (0.9 + 0.15 * n.z)), 0.0
        obj(col, "Flowers", bf, fl)


def mushroom(sc, full):
    """Грибы: три-четыре боровика (бурая шляпка, толстая белая ножка) на подушке мха — отличаются от
    декоративной грозди (рыжие и красные). Собранная — мох и срезанные пеньки ножек."""
    q, col = P['mushroom'], sc.collection
    bm = bmesh.new()
    mx, my, mh = q['moss']
    T.mound(bm, mx, my, mh, na=24, nr=5, amp=0.15, seed=2)
    obj(col, "Moss", bm, grad(R.scale(COL['moss'], 0.75), COL['moss'], 0, mh, jit=0.08))
    bc, bs = bmesh.new(), bmesh.new()
    for i, (x, y, h, rc) in enumerate(q['caps']):
        rs = rc * 0.55
        z0 = T.mound_height(x, y, mx, my, mh) - 0.01
        if full:
            sp = [(0, z0 - 0.01), (rs * 1.15, z0 - 0.01), (rs * 1.25, z0 + h * 0.3), (rs * 1.0, z0 + h * 0.75),
                  (rs * 0.85, z0 + h * 0.9), (0, z0 + h * 0.9)]
            A.add_lathe(bs, sp, seg=12, center=(x, y, 0))
            cz = z0 + h * 0.78
            cp = [(0, cz + rc * 0.75), (rc * 0.55, cz + rc * 0.68), (rc * 0.92, cz + rc * 0.38), (rc * 1.05, cz + rc * 0.08),
                  (rc * 0.9, cz - rc * 0.05), (rs * 0.9, cz + rc * 0.02), (0, cz + rc * 0.04)]
            A.add_lathe(bc, cp, seg=14, center=(x, y, 0))
        else:
            hs = 0.035
            sp = [(0, z0 - 0.01), (rs * 1.15, z0 - 0.01), (rs * 1.2, z0 + hs), (0, z0 + hs)]
            A.add_lathe(bs, sp, seg=12, center=(x, y, 0))
    obj(col, "Stipes", bs, lambda p, n, fi: (COL['cut'] if (not full and n.z > 0.7) else R.scale(COL['stipe'], 0.88 + 0.12 * n.z), 0.0))
    if full:
        obj(col, "Caps", bc, lambda p, n, fi: ((R.scale(COL['stipe'], 0.9) if n.z < -0.3 else
                                                R.mix(COL['cap'], COL['cap_lt'], max(0.0, -n.x * 0.5 + n.z * 0.5))), 0.0))


def resin(sc, full):
    """Смола: еловый пень с обломанным верхом; по коре стекают янтарные натёки. Собранная — те же места
    соскоблены до светлой древесины."""
    q, col, rnd = P['resin'], sc.collection, random.Random(P['resin']['seed'])
    W = importlib.import_module("nat_parts_wood")
    bm = bmesh.new()

    def zf(a, t):
        top = q['h'] * (0.82 + 0.18 * (0.5 + 0.5 * math.sin(a * 2 + 0.7)) + 0.06 * math.sin(a * 9))
        return -0.02 + t * (top + 0.02)

    def rf(a, z):
        return q['r'] * (1 + 0.35 * max(0.0, 0.2 - z) / 0.2 + 0.08 * math.sin(a * 7 + z * 5))
    rows, _ = W.column(bm, 28, 14, zf, rf)
    W.fan(bm, rows[-1], Vector((0, 0, q['h'] * 0.85)))
    drips = []
    for i in range(q['drips']):
        a = -math.pi / 2 + rnd.uniform(-1.3, 1.3)
        z = rnd.uniform(0.3, q['h'] * 0.75)
        ln = rnd.uniform(0.07, 0.16)
        drips.append((a, z, ln))

    def bark(p, n, fi):
        a = math.atan2(p.y, p.x)
        for da, dz, dl in drips:
            if not full and abs(math.atan2(math.sin(a - da), math.cos(a - da))) < 0.22 and dz - dl - 0.04 < p.z < dz + 0.05:
                return R.scale(COL['scrape'], R.face_jitter(fi, 0.06)), 0.0
        if n.z > 0.5 and p.z > q['h'] * 0.6:
            return R.scale(COL['wood_in'], 0.85 * R.face_jitter(fi, 0.08)), 0.0
        streak = 0.85 + 0.15 * R.n3((p.x * 3, p.y * 3, p.z * 0.6), 4.0)
        return R.scale(R.mix(COL['bark_dk'], COL['spruce'], R.smooth(0, 0.5, p.z)), streak * R.face_jitter(fi, 0.06)), 0.0
    obj(col, "Trunk", bm, bark)
    if full:
        br = bmesh.new()
        for a, z, ln in drips:
            r0 = rf(a, z) + 0.004
            top = Vector((math.cos(a) * r0, math.sin(a) * r0, z))
            pts = [top + Vector((math.cos(a), math.sin(a), 0)) * 0.012 * k + Vector((0, 0, -ln * k / 3)) for k in range(4)]
            T.rtube(br, pts, [0.04, 0.034, 0.03, 0.036], seg=8)        # капля внизу толще
            A.add_rock(br, (0.075, 0.06, 0.08), pts[-1] + Vector((math.cos(a), math.sin(a), 0)) * 0.006,
                       seed=int(z * 100), subdiv=1, amp=0.1, flat_bottom=False)
        obj(col, "Resin", br, lambda p, n, fi: (R.mix(COL['resin_dk'], COL['resin'], 0.5 + 0.5 * n.z), 0.0))


def berry(sc, full):
    """Ягодный кустик ниже декоративного (≈0,55 м), густо усыпан крупными алыми гроздьями. Собранная — тот же
    куст без ягод, пара зелёных недозрелых."""
    q, col, rnd = P['berry'], sc.collection, random.Random(P['berry']['seed'])
    bm = bmesh.new()
    C.shade_layer(bm)
    sx, sy, sz = q['size']
    C.cloud(bm, (0, 0, sz * 0.45), (sx, sy, sz * 0.95), seed=5, lumps=10, lump_r=(0.32, 0.45), res=5, amp=0.08,
            freq=4.0, flat=0.5, squash=0.45)
    leaves = obj(col, "Leaves", bm, grad(COL['leaf_dk'], COL['leaf_lt'], 0, sz, light=0.18))
    from mathutils.bvhtree import BVHTree
    bl = bmesh.new()
    bl.from_mesh(leaves.data)
    bvh = BVHTree.FromBMesh(bl)
    bb = bmesh.new()
    n = q['clusters'] if full else 2
    ga = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        z = 0.85 - (i + 0.5) / n * 1.2
        a = i * ga + 0.4
        rr = math.sqrt(max(0.0, 1 - z * z))
        org = Vector((math.cos(a) * rr * 2, math.sin(a) * rr * 2, sz * 0.45 + z * 2))
        hit, nrm, _, _ = bvh.ray_cast(org, (Vector((0, 0, sz * 0.4)) - org).normalized())
        if hit is None:
            continue
        side = nrm.cross(Vector((0, 0, 1))).normalized()
        up = side.cross(nrm).normalized()
        cnt = 4 if full else 1
        for j in range(cnt):
            r = q['berry_r'] * rnd.uniform(0.9, 1.1) * (1 if full else 0.7)
            ang = 2 * math.pi * j / cnt + rnd.uniform(-0.3, 0.3)
            off = (side * math.cos(ang) + up * math.sin(ang)) * (r * 1.1 if cnt > 1 else 0)
            res = bmesh.ops.create_uvsphere(bb, u_segments=6, v_segments=4, radius=r)
            for v in res['verts']:
                v.co += hit + off + nrm * (r * 0.2)
    bl.free()
    obj(col, "Berries", bb, (lambda p, n, fi: (R.mix(COL['berry_dk'], COL['berry'], 0.5 + 0.5 * max(0.0, n.z - n.x * 0.3)), 0.0))
        if full else flat(COL['berry_green']))


def birchbark(sc, full):
    """Упавшая берёза: бревно с белой берестой и чёрными чёрточками, сверху отстают завитки бересты.
    Собранная — середина ободрана до рыжего луба."""
    q, col, rnd = P['birchbark'], sc.collection, random.Random(P['birchbark']['seed'])
    bm = bmesh.new()
    Lg, r = q['len'], q['r']
    pts = [Vector((-Lg / 2 + Lg * t, 0.02 * math.sin(t * 5), r * 0.92 + 0.02 * math.sin(t * 3))) for t in (0, 0.25, 0.5, 0.75, 1)]
    T.rtube(bm, pts, [r * 1.08, r, r * 0.97, r * 0.93, r * 0.88], seg=16)
    s0, s1 = q['strip']

    def bark(p, n, fi):
        t = (p.x + Lg / 2) / Lg
        if abs(n.x) > 0.8:
            return R.scale(COL['wood_in'], R.face_jitter(fi, 0.08)), 0.0
        if not full and s0 < t < s1 and n.z > -0.35:
            return R.scale(COL['birch_in'], R.face_jitter(fi, 0.07)), 0.0
        dash = R.n3((p.x * 0.5, p.y * 5.0, p.z * 5.0), 4.0)
        c = COL['birch_dk'] if dash > 0.22 else (R.scale(COL['birch'], 0.82) if dash > 0.05 else COL['birch'])
        return R.scale(c, R.face_jitter(fi, 0.04) * (0.85 + 0.15 * n.z)), 0.0
    obj(col, "Log", bm, bark)
    if full:     # завитки — свёрнутые трубкой полоски бересты, лежат на бревне
        bc = bmesh.new()
        for i in range(q['curls']):
            x = -Lg * 0.25 + i * Lg * 0.25 + rnd.uniform(-0.05, 0.05)
            cc = Vector((x, -r * 0.35, r * 1.84 + 0.045))   # лежат на бревне сверху, чуть к зрителю
            A.add_lathe(bc, [(0, -0.1), (0.045, -0.1), (0.05, 0.0), (0.045, 0.1), (0, 0.1)], seg=10)
            for v in bc.verts[-(10 * 3 + 2):]:
                v.co = Matrix.Rotation(math.pi / 2, 3, 'Y') @ v.co
                v.co = Matrix.Rotation(rnd.uniform(-0.4, 0.4), 3, 'Z') @ v.co + cc
        obj(col, "Curls", bc, lambda p, n, fi: (R.scale(COL['birch'] if n.z > -0.2 else COL['birch_in'],
                                                        R.face_jitter(fi, 0.05)), 0.0))
    else:
        bg = bmesh.new()
        ground_scrap(bg, rnd, 4, 0.4, (0.02, 0.035))
        for v in bg.verts:
            v.co.y -= r * 1.4
        obj(col, "Crumbs", bg, flat(COL['birch_in']))


def clay(sc, full):
    """Глинистый берег: плоский холмик серо-охристой глины, влажные тёмные края, рядом комья. Собранная — в
    холмике выбрана яма, края влажные."""
    q, col, rnd = P['clay'], sc.collection, random.Random(P['clay']['seed'])
    sx, sy, sz = q['size']
    px, py, pd = q['pit']

    bm = bmesh.new()
    T.mound(bm, sx / 2, sy / 2, sz, na=30, nr=8, amp=0.08, seed=4)
    if not full:     # яма: опустить верх внутри эллипса
        for v in bm.verts:
            e = 1 - (v.co.x / px) ** 2 - ((v.co.y + 0.05) / py) ** 2
            if e > 0 and v.co.z > 0.01:
                v.co.z = max(0.012, v.co.z - pd * e ** 0.6)

    def paint(p, n, fi):
        rr = math.hypot(p.x / (sx / 2), p.y / (sy / 2))
        c = R.mix(COL['clay_lt'], COL['clay'], R.smooth(0.2, 0.8, rr))
        c = R.mix(c, COL['clay_wet'], R.smooth(0.75, 1.0, rr))
        if not full and (p.x / px) ** 2 + ((p.y + 0.05) / py) ** 2 < 1.0:
            c = R.mix(COL['clay_wet'], COL['clay'], 0.35)
        return R.scale(c, R.face_jitter(fi, 0.05)), 0.0
    obj(col, "Bank", bm, paint)
    bl = bmesh.new()
    n = q['lumps'] if full else 1
    for i in range(n):
        a = -1.2 + i * 0.9
        A.add_rock(bl, (0.16, 0.13, 0.1), (math.cos(a) * sx * 0.32, math.sin(a) * sy * 0.3 - 0.05,
                                            sz * 0.7 if full else sz * 0.3), seed=i + 1, subdiv=2, amp=0.2)
    obj(col, "Lumps", bl, grad(COL['clay'], COL['clay_lt'], 0, sz))


BUILD = dict(Nettle=nettle, Wax=wax, Wood=wood, Herb=herb, Mushroom=mushroom, Resin=resin, Berry=berry,
             Birchbark=birchbark, Clay=clay)
FRAME = dict(Wax=("Trunk",), Resin=("Trunk",), Birchbark=("Log",), Clay=("Bank",))   # толстый контур — крупные массы


def run(kind, full, export):
    name = f"Res{kind}" + ("" if full else "_Empty")
    sc = L.work_scene(name)
    BUILD[kind](sc, full)
    objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
    lo, hi = C.bbox(objs)
    tris = sum(len(o.data.polygons) for o in objs)
    print("ITEM", name, "TRIS", tris, "DIMS", tuple(round(x, 2) for x in (hi - lo)))
    A.preview_ao(sc, 0.15)
    H = max(0.35, hi.z)
    D = max(hi.x - lo.x, hi.y - lo.y, H)
    return L.finish(sc, name, P, FRAME.get(kind, ()), OUT_DIR, target=(0, 0, H * 0.35), dist=D * 2.1, views=(0,),
                    height=0.8, version=name, res=(600, 600), export=export,
                    meta={"collider": "none", "ink": "nature"})


args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
pos = [a for a in args if not a.startswith("--")]
kinds = KINDS if not pos or pos[0] == "all" else (pos[0],)
states = (True, False) if len(pos) < 2 else (pos[1] == "full",)
EXPORT = globals().get("EXPORT") or L.want_export()
for k in kinds:
    for st in states:
        print("RESULT", run(k, st, EXPORT))
