"""Общие детали плетёного и кованого двора (корзина с травами, котёл, соломенный улей) — дополняют furn_lib, его не меняют.

Текстуры, нарисованные кодом (numpy → PNG в ArtSource/Generated/Props/_nature_tex/, бесшовные тайлы):
  weave_tex  — корзинное плетение: широкие горизонтальные ленты через вертикальные стойки (над/под);
  straw_tex  — жгут соломы: волокна вдоль жгута и поперечные обмотки-стежки;
  rune_tex   — пояс рун: процарапанные знаки на железе;
  comb_tex   — соты: шестиугольные ячейки.
tex_material — материал по такой текстуре (масштаб развёртки, оттенок); patches — пятна (ржавчина, мох) шумом поверх цвета.
woven_shell — тело вращения рядами плетения: развёртка совпадает с рядами текстуры, каждый ряд чуть выпуклый.
rope        — витая верёвка/жгут из нескольких прядей по кривой (ручка, кромка корзины).
leaf / sprig — лист с лопастями и веточка трав; flower — цветок-звёздочка.
Все функции геометрии пишут в общий bmesh и возвращают вершины.
"""
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import furn_lib as L
import furn_shapes as S

NATURE_TEX = L.ROOT + "/ArtSource/Generated/Props/_nature_tex/"


# ---------------------------------------------------------------- текстуры
def _save(name, rgb):
    """rgb — массив H×W×3 (sRGB 0..1, строка 0 — верх) → PNG в _nature_tex/; возвращает путь."""
    h, w, _ = rgb.shape
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = np.clip(rgb[::-1], 0, 1)
    img = bpy.data.images.get(name) or bpy.data.images.new(name, w, h)
    if tuple(img.size) != (w, h):
        img.scale(w, h)
    img.pixels.foreach_set(px.ravel())
    os.makedirs(NATURE_TEX, exist_ok=True)
    img.filepath_raw = NATURE_TEX + name + ".png"
    img.file_format = 'PNG'
    img.save()
    return img.filepath_raw


def _grid(size):
    ys, xs = np.mgrid[0:size, 0:size].astype(np.float32)
    return (xs + 0.5) / size, (ys + 0.5) / size


def _lerp(a, b, t):
    a, b = np.asarray(a, np.float32), np.asarray(b, np.float32)
    return a + (b - a) * t[..., None]


def _streaks(u, v, freq, seed, along='u'):
    """Волокна: полосы вдоль оси along (тонкие линии разной яркости), −1..1. Бесшовно по тайлу."""
    rnd = np.random.RandomState(seed)
    x = v if along == 'u' else u
    out = np.zeros_like(u)
    for k, a in ((freq, 0.5), (freq * 2.3, 0.3), (freq * 5.1, 0.2)):
        k = int(k)
        ph = rnd.uniform(0, 2 * np.pi, 3)
        out += a * np.sin(2 * np.pi * k * x + ph[0] + 0.8 * np.sin(2 * np.pi * (u if along == 'u' else v) + ph[1]))
    return out


