"""Общие части вариантов деревьев (TreePine_B/_C и др.): ель с ярусами лап, у которой можно задать изгиб вершины,
пропуски лап в ярусе (редкая старая ель) и обломанные сучки на голом стволе.

Логика лап и ствола — как в nat_tree_pine.py (тот скрипт не меняется), сюда вынесено, чтобы варианты не копировали код.
furn_lib / nat_parts_trees / furn_shapes не меняет — только пользуется ими. Все размеры — в P скрипта варианта.
"""
import math
import random

import bmesh
from mathutils import Vector

import furn_lib as L
import nat_parts_trees as T
from furn_shapes import lathe


def _bend_fn(P):
    """Изгиб вершины: сдвиг по X, растёт квадратично от bend_z до H (0 у земли — ствол остаётся в начале координат)."""
    b, z0, H = P.get('bend', 0.0), P.get('bend_z', 0.0), P['H']

    def f(z):
        return b * max(0.0, (z - z0) / (H - z0)) ** 2 if b else 0.0
    return f


def _interp(table, z):
    for (z0, r0), (z1, r1) in zip(table[:-1], table[1:]):
        if z0 - 1e-6 <= z <= z1 + 1e-6:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return table[-1][1] if z > table[-1][0] else table[0][1]


def pine(sc, P, bark, dark, mid, alt, light, prefix):
    """Ель: объекты Trunk (толстый контур), Stubs (сучки, тонкий), Needles (хвоя, тонкий)."""
    rnd = random.Random(P['seed'])
    col = sc.collection
    bend = _bend_fn(P)
    m_bark = L.material(prefix + "_Bark", bark, tex="T_bark_stump.jpg", tex_mix=0.6)
    m_ndl = T.foliage_material(prefix + "_Needles", dark, mid, light, patch=0.55, dabs=2.2,
                               streak=(9.0, 1.6, 0.35), light_amt=0.5, alt=alt)

    # --- ствол ---
    bm = bmesh.new()
    zs = [z for z, _ in P['trunk']]
    pts = T.catmull([Vector((0.02 * math.sin(z * 1.3) + bend(z), 0.0, z)) for z in zs], P.get('trunk_n', 16))
    radii = [_interp(P['trunk'], p.z) for p in pts]
    pts[0].z = -0.02
    T.rtube(bm, pts, radii, seg=14, ridges=P['trunk_ridges'], ridge_amp=P['trunk_ridge_amp'], twist=P['trunk_twist'],
            uv_scale=0.8, cap0=True, cap1=True)
    L.new_object(col, "Trunk", bm, [m_bark])

    # --- обломанные сучки на голом стволе: (z, угол от +X в градусах, длина, радиус у ствола, подъём) ---
    if P.get('stubs'):
        bm = bmesh.new()
        for k, (z, yaw, ln, r, rise) in enumerate(P['stubs']):
            a = math.radians(yaw)
            d = Vector((math.cos(a), math.sin(a), 0.0))
            rt = _interp(P['trunk'], z)
            p0 = Vector((bend(z), 0, z)) + d * rt * 0.3
            ctrl = [p0, p0 + d * (rt + ln * 0.45) + Vector((0, 0, rise * 0.4)),
                    p0 + d * (rt + ln) + Vector((0, 0, rise))]
            T.limb(bm, ctrl, r, r * 0.45, step=0.2, seg=7, uv_scale=0.8, ridges=2, ridge_amp=0.1, jitter=0.05,
                   seed=40 + k)
        L.new_object(col, "Stubs", bm, [m_bark])

    # --- хвоя: ярусы лап ---
    bm = bmesh.new()
    uvl = T.uv_layer(bm)
    t = P['lobe_tilt']
    skips = P.get('tier_skip', ())
    tints = P.get('tints', (0.0, 0.0, 0.0, 0.15, 0.3, 0.8, 1.0))
    nu, nv = P.get('lobe_nu', 14), P.get('lobe_nv', 8)
    jl = P.get('lobe_len_jit', (0.9, 1.06))
    for ti, (zb, R, n) in enumerate(P['tiers']):
        a, c, dr = R * P['lobe_a'], R * P['lobe_c'], R * P['lobe_droop']
        zc = zb + a * math.sin(t) + dr * math.cos(t) + c * 0.45
        top = zc + a * math.sin(t) + c
        cr = R * P['core']
        vs = lathe(bm, [(0.0, zc - c), (cr, zc), (cr * 0.6, top), (cr * 0.25, top + 0.45), (0.0, top + 0.6)], seg=10)
        for v in vs:
            v.co.x += bend(v.co.z)
        for f in {f for v in vs for f in v.link_faces}:
            for lp in f.loops:
                lp[uvl].uv = (0.3, 0.5)
        ph = rnd.uniform(0, 6.28)
        skip = set(rnd.sample(range(n), skips[ti])) if ti < len(skips) and skips[ti] else set()
        for k in range(n):
            yaw = ph + 2 * math.pi * k / n + rnd.uniform(-0.15, 0.15)
            ak = a * rnd.uniform(*jl)
            tint = rnd.choice(tints)
            if k in skip:
                continue
            dist = R - (ak * math.cos(t) - dr * math.sin(t)) - R * 0.08
            T.ellipsoid(bm, (math.cos(yaw) * dist + bend(zc), math.sin(yaw) * dist, zc + rnd.uniform(-0.06, 0.06)), ak,
                        R * P['lobe_b'] * rnd.uniform(0.9, 1.1), c, yaw=yaw, tilt=t, droop=dr, flat=0.5,
                        amp=P['lobe_amp'], seed=ti * 20 + k, taper=P['lobe_taper'], nu=nu, nv=nv, tint=tint)
    zb, r = P['apex']
    H = P['H']
    prof = [(0.0, zb - 0.1)] + [(r * (1 - u) ** 1.4 * (1 + 0.25 * math.sin(u * math.pi)) + 0.05 * (1 - u), zb + (H - zb) * u)
                                for u in (0.0, 0.2, 0.4, 0.6, 0.8)] + [(0.035, H - 0.12), (0.0, H - 0.04)]
    vs = lathe(bm, prof, seg=12)
    for v in vs:
        v.co.x += bend(v.co.z) + 0.05 * ((v.co.z - zb) / (H - zb)) ** 2
    for f in {f for v in vs for f in v.link_faces}:
        for lp in f.loops:
            lp[uvl].uv = (0.35, 0.5)
    for f in bm.faces:
        f.smooth = True
    for v in bm.verts:
        v.co.y *= P['y_scale']
    L.new_object(col, "Needles", bm, [m_ndl])
    return sc
