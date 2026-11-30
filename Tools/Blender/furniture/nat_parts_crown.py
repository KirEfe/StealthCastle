"""Общие части деревьев и кустов (nat_*): облака кроны, раскраска листвы, ствол с жилами коры, береста, подгон габарита.

furn_lib / furn_shapes не меняет — пользуется ими. Все функции пишут в общий bmesh (как L.add_cube) или создают материал.
Облако кроны — «кубосфера» (равномерная сетка без полюсов), радиус по каждому направлению = сглаженный максимум
нескольких шаров-комков: так выходит «цветная капуста» с впадинами между комками, как на концептах.
Цвет листвы — процедурные узлы (нормаль вверх → светлее, шум и пятна Вороного → мазки); bake_to_atlas запекает
их в атлас, поэтому в Unity приходит готовая текстура.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import furn_lib as L
import furn_shapes as FS


# ---------------------------------------------------------------------------------------------------------- крона
def _smax(vals, k):
    """Сглаженный максимум: k больше — мягче складки между комками."""
    m = max(vals)
    if k <= 0 or len(vals) == 1:
        return m
    return m + k * math.log(sum(math.exp((v - m) / k) for v in vals))


def cloud(bm, center, size, seed=0, lumps=8, lump_r=(0.36, 0.52), core=0.62, z_lo=-0.25, k=0.04, res=7,
          amp=0.05, freq=2.6, flat=0.45, squash=0.35, droop=0.0, mi=0, matrix=None):
    """Облако листвы. size — полный габарит (x, y, z) в метрах; комки (lumps) — шары радиусом lump_r (доля радиуса),
    касаются единичной сферы изнутри, направления — от z_lo (низ) до верха. core — центральный шар.
    flat/squash — низ приплюснут: ниже −flat сжат в squash раз. droop — кромка низа свисает (берёзовые «шапки»).
    res — частота кубосферы: треугольников 12·res²."""
    rnd = random.Random(seed)
    spheres = [(Vector((0, 0, 0)), core)]
    ga = math.pi * (3 - math.sqrt(5))
    for i in range(lumps):
        t = (i + 0.5) / lumps
        z = 1.0 - t * (1.0 - z_lo)
        z = max(-1.0, min(1.0, z + rnd.uniform(-0.08, 0.08)))
        a = i * ga + rnd.uniform(-0.4, 0.4) + seed
        rr = math.sqrt(max(0.0, 1 - z * z))
        d = Vector((math.cos(a) * rr, math.sin(a) * rr, z)).normalized()
        r = rnd.uniform(*lump_r)
        spheres.append((d * (1.0 - r), r))
    tmp = bmesh.new()                       # кубосфера отдельно, потом копия в общий bmesh
    bmesh.ops.create_cube(tmp, size=2.0)
    bmesh.ops.subdivide_edges(tmp, edges=tmp.edges[:], cuts=res - 1, use_grid_fill=True)
    tmp.verts.index_update()
    vs = [bm.verts.new(v.co) for v in tmp.verts]
    for f in tmp.faces:
        bm.faces.new([vs[v.index] for v in f.verts])
    tmp.free()
    off = Vector((seed * 3.1, seed * 1.7, seed * 2.3))
    half = Vector(size) * 0.5
    for v in vs:
        d = v.co.normalized()
        hits = []
        for c, r in spheres:
            b = d.dot(c)
            disc = b * b - (c.length_squared - r * r)
            if disc >= 0:
                t = b + math.sqrt(disc)
                if t > 0:
                    hits.append(t)
        t = _smax(hits, k) * (1.0 + amp * noise.noise(d * freq + off))
        p = d * t
        if p.z < -flat:
            p.z = -flat + (p.z + flat) * squash
        if droop:
            rxy = math.hypot(p.x, p.y)
            p.z -= droop * max(0.0, rxy - 0.6) / 0.4 * max(0.0, 0.3 - p.z)
        p = Vector((p.x * half.x, p.y * half.y, p.z * half.z))
        if matrix is not None:
            p = matrix @ p
        v.co = p + Vector(center)
    faces = list({f for v in vs for f in v.link_faces})
    for f in faces:
        f.material_index = mi
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return vs


def crown(col, name, clouds, mat, defaults=None, extra_mats=()):
    """Все облака одной сеткой. clouds — список dict(center=, size=, seed=, ...) (ключи — параметры cloud)."""
    bm = bmesh.new()
    for i, c in enumerate(clouds):
        kw = dict(defaults or {})
        kw.update(c)
        kw.setdefault('seed', i + 1)
        cloud(bm, **kw)
    ob = L.new_object(col, name, bm, [mat, *extra_mats])
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def shade_layer(bm, layer="shade"):
    """Создать слой атрибута ДО создания вершин: новый слой bmesh делает недействительными ссылки на вершины."""
    return bm.verts.layers.float.get(layer) or bm.verts.layers.float.new(layer)


def _shade(bm, verts, value, layer="shade"):
    lay = bm.verts.layers.float[layer]
    for v in verts:
        v[lay] = value(v) if callable(value) else value


# ---------------------------------------------------------------------------------------------------------- ствол
def bark_tube(bm, ctrl, radius, seg=12, step=0.15, ridges=0, ridge_amp=0.0, ridge_fn=None, twist=0.0, mi=0,
              cap0=True, cap1=True, jitter=0.0, seed=0):
    """Ствол / ветка по гладкой кривой через ctrl. radius — число, (r0, r1) или функция r(u), u = 0..1 по длине.
    ridges — число жил коры, ridge_amp — их высота (доля радиуса), ridge_fn(u) — множитель высоты по длине
    (у земли больше — корневые наплывы), twist — закрутка жил (рад/м). Развёртка UVMap: u — по окружности (м), v — по длине (м)."""
    rnd = random.Random(seed)
    pts = FS.spline(ctrl, step)
    n = len(pts)
    if callable(radius):
        rf = radius
    elif isinstance(radius, (tuple, list)):
        rf = lambda u: radius[0] + (radius[1] - radius[0]) * u  # noqa: E731
    else:
        rf = lambda u: radius  # noqa: E731
    uvl = FS.uv_layer(bm)
    tans = []
    for i in range(n):
        t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        tans.append(t.normalized() if t.length > 1e-9 else Vector((0, 0, 1)))
    ref = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = tans[0].cross(ref).normalized()
    s, svals, rows, rads = 0.0, [], [], []
    total = sum((pts[i] - pts[i - 1]).length for i in range(1, n)) or 1.0
    for i in range(n):
        if i > 0:
            ax = tans[i - 1].cross(tans[i])
            if ax.length > 1e-6:
                nrm = Matrix.Rotation(tans[i - 1].angle(tans[i]), 3, ax.normalized()) @ nrm
            s += (pts[i] - pts[i - 1]).length
        u = s / total
        bn = tans[i].cross(nrm)
        r0 = rf(u)
        ra = ridge_amp * (ridge_fn(u) if ridge_fn else 1.0)
        fade = min(1.0, i / 2, (n - 1 - i) / 2) if cap1 else min(1.0, i / 2)
        row = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            r = r0 * (1 + fade * ra * math.cos(ridges * a + twist * s)) if ridges else r0
            if jitter and 0 < i < n - 1:
                r *= 1 + rnd.uniform(-jitter, jitter)
            row.append(bm.verts.new(pts[i] + (nrm * math.cos(a) + bn * math.sin(a)) * r))
        rows.append(row)
        svals.append(s)
        rads.append(r0)
    faces = []
    for i in range(n - 1):
        circ = math.pi * (rads[i] + rads[i + 1])
        for j in range(seg):
            j1 = (j + 1) % seg
            f = bm.faces.new((rows[i][j], rows[i][j1], rows[i + 1][j1], rows[i + 1][j]))
            f.material_index = mi
            f.smooth = True
            u0, u1 = circ * j / seg, circ * (j + 1) / seg
            for lp, uv in zip(f.loops, ((u0, svals[i]), (u1, svals[i]), (u1, svals[i + 1]), (u0, svals[i + 1]))):
                lp[uvl].uv = uv
            faces.append(f)
    for flag, row in ((cap0, rows[0]), (cap1, rows[-1])):
        if flag:
            f = bm.faces.new(row)
            f.material_index = mi
            res = bmesh.ops.poke(bm, faces=[f])     # торец веером: плоский n-угольник даёт шипы контура
            faces.extend(res['faces'])
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return pts


# ---------------------------------------------------------------------------------------------------------- материалы
def _node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def _math(nt, op, a, b=None, c=None):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    for i, x in enumerate((a, b, c)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            nt.links.new(x, n.inputs[i])
    return n.outputs[0]


def _ramp(nt, fac, stops, interp='CONSTANT'):
    """stops — [(позиция, цвет sRGB)]; CONSTANT — плоские пятна-мазки гуаши."""
    r = nt.nodes.new('ShaderNodeValToRGB')
    cr = r.color_ramp
    cr.interpolation = interp
    while len(cr.elements) > 1:
        cr.elements.remove(cr.elements[-1])
    cr.elements[0].position = stops[0][0]
    cr.elements[0].color = (*L.srgb(stops[0][1]), 1)
    for pos, c in stops[1:]:
        e = cr.elements.new(pos)
        e.color = (*L.srgb(c), 1)
    nt.links.new(fac, r.inputs['Fac'])
    return r.outputs['Color']


def leaf_material(name, stops, scale=1.2, dab_scale=2.4, w_up=0.55, w_noise=0.30, w_dab=0.25, bias=0.0,
                  distortion=1.6, interp='CONSTANT', berry=None, attr=None, w_attr=0.0, stretch=None):
    """Листва: тон = w_up·(нормаль вверх) + w_noise·шум (мазки) + w_dab·пятна Вороного + bias → ступенчатая палитра stops.
    Координаты — Object (метры), поэтому размер мазков одинаков у всех облаков. berry — (цвет, доля) не используется.
    attr — имя атрибута вершин 0..1 (например «shade»: кончик листа светлый, глубина пучка тёмная), вклад w_attr·(a − 0,5).
    stretch — множители координат мазков (x, y, z); z < 1 — мазки вытянуты вниз, как свисающие листья."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = _node(nt, 'ShaderNodeBsdfPrincipled', Roughness=0.95)
    nt.links.new(bs.outputs[0], out.inputs[0])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    nz = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Normal'], nz.inputs[0])
    up = _math(nt, 'MULTIPLY_ADD', nz.outputs['Z'], 0.5, 0.5)
    co = tc.outputs['Object']
    if stretch:
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = stretch
        nt.links.new(co, mp.inputs['Vector'])
        co = mp.outputs['Vector']
    nos = _node(nt, 'ShaderNodeTexNoise', Scale=scale, Detail=3.0, Roughness=0.55, Distortion=distortion)
    nt.links.new(co, nos.inputs['Vector'])
    vor = _node(nt, 'ShaderNodeTexVoronoi', Scale=dab_scale)
    nt.links.new(co, vor.inputs['Vector'])
    dab = _math(nt, 'SUBTRACT', 1.0, vor.outputs['Distance'])
    f = _math(nt, 'MULTIPLY', up, w_up)
    f = _math(nt, 'MULTIPLY_ADD', nos.outputs['Fac'], w_noise, f)
    f = _math(nt, 'MULTIPLY_ADD', dab, w_dab, f)
    f = _math(nt, 'ADD', f, bias - 0.5 * (w_noise + w_dab) + 0.5 * (1 - w_up))
    if attr:
        an = nt.nodes.new('ShaderNodeAttribute')
        an.attribute_name = attr
        f = _math(nt, 'MULTIPLY_ADD', _math(nt, 'SUBTRACT', an.outputs['Fac'], 0.5), w_attr, f)
    col = _ramp(nt, f, stops, interp)
    nt.links.new(col, bs.inputs['Base Color'])
    m.diffuse_color = (*L.srgb(stops[len(stops) // 2][1]), 1)
    return m


def birch_bark_material(name, white=(0.92, 0.91, 0.87), grey=(0.70, 0.70, 0.68), dark=(0.16, 0.16, 0.17),
                        dash_scale=(1.6, 7.0), dash=0.66, streak=0.58, base_h=0.9, base_noise=0.35):
    """Береста по развёртке ствола (u — по окружности, v — вверх, метры): белая, серые прожилки, чёрные
    поперечные чёрточки (шум, вытянутый по окружности) и тёмный низ у земли (base_h, м)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = _node(nt, 'ShaderNodeBsdfPrincipled', Roughness=0.9)
    nt.links.new(bs.outputs[0], out.inputs[0])
    uv = nt.nodes.new('ShaderNodeUVMap')
    uv.uv_map = "UVMap"
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (dash_scale[0], dash_scale[1], 1.0)
    nt.links.new(uv.outputs['UV'], mp.inputs['Vector'])
    n1 = _node(nt, 'ShaderNodeTexNoise', Scale=1.0, Detail=2.0, Roughness=0.5)
    nt.links.new(mp.outputs['Vector'], n1.inputs['Vector'])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(uv.outputs['UV'], sep.inputs[0])
    n2 = _node(nt, 'ShaderNodeTexNoise', Scale=2.5, Detail=2.0)
    nt.links.new(uv.outputs['UV'], n2.inputs['Vector'])
    # низ: 1 у земли → 0 к base_h, край рваный от шума
    low = _math(nt, 'SUBTRACT', 1.0, _math(nt, 'DIVIDE', sep.outputs['Y'], base_h))
    low = _math(nt, 'ADD', low, _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', n2.outputs['Fac'], 0.5), base_noise * 2))
    low = _math(nt, 'GREATER_THAN', low, 0.35)
    marks = _math(nt, 'GREATER_THAN', n1.outputs['Fac'], dash)
    streak = _math(nt, 'GREATER_THAN', n2.outputs['Fac'], streak)
    c = nt.nodes.new('ShaderNodeMixRGB')
    c.inputs['Color1'].default_value = (*L.srgb(white), 1)
    c.inputs['Color2'].default_value = (*L.srgb(grey), 1)
    nt.links.new(streak, c.inputs['Fac'])
    d = nt.nodes.new('ShaderNodeMixRGB')
    nt.links.new(c.outputs[0], d.inputs['Color1'])
    d.inputs['Color2'].default_value = (*L.srgb(dark), 1)
    nt.links.new(_math(nt, 'MAXIMUM', marks, low), d.inputs['Fac'])
    nt.links.new(d.outputs[0], bs.inputs['Base Color'])
    m.diffuse_color = (*L.srgb(white), 1)
    return m


# ---------------------------------------------------------------------------------------------------------- габарит
def bbox(objs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = -lo
    for ob in objs:
        for v in ob.data.vertices:
            w = ob.matrix_world @ v.co
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def fit_bbox(objs, dims):
    """Подогнать предмет под габарит старой модели (x, y, z): центр X/Y → 0, низ → z 0, масштаб по осям.
    Возвращает множители — если далеко от 1, правь P (иначе ствол разойдётся с капсулой)."""
    lo, hi = bbox(objs)
    size = hi - lo
    s = Vector((dims[0] / size.x, dims[1] / size.y, dims[2] / size.z))
    c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    for ob in objs:
        for v in ob.data.vertices:
            p = v.co - c
            v.co = Vector((p.x * s.x, p.y * s.y, p.z * s.z))
        ob.data.update()
    return tuple(round(x, 3) for x in s), tuple(round(x, 3) for x in size)


def fit_bbox_pivot(objs, dims):
    """Как fit_bbox, но масштаб — вокруг начала координат (X = Y = 0 остаётся у комля ствола), низ → z 0.
    Для асимметричных вариантов (наклон, односторонняя крона): fit_bbox сдвинул бы ствол с оси капсулы."""
    lo, hi = bbox(objs)
    size = hi - lo
    s = Vector((dims[0] / size.x, dims[1] / size.y, dims[2] / size.z))
    for ob in objs:
        for v in ob.data.vertices:
            p = v.co
            v.co = Vector((p.x * s.x, p.y * s.y, (p.z - lo.z) * s.z))
        ob.data.update()
    return tuple(round(x, 3) for x in s), tuple(round(x, 3) for x in size)


def radius_at(objs, z0=0.05, z1=0.4):
    """Полуширина ствола у земли (для сверки с капсулой): макс. расстояние от оси Z у вершин в слое z0..z1."""
    pts = [ob.matrix_world @ v.co for ob in objs for v in ob.data.vertices]
    pts = [p for p in pts if z0 <= p.z <= z1]
    if not pts:
        return 0.0
    cx = sum(p.x for p in pts) / len(pts)
    cy = sum(p.y for p in pts) / len(pts)
    return round(max(math.hypot(p.x - cx, p.y - cy) for p in pts), 3)