def weave_tex(name, size=512, cols=4, rows=4, strand=(0.70, 0.54, 0.33), stake=(0.62, 0.46, 0.27), gap=(0.20, 0.13, 0.07),
              strand_gap=0.07, stake_w=0.34, seed=1):
    """Корзинное плетение: тайл cols стоек × rows лент. Лента идёт над стойкой, если (стойка + ряд) чётно, иначе под ней;
    между стойками лента плавно ныряет (темнее там, где уходит вниз). Кромки лент и стоек темнее (объём)."""
    u, v = _grid(size)
    rnd = np.random.RandomState(seed)
    U, V = u * cols, v * rows
    cu, fu = np.floor(U), U - np.floor(U)
    rv, fv = np.floor(V), V - np.floor(V)
    # высота ленты по u: +1 над стойкой, −1 под — косинусом между центрами стоек
    over_here = ((cu + rv) % 2 == 0)
    sgn_c = np.where(over_here, 1.0, -1.0)
    # ближайшая соседняя стойка
    hs = sgn_c * np.cos(np.pi * (fu - 0.5))          # 1 в центре стойки над, −1 под; 0 посередине между стойками
    # профиль ленты поперёк (v): скруглённая
    band = np.clip((fv - strand_gap / 2) / (1 - strand_gap), 0, 1)
    in_strand = (fv > strand_gap / 2) & (fv < 1 - strand_gap / 2)
    sh_strand = np.clip(np.sin(np.pi * band), 0, 1) ** 0.45
    # стойка: узкая вертикальная полоса в центре клетки
    du = np.abs(fu - 0.5) / (stake_w / 2)
    in_stake = du < 1
    sh_stake = np.sqrt(np.clip(1 - du ** 2, 0, 1))
    stake_on_top = in_stake & ~over_here
    row_tone = rnd.uniform(0.88, 1.1, rows)[rv.astype(int) % rows]
    col_tone = rnd.uniform(0.9, 1.08, cols)[cu.astype(int) % cols]
    fib = _streaks(u, v, rows * 6, seed + 3, 'u')
    s_col = _lerp(np.array(strand) * 0.55, strand, (0.35 + 0.65 * sh_strand) * (0.78 + 0.22 * (hs + 1) / 2)) \
        * (row_tone * (1 + 0.06 * fib))[..., None]
    fibv = _streaks(u, v, cols * 5, seed + 7, 'v')
    k_col = _lerp(np.array(stake) * 0.5, stake, 0.3 + 0.7 * sh_stake) * (col_tone * (1 + 0.06 * fibv))[..., None]
    out = np.broadcast_to(np.asarray(gap, np.float32), u.shape + (3,)).copy()
    # тень на ленте у стойки, которая лежит сверху
    shade = np.where(~over_here & ~in_stake, np.clip(1 - (du - 1) * 2.5, 0, 1) * 0.35, 0.0)
    out = np.where(in_strand[..., None], s_col * (1 - shade)[..., None], out)
    out = np.where(stake_on_top[..., None], k_col, out)
    # между лентами в щели видна стойка
    out = np.where((~in_strand & in_stake)[..., None], k_col * 0.75, out)
    return _save(name, out)


def straw_tex(name, size=512, straw=(0.86, 0.70, 0.40), dark=(0.48, 0.34, 0.16), bind=(0.74, 0.58, 0.30),
              bind_at=0.5, bind_w=0.16, bind_slant=0.25, seed=2):
    """Жгут соломы: x — вокруг жгута (один оборот), y — вдоль (один стежок на тайл). Волокна вдоль, у краёв темнее;
    стежок — косая лента поперёк с тёмными кромками."""
    u, v = _grid(size)
    fib = _streaks(u, v, 9, seed, 'v')
    fib2 = _streaks(u, v, 23, seed + 5, 'v')
    round_ = 0.55 + 0.45 * np.cos(2 * np.pi * (u - 0.25)) ** 2       # верх/низ жгута светлее, бока темнее (в связке)
    t = np.clip(0.5 + 0.28 * fib + 0.18 * fib2, 0, 1) * (0.55 + 0.45 * round_)
    out = _lerp(dark, straw, t)
    vv = (v - bind_at - bind_slant * (u - 0.5)) % 1.0
    d = np.minimum(vv, 1 - vv) / (bind_w / 2)
    on = d < 1
    edge = np.clip((d - 0.7) / 0.3, 0, 1)
    bcol = _lerp(bind, np.array(dark) * 0.8, edge) * (0.85 + 0.15 * np.sin(np.pi * np.clip(1 - d, 0, 1)))[..., None]
    out = np.where(on[..., None], bcol, out)
    # мягкая тень у стежка
    sh = np.clip(1 - (d - 1) / 0.5, 0, 1) * (~on)
    out *= (1 - 0.25 * sh)[..., None]
    return _save(name, out)


RUNES = (
    [((0.2, 0.15), (0.8, 0.85)), ((0.8, 0.15), (0.2, 0.85))],                                   # Х
    [((0.5, 0.1), (0.5, 0.9)), ((0.2, 0.55), (0.5, 0.3)), ((0.8, 0.55), (0.5, 0.3)), ((0.25, 0.85), (0.75, 0.85))],
    [((0.3, 0.1), (0.3, 0.9)), ((0.3, 0.5), (0.75, 0.2)), ((0.3, 0.5), (0.75, 0.85))],           # ᚲ-подобная
    [((0.2, 0.2), (0.8, 0.8)), ((0.8, 0.2), (0.2, 0.8)), ((0.5, 0.05), (0.5, 0.95))],            # звезда
    [((0.5, 0.1), (0.5, 0.9)), ((0.5, 0.15), (0.8, 0.4)), ((0.8, 0.4), (0.5, 0.6))],             # ᚦ
    [((0.25, 0.9), (0.5, 0.1)), ((0.5, 0.1), (0.75, 0.9)), ((0.33, 0.6), (0.67, 0.6))],          # ᚨ-подобная
)


