"""Кривой книжный шкаф (концепт: ArtSource/Generated/Props/furn_crooked_bookcase/concept.jpg).

Собирается из досок: пустые полки — настоящие, книги — отдельные тела. Все размеры — в P.
Результат: сцена «CrookedBookcase» в Blender + рендеры в папку концепта.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import furn_lib as L  # noqa: E402

importlib.reload(L)

P = dict(
    W=1.0, D=0.40, H=1.93,          # корпус: ширина, глубина, высота боковин (столешница сверху)
    side_t=0.085, side_flare=0.06,  # толщина боковины и её расширение книзу (наружу)
    top=(1.2, 0.5, 0.09),          # столешница
    apron_h=0.12, apron_arch=0.035,  # планка под столешницей и её дуга снизу
    shelf_tops=(0.12, 0.47, 0.82, 1.17, 1.52), shelf_t=0.045, shelf_tilt_deg=1.2,
    inner_top=1.81,                  # низ планки — потолок верхнего отсека
    back_planks=5, back_t=0.02,
    kick_h=0.07,                     # планка-цоколь под нижней полкой
    lean=0.022,                      # крен: сдвиг по X на метр высоты
    seed=7,
    lay_on_top=0.45,                 # шанс лежачей книги поверх ряда стоячих
    ink=0.05,                        # контур каркаса — как M_outline_ink_nature в игре (м)
    ink_fine=0.012,                  # контур содержимого (книги, свеча, растение) — M_outline_ink_fine
)
WOOD = (0.84, 0.53, 0.22)
WOOD_BACK = (0.55, 0.33, 0.17)
BOOKS = [(0.50, 0.30, 0.18), (0.38, 0.22, 0.14), (0.33, 0.50, 0.46), (0.55, 0.60, 0.38), (0.76, 0.56, 0.25),
         (0.60, 0.32, 0.20), (0.42, 0.48, 0.45), (0.52, 0.34, 0.20)]
PAPER = (0.88, 0.80, 0.62)
GOLD = (0.85, 0.66, 0.28)


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("CrookedBookcase")
    col = sc.collection
    m_wood = L.material("FB_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_back = L.material("FB_WoodBack", WOOD_BACK, tex="T_wall_planks.jpg")
    m_paper = L.material("FB_Paper", PAPER)
    m_gold = L.material("FB_Gold", GOLD, rough=0.5)
    m_books = [L.material(f"FB_Book{i}", c) for i, c in enumerate(BOOKS)]
    m_wax = L.material("FB_Wax", (0.95, 0.90, 0.78), rough=0.6)
    m_clay = L.material("FB_Clay", (0.66, 0.36, 0.24))
    m_soil = L.material("FB_Soil", (0.25, 0.17, 0.11))
    m_leaf = L.material("FB_Leaf", (0.42, 0.58, 0.26))
    m_wick = L.material("FB_Wick", (0.12, 0.10, 0.08))
    wood_objs = []

    W, D, H, T = P['W'], P['D'], P['H'], P['side_t']
    xi = W / 2 - T  # внутренняя грань боковины

    # --- Боковины: толще книзу, передняя кромка чуть волнистая ---
    for s in (-1, 1):
        def warp(co, size, s=s):
            t = (co.z + size[2] / 2) / size[2]          # 0 низ … 1 верх
            if co.x * s > 0:                            # наружная грань
                co.x += s * P['side_flare'] * (1 - t) ** 2
            if co.y < 0:
                co.y += 0.006 * math.sin(t * 9.0 + s)
            return co
        ob = L.board(col, f"Side_{'L' if s < 0 else 'R'}", (T, D, H), (s * (W / 2 - T / 2), 0, H / 2), m_wood,
                     cuts=(0, 0, 10), warp=warp)
        wood_objs.append(ob)

    # --- Столешница: нависает, слегка неровная ---
    tw, td, tt = P['top']

    def warp_top(co, size):
        co.z += 0.008 * math.sin(co.x * 7.0) * (1 if co.z > 0 else 0.4)
        if co.y < 0:
            co.y -= 0.01 * math.sin(co.x * 5.0 + 1.0)
        return co
    wood_objs.append(L.board(col, "Top", (tw, td, tt), (0, -0.02, H + tt / 2), m_wood, cuts=(8, 0, 0), warp=warp_top,
                             rot=(0, math.radians(0.8), 0)))

    # --- Планка под столешницей с дугой снизу ---
    ah = P['apron_h']

    def warp_apron(co, size):
        if co.z < 0:
            u = co.x / size[0] + 0.5
            co.z += P['apron_arch'] * math.sin(math.pi * u)
        return co
    wood_objs.append(L.board(col, "Apron", (2 * xi + 0.01, 0.03, ah), (0, -D / 2 + 0.02, H - ah / 2), m_wood,
                             cuts=(10, 0, 0), warp=warp_apron))

    # --- Цоколь ---
    kh = P['kick_h']

    def warp_kick(co, size):
        if co.z < 0:
            u = co.x / size[0] + 0.5
            co.z += 0.025 * math.sin(math.pi * u)
        return co
    wood_objs.append(L.board(col, "Kick", (2 * xi + 0.01, 0.03, kh), (0, -D / 2 + 0.03, P['shelf_tops'][0] - P['shelf_t'] - kh / 2 + 0.001),
                             m_wood, cuts=(8, 0, 0), warp=warp_kick))

    # --- Полки (чуть перекошены) ---
    st = P['shelf_t']
    for i, z in enumerate(P['shelf_tops']):
        tilt = math.radians(rnd.uniform(-1, 1) * P['shelf_tilt_deg'])
        wood_objs.append(L.board(col, f"Shelf_{i}", (2 * xi + 0.012, D - 0.04, st), (0, -0.005, z - st / 2), m_wood,
                                 rot=(0, tilt, 0)))

    # --- Задняя стенка из досок ---
    n = P['back_planks']
    pw = 2 * xi / n
    back = []
    for i in range(n):
        x = -xi + pw * (i + 0.5)
        ob = L.board(col, f"Back_{i}", (pw - 0.004, P['back_t'], P['inner_top'] + 0.02), (x, D / 2 - P['back_t'] / 2 - 0.005, (P['inner_top'] + 0.02) / 2 + 0.01),
                     m_back)
        back.append(ob)

    # --- Книги ---
    book_objs = []
    mats_book = [m_paper, m_gold] + m_books

    def book_parts(t, d, h, color_i, bands):
        """Книга корешком к −Y: блок страниц, две крышки, корешок, полоски тиснения."""
        ci = 2 + color_i
        parts = [((t - 0.008, d - 0.006, h - 0.012), (0, 0.004, 0), 0),
                 ((0.004, d, h), (-t / 2 + 0.002, 0, 0), ci),
                 ((0.004, d, h), (t / 2 - 0.002, 0, 0), ci),
                 ((t, 0.007, h), (0, -d / 2 + 0.0035, 0), ci)]
        if bands:
            for zz in (h * 0.30, -h * 0.30):
                parts.append(((t + 0.002, 0.009, 0.010), (0, -d / 2 + 0.003, zz), 1))
        return parts

    def add_book(bm, t, d, h, matrix):
        for size, c, mi in book_parts(t, d, h, rnd.randrange(len(BOOKS)), rnd.random() < 0.75):
            L.add_cube(bm, size, c, mi, matrix)

    def add_scroll(bm, length, r, matrix):
        rot = L.rot_matrix(ry=math.pi / 2)
        L.add_cyl(bm, r, r, length, (0, 0, 0), seg=10, mi=0, matrix=matrix @ rot)
        L.add_cyl(bm, r * 1.08, r * 1.08, 0.012, (0, 0, 0), seg=10, mi=1, matrix=matrix @ rot)  # лента

    def fill_shelf(bm, z0, clear):
        """Заполнение отсека слева направо: ряды стоячих книг, наклонные, стопки, свитки."""
        x = -xi + 0.012
        x_end = xi - 0.012
        prev_upright = False
        y_front = -D / 2 + 0.035
        run_x0, run_top = None, 0.0
        while x < x_end - 0.05:
            kind = rnd.choices(['run', 'lean', 'stack', 'scroll', 'gap'], [0.34, 0.2, 0.3, 0.12, 0.04])[0]
            if kind == 'lean' and not prev_upright:
                kind = 'run'
            if kind == 'run':
                for _ in range(rnd.randint(2, 4)):
                    t = rnd.uniform(0.042, 0.072)
                    if x + t > x_end:
                        break
                    h = clear * rnd.uniform(0.74, 0.93)
                    d = rnd.uniform(0.2, 0.26)
                    m = L.rot_matrix(ry=math.radians(rnd.uniform(-4, 4)), rz=math.radians(rnd.uniform(-6, 6)),
                                     loc=(x + t / 2, y_front + d / 2 + rnd.uniform(-0.015, 0.045), z0 + h / 2))
                    add_book(bm, t, d, h, m)
                    run_top = max(run_top, h) if run_x0 is not None else h
                    if run_x0 is None:
                        run_x0 = x
                    x += t + 0.003
                # иногда сверху ряда — лежачая книга поперёк (как в концепте)
                if run_x0 is not None and x - run_x0 > 0.14 and z0 + run_top + 0.05 < z0 + clear - 0.01 and rnd.random() < P['lay_on_top']:
                    w = min(x - run_x0 + 0.02, 0.26)
                    t = rnd.uniform(0.035, 0.05)
                    add_book(bm, t, rnd.uniform(0.16, 0.2), w, L.rot_matrix(ry=math.pi / 2, rz=math.radians(rnd.uniform(-8, 8)),
                             loc=((run_x0 + x) / 2, y_front + 0.11, z0 + run_top + t / 2 + 0.004)))
                run_x0 = None
                run_top = 0.0
                prev_upright = True
            elif kind == 'lean':
                t = rnd.uniform(0.045, 0.065)
                h = clear * rnd.uniform(0.7, 0.85)
                d = rnd.uniform(0.17, 0.22)
                a = math.radians(rnd.uniform(14, 26))
                wbb = h * math.sin(a) + t * math.cos(a)
                if x + wbb > x_end:
                    break
                # кренится влево и опирается на предыдущую книгу; нижний правый угол — на полке
                m = L.rot_matrix(ry=-a, loc=(x + wbb / 2, y_front + d / 2, z0 + (h * math.cos(a) + t * math.sin(a)) / 2))
                add_book(bm, t, d, h, m)
                x += wbb + 0.004
                prev_upright = False
            elif kind == 'stack':
                n = rnd.randint(2, 5)
                wmax = 0
                zz = z0
                for k in range(n):
                    w = rnd.uniform(0.2, 0.27)
                    t = rnd.uniform(0.038, 0.058)
                    d = rnd.uniform(0.13, 0.19)
                    if zz + t > z0 + clear - 0.03 or x + w > x_end:
                        break
                    # лежит на крышке: «высота» книги идёт по X, корешок смотрит вперёд
                    m = L.rot_matrix(ry=math.pi / 2, rz=math.radians(rnd.uniform(-7, 7)),
                                     loc=(x + 0.125, y_front + d / 2 + 0.01, zz + t / 2))
                    add_book(bm, t, d, w, m)
                    zz += t
                    wmax = max(wmax, w)
                if wmax == 0:
                    break
                x += 0.28
                prev_upright = False
            elif kind == 'scroll':
                ln = rnd.uniform(0.15, 0.2)
                r = rnd.uniform(0.02, 0.026)
                m = L.rot_matrix(rz=math.radians(rnd.uniform(20, 55)), loc=(x + 0.07, y_front + rnd.uniform(0.0, 0.05), z0 + r))
                add_scroll(bm, ln, r, m)
                x += 0.12
                prev_upright = False
            else:
                x += rnd.uniform(0.03, 0.07)
                prev_upright = False

    import bmesh
    tops = list(P['shelf_tops'])
    ceilings = tops[1:] + [P['inner_top']]
    for i, (z0, zc) in enumerate(zip(tops, ceilings)):
        clear = (zc - st) - z0 if i < len(tops) - 1 else zc - z0
        bm = bmesh.new()
        fill_shelf(bm, z0, clear)
        book_objs.append(L.new_object(col, f"Books_{i}", bm, mats_book))

    # --- Наверху: книги, свеча, свиток, горшок с лианой ---
    zt = H + tt
    bm = bmesh.new()
    for k, (w, t) in enumerate([(0.24, 0.045), (0.21, 0.04)]):
        add_book(bm, t, 0.17, w, L.rot_matrix(ry=math.pi / 2, rz=math.radians(4 - k * 9), loc=(-0.34, -0.06, zt + 0.045 * k + t / 2)))
    a = math.radians(32)
    add_book(bm, 0.045, 0.18, 0.26, L.rot_matrix(ry=-a, rz=math.radians(-25), loc=(-0.05, -0.02, zt + 0.26 * math.cos(a) / 2 + 0.01)))
    add_scroll(bm, 0.2, 0.025, L.rot_matrix(rz=math.radians(-20), loc=(0.14, -0.08, zt + 0.025)))
    book_objs.append(L.new_object(col, "Books_Top", bm, mats_book))

    bm = bmesh.new()  # свеча: тело, наплывы, фитиль
    cx, cy = -0.2, -0.13
    L.add_cyl(bm, 0.055, 0.05, 0.2, (cx, cy, zt + 0.1), seg=14, mi=0)
    for k in range(8):
        ang = rnd.uniform(0, 2 * math.pi)
        L.add_blob(bm, (0.032, 0.032, rnd.uniform(0.06, 0.13)), (cx + math.cos(ang) * 0.05, cy + math.sin(ang) * 0.05, zt + rnd.uniform(0.07, 0.16)), 0)
    L.add_blob(bm, (0.17, 0.14, 0.025), (cx + 0.01, cy - 0.01, zt + 0.006), 0)  # лужица воска
    L.add_cyl(bm, 0.005, 0.004, 0.035, (cx, cy, zt + 0.215), seg=6, mi=1)
    book_objs.append(L.new_object(col, "Candle", bm, [m_wax, m_wick]))

    bm = bmesh.new()  # горшок
    px, py = 0.38, -0.05
    L.add_cyl(bm, 0.07, 0.095, 0.14, (px, py, zt + 0.07), seg=16, mi=0)
    L.add_cyl(bm, 0.105, 0.105, 0.03, (px, py, zt + 0.14), seg=16, mi=0)
    L.add_cyl(bm, 0.09, 0.09, 0.01, (px, py, zt + 0.15), seg=16, mi=1)
    # листья: пучок вверх и лиана, свисающая через правый край
    for k in range(11):
        ang = k / 11 * 2 * math.pi + rnd.uniform(-0.3, 0.3)
        rr = rnd.uniform(0.03, 0.08)
        hz = zt + 0.17 + rnd.uniform(0.02, 0.09)
        m = L.rot_matrix(ry=rnd.uniform(0.15, 0.45), rz=ang)   # лист лежит, смотрит наружу, кончик опущен
        L.add_blob(bm, (0.12, 0.07, 0.012), (px + math.cos(ang) * (rr + 0.05), py + math.sin(ang) * (rr + 0.05), hz), 2, m)
        L.add_cyl(bm, 0.003, 0.003, hz - zt - 0.15, (px + math.cos(ang) * rr * 0.4, py + math.sin(ang) * rr * 0.4, (hz + zt + 0.15) / 2), seg=4, mi=2)
    vx, vy = px + 0.08, py - 0.08        # лиана: через передний правый угол столешницы и вниз
    for k in range(18):
        u = k / 17
        x = vx + 0.07 * min(u * 4, 1) + 0.03 * math.sin(u * 6)
        y = vy - 0.13 * min(u * 4, 1) - 0.02 * math.sin(u * 7)
        z = zt + 0.12 - 0.9 * max(u - 0.15, 0) - 0.08 * min(u * 4, 1)
        m = L.rot_matrix(rx=rnd.uniform(-0.5, 0.5), ry=rnd.uniform(-0.6, 0.6), rz=rnd.uniform(0, 6.28))
        L.add_blob(bm, (0.075, 0.04, 0.009), (x, y, z), 2, m)
        L.add_cyl(bm, 0.003, 0.003, 0.05, (x - 0.005, y, z + 0.02), seg=4, mi=2)
    book_objs.append(L.new_object(col, "Plant", bm, [m_clay, m_soil, m_leaf]))

    # --- Стопка книг на полу справа ---
    bm = bmesh.new()
    zz = 0.0
    for k in range(6):
        t = rnd.uniform(0.045, 0.06)
        w = rnd.uniform(0.22, 0.28)
        d = rnd.uniform(0.15, 0.19)
        add_book(bm, t, d, w, L.rot_matrix(ry=math.pi / 2, rz=math.radians(90 + rnd.uniform(-10, 10)),
                                           loc=(W / 2 + 0.16, -0.06, zz + t / 2)))
        zz += t
    book_objs.append(L.new_object(col, "Books_Floor", bm, mats_book))

    # --- Развёртка, фаски, крен ---
    for ob in wood_objs:
        L.box_uv(ob, grain=2 if ob.name.startswith("Side") else 0, offset=(rnd.random(), rnd.random()))
        L.bevel(ob, 0.008, 2)
    for ob in back:
        L.box_uv(ob, grain=2, offset=(rnd.random(), rnd.random()))
        L.bevel(ob, 0.003, 1)
    case = wood_objs + back + book_objs[:len(tops)]
    L.shear_all(case, P['lean'])
    # верхние предметы сдвигаем вместе со столешницей
    for ob in book_objs[len(tops):-1]:
        ob.location.x += P['lean'] * (H + tt)
    return sc


sc = build()
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
# Толстый контур — только внешний силуэт; полки и планки внутри — тонкий (их оболочка торчала бы поверх боковин)
FRAME = ("Side", "Top", "Back")
frame = [o for o in objs if o.name.startswith(FRAME)]
fine = [o for o in objs if o not in frame]
L.ink_preview(frame, P['ink'])
L.ink_preview(fine, P['ink_fine'])
OUT = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/furn_crooked_bookcase/blender_v8"
paths = L.render_views(sc, target=(0.05, 0, 1.05), dist=3.7, views=[-28, 28], out_prefix=OUT, res=(900, 1100), height=0.3)
result = {"objects": len(objs), "renders": paths}
if globals().get("EXPORT"):
    # в игру: одна сетка + одна текстура (цвет × мягкие тени) → GeneratedProps3D соберёт префаб, WorldInk3D — контур
    # каркас и содержимое — отдельные сетки (в Unity — разная толщина контура), текстура общая
    result["export"] = L.bake_to_atlas(objs, "CrookedBookcase", "C:/Unity_Projects/StealthCastle/Assets/Art/Generated/Furniture/CrookedBookcase",
                                       parts={"Frame": frame, "Contents": fine})
