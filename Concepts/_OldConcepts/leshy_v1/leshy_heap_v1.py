"""Леший — груда (02 В1, первое состояние): низкий холм валежника и мха, из тёмной щели спереди смотрят
бледные холодные глаза, сверху торчат рога, сбоку на земле лежит деревянная рука.
Концепт: Concepts/Characters/leshy/leshy_concept.png, слева (вариант B, выбор автора 2026-12-03).

Почему так (читаемость с камеры 38°/15 м): холм — одна крупная выпуклая масса мха с толстым контуром;
поверх — толстые брёвна крест-накрест (тоже толстый контур), их видно издали как «валежник».
Сучья и рога — тонкий контур; рога те же, что у поднявшегося (leshy_parts.antler) — игрок узнаёт его.
Глаза — часть «Glow» (свечение без контура), крупнее, чем на концепте: с 15 м глаз — около 10 пикселей.
Лицо смотрит в −Y, низ на z = 0, центр по X около 0.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402
import altar_parts as A  # noqa: E402
import furn_lib as L  # noqa: E402
import leshy_parts as LP  # noqa: E402

importlib.reload(L)
importlib.reload(A)
importlib.reload(LP)

P = dict(
    mound=(1.30, 1.00, 0.78),      # холм мха: полуоси X, Y, высота (м)
    logs=7, log_r=(0.08, 0.13), log_len=(1.3, 2.1),
    branches=13, branch_len=(0.55, 0.95), branch_r=0.04,
    antler_scale=1.6, antler_x=0.22, antler_y=0.15,
    face=(0.05, -0.86, 0.30), face_size=(0.40, 0.28, 0.44),
    eye_dx=0.095, eye_r=0.062, eye_z=0.37,
    hand=(-0.85, -0.95), seed=11,
    ink=0.05, ink_fine=0.012,
)
MOSS = (0.45, 0.53, 0.24)
MOSS_DK = (0.33, 0.40, 0.18)
WOOD = (0.47, 0.43, 0.38)
WOOD_LT = (0.60, 0.55, 0.47)
FACE = (0.50, 0.55, 0.54)        # лицо серо-бирюзовое дерево, как на концепте
HOLLOW = (0.10, 0.10, 0.12)
EYE = (0.82, 0.95, 1.00)         # холодные глаза: бледно-голубые
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/Concepts/Characters/leshy"


def surf_z(x, y):
    a, b, h = P['mound']
    q = 1.0 - (x / a) ** 2 - (y / b) ** 2
    return h * math.sqrt(q) if q > 0 else 0.0


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("LeshyHeap")
    col = sc.collection
    m_moss = L.material("LH_Moss", MOSS, tex="T_bark_moss.jpg")
    m_moss2 = L.material("LH_MossDark", MOSS_DK, tex="T_bark_moss.jpg")
    m_wood = L.material("LH_Wood", WOOD, tex="T_bark_stump.jpg")
    m_wood2 = L.material("LH_WoodLight", WOOD_LT, tex="T_bark_stump.jpg")
    m_face = L.material("LH_Face", FACE, tex="T_bark_stump.jpg", tex_mix=0.4)
    m_hol = L.material("LH_Hollow", HOLLOW, rough=1.0)
    m_eye = L.material("LH_Eye", EYE, emission=EYE)
    a, b, h = P['mound']

    # --- холм мха: неровный купол, низ на земле ---
    bm = bmesh.new()
    A.add_rock(bm, (a * 2.0, b * 2.0, h * 2.0), (0, 0, 0), seed=3, subdiv=4, amp=0.10, freq=1.3, mi=0, flat_bottom=False)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context='VERTS')
    for v in bm.verts:   # подрезать до земли: края купола ложатся на z = 0
        v.co.z = max(v.co.z, 0.0)
    bmesh.ops.holes_fill(bm, edges=bm.edges[:])
    L.new_object(col, "Mound", bm, [m_moss])

    # --- тёмная щель спереди, лицо в ней, глаза ---
    fx, fy, fz = P['face']
    bm = bmesh.new()
    A.add_rock(bm, (0.85, 0.50, 0.62), (fx, fy + 0.14, fz - 0.02), seed=5, subdiv=2, amp=0.1, mi=0)
    L.new_object(col, "Hollow", bm, [m_hol])
    bm = bmesh.new()
    sx, sy, sz = P['face_size']
    A.add_rock(bm, (sx, sy, sz), (fx, fy, fz), seed=8, subdiv=2, amp=0.06, mi=0, flat_bottom=False)
    for side in (-1, 1):   # надбровья — грустные, к вискам опущены
        A.add_tube(bm, [(fx + side * 0.025, fy - sy * 0.42, P['eye_z'] + 0.075),
                        (fx + side * 0.11, fy - sy * 0.36, P['eye_z'] + 0.045)], 0.022, ring=6, mi=0)
    L.new_object(col, "Face", bm, [m_face])
    bm = bmesh.new()
    for side in (-1, 1):
        L.add_blob(bm, (P['eye_r'] * 2, P['eye_r'] * 1.2, P['eye_r'] * 1.7),
                   (fx + side * P['eye_dx'], fy - sy * 0.47, P['eye_z']), mi=0, subdiv=2)
    L.new_object(col, "Glow_Eyes", bm, [m_eye])

    # --- брёвна: толстые, крест-накрест по куполу; два обрамляют щель ---
    bm = bmesh.new()
    specs = [   # (центр x, y, угол в плане °, длина, радиус, обломан ли конец)
        (-0.10, -0.55, 18, 1.9, 0.12, True), (0.35, -0.50, -40, 1.5, 0.10, True),
        (-0.55, 0.05, 70, 1.6, 0.11, False), (0.45, 0.25, 110, 1.7, 0.12, True),
        (0.0, 0.35, 5, 2.0, 0.13, False), (-0.45, -0.25, -25, 1.4, 0.09, True), (0.70, -0.15, 60, 1.3, 0.09, False),
        (-0.75, -0.55, 35, 1.2, 0.09, True), (0.15, -0.05, -75, 1.5, 0.10, False),
    ][:P['logs']]
    for i, (cx, cy, ang, ln, r, broken) in enumerate(specs):
        d = Vector((math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0.0))
        pts, radii = [], []
        for k in range(5):
            t = k / 4 - 0.5
            x, y = cx + d.x * ln * t, cy + d.y * ln * t
            z = max(surf_z(x, y), 0.0) + r * 0.55 + 0.03 * math.sin(k * 1.7 + i)
            pts.append(Vector((x, y, z)))
            radii.append(r * (1.0 - 0.15 * (k / 4)))
        A.add_tube(bm, pts, radii, ring=8, mi=i % 2)
        if broken:   # обломанный конец — щепа клином
            tip = pts[-1] + (pts[-1] - pts[-2]).normalized() * r * 2.2 + Vector((0, 0, r * 0.4))
            A.add_tube(bm, [pts[-1], tip], [radii[-1] * 0.8, 0.012], ring=5, mi=1)
    L.new_object(col, "Logs", bm, [m_wood, m_wood2])

    # --- сучья: торчат из холма во все стороны, с развилками ---
    bm = bmesh.new()
    n = P['branches']
    for i in range(n):
        ang = 2 * math.pi * i / n + rnd.uniform(-0.25, 0.25)
        if abs(math.degrees(ang) - 270) < 25:   # не закрывать лицо
            ang += math.radians(45)
        rr = rnd.uniform(0.55, 0.85)
        x, y = math.cos(ang) * a * rr, math.sin(ang) * b * rr
        start = Vector((x, y, surf_z(x, y) * 0.7))
        d = Vector((math.cos(ang), math.sin(ang), rnd.uniform(0.25, 0.9)))
        LP.branch(bm, start, d, rnd.uniform(*P['branch_len']), P['branch_r'] * rnd.uniform(0.8, 1.2), mi=0, seed=i,
                  forks=rnd.choice((1, 2, 2)))
    L.new_object(col, "Branches", bm, [m_wood])

    # --- рога: сзади-сверху, из-под мха; те же, что у поднявшегося ---
    bm = bmesh.new()
    for side in (-1, 1):
        base = Vector((side * P['antler_x'], P['antler_y'], surf_z(side * P['antler_x'], P['antler_y']) + 0.06))
        LP.antler(bm, base, (side, 0.15, 0), scale=P['antler_scale'], seed=side + 5, mi=0)
    L.new_object(col, "Antlers", bm, [m_wood2])

    # --- рука на земле слева-спереди: ладонь и четыре длинных пальца-сучка ---
    hx, hy = P['hand']
    bm = bmesh.new()
    A.add_tube(bm, [(hx + 0.45, hy + 0.40, 0.26), (hx + 0.15, hy + 0.10, 0.12), (hx, hy, 0.08)], [0.09, 0.08, 0.07], ring=7, mi=0)
    for k, da in enumerate((-0.6, -0.2, 0.2, 0.55)):
        dd = Vector((math.sin(da) * -1, -math.cos(da), 0)).normalized()
        p0 = Vector((hx, hy, 0.07))
        p1 = p0 + dd * 0.20 + Vector((0, 0, 0.04))
        p2 = p1 + dd * 0.17 + Vector((0, 0, -0.06))
        A.add_tube(bm, [p0, p1, p2], [0.036, 0.028, 0.014], ring=6, mi=0)
    L.new_object(col, "Hand", bm, [m_wood2])

    # --- клочья мха поверх брёвен (тёмный мох) ---
    bm = bmesh.new()
    for i in range(16):
        ang = rnd.uniform(0, 2 * math.pi)
        rr = rnd.uniform(0.1, 0.8)
        x, y = math.cos(ang) * a * rr, math.sin(ang) * b * rr
        if (y < -0.45 and abs(x) < 0.4) or (abs(abs(x) - P['antler_x']) < 0.2 and abs(y - P['antler_y']) < 0.2):
            continue
        A.add_rock(bm, (rnd.uniform(0.40, 0.6), rnd.uniform(0.32, 0.5), 0.36), (x, y, surf_z(x, y) + 0.12),
                   seed=40 + i, subdiv=2, amp=0.38, freq=2.4, mi=0, flat_bottom=False)
    L.new_object(col, "MossClumps", bm, [m_moss2])

    for ob in col.objects:
        if ob.type == 'MESH':
            for poly in ob.data.polygons:   # мягкие формы: гуашь без граней
                poly.use_smooth = True
            if not ob.name.startswith("Glow"):
                L.box_uv(ob, scale=0.8)
    return sc


sc = build()
EXPORT = globals().get("EXPORT") or L.want_export()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("TRIS", A.tri_count(objs))
if "--light" in sys.argv:
    L.render_views = LP.render_light
A.preview_ao(sc)
result = L.finish(sc, "LeshyHeap", P, ("Mound", "Logs"), CONCEPT_DIR, target=(0, 0, 0.45), dist=5.0,
                  views=(-30, 25), height=0.75, version="heap_v6", export=EXPORT,
                  meta={"collider": "box", "ink": "nature"}, glow_prefixes=("Glow",))
print("RESULT", result)
