"""Крышка люка в погреб (лаз в деревянном полу). Концепта нет — по описанию. В Unity — «CellarHatch».

Квадратная крышка из пяти досок (вдоль петель), снизу две поперечные планки (видны, когда люк открыт),
две железные петли-полосы на северном краю, железное кольцо-ручка лежит плашмя у южного края,
выцветший оберег — бирюзово-охристый круг-солнце — нарисован на досках (в текстуре, без своих тел).
Оси: верх крышки — z = 0, толщина вниз; линия петель вдоль X на y = +0.6 (север: Blender +Y = Unity +Z),
крышка от y = −0.6 до +0.6. Начало координат префаба — на линии петель (origin = (0, 0.6, 0)): Unity
поворачивает крышку вокруг него. Контур — только тонкий. Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import altar_parts as A  # noqa: E402
import furn_lib as L  # noqa: E402
import house_parts_small as H  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

importlib.reload(L)
importlib.reload(A)
importlib.reload(H)

P = dict(
    S=1.2, plank_t=0.06, planks=5, gap=0.007,       # сторона, толщина досок, число досок, щель
    batten=(0.10, 1.0, 0.042), batten_x=0.36,       # поперечины снизу: ширина, длина, толщина; положение по X
    hinge_x=0.36, strap=(0.068, 0.50, 0.008),       # петли: X, ширина, длина полосы, толщина
    knuckle_r=0.021, knuckle_len=0.13,
    ring_R=0.066, ring_r=0.011, ring_y=-0.43,       # кольцо-ручка: радиусы, где скоба
    sun_r=0.26, tex=1024, seed=9,
    open_deg=105,                                   # предпросмотр открытого люка (только рендер, не в игру)
    ink=0.05, ink_fine=0.012,
    version="v2",
)
WOODS = [(0.70, 0.45, 0.22), (0.64, 0.40, 0.20), (0.74, 0.49, 0.25), (0.67, 0.43, 0.21), (0.72, 0.46, 0.23)]
COL = dict(
    batten=(0.58, 0.36, 0.18), iron=(0.27, 0.25, 0.25), rivet=(0.20, 0.19, 0.19),
    teal=(0.36, 0.57, 0.54), ochre=(0.87, 0.63, 0.26), ink=(0.30, 0.19, 0.11), nail=(0.18, 0.16, 0.15),
)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/cellar_hatch"


def paint_image():
    """Роспись на всю крышку (холст = квадрат S×S, u — мировой y, v — мировой x): солнце-оберег в центре, шляпки гвоздей."""
    S_ = P['S']
    cv = H.Canvas(P['tex'], (0, 0, 0), alpha=0.0)

    def uv(x, y):
        return (y / S_ + 0.5, x / S_ + 0.5)

    def m(d):
        return d / S_
    c = uv(0, 0)
    R = P['sun_r']
    cv.ring(c, m(R), m(0.03), COL['teal'], alpha=0.85)
    cv.ring(c, m(R), m(0.006), COL['ink'], alpha=0.35)
    for k in range(12):                                      # лучи-треугольники внутри круга
        a = 2 * math.pi * k / 12
        b0 = (c[0] + math.cos(a - 0.17) * m(R * 0.48), c[1] + math.sin(a - 0.17) * m(R * 0.48))
        b1 = (c[0] + math.cos(a + 0.17) * m(R * 0.48), c[1] + math.sin(a + 0.17) * m(R * 0.48))
        tip = (c[0] + math.cos(a) * m(R * 0.86), c[1] + math.sin(a) * m(R * 0.86))
        cv.poly([b0, tip, b1], COL['ochre'] if k % 2 == 0 else COL['teal'], alpha=0.85)
    cv.disc(c, m(R * 0.42), COL['ochre'], alpha=0.88)
    cv.ring(c, m(R * 0.42), m(0.007), COL['ink'], alpha=0.4)
    cv.disc(c, m(R * 0.16), COL['teal'], alpha=0.85)
    for k in range(16):                                      # точки по кругу
        a = 2 * math.pi * (k + 0.5) / 16
        cv.disc((c[0] + math.cos(a) * m(R * 1.17), c[1] + math.sin(a) * m(R * 1.17)), m(0.013), COL['ochre'], alpha=0.8)
    cv.mottle(0.15, 12, seed=4)
    # шляпки гвоздей над поперечинами (по две на доску)
    pw = S_ / P['planks']
    for i in range(P['planks']):
        yc = -S_ / 2 + pw * (i + 0.5)
        for x in (-P['batten_x'], P['batten_x']):
            for dy in (-0.055, 0.055):
                cv.disc(uv(x, yc + dy), m(0.011), COL['nail'], alpha=0.85)
    return cv.image("CH_HatchPaint")


def flat_shape(bm, pts, z0, z1, mi=0):
    """Плоская выпуклая фигура в плане XY (накладка), толщина от z0 до z1."""
    lo = [bm.verts.new((x, y, z0)) for x, y in pts]
    hi = [bm.verts.new((x, y, z1)) for x, y in pts]
    faces = [bm.faces.new(hi), bm.faces.new(list(reversed(lo)))]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        faces.append(bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("CellarHatch")
    col = sc.collection
    S_, T = P['S'], P['plank_t']
    img = paint_image()
    m_batten = L.material("CH_Batten", COL['batten'], tex="T_wood_beam.jpg", tex_mix=0.6)
    m_iron = H.mottled_material("CH_Iron", COL['iron'], amp=0.12, scale=40, rough=0.6)
    m_rivet = L.material("CH_Rivet", COL['rivet'], rough=0.6)

    # --- доски вдоль X (параллельно петлям) ---
    n = P['planks']
    pw = S_ / n
    wood = []
    for i in range(n):
        yc = -S_ / 2 + pw * (i + 0.5)
        ox, oy = rnd.random(), rnd.random()
        # роспись на всю крышку: развёртка верха доски = (y_лок + ox, x_лок + oy) → прямоугольник холста в этих координатах
        rect = (-S_ / 2 - yc + ox, -S_ / 2 + oy, S_ / 2 - yc + ox, S_ / 2 + oy)
        mat = H.decal_material(f"CH_Plank{i}", WOODS[i % len(WOODS)], img, rect, tex="T_wood_beam.jpg", tex_mix=0.6)
        ph = rnd.uniform(0, 3)

        def warp(co, size, ph=ph):
            co.z -= 0.004 * (0.5 + 0.5 * math.sin(co.x * 4 + ph)) * (1 if co.z > 0 else 0.5)   # чуть просевшая доска
            return co
        w = pw - P['gap'] - (0.004 if i in (0, n - 1) else 0)
        ob = L.board(col, f"Plank_{i}", (S_ - rnd.uniform(0.0, 0.012), w, T), (rnd.uniform(-0.004, 0.004), yc, -T / 2), mat,
                     cuts=(5, 0, 0), warp=warp)
        L.box_uv(ob, grain=0, offset=(ox, oy))
        # роспись — только на верхней грани: бока и низ — то же дерево без картинки (иначе солнце видно снизу)
        ob.data.materials.append(L.material(f"CH_PlankRaw{i}", WOODS[i % len(WOODS)], tex="T_wood_beam.jpg", tex_mix=0.6))
        for poly in ob.data.polygons:
            if poly.normal.z < 0.5:
                poly.material_index = 1
        L.bevel(ob, 0.006, 1)
        wood.append(ob)

    # --- поперечины снизу ---
    bw, bl, bt = P['batten']
    for k, x in enumerate((-P['batten_x'], P['batten_x'])):
        ob = L.board(col, f"Batten_{k}", (bw, bl, bt), (x, -0.02, -T - bt / 2 + 0.002), m_batten)
        L.box_uv(ob, grain=1, offset=(rnd.random(), rnd.random()))
        L.bevel(ob, 0.008, 1)

    # --- петли: полоса с наконечником-стрелой, заклёпки, трубка-шарнир на линии петель ---
    bm = bmesh.new()
    sw, sl, st = P['strap']
    yh = S_ / 2
    kr = P['knuckle_r']
    for x in (-P['hinge_x'], P['hinge_x']):
        y_end = yh - sl
        pts = [(x - sw / 2, yh), (x - sw / 2, y_end + 0.07), (x - sw * 0.95, y_end + 0.035), (x, y_end - 0.03),
               (x + sw * 0.95, y_end + 0.035), (x + sw / 2, y_end + 0.07), (x + sw / 2, yh)]
        flat_shape(bm, pts, -0.001, st, 0)
        for yy in (yh - 0.07, yh - 0.22, yh - 0.36, y_end + 0.03):
            L.add_blob(bm, (0.022, 0.022, 0.012), (x, yy, st + 0.002), 1, subdiv=1)
        L.add_cyl(bm, kr, kr, P['knuckle_len'], (0, 0, 0), seg=10, mi=0, matrix=L.rot_matrix(ry=math.pi / 2, loc=(x, yh, 0.0)))
        for sx in (-1, 1):
            L.add_cyl(bm, 0.008, 0.008, 0.016, (0, 0, 0), seg=6, mi=1,
                      matrix=L.rot_matrix(ry=math.pi / 2, loc=(x + sx * (P['knuckle_len'] / 2 + 0.006), yh, 0.0)))
    # --- кольцо-ручка: скоба с накладкой, кольцо лежит плашмя ---
    ry_ = P['ring_y']
    flat_shape(bm, [(-0.035, ry_ - 0.028), (0.035, ry_ - 0.028), (0.035, ry_ + 0.028), (-0.035, ry_ + 0.028)], -0.001, 0.007, 0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            L.add_blob(bm, (0.012, 0.012, 0.008), (sx * 0.024, ry_ + sy * 0.017, 0.008), 1, subdiv=1)
    L.add_torus(bm, 0.017, 0.006, (0, 0, 0), seg=10, ring=5, mi=0, arc=math.pi,
                matrix=L.rot_matrix(rx=math.pi / 2, rz=math.pi / 2, loc=(0, ry_, 0.006)))   # скоба поперёк
    R, r = P['ring_R'], P['ring_r']
    L.add_torus(bm, R, r, (0, ry_ - R + 0.006, r + 0.002), seg=18, ring=6, mi=0)
    iron = L.new_object(col, "Iron", bm, [m_iron, m_rivet])
    for poly in iron.data.polygons:
        poly.use_smooth = False
    return sc


sc = build()
H.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
A.preview_ao(sc)
hinge = (0.0, P['S'] / 2, 0.0)
result = L.finish(sc, "CellarHatch", P, (), CONCEPT_DIR, target=(0, 0, 0), dist=2.4, views=(-35, 30), height=0.95,
                  version=P['version'], export=EXPORT, origin=hinge, meta={"collider": "box", "sockets": {}})
print("RESULT", result)
if not EXPORT:
    # предпросмотр: крышка открыта вокруг линии петель (проверка оси и поперечин) — в игру не идёт
    rot = Matrix.Translation(Vector(hinge)) @ Matrix.Rotation(math.radians(-P['open_deg']), 4, 'X') @ Matrix.Translation(-Vector(hinge))
    for ob in sc.collection.all_objects:
        if ob.type == 'MESH':
            ob.matrix_world = rot @ ob.matrix_world
    print("OPEN", L.render_views(sc, (0, 0.55, 0.5), 2.8, [-30], f"{CONCEPT_DIR}/blender_{P['version']}_open", res=(900, 1100), height=0.6))
