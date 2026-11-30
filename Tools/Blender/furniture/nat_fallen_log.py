"""Поваленное бревно (концепт: ArtSource/Generated/Props/fallen_log/concept.jpg) — замена FallenLog_Hunyuan.

Толстое бревно лежит вдоль X: левый (−X) конец обломан и пуст внутри (дупло со светлой древесиной, рваный край),
правый — спил с кольцами. Спереди вниз к земле уходит обломанный сук. Сверху — две подушки мха, свисающие
на перед, под мхом — кучка бледных грибов. Габарит — как у старой модели (1,42 × 0,92 × 0,73).
Толстый контур — только кора ствола (Log); дупло, сук, мох и грибы — тонкий. Все размеры — в P.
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
from mathutils import Matrix, Vector  # noqa: E402

importlib.reload(L)
importlib.reload(W)

P = dict(
    L=1.39, R=0.33, zc=0.315,          # длина бревна, радиус, высота оси (низ чуть «врос» — срезан по земле)
    seg=48, nz=16, seed=3,
    bark_amp=0.11, bark_rough=0.03,
    jag=(0.07, 0.08, 0.10, 9),        # рваный край дупла: средняя глубина, шум, зубцы (глубина, число)
    flap=(0.12, 1.2, 0.55),           # верхний пласт коры дальше выступает над дуплом: длина, угол (рад, 0 — вверх), ширина
    hollow_depth=0.42, wall=0.075,     # дупло: глубина, толщина стенки
    # сук: точки (мир) от оси бревна к обломанному концу у земли, радиус у бревна → у конца
    branch=((0.32, -0.12, 0.24), (0.31, -0.31, 0.21), (0.27, -0.42, 0.13), (0.23, -0.49, 0.045)),
    branch_r=(0.115, 0.08), branch_tip=0.03,
    # мох: (центр вдоль оси от правого конца, угол центра (0 — верх, − — к лицу), полуразмер вдоль, полу-дуга, толщина)
    moss=((0.86, -0.4, 0.33, 0.30, 0.04), (0.30, -0.05, 0.2, 0.26, 0.035)),
    mush_at=(0.66, -1.35), mush_n=5, mush_h=(0.09, 0.12), mush_rc=(0.036, 0.046),
    ink=0.05, ink_fine=0.02,
)
BARK = (0.52, 0.45, 0.37)
END = (0.86, 0.70, 0.50)
INNER = (0.74, 0.57, 0.37)
RIM = (0.90, 0.76, 0.55)
FLOOR = (0.42, 0.30, 0.20)
MOSS_D, MOSS_L = (0.27, 0.38, 0.10), (0.47, 0.58, 0.18)
MUSH = (0.86, 0.76, 0.58)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/fallen_log"
VERSION = "v4"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("FallenLog")
    col = sc.collection
    m_bark = L.material("NFL_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.75)
    m_end = L.material("NFL_End", END, tex="T_end_grain.jpg", tex_mix=0.7)
    m_in = L.material("NFL_Inner", INNER, tex="T_wood_beam.jpg", tex_mix=0.55)
    m_rim = L.material("NFL_Rim", RIM, tex="T_wood_beam.jpg", tex_mix=0.4)
    m_floor = L.material("NFL_Floor", FLOOR)
    m_moss = W.moss_material("NFL_Moss", MOSS_D, MOSS_L)
    m_mush = L.material("NFL_Mush", MUSH, rough=0.7)

    Ln, R, seed = P['L'], P['R'], P['seed']
    # ось столба (локальная Z) → мир −X; локальная X → вверх, Y → назад. z = 0 — правый спил, z = L — дупло
    M = Matrix.Translation((Ln / 2, 0, P['zc'])) @ Matrix.Rotation(math.radians(-90), 4, 'Y')
    Mr = M.to_3x3()

    def rfun(a, z):
        return R * (1 + 0.03 * math.sin(z * 2.3 + 0.6)) * W.bark(a, z, seed, amp=P['bark_amp'], rough=P['bark_rough'])

    jd, jn, tooth, nt = P['jag']
    fl, fa, fw = P['flap']

    def ztop(a):
        saw = abs(((a * nt / (2 * math.pi)) % 1.0) - 0.5) * 2
        dz = jd + jn * 2 * W.wave(a, seed, 1.6) + tooth * saw
        da = math.atan2(math.sin(a - fa), math.cos(a - fa))
        dz -= fl * max(0.0, 1 - (da / fw) ** 2)          # пласт коры сверху-спереди тянется дальше
        return Ln - max(dz, -0.1)

    bm = bmesh.new()
    seg, nz = P['seg'], P['nz']
    out_rows, out_loc = W.column(bm, seg, nz, lambda a, t: t * ztop(a), rfun, mi=0, uv_s=1.8, r_uv=R, matrix=M)
    # правый спил: кольца, чуть выпуклый
    W.fan(bm, out_rows[0], M @ Vector((0, 0, -0.015)), mi=1,
          uv=W.grain_uv(M @ Vector((0, 0, 0)), Mr @ Vector((1, 0, 0)), Mr @ Vector((0, 1, 0)), R, uv_r=0.46))
    # дупло: стенка внутрь от рваного края до дна
    depth, wall = P['hollow_depth'], P['wall']

    def rin(a, z):
        return R - wall * (1 + 0.35 * W.wave(a, seed + 5, 2.0))
    in_rows, _ = W.column(bm, seg, 6, lambda a, t: ztop(a) - 0.012 - t * (ztop(a) - 0.012 - (Ln - depth)),
                          rin, mi=2, uv_s=1.5, r_uv=R * 0.8, matrix=M)
    W.bridge(bm, out_rows[-1], in_rows[0], mi=3, uv_s=1.5)
    W.fan(bm, in_rows[-1], M @ Vector((0, 0, Ln - depth - 0.03)), mi=4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    W.ground(bm, 0.0)
    objs = W.to_objects(col, bm, [m_bark, m_end, m_in, m_rim, m_floor], {"Log": {0, 1}, "Hollow": {2, 3, 4}})

    # сук: от бревна вниз к земле, обломанный светлый конец
    bm = bmesh.new()
    pts = S.spline(P['branch'], 0.05)
    n = len(pts)
    r0, r1 = P['branch_r']
    radii = [r1 + (r0 - r1) * (1 - i / (n - 1)) ** 1.6 + 0.04 * max(0.0, 1 - i / (n * 0.35)) for i in range(n)]
    W.tube(bm, pts, radii, seg=10, mi=0, mi_end=1, barkf=lambda a, s: W.bark(a, s, seed + 2, fa=1.4, amp=0.07),
           uv_s=1.5, tip1=P['branch_tip'], grain=False, splinter=0.09, seed=seed)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    W.ground(bm, 0.0)
    W.smooth(L.new_object(col, "Branch", bm, [m_bark, m_rim]))

    # мох: подушки по коре сверху, свисают на перед
    def surf_at(a0):
        def surf(x, y):
            a = a0 + y / R
            z = min(max(x, 0.02), Ln - 0.02)
            r = rfun(a, z)
            p = M @ Vector((math.cos(a) * r, math.sin(a) * r, z))
            return p, Mr @ Vector((math.cos(a), math.sin(a), 0))
        return surf
    bm = bmesh.new()
    for k, (zc, a0, hz, ha, th) in enumerate(P['moss']):
        W.moss_patch(bm, surf_at(a0), (zc, 0.0), (hz, ha), seed=seed + k * 3, thick=th, nr=5, na=30, mi=0, edge=0.42)
    L.new_object(col, "Moss", bm, [m_moss])

    # грибы: кучка под мхом спереди
    bm = bmesh.new()
    zc, a0 = P['mush_at']
    for i in range(P['mush_n']):
        z = zc + rnd.uniform(-0.09, 0.09)
        a = a0 + rnd.uniform(-0.25, 0.25)
        r = rfun(a, z)
        base = M @ Vector((math.cos(a) * r * 0.97, math.sin(a) * r * 0.97, z))
        nrm = Mr @ Vector((math.cos(a), math.sin(a), 0))
        up = (nrm * 0.25 + Vector((rnd.uniform(-0.3, 0.3), 0, 1.0))).normalized()
        W.mushroom(bm, base, up, rnd.uniform(*P['mush_h']), rnd.uniform(*P['mush_rc']), mi=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    W.smooth(L.new_object(col, "Mushrooms", bm, [m_mush]))
    return sc


sc = build()
W.report(sc)
A.preview_ao(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "FallenLog", P, ("Log",), CONCEPT_DIR, target=(0.0, -0.1, 0.3), dist=2.9, views=(-48, 35), height=0.75,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature"}, res=(1200, 900))
print("RESULT", result)
