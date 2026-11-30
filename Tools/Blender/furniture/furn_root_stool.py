"""Табурет из корня (концепт: Concepts/Furniture/furn_root_stool.jpg, папка ArtSource: furn_root_stool).

Круглое сиденье-спил с годовыми кольцами (T_end_grain) и расписным боком (бирюзовая волна, охристые точки),
под ним — короткий ствол и четыре перекрученных корня-ноги с завитками-«ступнями» и мхом.
Предмет мелкий — контур везде тонкий (frame_prefixes пустой). Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import bpy  # noqa: E402
import furn_lib as L  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

importlib.reload(L)

P = dict(
    H=0.45,                         # верх сиденья
    seat_r=0.18, seat_t=0.09,        # радиус и толщина спила
    seat_seg=40,
    cracks=(-1.2, 0.9, 2.6),        # углы трещин-зарубок по краю (рад)
    trunk_r=(0.075, 0.05), trunk_h=0.1,
    # ноги: угол выхода (рад, 0 = +X), радиус у ступни, изгиб вбок, толщина (верх, низ)
    # передняя нога — две косы-пряди (braid), остальные — одиночные корни с коленом
    legs=((-1.57, 0.15, 0.03, 0.04, 0.034), (3.45, 0.19, -0.05, 0.04, 0.03), (-0.31, 0.19, 0.05, 0.04, 0.03),
          (1.65, 0.16, 0.04, 0.037, 0.028)),
    braid_turns=1.3, braid_off=0.03, 
    ridge_amp=0.32, ridges=4, twist=16.0,   # перекрученность корней (жилы и их закрутка, рад/м)
    moss=12, seed=5,
    wave_n=9, wave_amp=0.011, wave_w=0.0065, dot_r=0.012,  # роспись бока
    ink_fine=0.008,
)
WOOD = (0.92, 0.56, 0.22)
TOP = (1.0, 0.64, 0.30)
ROOT = (0.92, 0.58, 0.22)
TEAL = (0.42, 0.64, 0.60)
OCHRE = (0.95, 0.72, 0.32)
MOSS = (0.46, 0.56, 0.18)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/furn_root_stool"
VERSION = "v7"


# ---------------------------------------------------------------- помощники (свои, furn_lib не трогаем)
def catmull(ctrl, n):
    c = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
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


def tube(bm, pts, radii, seg=10, mi=0, ridges=0, ridge_amp=0.0, twist=0.0, jitter=0.0, rnd=None,
         cap0=True, cap1=True, uv_twist=0.0, v_scale=1.0, smooth=True):
    """Трубка вдоль ломаной pts (радиусы по точкам): корень, ветка, ножка. Жилы ridges закручиваются на twist рад/м.
    Развёртка своя: U — вокруг (0..1), V — вдоль (метры × v_scale)."""
    uvl = uv_layer(bm)
    n = len(pts)
    tans = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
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
        for j in range(seg):
            a = 2 * math.pi * j / seg
            fade = min(1.0, i / 2, (n - 1 - i) / 2)     # к концам жилы гаснут: ровный торец без шипов контура
            r = radii[i] * (1 + fade * ridge_amp * math.cos(ridges * a + twist * s))
            if jitter and rnd and 0 < i < n - 1:
                r *= 1 + rnd.uniform(-jitter, jitter)
            row.append(bm.verts.new(pts[i] + (nrm * math.cos(a) + bn * math.sin(a)) * r))
        rows.append(row)
        svals.append(s)
    faces = []
    for i in range(n - 1):
        for j in range(seg):
            j1 = (j + 1) % seg
            f = bm.faces.new((rows[i][j], rows[i][j1], rows[i + 1][j1], rows[i + 1][j]))
            f.material_index = mi
            f.smooth = smooth
            s0, s1 = svals[i], svals[i + 1]
            for lp, uv in zip(f.loops, ((j / seg + uv_twist * s0, s0 * v_scale), ((j + 1) / seg + uv_twist * s0, s0 * v_scale),
                                        ((j + 1) / seg + uv_twist * s1, s1 * v_scale), (j / seg + uv_twist * s1, s1 * v_scale))):
                lp[uvl].uv = uv
            faces.append(f)
    for flag, row in ((cap0, rows[0]), (cap1, rows[-1])):
        if flag:
            f = bm.faces.new(row)
            f.material_index = mi
            res = bmesh.ops.poke(bm, faces=[f])           # торец веером: плоский n-угольник давал шипы контура
            faces.extend(res['faces'])
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return [v for row in rows for v in row]


def mth(nt, op, a, b=None):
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


def paint(m, layers):
    """Роспись поверх цвета материала (до умножения на текстуру): layers — [(цвет sRGB, fn(nt, u, v) → маска 0..1)].
    Запекается в атлас вместе с цветом — в Unity придёт готовой текстурой."""
    nt = m.node_tree
    mul = next((n for n in nt.nodes if n.type == 'MIX_RGB' and n.blend_type == 'MULTIPLY'), None)
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    target = mul.inputs['Color1'] if mul else bs.inputs['Base Color']
    rgb = nt.nodes.new('ShaderNodeRGB')
    rgb.outputs[0].default_value = tuple(target.default_value)
    cur = rgb.outputs[0]
    uvn = nt.nodes.new('ShaderNodeUVMap')
    uvn.uv_map = "UVMap"
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(uvn.outputs['UV'], sep.inputs[0])
    u, v = sep.outputs[0], sep.outputs[1]
    for col, fn in layers:
        mix = nt.nodes.new('ShaderNodeMixRGB')
        mix.blend_type = 'MIX'
        nt.links.new(fn(nt, u, v), mix.inputs['Fac'])
        nt.links.new(cur, mix.inputs['Color1'])
        mix.inputs['Color2'].default_value = (*L.srgb(col), 1.0)
        cur = mix.outputs['Color']
    nt.links.new(cur, target)


def tri_count(sc):
    with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
        dg = bpy.context.evaluated_depsgraph_get()
    n = 0
    for o in sc.collection.all_objects:
        if o.type != 'MESH':
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        n += sum(len(p.vertices) - 2 for p in me.polygons)
        ev.to_mesh_clear()
    return n


# ---------------------------------------------------------------- предмет
def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("RootStool")
    col = sc.collection
    m_top = L.material("RS_Top", TOP, tex="T_end_grain.jpg", tex_mix=0.75)
    m_side = L.material("RS_Side", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_root = L.material("RS_Root", ROOT, tex="T_bark_stump.jpg", tex_mix=0.78)
    m_moss = L.material("RS_Moss", MOSS)

    H, R, T = P['H'], P['seat_r'], P['seat_t']
    zb = H - T

    # --- роспись: на боку — бирюзовая волна и охристые точки, сверху — бирюзовое кольцо у края ---
    wn, wa, ww = P['wave_n'], P['wave_amp'], P['wave_w']
    zc = zb + T * 0.5

    def wave(nt, u, v):
        s = mth(nt, 'SINE', mth(nt, 'MULTIPLY', u, 2 * math.pi * wn))
        return mth(nt, 'LESS_THAN', mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', v, mth(nt, 'ADD', mth(nt, 'MULTIPLY', s, wa), zc))), ww)

    def dots(nt, u, v):
        # точки в «ямках» волны: по u — посередине между гребнями, по v — над/под волной попеременно
        fu = mth(nt, 'SUBTRACT', mth(nt, 'FRACT', mth(nt, 'MULTIPLY', u, wn)), 0.25)
        du = mth(nt, 'MULTIPLY', fu, 2 * math.pi * R / wn)           # в метрах по окружности
        dv = mth(nt, 'SUBTRACT', v, zc - wa * 2.6)
        d = mth(nt, 'ADD', mth(nt, 'MULTIPLY', du, du), mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', dv, 1.6), mth(nt, 'MULTIPLY', dv, 1.6)))
        fu2 = mth(nt, 'SUBTRACT', mth(nt, 'FRACT', mth(nt, 'MULTIPLY', u, wn)), 0.75)
        du2 = mth(nt, 'MULTIPLY', fu2, 2 * math.pi * R / wn)
        dv2 = mth(nt, 'SUBTRACT', v, zc + wa * 2.6)
        d2 = mth(nt, 'ADD', mth(nt, 'MULTIPLY', du2, du2), mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', dv2, 1.6), mth(nt, 'MULTIPLY', dv2, 1.6)))
        return mth(nt, 'MAXIMUM', mth(nt, 'LESS_THAN', d, P['dot_r'] ** 2), mth(nt, 'LESS_THAN', d2, P['dot_r'] ** 2))
    paint(m_side, [(TEAL, wave), (OCHRE, dots)])

    uv_r = 0.44   # сиденье R → радиус 0.44 в текстуре спила (без тёмной коры по краю)

    def ring(nt, u, v):
        du, dv = mth(nt, 'SUBTRACT', u, 0.5), mth(nt, 'SUBTRACT', v, 0.5)
        d = mth(nt, 'SQRT', mth(nt, 'ADD', mth(nt, 'MULTIPLY', du, du), mth(nt, 'MULTIPLY', dv, dv)))
        return mth(nt, 'LESS_THAN', mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', d, uv_r * 0.87)), 0.02)
    paint(m_top, [(TEAL, ring)])

    # --- сиденье: неровный спил с фаской и зарубками-трещинами ---
    bm = bmesh.new()
    uvl = uv_layer(bm)
    seg = P['seat_seg']
    prof = [(H, -0.016), (H - 0.006, -0.004), (H - 0.02, 0.0), (zb + T * 0.5, 0.004), (zb + 0.016, -0.002), (zb, -0.02)]
    rows = []
    for z, dr in prof:
        row = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            r = R * (1 + 0.025 * math.sin(3 * a + 0.7) + 0.012 * math.sin(7 * a)) + dr
            for c in P['cracks']:
                if abs(math.atan2(math.sin(a - c), math.cos(a - c))) < math.pi / seg:
                    r -= 0.014
            row.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, z + 0.004 * math.sin(2 * a))))
        rows.append(row)
    for i in range(len(rows) - 1):
        for j in range(seg):
            j1 = (j + 1) % seg
            f = bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j1], rows[i][j1]))
            f.material_index = 1
            f.smooth = True
            for lp, (jj, ii) in zip(f.loops, ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))):
                lp[uvl].uv = (jj / seg, prof[ii][0])
    ctop = bm.verts.new((0, 0, H + 0.003))
    cbot = bm.verts.new((0, 0, zb))
    for j in range(seg):
        j1 = (j + 1) % seg
        f = bm.faces.new((ctop, rows[0][j], rows[0][j1]))
        f.material_index = 0
        for lp in f.loops:
            co = lp.vert.co
            lp[uvl].uv = (0.5 + co.x / R * uv_r, 0.5 + co.y / R * uv_r)
        f = bm.faces.new((cbot, rows[-1][j1], rows[-1][j]))
        f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    L.new_object(col, "Seat", bm, [m_top, m_side])

    # --- ствол под сиденьем и корни-ноги ---
    bm = bmesh.new()
    r0, r1 = P['trunk_r']
    tz0 = zb + 0.02
    tz1 = zb - P['trunk_h']
    pts = catmull([Vector((0, 0, tz0)), Vector((0.005, -0.003, (tz0 + tz1) / 2)), Vector((0, 0, tz1))], 6)
    tube(bm, pts, [r0 + (r1 - r0) * i / 5 for i in range(6)], seg=12, ridges=P['ridges'] + 1, ridge_amp=P['ridge_amp'],
         twist=P['twist'], uv_twist=0.8, v_scale=2.0)
    for k, (ang, foot_r, side, ra, rb) in enumerate(P['legs']):
        d = Vector((math.cos(ang), math.sin(ang), 0))
        sd = Vector((-d.y, d.x, 0))
        ctrl = [Vector((0, 0, zb + 0.01)) + d * 0.04,
                Vector((0, 0, zb - 0.06)) + d * 0.11 + sd * side * 0.3,
                Vector((0, 0, 0.2)) + d * 0.13 + sd * side,
                Vector((0, 0, 0.1)) + d * (foot_r - 0.05) - sd * side * 0.5,
                Vector((0, 0, 0.035)) + d * foot_r,
                Vector((0, 0, 0.03)) + d * (foot_r + 0.06) + sd * side * 0.3,
                Vector((0, 0, 0.05)) + d * (foot_r + 0.085)]
        n = 22
        pts = catmull(ctrl, n)
        radii = []
        for i in range(n):
            t = i / (n - 1)
            r = ra + (rb - ra) * t + 0.007 * math.sin(t * 11 + k)
            if t > 0.82:
                r *= 1 - (t - 0.82) * 2.4      # кончик завитка тоньше
            radii.append(r)
        sgn = 1 if k % 2 else -1
        if k == 0:
            # перекрученная пара: две пряди вьются вокруг общей оси
            tt = Vector((0, 0, 1))
            for strand in (0, 1):
                ps = []
                for i, p in enumerate(pts):
                    t = i / (n - 1)
                    a = strand * math.pi + t * 2 * math.pi * P['braid_turns']
                    off = P['braid_off'] * (1 - 0.5 * max(t - 0.75, 0) * 4)
                    tg = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
                    e1 = tg.cross(sd).normalized()          # смещение пряди — поперёк оси (на ступне ось горизонтальна)
                    ps.append(p + (e1 * math.cos(a) + sd * math.sin(a)) * off)
                tube(bm, ps, [r * 0.58 for r in radii], seg=10, ridges=3, ridge_amp=P['ridge_amp'], twist=P['twist'],
                     jitter=0.04, rnd=rnd, uv_twist=1.2, v_scale=2.0)
        else:
            tube(bm, pts, radii, seg=12, ridges=P['ridges'], ridge_amp=P['ridge_amp'], twist=P['twist'] * sgn,
                 jitter=0.04, rnd=rnd, uv_twist=1.2 * sgn, v_scale=2.0)
        # мох: на верхней стороне изгибов
        for _ in range(P['moss'] // len(P['legs'])):
            i = rnd.randrange(3, int(n * 0.55))
            p = pts[i]
            L.add_blob(bm, (rnd.uniform(0.04, 0.06), rnd.uniform(0.03, 0.045), 0.022),
                       p + d * radii[i] * 0.7 + Vector((0, 0, radii[i] * 0.5)), 1,
                       matrix=L.rot_matrix(rz=ang, ry=rnd.uniform(-0.4, 0.4)), subdiv=2)
    L.new_object(col, "Roots", bm, [m_root, m_moss])
    for f in col.objects["Roots"].data.polygons:
        f.use_smooth = True
    return sc


sc = build()
print("TRIS", tri_count(sc))
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "RootStool", P, (), CONCEPT_DIR, target=(0, 0, 0.21), dist=1.45, views=(-28, 28), height=0.5,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "sockets": {}})
print("RESULT", result)
