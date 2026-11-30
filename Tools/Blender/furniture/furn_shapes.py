"""Дополнительные формы для мебели (к furn_lib): изогнутые трубки-ветки, тела вращения, подушки.

Используют кресло из ветвей, умывальник, зеркало, коврик. furn_lib не трогаем — общие формы здесь.
Все функции пишут в общий bmesh (как L.add_cube / add_cyl) и возвращают созданные вершины.
"""
import math

import bmesh
from mathutils import Vector


def uv_layer(bm):
    """Развёртка «UVMap» (то же имя, что у L.box_uv, — запекание в атлас её ищет)."""
    return bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")


def spline(ctrl, step=0.05):
    """Гладкая кривая Catmull-Rom через точки ctrl; шаг ~step метров."""
    P = [Vector(p) for p in ctrl]
    if len(P) < 3:
        n = max(1, int(math.ceil((P[1] - P[0]).length / step)))
        return [P[0].lerp(P[1], i / n) for i in range(n + 1)]
    ext = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = [P[0]]
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        n = max(1, int(math.ceil((p2 - p1).length / step)))
        for k in range(1, n + 1):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    return out


def tube(bm, pts, r, sides=6, mi=0, cap=True, closed=False, matrix=None, flat=1.0):
    """Трубка по точкам pts (ветка, верёвка, ручка). r — число или функция r(u), u = 0..1 по длине.
    flat < 1 — сплюснутое сечение (лента, ремешок). Развёртка: u — по окружности, v — по длине (метры)."""
    pts = [Vector(p) for p in pts]
    if matrix is not None:
        pts = [matrix @ p for p in pts]
    n = len(pts)
    uvl = uv_layer(bm)
    seglen = [0.0]
    for i in range(1, n):
        seglen.append(seglen[-1] + (pts[i] - pts[i - 1]).length)
    total = seglen[-1] or 1.0
    rings = []
    nrm = None
    for i in range(n):
        if closed:
            t = pts[(i + 1) % n] - pts[i - 1]
        else:
            t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        t.normalize()
        if nrm is None:
            a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            nrm = (a - t * a.dot(t)).normalized()
        else:
            nrm = (nrm - t * nrm.dot(t)).normalized()
        b = t.cross(nrm)
        rr = r(seglen[i] / total) if callable(r) else r
        row = []
        for j in range(sides):
            ang = 2 * math.pi * j / sides
            row.append(bm.verts.new(pts[i] + nrm * (math.cos(ang) * rr * flat) + b * (math.sin(ang) * rr)))
        rings.append((row, rr))
    faces = []
    for i in range(n if closed else n - 1):
        (r0, ra), (r1, rb) = rings[i], rings[(i + 1) % n]
        v0, v1 = seglen[i], seglen[i + 1] if i + 1 < n else total + (pts[0] - pts[-1]).length
        circ = 2 * math.pi * (ra + rb) / 2
        for j in range(sides):
            f = bm.faces.new((r0[j], r1[j], r1[(j + 1) % sides], r0[(j + 1) % sides]))
            f.material_index = mi
            u0, u1 = circ * j / sides, circ * (j + 1) / sides
            for lp, uv in zip(f.loops, ((u0, v0), (u0, v1), (u1, v1), (u1, v0))):
                lp[uvl].uv = uv
            faces.append(f)
    if cap and not closed:
        for row in (list(reversed(rings[0][0])), rings[-1][0]):
            f = bm.faces.new(row)
            f.material_index = mi
            faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return [v for row, _ in rings for v in row]


def branch(bm, ctrl, r0, r1=None, sides=6, step=0.06, mi=0, wobble=0.0, seed=0, cap=True):
    """Ветка: гладкая кривая через ctrl, толщина r0 → r1, лёгкая кривизна wobble."""
    pts = spline(ctrl, step)
    if wobble:
        n = len(pts)
        for i, p in enumerate(pts):
            u = i / max(n - 1, 1)
            p.x += wobble * math.sin(u * 9.0 + seed * 1.7)
            p.y += wobble * math.sin(u * 7.0 + seed * 2.3)
            p.z += wobble * math.sin(u * 8.0 + seed * 0.9)
    r1 = r0 if r1 is None else r1
    return tube(bm, pts, lambda u: r0 + (r1 - r0) * u, sides=sides, mi=mi, cap=cap)


