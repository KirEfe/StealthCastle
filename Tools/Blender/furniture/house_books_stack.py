"""Стопка книг (концепт: ArtSource/Generated/Props/books_stack/concept.jpg). В Unity — «BooksStack».

Шесть закрытых книг-«чанков» вразнобой (тёмно-коричневая внизу, красная, зелёная, коричневая, маленькая зелёная
обрезом вперёд, красная с закладкой) и раскрытая книга сверху: страницы горкой у корешка, верхние листы
загибаются, латунные уголки. Корешки — цветом и бинтами, обрез страниц — светлым с линиями. Все размеры — в P.
"""
import importlib
import math
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402
import house_parts_small as H  # noqa: E402

importlib.reload(L)
importlib.reload(H)

P = dict(
    # закрытые книги снизу вверх: (длина X, ширина Y, толщина Z), сдвиг (x, y), поворот (град), цвет, бинтов
    books=[
        ((0.345, 0.30, 0.078), (0.012, 0.004), 1.5, "dark", 2),
        ((0.30, 0.255, 0.052), (-0.012, -0.008), 3.0, "red", 2),
        ((0.31, 0.26, 0.046), (-0.016, -0.012), -1.5, "green", 2),
        ((0.31, 0.265, 0.058), (0.006, 0.002), 1.0, "brown", 2),
        ((0.215, 0.165, 0.036), (-0.01, -0.045), 176.0, "green2", 0),
        ((0.26, 0.21, 0.044), (0.03, 0.03), -10.0, "red", 2),
    ],
    cover=0.008, over=0.007,
    bevel=("Book", "OpenCover"), bevel_angle=50,   # фаски только на прямых углах (не на гранях корешка) — бюджет треугольников
    open=dict(w=0.192, d=0.29, cover=0.007, rz=-11.0, x=-0.005, y=0.0,      # раскрытая: половина ширины, глубина
              gutter=0.012, crest=0.05, edge=0.032, crest_at=0.28, curl=0.03),
    bookmark=dict(w=0.016, len=0.035),
    ink_fine=0.006,
    cam_dist=1.4, cam_height=0.32, views=(-30, 25),
    version="v5",
)
COL = dict(
    dark=(0.36, 0.24, 0.19), red=(0.68, 0.31, 0.29), green=(0.47, 0.60, 0.42), brown=(0.52, 0.31, 0.19),
    green2=(0.45, 0.58, 0.42), open=(0.58, 0.38, 0.22), brass=(0.66, 0.48, 0.26),
    pages=(0.86, 0.77, 0.58), paper=(0.93, 0.85, 0.66), ribbon=(0.86, 0.80, 0.66), gold=(0.80, 0.70, 0.36),
)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/books_stack"


