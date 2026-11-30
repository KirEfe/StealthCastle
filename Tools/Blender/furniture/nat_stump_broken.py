"""Обломанный пень (концепт: ArtSource/Generated/Props/stump_broken/concept.jpg) — замена StumpBroken_Hunyuan.

Высокий пень со сломанной вершиной: рваный край коры зубцами (самый высокий — слева сзади, справа пониже,
спереди — V-выем), внутри светлая расщеплённая древесина и трухлявое дно. У земли ствол расходится корнями,
справа спереди — ярус трутовиков, по коре пятна мха. Габарит — как у старой модели (1,45 × 1,45 × 1,34),
ствол в радиусе капсулы (0,39). Толстый контур — только кора ствола (Trunk); щепа внутри, корни, грибы — тонкий.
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
    R=0.37, taper=0.09, seg=44, nz=14, seed=7,
    bark_amp=0.17, bark_rough=0.035,
    rim=0.96,                                      # средняя высота рваного края
    # пики края: (угол рад, 0 = +X, −π/2 = лицо; добавка высоты; полуширина рад)
    peaks=((2.75, 0.46, 0.45), (0.45, 0.2, 0.36), (1.55, 0.10, 0.3), (-1.45, -0.18, 0.4), (-2.3, 0.05, 0.25)),
    teeth=(0.07, 11), rim_noise=0.05,
    wall=0.075, floor_z=0.62,                      # стенка дупла, дно
    flare=0.15, flare_h=0.16,                      # расширение к корням у земли
    # корни: угол (рад), вынос от оси (м), толщина у ствола, изгиб вбок
    roots=((-1.75, 0.72, 0.19, 0.06), (-0.75, 0.71, 0.18, -0.05), (0.2, 0.72, 0.18, 0.07), (1.2, 0.66, 0.17, -0.06),
           (2.25, 0.72, 0.19, 0.05), (-2.85, 0.70, 0.18, -0.04)),
    root_flat=0.7, root_tip=0.05,
    # трутовики: (угол, высота, радиус)
    brackets=((-0.75, 0.92, 0.085), (-0.92, 0.81, 0.13), (-0.66, 0.71, 0.09), (-1.18, 0.62, 0.14), (-1.85, 0.40, 0.05)),
    bracket_t=0.045,
    moss_cover=0.36, moss_z=(0.15, 0.85),
    ink=0.05, ink_fine=0.02,
)
BARK = (0.47, 0.41, 0.34)
INNER = (0.86, 0.80, 0.68)
RIM = (0.92, 0.87, 0.76)
FLOOR = (0.40, 0.31, 0.22)
MOSS = (0.45, 0.58, 0.14)
FUNGUS = (0.88, 0.84, 0.74)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/stump_broken"
VERSION = "v3"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("StumpBroken")
    col = sc.collection
    m_bark = L.material("NSB_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.75)
    W.moss_paint(m_bark, MOSS, scale=3.5, cover=P['moss_cover'], z_lo=P['moss_z'][0], z_hi=P['moss_z'][1])
    m_in = L.material("NSB_Inner", INNER, tex="T_wood_beam.jpg", tex_mix=0.5)
    m_rim = L.material("NSB_Rim", RIM, tex="T_wood_beam.jpg", tex_mix=0.35)
    m_floor = L.material("NSB_Floor", FLOOR)
    m_fun = L.material("NSB_Fungus", FUNGUS, tex="T_end_grain.jpg", tex_mix=0.45, rough=0.7)
    seed, R = P['seed'], P['R']
    root_angs = [r[0] for r in P['roots']]

    def lobes(a):
        return max(max(0.0, math.cos(a - ra)) ** 6 for ra in root_angs)

    def rfun(a, z):
        base = (R - P['taper'] * z) * W.bark(a, z, seed, amp=P['bark_amp'], rough=P['bark_rough'], fz=0.9, fa=3.0)
        return base + P['flare'] * math.exp(-z / P['flare_h']) * (0.35 + lobes(a))

    tz, tn = P['teeth']

    def ztop(a):
        z = P['rim'] + P['rim_noise'] * 2 * W.wave(a, seed, 2.0)
        for pa, dz, w in P['peaks']:
            d = math.atan2(math.sin(a - pa), math.cos(a - pa))
            z += dz * max(0.0, 1 - abs(d) / w) ** 1.5
        saw = abs(((a * tn / (2 * math.pi)) % 1.0) - 0.5) * 2
        return z - tz * saw

    bm = bmesh.new()
    seg = P['seg']
    out_rows, _ = W.column(bm, seg, P['nz'], lambda a, t: ztop(a) * t ** 1.4, rfun, mi=0, uv_s=1.6, r_uv=R)
    W.fan(bm, out_rows[0], (0, 0, 0), mi=4)          # низ (в землю) — отрезается ниже

    def rin(a, z):
        return (R - P['taper'] * z) - P['wall'] * (1 + 0.4 * W.wave(a, seed + 4, 2.5))
    fz = P['floor_z']
    in_rows, _ = W.column(bm, seg, 7, lambda a, t: ztop(a) - 0.015 - t * (ztop(a) - 0.015 - fz), rin, mi=1, uv_s=1.6, r_uv=R)
    W.bridge(bm, out_rows[-1], in_rows[0], mi=2, uv_s=2.0)
    W.fan(bm, in_rows[-1], (0.02, 0.01, fz - 0.05), mi=3)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    W.to_objects(col, bm, [m_bark, m_in, m_rim, m_floor, m_bark], {"Trunk": {0}, "Splinters": {1, 2, 3}})

    # корни: от ствола вниз-наружу, кончики уходят в землю
    bm = bmesh.new()
    for k, (ang, reach, r0, sway) in enumerate(P['roots']):
        d = Vector((math.cos(ang), math.sin(ang), 0))
        sd = Vector((-d.y, d.x, 0))
        ctrl = [d * 0.14 + Vector((0, 0, 0.5)), d * (R - 0.02) + Vector((0, 0, 0.3)), d * (R + 0.12) + sd * sway * 0.5 + Vector((0, 0, 0.17)),
                d * (R + (reach - R) * 0.65) + sd * sway + Vector((0, 0, 0.08)), d * reach + sd * sway * 0.4 + Vector((0, 0, 0.015))]
        pts = S.spline(ctrl, 0.05)
        n = len(pts)
        radii = [P['root_tip'] + (r0 - P['root_tip']) * (1 - i / (n - 1)) ** 0.9 for i in range(n)]
        W.tube(bm, pts, radii, seg=10, mi=0, flat=P['root_flat'], uv_s=1.6, cap0=True, cap1=True, tip1=0.03, grain=False,
               barkf=lambda a, s, k=k: W.bark(a, s, seed + k, fa=1.2, fz=2.0, amp=0.1))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    W.ground(bm, 0.0)
    W.smooth(L.new_object(col, "Roots", bm, [m_bark]))

    # трутовики ярусом
    bm = bmesh.new()
    for ang, z, r in P['brackets']:
        ra = rfun(ang, z) * 0.93
        W.bracket(bm, (math.cos(ang) * ra, math.sin(ang) * ra, z), (math.cos(ang), math.sin(ang)), r,
                  P['bracket_t'] * (0.7 + r * 3), mi=0, tilt=rnd.uniform(0.05, 0.2), width=1.15)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    L.new_object(col, "Fungi", bm, [m_fun])
    return sc


sc = build()
W.report(sc)
A.preview_ao(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "StumpBroken", P, ("Trunk",), CONCEPT_DIR, target=(0.0, 0.0, 0.6), dist=3.6, views=(-28, 28), height=0.4,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature"})
print("RESULT", result)
