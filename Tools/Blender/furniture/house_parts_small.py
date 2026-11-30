"""Общие детали для мелких предметов старого дома (house_books_stack, house_grimoire, house_grimoire_casket,
house_candlestick, house_medallion).

Роспись и тиснение — картинкой, нарисованной numpy прямо в Blender (без файла): она накладывается поверх цвета
материала по развёртке «UVMap» и при выгрузке запекается в атлас (bake DIFFUSE COLOR берёт цвет из узлов).
Так узор не получает своей каймы контура, как получила бы отдельная деталь.
Ещё: книга-«чанк» (обложка, корешок с бинтами, блок страниц), профиль, вытянутый вдоль оси, полоски страниц,
подсчёт треугольников, уборка старых версий. furn_lib / furn_shapes не трогаем.
"""
import glob
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import furn_lib as L
import furn_shapes as S


# ================================================================ картинка numpy (sRGB 0..1, RGBA, начало — низ-лево)
class Canvas:
    """Холст n×n: координаты рисования — u, v в 0..1 (как UV), v вверх."""

    def __init__(self, n, color, alpha=1.0):
        self.n = n
        self.a = np.zeros((n, n, 4), np.float32)
        self.a[..., :3] = color
        self.a[..., 3] = alpha
        g = (np.arange(n, dtype=np.float32) + 0.5) / n
        self.U, self.V = np.meshgrid(g, g)        # [row=v, col=u]

    def _blend(self, mask, color, alpha=1.0):
        m = np.clip(mask, 0, 1)[..., None] * alpha
        self.a[..., :3] = self.a[..., :3] * (1 - m) + np.array(color, np.float32) * m
        self.a[..., 3:] = np.maximum(self.a[..., 3:], m)

    def _soft(self, d, r):
        """Маска «внутри радиуса r» со сглаженным краем в пиксель."""
        px = 1.0 / self.n
        return np.clip((r - d) / px + 0.5, 0, 1)

    def disc(self, c, r, color, alpha=1.0):
        d = np.hypot(self.U - c[0], self.V - c[1])
        self._blend(self._soft(d, r), color, alpha)

    def ring(self, c, r, w, color, alpha=1.0):
        d = np.abs(np.hypot(self.U - c[0], self.V - c[1]) - r)
        self._blend(self._soft(d, w / 2), color, alpha)

    def seg_dist(self, p0, p1, box=None):
        ax, ay = p0
        bx, by = p1
        U, V = (self.U, self.V) if box is None else (self.U[box], self.V[box])
        dx, dy = bx - ax, by - ay
        ll = dx * dx + dy * dy or 1e-12
        t = np.clip(((U - ax) * dx + (V - ay) * dy) / ll, 0, 1)
        return np.hypot(U - ax - t * dx, V - ay - t * dy), t

    def stroke(self, pts, r, color, alpha=1.0):
        """Ломаная с толщиной r (число или (r0, r1) — сужение от начала к концу)."""
        r0, r1 = (r, r) if isinstance(r, (int, float)) else r
        tot = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) or 1.0
        acc = 0.0
        mask = np.zeros((self.n, self.n), np.float32)
        for i in range(len(pts) - 1):
            p0, p1 = pts[i], pts[i + 1]
            ln = math.dist(p0, p1)
            ra, rb = r0 + (r1 - r0) * acc / tot, r0 + (r1 - r0) * (acc + ln) / tot
            acc += ln
            rm = max(ra, rb) + 2.0 / self.n
            i0 = max(int((min(p0[1], p1[1]) - rm) * self.n), 0)
            i1 = min(int((max(p0[1], p1[1]) + rm) * self.n) + 1, self.n)
            j0 = max(int((min(p0[0], p1[0]) - rm) * self.n), 0)
            j1 = min(int((max(p0[0], p1[0]) + rm) * self.n) + 1, self.n)
            if i0 >= i1 or j0 >= j1:
                continue
            box = (slice(i0, i1), slice(j0, j1))
            d, t = self.seg_dist(p0, p1, box)
            mask[box] = np.maximum(mask[box], self._soft(d, ra + (rb - ra) * t))
        self._blend(mask, color, alpha)

    def poly_mask(self, pts):
        """Многоугольник (чёт-нечет), сглаженный край — по расстоянию до рёбер."""
        inside = np.zeros((self.n, self.n), bool)
        n = len(pts)
        for i in range(n):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
            cond = (y0 > self.V) != (y1 > self.V)
            xi = x0 + (self.V - y0) * (x1 - x0) / ((y1 - y0) or 1e-12)
            inside ^= cond & (self.U < xi)
        d = np.full((self.n, self.n), 9.0, np.float32)
        for i in range(n):
            dd, _ = self.seg_dist(pts[i], pts[(i + 1) % n])
            d = np.minimum(d, dd)
        sd = np.where(inside, d, -d)           # >0 внутри
        return np.clip(sd * self.n + 0.5, 0, 1)

    def poly(self, pts, color, alpha=1.0, line=None, line_w=0.0):
        """Залитая фигура; line — цвет обводки (нарисованный контур), line_w — её толщина (в долях холста)."""
        self._blend(self.poly_mask(pts), color, alpha)
        if line is not None:
            self.stroke(list(pts) + [pts[0]], line_w / 2, line)

    def mottle(self, amp, scale, seed=0, color=None):
        """Мазки гуаши: яркость ±amp, крупность scale клеток на холст."""
        self.a[..., :3] *= (1 + amp * value_noise(self.n, scale, seed))[..., None]
        np.clip(self.a, 0, 1, out=self.a)

    def image(self, name):
        img = bpy.data.images.get(name)
        if img and (img.size[0] != self.n):
            bpy.data.images.remove(img)
            img = None
        img = img or bpy.data.images.new(name, self.n, self.n, alpha=True)
        img.pixels.foreach_set(self.a.ravel())
        img.update()
        img.pack()
        return img


