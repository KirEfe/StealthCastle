"""Общие детали для столов старого дома (house_table, house_herb_table, house_workbench, house_writing_desk).

Тёсаный брус с неровными гранями и торцами, ноги с расширением к низу, столешница из толстых плах с настоящими
щелями, царги и проножки (одной функцией table_base по словарю P предмета), мелочь на столешницу: раскрытая книга,
свеча на блюдце, миска, свиток с печатью, стопка листов, чернильница с пером, ступка с пестиком, глиняные бутылки,
пучки трав, рулоны ткани, киянка, рубанок, пила, стружка, тиски. Пятна чернил — роспись по материалу плахи.
furn_lib / furn_shapes не трогаем — всё своё здесь.
"""
import glob
import math
import os
import random

import bmesh
import bpy
from mathutils import Vector

import furn_lib as L
import furn_shapes as S


# ---------------------------------------------------------------- материалы
def wood(name, color, mix=0.6, tex="T_wood_beam.jpg"):
    """Дерево: тон — цветом, текстура даёт только волокна."""
    return L.material(name, color, tex=tex, tex_mix=mix)


# ---------------------------------------------------------------- брус
def _warp_fn(axis, seed, lump, bend, end_rough, flare, sag_dir):
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(8)]
    a, b = [i for i in range(3) if i != axis]

    def warp(co, s):
        u = co[axis] / s[axis]                      # −0.5..0.5 вдоль бруса
        sa = 1 if co[a] > 0 else -1
        sb = 1 if co[b] > 0 else -1
        if flare:                                   # низ (u = −0.5) шире: нога «садится» на пол
            f = flare * max(0.0, 0.5 - u) ** 2.4
            co[a] += sa * f
            co[b] += sb * f
        if lump:                                    # тёсаные грани: пологие бугры
            co[a] += sa * lump * math.sin(u * 7.3 + ph[0] + sb) * (0.6 + 0.4 * math.sin(u * 3.1 + ph[1]))
            co[b] += sb * lump * math.sin(u * 6.1 + ph[2] + sa) * (0.6 + 0.4 * math.sin(u * 4.3 + ph[3]))
        if end_rough and abs(u) > 0.499:            # неровный торец (сколы)
            su = 1 if u > 0 else -1
            co[axis] += su * end_rough * (0.5 + 0.5 * math.sin(co[a] * 37 + ph[4] + su * 2) * math.cos(co[b] * 23 + ph[5]))
        if bend:
            co[sag_dir] += bend * (1 - (2 * u) ** 2)
        return co
    return warp


def beam(col, name, size, loc, mat, axis=0, seed=0, lump=0.004, bend=0.0, end_rough=0.0, flare=0.0, cuts=None,
         bevel=0.01, rot=(0, 0, 0), sag_dir=2, uv_off=None):
    """Брус/доска size (X, Y, Z) с волокнами вдоль axis: неровные грани lump, прогиб bend (по оси sag_dir),
    сколы торцов end_rough, расширение низа flare (для ног, axis = 2)."""
    if cuts is None:
        cuts = [1, 1, 1]
        cuts[axis] = 6
    ob = L.board(col, name, size, loc, mat, cuts=tuple(cuts), warp=_warp_fn(axis, seed, lump, bend, end_rough, flare, sag_dir), rot=rot)
    rnd = random.Random(seed + 99)
    L.box_uv(ob, grain=axis, offset=uv_off if uv_off is not None else (rnd.random(), rnd.random()))
    if bevel:
        L.bevel(ob, bevel, 1)
    return ob


