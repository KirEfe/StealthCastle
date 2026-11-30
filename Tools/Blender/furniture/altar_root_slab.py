"""Алтарь: каменная плита на корнях старого дерева (концепт: Concepts/Altars/altar_root_slab.jpg, папка altar_root_slab).

Плоская старая плита (трещина, отколотый уступ справа) лежит на клубке скрученных корней; корни расходятся
по земле и закручивают кончики вверх, трое обвивают края плиты. На плите — вырезанный круг (два кольца,
12 меток), в центре — глиняная чашка со свечой; мох пятнами и крошечные грибы. Flame — кончик фитиля.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import altar_parts as A  # noqa: E402
import furn_lib as L  # noqa: E402
from mathutils import Vector  # noqa: E402

importlib.reload(L)
importlib.reload(A)

P = dict(
    slab=(1.12, 0.74, 0.16), slab_top=0.66, slab_tilt_deg=(2.0, -1.5),   # плита: X, Y, толщина; верх; наклон
    step=(0.26, 0.46, 0.10),                                             # отколотый уступ справа (ниже основной плиты)
    ring_r=(0.34, 0.22), groove=0.008,                                  # круг: внешний/внутренний радиус, полуширина желобка
    roots=11, trunk=4, root_r=(0.095, 0.014), root_reach=(0.66, 0.52), root_twist=0.9,           # корни: число, толщина у плиты/на кончике, вынос X/Y
    cup_r=0.068, cup_h=0.05, candle_r=0.032, candle_h=0.085, wick_h=0.015,
    seed=9,
    ink=0.05, ink_fine=0.012,
)
STONE = (0.57, 0.61, 0.55)
GROOVE = (0.30, 0.32, 0.31)
ROOT = (0.46, 0.43, 0.29)
MOSS = (0.42, 0.50, 0.24)
CLAY = (0.66, 0.38, 0.25)
WAX = (0.93, 0.87, 0.72)
WICK = (0.13, 0.10, 0.08)
MUSH = [(0.58, 0.52, 0.42), (0.45, 0.62, 0.70), (0.72, 0.52, 0.62), (0.62, 0.55, 0.72)]
STEM = (0.86, 0.82, 0.72)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/altar_root_slab"


def smooth_path(ctrl, n=20):
    """Catmull-Rom через контрольные точки → n точек."""
    c = [Vector(p) for p in ctrl]
    c = [c[0] * 2 - c[1]] + c + [c[-1] * 2 - c[-2]]
    out = []
    segs = len(c) - 3
    for i in range(n):
        t = i / (n - 1) * segs
        k = min(int(t), segs - 1)
        u = t - k
        p0, p1, p2, p3 = c[k], c[k + 1], c[k + 2], c[k + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return out


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("AltarRootSlab")
    col = sc.collection
    m_stone = L.material("ARS_Stone", STONE, rough=0.95)
    m_groove = L.material("ARS_Groove", GROOVE)
    m_root = L.material("ARS_Root", ROOT, tex="T_bark_stump.jpg", tex_mix=0.5)
    m_moss = L.material("ARS_Moss", MOSS)
    m_clay = L.material("ARS_Clay", CLAY)
    m_wax = L.material("ARS_Wax", WAX, rough=0.6)
    m_wick = L.material("ARS_Wick", WICK)
    m_mush = [L.material(f"ARS_Mush{i}", c) for i, c in enumerate(MUSH)]
    m_stem = L.material("ARS_MushStem", STEM)

    # --- плита: толстая, края обколоты; верх почти ровный (на нём круг) ---
    sx, sy, st = P['slab']
    top = P['slab_top']
    tx, ty = (math.radians(a) for a in P['slab_tilt_deg'])

    def warp_slab(co, size):
        if co.z > 0:
            co.z += 0.004 * math.sin(co.x * 5) * math.sin(co.y * 4)
        return co
    slab = L.board(col, "Slab", (sx, sy, st), (-0.06, 0, top - st / 2), m_stone, cuts=(6, 4, 1), warp=warp_slab,
                   rot=(ty, tx, math.radians(-3)))
    # обколотые края: шум на нижних вершинах и по кромке верха; середина верха ровная (на ней круг)
    A.noisy([v for v in slab.data.vertices if v.co.z < st / 2 - 0.001], 0.02, freq=3.5, seed=3, axes=(1, 1, 0.5))
    A.noisy([v for v in slab.data.vertices if v.co.z >= st / 2 - 0.001 and (abs(v.co.x) > sx / 2 - 0.01 or abs(v.co.y) > sy / 2 - 0.01)],
            0.015, freq=3.5, seed=4, axes=(1, 1, 0.3))
    L.bevel(slab, 0.02, 2)
    # отколотый уступ справа: ниже и чуть повёрнут — как отломанный край
    sw, sd, sh = P['step']
    step = L.board(col, "SlabStep", (sw, sd, sh), (sx / 2 - 0.06 + sw / 2 - 0.02, -0.05, top - 0.07 - sh / 2), m_stone,
                   cuts=(2, 2, 0), rot=(0, math.radians(-4), math.radians(-8)))
    A.noisy(step.data.vertices, 0.015, freq=4, seed=6, axes=(1, 1, 0.4))
    L.bevel(step, 0.018, 2)

    def top_z(x, y):
        """Высота верха плиты в точке (с наклоном)."""
        return top - (x + 0.06) * math.tan(tx) + y * math.tan(ty) + 0.002

    # --- вырезанный круг: два кольца-желобка и 12 меток (тёмные плоские полоски вровень с камнем) ---
    bm = bmesh.new()
    cx0, cy0 = -0.05, 0.0
    g = P['groove']  # полуширина желобка
    for R in P['ring_r']:
        pts = [(cx0 + math.cos(a) * R, cy0 + math.sin(a) * R * 1.0, 0) for a in [2 * math.pi * i / 48 for i in range(49)]]
        pts = [(x, y, top_z(x, y)) for x, y, _ in pts]
        A.add_tube(bm, pts, g, ring=4, mi=0, up=(0, 0, 1), flat=0.15, cap=False, phase=math.pi / 4)
    Ro, Ri = P['ring_r']
    rm = (Ro + Ri) / 2 + 0.01
    for i in range(12):
        a = 2 * math.pi * i / 12 + 0.12
        ca, sa = math.cos(a), math.sin(a)
        tx_, ty_ = -sa, ca
        kind = i % 4
        def p(r, t):
            x, y = cx0 + ca * r + tx_ * t, cy0 + sa * r + ty_ * t
            return (x, y, top_z(x, y) + 0.002)
        if kind == 0:     # черта
            A.add_tube(bm, [p(rm - 0.022, 0), p(rm + 0.022, 0)], g * 0.8, ring=4, up=(0, 0, 1), flat=0.15, phase=math.pi / 4)
        elif kind == 1:   # «галочка» — двумя отдельными чертами (острый излом полоски даёт «иглу» контура)
            A.add_tube(bm, [p(rm + 0.03, -0.02), p(rm - 0.028, -0.002)], g * 0.8, ring=4, up=(0, 0, 1), flat=0.15, phase=math.pi / 4)
            A.add_tube(bm, [p(rm + 0.03, 0.02), p(rm - 0.028, 0.002)], g * 0.8, ring=4, up=(0, 0, 1), flat=0.15, phase=math.pi / 4)
        elif kind == 2:   # черта с засечкой
            A.add_tube(bm, [p(rm - 0.022, 0), p(rm + 0.022, 0)], g * 0.8, ring=4, up=(0, 0, 1), flat=0.15, phase=math.pi / 4)
            A.add_tube(bm, [p(rm + 0.005, 0), p(rm + 0.03, 0.022)], g * 0.7, ring=4, up=(0, 0, 1), flat=0.15, phase=math.pi / 4)
        else:             # «стрелка»
            A.add_tube(bm, [p(rm - 0.03, -0.017), p(rm + 0.028, -0.002)], g * 0.8, ring=4, up=(0, 0, 1), flat=0.15, phase=math.pi / 4)
            A.add_tube(bm, [p(rm - 0.03, 0.017), p(rm + 0.028, 0.002)], g * 0.8, ring=4, up=(0, 0, 1), flat=0.15, phase=math.pi / 4)
    # трещина через плиту слева-спереди
    crack = [(-0.38, -0.43), (-0.33, -0.3), (-0.36, -0.18), (-0.3, -0.05)]
    A.add_tube(bm, [(x, y, top_z(x, y)) for x, y in crack], g * 0.7, ring=4, up=(0, 0, 1), flat=0.15, phase=math.pi / 4)
    L.new_object(col, "Carving", bm, [m_groove])

    # --- глиняная чашка и свеча в центре круга ---
    bm = bmesh.new()
    z0 = top_z(cx0, cy0) - 0.004
    cr, ch = P['cup_r'], P['cup_h']
    A.add_lathe(bm, [(0, z0), (cr * 0.8, z0), (cr, z0 + ch * 0.35), (cr * 1.02, z0 + ch * 0.85), (cr * 0.98, z0 + ch),
                     (cr * 0.82, z0 + ch * 0.98), (cr * 0.78, z0 + ch * 0.4), (0, z0 + ch * 0.35)], seg=20, mi=0,
                center=(cx0, cy0, 0))
    L.new_object(col, "Cup", bm, [m_clay])
    bm = bmesh.new()
    kr, kh = P['candle_r'], P['candle_h']
    kz = z0 + ch * 0.35
    L.add_cyl(bm, kr, kr * 0.96, kh, (cx0, cy0, kz + kh / 2), seg=12)
    L.add_torus(bm, kr - 0.003, 0.006, (cx0, cy0, kz + kh - 0.003), seg=12, ring=6)
    for k in range(4):
        a = rnd.uniform(-2.6, -0.5)
        ln = rnd.uniform(0.02, 0.045)
        x, y = cx0 + math.cos(a) * (kr + 0.001), cy0 + math.sin(a) * (kr + 0.001)
        L.add_cyl(bm, 0.006, 0.006, ln, (x, y, kz + kh - ln / 2), seg=6)
        L.add_blob(bm, (0.015, 0.015, 0.017), (x, y, kz + kh - ln), 0)
    wt = kz + kh - 0.003
    L.add_cyl(bm, 0.0035, 0.003, P['wick_h'], (cx0, cy0, wt + P['wick_h'] / 2), seg=6, mi=1)
    L.new_object(col, "Candle", bm, [m_wax, m_wick])
    flame = (cx0, cy0, wt + P['wick_h'])

    # --- корни: клубок под плитой, расходятся по земле, кончики закручены вверх ---
    bm = bmesh.new()
    n = P['roots']
    rx, ry = P['root_reach']
    r0, r1 = P['root_r']
    for i in range(n):
        # каждый корень: из-под плиты → в общий скрученный «ствол» → расходится по земле → кончик завит вверх
        a = 2 * math.pi * (i + rnd.uniform(-0.3, 0.3)) / n + 0.3
        tw = P['root_twist']
        a1, a2 = a + tw * 0.5, a + tw
        u = rnd.uniform(0.45, 1.0)
        reach = rnd.uniform(0.75, 1.15)
        ca2, sa2 = math.cos(a2), math.sin(a2)
        side = Vector((-sa2, ca2, 0))
        ctrl = [(0.26 * math.cos(a) * u, 0.18 * math.sin(a) * u, top - st + 0.02),
                (0.17 * math.cos(a1), 0.13 * math.sin(a1), 0.36),
                (0.24 * ca2 * reach, 0.19 * sa2 * reach, 0.17),
                (rx * 0.55 * ca2 * reach, ry * 0.55 * sa2 * reach, 0.05),
                (rx * 0.85 * ca2 * reach, ry * 0.85 * sa2 * reach, 0.04),
                (rx * 1.02 * ca2 * reach, ry * 1.02 * sa2 * reach, 0.12)]
        curl = rnd.choice((-1, 1))
        tip = Vector(ctrl[-1])
        ctrl.append(tuple(tip + side * 0.05 * curl + Vector((ca2, sa2, 0)) * -0.02 + Vector((0, 0, 0.04))))
        ctrl.append(tuple(tip + side * 0.07 * curl + Vector((ca2, sa2, 0)) * -0.07 + Vector((0, 0, 0.02))))
        pts = smooth_path(ctrl, 15)
        ph = rnd.uniform(0, 6.28)
        for k, p in enumerate(pts):          # S-изгибы: волна поперёк хода корня (слабее к кончику)
            t = k / (len(pts) - 1)
            p += side * 0.035 * math.sin(t * 8 + ph) * (1 - t) ** 0.5
        radii = [r0 * (1 - t) ** 1.2 + r1 for t in [k / (len(pts) - 1) for k in range(len(pts))]]
        A.add_tube(bm, pts, radii, ring=6, mi=0)
    # «ствол»: несколько толстых корней уходят почти отвесно в землю — массивная опора под плитой
    for i in range(P['trunk']):
        a = 2 * math.pi * i / P['trunk'] + 0.5
        x, y = 0.12 * math.cos(a), 0.09 * math.sin(a)
        ctrl = [(x * 1.4, y * 1.4, top - st + 0.02), (x * 0.9, y * 0.9, 0.33), (x * 1.3, y * 1.3, 0.1), (x * 2.4, y * 2.4, -0.02)]
        A.add_tube(bm, smooth_path(ctrl, 9), [0.1 - 0.035 * k / 8 for k in range(9)], ring=6, mi=0)
    # три корня обвивают края плиты: слева спереди (ложится на плиту), справа сзади (высокий завиток), слева сзади
    climbers = [
        [(-0.3, -0.5, 0.0), (-0.46, -0.47, 0.2), (-0.58, -0.38, 0.44), (-0.58, -0.24, top + 0.04), (-0.48, -0.12, top + 0.06),
         (-0.42, -0.02, top + 0.05)],
        [(0.4, 0.42, 0.0), (0.55, 0.4, 0.25), (0.6, 0.33, top - 0.02), (0.6, 0.28, top + 0.12), (0.56, 0.3, top + 0.2),
         (0.57, 0.35, top + 0.26), (0.62, 0.37, top + 0.27)],
        [(-0.45, 0.42, 0.2), (-0.58, 0.38, top - 0.05), (-0.6, 0.32, top + 0.08), (-0.57, 0.28, top + 0.14), (-0.53, 0.3, top + 0.17)],
    ]
    for j, ctrl in enumerate(climbers):
        pts = smooth_path(ctrl, 16)
        rr = (0.045, 0.05, 0.03)[j]
        A.add_tube(bm, pts, [rr * (1 - k / 15) ** 0.9 + 0.016 for k in range(16)], ring=6, mi=0)
    roots = L.new_object(col, "Roots", bm, [m_root])
    L.box_uv(roots, grain=2)

    # --- мох: пятна на плите (левый край с наплывом вниз, сзади справа, спереди), немного на корнях ---
    bm = bmesh.new()
    patches = [(-0.52, 0.02, 0.36, 0.78, 0.05), (-0.58, 0.0, 0.2, 0.66, 0.0), (0.3, 0.32, 0.55, 0.22, 0.0), (-0.1, -0.36, 0.4, 0.16, 0.0),
               (0.45, -0.2, 0.2, 0.24, 0.0)]
    for i, (x, y, w, d, _) in enumerate(patches):
        z = top_z(x, y)
        if i == 1:   # наплыв через левый край вниз
            A.add_rock(bm, (0.12, d, 0.2), (x - 0.05, y, z - 0.07), seed=100 + i, subdiv=3, amp=0.15, freq=2.5, flat_bottom=False)
        else:
            A.add_rock(bm, (w, d, 0.09), (x, y, z - 0.03), seed=100 + i, subdiv=3 if i == 0 else 2, amp=0.15, freq=2.5, flat_bottom=False)
    for i in range(4):   # «сосульки» мха с левого края
        y = -0.25 + i * 0.16 + rnd.uniform(-0.03, 0.03)
        L.add_blob(bm, (0.04, 0.05, rnd.uniform(0.08, 0.14)), (-0.64, y, top - st - 0.01), 0, subdiv=2)
    for i, (x, y, z) in enumerate([(0.3, -0.25, 0.18), (-0.22, 0.25, 0.22), (0.5, 0.2, 0.08)]):
        A.add_rock(bm, (0.14, 0.1, 0.05), (x, y, z), seed=120 + i, subdiv=2, amp=0.18, flat_bottom=False,
                   matrix=L.rot_matrix(rx=0.4, rz=rnd.uniform(0, 3)))
    L.new_object(col, "Moss", bm, [m_moss])

    # --- грибы: ножка + шляпка; группы на мху и на корнях ---
    bm = bmesh.new()

    def mushroom(x, y, z, h, r, mi, lean=0.0):
        m = L.rot_matrix(rx=lean, rz=rnd.uniform(0, 6.28), loc=(x, y, z))
        L.add_cyl(bm, r * 0.3, r * 0.25, h, (0, 0, h / 2), seg=6, mi=0, matrix=m)
        L.add_blob(bm, (2 * r, 2 * r, r * 1.1), (0, 0, h + r * 0.2), mi, m, subdiv=2)
    groups = [((0.4, 0.33), 1, [(0.0, 0.0, 0.07, 0.04), (0.06, 0.03, 0.05, 0.03), (-0.05, 0.04, 0.04, 0.025)]),   # сзади справа
              ((-0.54, 0.08), 2, [(0.0, 0.0, 0.06, 0.035), (0.05, -0.06, 0.04, 0.025)]),                       # левый край
              ((-0.56, 0.26), 3, [(0.0, 0.0, 0.05, 0.025)]),
              ((-0.12, -0.38), 4, [(0.0, 0.0, 0.035, 0.018), (0.05, 0.02, 0.03, 0.015)])]                      # спереди
    for (gx, gy), mi, items in groups:
        for dx, dy, h, r in items:
            x, y = gx + dx, gy + dy
            mushroom(x, y, top_z(x, y) + 0.015, h, r, mi)
    # на корнях: пара грибов и «полочки» трутовиков
    for x, y, z, h, r, mi in ((0.5, 0.05, 0.12, 0.05, 0.028, 4), (0.45, 0.1, 0.12, 0.035, 0.02, 4)):
        mushroom(x, y, z, h, r, mi)
    for x, y, z, mi in ((0.12, -0.17, 0.3, 2), (0.16, -0.14, 0.26, 3), (-0.1, -0.16, 0.24, 2)):
        L.add_blob(bm, (0.07, 0.05, 0.018), (x, y, z), mi, L.rot_matrix(rz=-0.6), subdiv=2)
    L.new_object(col, "Mushrooms", bm, [m_stem] + m_mush)
    return sc, flame


sc, flame = build()
EXPORT = globals().get("EXPORT") or L.want_export()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("TRIS", A.tri_count(objs))
A.preview_ao(sc)
result = L.finish(sc, "AltarRootSlab", P, ("Slab",), CONCEPT_DIR, target=(0, 0, 0.36), dist=3.3,
                  views=(-45, 35), height=0.5, version="v6", export=EXPORT,
                  meta={"collider": "box", "sockets": {"Flame": flame}})
print("RESULT", result)
