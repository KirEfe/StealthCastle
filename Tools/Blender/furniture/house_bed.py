"""Кровать старого дома (концепт: ArtSource/Generated/Props/bed/concept.jpg). Замена Bed_Hunyuan.

Деревянная кровать из грубых досок: четыре толстых столба с тёсаными навершиями (у изголовья выше),
изголовье и изножье — щит из досок с арочной верхней доской, по бокам — царги. Внутри — соломенный тюфяк,
подушка у изголовья, лоскутное одеяло свисает по бокам почти до пола, поверх у подушки — сложенный зелёный плед.
Изголовье — в +X, лицо (длинный бок) — в −Y. Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
import house_parts_seating as H  # noqa: E402

importlib.reload(L)
importlib.reload(S)
importlib.reload(H)

P = dict(
    L=1.53, W=1.04,                   # габарит каркаса: длина (X, изголовье в +X), ширина по столбам (Y)
    post=0.13, post_head=0.95, post_foot=0.62,   # сечение столба, высота столба без навершия
    cap=(0.085, 0.09),                # навершие: радиус, высота
    head=(0.30, 0.80, 0.11),          # изголовье: низ щита, верх щита по краям, подъём арки к середине
    foot=(0.20, 0.50, 0.07),          # изножье: то же
    board_t=0.05, rail_h=0.2,         # толщина щитов, высота верхней доски с аркой
    side_z=(0.17, 0.40), side_t=0.06,  # царги: низ/верх, толщина
    mattress_top=0.52,
    quilt_x=(-0.62, 0.16), quilt_top=0.565, quilt_drop=(0.40, 0.34),   # одеяло: от/до по X, верх, свес спереди/сзади
    quilt_patches=(4, 3), quilt_over=0.11,   # на сколько одеяло шире тюфяка с каждой стороны
    plaid_x=(0.06, 0.30),             # сложенный плед поверх одеяла у подушки
    pillow=(0.30, 0.50, 0.17), pillow_x=0.47,
    seed=8,
    ink=0.05, ink_fine=0.012,
)
WOOD = (0.52, 0.33, 0.20)
WOOD_PANEL = (0.46, 0.29, 0.18)
STRAW = (0.80, 0.66, 0.40)
PILLOW = (0.80, 0.74, 0.64)
PLAID = (0.54, 0.58, 0.44)
PATCHES = [(0.52, 0.42, 0.52), (0.46, 0.53, 0.40), (0.72, 0.58, 0.30), (0.44, 0.51, 0.60), (0.54, 0.58, 0.44)]
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/bed"
VERSION = "v3"


def end_board(col, name, x, y_half, z0, z1, arch, mat, rnd, t):
    """Щит изголовья/изножья: доски поперёк (вдоль Y) от z0 до z1, верхняя — с аркой (выше к середине)."""
    obs = []
    rh = P['rail_h']
    n = 2
    zb = z1 - rh
    for k in range(n):
        h = (zb - z0) / n
        obs.append(H.plank(col, f"{name}_Board{k}", (2 * y_half, t, h - 0.008), (x, 0, z0 + h * (k + 0.5)), mat,
                           rot=(0, 0, math.pi / 2), lump=0.004, cuts=(6, 0, 1), seed=rnd.randrange(99), bevel=0.006, bseg=1))

    def warp(co, s):
        u = co.x / s[0] + 0.5
        if co.z > 0:
            e = min(u, 1 - u)
            sh = min(max(e, 0.0) / 0.14, 1.0)                     # «плечи» у столбов, дальше мягкая дуга
            co.z += arch * (0.35 * sh ** 0.5 + 0.65 * max(0.0, math.sin(math.pi * u)) ** 1.5)
        co.z += 0.006 * math.sin(u * 9 + 1)
        return co
    top = L.board(col, f"{name}_Top", (2 * y_half, t + 0.025, rh), (x, 0, z1 - rh / 2), mat, cuts=(14, 0, 1),
                  warp=warp, rot=(0, 0, math.pi / 2))
    L.box_uv(top, grain=2, offset=(rnd.random(), rnd.random()))
    L.bevel(top, 0.012, 1)
    obs.append(top)
    return obs


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("Bed")
    col = sc.collection
    m_wood = H.wood("BD_Wood", WOOD)
    m_panel = H.wood("BD_Panel", WOOD_PANEL)
    m_straw = L.material("BD_Straw", STRAW, rough=1.0)
    m_pillow = L.material("BD_Pillow", PILLOW, rough=1.0)
    m_plaid = L.material("BD_Plaid", PLAID, rough=1.0)
    m_patch = [L.material(f"BD_Patch{i}", c, rough=1.0) for i, c in enumerate(PATCHES)]
    Lx, W, T = P['L'], P['W'], P['post']
    px, py = Lx / 2 - T / 2, W / 2 - T / 2
    yin = py - T / 2                       # внутренняя грань столбов

    # --- столбы с навершиями ---
    caps = bmesh.new()
    cr, ch = P['cap']
    for sx in (-1, 1):
        h = P['post_head'] if sx > 0 else P['post_foot']
        for sy in (-1, 1):
            H.plank(col, f"Post_{'H' if sx > 0 else 'F'}{'L' if sy < 0 else 'R'}", (h, T, T), (sx * px, sy * py, h / 2), m_wood,
                    rot=(0, -math.pi / 2, 0), lump=0.006, taper=0.08, cuts=(4, 1, 1), seed=rnd.randrange(99), bevel=0.012, bseg=1)
            S.lathe(caps, [(cr * 0.75, -0.01), (cr, 0.025), (cr * 1.02, ch * 0.6), (cr * 0.8, ch * 0.95), (0.0, ch)], seg=8,
                    center=(sx * px, sy * py, h - 0.012), matrix=L.rot_matrix(rz=math.pi / 8 + rnd.uniform(-0.2, 0.2)),
                    close_bottom=True)
    H.poke_ngons(caps)
    ob = L.new_object(col, "Caps", caps, [m_wood])
    L.box_uv(ob, grain=2)
    L.bevel(ob, 0.008, 1)

    # --- изголовье и изножье ---
    t = P['board_t']
    z0, z1, ar = P['head']
    end_board(col, "Head", px, yin + 0.01, z0, z1, ar, m_panel, rnd, t)
    z0, z1, ar = P['foot']
    end_board(col, "Foot", -px, yin + 0.01, z0, z1, ar, m_panel, rnd, t)

    # --- царги ---
    s0, s1 = P['side_z']
    st = P['side_t']
    for sy in (-1, 1):
        H.plank(col, f"Side_{'L' if sy < 0 else 'R'}", (2 * (px - T / 2) + 0.02, st, s1 - s0), (0, sy * (py + T / 2 - st / 2 - 0.01), (s0 + s1) / 2),
                m_wood, bend=-0.008, lump=0.005, cuts=(8, 0, 1), seed=rnd.randrange(99), bevel=0.01, bseg=1)

    # --- тюфяк, подушка ---
    mt = P['mattress_top']
    bm = bmesh.new()
    mlen = 2 * (px - T / 2) - 0.02
    S.pillow(bm, (mlen, 2 * yin - 0.02, mt - s1 + 0.1), (0, 0, (mt + s1 - 0.1) / 2), e_side=0.15, e_top=0.35, nu=20, nv=6,
             sag=0.01)
    L.new_object(col, "Mattress", bm, [m_straw])
    bm = bmesh.new()
    pw, pd, ph = P['pillow']
    S.pillow(bm, (pw, pd, ph), (0, 0, 0), e_side=0.6, e_top=0.75, nu=16, nv=6, sag=0.03,
             matrix=L.rot_matrix(ry=math.radians(-24), rz=math.radians(4), loc=(P['pillow_x'], 0.02, mt + ph * 0.42)))
    L.new_object(col, "Pillow", bm, [m_pillow])

    # --- лоскутное одеяло: верх по тюфяку, по бокам свисает складками ---
    qx0, qx1 = P['quilt_x']
    qt = P['quilt_top']
    hw = yin + P["quilt_over"]               # одеяло шире тюфяка — ложится на царги
    dropf, dropb = P['quilt_drop']
    npx, npy = P['quilt_patches']
    run = dropf + 2 * hw + dropb
    patch = [[rnd.randrange(len(PATCHES)) for _ in range(npy + 2)] for _ in range(npx)]
    for i in range(npx):
        for j in range(npy + 2):
            while (i and patch[i][j] == patch[i - 1][j]) or (j and patch[i][j] == patch[i][j - 1]):
                patch[i][j] = rnd.randrange(len(PATCHES))

    def drape(top, x0, x1, df, db, puff, ph):
        def fn(u, v):
            x = x0 + (x1 - x0) * u
            s = v * (df + 2 * hw + db) - df - hw     # s < −hw — свес спереди, s > hw — сзади
            if abs(s) <= hw:
                y = s
                z = top + puff * math.cos(s / hw * math.pi / 2) + 0.008 * math.sin(u * 13 + ph) * math.sin(v * 9)
            else:
                k = abs(s) - hw
                sg = 1 if s > 0 else -1
                bend = min(k / 0.05, 1.0)
                fold = 0.022 * math.sin(u * (x1 - x0) / 0.16 * math.pi + ph) * min(k / 0.12, 1.0)
                y = sg * (hw + 0.035 * math.sin(bend * math.pi / 2) + 0.012 * k + fold)
                z = top - k * (0.6 + 0.4 * bend)
            if u < 0.02 or u > 0.98:
                z -= 0.004
            return (x, y, z)
        return fn
    bm = bmesh.new()
    nu, nv = npx * 4, 20

    def qmi(i, j):
        v = (j + 0.5) / nv * run
        jj = 0 if v < dropf else (npy + 1 if v > dropf + 2 * hw else 1 + min(int((v - dropf) / (2 * hw) * npy), npy - 1))
        return patch[i * npx // nu][jj]
    H.sheet(bm, drape(qt, qx0, qx1, dropf, dropb, 0.02, 0.5), nu, nv, 0.03, mi_fn=qmi)
    L.new_object(col, "Quilt", bm, m_patch)

    # --- сложенный плед у подушки: толще, свисает короче ---
    a0, a1 = P['plaid_x']
    bm = bmesh.new()
    H.sheet(bm, drape(qt + 0.035, a0, a1, dropf * 0.75, dropb * 0.6, 0.025, 2.0), 6, 16, 0.05)
    L.new_object(col, "Plaid", bm, [m_plaid])
    return sc


H.prep_ink()
sc = build()
H.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Post", "Head", "Foot", "Side")
if __name__ != "__probe__":
    result = L.finish(sc, "Bed", P, FRAME, CONCEPT_DIR, target=(0.0, 0, 0.42), dist=3.6, views=(-38, 30), height=0.55,
                      version=VERSION, export=EXPORT, res=(1100, 900), meta={"collider": "box"})
    print("RESULT", result)