def table_base(col, P, m_top, m_leg, m_peg, seed=0, m_rail=None):
    """Каркас стола по P: плахи столешницы вдоль X с щелями, четыре ноги с расширением к низу, царги, проножки, нагели.
    Ключи P: W, D, top_t, Z, planks, gap, [plank_w], leg, leg_x, leg_y, flare, apron_h, apron_t, apron_in, aprons ("FBLR"),
    rails [(вид 'side'|'mid'|'front'|'back', z центра, высота, толщина)], pegs.
    Возвращает словарь списков объектов: top, legs, aprons, rails, pegs."""
    rnd = random.Random(seed)
    m_rail = m_rail or m_leg
    W, D, T, Z = P['W'], P['D'], P['top_t'], P['Z']
    zt0 = Z - T
    n, gap = P['planks'], P['gap']
    widths = P.get('plank_w') or [1.0] * n
    avail = D - (n - 1) * gap
    out = {'top': [], 'legs': [], 'aprons': [], 'rails': [], 'pegs': [], 'core': []}
    # Спрятанное ядро столешницы — ему толстый контур (Frame): по силуэту кайма есть, а в щелях между плахами
    # чёрных полос нет (плахи сами — тонкий контур). Ядро утоплено внутрь плах на core_in (x, y, z).
    ci = P.get('core_in', (0.035, 0.03, 0.02))
    out['core'].append(L.board(col, "Core", (W - 2 * ci[0], D - 2 * ci[1], T - 2 * ci[2]), (0, 0, zt0 + T / 2), m_top))
    L.box_uv(out['core'][0], grain=0)
    y = -D / 2
    for k in range(n):
        pw = avail * widths[k] / sum(widths)
        cy = y + pw / 2
        y += pw + gap
        lj, zj = P.get('len_jit', 0.03), P.get('top_jit', 0.004)
        out['top'].append(beam(col, f"Top_{k}", (W + rnd.uniform(-lj, lj), pw, T),
                               (rnd.uniform(-lj, lj) * 0.4, cy, zt0 + T / 2 + rnd.uniform(-zj, zj)), m_top, axis=0,
                               seed=seed * 10 + k, lump=P.get('top_lump', 0.004), bend=rnd.uniform(-0.004, 0.004),
                               end_rough=P.get('end_rough', 0.015), cuts=P.get('top_cuts', (8, 2, 1)), bevel=P.get('top_bevel', 0.012), uv_off=(0.0, 0.0)))
    lw = P['leg']
    lx, ly = P['leg_x'], P['leg_y']
    lh = zt0 + 0.005
    for sx in (-1, 1):
        for sy in (-1, 1):
            nm = f"Leg_{'L' if sx < 0 else 'R'}{'F' if sy < 0 else 'B'}"
            out['legs'].append(beam(col, nm, (lw, lw, lh), (sx * lx, sy * ly, lh / 2), m_leg, axis=2, seed=seed * 10 + 50 + sx + 2 * sy,
                                    lump=P.get('leg_lump', 0.006), flare=P.get('flare', 0.03), cuts=P.get('leg_cuts', (0, 0, 5)), bevel=0.012))
    ah, at, ain = P['apron_h'], P['apron_t'], P.get('apron_in', 0.012)
    za = zt0 - ah / 2 + 0.003
    for side in P.get('aprons', "FBLR"):
        if side in "FB":
            sy = -1 if side == "F" else 1
            size, loc, ax = (2 * lx, at, ah), (0, sy * (ly + lw / 2 - ain - at / 2), za), 0
        else:
            sx = -1 if side == "L" else 1
            size, loc, ax = (at, 2 * ly, ah), (sx * (lx + lw / 2 - ain - at / 2), 0, za), 1
        out['aprons'].append(beam(col, f"Apron_{side}", size, loc, m_top, axis=ax, seed=seed * 10 + 70 + len(out['aprons']),
                                  lump=0.003, bevel=0.008))
    for i, (kind, z, h, t) in enumerate(P.get('rails', ())):
        if kind == 'side':
            for sx in (-1, 1):
                out['rails'].append(beam(col, f"Rail_S{i}{'L' if sx < 0 else 'R'}", (t, 2 * ly + lw + 0.03, h), (sx * lx, 0, z), m_rail,
                                         axis=1, seed=seed * 10 + 80 + i * 3 + sx, lump=0.005, end_rough=0.01, bevel=0.008))
        elif kind == 'mid':
            out['rails'].append(beam(col, f"Rail_M{i}", (2 * lx, t, h), (0, 0, z), m_rail, axis=0, seed=seed * 10 + 90 + i,
                                     lump=0.005, bend=-0.006, bevel=0.008))
        else:
            sy = -1 if kind == 'front' else 1
            out['rails'].append(beam(col, f"Rail_{kind[0].upper()}{i}", (2 * lx + lw + 0.03, t, h), (0, sy * ly, z), m_rail, axis=0,
                                     seed=seed * 10 + 95 + i, lump=0.005, end_rough=0.01, bend=-0.006, bevel=0.008))
    if P.get('pegs', True):
        bm = bmesh.new()
        for sx in (-1, 1):
            for sy in (-1, 1):
                fx = sx * (lx + lw / 2 + 0.004)
                fy = sy * (ly + lw / 2 + 0.004)
                L.add_cube(bm, (0.026, 0.014, 0.055), (sx * lx + sx * rnd.uniform(-0.01, 0.01), fy, za), 0)   # нагель царги
                L.add_cube(bm, (0.014, 0.026, 0.05), (fx, sy * ly, za - 0.01), 0)
        out['pegs'].append(L.new_object(col, "Pegs", bm, [m_peg]))
    return out