def lathe(bm, prof, seg=16, center=(0, 0, 0), mi=0, matrix=None, close_top=False, close_bottom=False):
    """Тело вращения вокруг Z по профилю [(r, z), ...] снизу вверх (кувшин, обруч, свеча).
    r = 0 на конце — полюс. close_* — плоская крышка на конце с r > 0."""
    uvl = uv_layer(bm)
    c = Vector(center)
    rows = []
    vacc = [0.0]
    for i in range(1, len(prof)):
        vacc.append(vacc[-1] + math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]))

    def place(p):
        return (matrix @ p if matrix is not None else p) + c
    for r, z in prof:
        if r < 1e-6:
            rows.append([bm.verts.new(place(Vector((0, 0, z))))])
        else:
            rows.append([bm.verts.new(place(Vector((math.cos(2 * math.pi * j / seg) * r, math.sin(2 * math.pi * j / seg) * r, z))))
                         for j in range(seg)])
    faces = []
    for i in range(len(rows) - 1):
        a, b = rows[i], rows[i + 1]
        rr = max(prof[i][0], prof[i + 1][0])
        for j in range(seg):
            j1 = (j + 1) % seg
            if len(a) == 1:
                vs = (a[0], b[j], b[j1])
            elif len(b) == 1:
                vs = (a[j], b[0], a[j1])
            else:
                vs = (a[j], b[j], b[j1], a[j1])
            f = bm.faces.new(vs)
            f.material_index = mi
            u0, u1 = 2 * math.pi * rr * j / seg, 2 * math.pi * rr * (j + 1) / seg
            uvs = {a[0] if len(a) == 1 else a[j]: (u0, vacc[i]), b[j] if len(b) > 1 else b[0]: (u0, vacc[i + 1])}
            if len(b) > 1:
                uvs[b[j1]] = (u1, vacc[i + 1])
            if len(a) > 1:
                uvs[a[j1]] = (u1, vacc[i])
            for lp in f.loops:
                lp[uvl].uv = uvs.get(lp.vert, (u0, vacc[i]))
            faces.append(f)
    if close_bottom and len(rows[0]) > 1:
        f = bm.faces.new(list(reversed(rows[0])))
        f.material_index = mi
        faces.append(f)
    if close_top and len(rows[-1]) > 1:
        f = bm.faces.new(rows[-1])
        f.material_index = mi
        faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return [v for row in rows for v in row]


def _spow(x, e):
    return math.copysign(abs(x) ** e, x)


def pillow(bm, size, center=(0, 0, 0), e_side=0.35, e_top=0.55, nu=20, nv=10, mi=0, matrix=None, sag=0.0):
    """Подушка/мягкий блок: суперэллипсоид. size — полные размеры; e_side меньше — углы острее в плане,
    e_top меньше — бока отвеснее. sag — прогиб верха к центру (вмятина сидения)."""
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    c = Vector(center)
    verts = []
    rows = []
    for k in range(1, nv):
        v = -math.pi / 2 + math.pi * k / nv
        row = []
        for j in range(nu):
            u = 2 * math.pi * j / nu
            cv = _spow(math.cos(v), e_top)
            x = sx * cv * _spow(math.cos(u), e_side)
            y = sy * cv * _spow(math.sin(u), e_side)
            z = sz * _spow(math.sin(v), e_top)
            if sag and z > 0:
                z -= sag * max(0.0, 1 - (x / sx) ** 2) * max(0.0, 1 - (y / sy) ** 2) * (z / sz)
            p = Vector((x, y, z))
            if matrix is not None:
                p = matrix @ p
            row.append(bm.verts.new(p + c))
        rows.append(row)
        verts += row
    bot = bm.verts.new((matrix @ Vector((0, 0, -sz)) if matrix is not None else Vector((0, 0, -sz))) + c)
    topz = sz - sag
    top = bm.verts.new((matrix @ Vector((0, 0, topz)) if matrix is not None else Vector((0, 0, topz))) + c)
    faces = []
    for i in range(len(rows) - 1):
        a, b = rows[i], rows[i + 1]
        for j in range(nu):
            faces.append(bm.faces.new((a[j], a[(j + 1) % nu], b[(j + 1) % nu], b[j])))
    for j in range(nu):
        faces.append(bm.faces.new((bot, rows[0][(j + 1) % nu], rows[0][j])))
        faces.append(bm.faces.new((top, rows[-1][j], rows[-1][(j + 1) % nu])))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return verts + [bot, top]


