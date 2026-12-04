"""Мост из корней через овраг (В6, концепт: Concepts/FX/earth/earth_bridge_states.png, кадр 3; утверждён автором 2026-12-03).

Плоская коса из толстых корней (настил ≥ 1,5 м, по нему ходят), по краям — низкие перила из двух свитых тонких
корней, их держат петли от настила. Под настилом — свитая опора до дна оврага и пучок корней в дальнюю стену
(оттуда мост вырос), снизу свисают корешки. На перилах и краях — листья, белые цветки и ягоды земляники.
Светящиеся прожилки — земляничные (цвет Земли).

Оси (Blender): дальний берег — начало координат, мост идёт по +Y к ближнему (в Unity это +Z: точка префаба —
дальний берег, рост по Z — так ждёт BridgeSite3D), верх настила — z = 0 (по нему проходит пол-коллайдер).
Длина = 2 × SliceProfile3D.bridges.halfLength (сейчас 9 м). Профиль оврага v2test (по линии моста): дальняя
кромка y ≈ 0,7, дно (−3,2) с y ≈ 2 до 7,5, ближняя кромка y ≈ 9.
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
    length=9.0,                 # от дальнего берега до ближнего (= 2 × halfLength)
    half_w=0.82,                # полуширина косы настила (настил ≈ 1,9 м с перилами 2,1)
    braid_n=7, braid_r=(0.2, 0.16), braid_wave=5.6, braid_lift=0.06,   # коса: корней, толщина, шаг волны, «через-под»
    fill=(-0.62, -0.31, 0.0, 0.31, 0.62), fill_r=0.16, fill_z=-0.1,           # ровные корни под косой (сплошной вид сверху)
    anchor=(1.3, 0.55, 0.35),   # уход в берег: длина за краем, глубина, разлёт в стороны
    rail_x=1.0, rail_z=(0.48, 0.08), rail_r=0.075, rail_wave=1.6,       # перила: положение, высота ± волна, толщина
    loops=(1.2, 2.9, 4.6, 6.3, 8.0), loop_r=0.05,                      # петли «настил → перила»
    pillar_y=6.2, pillar_floor=-3.25, pillar_r=(0.2, 0.13),             # опора до дна оврага
    wall_y=(0.9, 2.2), wall_z=-1.8,                                     # пучок в дальнюю стену
    hang=((-0.4, 3.2, 0.9), (0.3, 3.9, 0.6), (-0.1, 4.8, 1.1), (0.5, 5.4, 0.7), (-0.5, 7.0, 0.8)),  # корешки снизу: x, y, длина
    step=0.4,                  # шаг сечений вдоль моста (бюджет треугольников)
    deco_n=24, leaf=0.2, seed=11,   # земляника: число кустиков на перилах, размер листа (с 15 м мелкое теряется)
    ink=0.05, ink_fine=0.015,
)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/root_bridge"
VERSION = "v2"


def smooth01(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def anchor_dip(y):
    """Насколько корень уходит вниз у берегов (за краями моста — в землю)."""
    Ln, (al, ad, _) = P['length'], P['anchor']
    return -ad * (smooth01(-y / al) + smooth01((y - Ln) / al))


def anchor_spread(y):
    Ln, (al, _, sp) = P['length'], P['anchor']
    return 1 + sp * (smooth01(-y / al) + smooth01((y - Ln) / al))


def build():
    rnd = E.rng(P['seed'])
    sc = L.work_scene("RootBridge")
    col = sc.collection
    mats, m_glow = E.materials("RB")
    Ln, hw = P['length'], P['half_w']
    al = P['anchor'][0]
    ys = [-al + i * P['step'] for i in range(int((Ln + 2 * al) / P['step']) + 1)]

    deck_paths, glow_bm = [], bmesh.new()
    # --- настил: плоская коса (корни перебегают с края на край, через-под) + ровные корни под ней ---
    bm = bmesh.new()
    n = P['braid_n']
    for k in range(n):
        ph = 2 * math.pi * k / n
        pts = []
        for y in ys:
            a = 2 * math.pi * y / P['braid_wave'] + ph
            x = hw * 0.78 * math.sin(a) * anchor_spread(y)
            r0 = P['braid_r'][k % 2]
            z = -r0 + 0.02 + P['braid_lift'] * math.cos(a) + anchor_dip(y)
            pts.append(Vector((x, y, z)))
        radii = E.root(bm, pts, P['braid_r'][k % 2] * 1.25, P['braid_r'][k % 2], seg=6, seed=k, tip_pow=1.0)
        deck_paths.append((pts, radii))
    for i, x0 in enumerate(P['fill']):
        pts = [Vector((x0 * anchor_spread(y) + 0.05 * math.sin(y * 1.7 + i), y, P['fill_z'] + anchor_dip(y) * 1.1)) for y in ys]
        E.root(bm, pts, P['fill_r'] * 1.2, P['fill_r'], seg=5, mi=1, seed=20 + i, tip_pow=1.0)
    # дальний берег: пучок в стену оврага (отсюда мост вырос)
    for i, x0 in enumerate((-0.45, 0.0, 0.42)):
        y0, y1 = P['wall_y']
        ctrl = [(x0, y1 + 0.3 * i, -0.15), (x0 * 1.2, (y0 + y1) / 2, -0.7), (x0 * 1.4 + 0.1, y0, P['wall_z'] - 0.3 * i)]
        E.root(bm, E.path(ctrl, 0.25), 0.16, 0.06, seg=6, mi=1, seed=40 + i)
    E.finish_bm(bm)
    deck = L.new_object(col, "Deck", bm, mats)

    # --- опора до дна: три свитых корня, внизу расходятся лапами ---
    bm = bmesh.new()
    py, fl = P['pillar_y'], P['pillar_floor']
    for k in range(3):
        ph = 2 * math.pi * k / 3
        pts = []
        steps = 16
        for i in range(steps + 1):
            t = i / steps
            z = -0.15 + (fl - 0.15) * t
            a = ph + t * 4.2
            rr = 0.16 + 0.55 * smooth01((t - 0.75) / 0.25)
            pts.append(Vector((math.cos(a) * rr, py + math.sin(a) * rr + 0.4 * t, z)))
        radii = E.root(bm, pts, P['pillar_r'][0], P['pillar_r'][1], seg=7, mi=0, seed=60 + k, fat_end=0.6)
        if k == 0:
            E.vein(glow_bm, pts, radii, side=Vector((0, -1, 0.3)), a=0.1, b=0.6, r=0.016)
    E.finish_bm(bm)
    pillar = L.new_object(col, "Pillar", bm, mats)

    # --- перила: по два свитых тонких корня с каждой стороны, концы уходят в берега ---
    bm = bmesh.new()
    rail_paths = []
    for side in (-1, 1):
        for j in range(2):
            pts = []
            for y in ys:
                end = smooth01(min(y + al, Ln + al - y) / (al + 0.8))      # к краям перила опускаются в землю
                a = 2 * math.pi * y / P['rail_wave'] + j * math.pi
                x = side * (P['rail_x'] * anchor_spread(y) + 0.04 * math.sin(a))
                z = (P['rail_z'][0] + P['rail_z'][1] * math.sin(y * 0.9 + side)) * end + 0.04 * math.cos(a) \
                    + anchor_dip(y) * (1 - end) - 0.1 * (1 - end)
                pts.append(Vector((x, y, z)))
            radii = E.root(bm, pts, P['rail_r'] * 1.4, P['rail_r'], seg=6, seed=80 + j + side, tip_pow=1.0)
            rail_paths.append((pts, radii, side))
    for side in (-1, 1):                           # петли: от края настила вверх, обвивают перила
        for y0 in P['loops']:
            y0 += rnd.uniform(-0.25, 0.25)
            x0 = side * hw * 0.85
            ctrl = [(x0, y0 - 0.25, -0.12), (side * (P['rail_x'] + 0.06), y0 - 0.05, 0.12),
                    (side * (P['rail_x'] - 0.05), y0 + 0.1, P['rail_z'][0] + 0.05),
                    (side * (P['rail_x'] + 0.07), y0 + 0.3, P['rail_z'][0] - 0.04)]
            E.root(bm, E.path(ctrl, 0.12), P['loop_r'] * 1.4, P['loop_r'] * 0.6, seg=5, seed=int(y0 * 10))
    E.finish_bm(bm)
    rails = L.new_object(col, "Rail", bm, mats)

    # --- корешки снизу (свисают с настила) ---
    bm = bmesh.new()
    for i, (x, y, l) in enumerate(P['hang']):
        ctrl = [(x, y, -0.2), (x + 0.1, y + 0.1, -0.2 - l * 0.5), (x + 0.05, y + 0.25, -0.2 - l)]
        E.root(bm, E.path(ctrl, 0.12), 0.05, 0.012, seg=5, mi=1, seed=100 + i)
    E.finish_bm(bm)
    L.new_object(col, "Hang", bm, mats)

    # --- прожилки: по верху косы и перил, отрезками ---
    for k, (pts, radii) in enumerate(deck_paths):
        for a, b in ((0.12, 0.3), (0.45, 0.6), (0.72, 0.86))[k % 2::2] if k < 4 else ():
            E.vein(glow_bm, pts, radii, a=a + 0.03 * k, b=b + 0.03 * k)
    for k, (pts, radii, side) in enumerate(rail_paths[::2]):
        E.vein(glow_bm, pts, radii, side=Vector((0, 0, 1)), a=0.25, b=0.45, r=0.01)
        E.vein(glow_bm, pts, radii, side=Vector((0, 0, 1)), a=0.6, b=0.72, r=0.01)
    E.finish_bm(glow_bm)
    glow = L.new_object(col, "GlowVeins", glow_bm, [m_glow])

    # --- земляника: на перилах и краях настила, не на тропе посередине ---
    bm = bmesh.new()
    spots = []
    for i in range(P['deco_n']):
        pts, radii, side = rail_paths[rnd.randrange(len(rail_paths))]
        j = rnd.randrange(int(len(pts) * 0.15), int(len(pts) * 0.85))
        p = pts[j] + Vector((side * rnd.uniform(-0.05, 0.1), 0, radii[j] * 0.8))
        spots.append((p, Vector((0, 0, 1))))
    for i in range(6):                              # пара кустиков у оснований перил на берегах
        y = rnd.choice((rnd.uniform(-0.6, 0.4), rnd.uniform(Ln - 0.4, Ln + 0.6)))
        spots.append((Vector((rnd.choice((-1, 1)) * rnd.uniform(0.85, 1.2), y, 0.02 + anchor_dip(y) * 0.2)), Vector((0, 0, 1))))
    E.deco(bm, rnd, spots, leaf=P['leaf'], flower_p=0.45, berry_p=0.55)
    E.finish_bm(bm)
    L.new_object(col, "Deco", bm, mats)
    for ob in (deck, pillar, rails):
        W.smooth(ob)
    return sc


L.render_views = E.render_light
sc = build()
W.report(sc)
A.preview_ao(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "RootBridge", P, ("Deck", "Pillar"), CONCEPT_DIR, target=(0.0, 4.5, -1.0), dist=14.0,
                  views=(-90, 35), height=0.45, version=VERSION, export=EXPORT,
                  meta={"collider": "none"}, res=(1400, 900), glow_prefixes=("GlowVeins",))
print("RESULT", result)