# ---------------------------------------------------------------- служебное
def apply_mods(sc):
    """Фаски (Bevel) — в сетку до finish (как у мебели)."""
    with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
        dg = bpy.context.evaluated_depsgraph_get()
        objs = [o for o in sc.collection.all_objects if o.type == 'MESH' and o.modifiers]
        new = [bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg) for o in objs]
    for o, me in zip(objs, new):
        o.modifiers.clear()
        o.data = me


def bbox(objs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = -lo
    for ob in objs:
        for c in ob.bound_box:
            w = ob.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def report(sc):
    """Треугольники и габарит — печать в лог запуска (считать до L.finish: без контура-предпросмотра)."""
    objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
    lo, hi = bbox(objs)
    print("TRIS", S.tri_count(sc, objs))
    for o in objs:
        k = S.tri_count(sc, [o])
        if k > 400:
            print("  tris", o.name, k)
    print("BBOX", tuple(round(x, 3) for x in (hi - lo)), "LO", tuple(round(x, 3) for x in lo), "HI", tuple(round(x, 3) for x in hi))


def clean_versions(concept_dir, keep):
    """Промежуточные рендеры/листы удаляем, оставляем версию keep."""
    for f in glob.glob(concept_dir + "/blender_v*_*.png") + glob.glob(concept_dir + "/cmp_v*.jpg"):
        base = os.path.basename(f)
        if not (base.startswith(f"blender_{keep}_") or base == f"cmp_{keep}.jpg"):
            os.remove(f)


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


def stains(planks, spots, color=(0.08, 0.07, 0.08), prefix="Stain"):
    """Чернильные пятна на плахах столешницы — роспись по развёртке (у плах table_base uv = (локальный y, локальный x)).
    spots — [(x, y, r)] в мировых метрах; пятно — пара кругов с «языком». Каждой плахе — своя копия материала."""
    for ob in planks:
        base = ob.data.materials[0]
        m = base.copy()
        m.name = f"{prefix}_{ob.name}"
        ob.data.materials[0] = m
        nt = m.node_tree
        mul = next((n for n in nt.nodes if n.type == 'MIX_RGB' and n.blend_type == 'MULTIPLY'), None)
        bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        target = mul.inputs['Color1'] if mul else bs.inputs['Base Color']
        rgb = nt.nodes.new('ShaderNodeRGB')
        rgb.outputs[0].default_value = tuple(target.default_value)
        uvn = nt.nodes.new('ShaderNodeUVMap')
        uvn.uv_map = "UVMap"
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(uvn.outputs['UV'], sep.inputs[0])
        U, V = sep.outputs[0], sep.outputs[1]          # U = y, V = x (локальные)
        cx, cy = ob.location.x, ob.location.y
        mask = None
        for (x, y, r) in spots:
            for (dx, dy, k) in ((0, 0, 1.0), (r * 0.9, r * 0.5, 0.5), (-r * 0.6, -r * 0.7, 0.4)):
                du = _math(nt, 'SUBTRACT', U, y + dy - cy)
                dv = _math(nt, 'SUBTRACT', V, x + dx - cx)
                d = _math(nt, 'ADD', _math(nt, 'MULTIPLY', du, du), _math(nt, 'MULTIPLY', dv, dv))
                c = _math(nt, 'LESS_THAN', d, (r * k) ** 2)
                mask = c if mask is None else _math(nt, 'MAXIMUM', mask, c)
        geo = nt.nodes.new('ShaderNodeNewGeometry')            # только верхние грани: на боках развёртка другая
        sn = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(geo.outputs['Normal'], sn.inputs[0])
        mask = _math(nt, 'MULTIPLY', mask, _math(nt, 'GREATER_THAN', sn.outputs[2], 0.6))
        mix = nt.nodes.new('ShaderNodeMixRGB')
        nt.links.new(mask, mix.inputs['Fac'])
        nt.links.new(rgb.outputs[0], mix.inputs['Color1'])
        mix.inputs['Color2'].default_value = (*L.srgb(color), 1.0)
        nt.links.new(mix.outputs['Color'], target)


def lines_paint(m, rows, x0, x1, y0, y1, color=(0.40, 0.33, 0.27), step=0.018, width=0.004):
    """Строчки текста на странице (по развёртке box_uv: u, v — метры) — полосы в прямоугольнике."""
    nt = m.node_tree
    mul = next((n for n in nt.nodes if n.type == 'MIX_RGB' and n.blend_type == 'MULTIPLY'), None)
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    target = mul.inputs['Color1'] if mul else bs.inputs['Base Color']
    rgb = nt.nodes.new('ShaderNodeRGB')
    rgb.outputs[0].default_value = tuple(target.default_value)
    uvn = nt.nodes.new('ShaderNodeUVMap')
    uvn.uv_map = "UVMap"
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(uvn.outputs['UV'], sep.inputs[0])
    U, V = sep.outputs[0], sep.outputs[1]
    stripe = _math(nt, 'LESS_THAN', _math(nt, 'FRACT', _math(nt, 'DIVIDE', V, step)), width / step)
    box = _math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY', _math(nt, 'GREATER_THAN', U, x0), _math(nt, 'LESS_THAN', U, x1)),
                _math(nt, 'MULTIPLY', _math(nt, 'GREATER_THAN', V, y0), _math(nt, 'LESS_THAN', V, y1)))
    mix = nt.nodes.new('ShaderNodeMixRGB')
    nt.links.new(_math(nt, 'MULTIPLY', stripe, box), mix.inputs['Fac'])
    nt.links.new(rgb.outputs[0], mix.inputs['Color1'])
    mix.inputs['Color2'].default_value = (*L.srgb(color), 1.0)
    nt.links.new(mix.outputs['Color'], target)