def rune_tex(name, size=(1024, 256), n=4, base=(0.34, 0.34, 0.37), groove=(0.10, 0.10, 0.12), lip=(0.48, 0.48, 0.50),
             line_w=0.022, seed=4):
    """Пояс рун: тайл с n знаками в ряд (x — вдоль пояса), процарапаны: тёмная бороздка, светлая кромка сверху.
    Сверху и снизу — тёмные кромки пояса."""
    W_, H_ = size
    ys, xs = np.mgrid[0:H_, 0:W_].astype(np.float32)
    u, v = (xs + 0.5) / W_, 1 - (ys + 0.5) / H_         # v = 1 — верх пояса
    rnd = random.Random(seed)
    asp = W_ / H_ / n
    d = np.full(u.shape, 9.0, np.float32)
    dl = np.full(u.shape, 9.0, np.float32)
    for i in range(n):
        g = RUNES[rnd.randrange(len(RUNES))]
        for (ax, ay), (bx, by) in g:
            def P(x, y):
                return ((i + 0.5 + (x - 0.5) * 0.5) / n, 0.12 + y * 0.76)
            (a0, a1), (b0, b1) = P(ax, ay), P(bx, by)
            for dd, off in ((d, 0.0), (dl, 0.012)):
                uu, vv = (u - a0) * asp, v - a1 - off
                ex, ey = (b0 - a0) * asp, b1 - a1
                ll = ex * ex + ey * ey or 1e-9
                t = np.clip((uu * ex + vv * ey) / ll, 0, 1)
                np.minimum(dd, np.hypot(uu - t * ex, vv - t * ey), out=dd)
    noise = _streaks(u, v, 7, seed, 'u') * 0.04
    out = np.broadcast_to(np.asarray(base, np.float32), u.shape + (3,)) * (1 + noise)[..., None]
    lipm = (dl < line_w) & (d >= line_w)
    out = np.where(lipm[..., None], _lerp(base, lip, np.ones_like(u) * 0.8), out)
    out = np.where((d < line_w)[..., None], _lerp(groove, base, np.clip(d / line_w, 0, 1) ** 2), out)
    edge = np.minimum(v, 1 - v)
    out = out * (0.6 + 0.4 * np.clip(edge / 0.07, 0, 1))[..., None]
    return _save(name, out)


def comb_tex(name, size=512, cells=6, wax=(0.93, 0.80, 0.50), cell=(0.62, 0.42, 0.14), rim_w=0.18, seed=5):
    """Соты: шестиугольные ячейки (cells по горизонтали), светлые восковые стенки, внутри — тёмный янтарь с бликом."""
    u, v = _grid(size)
    s3 = math.sqrt(3)
    x = u * cells
    # ближайший центр на треугольной решётке (чётное число рядов — тайл бесшовный)
    best = np.full(u.shape, 9.0, np.float32)
    bx = np.zeros_like(u)
    by = np.zeros_like(u)
    rows = round(cells * 2 / s3 / 2) * 2
    yy = v * rows * (s3 / 2)
    for oy in range(-1, 2):
        for ox in range(-1, 2):
            r = np.floor(yy / (s3 / 2)) + oy
            cx = np.floor(x - 0.5 * (r % 2)) + ox + 0.5 * (r % 2) + 0.5
            cy = r * (s3 / 2) + s3 / 4
            dd = np.hypot(x - cx, yy - cy)
            m = dd < best
            best = np.where(m, dd, best)
            bx = np.where(m, x - cx, bx)
            by = np.where(m, yy - cy, by)
    ang = np.arctan2(by, bx)
    hexd = best * np.cos(((ang + np.pi / 6) % (np.pi / 3)) - np.pi / 6) / 0.5   # 1 — стенка ячейки
    inside = np.clip((1 - rim_w - hexd) / 0.08, 0, 1)
    glow = np.clip(1 - np.hypot(bx + 0.12, by - 0.12) / 0.35, 0, 1)
    c_in = _lerp(np.array(cell) * 0.7, cell, glow)
    w_col = np.asarray(wax, np.float32) * (0.85 + 0.15 * np.clip(1 - hexd, 0, 1))[..., None]
    out = w_col + (c_in - w_col) * inside[..., None]
    return _save(name, out)