def value_noise(n, scale, seed=0, octaves=3):
    """Плавный шум −1..1 (несколько октав интерполированной случайной сетки)."""
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        k = int(scale * 2 ** o) + 2
        g = rng.uniform(-1, 1, (k, k)).astype(np.float32)
        x = np.linspace(0, k - 1.001, n)
        i = x.astype(int)
        f = (x - i)
        f = f * f * (3 - 2 * f)
        a = g[i][:, i] * (1 - f)[None, :] + g[i][:, i + 1] * f[None, :]
        b = g[i + 1][:, i] * (1 - f)[None, :] + g[i + 1][:, i + 1] * f[None, :]
        out += amp * (a * (1 - f)[:, None] + b * f[:, None])
        tot += amp
        amp *= 0.5
    return out / tot


# ================================================================ материалы
def _base_input(m):
    """Куда в узлах материала приходит итоговый цвет (вход Base Color) и что туда идёт сейчас."""
    nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    inp = bs.inputs['Base Color']
    src = inp.links[0].from_socket if inp.links else None
    return nt, inp, src


def decal_material(name, color, img, uv_rect, tex=None, tex_mix=0.6, rough=0.85):
    """Цвет (и волокна tex) + картинка поверх по «UVMap»: uv_rect = (u0, v0, u1, v1) — где на развёртке лежит картинка
    (в метрах для L.box_uv / planar_uv). За пределами — только цвет материала; альфа картинки — сила наложения."""
    m = L.material(name, color, tex=tex, rough=rough, tex_mix=tex_mix)
    nt, inp, src = _base_input(m)
    uvn = nt.nodes.new('ShaderNodeUVMap')
    uvn.uv_map = "UVMap"
    mp = nt.nodes.new('ShaderNodeMapping')
    u0, v0, u1, v1 = uv_rect
    # Mapping (POINT): out = (in − loc)·scale? — в Blender: out = in·scale + loc → scale = 1/w, loc = −u0/w
    mp.inputs['Scale'].default_value = (1 / (u1 - u0), 1 / (v1 - v0), 1)
    mp.inputs['Location'].default_value = (-u0 / (u1 - u0), -v0 / (v1 - v0), 0)
    nt.links.new(uvn.outputs['UV'], mp.inputs['Vector'])
    tn = nt.nodes.new('ShaderNodeTexImage')
    tn.image = img
    tn.extension = 'CLIP'
    tn.interpolation = 'Cubic'
    nt.links.new(mp.outputs['Vector'], tn.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMixRGB')
    nt.links.new(tn.outputs['Alpha'], mix.inputs['Fac'])
    if src is not None:
        nt.links.new(src, mix.inputs['Color1'])
    else:
        mix.inputs['Color1'].default_value = tuple(inp.default_value)
    # картинка в sRGB: узел изображения сам переводит в линейный — цвет как нарисован
    nt.links.new(tn.outputs['Color'], mix.inputs['Color2'])
    nt.links.new(mix.outputs['Color'], inp)
    return m


def mottled_material(name, color, amp=0.18, scale=18.0, rough=0.85, tex=None, tex_mix=0.6):
    """Цвет с мазками (шум по координатам объекта; поворот при запекании шуму безразличен)."""
    m = L.material(name, color, tex=tex, rough=rough, tex_mix=tex_mix)
    nt, inp, src = _base_input(m)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    k = nt.nodes.new('ShaderNodeMath')            # 1 + amp·(2·noise − 1)
    k.operation = 'MULTIPLY_ADD'
    k.inputs[1].default_value = 2 * amp
    k.inputs[2].default_value = 1 - amp
    nt.links.new(nz.outputs['Fac'], k.inputs[0])
    mul = nt.nodes.new('ShaderNodeVectorMath')
    mul.operation = 'SCALE'
    if src is not None:
        nt.links.new(src, mul.inputs[0])
    else:
        mul.inputs[0].default_value = tuple(inp.default_value)[:3]
    nt.links.new(k.outputs[0], mul.inputs['Scale'])
    nt.links.new(mul.outputs[0], inp)
    return m


def page_material(name, color=(0.90, 0.82, 0.62), line=(0.62, 0.52, 0.38), period=0.0045, rough=0.95):
    """Обрез страниц: светлый с тонкими горизонтальными линиями (полосы по высоте Z объекта)."""
    m = L.material(name, color, rough=rough)
    nt, inp, _ = _base_input(m)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    nz = nt.nodes.new('ShaderNodeTexNoise')       # волна линий чуть «гуляет»
    nz.inputs['Scale'].default_value = 25.0
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    add = nt.nodes.new('ShaderNodeMath')
    add.operation = 'MULTIPLY_ADD'
    add.inputs[1].default_value = period * 0.8
    nt.links.new(nz.outputs['Fac'], add.inputs[0])
    nt.links.new(sep.outputs['Z'], add.inputs[2])
    ph = nt.nodes.new('ShaderNodeMath')
    ph.operation = 'MULTIPLY'
    ph.inputs[1].default_value = 2 * math.pi / period
    nt.links.new(add.outputs[0], ph.inputs[0])
    sn = nt.nodes.new('ShaderNodeMath')
    sn.operation = 'SINE'
    nt.links.new(ph.outputs[0], sn.inputs[0])
    st = nt.nodes.new('ShaderNodeMath')           # тонкая тёмная линия на гребне синуса
    st.operation = 'GREATER_THAN'
    st.inputs[1].default_value = 0.55
    nt.links.new(sn.outputs[0], st.inputs[0])
    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.inputs['Color1'].default_value = tuple(inp.default_value)
    mix.inputs['Color2'].default_value = (*L.srgb(line), 1)
    fac = nt.nodes.new('ShaderNodeMath')
    fac.operation = 'MULTIPLY'
    fac.inputs[1].default_value = 0.7
    nt.links.new(st.outputs[0], fac.inputs[0])
    nt.links.new(fac.outputs[0], mix.inputs['Fac'])
    nt.links.new(mix.outputs['Color'], inp)
    return m


# ================================================================ развёртки
def planar_uv(ob, axes=(0, 1), mats=None, normal_axis=None, sign=None):
    """«UVMap» = координаты вершин (метры) по осям axes — для граней с материалами mats (None — все),
    по желанию только смотрящих вдоль normal_axis со знаком sign. Остальные грани не трогаем."""
    me = ob.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers["UVMap"].data
    for p in me.polygons:
        if mats is not None and p.material_index not in mats:
            continue
        if normal_axis is not None:
            nv = p.normal[normal_axis]
            if abs(nv) < 0.5 or (sign is not None and nv * sign < 0):
                continue
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co[axes[0]], co[axes[1]])