# ---------------------------------------------------------------- мелочь (всё пишет в общий bmesh)
def grid_box(bm, size, cuts=(0, 0, 0), warp=None, mi=0, matrix=None):
    """Коробка с разрезами и изгибом warp(co, size) → co (страницы книги, лист бумаги), потом matrix."""
    t = bmesh.new()
    L.add_cube(t, size, (0, 0, 0), mi)
    for axis, n in enumerate(cuts):
        for i in range(1, n + 1):
            co = [0.0, 0.0, 0.0]
            co[axis] = -size[axis] / 2 + size[axis] * i / (n + 1)
            no = [0.0, 0.0, 0.0]
            no[axis] = 1.0
            bmesh.ops.bisect_plane(t, geom=t.verts[:] + t.edges[:] + t.faces[:], plane_co=co, plane_no=no)
    for v in t.verts:
        if warp:
            v.co = warp(v.co.copy(), size)
        if matrix is not None:
            v.co = matrix @ v.co
    me = bpy.data.meshes.new("_tmp_grid")
    t.to_mesh(me)
    t.free()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)


def open_book(bm, c, rz, w=0.36, d=0.25, thick=0.035, mi_cover=0, mi_page=1, mi_corner=None):
    """Раскрытая книга: обложка, два блока страниц с прогибом к корешку, уголки обложки."""
    m = L.rot_matrix(rz=rz, loc=c)
    L.add_cube(bm, (w + 0.03, d + 0.025, 0.012), (0, 0, 0.006), mi_cover, m)
    hw = w / 2 - 0.004
    for s in (-1, 1):
        def warp(co, size, s=s):
            u = (co.x * s + size[0] / 2) / size[0]       # 0 у корешка .. 1 у края
            if co.z > 0:
                co.z += 0.012 * math.sin(math.pi * min(u * 1.3, 1)) - 0.02 * (1 - u) ** 5
            return co
        grid_box(bm, (hw, d, thick), (5, 0, 0), warp, mi_page,
                 m @ L.rot_matrix(loc=(s * (hw / 2 + 0.004), 0, 0.012 + thick / 2)))
    if mi_corner is not None:
        for sx in (-1, 1):
            for sy in (-1, 1):
                L.add_cube(bm, (0.04, 0.04, 0.016), (sx * (w / 2 + 0.003), sy * (d / 2 + 0.001), 0.007), mi_corner, m)


def candle_dish(bm, rnd, c, r=0.03, h=0.08, mi_wax=0, mi_dish=1, mi_wick=2, dish_r=0.07):
    """Свеча с подтёками на плоском блюдце. Возвращает точку огня (кончик фитиля)."""
    x, y, z = c
    S.lathe(bm, [(dish_r * 0.75, 0), (dish_r, 0.008), (dish_r * 0.97, 0.016), (dish_r * 0.8, 0.012), (0, 0.01)], seg=14,
            center=(x, y, z), mi=mi_dish, close_bottom=True)
    L.add_cyl(bm, r * 1.05, r, h, (x, y, z + 0.01 + h / 2), seg=10, mi=mi_wax)
    for k in range(5):
        a = rnd.uniform(0, 6.28)
        ln = rnd.uniform(0.3, 0.8) * h
        cx, cy = x + math.cos(a) * r, y + math.sin(a) * r
        L.add_cyl(bm, 0.008, 0.008, ln, (cx, cy, z + 0.01 + h - ln / 2 - 0.004), seg=5, mi=mi_wax)
    L.add_blob(bm, (r * 3.2, r * 2.6, 0.014), (x + r * 0.6, y, z + 0.014), mi_wax, subdiv=1)
    L.add_cyl(bm, 0.003, 0.0025, 0.018, (x, y, z + 0.01 + h + 0.008), seg=5, mi=mi_wick)
    return (x, y, z + 0.01 + h + 0.018)


