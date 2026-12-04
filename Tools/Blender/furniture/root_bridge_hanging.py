"""Корни над оврагом до дара Земля (В6, С1, С7; концепт: Concepts/FX/earth/earth_bridge_states.png, кадр 1).

Толстые корни выходят из земли дальнего берега, переваливают через кромку и свисают в овраг перед стеной,
кончики загнуты наружу. По верху — слабые земляничные прожилки (обещание: «это сделает Земля»), у кромки —
пара кустиков земляники. Висят там же, где потом вырастет мост: игрок видит место моста раньше дара (ЛД7).

Оси — как у root_bridge.py: точка — дальний берег (BridgeSite3D.farEnd), +Y (в Unity +Z) — к ближнему берегу.
Стена оврага v2test по линии моста: кромка y ≈ 0,7, z −0,9 на y 1,0, z −2,7 на y 1,5, дно −3,2 с y ≈ 2.
"""
import importlib
import math
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import altar_parts as A  # noqa: E402
import bmesh  # noqa: E402
import earth_roots_parts as E  # noqa: E402
import furn_lib as L  # noqa: E402
import nat_parts_wood as W  # noqa: E402
from mathutils import Vector  # noqa: E402

importlib.reload(L)
importlib.reload(E)

P = dict(
    # корни: (x у земли, откуда вылезает по y, глубина кончика, вынос кончика от стены, толщина у кромки)
    roots=((-1.45, -0.9, 2.0, 0.45, 0.22), (-0.95, -0.5, 2.7, 0.3, 0.28), (-0.45, -1.1, 2.3, 0.55, 0.24),
           (0.05, -0.6, 2.9, 0.35, 0.31), (0.5, -1.0, 2.2, 0.5, 0.24), (0.95, -0.4, 2.6, 0.3, 0.27),
           (1.45, -0.8, 1.8, 0.5, 0.21)),
    branch=((0.42, 0.9, 0.4), (0.68, 0.6, 0.3)),   # отростки: (где на корне 0..1, длина, толщина от корня)
    thin=((-1.0, 1.4), (-0.15, 1.7), (0.65, 1.2), (1.05, 1.6)),    # тонкие корешки между толстыми: x, длина
    edge_y=0.72, wall=((0.0, 0.72), (-0.93, 1.0), (-2.66, 1.5), (-3.3, 1.95)),   # профиль стены: (z, y)
    deco_n=7, leaf=0.2, seed=5,
    ink=0.05, ink_fine=0.015,
)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/root_bridge"
VERSION = "v3"


def wall_y(z):
    """y стены оврага на глубине z (линейно по профилю P['wall'])."""
    pr = P['wall']
    if z >= pr[0][0]:
        return pr[0][1]
    for (z0, y0), (z1, y1) in zip(pr, pr[1:]):
        if z1 <= z <= z0:
            return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    return pr[-1][1]


def hang_ctrl(x, y0, depth, out, rnd):
    """Контрольные точки корня: из земли → по кромке → вниз перед стеной → кончик загнут наружу."""
    e = P['edge_y']
    ctrl = [(x * 1.15, y0, -0.35), (x * 1.05, (y0 + e) / 2, -0.02), (x, e + 0.12, 0.02)]
    for t in (0.3, 0.6, 0.85):
        z = -depth * t
        ctrl.append((x + rnd.uniform(-0.12, 0.12), wall_y(z) + 0.1 + out * t, z))
    ctrl.append((x + rnd.uniform(-0.15, 0.15), wall_y(-depth) + out + 0.25, -depth + 0.18))   # завиток кончика
    return ctrl


def build():
    rnd = E.rng(P['seed'])
    sc = L.work_scene("RootBridgeHanging")
    col = sc.collection
    mats, m_glow = E.materials("RBH")
    bm, glow_bm, tops = bmesh.new(), bmesh.new(), []
    for i, (x, y0, depth, out, r) in enumerate(P['roots']):
        pts = E.path(hang_ctrl(x, y0, depth, out, rnd), 0.2)
        radii = E.root(bm, pts, r, r * 0.2, seg=7, mi=i % 2, seed=i, fat_end=0.3, tip_pow=0.85)
        # прожилки короткими отрезками на лицевой стороне (к ближнему берегу): полоса во всю длину читалась щупальцем
        E.vein(glow_bm, pts, radii, side=Vector((0, 0.4, 1)), a=0.1, b=0.24, r=0.015)
        E.vein(glow_bm, pts, radii, side=Vector((0, 1, -0.2)), a=0.45 + 0.05 * (i % 3), b=0.56 + 0.05 * (i % 3), r=0.015)
        tops.append(pts[int(len(pts) * 0.2)])
        for k, (t, l, rr) in enumerate(P['branch']):     # отростки: корень ветвится, как на концепте
            j = int(t * (len(pts) - 1)) + (i % 2)
            p0 = pts[j]
            sx = -1 if (i + k) % 2 else 1
            ctrl = [p0, p0 + Vector((sx * 0.18 * l, 0.12 * l, -0.4 * l)), p0 + Vector((sx * 0.3 * l, 0.28 * l, -l))]
            E.root(bm, E.path(ctrl, 0.12), radii[j] * rr, 0.012, seg=5, mi=1, seed=50 + i * 3 + k)
    for i, (x, l) in enumerate(P['thin']):
        e = P['edge_y']
        ctrl = [(x, e - 0.4, -0.15), (x, e + 0.1, 0.0), (x + 0.05, wall_y(-l * 0.5) + 0.15, -l * 0.5),
                (x + 0.1, wall_y(-l) + 0.3, -l)]
        E.root(bm, E.path(ctrl, 0.15), 0.06, 0.012, seg=5, mi=1, seed=30 + i)
    E.finish_bm(bm)
    roots = L.new_object(col, "Roots", bm, mats)
    W.smooth(roots)
    E.finish_bm(glow_bm)
    L.new_object(col, "GlowVeins", glow_bm, [m_glow])

    bm = bmesh.new()
    spots = []
    for i in range(P['deco_n']):
        p = tops[rnd.randrange(len(tops))]
        spots.append((Vector((p.x + rnd.uniform(-0.25, 0.25), rnd.uniform(-0.6, 0.5), 0.08)), Vector((0, 0, 1))))
    E.deco(bm, rnd, spots, leaf=P['leaf'], flower_p=0.35, berry_p=0.3)
    E.finish_bm(bm)
    L.new_object(col, "Deco", bm, mats)
    return sc


L.render_views = E.render_light
sc = build()
W.report(sc)
A.preview_ao(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "RootBridgeHanging", P, ("Roots",), CONCEPT_DIR, target=(0.0, 1.0, -1.4), dist=7.0,
                  views=(-150, 160), height=0.25, version="hang_" + VERSION, export=EXPORT,
                  meta={"collider": "none"}, res=(1200, 900), glow_prefixes=("GlowVeins",))
print("RESULT", result)