# ================================================================ формы
def extrude_profile(bm, pts, y0, y1, mi=0, mi_edges=None, mi_caps=None, matrix=None):
    """Профиль pts [(x, z)] (замкнутый), вытянутый вдоль Y от y0 до y1. mi_edges[i] — материал боковой грани
    ребра i (pts[i] → pts[i+1]), mi_caps — материал торцов (y0, y1)."""
    a = [bm.verts.new((x, y0, z)) for x, z in pts]
    b = [bm.verts.new((x, y1, z)) for x, z in pts]
    faces = []
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((a[i], a[j], b[j], b[i]))
        f.material_index = mi_edges[i] if mi_edges else mi
        faces.append(f)
    caps = [bm.faces.new(a), bm.faces.new(list(reversed(b)))]
    tri = bmesh.ops.triangulate(bm, faces=caps)['faces']
    for f in tri:
        f.material_index = mi if mi_caps is None else mi_caps
    faces += tri
    if matrix is not None:
        for v in a + b:
            v.co = matrix @ v.co
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return a + b


def book(bm, size, center=(0, 0, 0), rz=0.0, cover=0.007, over=0.006, spine_sy=0.45, bands=2,
         mi_cover=0, mi_pages=1, mi_band=0, band_r=0.004):
    """Закрытая книга-«чанк», лежащая плашмя: size = (длина X, ширина Y, толщина Z); корешок — на −Y.
    Обложка (доски сверху и снизу с выступом over), скруглённый корешок, блок страниц, бинты на корешке.
    center — низ книги по центру; rz — поворот вокруг Z."""
    lx, ly, h = size
    m = Matrix.Translation(Vector(center)) @ Matrix.Rotation(rz, 4, 'Z')
    for z in (cover / 2, h - cover / 2):
        L.add_cube(bm, (lx, ly, cover), (0, 0, z), mi_cover, matrix=m)
    py0 = -ly / 2 + cover
    py1 = ly / 2 - over
    L.add_cube(bm, (lx - 2 * over, py1 - py0, h - 2 * cover + 0.002), (0, (py0 + py1) / 2, h / 2), mi_pages, matrix=m)
    rr = h / 2
    y_sp = -ly / 2 + rr * spine_sy - 0.004          # корешок выпирает за доски на 4 мм
    rot = Matrix.Rotation(math.pi / 2, 4, 'Y')
    L.add_cyl(bm, rr, rr, lx - 0.002, (0, 0, 0), seg=8, mi=mi_cover,
              matrix=m @ Matrix.Translation((0, y_sp, h / 2)) @ Matrix.Diagonal((1, spine_sy, 1, 1)) @ rot)
    for k in range(bands):
        x = lx * (-0.32 + 0.64 * k / (bands - 1)) if bands > 1 else 0.0
        sz = rr / (rr + band_r)
        L.add_cyl(bm, rr + band_r, rr + band_r, band_r * 1.8, (0, 0, 0), seg=8, mi=mi_band,
                  matrix=m @ Matrix.Translation((x, y_sp - 0.001, h / 2)) @ Matrix.Diagonal((1, spine_sy, sz, 1)) @ rot)


