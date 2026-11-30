"""Колода для колки дров (концепт: ArtSource/Generated/Props/chopping_block/concept.jpg) — замена ChoppingBlock_Hunyuan.

Толстый низкий чурбан: ровный спил с кольцами и трещинами (росписью), кора с продольными пластинами, у земли
расширяется буграми-корнями, понизу мох. В спил вбит топор: лезвие клином уходит в древесину, топорище изгибом
вправо-вверх. Спереди слева у основания — два колотых полена (одно лежит, другое прислонено) и щепки.
Толстый контур — только чурбан (Trunk); топор, поленья и щепки — тонкий. Габарит — как у старой модели
(0,97 × 0,98 × 0,90). Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import altar_parts as A  # noqa: E402
import furn_lib as L  # noqa: E402
import nat_parts_wood as W  # noqa: E402
import yard_parts_utensils as U  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

importlib.reload(L)
importlib.reload(W)
importlib.reload(U)

P = dict(
    R=0.33, taper=0.06, seg=40, nz=10, seed=21,
    bark_amp=0.13, bark_rough=0.03,
    cut_z=0.5, bark_t=0.035, rim_up=0.002, chamfer=0.02, disk_rings=3,
    flare=0.09, flare_h=0.12, lobes=(-2.3, -1.3, -0.35, 0.6, 1.5, 2.5),   # бугры-корни у земли (углы, рад)
    cracks=((-1.2, 0.0, 1.0), (0.4, 0.1, 1.0), (1.9, 0.2, 0.95), (-2.6, 0.3, 0.9), (2.8, 0.05, 0.6)),
    # топор: проушина (x, y, высота над спилом), наклон лезвия (рад, вбок по X), масштаб головы
    eye=(-0.07, -0.02, 0.18), blade_lean=0.1, head_scale=1.6,
    handle=((-0.11, 0.0, 0.0), (0.12, 0.0, 0.0), (0.3, 0.03, 0.075), (0.5, 0.06, 0.19)),   # от проушины
    handle_r=(0.03, 0.034),
    # колотые поленья: вид, радиус, длина, (x, y), поворот вокруг Z (град), подъём оси (град), куда кора (град)
    splits=(("Q", 0.11, 0.3, (-0.36, -0.38), 25, 0, 315), ("T", 0.1, 0.3, (-0.25, -0.33), -70, 62, 270)),
    chips=((-0.1, -0.48, 30), (0.0, -0.5, -40), (-0.19, -0.53, 70)),   # щепки: x, y, поворот (град)
    moss_cover=0.45, moss_z=(0.04, 0.3),
    ink=0.05, ink_fine=0.02,
)
BARK = (0.42, 0.37, 0.30)
END = (0.88, 0.72, 0.48)
SPLIT = (0.86, 0.68, 0.45)
MOSS = (0.38, 0.42, 0.16)
IRON = (0.38, 0.38, 0.40)
EDGE = (0.66, 0.66, 0.64)
HANDLE = (0.56, 0.39, 0.24)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/chopping_block"
VERSION = "v4"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("ChoppingBlock")
    col = sc.collection
    m_bark = L.material("YCB_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.75)
    W.moss_paint(m_bark, MOSS, scale=3.5, cover=P['moss_cover'], z_lo=P['moss_z'][0], z_hi=P['moss_z'][1])
    m_end = L.material("YCB_End", END, tex="T_end_grain.jpg", tex_mix=0.7)
    W.cracked_grain(m_end, "T_chopblock_cut", P['cracks'], seed=P['seed'])
    m_end2 = L.material("YCB_End2", END, tex="T_end_grain.jpg", tex_mix=0.7)
    m_split = L.material("YCB_Split", SPLIT, tex="T_wood_beam.jpg", tex_mix=0.45)
    m_iron = L.material("YCB_Iron", IRON, rough=0.5)
    m_edge = L.material("YCB_Edge", EDGE, rough=0.4)
    m_handle = L.material("YCB_Handle", HANDLE, tex="T_wood_beam.jpg", tex_mix=0.5)
    seed, R = P['seed'], P['R']

    # --- чурбан: кора столбом, бугры у земли, спил кольцами вершин к центру ---
    def lobes(a):
        return max(max(0.0, math.cos(a - la)) ** 6 for la in P['lobes'])

    def rfun(a, z):
        base = (R + P['taper'] * (P['cut_z'] - z)) * W.bark(a, z, seed, amp=P['bark_amp'], rough=P['bark_rough'], fz=0.9, fa=3.2)
        return base + P['flare'] * math.exp(-z / P['flare_h']) * (0.3 + lobes(a))

    def ztop(a):                                       # верх коры — ниже спила на фаску (без излома 90°: контур
        return P['cut_z'] - P['chamfer'] + 0.008 * W.wave(a, seed, 2.0)   # с ровной толщиной вывернул бы кромку)

    bm = bmesh.new()
    uvl = W.uv_layer(bm)
    seg = P['seg']
    out_rows, _ = W.column(bm, seg, P['nz'], lambda a, t: ztop(a) * t ** 1.3, rfun, mi=0, uv_s=1.6, r_uv=R)
    cz, nr = P['cut_z'], P['disk_rings']
    edge = [Vector((v.co.x, v.co.y, 0)) for v in out_rows[-1]]
    ch = []                                            # фаска коры: кромка на 45°
    for v in out_rows[-1]:
        e = Vector((v.co.x, v.co.y, 0))
        q = e * ((e.length - P['chamfer']) / e.length)
        ch.append(bm.verts.new((q.x, q.y, cz + P['rim_up'])))
    W.bridge(bm, out_rows[-1], ch, mi=0, uv_s=1.6)
    rings = []
    for k in range(nr):
        s = 1 - k / nr
        row = []
        for e in edge:
            q = e * ((e.length - P['bark_t']) / e.length) * s
            row.append(bm.verts.new((q.x, q.y, cz)))
        rings.append(row)
    W.bridge(bm, ch, rings[0], mi=0, uv_s=1.6)
    for k in range(nr - 1):
        W.bridge(bm, rings[k], rings[k + 1], mi=1)
    W.fan(bm, rings[-1], (0, 0, cz - 0.004), mi=1)
    guv = W.grain_uv((0, 0, cz), (1, 0, 0), (0, 1, 0), R, uv_r=0.46)
    for f in bm.faces:
        if f.material_index == 1:
            for lp in f.loops:
                lp[uvl].uv = guv(lp.vert)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    W.to_objects(col, bm, [m_bark, m_end], {"Trunk": {0, 1}})

    # --- топор ---
    bm = bmesh.new()
    ex, ey, ez = P['eye']
    eye = Vector((ex, ey, cz + ez))
    lean = P['blade_lean']
    U.axe(bm, eye, (1, 0, 0), (math.sin(lean), 0, -math.cos(lean)), [eye + Vector(p) for p in P['handle']],
          mi_iron=0, mi_edge=1, mi_wood=2, scale=P['head_scale'], handle_r=P['handle_r'])
    ob = L.new_object(col, "Axe", bm, [m_iron, m_edge, m_handle])
    for p in ob.data.polygons:
        p.use_smooth = p.material_index == 2

    # --- колотые поленья и щепки ---
    bm = bmesh.new()
    for i, (kind, r, ln, (x, y), rz, rise, mid) in enumerate(P['splits']):
        M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(rise), 4, 'X')
        zmin = min(q[1] for q in U.piece_poly(kind, r, mid, 36, 0.0)[0])
        U.log_piece(bm, kind, r, (0.0, -zmin), 0.0, ln, mid=mid, mi=(0, 1, 2), n=12, seed=seed + i, matrix=M,
                    tilt=(0.1, 0.1), uv_r=0.48)
    for i, (x, y, rz) in enumerate(P['chips']):
        M = Matrix.Translation((x, y, 0.02)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @             Matrix.Rotation(rnd.uniform(-0.15, 0.15), 4, 'X') @ Matrix.Scale(0.3, 4, Vector((0, 0, 1)))
        U.log_piece(bm, "Q", 0.06, (0.0, 0.0), -0.045, 0.045, mid=-45, mi=(1, 1, 1), n=8, seed=seed + 10 + i, matrix=M)
    ob = L.new_object(col, "Chips", bm, [m_bark, m_split, m_end2])
    return sc


sc = build()
W.report(sc)
A.preview_ao(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "ChoppingBlock", P, ("Trunk",), CONCEPT_DIR, target=(0.0, -0.05, 0.42), dist=3.0, views=(-15, 30),
                  height=0.5, version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature"}, res=(1100, 1000))
print("RESULT", result)