# ---------------------------------------------------------------- материалы
def tex_material(name, path, scale=(1.0, 1.0), tint=(1.0, 1.0, 1.0), rough=0.9):
    """Материал по текстуре из _nature_tex (цвет уже в картинке; tint — множитель sRGB). scale — повторов на 1 UV."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = rough
    nt.links.new(bs.outputs[0], out.inputs[0])
    uvn = nt.nodes.new('ShaderNodeUVMap')
    uvn.uv_map = "UVMap"
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale[0], scale[1], 1.0)
    nt.links.new(uvn.outputs['UV'], mp.inputs['Vector'])
    tn = nt.nodes.new('ShaderNodeTexImage')
    tn.image = bpy.data.images.load(path, check_existing=True)
    tn.image.reload()
    nt.links.new(mp.outputs['Vector'], tn.inputs['Vector'])
    mul = nt.nodes.new('ShaderNodeMixRGB')
    mul.blend_type = 'MULTIPLY'
    mul.inputs['Fac'].default_value = 1.0
    mul.inputs['Color2'].default_value = (*L.srgb(tint), 1.0)
    nt.links.new(tn.outputs['Color'], mul.inputs['Color1'])
    nt.links.new(mul.outputs['Color'], bs.inputs['Base Color'])
    m.diffuse_color = (*L.srgb(tint), 1.0)
    return m


def patches(m, spots, detail=1.5):
    """Пятна поверх цвета материала: spots — [(цвет sRGB, масштаб шума, доля площади, зерно)]. Маска — шум по
    координатам объекта (одинаково в предпросмотре и при запекании)."""
    nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    inp = bs.inputs['Base Color']
    if inp.is_linked:
        src = inp.links[0].from_socket
    else:
        rgb = nt.nodes.new('ShaderNodeRGB')
        rgb.outputs[0].default_value = tuple(inp.default_value)
        src = rgb.outputs[0]
    tc = nt.nodes.new('ShaderNodeTexCoord')
    for color, scale, cover, seed in spots:
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.noise_dimensions = '4D'
        nz.inputs['Scale'].default_value = scale
        nz.inputs['Detail'].default_value = detail
        nz.inputs['Roughness'].default_value = 0.55
        nz.inputs['W'].default_value = seed * 1.37
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange')
        thr = 0.5 + 0.25 * (0.5 - cover)          # шум Blender сосредоточен около 0.5: порог по доле площади
        mr.inputs['From Min'].default_value = thr - 0.012
        mr.inputs['From Max'].default_value = thr + 0.012
        nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
        mix = nt.nodes.new('ShaderNodeMixRGB')
        nt.links.new(mr.outputs['Result'], mix.inputs['Fac'])
        nt.links.new(src, mix.inputs['Color1'])
        mix.inputs['Color2'].default_value = (*L.srgb(color), 1.0)
        src = mix.outputs['Color']
    nt.links.new(src, inp)
    return m


# ---------------------------------------------------------------- геометрия
def woven_shell(bm, rfun, z0, z1, rows, seg=32, sub=2, bump=0.006, mi=0, tiles=(4, 4), stakes=24, close_bottom=False,
                inward=False):
    """Тело вращения рядами плетения: rfun(z) — радиус, rows лент от z0 до z1, sub колец на ряд (середина ленты
    выпуклая на bump). Развёртка: U — стойки (stakes по кругу, tiles[0] в тайле), V — ряды (tiles[1] в тайле).
    inward — нормали внутрь (внутренняя стенка)."""
    uvl = S.uv_layer(bm)
    nz = rows * sub + 1
    ring_z = [z0 + (z1 - z0) * k / (nz - 1) for k in range(nz)]
    rows_v = []
    for k, z in enumerate(ring_z):
        f = (k % sub) / sub
        r = rfun(z) + bump * math.sin(math.pi * f) * (-1 if inward else 1)
        rows_v.append([bm.verts.new((math.cos(2 * math.pi * j / seg) * r, math.sin(2 * math.pi * j / seg) * r, z))
                       for j in range(seg)])
    faces = []
    for k in range(nz - 1):
        for j in range(seg):
            j1 = (j + 1) % seg
            q = (rows_v[k][j], rows_v[k][j1], rows_v[k + 1][j1], rows_v[k + 1][j])
            f = bm.faces.new(q[::-1] if inward else q)
            f.material_index = mi
            f.smooth = True
            uvs = ((j, k), (j + 1, k), (j + 1, k + 1), (j, k + 1))
            for lp, (jj, kk) in zip(f.loops, uvs[::-1] if inward else uvs):
                lp[uvl].uv = (jj / seg * stakes / tiles[0], kk / sub / tiles[1])
            faces.append(f)
    if close_bottom:
        c = bm.verts.new((0, 0, z0))
        for j in range(seg):
            tri = (c, rows_v[0][(j + 1) % seg], rows_v[0][j])
            f = bm.faces.new(tri[::-1] if inward else tri)
            f.material_index = mi
            for lp in f.loops:
                lp[uvl].uv = (lp.vert.co.x * 2, lp.vert.co.y * 2)
    return [v for row in rows_v for v in row]


def rope(bm, pts, r_strand, pitch, strands=2, closed=False, sides=5, mi=0, spread=0.9, phase=0.0):
    """Витая верёвка: strands прядей радиусом r_strand спиралью вокруг кривой pts, шаг витка pitch (м)."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    acc = [0.0]
    for i in range(1, n):
        acc.append(acc[-1] + (pts[i] - pts[i - 1]).length)
    if closed:
        total = acc[-1] + (pts[0] - pts[-1]).length
        turns = max(1, round(total / pitch))
        pitch = total / turns
    frames = []
    nrm = None
    for i in range(n):
        if closed:
            t = (pts[(i + 1) % n] - pts[i - 1]).normalized()
        else:
            t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        if nrm is None:
            a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            nrm = (a - t * a.dot(t)).normalized()
        else:
            nrm = (nrm - t * nrm.dot(t)).normalized()
        frames.append((t, nrm, t.cross(nrm)))
    vs = []
    off = r_strand * spread
    for s in range(strands):
        path = []
        for i in range(n):
            t, a, b = frames[i]
            ang = 2 * math.pi * acc[i] / pitch + 2 * math.pi * s / strands + phase
            path.append(pts[i] + a * (math.cos(ang) * off) + b * (math.sin(ang) * off))
        vs += S.tube(bm, path, r_strand, sides=sides, mi=mi, cap=not closed, closed=closed)
    return vs


