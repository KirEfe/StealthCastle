"""Полати дома в пне и стремянка к ним — вместо блокинга HomeStump3D (тёмные щиты перил, квадратные столбы).

Стиль — как дом и мебель: медовое дерево, перила из жерди на кривых сучковатых балясинах (как у перил с концепта
лестницы), бревно-кромка по краю настила, круглые столбы с подкосами, балки под настилом, пучки трав.
Настил и его коллайдер остаются от блокинга; набор — только вид (коллайдера нет).

Координаты набора: начало — центр пня на уровне пола комнаты; точка на угле a и радиусе r — (r·cos a, r·sin a)
(в Unity это HomeStump3D.P(a, r)). Ставится HomeDressing.asset: «кольцо», угол 0, радиус 0, без поворота.
Размеры дуги — копия констант HomeStump3D (PolatiFrom/To, PolatiRIn, PolatiH, RIn): поменяют там — поменять в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402

importlib.reload(L)
importlib.reload(S)

P = dict(
    a_from=10.0, a_to=85.0, r_in=2.0, r_wall=5.0, deck=2.6, deck_t=0.15,   # = HomeStump3D
    gap=(54.0, 66.0),                       # проём перил у стремянки (как в блокинге)
    fascia_r=0.11,                          # бревно-кромка
    rail_h=0.95, rail_r=0.045, bal_r=0.03, bal_step=0.48,
    posts=(12.0, 47.5, 83.0), post_r=0.1,   # столбы (как в блокинге: PolatiFrom+2, середина, PolatiTo-2)
    joist_step=12.5,                        # балки под настилом, градусы
    herbs=(24.0, 36.0, 71.0),               # пучки трав под кромкой
    ladder_w=0.5, ladder_base=-0.35, ladder_top=0.35, ladder_over=0.55, rung_step=0.32,
    seed=11, ink_fine=0.012,
)
WOOD = (0.84, 0.53, 0.22)
WOOD_DARK = (0.62, 0.38, 0.18)
HERB = [(0.55, 0.68, 0.36), (0.82, 0.72, 0.40), (0.48, 0.64, 0.52)]
TWINE = (0.76, 0.68, 0.52)
OUT = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/polati_kit"


def pol(a, r, z):
    a = math.radians(a)
    return Vector((r * math.cos(a), r * math.sin(a), z))


def arc(a0, a1, r, z, step=0.25):
    n = max(2, int(abs(math.radians(a1 - a0)) * r / step))
    return [pol(a0 + (a1 - a0) * i / n, r, z) for i in range(n + 1)]


def build_kit(rnd):
    sc = L.work_scene("PolatiKit")
    col = sc.collection
    m_wood = L.material("PK_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_dark = L.material("PK_WoodDark", WOOD_DARK, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_herbs = [L.material(f"PK_Herb{i}", c) for i, c in enumerate(HERB)]
    m_twine = L.material("PK_Twine", TWINE)
    d, rin = P['deck'], P['r_in']

    # Бревно-кромка по краю настила (закрывает торец блокинга)
    bm = bmesh.new()
    pts = arc(P['a_from'] - 1.5, P['a_to'] + 1.5, rin - 0.04, d - P['deck_t'] * 0.55, 0.2)
    for i, p in enumerate(pts):
        p.z += 0.015 * math.sin(i * 1.3)
    S.tube(bm, pts, lambda u: P['fascia_r'] * (1 + 0.08 * math.sin(u * 17)), sides=8)
    L.new_object(col, "Fascia", bm, [m_wood])

    # Балки под настилом
    bm = bmesh.new()
    a = P['a_from'] + 4
    while a < P['a_to'] - 2:
        p0, p1 = pol(a, rin + 0.05, 0), pol(a, P['r_wall'] - 0.05, 0)
        mid = (p0 + p1) / 2
        L.add_cube(bm, ((p1 - p0).length, 0.12, 0.13), (0, 0, 0), 0,
                   Matrix.Translation(Vector((mid.x, mid.y, d - P['deck_t'] - 0.065))) @ Matrix.Rotation(math.radians(a), 4, 'Z'))
        a += P['joist_step']
    L.new_object(col, "Joists", bm, [m_dark])

    # Столбы: круглые, чуть кривые, с расширением у пола и подкосами под кромку
    bm = bmesh.new()
    for k, a in enumerate(P['posts']):
        base = pol(a, rin + 0.12, 0)
        top = pol(a, rin + 0.1, d - P['deck_t'] - 0.1)
        ctrl = [base, base.lerp(top, 0.5) + Vector((rnd.uniform(-0.03, 0.03), rnd.uniform(-0.03, 0.03), 0)), top]
        S.branch(bm, ctrl, P['post_r'] * 1.25, P['post_r'], sides=8, wobble=0.01, seed=k)
        for s in (-1, 1):                                 # подкосы вдоль кромки
            b0 = pol(a, rin + 0.1, d - 0.75)
            b1 = pol(a + s * 9.0, rin + 0.02, d - P['deck_t'] - 0.08)
            S.branch(bm, [b0, b0.lerp(b1, 0.5) + Vector((0, 0, 0.04)), b1], 0.045, 0.04, sides=6)
    L.new_object(col, "Posts", bm, [m_wood])

    # Перила: жердь по внутренней дуге (с проёмом у стремянки) и по торцам, балясины-сучья
    bm = bmesh.new()

    def rail_run(points, seed):
        top = [p + Vector((0, 0, P['rail_h'])) for p in points]
        S.branch(bm, top, P['rail_r'], P['rail_r'] * 0.9, sides=7, wobble=0.012, seed=seed)
        total = sum((points[i + 1] - points[i]).length for i in range(len(points) - 1))
        n = max(1, int(total / P['bal_step']))
        for i in range(n + 1):
            u = i / n
            # точка вдоль ломаной
            acc, j = u * total, 0
            while j < len(points) - 2 and (points[j + 1] - points[j]).length < acc:
                acc -= (points[j + 1] - points[j]).length
                j += 1
            seg = points[j + 1] - points[j]
            p = points[j] + seg * min(1.0, acc / max(seg.length, 1e-6))
            lean = Vector((rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04), 0))
            S.branch(bm, [p, p + lean * 0.5 + Vector((0, 0, P['rail_h'] * 0.5)), p + lean * 0.2 + Vector((0, 0, P['rail_h']))],
                     P['bal_r'] * 1.15, P['bal_r'], sides=6, wobble=0.01, seed=seed * 31 + i)
            if rnd.random() < 0.3:                        # сучок-рогатка
                q = p + Vector((0, 0, P['rail_h'] * rnd.uniform(0.45, 0.7)))
                S.branch(bm, [q, q + lean * 2 + Vector((0, 0, 0.18))], 0.018, 0.012, sides=5)
    g0, g1 = P['gap']
    rail_run(arc(P['a_from'], g0, rin + 0.03, d, 0.3), 1)
    rail_run(arc(g1, P['a_to'], rin + 0.03, d, 0.3), 2)
    for k, a in enumerate((P['a_from'], P['a_to'])):
        rail_run([pol(a, rin + 0.03, d), pol(a, P['r_wall'] - 0.05, d)], 3 + k)
    L.new_object(col, "Railing", bm, [m_wood])

    # Пучки трав под кромкой (как на концепте — травы сушатся над комнатой)
    bm = bmesh.new()
    for k, a in enumerate(P['herbs']):
        top = pol(a, rin + 0.02, d - P['deck_t'] - 0.1)
        S.tube(bm, [top, top - Vector((0, 0, 0.22))], 0.006, sides=4, mi=3)            # бечёвка
        L.add_cyl(bm, 0.03, 0.03, 0.04, top - Vector((0, 0, 0.24)), seg=8, mi=3)
        mi = k % 3
        for i in range(13):
            ang = i / 13 * 2 * math.pi
            m = L.rot_matrix(rx=math.cos(ang) * 0.35, ry=math.sin(ang) * 0.35)
            L.add_blob(bm, (0.08, 0.07, 0.42), top - Vector((math.cos(ang) * 0.05, math.sin(ang) * 0.05, 0.5)), mi, m)
    L.new_object(col, "Herbs", bm, m_herbs + [m_twine])

    for ob in [o for o in col.objects if o.name in ("Joists",)]:
        L.box_uv(ob, grain=0)
    return sc


def build_ladder(rnd):
    sc = L.work_scene("PolatiLadder")
    col = sc.collection
    m_wood = L.material("PL_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    d, w = P['deck'], P['ladder_w']
    y0, y1 = P['ladder_base'], P['ladder_top']
    over = P['ladder_over']
    slope = (y1 - y0) / d
    bm = bmesh.new()
    for s in (-1, 1):
        x = s * w / 2
        ctrl = [Vector((x, y0, 0)), Vector((x + s * 0.015, (y0 + y1) / 2, d / 2)), Vector((x, y1, d)), Vector((x - s * 0.01, y1 + over * slope, d + over))]
        S.branch(bm, ctrl, 0.05, 0.042, sides=7, wobble=0.012, seed=5 + s)
    z = P['rung_step']
    while z < d - 0.1:
        y = y0 + slope * z
        S.branch(bm, [Vector((-w / 2 - 0.06, y, z)), Vector((w / 2 + 0.06, y, z + rnd.uniform(-0.01, 0.01)))], 0.028, 0.026, sides=6)
        z += P['rung_step']
    L.new_object(col, "Ladder", bm, [m_wood])
    return sc


rnd = random.Random(P['seed'])
EXPORT = globals().get("EXPORT") or L.want_export()
kit = build_kit(rnd)
r1 = L.finish(kit, "PolatiKit", P, (), OUT, target=tuple(pol(47.5, 3.0, 2.0)), dist=7.5, views=(-120, -150), height=0.35,
              version="v1", export=EXPORT, meta={"collider": "none"})
lad = build_ladder(rnd)
r2 = L.finish(lad, "PolatiLadder", P, (), OUT, target=(0, 0, 1.5), dist=4.2, views=(-28, 28), height=0.3,
              version="ladder_v1", export=EXPORT, meta={"collider": "none"})
print("RESULT", r1, r2)
