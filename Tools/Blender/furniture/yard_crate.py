"""Ящик с мешками (концепт: ArtSource/Generated/Props/crate/concept2.jpg — по нему была старая модель) — замена Crate_Hunyuan.

Сколоченный ящик из серых обветренных досок: на каждой грани — угловые доски-стойки и верхняя/нижняя обвязка,
между ними утопленная филёнка из трёх горизонтальных досок; крышка — обвязка по краю и три доски внутри.
Понизу — мох. Сверху — два мешка из мешковины: один стоит, завязан верёвкой (горловина с вихром), второй лежит
за ним справа. Толстый контур — спрятанное ядро Core (тёмный короб чуть за филёнками: он же виден в щелях);
доски и мешки — тонкий. Габарит — как у старой модели (0,96 × 0,88 × 1,16). Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import altar_parts as A  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
import nat_parts_wood as W  # noqa: E402
import yard_parts_utensils as U  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

importlib.reload(L)
importlib.reload(S)
importlib.reload(W)
importlib.reload(U)

P = dict(
    box=(0.94, 0.86, 0.71),                     # ящик: X, Y, высота с крышкой
    t=0.035, post_w=0.09, rail_w=0.085,         # толщина досок каркаса, ширина угловых досок и обвязки
    panel_in=0.022, panel_t=0.025, panel_n=3, plank_gap=0.007,   # филёнка: утоплена, толщина, число досок, щель
    lid_border=0.1, lid_over=0.01, lid_n=3,
    warp=0.006,                                 # кривизна досок (м)
    core_in=0.03,                               # ядро: насколько внутрь от наружной плоскости
    # мешок стоя: низ (x, y), высота, радиус, наклон (град, вбок по X), поворот (град)
    sack_up=((-0.16, -0.1), 0.48, 0.23, 14, 20),
    # мешок лёжа: центр (x, y), размер, поворот (град), подъём левого конца (град)
    sack_lie=((0.19, 0.1), (0.62, 0.38, 0.26), -22, -12),
    rope_r=0.011,
    moss=(0.0, 0.16, 0.38),                     # мох понизу: от низа стойки (м) полный, до — нет; доля
    seed=4,
    ink=0.05, ink_fine=0.02,
)
WOOD = (0.50, 0.46, 0.41)
WOOD_FRAME = (0.44, 0.40, 0.35)
CORE = (0.16, 0.14, 0.12)
BURLAP_D, BURLAP_L = (0.66, 0.58, 0.45), (0.76, 0.68, 0.53)
ROPE = (0.62, 0.53, 0.38)
MOSS = (0.42, 0.50, 0.20)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/crate"
VERSION = "v4"


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("Crate")
    col = sc.collection
    m_wood = L.material("YCR_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.65)
    m_frame = L.material("YCR_Frame", WOOD_FRAME, tex="T_wood_beam.jpg", tex_mix=0.65)
    # мох — только понизу: нижняя обвязка целиком, угловые доски — у земли (z в материале — свои оси доски,
    # начало доски в её центре, поэтому для стоек отсчёт от −половины высоты)
    m_rail_moss = L.material("YCR_FrameMoss", WOOD_FRAME, tex="T_wood_beam.jpg", tex_mix=0.65)
    W.moss_paint(m_rail_moss, MOSS, scale=4.0, cover=P['moss'][2], z_lo=1.0, z_hi=2.0)
    m_post = L.material("YCR_Post", WOOD_FRAME, tex="T_wood_beam.jpg", tex_mix=0.65)
    m_core = L.material("YCR_Core", CORE)
    m_sack = W.moss_material("YCR_Burlap", BURLAP_D, BURLAP_L, scale=18.0)
    m_rope = L.material("YCR_Rope", ROPE)

    BX, BY, BH = P['box']
    t, pw, rw = P['t'], P['post_w'], P['rail_w']
    HW = BH - t                                  # стенки — под обвязкой крышки
    W.moss_paint(m_post, MOSS, scale=4.0, cover=P['moss'][2], z_lo=-HW / 2 + P['moss'][0], z_hi=-HW / 2 + P['moss'][1])
    n_b = [0]

    def bd(size, loc, mat, grain):
        """Доска с лёгким изгибом вдоль длинной оси и случайным перекосом."""
        n_b[0] += 1
        cuts = [0, 0, 0]
        cuts[grain] = 3
        ph = rnd.uniform(0, 6.28)
        amp = P['warp'] * rnd.uniform(0.4, 1.0)
        thin = min(range(3), key=lambda i: size[i])

        def warp(co, s):
            u = co[grain] / s[grain]
            co[thin] += amp * math.sin(math.pi * (u + 0.5)) * 0.5 + 0.002 * math.sin(ph + u * 9)
            return co
        ob = L.board(col, f"Board_{n_b[0]:02d}", size, loc, mat, cuts=tuple(cuts), warp=warp,
                     rot=(rnd.uniform(-0.01, 0.01), rnd.uniform(-0.01, 0.01), 0))
        L.box_uv(ob, grain=grain, offset=(rnd.random(), rnd.random()))
        L.bevel(ob, 0.006, 1)
        return ob

    # --- стенки: угловые доски, обвязка, филёнки ---
    for sy in (-1, 1):                           # лицо и спина: угловые доски на всю высоту
        for sx in (-1, 1):
            bd((pw, t, HW), (sx * (BX / 2 - pw / 2), sy * (BY / 2 - t / 2), HW / 2), m_post, 2)
        span = BX - 2 * pw
        for z in (rw / 2, HW - rw / 2):
            bd((span + 0.004, t * 0.9, rw), (0, sy * (BY / 2 - t * 0.45), z), m_rail_moss if z < HW / 2 else m_frame, 0)
        ph_ = (HW - 2 * rw) / P['panel_n']
        for k in range(P['panel_n']):
            z = rw + ph_ * (k + 0.5)
            bd((span + 0.02, P['panel_t'], ph_ - P['plank_gap']),
               (0, sy * (BY / 2 - P['panel_in'] - P['panel_t'] / 2), z), m_wood, 0)
    for sx in (-1, 1):                           # бока: угловые доски впритык к лицевым
        for sy in (-1, 1):
            bd((t, pw, HW), (sx * (BX / 2 - t / 2), sy * (BY / 2 - t - pw / 2), HW / 2), m_post, 2)
        span = BY - 2 * t - 2 * pw
        for z in (rw / 2, HW - rw / 2):
            bd((t * 0.9, span + 0.004, rw), (sx * (BX / 2 - t * 0.45), 0, z), m_rail_moss if z < HW / 2 else m_frame, 1)
        ph_ = (HW - 2 * rw) / P['panel_n']
        for k in range(P['panel_n']):
            z = rw + ph_ * (k + 0.5)
            bd((P['panel_t'], span + 0.02, ph_ - P['plank_gap']),
               (sx * (BX / 2 - P['panel_in'] - P['panel_t'] / 2), 0, z), m_wood, 1)

    # --- крышка: обвязка по краю и доски внутри ---
    lb, lo = P['lid_border'], P['lid_over']
    zt = BH - t / 2
    for sy in (-1, 1):
        bd((BX + 2 * lo, lb, t), (0, sy * (BY / 2 + lo - lb / 2), zt), m_frame, 0)
    for sx in (-1, 1):
        bd((lb, BY + 2 * lo - 2 * lb - 0.004, t), (sx * (BX / 2 + lo - lb / 2), 0, zt), m_frame, 1)
    iw = BY + 2 * lo - 2 * lb
    for k in range(P['lid_n']):
        y = -iw / 2 + iw * (k + 0.5) / P['lid_n']
        bd((BX + 2 * lo - 2 * lb + 0.01, iw / P['lid_n'] - P['plank_gap'], P['panel_t']), (0, y, BH - 0.008 - P['panel_t'] / 2),
           m_wood, 0)

    # --- ядро: тёмный короб за филёнками (толстый контур, видно в щелях) ---
    ci = P['core_in']
    L.board(col, "Core", (BX - 2 * ci, BY - 2 * ci, BH - ci), (0, 0, (BH - ci) / 2), m_core)

    # --- мешки ---
    top = BH - 0.008
    (sx_, sy_), sh, sr, tilt, rz = P['sack_up']
    M = Matrix.Translation((sx_, sy_, top - 0.01)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ \
        Matrix.Rotation(math.radians(tilt), 4, 'Y')
    bm = bmesh.new()
    U.sack(bm, sh, sr, M, seed=P['seed'], mi=0, squash=0.72, bulge_amp=0.1)
    (lx, ly), lsize, lrz, lry = P['sack_lie']
    ML = Matrix.Translation((lx, ly, top + lsize[2] / 2 - 0.02)) @ Matrix.Rotation(math.radians(lrz), 4, 'Z') @ \
        Matrix.Rotation(math.radians(lry), 4, 'Y')
    vs = S.pillow(bm, lsize, e_side=0.28, e_top=0.6, nu=22, nv=10, mi=0)
    A.noisy(vs, 0.018, freq=4.0, seed=P['seed'])
    for v in vs:
        v.co = ML @ v.co
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = L.new_object(col, "Sacks", bm, [m_sack])
    W.smooth(ob)
    L.box_uv(ob, grain=2)

    # верёвка: виток на горловине и два свисающих конца
    bm = bmesh.new()
    rr = P['rope_r']
    neck = M @ Vector((0, 0, sh * 0.8))
    L.add_torus(bm, sr * 0.2, rr, (0, 0, 0), seg=12, ring=5, matrix=Matrix.Translation(neck) @ M.to_3x3().to_4x4())
    L.add_torus(bm, sr * 0.19, rr, (0, 0, 0), seg=12, ring=5,
                matrix=Matrix.Translation(neck + M.to_3x3() @ Vector((0, 0, -0.022))) @ M.to_3x3().to_4x4())
    knot = neck + M.to_3x3() @ Vector((sr * 0.2, -0.01, 0))
    for k, end in enumerate(((0.1, -0.06, -0.13), (0.13, -0.01, -0.1))):
        S.tube(bm, S.spline([knot, knot + Vector(end) * 0.5 + Vector((0.02, 0, 0.02)), knot + Vector(end)], 0.03), rr * 0.9, sides=5)
    ob = L.new_object(col, "Rope", bm, [m_rope])
    W.smooth(ob)
    return sc


sc = build()
W.report(sc)
A.preview_ao(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "Crate", P, ("Core",), CONCEPT_DIR, target=(0.0, 0.0, 0.55), dist=3.6, views=(-35, 25), height=0.33,
                  version=VERSION, export=EXPORT, meta={"collider": "box", "ink": "nature"}, res=(1100, 1100))
print("RESULT", result)
