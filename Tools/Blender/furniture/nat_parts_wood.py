"""Общие детали природы из дерева (бревно, пни, хворост) — дополняют furn_lib, его не меняют.

column  — столб вокруг оси Z с корой (ствол пня, бревно после поворота матрицей), высота кольца и радиус — функции;
fan / bridge — торец веером (кольца T_end_grain) и перемычка между кольцами (край дупла);
tube    — трубка по точкам с плоским сечением и корой (корень, сук, прут), торцы веером, острый обломанный кончик;
moss_patch — подушка мха, облегающая поверхность; mushroom, bracket — грибы и трутовики;
moss_paint / moss_material — мох росписью (шум по развёртке × высота) и пятнистый мох для подушек;
to_objects — один bmesh → объекты по группам материалов (Frame / Contents), ground — низ на z = 0.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import furn_lib as L


def uv_layer(bm):
    """Развёртка «UVMap» — её ищет запекание в атлас."""
    return bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")


def bark(a, z, seed=0, fa=2.4, fz=1.4, amp=0.06, rough=0.03):
    """Множитель радиуса ≈1: продольные пластины коры и узкие V-борозды между ними (a — угол, z — метры вдоль)."""
    p = Vector((math.cos(a) * fa, math.sin(a) * fa, z * fz + seed * 3.7))
    plates = min(abs(noise.noise(p)) * 4.0, 1.0)          # 0 — борозда, 1 — пластина
    q = Vector((math.cos(a) * fa * 0.5 + seed, math.sin(a) * fa * 0.5, z * 2.2))
    return 1.0 + amp * (plates - 0.6) + rough * noise.noise(q)


def wave(a, seed=0, f=1.0):
    """Плавный шум по углу (периодичный), около −0.5..0.5."""
    return noise.noise(Vector((math.cos(a) * f, math.sin(a) * f, seed * 1.37)))


def column(bm, seg, nz, zfun, rfun, mi=0, uv_s=1.0, r_uv=0.4, matrix=None, a0=0.0):
    """Столб вокруг Z: кольцо i (t = 0..1) — высота zfun(a, t), радиус rfun(a, z). Развёртка: U — дуга, V — высота (м).
    Возвращает (rows — кольца вершин, loc — локальные координаты до matrix)."""
    uvl = uv_layer(bm)
    rows, loc = [], []
    for i in range(nz):
        t = i / (nz - 1)
        row, lrow = [], []
        for j in range(seg):
            a = a0 + 2 * math.pi * j / seg
            z = zfun(a, t)
            r = rfun(a, z)
            p = Vector((math.cos(a) * r, math.sin(a) * r, z))
            lrow.append(p)
            row.append(bm.verts.new(matrix @ p if matrix is not None else p))
        rows.append(row)
        loc.append(lrow)
    circ = 2 * math.pi * r_uv * uv_s
    for i in range(nz - 1):
        for j in range(seg):
            j1 = (j + 1) % seg
            f = bm.faces.new((rows[i][j], rows[i][j1], rows[i + 1][j1], rows[i + 1][j]))
            f.material_index = mi
            f.smooth = True
            for lp, (ii, jj, ju) in zip(f.loops, ((i, j, j), (i, j1, j + 1), (i + 1, j1, j + 1), (i + 1, j, j))):
                lp[uvl].uv = (circ * ju / seg, loc[ii][jj].z * uv_s)
    return rows, loc


def fan(bm, row, center, mi=0, uv=None, smooth=False):
    """Торец веером из центра (плоский n-угольник даёт шипы контура). uv(vert) → (u, v)."""
    uvl = uv_layer(bm)
    c = bm.verts.new(center)
    n = len(row)
    for j in range(n):
        f = bm.faces.new((c, row[j], row[(j + 1) % n]))
        f.material_index = mi
        f.smooth = smooth
        if uv:
            for lp in f.loops:
                lp[uvl].uv = uv(lp.vert)
    return c


def grain_uv(center, ax_u, ax_v, radius, uv_r=0.44):
    """Развёртка торца на T_end_grain: центр колец в center, radius → uv_r (по краю — тёмная кора текстуры)."""
    c, au, av = Vector(center), Vector(ax_u).normalized(), Vector(ax_v).normalized()

    def f(v):
        d = v.co - c
        return (0.5 + d.dot(au) / radius * uv_r, 0.5 + d.dot(av) / radius * uv_r)
    return f


def bridge(bm, ra, rb, mi=0, uv_s=1.0):
    """Кольцо квадов между двумя кольцами одной длины (край дупла, кромка слома)."""
    uvl = uv_layer(bm)
    n = len(ra)
    for j in range(n):
        j1 = (j + 1) % n
        f = bm.faces.new((ra[j], ra[j1], rb[j1], rb[j]))
        f.material_index = mi
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.x * uv_s + lp.vert.co.z * uv_s, lp.vert.co.y * uv_s)


def tube(bm, pts, radii, seg=8, mi=0, mi_end=None, flat=1.0, up=(0, 0, 1), barkf=None, uv_s=1.0,
         cap0=True, cap1=True, tip0=0.0, tip1=0.0, grain=True, splinter=0.0, seed=0, unfold=False):
    """Трубка по точкам (корень, сук, прут). radii — число/список; flat < 1 — сечение ниже, чем шире (корень);
    barkf(a, s) — множитель радиуса (кора); tip — центр торца выносится вперёд (обломанный, острый конец).
    Торцы веером материалом mi_end (с кольцами T_end_grain, если grain).
    unfold — выкинуть точки на крутых изгибах, где соседние кольца толстой трубки пересеклись бы (складка
    сетки даёт иглы контура)."""
    uvl = uv_layer(bm)
    pts = [Vector(p) for p in pts]
    n = len(pts)
    if not isinstance(radii, (list, tuple)):
        radii = [radii] * n
    if unfold and n > 3:
        def tan(i):
            return (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        keep = [0]
        for i in range(1, n - 1):
            k = keep[-1]
            if (pts[i] - pts[k]).length >= radii[i] * 1.3 * tan(k).angle(tan(i), 0.0) + 1e-4:
                keep.append(i)
        keep.append(n - 1)
        pts, radii = [pts[i] for i in keep], [radii[i] for i in keep]
        n = len(pts)
    up = Vector(up)
    rows, frames, svals, s = [], [], [], 0.0
    for i in range(n):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        if i:
            s += (pts[i] - pts[i - 1]).length
        nn = up - t * up.dot(t)
        if nn.length < 1e-3:
            nn = t.orthogonal()
        nn.normalize()
        b = t.cross(nn)
        row = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            r = radii[i] * (barkf(a, s) if barkf else 1.0)
            row.append(bm.verts.new(pts[i] + nn * (math.cos(a) * r * flat) + b * (math.sin(a) * r)))
        rows.append(row)
        frames.append((t, nn, b))
        svals.append(s)
    if splinter:                                          # обломанный конец: щепки разной длины
        t = frames[-1][0]
        for j, v in enumerate(rows[-1]):
            v.co += t * (splinter * (0.5 + 0.5 * math.sin(j * 2.7 + seed)) ** 2)
    circ = 2 * math.pi * (sum(radii) / n) * uv_s
    for i in range(n - 1):
        for j in range(seg):
            j1 = (j + 1) % seg
            f = bm.faces.new((rows[i][j], rows[i][j1], rows[i + 1][j1], rows[i + 1][j]))
            f.material_index = mi
            f.smooth = True
            for lp, (ju, sv) in zip(f.loops, ((j, svals[i]), (j + 1, svals[i]), (j + 1, svals[i + 1]), (j, svals[i + 1]))):
                lp[uvl].uv = (circ * ju / seg, sv * uv_s)
    me = mi if mi_end is None else mi_end
    for flag, k, sg, tip in ((cap0, 0, -1, tip0), (cap1, n - 1, 1, tip1)):
        if not flag:
            continue
        t, nn, b = frames[k]
        c = pts[k] + t * (sg * tip)
        fan(bm, rows[k], c, me, uv=grain_uv(pts[k], nn, b, max(radii[k], 1e-3)) if grain else None)
    return [v for row in rows for v in row]


def moss_patch(bm, surf, c, half, seed=0, thick=0.035, nr=4, na=14, mi=0, edge=0.35, uv_s=1.0, lump=0.5):
    """Подушка мха по поверхности: surf(x, y) → (точка, нормаль), x, y — метры по поверхности.
    c — центр, half — полуразмеры; край рваный (edge), верх бугристый (lump). Замкнутое тело (для контура)."""
    off = Vector((seed * 2.1, seed * 0.7, seed * 1.3))
    angs = [2 * math.pi * j / na for j in range(na)]
    e = [max(0.35, 1 + edge * 2 * noise.noise(Vector((math.cos(t) * 1.4, math.sin(t) * 1.4, 0)) + off)
             + 0.35 * noise.noise(Vector((math.cos(t) * 4.5, math.sin(t) * 4.5, 0)) + off * 2)) for t in angs]
    uvl = uv_layer(bm)
    top, bot = [], []

    def pt(x, y, h):
        p, nrm = surf(x, y)
        p, nrm = Vector(p), Vector(nrm).normalized()
        return bm.verts.new(p + nrm * h), bm.verts.new(p - nrm * 0.012)
    ct, cb = pt(c[0], c[1], thick + 0.008)
    xy = {ct: c, cb: c}
    for k in range(1, nr + 1):
        rho = k / nr
        rt, rb = [], []
        for j, t in enumerate(angs):
            x = c[0] + half[0] * rho * e[j] * math.cos(t)
            y = c[1] + half[1] * rho * e[j] * math.sin(t)
            p, _ = surf(x, y)
            h = 0.008 + thick * math.sqrt(max(0.0, 1 - rho * rho)) * (1 + lump * 2 * noise.noise(Vector(p) * 9 + off))
            vt, vb = pt(x, y, max(h, 0.006))
            xy[vt] = xy[vb] = (x, y)
            rt.append(vt)
            rb.append(vb)
        top.append(rt)
        bot.append(rb)
    faces = []

    def face(vs):
        f = bm.faces.new(vs)
        f.material_index = mi
        f.smooth = True
        for lp in f.loops:
            q = xy[lp.vert]
            lp[uvl].uv = (q[0] * uv_s, q[1] * uv_s)
        faces.append(f)
    for j in range(na):
        j1 = (j + 1) % na
        face((ct, top[0][j], top[0][j1]))
        face((cb, bot[0][j1], bot[0][j]))
        for k in range(nr - 1):
            face((top[k][j], top[k + 1][j], top[k + 1][j1], top[k][j1]))
            face((bot[k][j], bot[k][j1], bot[k + 1][j1], bot[k + 1][j]))
        face((top[-1][j], bot[-1][j], bot[-1][j1], top[-1][j1]))
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def align_z(d):
    """Матрица поворота: локальная Z → направление d."""
    return Vector(d).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()


def mushroom(bm, base, up, h, rc, mi=0, seg=12):
    """Грибок: ножка + шляпка одним телом вращения; base — у коры (ножка уходит внутрь), up — куда растёт."""
    import furn_shapes as S
    sr = rc * 0.4
    prof = [(sr, -0.03), (sr * 0.85, h * 0.62), (rc * 0.9, h * 0.6), (rc, h * 0.68), (rc * 0.7, h * 0.9), (0, h)]
    return S.lathe(bm, prof, seg=seg, center=base, mi=mi, matrix=align_z(up), close_bottom=True)


def bracket(bm, attach, out, r, thick, mi=0, tilt=0.15, width=1.15):
    """Трутовик-полочка: сплюснутая подушка, наполовину в коре. Развёртка — кольцами T_end_grain от точки крепления."""
    import furn_shapes as S
    uvl = uv_layer(bm)
    o = Vector((out[0], out[1], 0)).normalized()
    side = Vector((0, 0, 1)).cross(o)
    m = Matrix((o, side, Vector((0, 0, 1)))).transposed().to_4x4() @ Matrix.Rotation(-tilt, 4, 'Y')
    vs = S.pillow(bm, (2 * r, 2 * r * width, thick), center=attach, e_side=1.0, e_top=0.45, nu=14, nv=6, mi=mi, matrix=m)
    uv = grain_uv(attach, o, side, r * 1.05, uv_r=0.46)
    for f in {f for v in vs for f in v.link_faces}:
        f.smooth = True
        for lp in f.loops:
            lp[uvl].uv = uv(lp.vert)
    return vs


def ground(bm, z0=0.0):
    """Низ на земле: всё, что ушло ниже z0, прижать к z0 (корни и бревно лежат плоско)."""
    for v in bm.verts:
        if v.co.z < z0:
            v.co.z = z0


def to_objects(col, bm, mats, groups):
    """Один bmesh (нормали уже пересчитаны) → объекты по группам индексов материалов: {"Имя": {mi, ...}}."""
    out = {}
    for name, mis in groups.items():
        b2 = bm.copy()
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.material_index not in mis], context='FACES')
        out[name] = L.new_object(col, name, b2, mats)
    bm.free()
    return out


def smooth(ob):
    for p in ob.data.polygons:
        p.use_smooth = True


# ---------------------------------------------------------------- материалы
def _node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def moss_paint(m, color, scale=5.0, cover=0.4, soft=0.06, z_lo=0.0, z_hi=1.0, detail=4.0, side=None, side_rng=(-0.1, 0.4)):
    """Мох росписью поверх цвета коры (до умножения на текстуру): пятна шума по развёртке UVMap × спад по высоте
    (z ≤ z_lo — полная сила, z ≥ z_hi — нет мха). Z при развороте в Unity не меняется — запечённый мох совпадает
    с предпросмотром. cover — доля площади под мхом. side=(x, y) — мох только с этой стороны: проекция точки
    на направление (м) от side_rng[0] (нет мха) до side_rng[1] (полная сила)."""
    nt = m.node_tree
    mul = next((n for n in nt.nodes if n.type == 'MIX_RGB' and n.blend_type == 'MULTIPLY'), None)
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    target = mul.inputs['Color1'] if mul else bs.inputs['Base Color']
    rgb = nt.nodes.new('ShaderNodeRGB')
    rgb.outputs[0].default_value = tuple(target.default_value)
    uvn = nt.nodes.new('ShaderNodeUVMap')
    uvn.uv_map = "UVMap"
    nz = _node(nt, 'ShaderNodeTexNoise', Scale=scale, Detail=detail, Roughness=0.6)
    nt.links.new(uvn.outputs['UV'], nz.inputs['Vector'])
    mr = _node(nt, 'ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 1 - cover - soft
    mr.inputs['From Max'].default_value = 1 - cover + soft
    nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    hz = _node(nt, 'ShaderNodeMapRange')
    hz.inputs['From Min'].default_value = z_lo
    hz.inputs['From Max'].default_value = z_hi
    hz.inputs['To Min'].default_value = 1.0
    hz.inputs['To Max'].default_value = 0.0
    nt.links.new(sep.outputs['Z'], hz.inputs['Value'])
    mm = nt.nodes.new('ShaderNodeMath')
    mm.operation = 'MULTIPLY'
    nt.links.new(mr.outputs['Result'], mm.inputs[0])
    nt.links.new(hz.outputs['Result'], mm.inputs[1])
    if side is not None:
        d = Vector((side[0], side[1], 0)).normalized()
        dot = nt.nodes.new('ShaderNodeVectorMath')
        dot.operation = 'DOT_PRODUCT'
        dot.inputs[1].default_value = d
        nt.links.new(tc.outputs['Object'], dot.inputs[0])
        sr = _node(nt, 'ShaderNodeMapRange')
        sr.inputs['From Min'].default_value = side_rng[0]
        sr.inputs['From Max'].default_value = side_rng[1]
        nt.links.new(dot.outputs['Value'], sr.inputs['Value'])
        m2 = nt.nodes.new('ShaderNodeMath')
        m2.operation = 'MULTIPLY'
        nt.links.new(mm.outputs[0], m2.inputs[0])
        nt.links.new(sr.outputs['Result'], m2.inputs[1])
        mm = m2
    mix = nt.nodes.new('ShaderNodeMixRGB')
    nt.links.new(mm.outputs[0], mix.inputs['Fac'])
    nt.links.new(rgb.outputs[0], mix.inputs['Color1'])
    mix.inputs['Color2'].default_value = (*L.srgb(color), 1.0)
    nt.links.new(mix.outputs['Color'], target)
    return m


def moss_material(name, dark, light, scale=14.0):
    """Мох подушками: тёмные и светлые комки (шум по развёртке) — запекается в атлас."""
    m = L.material(name, dark, rough=1.0)
    nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    uvn = nt.nodes.new('ShaderNodeUVMap')
    uvn.uv_map = "UVMap"
    nz = _node(nt, 'ShaderNodeTexNoise', Scale=scale, Detail=5.0, Roughness=0.65)
    nt.links.new(uvn.outputs['UV'], nz.inputs['Vector'])
    mr = _node(nt, 'ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.42
    mr.inputs['From Max'].default_value = 0.62
    nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
    mix = nt.nodes.new('ShaderNodeMixRGB')
    nt.links.new(mr.outputs['Result'], mix.inputs['Fac'])
    mix.inputs['Color1'].default_value = (*L.srgb(dark), 1.0)
    mix.inputs['Color2'].default_value = (*L.srgb(light), 1.0)
    nt.links.new(mix.outputs['Color'], bs.inputs['Base Color'])
    return m


def report(sc, objs=None):
    """Габарит (м) и треугольники без контура-предпросмотра — печать в конце скрипта."""
    objs = objs or [o for o in sc.collection.all_objects if o.type == 'MESH']
    with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
        dg = bpy.context.evaluated_depsgraph_get()
    lo, hi, tris = Vector((1e9,) * 3), Vector((-1e9,) * 3), 0
    for ob in objs:
        me = ob.evaluated_get(dg).to_mesh()
        tris += sum(len(p.vertices) - 2 for p in me.polygons)
        for v in me.vertices:
            w = ob.matrix_world @ v.co
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
        ob.evaluated_get(dg).to_mesh_clear()
    d = hi - lo
    print(f"DIMS {d.x:.3f} x {d.y:.3f} x {d.z:.3f}  min {lo.x:.3f},{lo.y:.3f},{lo.z:.3f}  max {hi.x:.3f},{hi.y:.3f},{hi.z:.3f}")
    print("TRIS", tris)
    return d, tris


NATURE_TEX = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/_nature_tex/"


def cracked_grain(m, out_name, cracks, seed=0, uv_r=0.46, dark=0.22, w=(0.0035, 0.009)):
    """Трещины спила росписью (геометрией нельзя — толстый контур заливает бороздки): копия текстуры торца
    материала m с тёмными рваными трещинами → PNG в _nature_tex/ и подмена картинки в узле.
    cracks — [(угол рад в развёртке grain_uv, от доли радиуса, до доли радиуса)], w — ширина (в UV) у центра / у края."""
    import os
    import random
    import numpy as np
    rnd = random.Random(seed)
    tn = next(n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE')
    src = tn.image
    W_, H_ = src.size
    px = np.empty(W_ * H_ * 4, dtype=np.float32)
    src.pixels.foreach_get(px)
    px = px.reshape(H_, W_, 4)
    ys, xs = np.mgrid[0:H_, 0:W_].astype(np.float32)
    u, v = (xs + 0.5) / W_, (ys + 0.5) / H_
    mask = np.zeros((H_, W_), dtype=np.float32)
    for ang, r0, r1 in cracks:
        n = 9
        pts = []
        for i in range(n + 1):
            t = i / n
            a = ang + rnd.uniform(-0.06, 0.06) * (1 if 0 < i < n else 0.3)
            rr = (r0 + (r1 - r0) * t) * uv_r
            pts.append((0.5 + math.cos(a) * rr, 0.5 + math.sin(a) * rr, w[0] + (w[1] - w[0]) * t))
        for (ax, ay, aw), (bx, by, bw) in zip(pts, pts[1:]):
            x0, x1 = int((min(ax, bx) - 0.02) * W_), int((max(ax, bx) + 0.02) * W_) + 1
            y0, y1 = int((min(ay, by) - 0.02) * H_), int((max(ay, by) + 0.02) * H_) + 1
            x0, y0 = max(x0, 0), max(y0, 0)
            uu, vv = u[y0:y1, x0:x1], v[y0:y1, x0:x1]
            dx, dy = bx - ax, by - ay
            ll = dx * dx + dy * dy or 1e-9
            t = np.clip(((uu - ax) * dx + (vv - ay) * dy) / ll, 0, 1)
            d = np.hypot(uu - (ax + t * dx), vv - (ay + t * dy))
            wd = aw + (bw - aw) * t
            mask[y0:y1, x0:x1] = np.maximum(mask[y0:y1, x0:x1], np.clip(1.5 - d / wd * 1.5, 0, 1))
    px[..., :3] *= (1 - (1 - dark) * mask)[..., None]
    img = bpy.data.images.new(out_name, W_, H_)
    img.pixels.foreach_set(px.ravel())
    os.makedirs(NATURE_TEX, exist_ok=True)
    img.filepath_raw = NATURE_TEX + out_name + ".png"
    img.file_format = 'PNG'
    img.save()
    tn.image = img
    return img


def ink_like_unity():
    """Предпросмотр контура как в игре: Outline3D сдвигает вершину на ширину вдоль нормали без поправки на угол.
    «Ровная толщина» Solidify на складках корней даёт иглы длиной в метр, которых в Unity нет — выключаем её."""
    if getattr(L.ink_preview, "_unity", False):
        return
    orig = L.ink_preview

    def ink_preview(objs, width, color=(0.05, 0.04, 0.05)):
        orig(objs, width, color)
        for ob in objs:
            md = ob.modifiers.get("InkPreview") if ob.type == 'MESH' else None
            if md:
                md.use_even_offset = False
    ink_preview._unity = True
    L.ink_preview = ink_preview
