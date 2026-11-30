"""Кресло из ветвей. Концепт: Concepts/Furniture/furn_branch_armchair.jpg (папка ArtSource: furn_branch_armchair).

Глубокое «гнездо»: спинка и подлокотники — одна подкова из гнутых ветвей (пучок из трёх по верху), внутри —
горизонтальное плетение с настоящими просветами и несколько стоек; под сиденьем — плетёный фартук и обвязки,
на передних углах — обмотка. Четыре корявые ножки. Сверху — мягкая выцветшая фиолетовая подушка, через правый
подлокотник перекинут толстый вязаный плед с бахромой.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402

importlib.reload(L)
importlib.reload(S)

P = dict(
    # план подковы (правая половина, x, y): от правой передней ножки назад к середине спинки; левая — зеркально
    plan=[(0.43, -0.36), (0.47, -0.12), (0.43, 0.13), (0.27, 0.31), (0.0, 0.37)],
    seat_z=0.44, arm_h=0.68, top_h=1.12, rise=1.0,   # высоты: сиденье, подлокотник спереди, верх спинки; rise — как резко спинка растёт
    flare=0.14,                      # подкова расширяется кверху (м на метр высоты) — «гнездо»
    rim_r=0.036,
    weave_levels=(0.13, 0.27, 0.41, 0.55, 0.68, 0.8, 0.91), weave_r=0.02, weave_amp=0.014,
    posts=(0.4, 0.6), post_r=0.027,
    legs_front=(0.43, -0.36), legs_back=(0.36, 0.27), leg_r=(0.05, 0.04), leg_splay=0.05,
    apron_z=(0.36, 0.28), stretch_z=0.13,
    cushion=(0.80, 0.64, 0.19), cushion_sag=0.012,
    blanket_s=0.1, blanket_w=0.40, blanket_t=0.026,   # blanket_s — где на подкове лежит плед (0 — перед правого подлокотника)
    step=0.085, sides=5,
    seed=11,
    ink=0.05, ink_fine=0.012,
)
WOOD = (0.84, 0.56, 0.26)
WOOD_MOSS = (0.66, 0.62, 0.30)
CUSHION = (0.68, 0.60, 0.82)
KNIT = (0.76, 0.69, 0.62)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/furn_branch_armchair"


class Plan:
    """Подкова в плане: s = 0 — правая передняя ножка, 0.5 — середина спинки, 1 — левая передняя."""

    def __init__(self, half):
        pts = list(half) + [(-x, y) for x, y in reversed(half[:-1])]
        dense = S.spline([Vector((x, y, 0)) for x, y in pts], 0.01)
        self.p = dense
        acc = [0.0]
        for i in range(1, len(dense)):
            acc.append(acc[-1] + (dense[i] - dense[i - 1]).length)
        self.acc = acc
        self.total = acc[-1]

    def at(self, s):
        s = min(max(s, 0.0), 1.0) * self.total
        i = 0
        while i < len(self.acc) - 2 and self.acc[i + 1] < s:
            i += 1
        t = (s - self.acc[i]) / max(self.acc[i + 1] - self.acc[i], 1e-9)
        p = self.p[i].lerp(self.p[i + 1], t)
        tg = (self.p[i + 1] - self.p[i]).normalized()
        inward = Vector((-tg.y, tg.x, 0))          # обход против часовой — внутрь слева
        return p, inward


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("BranchArmchair")
    col = sc.collection
    m_wood = L.material("BA_Branch", WOOD, tex="T_bark_stump.jpg", tex_mix=0.45)
    m_moss = L.material("BA_BranchMoss", WOOD_MOSS, tex="T_bark_stump.jpg", tex_mix=0.45)
    m_cush = L.material("BA_Cushion", CUSHION, rough=0.95)
    m_knit = L.material("BA_Knit", KNIT, rough=1.0)
    plan = Plan(P['plan'])
    zs, ah, th = P['seat_z'], P['arm_h'], P['top_h']
    step, sides = P['step'], P['sides']

    def h(s):
        return ah + (th - ah) * math.sin(math.pi * min(max(s, 0), 1)) ** P['rise']

    def pt(s, z, off=0.0):
        p, n = plan.at(s)
        off -= P['flare'] * max(0.0, z - zs) * min(1.0, 4 * min(s, 1 - s) + 0.3)   # спереди почти без раструба
        return Vector((p.x + n.x * off, p.y + n.y * off, z))

    # --- обод: пучок из трёх ветвей; спереди опускается в ножки ---
    # главный обод — внешний силуэт (толстый контур), две нижние ветви пучка — отдельно (тонкий контур, видны просветы)
    fx, fy = P['legs_front']
    for k, (dz, off, r, ex) in enumerate(((0.0, 0.0, P['rim_r'], 0.0), (-0.09, 0.03, P['rim_r'] * 0.78, -0.035),
                                          (-0.18, -0.01, P['rim_r'] * 0.68, 0.03))):
        bm = bmesh.new()
        ctrl = [Vector((fx + ex, fy - 0.01, zs - 0.02)), Vector((fx + 0.03 + ex, fy + 0.0, zs + 0.14 + dz * 0.4))]
        for s in [0.04 + 0.92 * i / 16 for i in range(17)]:
            ctrl.append(pt(s, h(s) + dz * (0.5 + 0.5 * math.sin(math.pi * s)), off))
        ctrl += [Vector((-fx - 0.03 - ex, fy + 0.0, zs + 0.14 + dz * 0.4)), Vector((-fx - ex, fy - 0.01, zs - 0.02))]
        S.branch(bm, ctrl, r, r * 0.92, sides=7 if k == 0 else 5, step=step, wobble=0.008, seed=k)
        L.new_object(col, "Rim" if k == 0 else f"Bundle_{k}", bm, [m_wood])

    # --- стойки спинки ---
    bm = bmesh.new()
    for i, s in enumerate(P['posts']):
        top = h(s) - 0.02
        S.branch(bm, [pt(s, zs - 0.02, 0.0), pt(s + 0.01, (zs + top) / 2, 0.01), pt(s, top, 0.0)], P['post_r'], P['post_r'] * 0.85,
                 sides=5, step=step * 1.2, wobble=0.004, seed=i + 5)
    # --- плетение: на каждом уровне две перехлёстнутые ветви с просветами между уровнями ---
    nposts = len(P['posts']) + 1
    for li, f in enumerate(P['weave_levels']):
        # одна ветвь на уровень, концы — в разных местах (одни уходят в подлокотник, другие обрываются на спинке)
        sa = rnd.uniform(0.02, 0.12) if li % 2 == 0 else rnd.uniform(0.15, 0.3)
        sb = 1 - (rnd.uniform(0.02, 0.12) if li % 3 else rnd.uniform(0.15, 0.3))
        ctrl = []
        ph = rnd.uniform(0, 6.28)
        n = 14
        for i in range(n + 1):
            s = sa + (sb - sa) * i / n
            z = zs + f * (h(s) - zs) + 0.045 * math.sin(s * 6 + ph) * min(1.0, f * 2)   # волнистые, местами перехлёстываются
            off = P['weave_amp'] * math.sin(s * nposts * math.pi + li * math.pi)   # над/под стойками
            ctrl.append(pt(s, z, off))
        r = P['weave_r'] * rnd.uniform(0.85, 1.2)
        S.branch(bm, ctrl, r * 0.75, r, sides=5, step=step, mi=1 if li == 3 else 0, wobble=0.004, seed=li * 3)
    weave = L.new_object(col, "Weave", bm, [m_wood, m_moss])

    # --- ножки ---
    bm = bmesh.new()
    bx, by = P['legs_back']
    r0, r1 = P['leg_r']
    sp = P['leg_splay']
    for (x, y) in ((fx, fy), (-fx, fy), (bx, by), (-bx, by)):
        sx, sy = math.copysign(1, x), math.copysign(1, y)
        S.branch(bm, [(x + sx * sp, y + sy * sp * 0.6, 0.0), (x + sx * sp * 0.3, y + sy * sp * 0.2, 0.2), (x, y, zs + 0.02)],
                 r0, r1, sides=7, step=0.08, wobble=0.008, seed=int(x * 10 + y * 7))
    legs = L.new_object(col, "Legs", bm, [m_wood])

    # --- сиденье: обвязка по подкове + передняя перекладина, фартук, нижние связи, обмотка на углах ---
    bm = bmesh.new()
    ring = [pt(s, zs + 0.005 * math.sin(s * 12), 0.0) for s in [i / 14 for i in range(15)]]
    S.tube(bm, S.spline(ring, step * 1.2), 0.034, sides=sides)
    S.branch(bm, [(fx, fy, zs), (0.15, fy - 0.03, zs + 0.01), (-0.15, fy - 0.03, zs - 0.005), (-fx, fy, zs)], 0.036, 0.034,
             sides=sides, step=step, seed=2)
    for k, z in enumerate(P['apron_z']):
        loop = [pt(s, z + 0.015 * math.sin(s * 11 + k), 0.005 * k) for s in [0.02 + 0.96 * i / 14 for i in range(15)]]
        loop += [Vector((-0.2, fy - 0.025, z - 0.01)), Vector((0.2, fy - 0.025, z + 0.01))]
        S.tube(bm, S.spline(loop + [loop[0]], step * 1.2)[:-1], 0.024 - 0.003 * k, sides=5, closed=True,
               mi=1 if k == 1 else 0)
    sz = P['stretch_z']
    stretch = [Vector((fx + sp * 0.75, fy, sz)), Vector((0.0, fy - 0.02, sz + 0.04)), Vector((-fx - sp * 0.75, fy, sz)),
               Vector((-bx - sp * 0.8, 0.0, sz + 0.03)), Vector((-bx - sp * 0.75, by + 0.02, sz)), Vector((0.0, by + 0.05, sz + 0.03)),
               Vector((bx + sp * 0.75, by + 0.02, sz)), Vector((bx + sp * 0.8, 0.0, sz + 0.03))]
    S.tube(bm, S.spline(stretch + [stretch[0]], step * 1.4)[:-1], 0.026, sides=4, closed=True)
    seat = L.new_object(col, "SeatFrame", bm, [m_wood, m_moss])

    bm = bmesh.new()   # обмотка лыком/лозой на передних углах
    for x in (fx, -fx):
        for k, a in enumerate((0.45, -0.45)):
            L.add_torus(bm, 0.052, 0.009, (x, fy + 0.01, zs - 0.03 + k * 0.03), seg=10, ring=4,
                        matrix=L.rot_matrix(rx=a * 0.6, ry=a * math.copysign(1, x)))
    lash = L.new_object(col, "Lashing", bm, [m_moss])

    # --- подушка ---
    bm = bmesh.new()
    cw, cd, ch = P['cushion']
    S.pillow(bm, (cw, cd, ch), (0, -0.04, zs + 0.03 + ch / 2), e_side=0.3, e_top=0.7, nu=20, nv=9, sag=P['cushion_sag'])
    L.new_object(col, "Cushion", bm, [m_cush])

    # --- плед через правый подлокотник: лежит краем на подушке, свисает наружу до низа, бахрома ---
    sb_ = P['blanket_s']
    p_arm = pt(sb_, h(sb_))
    xa, yb = p_arm.x, p_arm.y
    za = h(sb_) + P['rim_r'] + P['blanket_t'] / 2
    ztop = zs + 0.03 + ch - 0.01
    path = [(0.13, yb, ztop + 0.01), (0.27, yb, ztop + 0.02), (xa - 0.08, yb, za - 0.03), (xa - 0.02, yb, za), (xa + 0.04, yb, za - 0.01),
            (xa + 0.085, yb, za - 0.1), (xa + 0.095, yb, 0.55), (xa + 0.1, yb, 0.32)]
    path = S.spline(path, 0.04)
    plen = sum((path[i] - path[i - 1]).length for i in range(1, len(path)))

    def knit(u, s):
        # крупная вязка «косами»: продольные жгуты (по ширине) × поперечные петли (по длине)
        if u > 0.45:
            return (0.014 * math.sin(s * 7.0 + u * 3) * (u - 0.3), 0.0, -0.05 * (s + 0.5) * max(0.0, u - 0.8) * 5)
        return (0.0, 0.0, 0.01 * math.sin(s * 6.0 + 1))
    bm = bmesh.new()
    S.ribbon(bm, path, (0, 1, 0), P['blanket_w'], P['blanket_t'], nw=4, offset_fn=knit)
    # вязка: плотные «жгуты» вдоль полотна с бусинами петель — от подлокотника до бахромы
    side = Vector((0, 1, 0))
    n = len(path)
    nc = 6
    for c in range(nc):
        sc_ = -0.42 + c * 0.84 / (nc - 1)
        pts = []
        for i in range(0, n, 1):
            u = i / (n - 1)
            if u < 0.22:
                continue
            t = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
            nrm = t.cross(side).normalized()
            zig = 0.0
            pts.append(Vector(path[i]) + side * (sc_ * P['blanket_w'] + zig) + Vector(knit(u, sc_))
                       + nrm * (P['blanket_t'] / 2 + 0.004))
        S.tube(bm, pts[:-1], lambda u: 0.02 + 0.006 * abs(math.sin(u * plen * 0.78 / 0.08 * math.pi + c)), sides=5)
    endp = Vector(path[-1])
    for k in range(11):                                          # бахрома
        s = k / 10 - 0.5
        y = yb + s * P['blanket_w'] * 0.95
        z0 = endp.z - 0.05 * (s + 0.5) + 0.01
        S.tube(bm, [Vector((endp.x + 0.005, y, z0)), Vector((endp.x + 0.01, y + 0.004, z0 - 0.07))], 0.007, sides=4)
    L.new_object(col, "Blanket", bm, [m_knit])
    return sc


sc = build()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("TRIS", S.tri_count(sc, objs))
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "BranchArmchair", P, ("Rim", "Legs"), CONCEPT_DIR, target=(0.0, 0, 0.55), dist=3.3,
                  views=(-32, 32), height=0.32, version="v6", export=EXPORT, meta={"collider": "box"})
print("RESULT", result)