def bowl(bm, c, r, h, mi=0, seg=16, wall=0.014):
    """Миска с настоящей полостью."""
    S.lathe(bm, [(r * 0.55, 0), (r * 0.8, h * 0.12), (r * 0.97, h * 0.55), (r, h), (r - wall, h), (r - wall * 1.2, h * 0.55),
                 (r * 0.6, h * 0.25), (0, h * 0.2)], seg=seg, center=c, mi=mi, close_bottom=True)


def scroll(bm, c, rz, length, r, mi_paper=0, mi_seal=None, tilt=0.0, seg=10):
    """Свиток вдоль локального X (лежит на столе): рулон, утолщённые завитки на концах, сургучная печать с лентами."""
    m = L.rot_matrix(rz=rz, loc=c) @ L.rot_matrix(rx=tilt)
    rot = L.rot_matrix(ry=math.pi / 2)
    L.add_cyl(bm, r, r, length, (0, 0, 0), seg=seg, mi=mi_paper, matrix=m @ L.rot_matrix(loc=(0, 0, r)) @ rot)
    for s in (-1, 1):
        L.add_cyl(bm, r * 1.18, r * 1.18, 0.045, (0, 0, 0), seg=seg, mi=mi_paper,
                  matrix=m @ L.rot_matrix(loc=(s * (length / 2 - 0.02), 0, r * 1.18)) @ rot)
    if mi_seal is not None:
        a = math.radians(-55)          # печать на передне-верхнем боку рулона
        py, pz = math.sin(a) * r * 1.05, r + math.cos(a) * r * 1.05
        L.add_cyl(bm, r * 0.62, r * 0.66, 0.012, (0, 0, 0), seg=10, mi=mi_seal, matrix=m @ L.rot_matrix(rx=a, loc=(0.03, py, pz)))
        for k, dx in enumerate((0.01, 0.045)):
            L.add_cube(bm, (0.016, 0.004, r * 1.6), (0, 0, 0), mi_seal,
                       m @ L.rot_matrix(rx=math.radians(10), ry=math.radians(12 - 24 * k), loc=(dx, -r * 1.02, r * 0.5)))


def paper_stack(bm, rnd, c, rz, w=0.2, d=0.15, n=4, mi=0, spread=10.0, step=0.004, sag=0.0):
    """Стопка листов вразброс; sag > 0 — края листов чуть загнуты вверх."""
    for k in range(n):
        m = L.rot_matrix(rz=rz + math.radians(rnd.uniform(-spread, spread)),
                         loc=(c[0] + rnd.uniform(-0.012, 0.012), c[1] + rnd.uniform(-0.012, 0.012), c[2] + step * (k + 0.5)))
        if sag:
            def warp(co, size):
                co.z += sag * ((2 * co.x / size[0]) ** 2) * (1 if co.x > 0 else 0.4)
                return co
            grid_box(bm, (w, d, 0.003), (2, 0, 0), warp, mi, m)
        else:
            L.add_cube(bm, (w, d, 0.003), (0, 0, 0), mi, m)


def inkpot(bm, c, mi_glass=0, mi_feather=1, r=0.05, quill_dir=(0.35, 0.25), quill_len=0.36):
    """Пузатая чернильница с горлышком и гусиное перо, воткнутое под углом."""
    x, y, z = c
    S.lathe(bm, [(r * 0.75, 0), (r, r * 0.25), (r * 1.05, r * 0.8), (r * 0.8, r * 1.25), (r * 0.45, r * 1.35), (r * 0.45, r * 1.6),
                 (r * 0.55, r * 1.65), (0, r * 1.62)], seg=12, center=c, mi=mi_glass, close_bottom=True)
    d = Vector((quill_dir[0], quill_dir[1], 1.0)).normalized()
    base = Vector((x, y, z + r * 1.1))
    tip = base + d * quill_len
    S.tube(bm, [base, base.lerp(tip, 0.5), tip], lambda u: 0.004 * (1 - 0.5 * u), sides=5, mi=mi_feather)
    # опахало: сплюснутая капля вдоль верхней части стержня
    side = d.cross(Vector((0, 0, 1))).normalized()
    nrm = side.cross(d).normalized()
    fl = quill_len * 0.6
    vs = L.add_blob(bm, (0.035, 0.008, fl), (0, 0, 0), mi_feather, subdiv=2)
    from mathutils import Matrix
    R = Matrix((side, nrm, d)).transposed()
    mid = base + d * (quill_len - fl / 2 - 0.01)
    for v in vs:
        t = (v.co.z + fl / 2) / fl
        v.co.x += 0.008 * math.sin(math.pi * t)            # лёгкий изгиб опахала
        v.co = R @ v.co + mid


