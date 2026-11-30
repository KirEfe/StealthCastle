"""Ель (концепт: ArtSource/Generated/Props/tree_pine/concept.jpg), замена TreePine_Hunyuan.

Рыжий рифлёный ствол и пять ярусов хвои: каждый ярус — кольцо свисающих «лап» (сплюснутые эллипсоиды, внешний
конец опущен) вокруг конуса-сердцевины; на макушке — острый конус. Хвоя — процедурные мазки (бирюзовый/оливковый,
верх светлее, мелкие штрихи хвои). Толстый контур — только ствол; хвоя тонкий (иначе контур съест лапы).
Габарит старой модели 3,39 × 2,95 × 7,99 м; капсула r 0,36. Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import nat_parts_trees as T  # noqa: E402
from mathutils import Vector  # noqa: E402

importlib.reload(L)
importlib.reload(T)

P = dict(
    H=7.99,
    trunk=((0.0, 0.46), (0.35, 0.37), (1.2, 0.33), (2.4, 0.29), (4.5, 0.18), (6.6, 0.07)),   # (z, радиус)
    trunk_ridges=7, trunk_ridge_amp=0.07, trunk_twist=0.25,
    # ярусы: (низ кончиков лап z, радиус до кончиков, число лап) — сняты с концепта
    tiers=((2.13, 1.78, 10), (3.55, 1.50, 9), (4.92, 1.16, 8), (6.0, 0.82, 7), (6.75, 0.56, 5)),
    lobe_a=0.55, lobe_b=0.38, lobe_c=0.24, lobe_tilt=0.78, lobe_droop=0.15, lobe_amp=0.12, lobe_taper=0.5,  # доли R
    core=0.42,                    # радиус конуса-сердцевины яруса у основания лап (доля радиуса)
    apex=(6.95, 0.40),             # низ и радиус верхушки-конуса
    y_scale=0.87,                  # ель чуть уже в глубину (габарит Y 2,95 против X 3,39)
    seed=3,
    ink=0.05, ink_fine=0.02,
)
BARK = (0.55, 0.26, 0.14)
NEEDLE_DARK = (0.13, 0.25, 0.24)
NEEDLE_MID = (0.19, 0.35, 0.34)       # бирюзовые лапы
NEEDLE_ALT = (0.34, 0.41, 0.24)       # оливковые лапы
NEEDLE_LIGHT = (0.45, 0.52, 0.32)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/tree_pine"
VERSION = "v5"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("TreePine")
    col = sc.collection
    m_bark = L.material("TP_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.6)
    m_ndl = T.foliage_material("TP_Needles", NEEDLE_DARK, NEEDLE_MID, NEEDLE_LIGHT, patch=0.55, dabs=2.2,
                               streak=(9.0, 1.6, 0.35), light_amt=0.5, alt=NEEDLE_ALT)

    # --- ствол: рифлёный, чуть расширен у земли ---
    bm = bmesh.new()
    zs = [z for z, _ in P['trunk']]
    pts = [Vector((0.02 * math.sin(z * 1.3), 0.0, z)) for z in zs]
    pts = T.catmull(pts, 16)
    radii = []
    for p in pts:
        z = p.z
        for (z0, r0), (z1, r1) in zip(P['trunk'][:-1], P['trunk'][1:]):
            if z0 <= z <= z1 + 1e-6:
                radii.append(r0 + (r1 - r0) * (z - z0) / (z1 - z0))
                break
    pts[0].z = -0.02
    T.rtube(bm, pts, radii, seg=14, ridges=P['trunk_ridges'], ridge_amp=P['trunk_ridge_amp'], twist=P['trunk_twist'],
            uv_scale=0.8, cap0=True, cap1=True)
    L.new_object(col, "Trunk", bm, [m_bark])

    # --- хвоя: ярусы лап ---
    from furn_shapes import lathe
    bm = bmesh.new()
    uvl = T.uv_layer(bm)
    tiers = P['tiers']
    for ti, (zb, R, n) in enumerate(tiers):
        t = P['lobe_tilt']
        a, c, dr = R * P['lobe_a'], R * P['lobe_c'], R * P['lobe_droop']
        zc = zb + a * math.sin(t) + dr * math.cos(t) + c * 0.45
        top = zc + a * math.sin(t) + c
        # сердцевина яруса — конус (прячет ствол и щели между лапами у ствола)
        cr = R * P['core']
        vs = lathe(bm, [(0.0, zc - c), (cr, zc), (cr * 0.6, top), (cr * 0.25, top + 0.45), (0.0, top + 0.6)], seg=10)
        for f in {f for v in vs for f in v.link_faces}:
            for lp in f.loops:
                lp[uvl].uv = (0.3, 0.5)
        ph = rnd.uniform(0, 6.28)
        for k in range(n):
            yaw = ph + 2 * math.pi * k / n + rnd.uniform(-0.15, 0.15)
            ak = a * rnd.uniform(0.9, 1.06)
            dist = R - (ak * math.cos(t) - dr * math.sin(t)) - R * 0.08
            T.ellipsoid(bm, (math.cos(yaw) * dist, math.sin(yaw) * dist, zc + rnd.uniform(-0.06, 0.06)), ak,
                        R * P['lobe_b'] * rnd.uniform(0.9, 1.1), c, yaw=yaw, tilt=t, droop=dr, flat=0.5,
                        amp=P['lobe_amp'], seed=ti * 20 + k, taper=P['lobe_taper'],
                        nu=14, nv=8, tint=rnd.choice((0.0, 0.0, 0.0, 0.15, 0.3, 0.8, 1.0)))
    zb, r = P['apex']
    # верхушка — мягкий шпиль (тело вращения), кончик чуть изогнут
    prof = [(0.0, zb - 0.1)] + [(r * (1 - t) ** 1.4 * (1 + 0.25 * math.sin(t * math.pi)) + 0.05 * (1 - t), zb + (P['H'] - zb) * t)
                                for t in (0.0, 0.2, 0.4, 0.6, 0.8)] + [(0.035, P['H'] - 0.12), (0.0, P['H'] - 0.04)]
    vs = lathe(bm, prof, seg=12)
    for v in vs:
        v.co.x += 0.05 * ((v.co.z - zb) / (P['H'] - zb)) ** 2
    for f in {f for v in vs for f in v.link_faces}:
        for lp in f.loops:
            lp[uvl].uv = (0.35, 0.5)
    for f in bm.faces:
        f.smooth = True
    for v in bm.verts:
        v.co.y *= P['y_scale']
    L.new_object(col, "Needles", bm, [m_ndl])
    return sc


sc = build()
importlib.import_module("altar_parts").preview_ao(sc, 1.2)    # мягкие тени под ярусами (в игре — запечённый AO)
EXPORT = globals().get("EXPORT") or L.want_export()
ST = T.stats(sc)
result = L.finish(sc, "TreePine", P, ("Trunk",), CONCEPT_DIR, target=(0.0, 0, 4.0), dist=16.5, views=(-20, 30), height=0.18,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature"})
print("RESULT", result, "STATS", ST)
