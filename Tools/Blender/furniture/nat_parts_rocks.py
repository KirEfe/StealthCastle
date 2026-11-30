"""Камни природы (nat_): рубленый валун, тёсаный блок, раскраска по углам граней и материал камня с мхом.
Дополняет furn_lib / altar_parts (их не меняет).

Цвет камня считается в Python по каждой грани (атрибут "col", домен CORNER): тон по нормали и высоте, мох — в альфе.
Так раскраска точная и при запекании в атлас (bake_to_atlas поворачивает склейку на 180° по Z — узлы по Position
дали бы другой рисунок). Узлы материала добавляют только мазки текстуры T_wall_stone, трещины и крапины мха.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import altar_parts as A
import furn_lib as L


def lin(c):
    return L.srgb(c)


# ----------------------------------------------------------------------------------------------------------------
# Формы
# ----------------------------------------------------------------------------------------------------------------

def chop(bm, planes, snap=0.008):
    """Рубленые грани: срез плоскостью (n, d) — всё, где n·p > d, отрезается, дыра закрывается ровной гранью.
    (Прижимать вершины к плоскости нельзя: на неровном камне треугольники выворачиваются, контур взрывается.)
    Отдельные «тела», оставшиеся за срезом, срез и так убирает. Работает с bmesh одного камня."""
    for n, d in planes:
        n = Vector(n).normalized()
        if not any(v.co.dot(n) > d for v in bm.verts):
            continue
        r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=snap,
                                   plane_co=n * d, plane_no=n, clear_outer=True)
        cut = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        if cut:
            bmesh.ops.holes_fill(bm, edges=cut, sides=0)
    bmesh.ops.dissolve_degenerate(bm, dist=0.002, edges=bm.edges[:])
    bm.normal_update()


def finalize(bm):
    """Тонкие клинья и n-угольники → треугольники (раскраска по углам и контур без «игл»)."""
    bmesh.ops.dissolve_degenerate(bm, dist=0.002, edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()


def subdivide_where(bm, pred, cuts=1):
    """Мельче сетка там, где pred(co) (под комки мха)."""
    es = [e for e in bm.edges if pred(e.verts[0].co) or pred(e.verts[1].co)]
    if es:
        bmesh.ops.subdivide_edges(bm, edges=es, cuts=cuts, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()


def rock_planes(size, seed, count, depth=(0.78, 0.9), up=0.25, min_nz=-0.35):
    """Случайные плоскости-сколы для камня размера size (в долях полуоси: d=0.85 — срез 15 % радиуса).
    up — смещение направлений вверх (сколы чаще на верхних боках, как на концепте)."""
    rnd = random.Random(seed * 131 + 17)
    hx, hy, hz = (s / 2 for s in size)
    out = []
    while len(out) < count:
        q = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1) + up))
        if q.length < 1e-3:
            continue
        q.normalize()
        if q.z < min_nz:
            continue
        # плоскость в «нормированном» шаре → в метры (эллипсоид): нормаль n = q / h, расстояние d·|…|
        n = Vector((q.x / hx, q.y / hy, q.z / hz))
        ln = n.length
        out.append((n / ln, rnd.uniform(*depth) / ln))
    return out


def chunk_rock(size, seed, subdiv=3, amp=0.22, freq=1.3, chops=9, depth=(0.78, 0.9), up=0.25,
               squash_top=0.0, belly=0.0, sink=0.02, max_nz=0.95, boxy=2.0, resample=0, belly_at=0.0):
    """Камень-масса: икосфера с шумом (altar_parts.add_rock), сколы рублеными плоскостями, низ на z = 0.
    squash_top > 0 — верх площе; belly > 0 — пояс на высоте belly_at (−0.5 низ … 1 верх) шире, низ и верх скруглены. Возвращает bmesh (центр X/Y ≈ 0)."""
    bm = bmesh.new()
    vs = A.add_rock(bm, size, (0, 0, 0), seed=seed, subdiv=subdiv, amp=amp, freq=freq, flat_bottom=True)
    hz = size[2] / 2
    if boxy > 2.0:   # суперэллипсоид: бока полнее, «плечи» шире (круглый валун, а не яйцо)
        h = [s / 2 for s in size]
        for v in vs:
            q = [abs(v.co[i]) / h[i] for i in range(3)]
            r = math.sqrt(sum(x * x for x in q)) or 1.0
            q = [x / r for x in q]
            k = (sum(x ** boxy for x in q)) ** (-1.0 / boxy)
            v.co *= k
    for v in vs:
        t = v.co.z / hz                      # −1 низ … +1 верх
        if belly:   # самое широкое место — нижняя треть, низ подобран к земле
            w = 1.0 + belly * math.exp(-((t - belly_at) / 0.5) ** 2)
            v.co.x *= w
            v.co.y *= w
        if squash_top and t > 0.3:
            v.co.z = hz * (0.3 + (t - 0.3) * (1 - squash_top))
    bm.normal_update()
    chop(bm, [p for p in rock_planes(size, seed, chops, depth, up) if p[0].z < max_nz])
    zmin = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= zmin + sink
    chop(bm, [(Vector((0, 0, -1)), 0.0)])     # плоское дно на z = 0
    finalize(bm)
    if resample:
        bm = resample_star(bm, resample)
    return bm


def resample_star(src, subdiv, center=None):
    """Ровная сетка на готовой форме: лучи из центра через вершины икосферы → точка попадания.
    Сколы и срезы остаются (вершины ложатся на их плоскости), а тонких клиньев от срезов нет —
    контур (вывернутая оболочка) не даёт «игл». Форма должна быть звёздной относительно центра."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromBMesh(src)
    if center is None:
        lo = [min(v.co[i] for v in src.verts) for i in range(3)]
        hi = [max(v.co[i] for v in src.verts) for i in range(3)]
        center = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + (hi[2] - lo[2]) * 0.42))
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        d = v.co.normalized()
        hit = tree.ray_cast(center, d, 100.0)
        if hit[0] is not None:
            v.co = hit[0]
        else:
            v.co = center + d * 0.01
    src.free()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    return bm