def mortar(bm, rnd, c, r=0.13, h=0.13, mi_stone=0, mi_herb=1, pestle_len=0.3, pestle_dir=(0.45, 0.3)):
    """Каменная ступка (толстые стенки, полость), пестик под углом, веточки трав внутри."""
    x, y, z = c
    S.lathe(bm, [(r * 0.62, 0), (r * 0.72, 0.012), (r * 0.66, 0.03), (r * 0.9, h * 0.55), (r, h * 0.92), (r * 0.98, h),
                 (r * 0.78, h), (r * 0.68, h * 0.6), (r * 0.4, h * 0.38), (0, h * 0.34)], seg=16, center=c, mi=mi_stone, close_bottom=True)
    d = Vector((pestle_dir[0], pestle_dir[1], 1.0)).normalized()
    p0 = Vector((x - d.x * 0.03, y - d.y * 0.03, z + h * 0.4))
    p1 = p0 + d * pestle_len
    S.tube(bm, [p0, p0.lerp(p1, 0.5), p1], lambda u: 0.034 - 0.008 * u, sides=10, mi=mi_stone)
    for k in range(6):
        a = rnd.uniform(0, 6.28)
        L.add_blob(bm, (0.07, 0.022, 0.014), (x + math.cos(a) * r * 0.4, y + math.sin(a) * r * 0.4, z + h * 0.82), mi_herb,
                   matrix=L.rot_matrix(rz=a + rnd.uniform(-0.5, 0.5), ry=rnd.uniform(-0.6, -0.2)), subdiv=0)


def clay_bottle(bm, c, r=0.05, h=0.16, mi_clay=0, mi_cork=1, belly=0.55, neck=0.32):
    """Глиняная бутылка: пузо (belly — доля высоты, где оно шире всего), горлышко, пробка."""
    x, y, z = c
    S.lathe(bm, [(r * 0.75, 0), (r * 0.95, h * 0.06), (r, h * belly), (r * 0.8, h * (belly + 0.2)), (r * neck, h * 0.86), (r * neck, h * 0.95),
                 (r * neck * 1.25, h), (0, h)], seg=12, center=c, mi=mi_clay, close_bottom=True)
    L.add_cyl(bm, r * neck * 0.95, r * neck * 1.1, h * 0.16, (x, y, z + h + h * 0.04), seg=8, mi=mi_cork)


def herb_bundle(bm, rnd, c, rz, length=0.4, mi_leaf=0, mi_stem=1, mi_string=2, leaf=(0.075, 0.026), stems=6, per=5, fan=0.45,
                tie=0.12, rs=0.016):
    """Пучок трав лежит на столе (локальная ось X): короткие стебли пучком, перевязка, густой веер листьев к концу."""
    m = L.rot_matrix(rz=rz, loc=c)
    L.add_cyl(bm, rs, rs * 0.85, length * 0.3, (0, 0, 0), seg=7, mi=mi_stem, matrix=m @ L.rot_matrix(ry=math.pi / 2, loc=(length * 0.15, 0, rs)))
    L.add_torus(bm, rs * 1.2, 0.006, (0, 0, 0), seg=9, ring=4, mi=mi_string,
                matrix=m @ L.rot_matrix(ry=math.pi / 2, loc=(length * tie, 0, rs)))
    for k in range(stems):
        a = (k / (stems - 1) - 0.5) * fan
        for j in range(per):
            t = 0.3 + 0.7 * (j + rnd.uniform(0.2, 0.8)) / per
            px = math.cos(a) * length * t
            py = math.sin(a) * length * t + rnd.uniform(-0.008, 0.008)
            pz = rs * 1.4 * (1.2 - t) + 0.006 + 0.01 * ((k + j) % 2)
            s = 1.05 - 0.35 * t
            L.add_blob(bm, (leaf[0] * s, leaf[1] * s, 0.012), (0, 0, 0), mi_leaf, subdiv=0,
                       matrix=m @ L.rot_matrix(rz=a + rnd.uniform(-0.7, 0.7), ry=rnd.uniform(-0.2, 0.2), loc=(px, py, max(pz, 0.007))))


def cloth_roll(bm, c, rz, r=0.05, w=0.14, mi=0, tail=None, tail_w=None):
    """Рулон ткани/бинта вдоль локального X; tail — точки свисающего конца (мир), ширина tail_w."""
    m = L.rot_matrix(rz=rz, loc=c)
    L.add_cyl(bm, r, r, w, (0, 0, 0), seg=14, mi=mi, matrix=m @ L.rot_matrix(ry=math.pi / 2, loc=(0, 0, r)))
    if tail:
        side = (m.to_3x3() @ Vector((1, 0, 0))).normalized()
        S.ribbon(bm, S.spline(tail, 0.05), side, tail_w or w * 0.9, 0.004, nw=2, mi=mi,
                 offset_fn=lambda u, s: Vector((0, 0, 0.004 * math.sin(s * 9 + u * 7))))


