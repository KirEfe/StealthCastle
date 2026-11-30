"""Сломанный соломенный улей на пне (концепт: ArtSource/Generated/Props/bee_skep/concept.jpg). В Unity — «BeeSkepBroken».

Улей-колпак из витков соломенного жгута (кольца-трубки, к верху уже, на макушке — завиток), жгуты перехвачены
стежками (текстура, нарисованная кодом). Спереди справа — пролом: витки там оборваны (настоящая дыра, видно
внутренность и соты), концы жгутов обтрёпаны соломинами. Улей стоит на низком пне со спилом, кора со мхом,
у корней слева — веточка лаванды.
Толстый контур — пень (Stump); витки, соты, солома, цветы — тонкий. Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
import nat_parts_wood as NW  # noqa: E402
import yard_parts_woven as Y  # noqa: E402
from mathutils import Vector  # noqa: E402

importlib.reload(L)
importlib.reload(S)
importlib.reload(NW)
importlib.reload(Y)

P = dict(
    # пень: радиус у спила, сужение к спилу, высота спила, расширение к корням (вынос, высота), углы корней-лопастей
    R=0.35, taper=0.045, cut_z=0.40, flare=0.075, flare_h=0.12, lobes=(-2.3, -1.0, 0.2, 1.3, 2.5),
    seg=32, nz=8, bark_amp=0.1, bark_t=0.03, seed=5,
    # улей: радиус низа, высота, число витков, толщина жгута (доля шага), макушка
    sk_R=0.285, sk_H=0.5, coils=13, coil_k=0.56, sk_shape=(3.0, 0.5), sk_belly=0.06,
    # пролом: угол центра (рад, −π/2 — лицо), витки от / до, наибольшая полуширина (рад)
    hole_a=-1.6, hole_k=(2, 10), hole_w=1.0, hole_jit=0.22,
    straw_n=1, straw_len=(0.04, 0.06), straw_r=0.011, coil_sides=5, lining_gap=1.5,
    combs=(((0.07, -0.05, 0.0), 0.11, 0.035, 0.35, -0.75), ((0.15, 0.05, 0.0), 0.1, 0.035, 0.15, -0.4)),   # (смещение, радиус, толщина, наклон, поворот)
    ink=0.05, ink_fine=0.02,
)
BARK = (0.42, 0.38, 0.33)
END = (0.72, 0.64, 0.52)
MOSS = (0.40, 0.48, 0.22)
STRAW = (0.88, 0.72, 0.42)
STRAW_DARK = (0.50, 0.36, 0.17)
BIND = (0.76, 0.60, 0.32)
LAV = (0.66, 0.58, 0.84)
LAV_STEM = (0.40, 0.50, 0.32)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/bee_skep"
VERSION = "v4"


def skep_r(h):
    a, b = P['sk_shape']
    t = max(0.0, min(1.0, h / P['sk_H']))
    return P['sk_R'] * max(0.0, 1 - t ** a) ** b * (1 + P['sk_belly'] * math.sin(math.pi * min(1.0, t * 1.4)))


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("BeeSkepBroken")
    col = sc.collection
    m_bark = L.material("BS_Bark", BARK, tex="T_bark_stump.jpg", tex_mix=0.75)
    NW.moss_paint(m_bark, MOSS, scale=3.5, cover=0.45, z_lo=0.05, z_hi=0.42)
    m_end = L.material("BS_End", END, tex="T_end_grain.jpg", tex_mix=0.6)
    stex = Y.straw_tex("T_yard_straw", straw=STRAW, dark=STRAW_DARK, bind=BIND, seed=P['seed'])
    nc = P['coils']
    step = P['sk_H'] / (nc + 0.4)
    rc = step * P['coil_k']
    bind_len = 0.09
    m_straw = Y.tex_material("BS_Straw", stex, scale=(1 / (2 * math.pi * rc), 1 / bind_len))
    m_straw_in = Y.tex_material("BS_StrawIn", stex, scale=(1 / (2 * math.pi * rc), 1 / bind_len), tint=(0.45, 0.38, 0.32))
    ctex = Y.comb_tex("T_yard_comb")
    m_comb = Y.tex_material("BS_Comb", ctex, scale=(7.0, 7.0), rough=0.6)
    m_lav = L.material("BS_Lavender", LAV)
    m_lstem = L.material("BS_LavStem", LAV_STEM)

    # --- пень (толстый контур) ---
    R, cz = P['R'], P['cut_z']
    seed = P['seed']

    def lobes(a):
        return max(max(0.0, math.cos(a - ra)) ** 8 for ra in P['lobes'])

    def rfun(a, z):
        base = (R + P['taper'] * (cz - z)) * NW.bark(a, z, seed, amp=P['bark_amp'], rough=0.02, fz=0.9, fa=3.2)
        return base + P['flare'] * math.exp(-z / P['flare_h']) * (0.3 + lobes(a))

    bm = bmesh.new()
    uvl = NW.uv_layer(bm)
    seg = P['seg']
    rows, _ = NW.column(bm, seg, P['nz'], lambda a, t: cz * t ** 1.25, rfun, mi=0, uv_s=1.6, r_uv=R)
    edge = [Vector((v.co.x, v.co.y, 0)) for v in rows[-1]]
    rings = []
    for k in range(3):
        s = 1 - k / 3
        rings.append([bm.verts.new(Vector((e * ((e.length - P['bark_t']) / e.length) * s).to_tuple()[:2] + (cz,))) for e in edge])
    NW.bridge(bm, rows[-1], rings[0], mi=0, uv_s=1.6)
    for k in range(2):
        NW.bridge(bm, rings[k], rings[k + 1], mi=1)
    NW.fan(bm, rings[-1], (0, 0, cz), mi=1)
    guv = NW.grain_uv((0, 0, cz), (1, 0, 0), (0, 1, 0), R, uv_r=0.46)
    for f in bm.faces:
        if f.material_index == 1:
            for lp in f.loops:
                lp[uvl].uv = guv(lp.vert)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    NW.ground(bm, 0.0)
    L.new_object(col, "Stump", bm, [m_bark, m_end])

    # --- улей: витки жгута снизу вверх, в проломе витки оборваны ---
    bm = bmesh.new()
    z0 = cz
    k0, k1 = P['hole_k']
    ha = P['hole_a']
    ends = []
    last_h = 0.0
    for k in range(nc):
        h = rc + k * step
        rr = skep_r(h) - rc * 0.55
        if rr < rc * 1.2:
            break
        w = 0.0
        if k0 <= k <= k1:
            w = P['hole_w'] * math.sin(math.pi * (k - k0 + 0.5) / (k1 - k0 + 1)) ** 0.7
        if w > 0:
            wa = w * (1 + rnd.uniform(-P['hole_jit'], P['hole_jit']))
            wb = w * (1 + rnd.uniform(-P['hole_jit'], P['hole_jit']))
            a0, a1 = ha + wa, ha - wb + 2 * math.pi
        else:
            a0, a1 = 0.0, 2 * math.pi
        n = max(8, int((a1 - a0) * rr / 0.055))
        closed = w == 0
        pts = [Vector((math.cos(a0 + (a1 - a0) * i / n) * rr, math.sin(a0 + (a1 - a0) * i / n) * rr, z0 + h))
               for i in range(n if closed else n + 1)]
        last_h = h
        rfn = rc if closed else (lambda u: rc * (0.55 + 0.45 * min(1.0, u * 8, (1 - u) * 8)))   # концы жгута в проломе тоньше
        vs = S.tube(bm, pts, rfn, sides=P['coil_sides'], closed=closed, cap=True)
        Y.shift_uv(bm, vs, dv=rnd.uniform(0, 1) * bind_len)
        if not closed:
            for p, q in ((pts[0], pts[0] - pts[1]), (pts[-1], pts[-1] - pts[-2])):
                ends.append((p, q))
    # макушка: тугой завиток
    h_top = last_h + step
    L.add_torus(bm, max(rc * 1.1, skep_r(h_top - rc) * 0.6), rc * 0.95, (0, 0, z0 + h_top - rc * 0.3), seg=12, ring=6)
    L.add_blob(bm, (rc * 2.6, rc * 2.6, rc * 2.0), (0, 0, z0 + h_top + rc * 0.2), subdiv=2)
    skep = L.new_object(col, "Skep", bm, [m_straw])

    # тёмная изнанка улья — только за проломом (видна сквозь дыру), нормали внутрь
    bm = bmesh.new()
    prof = [(skep_r(h) - rc * 1.7, z0 + h) for h in [i * last_h / 8 for i in range(9)]] + [(0.0, z0 + last_h + rc)]
    vs = S.lathe(bm, prof, seg=24)
    fs = list({f for v in vs for f in v.link_faces})
    for f in fs:
        c = f.calc_center_median()
        da = (math.atan2(c.y, c.x) - ha + math.pi) % (2 * math.pi) - math.pi
        if abs(da) < P['lining_gap']:
            bm.faces.remove(f)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.dot(Vector((c.x, c.y, 0))) > 0:
            f.normal_flip()
        f.smooth = True
    L.new_object(col, "Lining", bm, [m_straw_in])

    # обтрёпанная солома на краях пролома
    bm = bmesh.new()
    for i, (p, q) in enumerate(ends[::2]):
        Y.frayed(bm, p, q, n=P['straw_n'], length=P['straw_len'], r=P['straw_r'], seed=i + 3)
    L.new_object(col, "Straws", bm, [m_straw])

    # --- соты внутри, у пролома ---
    bm = bmesh.new()
    d = Vector((math.cos(ha), math.sin(ha), 0))
    for off, r, th, tilt, yaw in P['combs']:
        c = Vector(off) + Vector((0, 0, cz + r * 0.95))
        m = L.rot_matrix(rx=math.pi / 2 - tilt, rz=yaw + ha + math.pi / 2, loc=c)
        L.add_cyl(bm, r, r, th, (0, 0, 0), seg=6, matrix=m)
    combs = L.new_object(col, "Combs", bm, [m_comb])
    L.box_uv(combs, grain=2)

    # --- лаванда у корней слева спереди ---
    bm = bmesh.new()
    base = Vector((-0.27, -0.33, 0.0))
    for i, (dx, dy, hh) in enumerate(((-0.03, -0.01, 0.26), (0.02, -0.03, 0.3), (0.05, 0.0, 0.22), (-0.06, -0.04, 0.18))):
        tip = base + Vector((dx, dy, hh))
        pts = S.spline([base, base.lerp(tip, 0.5) + Vector((dx * 0.3, 0, 0)), tip], 0.03)
        S.tube(bm, pts, 0.004, sides=4, mi=1)
        for j in range(4):
            t = 0.62 + 0.12 * j
            p = pts[min(len(pts) - 1, int(t * (len(pts) - 1)))]
            L.add_blob(bm, (0.026, 0.026, 0.03), p + Vector((0.008 * (-1) ** j, -0.006, 0)), mi=0, subdiv=1)
    L.new_object(col, "Lavender", bm, [m_lav, m_lstem])
    for o in (skep,):
        NW.smooth(o)
    return sc


sc = build()
Y.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Stump",)   # пень — толстый контур; улей (витки, изнанка), соты, солома, лаванда — тонкий
result = L.finish(sc, "BeeSkepBroken", P, FRAME, CONCEPT_DIR, target=(0, 0, 0.46), dist=3.0, views=(-28, 28), height=0.3,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature", "sockets": {}})
print("RESULT", result)