def twisted_tube(bm, pts, r, pitch, strands=2, depth=0.3, sides=10, closed=False, mi=0, cap=True):
    """Витой жгут одной оболочкой (контур не рвётся, как у отдельных прядей): сечение с strands валиками,
    закрученными с шагом pitch (м). Развёртка: u — по окружности, v — вдоль (м)."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    uvl = S.uv_layer(bm)
    acc = [0.0]
    for i in range(1, n):
        acc.append(acc[-1] + (pts[i] - pts[i - 1]).length)
    if closed:
        total = acc[-1] + (pts[0] - pts[-1]).length
        pitch = total / max(1, round(total / pitch))
    rings = []
    nrm = None
    for i in range(n):
        if closed:
            t = (pts[(i + 1) % n] - pts[i - 1]).normalized()
        else:
            t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        if nrm is None:
            a = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            nrm = (a - t * a.dot(t)).normalized()
        else:
            nrm = (nrm - t * nrm.dot(t)).normalized()
        b = t.cross(nrm)
        ph = 2 * math.pi * acc[i] / pitch
        rr = r(acc[i] / (acc[-1] or 1)) if callable(r) else r
        row = []
        for j in range(sides):
            ang = 2 * math.pi * j / sides
            g = abs(math.cos(strands * (ang - ph) / 2))
            k = 1 - depth * (1 - g ** 0.5)
            row.append(bm.verts.new(pts[i] + nrm * (math.cos(ang) * rr * k) + b * (math.sin(ang) * rr * k)))
        rings.append(row)
    faces = []
    circ = 2 * math.pi * (r if not callable(r) else r(0.5))
    for i in range(n if closed else n - 1):
        r0, r1 = rings[i], rings[(i + 1) % n]
        v0 = acc[i]
        v1 = acc[i + 1] if i + 1 < n else acc[-1] + (pts[0] - pts[-1]).length
        for j in range(sides):
            f = bm.faces.new((r0[j], r1[j], r1[(j + 1) % sides], r0[(j + 1) % sides]))
            f.material_index = mi
            f.smooth = True
            u0, u1 = circ * j / sides, circ * (j + 1) / sides
            for lp, uv in zip(f.loops, ((u0, v0), (u0, v1), (u1, v1), (u1, v0))):
                lp[uvl].uv = uv
            faces.append(f)
    if cap and not closed:
        for row in (list(reversed(rings[0])), rings[-1]):
            f = bm.faces.new(row)
            f.material_index = mi
            faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return [v for row in rings for v in row]


def leaf(bm, base, d, up, length, width, lobes=3, thick=0.005, curl=0.25, mi=0, sharp=0.35):
    """Лист с лопастями (дубок, шалфей): контур — зубцы по краям (lobes пар), вдоль d, плоскостью к up.
    curl — изгиб вниз к кончику (доля длины)."""
    d = Vector(d).normalized()
    side = d.cross(Vector(up)).normalized()
    nrm = side.cross(d).normalized()
    outline = [(0.0, 0.0)]
    for k in range(lobes):
        t0 = (k + 0.5) / (lobes + 0.5)
        w = math.sin(math.pi * min(0.95, t0 * 0.95 + 0.08)) * 0.5
        outline.append((t0, w))
        outline.append((t0 + 0.5 / (lobes + 0.5), w * (1 - sharp)))
    outline.append((1.0, 0.0))
    right = outline[1:-1]
    poly = [outline[0]] + right + [outline[-1]] + [(t, -w) for t, w in reversed(right)]

    def P(t, w, h):
        bend = -curl * length * t * t
        return Vector(base) + d * (t * length) + side * (w * width) + nrm * (bend + h)
    top = [bm.verts.new(P(t, w, thick / 2)) for t, w in poly]
    bot = [bm.verts.new(P(t, w, -thick / 2)) for t, w in poly]
    m = len(poly)
    faces = []
    # верх/низ — полосами от черешка к кончику (без многоугольника-веера: он даёт кривую триангуляцию)
    half = len(right) + 1
    L_ = list(range(0, half + 1))                     # 0..кончик по правому краю
    R_ = [0] + list(range(m - 1, half - 1, -1))       # 0..кончик по левому краю
    for layer, flip in ((top, False), (bot, True)):
        for i in range(len(L_) - 1):
            a, b = L_[i], L_[i + 1]
            c, e = R_[i + 1], R_[i]
            q = [layer[a], layer[b], layer[c], layer[e]]
            q = [x for k, x in enumerate(q) if x not in q[:k]]
            if len(q) >= 3:
                faces.append(bm.faces.new(q[::-1] if flip else q))
    for i in range(m):
        j = (i + 1) % m
        faces.append(bm.faces.new((top[i], bot[i], bot[j], top[j])))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return top + bot


def sprig(bm, base, ctrl, n_leaves, leaf_len, leaf_w, r_stem=0.004, mi_stem=0, mi_leaf=1, lobes=3, up=(0, 0, 1),
          spread=0.9, seed=0, tip=True, droop=0.25, sharp=0.35):
    """Веточка трав: стебель по ctrl (от base), листья парами вдоль верхних 3/4 и лист на кончике."""
    rnd = random.Random(seed)
    pts = S.spline([base] + list(ctrl), 0.03)
    vs = S.tube(bm, pts, lambda u: r_stem * (1 - 0.5 * u), sides=4, mi=mi_stem)
    n = len(pts)
    for k in range(n_leaves):
        t = 0.3 + 0.62 * k / max(1, n_leaves - 1)
        i = min(n - 2, int(t * (n - 1)))
        p = pts[i]
        tg = (pts[i + 1] - pts[i]).normalized()
        sd = tg.cross(Vector(up))
        if sd.length < 1e-4:
            sd = tg.cross(Vector((1, 0, 0)))
        sd.normalize()
        s = 1 if k % 2 == 0 else -1
        dd = (tg * 0.55 + sd * s * spread).normalized()
        k_len = leaf_len * (1 - 0.35 * t) * rnd.uniform(0.85, 1.1)
        vs += leaf(bm, p, dd, Vector(up), k_len, leaf_w * (1 - 0.3 * t),
                   lobes=lobes, curl=droop, mi=mi_leaf, sharp=sharp)
    if tip:
        tg = (pts[-1] - pts[-2]).normalized()
        vs += leaf(bm, pts[-1] - tg * 0.01, tg, Vector(up), leaf_len * 0.8, leaf_w * 0.8, lobes=lobes, curl=droop * 0.6,
                   mi=mi_leaf, sharp=sharp)
    return vs


def flower(bm, center, normal, r, petals=5, mi=0, mi_eye=None, thick=0.006):
    """Цветок-звёздочка: плоская розетка лепестков (зубчатый диск) с выпуклой серединкой."""
    nrm = Vector(normal).normalized()
    rot = Vector((0, 0, 1)).rotation_difference(nrm).to_matrix()
    c = Vector(center)
    ring_t, ring_b = [], []
    n = petals * 2
    for j in range(n):
        a = 2 * math.pi * j / n
        rr = r if j % 2 == 0 else r * 0.45
        p = Vector((math.cos(a) * rr, math.sin(a) * rr, 0))
        ring_t.append(bm.verts.new(c + rot @ (p + Vector((0, 0, thick / 2 + (0.15 * r if j % 2 == 0 else 0))))))
        ring_b.append(bm.verts.new(c + rot @ (p - Vector((0, 0, thick / 2)))))
    ct = bm.verts.new(c + rot @ Vector((0, 0, thick / 2)))
    cb = bm.verts.new(c + rot @ Vector((0, 0, -thick / 2)))
    faces = []
    for j in range(n):
        j1 = (j + 1) % n
        faces.append(bm.faces.new((ct, ring_t[j], ring_t[j1])))
        faces.append(bm.faces.new((cb, ring_b[j1], ring_b[j])))
        faces.append(bm.faces.new((ring_t[j], ring_b[j], ring_b[j1], ring_t[j1])))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    vs = ring_t + ring_b + [ct, cb]
    if mi_eye is not None:
        vs += L.add_blob(bm, (r * 0.5, r * 0.5, r * 0.3), c + nrm * (thick / 2), mi=mi_eye,
                         matrix=rot.to_4x4(), subdiv=1)
    return vs


def bbox(objs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = -lo
    for o in objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def report(sc):
    """Печать треугольников и габарита (до L.finish)."""
    objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
    print("TRIS", S.tri_count(sc, objs), {o.name: S.tri_count(sc, [o]) for o in objs})
    lo, hi = bbox(objs)
    print("SIZE", tuple(round(x, 3) for x in hi - lo), "LO", tuple(round(x, 3) for x in lo), "HI", tuple(round(x, 3) for x in hi))
    return objs


def frayed(bm, p, d, n=3, length=(0.04, 0.07), r=0.008, spread=0.6, seed=0, mi=0):
    """Обтрёпанный конец жгута: n тонких сужающихся соломин из точки p примерно по направлению d (веером spread)."""
    rnd = random.Random(seed)
    d = Vector(d).normalized()
    a = d.orthogonal().normalized()
    b = d.cross(a)
    vs = []
    for i in range(n):
        q = (d + a * rnd.uniform(-spread, spread) + b * rnd.uniform(-spread, spread)).normalized()
        ln = rnd.uniform(*length)
        o = Vector(p) + a * rnd.uniform(-r, r) + b * rnd.uniform(-r, r)
        mid = o + q * ln * 0.5 + Vector((0, 0, -0.08 * ln))
        vs += S.tube(bm, S.spline([o - q * 0.01, mid, o + q * ln + Vector((0, 0, -0.2 * ln))], 0.02),
                     lambda u: r * (1 - 0.85 * u), sides=3, mi=mi)
    return vs


def shift_uv(bm, vs, du=0.0, dv=0.0):
    """Сдвиг развёртки граней, касающихся вершин vs (стежки соседних витков вразбежку)."""
    uvl = S.uv_layer(bm)
    for f in {f for v in vs for f in v.link_faces}:
        for lp in f.loops:
            lp[uvl].uv = (lp[uvl].uv[0] + du, lp[uvl].uv[1] + dv)