def ribbon(bm, path, side, width, thick, nw=4, mi=0, mi_fn=None, offset_fn=None):
    """Тонкое полотно (полотенце, плед, ремень) вдоль path; side — направление ширины (вектор).
    offset_fn(u, s) → Vector — сдвиг точки (волна, складки), u — 0..1 по длине, s — −0.5..0.5 по ширине.
    mi_fn(i, u) → индекс материала полосы i (полоски на полотенце)."""
    uvl = uv_layer(bm)
    path = [Vector(p) for p in path]
    side = Vector(side).normalized()
    n = len(path)
    acc = [0.0]
    for i in range(1, n):
        acc.append(acc[-1] + (path[i] - path[i - 1]).length)
    total = acc[-1] or 1.0
    top, bot = [], []
    for i in range(n):
        t = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
        nrm = t.cross(side).normalized()
        u = acc[i] / total
        rt, rb = [], []
        for k in range(nw + 1):
            s = k / nw - 0.5
            p = path[i] + side * (s * width)
            if offset_fn:
                p = p + Vector(offset_fn(u, s))
            rt.append(bm.verts.new(p + nrm * thick / 2))
            rb.append(bm.verts.new(p - nrm * thick / 2))
        top.append(rt)
        bot.append(rb)
    faces = []

    def face(vs, i, uvs):
        f = bm.faces.new(vs)
        f.material_index = mi_fn(i, acc[i] / total) if mi_fn else mi
        for lp, uv in zip(f.loops, uvs):
            lp[uvl].uv = uv
        faces.append(f)
    for i in range(n - 1):
        v0, v1 = acc[i], acc[i + 1]
        for k in range(nw):
            s0, s1 = width * k / nw, width * (k + 1) / nw
            face((top[i][k], top[i][k + 1], top[i + 1][k + 1], top[i + 1][k]), i, ((s0, v0), (s1, v0), (s1, v1), (s0, v1)))
            face((bot[i][k], bot[i + 1][k], bot[i + 1][k + 1], bot[i][k + 1]), i, ((s0, v0), (s0, v1), (s1, v1), (s1, v0)))
        for e in (0, nw):
            face((top[i][e], top[i + 1][e], bot[i + 1][e], bot[i][e]), i, ((0, v0), (0, v1), (thick, v1), (thick, v0)))
    for i in (0, n - 1):
        for k in range(nw):
            face((top[i][k], bot[i][k], bot[i][k + 1], top[i][k + 1]), i, ((0, 0), (0, thick), (1, thick), (1, 0)))
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return [v for row in top + bot for v in row]


def tri_count(sc, objs):
    """Треугольники с учётом модификаторов (фаски), без контура-предпросмотра (считать до L.finish)."""
    import bpy
    with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
        dg = bpy.context.evaluated_depsgraph_get()
    n = 0
    for ob in objs:
        if ob.type != 'MESH':
            continue
        me = ob.evaluated_get(dg).to_mesh()
        n += sum(len(p.vertices) - 2 for p in me.polygons)
        ob.evaluated_get(dg).to_mesh_clear()
    return n
