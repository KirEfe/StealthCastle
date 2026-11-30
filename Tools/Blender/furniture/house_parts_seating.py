"""Общие детали для предметов старого дома «сидеть и лежать» (house_armchair, house_bed, house_bench, house_stool).

Доски с изгибом и неровностью (обёртка над L.board), тёсаные ножки, плита, распиленная на доски с настоящими
щелями, торцы с годовыми кольцами, ткань-полотно (одеяло, плед), подсчёт треугольников и уборка старых версий.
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


# ---------------------------------------------------------------- материалы
def wood(name, color, tex="T_wood_beam.jpg", mix=0.6):
    """Дерево: тон — цветом, текстура даёт только волокна."""
    return L.material(name, color, tex=tex, tex_mix=mix)


# ---------------------------------------------------------------- доски
def plank(col, name, size, loc, mat, rot=(0, 0, 0), bend=0.0, bow=0.0, lump=0.0, taper=0.0, twist=0.0,
          cuts=(8, 2, 2), seed=0, bevel=0.008, bseg=2, uv=True, belly=None):
    """Доска вдоль локального X. bend — прогиб/горб по Z к середине (м), bow — изгиб по Y, lump — неровность
    граней (м), taper — сужение к +X (доля), twist — скрутка по длине (рад). Волокна — вдоль X.
    belly=(сторона ±1, м) — нижний край со стороны ±Y скруглён, как у расколотого бревна."""
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(6)]

    def warp(co, s):
        u = co.x / s[0]                           # −0.5..0.5 вдоль доски
        k = 1 - (2 * u) ** 2
        sc = 1 - taper * (u + 0.5)
        co.y *= sc
        co.z *= sc
        if belly:                                 # нижний наружный угол — по дуге радиуса amt (без складок)
            side, amt = belly
            hy, hz = s[1] / 2, s[2] / 2
            dy, dz = hy - co.y * side, hz + co.z      # расстояние от наружного бока и от низа
            if dy < amt and dz < amt:             # квадрат угла → четверть круга (точки торца — пропорционально)
                vy, vz = dy - amt, dz - amt
                ln = math.hypot(vy, vz)
                m = max(abs(vy), abs(vz))
                if ln > 1e-9:
                    dy, dz = amt + vy / ln * m, amt + vz / ln * m
                co.y = side * (hy - dy)
                co.z = dz - hz
        if lump:
            sy = 1 if co.y > 0 else -1
            sz = 1 if co.z > 0 else -1
            co.y += sy * lump * math.sin(u * 7.3 + ph[0] + sz) * (0.6 + 0.4 * math.sin(u * 3 + ph[1]))
            co.z += sz * lump * math.sin(u * 6.1 + ph[2] + sy) * (0.6 + 0.4 * math.sin(u * 4 + ph[3]))
        if twist:
            a = twist * u
            y, z = co.y, co.z
            co.y, co.z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
        co.z += bend * k
        co.y += bow * k
        return co
    ob = L.board(col, name, size, loc, mat, cuts=cuts, warp=warp, rot=rot)
    if uv:   # у T_wood_beam волокна идут вдоль U: grain=2 кладёт U вдоль X на верх и бока доски
        L.box_uv(ob, grain=2, offset=(rnd.random(), rnd.random()))
    if bevel:
        L.bevel(ob, bevel, bseg)
    return ob


def poke_ngons(bm, min_sides=5):
    """Плоские n-угольники (торцы трубок) → веер: на них контур давал шипы."""
    ng = [f for f in bm.faces if len(f.verts) >= min_sides]
    if ng:
        bmesh.ops.poke(bm, faces=ng)


def leg(bm, p0, p1, r0, r1, sides=6, mi=0, bend=(0, 0, 0), spin=0.0):
    """Тёсаная ножка от p0 (низ) к p1 (верх): гранёная (sides), толщина r0 → r1, лёгкий изгиб bend в середине."""
    p0, p1 = Vector(p0), Vector(p1)
    mid = (p0 + p1) / 2 + Vector(bend)
    pts = S.spline([p0, mid, p1], 0.06)
    vs = S.tube(bm, pts, lambda u: r0 + (r1 - r0) * u, sides=sides, mi=mi)
    if spin:
        c = p0
        ax = (p1 - p0).normalized()
        R = Matrix.Rotation(spin, 3, ax)
        for v in vs:
            v.co = c + R @ (v.co - c)
    return vs


def swap_uv(ob, mi=None):
    """Поменять U и V (у трубок S.tube волокна T_wood_beam шли бы поперёк ножки). mi — только грани материала mi."""
    me = ob.data
    uv = me.uv_layers.active.data
    for p in me.polygons:
        if mi is not None and p.material_index != mi:
            continue
        for li in p.loop_indices:
            u, v = uv[li].uv
            uv[li].uv = (v, u)


def end_grain(ob, mat, axis=0, scale=1.0):
    """Торцы доски (грани с нормалью вдоль axis) → материал с годовыми кольцами, развёртка вписана в торец."""
    me = ob.data
    if mat.name not in [m.name for m in me.materials]:
        me.materials.append(mat)
    mi = [m.name for m in me.materials].index(mat.name)
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    oth = [i for i in range(3) if i != axis]
    for p in me.polygons:
        if abs(p.normal[axis]) < 0.8:
            continue
        p.material_index = mi
    # одна развёртка на весь торец: по габариту торцевых граней (кольца — в центре торца)
    for sgn in (-1, 1):
        polys = [p for p in me.polygons if p.material_index == mi and p.normal[axis] * sgn > 0]
        if not polys:
            continue
        cos = [me.vertices[v].co for p in polys for v in p.vertices]
        lo = [min(c[i] for c in cos) for i in oth]
        hi = [max(c[i] for c in cos) for i in oth]
        span = max(hi[0] - lo[0], hi[1] - lo[1]) * scale or 1.0
        for p in polys:
            for li in p.loop_indices:
                c = me.vertices[me.loops[li].vertex_index].co
                uv[li].uv = (0.5 + (c[oth[0]] - (lo[0] + hi[0]) / 2) / span, 0.5 + (c[oth[1]] - (lo[1] + hi[1]) / 2) / span)


def split_boards(build_fn, axis, edges, gap, warp=None):
    """Плита, распиленная на доски с настоящими щелями: build_fn(bm) строит целую плиту, edges — границы досок
    по оси axis (по возрастанию, включая края), gap — ширина щели. Возвращает список bmesh (по доске).
    warp(co, k) — свой сдвиг вершин k-й доски (осадка, перекос)."""
    out = []
    no = [0.0, 0.0, 0.0]
    no[axis] = 1.0
    for k in range(len(edges) - 1):
        bm = bmesh.new()
        build_fn(bm)
        lo, hi = edges[k] + (gap / 2 if k > 0 else -1.0), edges[k + 1] - (gap / 2 if k < len(edges) - 2 else -1.0)
        for c, clear in ((lo, 'inner'), (hi, 'outer')):
            co = [0.0, 0.0, 0.0]
            co[axis] = c
            g = bm.verts[:] + bm.edges[:] + bm.faces[:]
            res = bmesh.ops.bisect_plane(bm, geom=g, plane_co=co, plane_no=no, clear_inner=clear == 'inner',
                                         clear_outer=clear == 'outer')
            cut = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
            if cut:
                bmesh.ops.holes_fill(bm, edges=cut, sides=0)
        poke_ngons(bm, 7)
        if warp:
            for v in bm.verts:
                v.co = warp(v.co.copy(), k)
        out.append(bm)
    return out


# ---------------------------------------------------------------- ткань
def sheet(bm, fn, nu, nv, thick, mi_fn=lambda i, j: 0):
    """Ткань: поверхность fn(u, v) → (x, y, z), утолщённая в замкнутую пластину (как одеяло у BoxBed)."""
    uvl = S.uv_layer(bm)
    pts = [[Vector(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]

    def nrm(i, j):
        du = pts[min(i + 1, nu)][j] - pts[max(i - 1, 0)][j]
        dv = pts[i][min(j + 1, nv)] - pts[i][max(j - 1, 0)]
        n = du.cross(dv)
        return n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))
    F = [[bm.verts.new(pts[i][j] + nrm(i, j) * thick / 2) for j in range(nv + 1)] for i in range(nu + 1)]
    B = [[bm.verts.new(pts[i][j] - nrm(i, j) * thick / 2) for j in range(nv + 1)] for i in range(nu + 1)]

    def quad(vs, mi, uvs=None):
        f = bm.faces.new(vs)
        f.material_index = mi
        if uvs:
            for lp, t in zip(f.loops, uvs):
                lp[uvl].uv = t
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


def tuft(bm, center, r, n, rnd, mi=0, h=0.04):
    """Клок мха/травы у основания: несколько приплюснутых капель."""
    cx, cy, cz = center
    for _ in range(n):
        a = rnd.uniform(0, 6.28)
        d = rnd.uniform(0.3, 1.0) * r
        s = rnd.uniform(0.6, 1.0)
        vs = L.add_blob(bm, (0.05 * s, 0.04 * s, h * s), (cx + math.cos(a) * d, cy + math.sin(a) * d, cz + h * s * 0.3), mi)
        for v in vs:
            v.co.z = max(v.co.z, cz)


# ---------------------------------------------------------------- служебное
def bbox(objs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = -lo
    for ob in objs:
        for v in ob.data.vertices:
            w = ob.matrix_basis @ v.co   # matrix_world до обновления графа ещё единичная
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def prep_ink():
    """Контур-предпросмотр не должен отбрасывать тень: толстая оболочка (5 см) затеняла верх доски в рендере
    почти до чёрного (только в Blender; в игру не идёт). Материал создаётся заранее — L.ink_preview его подхватит."""
    ink = bpy.data.materials.get("FL_InkPreview") or bpy.data.materials.new("FL_InkPreview")
    ink.use_nodes = True
    ink.use_backface_culling_shadow = True
    return ink


def report(sc):
    """Треугольники (с фасками, без контура) и габарит — печать в лог запуска."""
    objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
    lo, hi = bbox(objs)
    print("TRIS", S.tri_count(sc, objs))
    print("BBOX", tuple(round(x, 3) for x in (hi - lo)), "LO", tuple(round(x, 3) for x in lo))


def clean_versions(concept_dir, keep):
    """Промежуточные рендеры/листы удаляем, оставляем версию keep."""
    for f in glob.glob(concept_dir + "/blender_v*_*.png") + glob.glob(concept_dir + "/cmp_v*.jpg"):
        base = os.path.basename(f)
        if not (base.startswith(f"blender_{keep}_") or base == f"cmp_{keep}.jpg"):
            os.remove(f)


# ---------------------------------------------------------------- роспись по материалу (запекается в атлас)
def _math(nt, op, a, b=None):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            nt.links.new(x, n.inputs[i])
    return n.outputs[0]


def cracks(m, lines, color=(0.22, 0.13, 0.08)):
    """Трещины/стыки досок тёмными линиями по координатам объекта (без отдельных тел — без лишнего контура).
    lines — [(ось вдоль: 'x'|'y', положение поперёк, ширина, от, до, волна)] в метрах."""
    nt = m.node_tree
    mul = next((n for n in nt.nodes if n.type == 'MIX_RGB' and n.blend_type == 'MULTIPLY'), None)
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    target = mul.inputs['Color1'] if mul else bs.inputs['Base Color']
    rgb = nt.nodes.new('ShaderNodeRGB')
    rgb.outputs[0].default_value = tuple(target.default_value)
    cur = rgb.outputs[0]
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    X, Y = sep.outputs[0], sep.outputs[1]
    for along, pos, w, a0, a1, wave in lines:
        A, B = (X, Y) if along == 'x' else (Y, X)
        off = _math(nt, 'MULTIPLY', _math(nt, 'SINE', _math(nt, 'MULTIPLY', A, 23.0)), wave)
        d = _math(nt, 'ABSOLUTE', _math(nt, 'SUBTRACT', _math(nt, 'SUBTRACT', B, pos), off))
        mask = _math(nt, 'LESS_THAN', d, w / 2)
        mask = _math(nt, 'MULTIPLY', mask, _math(nt, 'GREATER_THAN', A, a0))
        mask = _math(nt, 'MULTIPLY', mask, _math(nt, 'LESS_THAN', A, a1))
        mix = nt.nodes.new('ShaderNodeMixRGB')
        nt.links.new(mask, mix.inputs['Fac'])
        nt.links.new(cur, mix.inputs['Color1'])
        mix.inputs['Color2'].default_value = (*L.srgb(color), 1.0)
        cur = mix.outputs['Color']
    nt.links.new(cur, target)


def round_uv(ob, grain=0):
    """Развёртка круглой плиты: верх/низ — плоско (волокна вдоль grain), бок — по окружности (волокна вокруг)."""
    me = ob.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    for p in me.polygons:
        flat = abs(p.normal.z) > 0.6
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            if flat:
                uv[li].uv = (c.y, c.x) if grain == 0 else (c.x, c.y)
            else:
                r = math.hypot(c.x, c.y)
                a = math.atan2(c.y, c.x)
                if p.center.x < 0 and a < 0:
                    a += 2 * math.pi
                uv[li].uv = (a * r, c.z)


def patches(m, color, scale=9.0, level=0.55, z_grad=0.0, z_mid=0.0, side_only=True):
    """Пятна другого цвета (кора, мох, потёртость) шумом по координатам объекта — без отдельных тел.
    z_grad > 0 — пятна гуще ниже z_mid (кора внизу бревна); side_only — не на верхних гранях."""
    nt = m.node_tree
    mul = next((n for n in nt.nodes if n.type == 'MIX_RGB' and n.blend_type == 'MULTIPLY'), None)
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    target = mul.inputs['Color1'] if mul else bs.inputs['Base Color']
    src = target.links[0].from_socket if target.is_linked else None
    if src is None:
        rgb = nt.nodes.new('ShaderNodeRGB')
        rgb.outputs[0].default_value = tuple(target.default_value)
        src = rgb.outputs[0]
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    v = nz.outputs['Fac']
    if z_grad:
        v = _math(nt, 'ADD', v, _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', z_mid, sep.outputs[2]), z_grad))
    mask = _math(nt, 'GREATER_THAN', v, level)
    if side_only:
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        sn = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(geo.outputs['Normal'], sn.inputs[0])
        mask = _math(nt, 'MULTIPLY', mask, _math(nt, 'LESS_THAN', sn.outputs[2], 0.6))
    mix = nt.nodes.new('ShaderNodeMixRGB')
    nt.links.new(mask, mix.inputs['Fac'])
    nt.links.new(src, mix.inputs['Color1'])
    mix.inputs['Color2'].default_value = (*L.srgb(color), 1.0)
    nt.links.new(mix.outputs['Color'], target)
