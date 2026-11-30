"""Кит дома (стены, перекрытия, крыша, проёмы) — фоновый Blender.

    blender -b --factory-startup --python Tools/Blender/build_house_kit.py -- <папка_вывода>

Метрики — HomeManor3D / LEVEL_DESIGN_RULES: модуль 2 м, этаж 3,6 (стена 3,2 + перекрытие 0,4), наружная стена 0,4,
внутренняя 0,25, дверной проём 2 м (Д22), окно 1,2 × 1,4 с центром на 1,6 м.
Развёртка — «1 UV = 1 м» проекцией по нормали грани: материал с повтором 2 м (тайлинг 0,5) совпадает на стыках модулей.
Слоты материалов по смыслу (Ext — снаружи, Int — внутри, Trim — торцы и рамы, …): Unity (HouseKit3D) раздаёт по ним
материалы M_*. Ось: длина стены — X, толщина — Y (−Y — наружу/«лицо»), высота — Z; опора — низ, середина.
Выход: HouseKit.fbx (все модули), HouseKit.json (слоты каждого модуля по порядку), снимок check_kit.png.
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

OUT = sys.argv[sys.argv.index("--") + 1]
os.makedirs(OUT, exist_ok=True)

M = 2.0            # модуль
WALL_H = 3.2
EXT_T, INT_T, STONE_T = 0.4, 0.25, 0.5
FLOOR_T = 0.4
DOOR_W, DOOR_H = 2.0, 2.5
WIN_W, WIN_H, WIN_C = 1.2, 1.4, 1.6
FRAME_W, FRAME_D = 0.1, 0.05
BEVEL = 0.012

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
slot_mats = {}


def mat(name):
    if name not in slot_mats:
        slot_mats[name] = bpy.data.materials.new(name)
    return slot_mats[name]


def box(size, center, name="b"):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0] + center[0], v.co.y * size[1] + center[1], v.co.z * size[2] + center[2]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def cut(ob, size, center):
    c = box(size, center, "cut")
    mod = ob.modifiers.new("cut", "BOOLEAN")
    mod.operation, mod.object, mod.solver = "DIFFERENCE", c, "EXACT"
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier="cut")
    bpy.data.objects.remove(c)


def tag(ob, rule):
    """Метка частей для слотов: rule(normal) → имя слота; хранится в атрибуте грани через материалы"""
    ob["rule"] = rule
    return ob


def finish(name, parts, rules):
    """parts — объекты; rules[i] — функция normal → слот. Скос рёбер, слоты, развёртка в метрах, слияние"""
    for ob, rule in zip(parts, rules):
        bpy.context.view_layer.objects.active = ob
        if BEVEL > 0:
            mod = ob.modifiers.new("bev", "BEVEL")
            mod.width, mod.segments, mod.limit_method = BEVEL, 1, "ANGLE"
            bpy.ops.object.modifier_apply(modifier="bev")
        me = ob.data
        me.materials.clear()  # булева разность оставляет пустые слоты резака
        names = []
        for p in me.polygons:
            slot = rule(p.normal)
            if slot not in names:
                names.append(slot)
        for s in names:
            me.materials.append(mat(s))
        for p in me.polygons:
            p.material_index = names.index(rule(p.normal))
    bpy.ops.object.select_all(action="DESELECT")
    for ob in parts:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    uv_meters(ob)
    for p in ob.data.polygons:
        p.use_smooth = False
    ob.location.x = 0
    return ob


def uv_meters(ob):
    """Развёртка «1 UV = 1 м»: проекция по главной оси нормали грани"""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    uv = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            if ax == 2:      # верх/низ: (x, y)
                l[uv].uv = (co.x * (1 if n.z > 0 else -1), co.y)
            elif ax == 1:    # лицо/изнанка: (x, z)
                l[uv].uv = (co.x * (-1 if n.y > 0 else 1), co.z)
            else:            # торцы: (y, z)
                l[uv].uv = (co.y * (1 if n.x > 0 else -1), co.z)
    bm.to_mesh(ob.data)
    bm.free()


def split(ob, z):
    """Цоколь и верх (HouseFloors3D опускает стены своего этажа до цоколя — прячет Visual_Upper): копии, разрезанные
    плоскостью z, срез закрыт крышкой слота Trim (сверху видно не пустоту, а торец)"""
    out = {}
    trim = [i for i, m in enumerate(ob.data.materials) if m.name == "Trim"]
    for part, keep_upper in (("Base", False), ("Upper", True)):
        c = ob.copy(); c.data = ob.data.copy(); c.name = c.data.name = f"{ob.name}__{part}"
        bpy.context.scene.collection.objects.link(c)
        bm = bmesh.new(); bm.from_mesh(c.data)
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_inner=keep_upper, clear_outer=not keep_upper)
        cut_edges = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        if cut_edges:
            filled = bmesh.ops.holes_fill(bm, edges=cut_edges, sides=0)
            for f in filled["faces"]:
                if trim:
                    f.material_index = trim[0]
        bm.normal_update()
        bm.to_mesh(c.data); bm.free()
        uv_meters(c)
        out[part] = c
    return out


def by_normal(front, back, other):
    """Стена: −Y — лицо (front), +Y — изнанка (back), остальное — other"""
    def rule(n):
        if abs(n.y) >= max(abs(n.x), abs(n.z)):
            return front if n.y < 0 else back
        return other
    return rule


def top_rule(top, other):
    return lambda n: top if n.z > 0.7 else other


def const(s):
    return lambda n: s


modules = {}


def wall(name, t, front, back, opening=None):
    w = box((M, t, WALL_H), (0, 0, WALL_H / 2), name)
    if opening:
        ow, oh, oz = opening
        cut(w, (ow, t + 0.2, oh), (0, 0, oz))
    return w


def window_frame(t, glass=True):
    parts, rules = [], []
    for side in (-1, 1):                      # рама с обеих сторон
        y = side * (t / 2 + FRAME_D / 2 - 0.01)
        zc = WIN_C
        for (sx, sz, cx, cz) in ((WIN_W + 2 * FRAME_W, FRAME_W, 0, zc + WIN_H / 2 + FRAME_W / 2),
                                 (WIN_W + 2 * FRAME_W, FRAME_W, 0, zc - WIN_H / 2 - FRAME_W / 2),
                                 (FRAME_W, WIN_H, -WIN_W / 2 - FRAME_W / 2, zc),
                                 (FRAME_W, WIN_H, WIN_W / 2 + FRAME_W / 2, zc)):
            parts.append(box((sx, FRAME_D, sz), (cx, y, cz))); rules.append(const("Trim"))
    # Переплёт и подоконник снаружи
    parts.append(box((0.06, 0.06, WIN_H), (0, 0, WIN_C))); rules.append(const("Trim"))
    parts.append(box((WIN_W, 0.06, 0.06), (0, 0, WIN_C + 0.15))); rules.append(const("Trim"))
    parts.append(box((WIN_W + 0.3, 0.18, 0.07), (0, -t / 2 - 0.06, WIN_C - WIN_H / 2 - 0.035))); rules.append(const("Trim"))
    if glass:
        parts.append(box((WIN_W, 0.02, WIN_H), (0, 0, WIN_C))); rules.append(const("Glass"))
    return parts, rules


def build_all():
    # 1. Наружная стена: снаружи обшивка, внутри побелка
    w = wall("Wall_Ext_2m", EXT_T, "Ext", "Int")
    modules["Wall_Ext_2m"] = finish("Wall_Ext_2m", [w], [by_normal("Ext", "Int", "Trim")])
    # 2. Наружная с окном
    w = wall("Wall_Ext_Window_2m", EXT_T, "Ext", "Int", (WIN_W, WIN_H, WIN_C))
    fp, fr = window_frame(EXT_T)
    modules["Wall_Ext_Window_2m"] = finish("Wall_Ext_Window_2m", [w] + fp, [by_normal("Ext", "Int", "Trim")] + fr)
    # 3. Наружная с дверным проёмом (2 м — весь модуль; над проёмом — перемычка-балка)
    w = wall("Wall_Ext_Door_2m", EXT_T, "Ext", "Int", (DOOR_W + 0.01, DOOR_H * 2, 0))
    lint = box((M, EXT_T + 0.06, 0.22), (0, 0, DOOR_H + 0.11))
    modules["Wall_Ext_Door_2m"] = finish("Wall_Ext_Door_2m", [w, lint], [by_normal("Ext", "Int", "Trim"), const("Trim")])
    # 4–5. Внутренние
    w = wall("Wall_Int_2m", INT_T, "Int", "Int")
    modules["Wall_Int_2m"] = finish("Wall_Int_2m", [w], [by_normal("Int", "Int2", "Trim")])
    w = wall("Wall_Int_Door_2m", INT_T, "Int", "Int", (DOOR_W + 0.01, DOOR_H * 2, 0))
    lint = box((M, INT_T + 0.06, 0.22), (0, 0, DOOR_H + 0.11))
    modules["Wall_Int_Door_2m"] = finish("Wall_Int_Door_2m", [w, lint], [by_normal("Int", "Int2", "Trim"), const("Trim")])
    # 6. Каменная (погреб, цоколь, печь)
    w = wall("Wall_Stone_2m", STONE_T, "Stone", "Stone")
    modules["Wall_Stone_2m"] = finish("Wall_Stone_2m", [w], [const("Stone")])
    # 7. Каменный цоколь — накладка снаружи на низ наружной стены первого этажа
    p = box((M, 0.14, 0.7), (0, -EXT_T / 2 - 0.07, 0.35))
    cap = box((M, 0.2, 0.06), (0, -EXT_T / 2 - 0.08, 0.73))
    modules["Plinth_2m"] = finish("Plinth_2m", [p, cap], [const("Stone"), const("Trim")])
    # 8. Угловой столб, балка
    modules["Corner_Post"] = finish("Corner_Post", [box((EXT_T + 0.06, EXT_T + 0.06, WALL_H), (0, 0, WALL_H / 2))], [const("Trim")])
    modules["Beam_2m"] = finish("Beam_2m", [box((M, 0.25, 0.25), (0, 0, -0.125))], [const("Trim")])
    # 9–10. Перекрытия 2 × 2: верх — пол, торцы — балка; опора — верх пола на 0
    modules["Floor_Planks_2x2"] = finish("Floor_Planks_2x2", [box((M, M, FLOOR_T), (0, 0, -FLOOR_T / 2))], [top_rule("Floor", "Trim")])
    modules["Floor_Stone_2x2"] = finish("Floor_Stone_2x2", [box((M, M, FLOOR_T), (0, 0, -FLOOR_T / 2))], [top_rule("Flag", "Stone")])
    # 11–12. Крыша: панель 2 × 2 (кладётся под углом), конёк
    modules["Roof_Panel_2x2"] = finish("Roof_Panel_2x2", [box((M, M, 0.2), (0, 0, -0.1))], [top_rule("Roof", "Trim")])
    rid = box((M, 0.32, 0.32), (0, 0, 0))
    rid.rotation_euler = (math.radians(45), 0, 0)
    bpy.context.view_layer.objects.active = rid
    bpy.ops.object.select_all(action="DESELECT"); rid.select_set(True)
    bpy.ops.object.transform_apply(rotation=True)
    modules["Roof_Ridge_2m"] = finish("Roof_Ridge_2m", [rid], [const("Trim")])
    # 13. Ставни приоткрыты: на петлях у рамы, под углом SHUTTER_OPEN к стене — не шире модуля (соседние окна не налезают)
    parts, rules = [], []
    SHUTTER_OPEN = 115.0
    sw = WIN_W / 2
    for s_ in (-1, 1):
        hinge = Vector((s_ * (WIN_W / 2 + FRAME_W + 0.15), -EXT_T / 2 - 0.08, 0))  # за боковой доской наличника
        pieces = [box((sw, 0.05, WIN_H), (s_ * sw / 2, 0, WIN_C))]
        for dz in (-0.45, 0.45):
            pieces.append(box((sw - 0.06, 0.04, 0.1), (s_ * sw / 2, -0.045, WIN_C + dz)))
        for k, pc in enumerate(pieces):
            pc.rotation_euler = (0, 0, math.radians(-s_ * (180 - SHUTTER_OPEN)))
            pc.location = hinge
            bpy.context.view_layer.objects.active = pc
            bpy.ops.object.select_all(action="DESELECT"); pc.select_set(True)
            bpy.ops.object.transform_apply(location=True, rotation=True)
            parts.append(pc); rules.append(by_normal("Planks", "Planks", "Trim") if k == 0 else const("Trim"))
    modules["Shutters_Open"] = finish("Shutters_Open", parts, rules)
    # 14. Окно заколочено: доски крест-накрест и поперёк (снаружи)
    parts, rules = [], []
    for dz in (-0.4, 0.4):
        parts.append(box((WIN_W + 0.35, 0.05, 0.18), (0, -EXT_T / 2 - 0.09, WIN_C + dz))); rules.append(by_normal("Planks", "Planks", "Trim"))
    for a in (-1, 1):
        b = box((math.hypot(WIN_W, WIN_H) + 0.1, 0.05, 0.18), (0, 0, 0))
        b.rotation_euler = (0, math.atan2(WIN_H, WIN_W) * a, 0)
        b.location = (0, -EXT_T / 2 - 0.14, WIN_C)
        bpy.context.view_layer.objects.active = b
        bpy.ops.object.select_all(action="DESELECT"); b.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True)
        parts.append(b); rules.append(by_normal("Planks", "Planks", "Trim"))
    modules["Window_Boarded"] = finish("Window_Boarded", parts, rules)
    # 15. Дверное полотно (закрытая дверь, в проём 2 м — две створки одной сеткой)
    parts, rules = [], []
    for s in (-1, 1):
        parts.append(box((DOOR_W / 2 - 0.03, 0.08, DOOR_H - 0.03), (s * DOOR_W / 4, 0, DOOR_H / 2))); rules.append(by_normal("Planks", "Planks", "Trim"))
        for dz in (0.5, DOOR_H - 0.5):
            parts.append(box((DOOR_W / 2 - 0.15, 0.04, 0.14), (s * DOOR_W / 4, -0.06, dz))); rules.append(const("Trim"))
    modules["Door_Leaves_2m"] = finish("Door_Leaves_2m", parts, rules)


# --- Украшения: наличник, крыльцо, труба -------------------------------------------------------------

def plate(points_xz, y_face, thick, name="plate"):
    """Плоская резная доска: контур (x, z) на плоскости y = y_face, толщина thick наружу (−Y)"""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y_face, z)) for x, z in points_xz]
    f = bm.faces.new(vs)
    bmesh.ops.reverse_faces(bm, faces=[f]) if f.normal.y < 0 else None
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    moved = [v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=moved, vec=(0, -thick, 0))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def disc(r, y_face, thick, center_xz, seg=16):
    pts = [(center_xz[0] + r * math.cos(2 * math.pi * i / seg), center_xz[1] + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    return plate(pts, y_face, thick, "disc")


def build_decor():
    face = -EXT_T / 2 - 0.005           # лицо стены (наружу −Y)
    fx = WIN_W / 2 + FRAME_W            # край рамы по X
    top = WIN_C + WIN_H / 2 + FRAME_W   # верх рамы
    bot = WIN_C - WIN_H / 2 - FRAME_W   # низ рамы
    T = 0.05

    # Наличник: боковые доски с «ушками», кокошник с зубчиками и розеткой, фартук с фестонами
    parts, rules = [], []
    for s_ in (-1, 1):
        x0, x1 = s_ * fx, s_ * (fx + 0.15)
        lo, hi = bot - 0.14, top + 0.06
        pts = [(x0, lo), (x1, lo), (x1, hi), (x0, hi)]
        parts.append(plate(pts if s_ < 0 else pts[::-1], face, T)); rules.append(const("Carved"))
    # Кокошник: дуга с плечиками, низ — зубчики
    w2 = fx + 0.2
    pts = []
    n_teeth = 16
    for i in range(n_teeth + 1):                       # низ: слева направо, зубчики вниз
        x = -w2 + 2 * w2 * i / n_teeth
        pts.append((x, top + (0.0 if i % 2 == 0 else -0.05)))
    for i in range(1, 24):                             # верх: дуга справа налево
        a = math.pi * i / 24
        pts.append((w2 * math.cos(a), top + 0.08 + 0.42 * math.sin(a) ** 0.8))
    parts.append(plate(pts, face, T)); rules.append(const("Carved"))
    parts.append(box((2 * w2 + 0.1, 0.09, 0.06), (0, face - 0.045, top + 0.02))); rules.append(const("Carved"))  # полочка-карниз
    parts.append(disc(0.11, face - T, 0.03, (0, top + 0.25))); rules.append(const("Accent"))
    for s_ in (-1, 1):
        parts.append(disc(0.05, face - T, 0.025, (s_ * w2 * 0.55, top + 0.18))); rules.append(const("Accent"))
    # Фартук: верх прямой под подоконником, низ — фестоны
    a0 = bot - 0.1
    pts = [(-fx - 0.12, a0), (fx + 0.12, a0)]
    n = 7
    for i in range(n * 6, -1, -1):                     # справа налево, полукруги вниз
        x = -fx - 0.12 + 2 * (fx + 0.12) * i / (n * 6)
        ph = (i % 6) / 6
        pts.append((x, a0 - 0.12 - 0.06 * math.sin(math.pi * ph)))
    parts.append(plate(pts[:2] + pts[2:], face, T)); rules.append(const("Carved"))
    modules["Window_Nalichnik"] = finish("Window_Nalichnik", parts, rules)

    # Крыльцо: два столба, балка, двускатный козырёк (конёк поперёк стены), резной фронтон
    D, Wp, Hp = 1.7, 2.9, 2.75                          # вынос, ширина, низ ската
    yf = -EXT_T / 2 - D                                 # передний край
    parts, rules = [], []
    for s_ in (-1, 1):
        parts.append(box((0.18, 0.18, Hp), (s_ * (Wp / 2 - 0.15), yf + 0.15, Hp / 2))); rules.append(const("Trim"))
    parts.append(box((Wp, 0.18, 0.2), (0, yf + 0.15, Hp + 0.1))); rules.append(const("Trim"))
    for s_ in (-1, 1):
        parts.append(box((0.14, D, 0.16), (s_ * (Wp / 2 - 0.15), -EXT_T / 2 - D / 2, Hp + 0.08))); rules.append(const("Trim"))
    ang = math.radians(32)
    half = Wp / 2 + 0.15
    slope = half / math.cos(ang)
    rise = half * math.tan(ang)
    for s_ in (-1, 1):
        r = box((slope, D + 0.35, 0.12), (0, 0, 0))
        r.rotation_euler = (0, s_ * ang, 0)
        r.location = (s_ * half / 2, -EXT_T / 2 - (D + 0.35) / 2 + 0.05, Hp + 0.2 + rise / 2)
        bpy.context.view_layer.objects.active = r
        bpy.ops.object.select_all(action="DESELECT"); r.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True)
        parts.append(r); rules.append(top_rule("Roof", "Trim"))
    tri = [(-half + 0.1, Hp + 0.2), (half - 0.1, Hp + 0.2), (0, Hp + 0.2 + rise - 0.08)]
    parts.append(plate(tri, yf - 0.02, 0.05)); rules.append(const("Carved"))
    parts.append(disc(0.16, yf - 0.07, 0.03, (0, Hp + 0.2 + rise * 0.42))); rules.append(const("Accent"))
    # Ступень из плит
    parts.append(box((Wp - 0.2, D - 0.2, 0.12), (0, -EXT_T / 2 - D / 2 + 0.05, 0.06))); rules.append(top_rule("Flag", "Stone"))
    modules["Porch_Canopy"] = finish("Porch_Canopy", parts, rules)

    # Печная труба: камень 1 × 1 м, высота 3,6 м над скатом (масштабом не тянется — развёртка в метрах), шапка
    parts = [box((1.0, 1.0, 3.6), (0, 0, 1.8)), box((1.25, 1.25, 0.18), (0, 0, 3.69)), box((0.5, 0.5, 0.3), (0, 0, 3.93))]
    modules["Chimney"] = finish("Chimney", parts, [const("Stone"), const("Trim"), const("Stone")])


# --- Фронтон чердака: цельный пятиугольник точно под скат крыши (вместо ступенек) ----------------------
# Метрики крыши — HomeManor3D.BuildRoof: скат 35°, свес 0,6 м, карниз на 1 м выше пола чердака, панель 0,2 (центр в 0,15
# под верхом). Высота стены у края = низ ската над линией стены; вершина — низ ската у конька.
HOUSE_D, ROOF_DEG, OVERHANG, EAVE_UP, ROOF_T = 16.0, 35.0, 0.6, 1.0, 0.2
TAN = math.tan(math.radians(ROOF_DEG))
UNDER = (ROOF_T / 2 + 0.05) / math.cos(math.radians(ROOF_DEG))   # от средней линии ската до низа (с зазором)
KNEE_H = EAVE_UP + OVERHANG * TAN - UNDER                      # высота стены под скатом у края (и коленных стен)
APEX_H = EAVE_UP + (HOUSE_D / 2 + OVERHANG) * TAN - UNDER
GABLE_WIN_C = 2.6                                               # центр окна чердака над полом


def build_gable():
    hw = HOUSE_D / 2
    gw = hw + EXT_T / 2                                    # закрывает и углы коленных стен
    side_h = EAVE_UP + (hw + OVERHANG - gw) * TAN - UNDER
    pts = [(-gw, 0), (gw, 0), (gw, side_h), (0, APEX_H), (-gw, side_h)]
    g = plate(pts, EXT_T / 2, EXT_T, "gable")              # от +0,2 к −0,2 (−Y — наружу)
    cut(g, (WIN_W, EXT_T + 0.2, WIN_H), (0, 0, GABLE_WIN_C))
    parts, rules = [g], [by_normal("Ext", "Int", "Trim")]
    # Рама окна (как у модуля окна, но выше)
    fp, fr = window_frame(EXT_T)
    for o in fp:
        o.location.z += GABLE_WIN_C - WIN_C
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
        bpy.ops.object.transform_apply(location=True)
    parts += fp; rules += fr
    # Причелины: резные доски по краю ската (на свесе крыши, перед фронтоном), низ — фестоны
    yb = -EXT_T / 2 - OVERHANG + 0.04
    top_edge = lambda x: EAVE_UP + (hw + OVERHANG - abs(x)) * TAN - UNDER + 0.02
    for s_ in (-1, 1):
        xs = [s_ * (hw + OVERHANG) * (1 - i / 40) for i in range(41)]
        upper = [(x, top_edge(x)) for x in xs]
        lower = []
        for i, x in enumerate(xs[::-1]):
            ph = (i % 4) / 4
            lower.append((x, top_edge(x) - 0.26 - 0.07 * math.sin(math.pi * ph)))
        poly = upper + lower
        if s_ > 0:
            poly = poly[::-1]
        parts.append(plate(poly, yb, 0.05)); rules.append(const("Carved"))
    # Полотенце под коньком: вертикальная доска с острым низом
    tw, tl = 0.34, 1.1
    ay = top_edge(0) - 0.1
    towel = [(-tw / 2, ay), (-tw / 2, ay - tl), (0, ay - tl - 0.22), (tw / 2, ay - tl), (tw / 2, ay)]
    parts.append(plate(towel[::-1], yb - 0.01, 0.05)); rules.append(const("Carved"))
    parts.append(disc(0.09, yb - 0.06, 0.03, (0, ay - 0.45))); rules.append(const("Accent"))
    # Солнце-розетка на фронтоне над окном
    parts.append(disc(0.32, -EXT_T / 2 - 0.005, 0.04, (0, GABLE_WIN_C + WIN_H / 2 + 0.95))); rules.append(const("Carved"))
    parts.append(disc(0.18, -EXT_T / 2 - 0.045, 0.03, (0, GABLE_WIN_C + WIN_H / 2 + 0.95))); rules.append(const("Accent"))
    modules["Gable_Attic"] = finish("Gable_Attic", parts, rules)
    print("GABLE", round(KNEE_H, 3), round(APEX_H, 3))


build_all()
build_decor()
build_gable()

# Стены делятся на цоколь и верх (высота цоколя — как у WallBlock3D: 2 ряда кладки по 0,32 = 0,64 м)
SPLIT_Z = 0.64
for nm in ("Wall_Ext_2m", "Wall_Ext_Window_2m", "Wall_Int_2m", "Wall_Stone_2m", "Corner_Post", "Gable_Attic"):
    for part, ob in split(modules[nm], SPLIT_Z).items():
        modules[ob.name] = ob

# Выкладка в ряд для снимка (в FBX — каждый в своём начале координат)
objs = list(modules.values())
layout = {}
for i, ob in enumerate(objs):
    layout[ob.name] = Vector(((i % 5) * 3.2, (i // 5) * 4.5, 0))

info = {ob.name: [m.name for m in ob.data.materials] for ob in objs}
json.dump(info, open(os.path.join(OUT, "HouseKit.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

bpy.ops.object.select_all(action="DESELECT")
for ob in objs:
    ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "HouseKit.fbx"), use_selection=True, object_types={"MESH"},
                         mesh_smooth_type="FACE", apply_scale_options="FBX_SCALE_ALL", path_mode="STRIP", bake_space_transform=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "HouseKit.blend"))

# Снимок: цвета слотов
colors = {"Carved": (0.55, 0.72, 0.74), "Accent": (0.8, 0.6, 0.25), "Ext": (0.62, 0.6, 0.55), "Int": (0.92, 0.9, 0.84), "Int2": (0.85, 0.88, 0.8), "Trim": (0.3, 0.2, 0.14),
          "Stone": (0.5, 0.5, 0.52), "Floor": (0.55, 0.38, 0.24), "Flag": (0.45, 0.45, 0.48), "Roof": (0.4, 0.42, 0.32),
          "Planks": (0.6, 0.42, 0.26), "Glass": (0.15, 0.2, 0.3)}
for n, m in slot_mats.items():
    m.diffuse_color = (*colors.get(n, (1, 0, 1)), 1)
for ob in objs:
    ob.location = layout[ob.name]
    ob.hide_render = "__" in ob.name  # половинки стен на снимке не нужны
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_cavity = True
scene.world = scene.world or bpy.data.worlds.new("W"); scene.world.color = (0.8, 0.8, 0.8)
scene.render.resolution_x, scene.render.resolution_y = 1400, 900
cd = bpy.data.cameras.new("C"); cd.type = "ORTHO"; cd.ortho_scale = 18
cam = bpy.data.objects.new("C", cd); scene.collection.objects.link(cam); scene.camera = cam
cam.location = (6.4 - 12, 4.5 - 14, 14)
cam.rotation_euler = (math.radians(52), 0, math.radians(-40))
scene.render.filepath = os.path.join(OUT, "check_kit.png")
bpy.ops.render.render(write_still=True)
print("MODULES", json.dumps({k: (len(v.data.polygons), [round(d, 2) for d in v.dimensions]) for k, v in modules.items()}))
