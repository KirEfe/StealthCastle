"""Куча хвороста (концепт: ArtSource/Generated/Props/brushwood/concept.jpg) — замена Brushwood_Hunyuan.

Невысокая куча серых сухих палок вперехлёст: палки лежат слоями на «куполе» (каждый следующий слой выше и
ближе к центру), у части — короткий боковой сучок, торцы светлые с кольцами. Сверху — несколько сухих
рыжих листьев. Габарит — как у старой модели (1,02 × 1,02 × 0,57).
Контур: прутья тонкие — толстый контур съел бы их, поэтому толстый только у спрятанного внутри ядра (Core),
палки, сучки и листья — тонкий. Все размеры — в P.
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
    seed=5, n=36, ring=(10, 0.34, 0.05),  # палок; нижний венок: число, радиус, разброс — лежат поперёк радиуса на земле
    half=0.49,                         # полуразмер кучи в плане (концы палок внутри)
    H=0.51, Rd=0.72, dome_p=1.7,         # купол, по которому лежат палки: высота верхнего слоя, радиус, плоскость верха
    level0=0.3,                        # высота нижнего слоя (доля H)
    spread=(0.3, 0.6),                 # разброс центров палок: радиус у нижних, доля сжатия к верхним
    length=(0.55, 0.95), radius=(0.022, 0.048), stick_seg=6, step=0.1, smooth=4,
    twig_p=0.4, twig_len=(0.13, 0.24), twig_ang=(0.45, 0.8),
    core=(0.26, 0.22),                   # ядро: радиус, высота
    leaves=((-0.24, 0.06, 0.3), (0.06, 0.2, -0.4), (0.2, -0.12, 0.5), (0.36, -0.3, -0.2)),  # x, y, поворот; ложатся по склону кучи
    leaf_len=(0.2, 0.24), leaf_t=0.008,
    ink=0.05, ink_fine=0.02,
)
WOOD = (0.62, 0.57, 0.50)
END = (0.78, 0.68, 0.53)
CORE = (0.24, 0.22, 0.20)
LEAF = (0.74, 0.47, 0.18)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/brushwood"
VERSION = "v5"


def dome(h, x, y):
    d = math.hypot(x, y) / P['Rd']
    return h * max(0.0, 1 - d ** P['dome_p'])


def leaf(bm, c, yaw, ln, tilt, rnd, mi=0):
    """Сухой лист: лопастной контур, чуть выгнут, тонкая пластина (замкнута — для контура)."""
    n = 28
    rows = []
    m = Matrix.Translation(c) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'X')
    for side in (1, -1):
        row = []
        for j in range(n):
            t = 2 * math.pi * j / n
            r = 1 - 0.32 * (0.5 + 0.5 * math.cos(9 * t)) ** 4
            r *= 1 + 0.25 * math.cos(t)                       # к кончику лист уже и длиннее
            x, y = math.cos(t) * ln * 0.5 * r, math.sin(t) * ln * 0.26 * r
            z = 0.9 * (x * x + y * y) / ln + side * P['leaf_t'] * 0.5 + 0.02 * math.sin(x * 20 + rnd.random())
            row.append(bm.verts.new(m @ Vector((x, y, z))))
        rows.append(row)
    W.fan(bm, rows[0], m @ Vector((0, 0, P['leaf_t'] * 0.5)), mi=mi)
    W.fan(bm, list(reversed(rows[1])), m @ Vector((0, 0, -P['leaf_t'] * 0.5)), mi=mi)
    W.bridge(bm, rows[0], rows[1], mi=mi, uv_s=4.0)


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("Brushwood")
    col = sc.collection
    m_wood = L.material("NBW_Wood", WOOD, tex="T_bark_stump.jpg", tex_mix=0.4)
    m_end = L.material("NBW_End", END, tex="T_end_grain.jpg", tex_mix=0.6)
    m_core = L.material("NBW_Core", CORE)
    m_leaf = L.material("NBW_Leaf", LEAF, rough=0.8)

    # ядро: невидимая под палками масса с толстым контуром
    bm = bmesh.new()
    rc, hc = P['core']
    S.lathe(bm, [(rc, 0.0), (rc * 0.95, hc * 0.4), (rc * 0.72, hc * 0.78), (rc * 0.35, hc * 0.97), (0.0, hc)], seg=16,
            close_bottom=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    W.smooth(L.new_object(col, "Core", bm, [m_core]))

    # палки слоями: каждая следующая лежит на куполе повыше и ближе к центру
    bm = bmesh.new()
    n, hw = P['n'], P['half']
    for k in range(n):
        nr, rr0, rj = P['ring']
        if k < nr:                                            # нижний венок: прикрывает ядро у земли
            f = 0.0
            h = P['H'] * 0.12
            a = 2 * math.pi * k / nr + rnd.uniform(-0.2, 0.2)
            rr = rr0 + rnd.uniform(-rj, rj)
            th = a + math.pi / 2 + rnd.uniform(-0.35, 0.35)
        else:
            f = (k - nr) / (n - nr - 1)
            h = P['H'] * (P['level0'] + (1 - P['level0']) * f)
            sr = P['spread'][0] * (1 - P['spread'][1] * f)
            a = rnd.uniform(0, 2 * math.pi)
            rr = sr * math.sqrt(rnd.random())
            th = rnd.uniform(0, math.pi)
        c = Vector((math.cos(a) * rr, math.sin(a) * rr, 0))
        d = Vector((math.cos(th), math.sin(th), 0))
        ln = rnd.uniform(*P['length'])
        r = rnd.uniform(*P['radius']) * (1.15 - 0.3 * f)
        # укоротить, чтобы концы не вышли за габарит
        for _ in range(20):
            e0, e1 = c - d * ln / 2, c + d * ln / 2
            if max(abs(e0.x), abs(e0.y), abs(e1.x), abs(e1.y)) <= hw - r:
                break
            ln *= 0.92
        m = max(3, int(ln / P['step']) + 1)
        pts = []
        for i in range(m):
            p = c + d * ln * (i / (m - 1) - 0.5)
            pts.append(Vector((p.x, p.y, max(dome(h, p.x, p.y) + r * 0.8, r))))
        for _ in range(P['smooth']):                          # палка почти прямая: сгладить прогиб
            pts = [pts[0]] + [Vector((q.x, q.y, (pts[i - 1].z + q.z * 2 + pts[i + 1].z) / 4))
                              for i, q in enumerate(pts) if 0 < i < m - 1] + [pts[-1]]
        radii = [r * (1 - 0.18 * i / (m - 1)) for i in range(m)]
        W.tube(bm, pts, radii, seg=P['stick_seg'], mi=0, mi_end=1, uv_s=2.0, seed=k,
               barkf=lambda aa, s, k=k: W.bark(aa, s, k, fa=1.0, fz=3.0, amp=0.06, rough=0.02),
               splinter=0.03 if rnd.random() < 0.3 else 0.0)
        if rnd.random() < P['twig_p']:
            i0 = rnd.randint(1, m - 2)
            ang = rnd.uniform(*P['twig_ang']) * rnd.choice((-1, 1))
            td = Vector((d.x * math.cos(ang) - d.y * math.sin(ang), d.x * math.sin(ang) + d.y * math.cos(ang), 0.25)).normalized()
            if rnd.random() < 0.5:
                td = Vector((-td.x, -td.y, td.z))
            tl = rnd.uniform(*P['twig_len'])
            p0 = pts[i0]
            tp = [p0, p0 + td * tl * 0.5, p0 + td * tl + Vector((0, 0, 0.02))]
            tp = [Vector((q.x, q.y, min(q.z, P['H'] + 0.03))) for q in tp]
            W.tube(bm, tp, [r * 0.42, r * 0.33, r * 0.22], seg=5, mi=0, mi_end=1, uv_s=2.0, tip1=0.015, grain=False)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    W.ground(bm, 0.0)
    W.smooth(L.new_object(col, "Sticks", bm, [m_wood, m_end]))

    # сухие листья поверх
    bm = bmesh.new()
    for x, y, spin in P['leaves']:
        z = dome(P['H'], x, y) + 0.04
        phi = math.atan2(y, x)
        e = 0.03
        slope = (dome(P['H'], x, y) - dome(P['H'], x + math.cos(phi) * e, y + math.sin(phi) * e)) / e
        leaf(bm, Vector((x, y, z)), phi - math.pi / 2 + spin, rnd.uniform(*P['leaf_len']), -math.atan(slope), rnd)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    L.new_object(col, "Leaves", bm, [m_leaf])
    return sc


sc = build()
W.report(sc)
W.ink_like_unity()
A.preview_ao(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "Brushwood", P, ("Core",), CONCEPT_DIR, target=(0.0, 0.0, 0.2), dist=2.7, views=(0, 40), height=0.72,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature"}, res=(1200, 900))
print("RESULT", result)
