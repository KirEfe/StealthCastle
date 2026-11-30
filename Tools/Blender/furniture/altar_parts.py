"""Доп. детали для алтарей (дополняет furn_lib, его не меняет): трубка по кривой (корни, руны, ленты),
тело вращения (чаша, подсвечник), неровный камень, подсчёт треугольников."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise


def add_tube(bm, pts, radii, ring=8, mi=0, up=None, flat=1.0, cap=True, twist=0.0, phase=0.0):
    """Трубка по ломаной pts. radii — число или список (по точке). up — нормаль плоскости кривой
    (тогда сечение сплюснуто вдоль up в flat раз: рельефная полоска на грани); без up — параллельный перенос.
    phase=π/4 при ring=4 — прямоугольное сечение (лента, полоска): у ромба острые рёбра дают «иглы» контура."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    if not isinstance(radii, (list, tuple)):
        radii = [radii] * n
    tans = []
    for i in range(n):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
        t = b - a
        tans.append(t.normalized() if t.length > 1e-9 else Vector((0, 0, 1)))
    rows = []
    if up is not None:
        up = Vector(up).normalized()
    nrm = None
    for i, (p, t) in enumerate(zip(pts, tans)):
        if up is not None:
            nn = t.cross(up)
            if nn.length < 1e-6:
                nn = t.orthogonal()
            nn.normalize()
            bb = nn.cross(t).normalized()
        else:
            if nrm is None:
                nrm = t.orthogonal().normalized()
            else:
                nrm = (nrm - t * nrm.dot(t))
                nrm = nrm.normalized() if nrm.length > 1e-6 else t.orthogonal().normalized()
            nn = nrm
            bb = t.cross(nn).normalized()
        r = radii[i]
        row = []
        for j in range(ring):
            a = 2 * math.pi * j / ring + twist * i + phase
            off = nn * (math.cos(a) * r) + bb * (math.sin(a) * r * (flat if up is not None else 1.0))
            row.append(bm.verts.new(p + off))
        rows.append(row)
    faces = []
    for i in range(n - 1):
        r0, r1 = rows[i], rows[i + 1]
        for j in range(ring):
            f = bm.faces.new((r0[j], r0[(j + 1) % ring], r1[(j + 1) % ring], r1[j]))
            f.material_index = mi
            faces.append(f)
    if cap:
        for row in (rows[0], rows[-1]):
            f = bm.faces.new(row)
            f.material_index = mi
            faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return [v for row in rows for v in row]