def hewn_block(size, seed, cuts=(6, 4, 3), edge=(0.06, 0.16), corner=(0.1, 0.22), amp=0.012, freq=2.0, skew=(0.0, 0.0)):
    """Тёсаный блок: сетка-куб (cuts — разрезы по осям), рёбра и углы срезаны плоскостями случайной ширины (м),
    лёгкий шум. skew — (dx/dz, dy/dz): наклон боков (верх смещён). Центр в (0, 0, 0)."""
    bm = bmesh.new()
    L.add_cube(bm, size)
    for axis, n in enumerate(cuts):
        for i in range(1, n + 1):
            t = -size[axis] / 2 + size[axis] * i / (n + 1)
            co = [0.0, 0.0, 0.0]
            co[axis] = t
            no = [0.0, 0.0, 0.0]
            no[axis] = 1.0
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    rnd = random.Random(seed * 71 + 5)
    h = [s / 2 for s in size]
    planes = []
    for i, j in ((0, 1), (0, 2), (1, 2)):
        for si in (-1, 1):
            for sj in (-1, 1):
                n = [0.0, 0.0, 0.0]
                n[i], n[j] = si, sj
                c = rnd.uniform(*edge)
                planes.append((Vector(n) / math.sqrt(2), (h[i] + h[j] - c) / math.sqrt(2)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                c = rnd.uniform(*corner)
                planes.append((Vector((sx, sy, sz)) / math.sqrt(3), (h[0] + h[1] + h[2] - c) / math.sqrt(3)))
    chop(bm, planes)
    finalize(bm)
    vs = list(bm.verts)
    A.noisy(vs, amp, freq=freq, seed=seed)
    for v in vs:
        v.co.x += skew[0] * v.co.z
        v.co.y += skew[1] * v.co.z
    bm.normal_update()
    return bm


def place(bm, loc=(0, 0, 0), rx=0.0, ry=0.0, rz=0.0):
    bm.transform(L.rot_matrix(rx, ry, rz, loc))
    bm.normal_update()


# ----------------------------------------------------------------------------------------------------------------
# Раскраска: атрибут "col" (CORNER, FLOAT_COLOR), RGB — тон камня (линейный), A — мох 0…1
# ----------------------------------------------------------------------------------------------------------------

def paint_corners(ob, fn):
    """fn(p_world, n_face, face_index, vert_index) → (rgb sRGB, moss 0..1). Пишет атрибут "col" на углы граней."""
    me = ob.data
    at = me.color_attributes.get("col") or me.color_attributes.new("col", 'FLOAT_COLOR', 'CORNER')
    mw = ob.matrix_world
    nm = mw.to_3x3()
    for p in me.polygons:
        nw = (nm @ p.normal).normalized()
        for li in p.loop_indices:
            vi = me.loops[li].vertex_index
            rgb, moss = fn(mw @ me.vertices[vi].co, nw, p.index, vi)
            at.data[li].color = (*lin(rgb), max(0.0, min(1.0, moss)))
    me.color_attributes.active_color = at
    return at


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def scale(c, k):
    return tuple(x * k for x in c)


def smooth(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def n3(p, f, seed=0):
    """Гладкий шум −1…1."""
    return noise.noise(Vector(p) * f + Vector((seed * 3.7, seed * 1.3, seed * 5.1)))


def face_jitter(i, amp, seed=0):
    """Свой оттенок каждой грани (мазок гуашью): множитель 1 ± amp."""
    r = random.Random(i * 7919 + seed)
    return 1.0 + r.uniform(-amp, amp)


# ----------------------------------------------------------------------------------------------------------------
# Материал камня
# ----------------------------------------------------------------------------------------------------------------

def rock_material(name, tex="T_wall_stone.jpg", tex_mix=0.3, crack=None, moss_fleck=(20.0, 0.35), rough=0.95):
    """Цвет — атрибут "col"; мазки — серое значение текстуры (среднее → 1), tex_mix — сила.
    crack=(масштаб, ширина, темнота) — трещины Voronoi по Position (не на мху). moss_fleck=(масштаб, сила) — крапины мха."""
    import numpy as np
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    ln = nt.links.new
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = rough
    ln(bs.outputs[0], out.inputs[0])
    at = nt.nodes.new('ShaderNodeAttribute')
    at.attribute_type = 'GEOMETRY'
    at.attribute_name = "col"

    def math_node(op, a, b):
        n = nt.nodes.new('ShaderNodeMath')
        n.operation = op
        for k, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[k].default_value = v
            else:
                ln(v, n.inputs[k])
        return n.outputs[0]

    def mul_col(c, f):
        n = nt.nodes.new('ShaderNodeMix')
        n.data_type = 'RGBA'
        n.blend_type = 'MULTIPLY'
        n.inputs['Factor'].default_value = 1.0
        ln(c, n.inputs[6])
        if isinstance(f, (int, float)):
            n.inputs[7].default_value = (f, f, f, 1)
        else:
            ln(f, n.inputs[7])
        return n.outputs[2]

    col = at.outputs['Color']
    moss = at.outputs['Alpha']
    if tex and tex_mix > 0:
        tn = nt.nodes.new('ShaderNodeTexImage')
        tn.image = bpy.data.images.load(L.TEX + tex, check_existing=True)
        px = np.empty(len(tn.image.pixels), dtype=np.float32)
        tn.image.pixels.foreach_get(px)
        px = px.reshape(-1, 4)[:, :3]
        mean = float((px @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)).mean()) or 0.5
        bw = nt.nodes.new('ShaderNodeRGBToBW')
        ln(tn.outputs['Color'], bw.inputs['Color'])
        s = math_node('MULTIPLY', bw.outputs['Val'], 1.0 / mean)
        s = math_node('SUBTRACT', s, 1.0)
        s = math_node('MULTIPLY', s, tex_mix)
        s = math_node('ADD', s, 1.0)
        col = mul_col(col, s)
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    if crack:
        cs, cw, cd = crack[:3]
        warp = crack[3] if len(crack) > 3 else 0.15
        vo = nt.nodes.new('ShaderNodeTexVoronoi')
        vo.feature = 'DISTANCE_TO_EDGE'
        vo.inputs['Scale'].default_value = cs
        vo.inputs['Randomness'].default_value = 1.0
        # кривые линии: позиция, сдвинутая шумом (иначе Voronoi даёт прямые многоугольники)
        wn = nt.nodes.new('ShaderNodeTexNoise')
        wn.inputs['Scale'].default_value = cs * 2.0
        ln(geo.outputs['Position'], wn.inputs['Vector'])
        ws = nt.nodes.new('ShaderNodeVectorMath')
        ws.operation = 'MULTIPLY_ADD'
        ln(wn.outputs['Color'], ws.inputs[0])
        ws.inputs[1].default_value = (warp, warp, warp)
        ln(geo.outputs['Position'], ws.inputs[2])
        ln(ws.outputs[0], vo.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = 0.0
        mr.inputs['From Max'].default_value = cw
        mr.inputs['To Min'].default_value = cd
        mr.inputs['To Max'].default_value = 1.0
        ln(vo.outputs['Distance'], mr.inputs['Value'])
        # на мху трещин нет: f = cr + (1 − cr)·moss
        inv = math_node('SUBTRACT', 1.0, mr.outputs['Result'])
        f = math_node('ADD', mr.outputs['Result'], math_node('MULTIPLY', inv, moss))
        col = mul_col(col, f)
    if moss_fleck:
        fs, fa = moss_fleck
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = fs
        nz.inputs['Detail'].default_value = 3.0
        ln(geo.outputs['Position'], nz.inputs['Vector'])
        d = math_node('SUBTRACT', nz.outputs['Fac'], 0.5)
        d = math_node('MULTIPLY', d, 2 * fa)
        d = math_node('MULTIPLY', d, moss)
        f = math_node('ADD', d, 1.0)
        col = mul_col(col, f)
    ln(col, bs.inputs['Base Color'])
    return m


# ----------------------------------------------------------------------------------------------------------------
# Сводка
# ----------------------------------------------------------------------------------------------------------------

def stats(objs):
    """Треугольники и габарит (м) всех объектов в мировых координатах."""
    tris = 0
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for ob in objs:
        tris += sum(len(p.vertices) - 2 for p in ob.data.polygons)
        for v in ob.data.vertices:
            w = ob.matrix_world @ v.co
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return tris, tuple(round(x, 3) for x in (hi - lo)), tuple(round(x, 3) for x in lo)


# ----------------------------------------------------------------------------------------------------------------
# Варианты (2026-11-28): новое, старые функции не меняются
# ----------------------------------------------------------------------------------------------------------------

def resample_union(srcs, subdiv, center):
    """Одна ровная сетка на объединении нескольких слипшихся масс (двухлобый валун): лучи СНАРУЖИ к центру —
    первое попадание = внешняя поверхность объединения (resample_star стреляет изнутри и попал бы во внутреннюю
    стенку). Объединение должно быть звёздным относительно center. srcs освобождаются."""
    from mathutils.bvhtree import BVHTree
    trees = [BVHTree.FromBMesh(s) for s in srcs]
    center = Vector(center)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        d = v.co.normalized()
        far = center + d * 20.0
        best = None
        for t in trees:
            hit = t.ray_cast(far, -d, 40.0)
            if hit[0] is not None and (best is None or hit[3] < best[1]):
                best = (hit[0], hit[3])
        v.co = best[0] if best else center + d * 0.01
    for s in srcs:
        s.free()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    return bm