def build():
    sc = L.work_scene("BooksStack")
    col = sc.collection
    m_pages = H.page_material("BS_Pages", COL['pages'])
    m_paper = H.mottled_material("BS_Paper", COL['paper'], amp=0.08, scale=9)
    covers = {k: H.mottled_material("BS_" + k, COL[k], amp=0.16, scale=14) for k in ("dark", "red", "green", "brown", "green2", "open")}
    bands = {k: L.material("BS_band_" + k, tuple(c * 0.82 for c in COL[k])) for k in covers}
    m_gold = L.material("BS_Gold", COL['gold'])
    m_brass = L.material("BS_Brass", COL['brass'], rough=0.5)
    m_ribbon = L.material("BS_Ribbon", COL['ribbon'])

    z = 0.0
    tops = []
    for i, (size, (x, y), rz, ck, nb) in enumerate(P['books']):
        bm = bmesh.new()
        band_mi = 2 if ck != "green" else 3
        H.book(bm, size, (x, y, z), math.radians(rz), cover=P['cover'], over=P['over'], bands=nb,
               mi_cover=0, mi_pages=1, mi_band=band_mi)
        L.new_object(col, f"Book_{i}", bm, [covers[ck], m_pages, bands[ck], m_gold])
        tops.append((size, (x, y), rz, z))
        z += size[2]

    # --- закладка у красной верхней книги: лента из страниц у правого торца, свисает вниз ---
    size, (x, y), rz, z5 = tops[-1]
    B = P['bookmark']
    m5 = Matrix.Translation((x, y, z5)) @ Matrix.Rotation(math.radians(rz), 4, 'Z')
    # из обреза у правого торца (+X), ближе к лицу, свисает по торцу вниз
    bx, by = size[0] / 2, -size[1] * 0.22
    path = [m5 @ Vector(p) for p in ((bx - 0.03, by, size[2] * 0.55), (bx + 0.002, by, size[2] * 0.5),
                                       (bx + 0.006, by - 0.002, size[2] * 0.1), (bx + 0.008, by - 0.004, -B['len']))]
    bm = bmesh.new()
    S.ribbon(bm, path, m5.to_3x3() @ Vector((0, 1, 0)), B['w'], 0.0025, nw=2)
    L.new_object(col, "Bookmark", bm, [m_ribbon])

    # --- раскрытая книга сверху ---
    O = P['open']
    W, D, ct = O['w'], O['d'], O['cover']
    bm = bmesh.new()
    # обложка: две доски, чуть приподняты к корешку (лежат «домиком» на стопке)
    for sx in (-1, 1):
        L.add_cube(bm, (W, D, ct), (sx * W / 2, 0, ct / 2 + 0.004 * 0), 0,
                   matrix=Matrix.Rotation(sx * math.radians(-2.5), 4, 'Y'))
    L.add_cyl(bm, 0.016, 0.016, D - 0.01, (0, 0, 0), seg=8, mi=0,
              matrix=Matrix.Translation((0, 0, 0.004)) @ Matrix.Diagonal((1.0, 1, 0.55, 1)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    # латунные уголки на внешних углах
    for sx in (-1, 1):
        for sy in (-1, 1):
            L.add_cube(bm, (0.03, 0.03, ct + 0.004), (sx * (W - 0.012), sy * (D / 2 - 0.012), ct / 2), 1)
    cover_ob = L.new_object(col, "OpenCover", bm, [covers['open'], m_brass])

    # блоки страниц: профиль (x, z) от корешка к краю; верх — бумага, торцы — обрез с линиями
    bm = bmesh.new()
    g, cr, ed = O['gutter'], O['crest'], O['edge']
    n = 8
    for sx in (-1, 1):
        top = []
        for k in range(n + 1):
            t = k / n
            xx = 0.006 + (W - 0.016) * t
            if t < O['crest_at']:
                zz = g + (cr - g) * math.sin(t / O['crest_at'] * math.pi / 2)
            else:
                zz = cr + (ed - cr) * ((t - O['crest_at']) / (1 - O['crest_at'])) ** 1.4
            top.append((sx * xx, ct + zz))
        bot = [(sx * (W - 0.016 + 0.006), ct), (sx * 0.006, ct)]
        pts = [(sx * 0.006, ct)] + top + [bot[0]]
        if sx < 0:
            pts = list(reversed(pts))
        ne = len(pts)
        # рёбра: верхняя линия — бумага (mi 1), низ и торец страниц у края — обрез (mi 0)
        mi_e = []
        for i in range(ne):
            a, b = pts[i], pts[(i + 1) % ne]
            is_top = min(a[1], b[1]) > ct + 0.002 and abs(a[0] - b[0]) > 1e-4
            mi_e.append(1 if is_top else 0)
        H.extrude_profile(bm, pts, -D / 2 + 0.006, D / 2 - 0.006, mi=0, mi_edges=mi_e, mi_caps=0)
    # верхние листы: тонкие изогнутые листы, загибаются к краю (волной)
    for sx in (-1, 1):
        def prof_z(t):
            if t < O['crest_at']:
                return g + (cr - g) * math.sin(t / O['crest_at'] * math.pi / 2)
            return cr + (ed - cr) * ((t - O['crest_at']) / (1 - O['crest_at'])) ** 1.4

        def sheet_fn(u, v, sx=sx):
            t = 0.22 + 0.78 * u                       # верхний лист: от гребня к краю, край загибается вверх
            xx = 0.006 + (W - 0.016) * t + 0.012 * u
            lift = O['curl'] * max(0.0, (u - 0.45) / 0.55) ** 2 * (0.7 + 0.3 * math.sin(v * math.pi * 1.3 + sx))
            yy = -D / 2 + 0.008 + (D - 0.016) * v
            wav = 0.004 * math.sin(v * 9 + sx * 2) * u
            return Vector((sx * xx, yy, ct + prof_z(t) + 0.002 + lift + wav))
        rows = []
        nu, nv = 5, 4
        for j in range(nv + 1):
            rows.append([sheet_fn(i / nu, j / nv) for i in range(nu + 1)])
        th = 0.003
        top_v = [[bm.verts.new(p + Vector((0, 0, th / 2))) for p in r] for r in rows]
        bot_v = [[bm.verts.new(p - Vector((0, 0, th / 2))) for p in r] for r in rows]
        faces = []
        for j in range(nv):
            for i in range(nu):
                faces.append(bm.faces.new((top_v[j][i], top_v[j][i + 1], top_v[j + 1][i + 1], top_v[j + 1][i])))
                faces.append(bm.faces.new((bot_v[j][i], bot_v[j + 1][i], bot_v[j + 1][i + 1], bot_v[j][i + 1])))
        edge = [(0, i) for i in range(nu)] + [(j, nu) for j in range(nv)] + [(nv, i) for i in range(nu, 0, -1)] + [(j, 0) for j in range(nv, 0, -1)]
        for k in range(len(edge)):
            (j0, i0), (j1, i1) = edge[k], edge[(k + 1) % len(edge)]
            faces.append(bm.faces.new((top_v[j0][i0], bot_v[j0][i0], bot_v[j1][i1], top_v[j1][i1])))
        for f in faces:
            f.material_index = 1
        bmesh.ops.recalc_face_normals(bm, faces=faces)
    pages_ob = L.new_object(col, "OpenPages", bm, [m_pages, m_paper])
    zt = z + 0.002
    tilt = Matrix.Translation((O['x'], O['y'], zt)) @ Matrix.Rotation(math.radians(O['rz']), 4, 'Z') @ Matrix.Rotation(math.radians(2.0), 4, 'X')
    for ob in (cover_ob, pages_ob):
        ob.data.transform(tilt)

    for ob in sc.collection.all_objects:
        if ob.type == 'MESH' and ob.name.startswith(P['bevel']):
            L.bevel(ob, 0.003, 1).angle_limit = math.radians(P['bevel_angle'])
    return sc


sc = build()
H.report(sc)
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "BooksStack", P, (), CONCEPT_DIR, target=(0, 0, 0.19), dist=P['cam_dist'], views=P['views'],
                  height=P['cam_height'], version=P['version'], export=EXPORT, meta={"collider": "box", "sockets": {}})
print("RESULT", result)