def add_lathe(bm, prof, seg=24, center=(0, 0, 0), mi=0, jitter=0.0, seed=0, close=True):
    """Тело вращения вокруг Z: prof — [(r, z), ...]; r = 0 на концах — полюс (вершина на оси).
    jitter — неровность радиуса (доля), одинаковая вдоль профиля для каждого угла (камень тёсан руками)."""
    rnd = random.Random(seed)
    wob = [1.0 + rnd.uniform(-jitter, jitter) for _ in range(seg)]
    wob = [(wob[i - 1] + 2 * wob[i] + wob[(i + 1) % seg]) / 4 for i in range(seg)]
    c = Vector(center)
    rows = []
    for r, z in prof:
        if r < 1e-6:
            rows.append([bm.verts.new(c + Vector((0, 0, z)))])
        else:
            rows.append([bm.verts.new(c + Vector((math.cos(2 * math.pi * k / seg) * r * wob[k],
                                                  math.sin(2 * math.pi * k / seg) * r * wob[k], z))) for k in range(seg)])
    faces = []
    for a, b in zip(rows[:-1], rows[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        for k in range(seg):
            k1 = (k + 1) % seg
            if len(a) == 1:
                vs = (a[0], b[k1], b[k])
            elif len(b) == 1:
                vs = (a[k], a[k1], b[0])
            else:
                vs = (a[k], a[k1], b[k1], b[k])
            f = bm.faces.new(vs)
            f.material_index = mi
            faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return [v for row in rows for v in row]


def add_rock(bm, size, center, seed=0, subdiv=1, amp=0.25, freq=1.6, mi=0, matrix=None, flat_bottom=True):
    """Неровный камень: икосфера + шумовое смещение; низ подрезан (лежит на земле)."""
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=0.5)
    off = Vector((seed * 7.31, seed * 3.17, seed * 5.53))
    vs = res['verts']
    for v in vs:
        d = v.co.normalized()
        k = 1.0 + amp * noise.noise(d * freq + off)
        co = Vector((d.x * 0.5 * k * size[0], d.y * 0.5 * k * size[1], d.z * 0.5 * k * size[2]))
        if flat_bottom and co.z < -size[2] * 0.25:
            co.z = -size[2] * 0.25 - (co.z + size[2] * 0.25) * 0.15
        if matrix is not None:
            co = matrix @ co
        v.co = co + Vector(center)
    for f in {f for v in vs for f in v.link_faces}:
        f.material_index = mi
    return vs


def noisy(vs, amp, freq=3.0, seed=0, axes=(1, 1, 1)):
    """Сдвиг вершин гладким шумом (обколотый камень, кривая доска)."""
    off = Vector((seed * 1.7, seed * 4.1, seed * 2.9))
    for v in vs:
        d = noise.noise_vector(v.co * freq + off)
        v.co.x += d.x * amp * axes[0]
        v.co.y += d.y * amp * axes[1]
        v.co.z += d.z * amp * axes[2]


def spiral(c, r0, r1, turns, n, phase=0.0, sign=1):
    """Плоская спираль (u, v) от радиуса r0 к r1."""
    out = []
    for i in range(n):
        t = i / (n - 1)
        a = phase + sign * turns * 2 * math.pi * t
        r = r0 + (r1 - r0) * t
        out.append((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r))
    return out


def tri_count(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    tot = 0
    for ob in objs:
        if ob.type != 'MESH':
            continue
        me = ob.evaluated_get(dg).to_mesh()
        tot += sum(len(p.vertices) - 2 for p in me.polygons)
        ob.evaluated_get(dg).to_mesh_clear()
    return tot


def surf_matrix(normal, loc, spin=0.0):
    """Матрица: локальная Z → normal (лепёшка мха, прижатая к грани), поворот spin вокруг нормали."""
    q = Vector(normal).normalized().to_track_quat('Z', 'Y')
    return Matrix.Translation(Vector(loc)) @ q.to_matrix().to_4x4() @ Matrix.Rotation(spin, 4, 'Z')


def add_sheet(bm, fn, nu, nv, thick=0.01, mi=0):
    """Пласт (мох-«ковёр», лента) по сетке: fn(u, v) → (точка, нормаль), u, v ∈ [0, 1]; толщина — внутрь по нормали."""
    front, back = [], []
    for j in range(nv + 1):
        rf, rb = [], []
        for i in range(nu + 1):
            p, n = fn(i / nu, j / nv)
            p, n = Vector(p), Vector(n).normalized()
            rf.append(bm.verts.new(p))
            rb.append(bm.verts.new(p - n * thick))
        front.append(rf)
        back.append(rb)
    faces = []

    def quad(a, b, c, d):
        f = bm.faces.new((a, b, c, d))
        f.material_index = mi
        faces.append(f)
    for j in range(nv):
        for i in range(nu):
            quad(front[j][i], front[j][i + 1], front[j + 1][i + 1], front[j + 1][i])
            quad(back[j][i], back[j + 1][i], back[j + 1][i + 1], back[j][i + 1])
    for i in range(nu):
        quad(front[0][i], back[0][i], back[0][i + 1], front[0][i + 1])
        quad(front[nv][i], front[nv][i + 1], back[nv][i + 1], back[nv][i])
    for j in range(nv):
        quad(front[j][0], front[j + 1][0], back[j + 1][0], back[j][0])
        quad(front[j][nu], back[j][nu], back[j + 1][nu], front[j + 1][nu])
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def preview_ao(sc, dist=0.35):
    """Только для рендера-предпросмотра: мягкие тени от неба (в игре их даёт запечённый AO)."""
    e = sc.eevee
    for k, v in (("use_raytracing", True), ("ray_tracing_method", 'SCREEN'), ("use_fast_gi", True),
                 ("fast_gi_method", 'AMBIENT_OCCLUSION_ONLY'), ("fast_gi_distance", dist), ("use_shadows", True)):
        try:
            setattr(e, k, v)
        except (AttributeError, TypeError):
            pass