def bend_verts(vs, fn):
    for v in vs:
        v.co = fn(v.co.copy())


# ================================================================ служебное
def bbox(objs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = -lo
    for ob in objs:
        for v in ob.data.vertices:
            w = ob.matrix_basis @ v.co
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def report(sc):
    objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
    lo, hi = bbox(objs)
    tris = S.tri_count(sc, objs)
    print("TRIS", tris)
    print("BBOX", tuple(round(x, 3) for x in (hi - lo)), "LO", tuple(round(x, 3) for x in lo))
    return tris


def clean_versions(concept_dir, keep):
    for f in glob.glob(concept_dir + "/blender_v*_*.png") + glob.glob(concept_dir + "/cmp_v*.jpg"):
        base = os.path.basename(f)
        if not (base.startswith(f"blender_{keep}_") or base == f"cmp_{keep}.jpg"):
            os.remove(f)


def flat_shade(ob):
    for p in ob.data.polygons:
        p.use_smooth = False


def smooth_shade(ob):
    for p in ob.data.polygons:
        p.use_smooth = True


def bar(bm, pts, side, w, t, mi=0, cap=True):
    """Кованая полоса по точкам pts: прямоугольное сечение, ширина 2w вдоль side (ось, перпендикулярная плоскости
    изгиба), толщина 2t — в плоскости изгиба. Для завитков и волют: ширина не крутится, как у трубки."""
    side = Vector(side).normalized()
    pts = [Vector(p) for p in pts]
    n = len(pts)
    rows = []
    for i in range(n):
        tg = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        nr = side.cross(tg).normalized()
        ww = w(i / (n - 1)) if callable(w) else w
        tt = t(i / (n - 1)) if callable(t) else t
        rows.append([bm.verts.new(pts[i] + side * sx * ww + nr * sy * tt) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    faces = []
    for i in range(n - 1):
        a, b = rows[i], rows[i + 1]
        for j in range(4):
            faces.append(bm.faces.new((a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j])))
    if cap:
        faces.append(bm.faces.new(list(reversed(rows[0]))))
        faces.append(bm.faces.new(rows[-1]))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return [v for r in rows for v in r]