def mallet(bm, c, rz, mi_head=0, mi_handle=1, head=(0.17, 0.1, 0.1), handle=0.26):
    """Киянка лежит на столе: брусок-боёк (скруглённый) поперёк ручки, ручка к −X локально."""
    m = L.rot_matrix(rz=rz, loc=c)
    hz = head[2] / 2
    S.pillow(bm, (head[1], head[0], head[2]), (0, 0, 0), e_side=0.3, e_top=0.3, nu=12, nv=6, mi=mi_head, matrix=m @ L.rot_matrix(loc=(0, 0, hz)))
    p0 = m @ Vector((-head[1] * 0.3, 0, hz))
    p1 = m @ Vector((-head[1] * 0.3 - handle, 0.0, 0.018))
    S.tube(bm, [p0, p0.lerp(p1, 0.5), p1], lambda u: 0.019 + 0.003 * u, sides=8, mi=mi_handle)


def hand_plane(bm, c, rz, mi_wood=0, mi_iron=1, length=0.3, blade_h=0.17):
    """Рубанок: колодка, передняя шишка-рукоять, задняя ручка, торчащая железка с горбылём."""
    m = L.rot_matrix(rz=rz, loc=c)
    S.pillow(bm, (length, 0.085, 0.075), (0, 0, 0), e_side=0.15, e_top=0.25, nu=12, nv=6, mi=mi_wood, matrix=m @ L.rot_matrix(loc=(0, 0, 0.0375)))
    L.add_cyl(bm, 0.012, 0.014, 0.05, (0, 0, 0), seg=8, mi=mi_wood, matrix=m @ L.rot_matrix(loc=(-length * 0.34, 0, 0.1)))
    L.add_blob(bm, (0.045, 0.045, 0.04), (0, 0, 0), mi_wood, matrix=m @ L.rot_matrix(loc=(-length * 0.34, 0, 0.13)), subdiv=1)
    # задняя ручка: наклонный брусок с завитком
    L.add_cube(bm, (0.04, 0.03, 0.1), (0, 0, 0), mi_wood, m @ L.rot_matrix(ry=math.radians(-25), loc=(length * 0.28, 0, 0.11)))
    L.add_cube(bm, (0.07, 0.03, 0.03), (0, 0, 0), mi_wood, m @ L.rot_matrix(ry=math.radians(-10), loc=(length * 0.32, 0, 0.155)))
    # железка: два тёмных клина под углом
    for k, (tx, th) in enumerate(((0.0, 0.012), (0.018, 0.016))):
        L.add_cube(bm, (th, 0.055 - 0.008 * k, blade_h), (0, 0, 0), mi_iron,
                   m @ L.rot_matrix(ry=math.radians(-30), loc=(-0.02 + tx, 0, 0.06 + blade_h * 0.42)))


def saw(bm, c, rz, mi_iron=0, mi_handle=1, length=0.48, w0=0.08, w1=0.12, teeth=18):
    """Ножовка лежит на столе: трапеция-полотно с зубьями по нижнему краю (локально −Y), рукоять с прорезью."""
    m = L.rot_matrix(rz=rz, loc=c)
    t = 0.005
    # полотно: трапеция в плоскости XY (x от −length/2 к +length/2, узкий конец к −X)
    pts = [(-length / 2, -w0 / 2), (length / 2, -w1 / 2), (length / 2, w1 / 2), (-length / 2, w0 / 2 - 0.01)]
    bot = [bm.verts.new(m @ Vector((x, y, 0.002))) for x, y in pts]
    top = [bm.verts.new(m @ Vector((x, y, 0.002 + t))) for x, y in pts]
    fs = [bm.faces.new(list(reversed(bot))), bm.faces.new(top)]
    for i in range(4):
        j = (i + 1) % 4
        fs.append(bm.faces.new((bot[i], bot[j], top[j], top[i])))
    for f in fs:
        f.material_index = mi_iron
    for k in range(teeth):
        x0 = -length / 2 + length * k / teeth
        x1 = x0 + length / teeth
        yb = -(w0 + (w1 - w0) * ((x0 + x1) / 2 + length / 2) / length) / 2
        tri = [Vector((x0, yb, 0)), Vector((x1, yb, 0)), Vector((x1 - 0.004, yb - 0.016, 0))]
        a = [bm.verts.new(m @ (p + Vector((0, 0, 0.002)))) for p in tri]
        b = [bm.verts.new(m @ (p + Vector((0, 0, 0.002 + t)))) for p in tri]
        ff = [bm.faces.new(list(reversed(a))), bm.faces.new(b)]
        for i in range(3):
            j = (i + 1) % 3
            ff.append(bm.faces.new((a[i], a[j], b[j], b[i])))
        for f in ff:
            f.material_index = mi_iron
    # рукоять: рамка вокруг прорези
    hx = length / 2 + 0.06
    for size, loc in (((0.13, 0.03, 0.028), (hx, -0.055, 0.014)), ((0.13, 0.03, 0.028), (hx, 0.055, 0.014)),
                      ((0.03, 0.14, 0.028), (hx + 0.05, 0, 0.014)), ((0.035, 0.14, 0.028), (hx - 0.05, 0, 0.014))):
        L.add_cube(bm, size, (0, 0, 0), mi_handle, m @ L.rot_matrix(loc=loc))


