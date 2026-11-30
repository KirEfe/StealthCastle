"""Пень со спилом (концепт: ArtSource/Generated/Stump/concept_v1/concept.jpg) — замена Stump_Hunyuan.

Низкий толстый пень: ровный спил с кольцами и радиальными трещинами, кора — тонкой каймой по краю,
сзади слева над спилом торчит язык коры. У земли ствол расширяется и уходит длинными извилистыми
корнями-пальцами (у концов — короткие отростки). Справа-спереди по коре мох, у основания спереди два грибка.
Габарит — как у старой модели (1,94 × 2,0 × 0,8), ствол в радиусе капсулы (0,34).
Толстый контур — только ствол со спилом (Trunk); корни и грибы — тонкий. Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import altar_parts as A  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
import nat_parts_wood as W  # noqa: E402
from mathutils import Vector  # noqa: E402

importlib.reload(L)
importlib.reload(W)

P = dict(
    R=0.385, taper=0.08, seg=48, nz=12, seed=11,
    bark_amp=0.11, bark_rough=0.025, bark_top=(0.2, 0.25),   # борозды коры к краю спила мельче (доля, зона м): иначе контур даёт «плавники»
    cut_z=0.745, bark_t=0.035, rim_up=0.012,        # высота спила, толщина каймы коры, кайма чуть выше спила
    lip=(2.0, 0.34, 0.05, 0.12),                     # язык коры над спилом (отдельно, тонкий контур): угол (рад, 0 = +X,
                                                     # −π/2 = лицо), ширина, толщина, высота
    # трещины спила росписью: угол, от / до доли радиуса
    cracks=((-1.6, 0.05, 1.0), (-0.3, 0.2, 0.95), (0.95, 0.1, 0.9), (2.45, 0.3, 1.0), (-2.55, 0.15, 0.8), (1.9, 0.45, 0.85)),
    disk_rings=4,
    flare=0.13, flare_h=0.2,                        # расширение к корням у земли
    # корни: угол, вынос от оси (м), толщина у ствола, извив вбок (м), отросток у конца (угол отклонения рад, 0 — нет)
    roots=((-2.02, 0.98, 0.2, 0.10, 0.6), (-1.12, 1.0, 0.2, -0.09, -0.55), (-0.42, 0.88, 0.17, 0.08, 0.0),
           (0.18, 0.97, 0.18, -0.08, 0.5), (0.95, 0.9, 0.16, 0.09, 0.0), (1.62, 0.98, 0.16, -0.07, -0.5),
           (2.35, 0.88, 0.16, 0.08, 0.0), (2.95, 0.97, 0.18, -0.09, 0.5), (-2.62, 0.86, 0.17, 0.07, 0.0)),
    root_flat=0.55, root_tip=0.022, root_seg=8,
    fork=(0.3, 0.035),                               # отросток: длина, толщина
    mush=((-1.57, 0.075, 0.028), (-1.47, 0.05, 0.018)),  # грибки: угол, высота, радиус шляпки
    moss_cover=0.5, moss_z=(0.15, 0.8), moss_side=(1.0, -0.2),
    ink=0.05, ink_fine=0.02,
)
BARK = (0.53, 0.45, 0.37)
END = (0.90, 0.72, 0.50)
MOSS = (0.42, 0.52, 0.16)
MUSH = (0.55, 0.43, 0.32)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Stump/concept_v1"
VERSION = "v6"


def build():
    sc = L.work_scene("Stump")
    col = sc.collection
    m_bark = L.material("NST_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.75)
    W.moss_paint(m_bark, MOSS, scale=3.5, cover=P['moss_cover'], z_lo=P['moss_z'][0], z_hi=P['moss_z'][1],
                 side=P['moss_side'], side_rng=(-0.05, 0.35))
    m_end = L.material("NST_End", END, tex="T_end_grain.jpg", tex_mix=0.7)
    W.cracked_grain(m_end, "T_stump_cut", P['cracks'], seed=P['seed'])
    m_mush = L.material("NST_Mush", MUSH, rough=0.7)
    seed, R = P['seed'], P['R']
    root_angs = [r[0] for r in P['roots']]

    def lobes(a):
        return max(max(0.0, math.cos(a - ra)) ** 8 for ra in root_angs)

    def rfun(a, z):
        kt, zt = P['bark_top']
        fade = 1 - (1 - kt) * min(1.0, max(0.0, (z - (P['cut_z'] - zt)) / zt))
        base = (R + P['taper'] * (P['cut_z'] - z)) * W.bark(a, z, seed, amp=P['bark_amp'] * fade, rough=P['bark_rough'] * fade,
                                                            fz=0.9, fa=3.2)
        return base + P['flare'] * math.exp(-z / P['flare_h']) * (0.3 + lobes(a))

    def ztop(a):
        return P['cut_z'] + P['rim_up'] + 0.008 * W.wave(a, seed, 2.0)

    bm = bmesh.new()
    uvl = W.uv_layer(bm)
    seg = P['seg']
    out_rows, _ = W.column(bm, seg, P['nz'], lambda a, t: ztop(a) * t ** 1.25, rfun, mi=0, uv_s=1.6, r_uv=R)

    # спил: кольца вершин от каймы к центру, трещины — бороздки вдоль радиусов
    cz, nr = P['cut_z'], P['disk_rings']
    edge = [Vector((v.co.x, v.co.y, 0)) for v in out_rows[-1]]
    rings = []
    for k in range(nr):
        s = 1 - k / nr
        row = []
        for j in range(seg):
            e = edge[j]
            p = e * ((e.length - P['bark_t']) / e.length) * s
            row.append(bm.verts.new((p.x, p.y, cz)))
        rings.append(row)
    W.bridge(bm, out_rows[-1], rings[0], mi=0, uv_s=1.6)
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

    # корни: из ствола вниз-наружу извилисто, концы прижаты к земле, у части — отросток
    bm = bmesh.new()
    rs = P['root_seg']
    for k, (ang, reach, r0, sway, fork) in enumerate(P['roots']):
        d = Vector((math.cos(ang), math.sin(ang), 0))
        sd = Vector((-d.y, d.x, 0))
        ctrl = [d * 0.15 + Vector((0, 0, 0.4)), d * (R + 0.04) + Vector((0, 0, 0.25)),
                d * (R + 0.24) + sd * sway * 0.4 + Vector((0, 0, 0.12)),
                d * (R + (reach - R) * 0.45) - sd * sway * 0.15 + Vector((0, 0, 0.08)),
                d * (R + (reach - R) * 0.75) + sd * sway * 0.7 + Vector((0, 0, 0.045)),
                d * reach + sd * sway * 0.3 + Vector((0, 0, 0.015))]
        pts = S.spline(ctrl, 0.055)
        n = len(pts)
        radii = [P['root_tip'] + (r0 - P['root_tip']) * (1 - i / (n - 1)) ** 0.65 for i in range(n)]
        W.tube(bm, pts, radii, seg=rs, mi=0, flat=P['root_flat'], uv_s=1.6, cap0=True, cap1=True, tip1=0.03, grain=False, unfold=True,
               barkf=lambda a, s, k=k: W.bark(a, s, seed + k, fa=1.2, fz=2.0, amp=0.1))
        if fork:
            i0 = int(n * 0.62)
            p0 = pts[i0]
            t = (pts[i0 + 1] - pts[i0 - 1]).normalized()
            t = Vector((t.x, t.y, 0)).normalized()
            fd = Vector((t.x * math.cos(fork) - t.y * math.sin(fork), t.x * math.sin(fork) + t.y * math.cos(fork), 0))
            fl, fr = P['fork']
            fpts = S.spline([p0, p0 + fd * fl * 0.5 + Vector((0, 0, -0.01)), p0 + fd * fl + t * 0.05 + Vector((0, 0, -p0.z + 0.012))], 0.05)
            W.tube(bm, fpts, [fr * (1 - 0.55 * i / (len(fpts) - 1)) for i in range(len(fpts))], seg=6, mi=0,
                   flat=P['root_flat'], uv_s=1.6, cap0=True, cap1=True, tip1=0.02, grain=False)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    W.ground(bm, 0.0)
    W.smooth(L.new_object(col, "Roots", bm, [m_bark]))

    # язык коры над спилом сзади слева: изогнутая пластина, нижняя половина — в стволе
    la, lw, lt, lh = P['lip']
    bm = bmesh.new()
    rr = rfun(la, P['cut_z']) - lt * 0.6
    o = Vector((math.cos(la), math.sin(la), 0))
    tg = Vector((-o.y, o.x, 0))
    from mathutils import Matrix
    m = Matrix((tg, o, Vector((0, 0, 1)))).transposed().to_4x4() @ Matrix.Rotation(-0.12, 4, 'X')
    S.pillow(bm, (lw, lt, lh), center=o * rr + Vector((0, 0, P['cut_z'])), e_side=0.6, e_top=0.5, nu=12, nv=6, mi=0, matrix=m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    W.smooth(L.new_object(col, "BarkLip", bm, [m_bark]))

    # грибки у основания спереди
    bm = bmesh.new()
    for ang, h, rc in P['mush']:
        r = rfun(ang, 0.02) * 0.98
        W.mushroom(bm, (math.cos(ang) * r, math.sin(ang) * r, 0.03), (0.1 * math.cos(ang), 0.1 * math.sin(ang), 1.0), h, rc, mi=0, seg=10)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    W.ground(bm, 0.0)
    W.smooth(L.new_object(col, "Mushrooms", bm, [m_mush]))
    return sc


sc = build()
W.report(sc)
W.ink_like_unity()
A.preview_ao(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "Stump", P, ("Trunk",), CONCEPT_DIR, target=(0.0, 0.0, 0.3), dist=4.4, views=(0, 40), height=0.62,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature"}, res=(1200, 900))
print("RESULT", result)
