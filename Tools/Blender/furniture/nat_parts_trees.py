"""Общие детали для особых деревьев (ель, старый дуб, сухое дерево): ствол-трубка с жилами, «лапа» хвои,
комок кроны, холм, процедурные материалы листвы/хвои и земли, подсчёт треугольников и габарита.
furn_lib / furn_shapes / altar_parts не меняет — только дополняет. Лиственные кроны — в nat_parts_crown.py (чужой).
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import furn_lib as L


# ---------------------------------------------------------------- кривые и трубки
def catmull(ctrl, n):
    """n точек по кривой Catmull-Rom через ctrl (равномерно по сегментам)."""
    ctrl = [Vector(p) for p in ctrl]
    c = [ctrl[0]] + ctrl + [ctrl[-1]]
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


def rtube(bm, pts, radii, seg=10, mi=0, ridges=0, ridge_amp=0.0, twist=0.0, cap0=True, cap1=True, uv_scale=1.0,
          jitter=0.0, seed=0, smooth=True):
    """Трубка вдоль pts с радиусами по точкам (ствол, ветка, корень, прут). ridges — жилы коры, закрученные на
    twist рад/м; к концам жилы гаснут. Развёртка в метрах (U — по окружности, V — вдоль), для текстуры коры."""
    rnd = random.Random(seed)
    uvl = uv_layer(bm)
    pts = [Vector(p) for p in pts]
    n = len(pts)
    if not isinstance(radii, (list, tuple)):
        radii = [radii] * n
    tans = []
    for i in range(n):
        t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        tans.append(t.normalized() if t.length > 1e-9 else Vector((0, 0, 1)))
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
        fade = min(1.0, i / 2, (n - 1 - i) / 2)
        for j in range(seg):
            a = 2 * math.pi * j / seg
            r = radii[i] * (1 + fade * ridge_amp * math.cos(ridges * a + twist * s))
            if jitter and 0 < i < n - 1:
                r *= 1 + rnd.uniform(-jitter, jitter)
            row.append(bm.verts.new(pts[i] + (nrm * math.cos(a) + bn * math.sin(a)) * r))
        rows.append(row)
        svals.append(s)
    faces = []
    for i in range(n - 1):
        circ = 2 * math.pi * (radii[i] + radii[i + 1]) / 2 * uv_scale
        for j in range(seg):
            j1 = (j + 1) % seg
            f = bm.faces.new((rows[i][j], rows[i][j1], rows[i + 1][j1], rows[i + 1][j]))
            f.material_index = mi
            f.smooth = smooth
            s0, s1 = svals[i] * uv_scale, svals[i + 1] * uv_scale
            for lp, uv in zip(f.loops, ((circ * j / seg, s0), (circ * (j + 1) / seg, s0), (circ * (j + 1) / seg, s1), (circ * j / seg, s1))):
                lp[uvl].uv = uv
            faces.append(f)
    for flag, row in ((cap0, rows[0]), (cap1, rows[-1])):
        if flag:
            f = bm.faces.new(row)
            f.material_index = mi
            f.smooth = smooth
            res = bmesh.ops.poke(bm, faces=[f])       # торец веером: плоский n-угольник даёт шипы контура
            faces.extend(res['faces'])
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return [v for row in rows for v in row]


def limb(bm, ctrl, r0, r1, n=None, step=0.25, **kw):
    """Ветка/корень: гладкая кривая через ctrl, толщина r0 → r1 (кончик острее: радиус по u^0.8)."""
    ctrl = [Vector(p) for p in ctrl]
    length = sum((ctrl[i + 1] - ctrl[i]).length for i in range(len(ctrl) - 1))
    n = n or max(4, int(length / step) + 1)
    pts = catmull(ctrl, n)
    radii = [r0 + (r1 - r0) * (i / (n - 1)) ** 0.8 for i in range(n)]
    return rtube(bm, pts, radii, **kw)


# ---------------------------------------------------------------- «облака»: лапа хвои, шар кроны, холм
def ellipsoid(bm, center, a, b, c, yaw=0.0, tilt=0.0, droop=0.0, flat=0.45, nu=12, nv=7, amp=0.0, freq=1.6, seed=0,
              mi=0, squash=0.3, taper=0.0, tint=None):
    """Сплюснутый эллипсоид с шумом по нормали. Локально: x — наружу (полуось a), y — вбок (b), z — вверх (c).
    droop — свисание внешнего конца (лапа ели), tilt — наклон оси x вниз (рад), flat — низ подрезан на −c·flat
    (комок лежит, нижняя сторона приплюснута), yaw — поворот вокруг Z. taper — внутренний конец уже и тоньше
    внешнего (лапа: у ствола узкая, к концу широкая). tint — 0..1 в UVMap.x всего комка: оттенок комка
    в foliage_material(alt=...) (одни лапы бирюзовые, другие оливковые, как на концепте)."""
    off = Vector((seed * 3.13, seed * 1.71, seed * 2.37))
    M = Matrix.Translation(Vector(center)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'Y')

    def pt(ph, th):
        d = Vector((math.cos(ph) * math.cos(th), math.cos(ph) * math.sin(th), math.sin(ph)))
        k = 1.0 + (amp * noise.noise(d * freq + off) if amp else 0.0)
        p = Vector((d.x * a * k, d.y * b * k, d.z * c * k))
        if p.z < -c * flat:
            p.z = -c * flat + (p.z + c * flat) * squash
        u = (p.x + a) / (2 * a)
        if taper:
            w = 1.0 - taper * (1.0 - u)
            p.y *= w
            p.z *= w
        p.z -= droop * u * u
        return bm.verts.new(M @ p)
    bot = pt(-math.pi / 2, 0.0)
    rows = [[pt(-math.pi / 2 + math.pi * k / nv, 2 * math.pi * j / nu) for j in range(nu)] for k in range(1, nv)]
    top = pt(math.pi / 2, 0.0)
    faces = []
    for k in range(len(rows) - 1):
        r0, r1 = rows[k], rows[k + 1]
        for j in range(nu):
            faces.append(bm.faces.new((r0[j], r0[(j + 1) % nu], r1[(j + 1) % nu], r1[j])))
    for j in range(nu):
        faces.append(bm.faces.new((bot, rows[0][(j + 1) % nu], rows[0][j])))
        faces.append(bm.faces.new((top, rows[-1][j], rows[-1][(j + 1) % nu])))
    uvl = uv_layer(bm) if tint is not None else None
    for f in faces:
        f.material_index = mi
        f.smooth = True
        if uvl:
            for lp in f.loops:
                lp[uvl].uv = (tint, 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return [bot, top] + [v for r in rows for v in r]


def clump(bm, center, R, n=5, seed=0, mi=0, flat=0.4, nu=10, nv=6, amp=0.12, spread=0.62, sub=(8, 5)):
    """Комок кроны «цветной капустой»: большой шар + n шишек поменьше по верху и бокам (зубчатый край облака);
    низ приплюснут. sub — сетка шишек (nu, nv): они мелкие, им хватает грубой."""
    rnd = random.Random(seed)
    c = Vector(center)
    vs = ellipsoid(bm, c, R, R * 0.95, R * 0.8, yaw=rnd.uniform(0, 6.28), flat=flat, nu=nu, nv=nv, amp=amp, seed=seed, mi=mi)
    for k in range(n):
        a = 2 * math.pi * k / n + rnd.uniform(-0.35, 0.35)
        el = rnd.uniform(0.1, 0.9) if k % 2 else rnd.uniform(-0.05, 0.35)
        r = R * rnd.uniform(0.42, 0.55)
        d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el) * 0.8)) * R * spread
        vs += ellipsoid(bm, c + d, r, r * 0.95, r * 0.82, yaw=rnd.uniform(0, 6.28), flat=flat + 0.1, nu=sub[0], nv=sub[1],
                        amp=amp, seed=seed * 7 + k + 1, mi=mi)
    return vs


def mound(bm, rx, ry, h, height_fn=None, na=28, nr=7, amp=0.08, seed=0, mi=0, center=(0, 0)):
    """Холм под деревом: купол по полярной сетке, край опущен до z = 0, дно плоское."""
    off = Vector((seed * 2.1, seed * 5.3, 0))
    cx, cy = center
    uvl = uv_layer(bm)

    def hz(x, y):
        return mound_height(x - cx, y - cy, rx, ry, h)
    rows = []
    for i in range(1, nr + 1):
        t = i / nr
        row = []
        for j in range(na):
            a = 2 * math.pi * j / na
            w = 1 + amp * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, 0)) + off)
            x, y = cx + math.cos(a) * rx * t * w, cy + math.sin(a) * ry * t * w
            z = hz(x, y) if i < nr else 0.0
            z += amp * 0.6 * h * noise.noise(Vector((x * 0.8, y * 0.8, 1.3)) + off) * (1 - t)
            row.append(bm.verts.new((x, y, max(z, 0.0))))
        rows.append(row)
    top = bm.verts.new((cx, cy, h))
    bot = bm.verts.new((cx, cy, 0.0))
    faces = []
    for j in range(na):
        faces.append(bm.faces.new((top, rows[0][j], rows[0][(j + 1) % na])))
        faces.append(bm.faces.new((bot, rows[-1][(j + 1) % na], rows[-1][j])))
    for i in range(nr - 1):
        for j in range(na):
            faces.append(bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][(j + 1) % na], rows[i][(j + 1) % na])))
    for f in faces:
        f.material_index = mi
        f.smooth = True
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.x * 0.5, lp.vert.co.y * 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


def mound_height(x, y, rx, ry, h):
    t = min(1.0, math.hypot(x / rx, y / ry))
    return h * (1 - t * t) ** 0.75


# ---------------------------------------------------------------- материалы (процедурные: bake_to_atlas их запекает)
def _math(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    n.use_clamp = clamp
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            nt.links.new(x, n.inputs[i])
    return n.outputs[0]


def _mix(nt, fac, c1, c2, blend='MIX'):
    m = nt.nodes.new('ShaderNodeMixRGB')
    m.blend_type = blend
    for sock, x in ((m.inputs['Fac'], fac), (m.inputs['Color1'], c1), (m.inputs['Color2'], c2)):
        if isinstance(x, (int, float)):
            sock.default_value = x
        elif isinstance(x, tuple):
            sock.default_value = (*L.srgb(x), 1.0)
        else:
            nt.links.new(x, sock)
    return m.outputs['Color']


def _coords(nt, scale):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vm = nt.nodes.new('ShaderNodeVectorMath')
    vm.operation = 'MULTIPLY'
    nt.links.new(tc.outputs['Object'], vm.inputs[0])
    vm.inputs[1].default_value = scale
    return vm.outputs[0]


def _noise(nt, vec, scale, detail=3.0):
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    nt.links.new(vec, n.inputs['Vector'])
    return n.outputs['Fac']


def _voronoi_cell(nt, vec, scale):
    v = nt.nodes.new('ShaderNodeTexVoronoi')
    v.feature = 'SMOOTH_F1'                       # мягкие края мазков (F1 давал многоугольные пятна)
    v.inputs['Scale'].default_value = scale
    if 'Smoothness' in v.inputs:
        v.inputs['Smoothness'].default_value = 0.6
    nt.links.new(vec, v.inputs['Vector'])
    bw = nt.nodes.new('ShaderNodeRGBToBW')
    nt.links.new(v.outputs['Color'], bw.inputs['Color'])
    return bw.outputs['Val']


def _up(nt):
    g = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(g.outputs['Normal'], sep.inputs[0])
    return _math(nt, 'ADD', _math(nt, 'MULTIPLY', sep.outputs[2], 0.5), 0.5)


def _base(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = 0.95
    nt.links.new(bs.outputs[0], out.inputs[0])
    return m, nt, bs


def foliage_material(name, dark, mid, light, patch=0.6, dabs=2.5, streak=None, light_amt=0.55, shade=(0.72, 1.12), alt=None):
    """Листва/хвоя «мазками гуаши»: пятна оттенка (Noise), мазки-ячейки светлее/темнее (Voronoi), верх светлее,
    низ темнее (по нормали). streak=(sxy, sz, сила) — мелкие продольные штрихи (хвоя).
    alt — второй средний тон: доля alt у комка = UVMap.x (ellipsoid(tint=...))."""
    m, nt, bs = _base(name)
    co = _coords(nt, (1.0, 1.0, 1.0))
    nfac = _noise(nt, co, patch, 2.0)
    hue = _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', nfac, 0.38), 3.2, clamp=True)
    if alt:
        uvn = nt.nodes.new('ShaderNodeUVMap')
        uvn.uv_map = "UVMap"
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(uvn.outputs['UV'], sep.inputs[0])
        midc = _mix(nt, sep.outputs[0], mid, alt)
        col = _mix(nt, hue, dark, midc)
    else:
        col = _mix(nt, hue, dark, mid)
    cell = _voronoi_cell(nt, co, dabs)
    up = _up(nt)
    lt = _math(nt, 'ADD', _math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY', up, up), light_amt),
               _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', cell, 0.55), 0.7), clamp=True)
    col = _mix(nt, lt, col, light)
    sh = _math(nt, 'ADD', _math(nt, 'MULTIPLY', up, shade[1] - shade[0]), shade[0])
    if streak:
        sv = nt.nodes.new('ShaderNodeTexCoord')
        vm = nt.nodes.new('ShaderNodeVectorMath')
        vm.operation = 'MULTIPLY'
        nt.links.new(sv.outputs['Object'], vm.inputs[0])
        vm.inputs[1].default_value = (streak[0], streak[0], streak[1])
        st = _noise(nt, vm.outputs[0], 1.0, 4.0)
        sh = _math(nt, 'MULTIPLY', sh, _math(nt, 'ADD', _math(nt, 'MULTIPLY', st, streak[2]), 1.0 - streak[2] * 0.5))
    col = _mix(nt, 1.0, col, sh, 'MULTIPLY')
    nt.links.new(col, bs.inputs['Base Color'])
    m.diffuse_color = (*L.srgb(mid), 1)
    return m


def ground_material(name, moss, moss_light, soil, scale=0.9):
    """Мох и земля пятнами (холм): мох сверху, земля проступает по склонам."""
    m, nt, bs = _base(name)
    co = _coords(nt, (1.0, 1.0, 1.0))
    n1 = _noise(nt, co, scale, 3.0)
    up = _up(nt)
    f = _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', _math(nt, 'ADD', n1, _math(nt, 'MULTIPLY', up, 0.35)), 0.72), 5.0, clamp=True)
    col = _mix(nt, f, soil, moss)
    cell = _voronoi_cell(nt, co, 3.5)
    col = _mix(nt, _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', cell, 0.5), 1.2, clamp=True), col, moss_light)
    nt.links.new(col, bs.inputs['Base Color'])
    m.diffuse_color = (*L.srgb(moss), 1)
    return m


# ---------------------------------------------------------------- сводка
def stats(sc):
    """Треугольники (без контура-предпросмотра; считать до L.finish) и габарит предмета в метрах."""
    tris = 0
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in sc.collection.all_objects:
        if o.type != 'MESH':
            continue
        me = o.data
        tris += sum(len(p.vertices) - 2 for p in me.polygons)
        for v in me.vertices:
            w = o.matrix_world @ v.co
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    size = hi - lo
    return {"tris": tris, "min": [round(x, 2) for x in lo], "max": [round(x, 2) for x in hi],
            "size": [round(x, 2) for x in size]}


def strip(bm, path, width, thick, face=(0, -1, 0), mi=0, width_fn=None):
    """Лента/полоска ткани вдоль path лицом к face (по умолчанию к камере, −Y): ширина — поперёк пути в плоскости
    лица, толщина — по face. width_fn(u) — множитель ширины (сужение к концу, «ласточкин хвост»)."""
    path = [Vector(p) for p in path]
    face = Vector(face).normalized()
    n = len(path)
    rows = []
    for i in range(n):
        t = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
        side = t.cross(face)
        side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
        nrm = side.cross(t).normalized()
        w = width * (width_fn(i / (n - 1)) if width_fn else 1.0) / 2
        p = path[i]
        rows.append([bm.verts.new(p + side * sx * w + nrm * sz * thick / 2) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    faces = []
    for i in range(n - 1):
        a, b = rows[i], rows[i + 1]
        for j in range(4):
            faces.append(bm.faces.new((a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j])))
    faces.append(bm.faces.new(rows[0]))
    faces.append(bm.faces.new(list(reversed(rows[-1]))))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return [v for r in rows for v in r]
