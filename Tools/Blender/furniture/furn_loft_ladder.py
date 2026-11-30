"""Лестница на чердак (концепт: Concepts/Furniture/furn_loft_ladder.jpg, папка ArtSource: furn_loft_ladder).

Как в концепте: короткая приставная лестница (толстые кривые тетивы, круглые перекладины, торцы перекладин
торчат сквозь тетивы) прислонена к краю небольшого куска чердачного настила из трёх досок с мхом;
на настиле — перила из веток (верхнее бревно с сучком, три стойки, средняя — рогатка).
На правой тетиве на бечёвке висит пучок трав. Все размеры — в P.
"""
import importlib
import math
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import furn_lib as L  # noqa: E402

importlib.reload(L)

P = dict(
    deck_top=2.05, deck_t=0.13,          # настил: высота верха, толщина
    deck_x=(-0.62, 0.58), deck_d=0.62,   # настил по X и глубина (от края y=0 назад)
    planks=3,
    lean_deg=17.0,                       # наклон лестницы от вертикали
    rail_x=(-0.50, 0.0), rail=(0.11, 0.10),   # тетивы: центры по X, сечение (X, глубина)
    rail_over=0.2,                       # насколько тетивы выше настила (по вертикали)
    rungs=6, rung_r=0.032, rung_s0=0.32, rung_step=0.33,   # перекладины (по длине тетивы)
    rail_posts_x=(0.12, 0.33, 0.52), rail_y=0.40,   # стойки перил
    log_z=2.56, log_r=0.08, log_x=(-0.04, 0.72),
    herb_s=1.58,                         # где на тетиве висит пучок (по длине)
    seed=5,
    ink=0.05, ink_fine=0.012,
)
WOOD = (0.86, 0.56, 0.25)
WOOD_DECK = (0.78, 0.50, 0.24)
END_GRAIN = (0.93, 0.74, 0.45)
MOSS = (0.47, 0.58, 0.22)
TEAL = (0.42, 0.64, 0.60)
OCHRE_PAINT = (0.88, 0.55, 0.22)
HERB_TEAL = (0.42, 0.66, 0.62)
HERB_OCHRE = (0.86, 0.64, 0.26)
STEM = (0.55, 0.52, 0.30)
TWINE = (0.78, 0.68, 0.48)
CONCEPT = "C:/Unity_Projects/StealthCastle/Concepts/Furniture/furn_loft_ladder.jpg"
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/furn_loft_ladder"
VERSION = "v4"


# ---------------------------------------------------------------- свои помощники (furn_lib не трогаем)
def add_tube(bm, pts, radii, seg=8, mi=0):
    """Ветка: труба по ломаной pts с радиусами radii, торцы закрыты."""
    pts = [Vector(p) for p in pts]
    rings = []
    for k, p in enumerate(pts):
        t = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        a = Vector((1, 0, 0)) if abs(t.x) < 0.9 else Vector((0, 1, 0))
        u = t.cross(a).normalized()
        v = t.cross(u)
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * j / seg) + v * math.sin(2 * math.pi * j / seg)) * radii[k])
                      for j in range(seg)])
    faces = []
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for j in range(seg):
            faces.append(bm.faces.new((r0[j], r0[(j + 1) % seg], r1[(j + 1) % seg], r1[j])))
    faces.append(bm.faces.new(list(reversed(rings[0]))))
    faces.append(bm.faces.new(rings[-1]))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


def add_prism(bm, pts2d, y0, y1, mi=0, matrix=None):
    """Плоская фигура в плоскости XZ, выдавленная по Y (листик)."""
    front = [bm.verts.new((x, y0, z)) for x, z in pts2d]
    back = [bm.verts.new((x, y1, z)) for x, z in pts2d]
    if matrix is not None:
        for v in front + back:
            v.co = matrix @ v.co
    faces = [bm.faces.new(front), bm.faces.new(list(reversed(back)))]
    n = len(pts2d)
    for k in range(n):
        faces.append(bm.faces.new((front[k], back[k], back[(k + 1) % n], front[(k + 1) % n])))
    for f in faces:
        f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def leaf_pts(w, h, n=4):
    """Листик-«линза»: ширина w по X, длина h по Z, черешок сверху (z = 0), кончик внизу."""
    right = [(w / 2 * math.sin(math.pi * k / n), -h * k / n) for k in range(n + 1)]
    left = [(-w / 2 * math.sin(math.pi * k / n), -h * k / n) for k in range(n - 1, 0, -1)]
    return right + left


