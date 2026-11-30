"""Алтарь: каменная чаша на резном столбе (концепт: Concepts/Altars/altar_stone_bowl.jpg, папка altar_stone_bowl).

Квадратный столб, расширяется книзу, на плите-основании; сверху широкая мелкая чаша; спиральные руны —
рельефные полоски на гранях; мох у основания; подношения (камешки, перо, сухие цветы); железный
подсвечник с крючком и свеча в чаше. Огонь (Flame) — кончик фитиля, горит/не горит — в Unity.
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
    plinth=(0.76, 0.15), plinth_flare=0.03,        # плита-основание: сторона, высота, расширение книзу
    pillar_w=0.52, pillar_h=0.60, pillar_flare=0.12,  # столб: ширина верха, высота, доля расширения к низу
    bowl_r=0.44, bowl_seg=36, bowl_foot_r=0.27,                      # чаша: внешний радиус
    bowl_z0=0.74, bowl_rim=0.99, bowl_floor=0.87,
    rune_r=0.017, rune_flat=0.5,                  # рельеф рун: полуширина, выступ (доля)
    holder_s=1.2, hook_deg=20,
    candle_r=0.055, candle_h=0.24, wick_h=0.022,
    moss_faces=(1.1, 1.0, 0.6, 1.0), seed=11,   # мох: сколько на гранях (перед, право, зад, лево)
    ink=0.05, ink_fine=0.012,
)
STONE = (0.60, 0.62, 0.60)
STONE_RUNE = (0.36, 0.37, 0.40)
MOSS = (0.42, 0.47, 0.25)
STONE_IN = (0.50, 0.49, 0.54)                # нутро чаши — нарисованная фиолетово-серая тень, как в концепте
IRON = (0.27, 0.25, 0.26)
WAX = (0.93, 0.86, 0.70)
WICK = (0.13, 0.10, 0.08)
PEBBLE = (0.47, 0.43, 0.47)
FEATHER = (0.56, 0.54, 0.53)
FEATHER_TIP = (0.28, 0.27, 0.29)
STEM = (0.48, 0.40, 0.24)
PETAL = (0.78, 0.58, 0.38)
PETAL_C = (0.47, 0.32, 0.50)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/altar_stone_bowl"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("AltarStoneBowl")
    col = sc.collection
    m_stone = L.material("ASB_Stone", STONE, rough=0.95)
    m_rune = L.material("ASB_Rune", STONE_RUNE, rough=0.95)
    m_moss = L.material("ASB_Moss", MOSS)
    m_in = L.material("ASB_StoneIn", STONE_IN, rough=0.95)
    m_iron = L.material("ASB_Iron", IRON, rough=0.6)
    m_wax = L.material("ASB_Wax", WAX, rough=0.6)
    m_wick = L.material("ASB_Wick", WICK)
    m_peb = L.material("ASB_Pebble", PEBBLE)
    m_fea = L.material("ASB_Feather", FEATHER)
    m_fea2 = L.material("ASB_FeatherTip", FEATHER_TIP)
    m_stem = L.material("ASB_Stem", STEM)
    m_pet = L.material("ASB_Petal", PETAL)
    m_pc = L.material("ASB_PetalC", PETAL_C)

    # --- плита-основание: шире книзу, обколотые рёбра ---
    pw, ph = P['plinth']

    def warp_plinth(co, size):
        t = (co.z + size[2] / 2) / size[2]
        k = 1 + P['plinth_flare'] * (1 - t)
        co.x *= k
        co.y *= k
        return co
    plinth = L.board(col, "Plinth", (pw, pw, ph), (0, 0, ph / 2), m_stone, cuts=(4, 4, 1), warp=warp_plinth,
                     )
    A.noisy(plinth.data.vertices, 0.012, freq=4.0, seed=2, axes=(1, 1, 0.6))
    L.bevel(plinth, 0.022, 2)

    # --- столб: квадратный, грани вогнуто расширяются книзу ---
    W, H, fl = P['pillar_w'], P['pillar_h'], P['pillar_flare']
    z0 = ph

    def hw(z):
        t = min(max((z - z0) / H, 0.0), 1.0)
        return W / 2 * (1 + fl * (1 - t) ** 1.6)

    def warp_pillar(co, size):
        t = (co.z + size[2] / 2) / size[2]
        k = 1 + fl * max(1 - t, 0.0) ** 1.6
        co.x *= k
        co.y *= k
        return co
    pillar = L.board(col, "Pillar", (W, W, H + 0.01), (0, 0, z0 + H / 2 - 0.005), m_stone, cuts=(2, 2, 8), warp=warp_pillar)
    A.noisy(pillar.data.vertices, 0.006, freq=5.0, seed=5, axes=(1, 1, 0.3))
    L.bevel(pillar, 0.028, 2)

    # --- руны: рельефные полоски на гранях; (u, z) грани «перед» поворачиваются на k·90° ---
    bm = bmesh.new()

    def on_face(k, u, z, out=0.0):
        p = Vector((u, -hw(z) - out, z))
        a = k * math.pi / 2
        return Vector((p.x * math.cos(a) - p.y * math.sin(a), p.x * math.sin(a) + p.y * math.cos(a), p.z))

    def normal(k):
        a = k * math.pi / 2
        return Vector((math.sin(a), -math.cos(a), 0))

    def rune(k, uv_pts, r=None):
        r = r or P['rune_r']
        pts = [on_face(k, u, z, -r * 0.15) for u, z in uv_pts]
        A.add_tube(bm, pts, r, ring=4, mi=0, up=normal(k), flat=P['rune_flat'], cap=True)

    def line(k, a, b, n=3):
        rune(k, [(a[0] + (b[0] - a[0]) * i / (n - 1), a[1] + (b[1] - a[1]) * i / (n - 1)) for i in range(n)])

    zb = z0  # низ грани
    # перед (как левая грань концепта): малая спираль, «R», большая спираль с хвостом, черточки
    rune(0, A.spiral((-0.105, zb + 0.47), 0.018, 0.062, 1.6, 20, phase=0.0))
    line(0, (0.05, zb + 0.43), (0.05, zb + 0.53))
    rune(0, [(0.05, zb + 0.53), (0.085, zb + 0.53), (0.095, zb + 0.505), (0.07, zb + 0.485), (0.05, zb + 0.485)])
    line(0, (0.065, zb + 0.485), (0.10, zb + 0.43))
    big = A.spiral((-0.02, zb + 0.22), 0.022, 0.115, 2.3, 34, phase=0.6)
    tail = [(big[-1][0] - 0.03, big[-1][1] + 0.05), (big[-1][0] - 0.05, big[-1][1] + 0.10)]
    rune(0, big + tail)
    line(0, (-0.19, zb + 0.30), (-0.19, zb + 0.36))
    line(0, (0.17, zb + 0.30), (0.17, zb + 0.20))
    # бока (как правая грань концепта): черта сверху, малая спираль, большая спираль, малая внизу, дуги
    for k, s in ((1, 1), (3, -1)):
        line(k, (0.0 * s, zb + 0.56), (0.0, zb + 0.50))
        rune(k, A.spiral((0.13 * s, zb + 0.53), 0.016, 0.04, 1.4, 14, phase=1.0, sign=s))
        rune(k, A.spiral((-0.01 * s, zb + 0.35), 0.022, 0.105, 2.1, 30, phase=2.0, sign=-s))
        rune(k, A.spiral((-0.09 * s, zb + 0.13), 0.016, 0.05, 1.5, 16, phase=0.3, sign=s))
        rune(k, [(0.16 * s, zb + 0.24), (0.185 * s, zb + 0.20), (0.17 * s, zb + 0.15), (0.14 * s, zb + 0.12)])
    # зад — попроще
    rune(2, A.spiral((0.0, zb + 0.33), 0.022, 0.1, 2.0, 26, phase=0.0))
    line(2, (-0.15, zb + 0.5), (-0.15, zb + 0.42))
    line(2, (0.15, zb + 0.5), (0.15, zb + 0.42))
    runes = L.new_object(col, "Runes", bm, [m_rune])

    # --- чаша: тело вращения; на ободе — ступенька внутрь ---
    R = P['bowl_r']
    zb0, zr, zf = P['bowl_z0'], P['bowl_rim'], P['bowl_floor']
    rb = P['bowl_foot_r']                      # низ чаши — круглое «полушарие» от опоры до обода
    prof = [(0, zb0)] + [(rb + (R - rb) * math.sin(a), zb0 + (zr - 0.05 - zb0) * (1 - math.cos(a)))
                         for a in [math.pi / 2 * i / 6 for i in range(6)]] + [(R, zr - 0.025), (R - 0.006, zr - 0.004), (R - 0.025, zr),
            (R - 0.07, zr - 0.003), (R - 0.078, zr - 0.02), (R - 0.09, zr - 0.035), (R - 0.13, zf + 0.06),
            (0.2, zf + 0.018), (0.11, zf + 0.003), (0, zf)]
    bm = bmesh.new()
    A.add_lathe(bm, prof, seg=P['bowl_seg'], mi=0, jitter=0.03, seed=4)
    for f in bm.faces:                         # нутро чаши (ниже ступеньки обода) — тёмная «тень»
        c = f.calc_center_median()
        if c.z > zb0 + 0.01 and Vector((c.x, c.y)).length < R - 0.085 and f.normal.z > -0.2:
            f.material_index = 1
        elif f.normal.z < -0.35:               # низ чаши снаружи — тоже в тени (читается «полушарие»)
            f.material_index = 1
    bowl = L.new_object(col, "Bowl", bm, [m_stone, m_in])
    # сколы на ободе: несколько вершин обода опущены
    rim_vs = [v for v in bowl.data.vertices if v.co.z > zr - 0.03 and Vector((v.co.x, v.co.y)).length > R - 0.1]
    for ang in (0.4, 1.9, 3.3, 4.6):
        d = Vector((math.cos(ang), math.sin(ang)))
        for v in rim_vs:
            dd = Vector((v.co.x, v.co.y)).normalized().dot(d)
            if dd > 0.985:
                v.co.z -= 0.014 * (dd - 0.985) / 0.015

    # --- подсвечник: толстое кольцо-стакан на поддоне + крючок ---
    zf = P['bowl_floor'] - 0.003
    bm = bmesh.new()
    hs = P['holder_s']
    hp = [(0, zf), (0.088 * hs, zf), (0.092 * hs, zf + 0.012), (0.08 * hs, zf + 0.018), (0.072 * hs, zf + 0.022),
          (0.074 * hs, zf + 0.062), (0.066 * hs, zf + 0.07), (0.054 * hs, zf + 0.066), (0.052 * hs, zf + 0.03), (0, zf + 0.03)]
    A.add_lathe(bm, hp, seg=20, mi=0)
    ha = math.radians(P['hook_deg'])           # крючок справа-сзади: выходит из стенки, поднимается, загибается назад
    dx, dy = math.cos(ha), math.sin(ha)
    hook = []
    for i in range(16):
        a = math.pi * 1.35 * i / 15            # дуга-крючок в вертикальной плоскости
        rr = 0.072 * hs + 0.045 - 0.045 * math.cos(a)
        zz = zf + 0.045 + 0.05 * math.sin(a) + 0.04 * min(i / 6, 1)
        hook.append((dx * rr, dy * rr, zz))
    A.add_tube(bm, hook, [0.012] * 14 + [0.014, 0.015], ring=6, mi=0, up=(-dy, dx, 0), flat=1.0)
    holder = L.new_object(col, "Holder", bm, [m_iron])

    # --- свеча с наплывами ---
    bm = bmesh.new()
    cz = zf + 0.03
    h = P['candle_h']
    cr = P['candle_r']
    vs = L.add_cyl(bm, cr, cr * 0.97, h, (0, 0, cz + h / 2), seg=14)
    top = cz + h - 0.006
    L.add_torus(bm, cr - 0.004, 0.008, (0, 0, top), seg=14, ring=6)
    for k in range(6):
        a = rnd.uniform(-2.6, 0.6)                 # потёки в основном спереди
        ln = rnd.uniform(0.03, 0.09)
        w = rnd.uniform(0.014, 0.02)
        x, y = math.cos(a) * (cr + 0.001), math.sin(a) * (cr + 0.001)
        L.add_cyl(bm, w / 2, w / 2, ln, (x, y, top - ln / 2), seg=6)
        L.add_blob(bm, (w * 1.3, w * 1.3, w * 1.4), (x, y, top - ln), 0)
    L.add_cyl(bm, 0.004, 0.003, P['wick_h'], (0, 0, top + P['wick_h'] / 2), seg=6, mi=1)
    L.new_object(col, "Candle", bm, [m_wax, m_wick])
    flame = (0, 0, top + P['wick_h'])

    # --- мох: пласты по периметру (без швов на углах): «ковёр» на столбе (выше у углов), на плите, свисание ---
    from mathutils import noise as nz
    bm = bmesh.new()
    pz = ph
    amount = P['moss_faces']

    def n1(x, s_):
        return nz.noise(Vector((x, s_ * 3.7 + 0.5, 0.31)))

    def perim(sp):
        """Параметр по периметру (0..4, старт с середины задней грани) → грань k, u ∈ [-1, 1], доля мха, нормаль."""
        sp = (sp + 2.5) % 4.0
        k = min(int(sp), 3)
        u = (sp - k) * 2 - 1
        kn = k + (1 if u > 0 else -1)
        w = max(abs(u) - 0.8, 0) / 0.2 * 0.5           # у угла — сглаживаем к соседней грани
        amt = amount[k] * (1 - w) + amount[kn % 4] * w
        nr = (normal(k) * (1 - w) + normal(kn) * w).normalized()
        return k, u, amt, nr

    def place(k, u, r, z):
        a_ = k * math.pi / 2
        x, y = u * r, -r
        return Vector((x * math.cos(a_) - y * math.sin(a_), x * math.sin(a_) + y * math.cos(a_), z))

    def skirt(u_, v):
        sp = u_ * 4
        k, u, amt, nr = perim(sp)
        edge = max(abs(u) - 0.55, 0) / 0.45
        patch = 0.3 + 1.2 * max(n1(sp * 2.2, 5) + 0.2, 0.0)   # пятна: местами мох почти сходит на нет
        top = 0.012 + amt * patch * (0.035 + 0.035 * (n1(sp * 3, 1) + 1) + 0.2 * edge ** 1.5 + 0.1 * max(n1(sp * 7, 2), 0))
        z = pz - 0.01 + v * top
        return place(k, u, hw(z) + 0.009, z), nr
    A.add_sheet(bm, skirt, 58, 2, thick=0.02)

    def ring(u_, v):
        sp = u_ * 4
        k, u, amt, nr = perim(sp)
        f0 = hw(pz)
        extra = amt * (0.015 + 0.12 * max(n1(sp * 3.5, 3) + 0.05, 0))
        reach = f0 + 0.005 + v * min(extra, pw / 2 + 0.001 - f0)   # ряды не сливаются (иначе контур даёт «иглы»)
        return place(k, u, reach, pz + 0.012), (0, 0, 1)
    A.add_sheet(bm, ring, 46, 2, thick=0.02)

    def drape(u_, v):
        sp = u_ * 4
        k, u, amt, nr = perim(sp)
        ln = 0.012 + amt * max(n1(sp * 3.5, 3) - 0.1, 0) * 0.14   # свисает там, где мох на плите дошёл до края
        z = pz + 0.006 - v * ln
        r = pw / 2 * (1 + P['plinth_flare'] * (1 - z / ph)) + 0.01
        return place(k, u, r, z), nr
    A.add_sheet(bm, drape, 46, 2, thick=0.02)
    L.new_object(col, "Moss", bm, [m_moss])

    # --- подношения на земле ---
    bm = bmesh.new()
    for i, (x, y, s) in enumerate([(-0.5, -0.2, 0.09), (-0.44, -0.36, 0.06), (-0.6, -0.33, 0.045), (-0.36, -0.48, 0.04),
                                   (0.48, 0.32, 0.08), (0.58, 0.2, 0.05), (0.56, 0.06, 0.035)]):
        A.add_rock(bm, (s * 1.3, s, s * 0.7), (x, y, s * 0.18), seed=20 + i, amp=0.2, mi=0, subdiv=2,
                   matrix=L.rot_matrix(rz=rnd.uniform(0, 3)))
    L.new_object(col, "Pebbles", bm, [m_peb])

    bm = bmesh.new()   # перо: плоская лопасть, тёмный кончик, стержень
    fm = L.rot_matrix(rz=math.radians(-18), loc=(-0.2, -0.5, 0.008))
    L.add_blob(bm, (0.26, 0.055, 0.01), (0, 0, 0), 0, fm)
    L.add_blob(bm, (0.08, 0.05, 0.011), (-0.11, 0.0, 0.0005), 1, fm)
    A.add_tube(bm, [fm @ Vector((-0.13, 0.0, 0.004)), fm @ Vector((0.17, 0.0, 0.004))], 0.004, ring=4, mi=1)
    L.new_object(col, "Feather", bm, [m_fea, m_fea2])

    bm = bmesh.new()   # сухие цветы: два стебля, головки
    for k, (ang, ln) in enumerate(((math.radians(20), 0.26), (math.radians(35), 0.2))):
        x0, y0 = 0.16, -0.56 + k * 0.03
        tip = (x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln, 0.012)
        A.add_tube(bm, [(x0, y0, 0.006), ((x0 + tip[0]) / 2, (y0 + tip[1]) / 2 + 0.01, 0.01), tip], 0.005, ring=4, mi=0)
        for j in range(2 if k == 0 else 1):
            hx = tip[0] - j * 0.07 * math.cos(ang) + j * 0.03
            hy = tip[1] - j * 0.07 * math.sin(ang) - j * 0.02
            L.add_blob(bm, (0.07, 0.07, 0.024), (hx, hy, 0.022), 1, L.rot_matrix(rx=0.3))
            L.add_blob(bm, (0.028, 0.028, 0.02), (hx, hy, 0.034), 2)
    L.add_blob(bm, (0.04, 0.028, 0.012), (0.12, -0.66, 0.006), 1)   # опавший лепесток
    L.new_object(col, "Flowers", bm, [m_stem, m_pet, m_pc])
    return sc, flame


sc, flame = build()
EXPORT = globals().get("EXPORT") or L.want_export()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("TRIS", A.tri_count(objs))
A.preview_ao(sc)
result = L.finish(sc, "AltarStoneBowl", P, ("Plinth", "Pillar", "Bowl"), CONCEPT_DIR, target=(0, 0, 0.55), dist=3.1,
                  views=(-42, 35), height=0.42, version="v13", export=EXPORT,
                  meta={"collider": "box", "sockets": {"Flame": flame}})
print("RESULT", result)