def shavings(bm, rnd, area, z, n=8, mi=0, width=0.03, R=(0.03, 0.045)):
    """Стружка: закрученная лента (спираль) лежит на боку, разбросана по прямоугольнику area = (x0, x1, y0, y1).
    Лентой, а не трубкой: у тонкой трубки контур съедал всю светлую стружку."""
    for _ in range(n):
        x = rnd.uniform(area[0], area[1])
        y = rnd.uniform(area[2], area[3])
        r0 = rnd.uniform(*R)
        turn = rnd.uniform(1.3, 1.8) * math.pi
        m = L.rot_matrix(rz=rnd.uniform(0, 6.28), loc=(x, y, z))
        pts = []
        for i in range(10):
            t = i / 9
            a = -math.pi / 2 + turn * t
            r = r0 * (1 - 0.4 * t)
            pts.append(m @ Vector((math.cos(a) * r, 0.0, r0 + math.sin(a) * r)))
        side = m.to_3x3() @ Vector((0, 1, 0))
        w = width * rnd.uniform(0.8, 1.2)
        S.ribbon(bm, pts, side, w, 0.003, nw=1, mi=mi, offset_fn=lambda u, s, w=w: Vector((0, 0, 0)) + side * (u * w * 0.6))


def vise(bm, c, mi_iron=0, mi_handle=1, jaw=(0.2, 0.07, 0.26), handle=0.34):
    """Передние тиски: железная губка (c — центр её задней грани у кромки стола), винт с бобышкой, вороток вниз."""
    x, y, z = c
    jy = y - jaw[1] / 2
    S.pillow(bm, jaw, (x, jy, z), e_side=0.2, e_top=0.2, nu=12, nv=8, mi=mi_iron)
    L.add_cyl(bm, 0.055, 0.055, 0.05, (0, 0, 0), seg=14, mi=mi_iron, matrix=L.rot_matrix(rx=math.pi / 2, loc=(x, jy - jaw[1] / 2 - 0.02, z - 0.04)))
    L.add_cyl(bm, 0.045, 0.04, 0.07, (0, 0, 0), seg=14, mi=mi_iron, matrix=L.rot_matrix(rx=math.pi / 2, loc=(x, jy - jaw[1] / 2 - 0.075, z - 0.04)))
    hy = jy - jaw[1] / 2 - 0.085
    L.add_cyl(bm, 0.025, 0.025, 0.06, (x, hy, z + 0.005), seg=8, mi=mi_handle)
    L.add_cyl(bm, 0.015, 0.015, handle, (x, hy, z - 0.04 - handle / 2 + 0.06), seg=8, mi=mi_handle)
    L.add_blob(bm, (0.04, 0.04, 0.04), (x, hy, z + 0.045), mi_handle)
    L.add_cyl(bm, 0.028, 0.025, 0.05, (x, hy, z - 0.04 - handle + 0.06), seg=10, mi=mi_handle)


def prism_x(bm, pts_yz, x0, x1, mi=0):
    """Боковина по профилю (Y, Z) толщиной x0..x1 (вогнутый профиль — торцы триангулируются). Развёртка: торцы (y, z)."""
    uvl = S.uv_layer(bm)
    a = [bm.verts.new((x0, y, z)) for y, z in pts_yz]
    b = [bm.verts.new((x1, y, z)) for y, z in pts_yz]
    caps = [bm.faces.new(list(reversed(a))), bm.faces.new(b)]
    faces = list(caps)
    n = len(pts_yz)
    acc = 0.0
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((a[i], a[j], b[j], b[i]))
        seg = (Vector(pts_yz[j]) - Vector(pts_yz[i])).length
        for lp, uv in zip(f.loops, ((acc, x0), (acc + seg, x0), (acc + seg, x1), (acc, x1))):
            lp[uvl].uv = uv
        acc += seg
        faces.append(f)
    for f in caps:
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.z, lp.vert.co.y)
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    bmesh.ops.triangulate(bm, faces=caps, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    return faces
