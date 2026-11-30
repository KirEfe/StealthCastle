"""Круглый плетёный коврик. Концепт: Concepts/Furniture/furn_round_rug.jpg (папка ArtSource: furn_round_rug).

Концентрические косы-кольца (зелёная снаружи, кремовая, охра, ржавая, жёлтая, бирюзовая, охра) и солнце в центре.
Каждое кольцо — своё тело с выпуклым сечением (настоящий рельеф кос, канавки между ними). Рисунок «ёлочки» кос
берётся из T_rug_round.png: серый узор зелёного кольца текстуры умножается на цвет кольца; центр с солнцем —
прямо из текстуры. Плоский предмет: без коллайдера, тонкий контур.
"""
import importlib
import math
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import bpy  # noqa: E402
import furn_lib as L  # noqa: E402
import furn_shapes as S  # noqa: E402

importlib.reload(L)
importlib.reload(S)

P = dict(
    R=1.5,                 # радиус коврика (м)
    center_r=0.48,         # кремовый круг с солнцем
    # кольца изнутри наружу: (цвет sRGB, ширина м)
    rings=[((0.97, 0.80, 0.52), 0.12), ((0.95, 0.72, 0.36), 0.12), ((0.60, 0.74, 0.68), 0.12), ((0.94, 0.70, 0.28), 0.12),
           ((0.80, 0.38, 0.18), 0.14), ((0.97, 0.70, 0.36), 0.12), ((1.0, 0.92, 0.76), 0.11), ((0.60, 0.70, 0.42), 0.17)],
    rim=(0.36, 0.26, 0.18),                          # тёмная кромка-торец по краю
    groove_z=0.007, crest_z=0.02, center_z=0.011,   # высоты: канавка между косами, гребень косы, центр
    profile=(0.0, 0.55, 1.0, 0.55, 0.0),             # форма сечения косы (доля от гребня), по ширине кольца
    seg_per_m=56, seg_min=34,                         # сегментов по окружности на метр радиуса
    braid_mix=0.6,                                    # сила рисунка «ёлочки» поверх цвета
    braid_scale=1.0,                                   # >1 — стежки мельче
    ink_fine=0.012,
)
TEX = "T_rug_round.png"
# Зелёное (внешнее) кольцо в текстуре — образец рисунка косы: центр, радиусы краёв (r = a + b·sin φ, φ — в осях картинки)
T_C = (510.0, 491.0)
T_IN = (435.0, -19.0)
T_OUT = (506.0, 18.5)
# Солнце в центре текстуры: центр, радиус кремового круга (px)
SUN_C = (513.0, 407.0)
SUN_R = (155.0, 148.0)
CONCEPT_DIR = "C:/Unity_Projects/StealthCastle/ArtSource/Generated/Props/furn_round_rug"