def count_tris(objs, sc):
    with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
        dg = bpy.context.evaluated_depsgraph_get()
    for ob in objs:
        md = ob.modifiers.get("InkPreview")
        if md:
            md.show_viewport = False
    dg.update()
    n = 0
    for ob in objs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        n += sum(len(p.vertices) - 2 for p in me.polygons)
        ev.to_mesh_clear()
    for ob in objs:
        md = ob.modifiers.get("InkPreview")
        if md:
            md.show_viewport = True
    return n


def build():
    rnd = random.Random(P['seed'])
    sc = L.work_scene("LoftLadder")
    col = sc.collection
    m_wood = L.material("LL_Wood", WOOD, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_deck = L.material("LL_Deck", WOOD_DECK, tex="T_wood_beam.jpg", tex_mix=0.6)
    m_end = L.material("LL_EndGrain", END_GRAIN)
    m_moss = L.material("LL_Moss", MOSS)
    m_teal = L.material("LL_Teal", TEAL)
    m_ochre = L.material("LL_Ochre", OCHRE_PAINT)
    m_herb_t = L.material("LL_HerbTeal", HERB_TEAL)
    m_herb_o = L.material("LL_HerbOchre", HERB_OCHRE)
    m_stem = L.material("LL_Stem", STEM)
    m_twine = L.material("LL_Twine", TWINE)
    wood = []

    # --- настил: три доски вдоль Y, торцы неровные, чуть разная высота ---
    zt, dt = P['deck_top'], P['deck_t']
    x0, x1 = P['deck_x']
    n = P['planks']
    pw = (x1 - x0) / n
    for k in range(n):
        front_off = (-0.03, 0.02, -0.05)[k % 3]
        back_off = rnd.uniform(-0.04, 0.03)
        dz = (0.0, 0.012, -0.01)[k % 3]
        d = P['deck_d'] - front_off + back_off
        ph = rnd.uniform(0, 6)

        def warp(co, size, ph=ph):
            co.z += 0.008 * math.sin(co.y * 9 + ph) * (co.z > 0)
            if co.y < 0:                                     # передний торец — косой и щербатый
                co.y += 0.025 * math.sin(co.x * 13 + ph) + 0.02 * (co.z < 0)
            return co
        wood.append(L.board(col, f"Plank_{k}", (pw - 0.012, d, dt), (x0 + pw * (k + 0.5), front_off + d / 2, zt - dt / 2 + dz),
                            m_deck, cuts=(1, 3, 0), warp=warp))

    # --- лестница: тетивы (кривые брусья) ---
    a = math.radians(P['lean_deg'])
    rx_, rd = P['rail']
    y_at_deck = -rd / 2 - 0.005           # задняя грань тетивы касается края настила на высоте его верха
    foot_y = y_at_deck - zt * math.tan(a)
    top_z = zt + P['rail_over']
    rl = top_z / math.cos(a)               # длина тетивы

    def on_rail(s, x):
        return Vector((x, foot_y + s * math.sin(a), s * math.cos(a)))
    rails = []
    for i, xr in enumerate(P['rail_x']):
        ph = rnd.uniform(0, 6)

        def warp_rail(co, size, ph=ph):
            t = co.z / size[2] + 0.5
            co.x += 0.025 * math.sin(t * 3.4 + ph) + 0.008 * math.sin(t * 11 + ph)
            co.x *= 1 + 0.12 * math.sin(t * 7 + ph) ** 2 * (abs(co.x) > 0.001)
            co.y *= 1 + 0.10 * math.cos(t * 5 + ph) ** 2
            if t > 0.99:                                       # верхний торец скошен
                co.z -= 0.03 * (co.y / size[1] + 0.5)
            return co
        c = on_rail(rl / 2, xr)
        ob = L.board(col, f"Rail_{i}", (rx_, rd, rl), tuple(c), m_wood, cuts=(0, 0, 10), warp=warp_rail, rot=(-a, 0, 0))
        rails.append(ob)
        wood.append(ob)

    # --- перекладины: круглые, сквозь тетивы, торцы торчат «пятачками» ---
    bm = bmesh.new()
    xl, xr = P['rail_x']
    for k in range(P['rungs']):
        s = P['rung_s0'] + k * P['rung_step']
        c = on_rail(s, (xl + xr) / 2)
        tilt = rnd.uniform(-0.05, 0.05)
        length = (xr - xl) + rx_ + 0.05
        L.add_cyl(bm, P['rung_r'], P['rung_r'] * 0.93, length, (0, 0, 0), seg=10, mi=0,
                  matrix=L.rot_matrix(rx=-a, ry=math.pi / 2 + tilt, loc=tuple(c)))
    rungs = L.new_object(col, "Rungs", bm, [m_wood])
    L.box_uv(rungs, grain=0)

    # --- роспись на тетивах: бирюзовые пояски и рыжие «руны» ---
    bm = bmesh.new()
    for i, xr_ in enumerate(P['rail_x']):
        for s in ((0.55, 1.95) if i == 0 else (0.5, 1.9)):
            c = on_rail(s, xr_)
            L.add_cube(bm, (rx_ + 0.024, rd + 0.024, 0.03), (0, 0, 0), 0, L.rot_matrix(rx=-a, loc=tuple(c)))
        for s in ((0.75, 2.1) if i == 0 else (0.72, 2.05)):
            c = on_rail(s, xr_) + Vector((0, -rd / 2 - 0.012, 0))
            for dx in (-0.022, 0.022):
                L.add_cube(bm, (0.012, 0.006, 0.05), (0, 0, 0), 1,
                           L.rot_matrix(rx=-a, ry=0.5 * (1 if dx > 0 else -1), loc=tuple(c + Vector((dx, 0, 0)))))
    paint = L.new_object(col, "Paint", bm, [m_teal, m_ochre])

    # --- перила из веток ---
    bm = bmesh.new()
    py = P['rail_y']
    lz, lr = P['log_z'], P['log_r']
    px = P['rail_posts_x']
    # левая стойка: прямая, чуть кривая
    add_tube(bm, [(px[0], py, zt - 0.01), (px[0] + 0.015, py, zt + 0.2), (px[0] - 0.01, py, lz - 0.02)], [0.062, 0.056, 0.055], seg=8)
    # средняя — рогатка
    fz = zt + 0.24
    add_tube(bm, [(px[1], py, zt - 0.01), (px[1] - 0.005, py, fz - 0.06), (px[1], py, fz)], [0.064, 0.058, 0.058], seg=8)
    add_tube(bm, [(px[1], py, fz - 0.03), (px[1] - 0.05, py, fz + 0.12), (px[1] - 0.075, py, lz - 0.02)], [0.048, 0.042, 0.04], seg=7)
    add_tube(bm, [(px[1], py, fz - 0.03), (px[1] + 0.05, py, fz + 0.12), (px[1] + 0.07, py, lz - 0.02)], [0.048, 0.042, 0.04], seg=7)
    # правая — с обломанным сучком
    add_tube(bm, [(px[2], py, zt - 0.01), (px[2] - 0.012, py, zt + 0.25), (px[2] + 0.005, py, lz - 0.02)], [0.062, 0.056, 0.055], seg=8)
    add_tube(bm, [(px[2] + 0.03, py, zt + 0.2), (px[2] + 0.1, py - 0.01, zt + 0.27)], [0.034, 0.03], seg=6)
    posts = L.new_object(col, "Branches", bm, [m_wood])
    L.box_uv(posts, grain=2)

    bm = bmesh.new()
    lx0, lx1 = P['log_x']
    log_pts = [(lx0, py - 0.02, lz + 0.01), ((lx0 + lx1) / 2 - 0.05, py, lz + 0.03), (lx1, py + 0.02, lz + 0.06)]
    add_tube(bm, log_pts, [lr, lr * 1.05, lr * 0.95], seg=12, mi=0)
    # торцы-спилы светлее
    for p, nx in ((log_pts[0], -1), (log_pts[-1], 1)):
        L.add_cyl(bm, lr * 0.85 if nx < 0 else lr * 0.8, lr * 0.85 if nx < 0 else lr * 0.8, 0.008, (0, 0, 0), seg=12, mi=1,
                  matrix=L.rot_matrix(ry=math.pi / 2, loc=(p[0] + nx * 0.002, p[1], p[2])))
    # сучок вверх
    sx_ = (lx0 + lx1) / 2 + 0.02
    add_tube(bm, [(sx_, py, lz + 0.03), (sx_ + 0.01, py, lz + 0.13)], [0.038, 0.034], seg=8, mi=0)
    L.add_cyl(bm, 0.032, 0.032, 0.006, (sx_ + 0.01, py, lz + 0.132), seg=8, mi=1)
    log = L.new_object(col, "Log", bm, [m_wood, m_end])
    L.box_uv(log, grain=0)
    wood.append(log)

    # --- мох на настиле ---
    bm = bmesh.new()
    for (x, y, sx, sy) in [(x0 + 0.25, 0.08, 0.16, 0.08), (px[0], py - 0.05, 0.18, 0.12), (px[2] + 0.04, py - 0.02, 0.16, 0.1),
                           (-0.05, -0.0, 0.12, 0.05), (x1 - 0.06, 0.1, 0.1, 0.07)]:
        for k in range(3):
            L.add_blob(bm, (sx * rnd.uniform(0.5, 1.0), sy * rnd.uniform(0.6, 1.0), 0.035),
                       (x + rnd.uniform(-0.05, 0.05), y + rnd.uniform(-0.03, 0.03), zt + 0.008), 0, subdiv=1)
    moss = L.new_object(col, "Moss", bm, [m_moss])

    # --- пучок трав на бечёвке у правой тетивы ---
    bm = bmesh.new()
    xr_ = P['rail_x'][1]
    s = P['herb_s']
    c = on_rail(s, xr_)
    for k, dz in enumerate((0.0, 0.03)):   # витки бечёвки вокруг тетивы
        L.add_torus(bm, 0.07, 0.009, (0, 0, 0), seg=12, ring=4, mi=0,
                    matrix=L.rot_matrix(rx=-a + 0.1 * k, loc=tuple(on_rail(s + dz, xr_))))
    hx, hy, hz = xr_ + 0.10, c.y - 0.06, c.z - 0.10       # верх пучка
    add_tube(bm, [(c.x + 0.05, c.y - 0.03, c.z - 0.01), (hx, hy, hz + 0.02)], [0.008, 0.008], seg=5, mi=0)
    L.add_torus(bm, 0.03, 0.01, (hx, hy, hz), seg=10, ring=4, mi=0)
    L.add_torus(bm, 0.032, 0.01, (hx, hy, hz - 0.03), seg=10, ring=4, mi=0)
    twine = L.new_object(col, "Twine", bm, [m_twine])

    bm = bmesh.new()
    sprigs = []
    for k in range(9):
        ang = -0.7 + 1.4 * k / 8 + rnd.uniform(-0.1, 0.1)
        ln = rnd.uniform(0.40, 0.58)
        sprigs.append((ang, ln, 1 if k % 2 else 2))
    for ang, ln, mi in sprigs:
        # стебель: вниз и чуть веером
        top = Vector((hx, hy, hz + 0.06))
        end = Vector((hx + math.sin(ang) * 0.2, hy - 0.05 * math.cos(ang * 3), hz - ln))
        add_tube(bm, [top, (top + end) / 2 + Vector((math.sin(ang) * 0.02, 0, 0)), end], [0.006, 0.005, 0.004], seg=4, mi=0)
        # листья вдоль стебля: кончиками вниз и в стороны
        nl = 7
        for j in range(nl):
            t = 0.25 + 0.75 * j / (nl - 1)
            p = top.lerp(end, t)
            side = 1 if j % 2 else -1
            w, h = (0.05, 0.13) if mi == 1 else (0.045, 0.11)
            m = L.rot_matrix(ry=side * rnd.uniform(0.6, 1.1) + ang, rz=rnd.uniform(-1.3, 1.3), loc=tuple(p))
            add_prism(bm, leaf_pts(w, h), -0.004, 0.004, mi, m)
    herbs = L.new_object(col, "Herbs", bm, [m_stem, m_herb_t, m_herb_o])

    for ob in wood:
        if ob.name.startswith(("Plank", "Rail")):
            L.box_uv(ob, grain=1 if ob.name.startswith("Plank") else 2, offset=(rnd.random(), rnd.random()))
        L.bevel(ob, 0.012, 2)
    L.bevel(rungs, 0.006, 1)
    return sc


sc = build()
EXPORT = globals().get("EXPORT") or L.want_export()
FRAME = ("Plank",)
objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
print("TRIS", count_tris(objs, sc))
result = L.finish(sc, "LoftLadder", P, FRAME, CONCEPT_DIR, target=(0.05, -0.1, 1.3), dist=6.2, views=(35, -30), height=0.3,
                  version=VERSION, export=EXPORT, res=(900, 1100), meta={"collider": "box"})
print("RESULT", result)