def tex_material(name, color=None, mix=0.75):
    """color=None — цвет прямо из текстуры; иначе серый узор текстуры × color (средняя яркость узора → 1)."""
    import numpy as np
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = 0.95
    nt.links.new(bs.outputs[0], out.inputs[0])
    tn = nt.nodes.new('ShaderNodeTexImage')
    tn.image = bpy.data.images.load(L.TEX + TEX, check_existing=True)
    if color is None:
        nt.links.new(tn.outputs['Color'], bs.inputs['Base Color'])
        m.diffuse_color = (0.8, 0.7, 0.5, 1)
        return m
    img = tn.image
    px = np.empty(len(img.pixels), dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(-1, 4)
    w, h = img.size
    yy, xx = np.divmod(np.arange(len(px)), w)
    yy = h - 1 - yy                                     # строки Blender идут снизу
    r = np.hypot(xx - T_C[0], yy - T_C[1])
    band = (r > 445) & (r < 500) & (px[:, 3] > 0.5)     # только зелёное кольцо — по нему и нормируем
    lum = px[band, :3] @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    mean = float(lum.mean()) or 0.5
    bw = nt.nodes.new('ShaderNodeRGBToBW')
    nt.links.new(tn.outputs['Color'], bw.inputs['Color'])
    gain = nt.nodes.new('ShaderNodeMath')
    gain.operation = 'MULTIPLY'
    gain.inputs[1].default_value = 1.0 / mean
    nt.links.new(bw.outputs['Val'], gain.inputs[0])
    mul = nt.nodes.new('ShaderNodeMixRGB')
    mul.blend_type = 'MULTIPLY'
    mul.inputs['Fac'].default_value = mix
    lin = (*L.srgb(color), 1.0)
    mul.inputs['Color1'].default_value = lin
    nt.links.new(gain.outputs[0], mul.inputs['Color2'])
    nt.links.new(mul.outputs['Color'], bs.inputs['Base Color'])
    m.diffuse_color = lin
    return m


def braid_uv(theta, s, k):
    """Точка на зелёном кольце текстуры: θ — угол на коврике, s — 0..1 поперёк косы, k — оборотов текстуры на оборот."""
    phi = -theta * k                          # картинка: y вниз → угол в обратную сторону
    sn = math.sin(phi)
    rin = T_IN[0] + T_IN[1] * sn
    rout = T_OUT[0] + T_OUT[1] * sn
    s = 0.1 + 0.8 * s                         # без тёмной кромки коврика
    rho = rin + (rout - rin) * s
    x = T_C[0] + rho * math.cos(phi)
    y = T_C[1] + rho * math.sin(phi)
    return (x / 1024.0, 1.0 - y / 1024.0)


def build():
    sc = L.work_scene("RoundRug")
    col = sc.collection
    objs = []
    # --- центр: кремовый круг с солнцем из текстуры ---
    m_sun = tex_material("RR_Center", None)
    bm = bmesh.new()
    uvl = S.uv_layer(bm)
    rc = P['center_r']
    n = 40
    cz = P['center_z']
    c0 = bm.verts.new((0, 0, cz))
    rows = []
    for rr in (rc * 0.55, rc):
        rows.append([bm.verts.new((math.cos(2 * math.pi * j / n) * rr, math.sin(2 * math.pi * j / n) * rr,
                                   cz - (P['center_z'] - P['groove_z']) * (rr / rc) ** 4)) for j in range(n)])

    def sun_uv(v):
        x = SUN_C[0] + v.co.x / rc * SUN_R[0]
        y = SUN_C[1] - v.co.y / rc * SUN_R[1]
        return (x / 1024.0, 1.0 - y / 1024.0)
    faces = []
    for j in range(n):
        faces.append(bm.faces.new((c0, rows[0][j], rows[0][(j + 1) % n])))
        faces.append(bm.faces.new((rows[0][j], rows[1][j], rows[1][(j + 1) % n], rows[0][(j + 1) % n])))
    for f in faces:
        for lp in f.loops:
            lp[uvl].uv = sun_uv(lp.vert)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    for f in faces:
        if f.normal.z < 0:
            f.normal_flip()
    objs.append(L.new_object(col, "Center", bm, [m_sun]))

    # --- кольца-косы ---
    m_rim = L.material("RR_Rim", P['rim'])
    r0 = rc
    prof = P['profile']
    nring = len(P['rings'])
    for i, (color, w) in enumerate(P['rings']):
        m = tex_material(f"RR_Ring{i}", color, P['braid_mix'])
        r1 = r0 + w
        rmid = (r0 + r1) / 2
        seg = max(P['seg_min'], int(round(P['seg_per_m'] * rmid)))
        # оборотов узора на оборот кольца: стежки той же пропорции, что в образце (ширина ~70 px на радиусе ~470 px)
        k = (rmid / w) / (470.0 / 70.0) * P['braid_scale']
        bm = bmesh.new()
        uvl = S.uv_layer(bm)
        outer = i == nring - 1
        cols = []
        for q, h in enumerate(prof):
            s = q / (len(prof) - 1)
            z = P['groove_z'] + (P['crest_z'] - P['groove_z']) * h
            if outer and q == len(prof) - 1:
                z = 0.003                          # внешний край опускается к полу
            cols.append((r0 + w * s, z, s))
        if outer:
            cols[-1] = (r1, P['groove_z'] + 0.004, 1.0)
            cols.append((r1 + 0.006, 0.0, 1.0))     # торец — тёмная кромка
        grid = []
        for j in range(seg + 1):                   # +1: шов развёртки — отдельный столбец вершин
            th = 2 * math.pi * j / seg + math.pi / 2   # шов сзади (+Y)
            grid.append([bm.verts.new((math.cos(th) * rr, math.sin(th) * rr, z)) for rr, z, s in cols])
        faces = []
        for j in range(seg):
            th0 = 2 * math.pi * j / seg
            th1 = 2 * math.pi * (j + 1) / seg
            a, b = grid[j], grid[j + 1]
            for q in range(len(cols) - 1):
                f = bm.faces.new((a[q], a[q + 1], b[q + 1], b[q]))
                f.material_index = 1 if outer and q == len(cols) - 2 else 0
                for lp, (th, qq) in zip(f.loops, ((th0, q), (th0, q + 1), (th1, q + 1), (th1, q))):
                    lp[uvl].uv = braid_uv(th, min(cols[qq][2], 1.0), k)
                faces.append(f)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)   # шов склеить (UV у граней свои)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        for f in bm.faces:
            if f.normal.z < -0.2:
                f.normal_flip()
        objs.append(L.new_object(col, f"Ring_{i}", bm, [m, m_rim]))
        r0 = r1
    return sc, objs


sc, objs = build()
print("TRIS", S.tri_count(sc, objs))
EXPORT = globals().get("EXPORT") or L.want_export()
result = L.finish(sc, "RoundRug", P, (), CONCEPT_DIR, target=(0, 0, 0), dist=4.3, views=(0, 35), height=0.77,
                  version="v3", export=EXPORT, res=(1200, 800), meta={"collider": "none"})
print("RESULT", result)
