"""Грибы-ресурс скриптом (генератор 3D слепил ножки в ком) — фоновый Blender.

    blender -b --factory-startup --python Tools/Blender/build_mushrooms.py -- <папка> <имя> [текстура_px]

Гроздь по концепту ArtSource/Generated/Props/mushrooms/concept.jpg: 6 грибов, ножка и шляпка — тела вращения.
Текстура рисуется кодом в атласе 8×8 клеток (шляпка сверху, низ шляпки с пластинками, ножка): основа, мазки,
светлый верх шляпки, крапины, тёмная кромка вместо обводки. Экспорт как у concept_texture_prop.py (FBX с запечёнными
осями + _BaseColor.png) — подхватывает GeneratedProps3D.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
OUT_DIR, NAME = args[0], args[1]
TEX = int(args[2]) if len(args) > 2 else 1024
os.makedirs(OUT_DIR, exist_ok=True)
GRID = 8
CELL = TEX // GRID
SEG = 18  # сегментов по кругу

ORANGE, RED, BROWN = (0.76, 0.40, 0.19), (0.72, 0.33, 0.30), (0.62, 0.33, 0.17)
# x, z (м; +z — вперёд, к зрителю концепта), высота всего гриба, радиус шляпки, высота купола, радиус ножки, наклон (°, + вправо), закрытость шляпки (°), цвет, крапин
SHROOMS = [
    (0.020, -0.030, 0.300, 0.120, 0.085, 0.050, 0, 100, ORANGE, 5),
    (-0.085, 0.000, 0.240, 0.085, 0.060, 0.036, -16, 102, RED, 4),
    (0.100, 0.000, 0.190, 0.060, 0.042, 0.028, 15, 102, ORANGE, 3),
    (0.045, 0.060, 0.135, 0.058, 0.050, 0.030, -4, 120, RED, 3),
    (-0.030, 0.070, 0.090, 0.040, 0.034, 0.022, 6, 115, BROWN, 2),
    (-0.115, -0.035, 0.065, 0.028, 0.022, 0.016, -8, 110, ORANGE, 0),
]
STEM, GILLS, SPOT, RIM = (0.97, 0.91, 0.77), (0.88, 0.80, 0.68), (0.94, 0.85, 0.72), (0.35, 0.18, 0.13)

rng = np.random.default_rng(7)


def cell_uv(c, u, v):
    """u, v ∈ 0…1 внутри клетки c → UV атласа (с полем 3 % от края клетки, чтобы мипы не смешивали соседей)"""
    cx, cy = c % GRID, c // GRID
    m = 0.03
    return ((cx + m + u * (1 - 2 * m)) / GRID, (cy + m + v * (1 - 2 * m)) / GRID)


def lathe(bm, uvl, profile, uv_of, cap_apex=None):
    """Тело вращения: profile — [(радиус, высота)] сверху вниз; uv_of(i_ring, j_seg) → UV. Шов — дублем столбца"""
    rings = []
    for i, (r, y) in enumerate(profile):
        ring = []
        for j in range(SEG + 1):
            a = 2 * math.pi * j / SEG
            ring.append(bm.verts.new((r * math.cos(a), y, r * math.sin(a))))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for j in range(SEG):
            f = bm.faces.new((rings[i][j], rings[i][j + 1], rings[i + 1][j + 1], rings[i + 1][j]))
            for loop, (ii, jj) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                loop[uvl].uv = uv_of(ii, jj)
    return rings


def build(idx, spec):
    x, z, total, R, Hc, rs, tilt, close, color, spots = spec
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    phi_max = math.radians(close)
    rim_y = Hc * math.cos(phi_max)            # ниже нуля, если кромка подвёрнута
    under_y = rim_y + Hc * 0.18               # низ шляпки
    base = total - Hc                         # высота основания купола (y = 0 купола)
    # Шляпка сверху: от макушки к кромке, UV — полярные (длина дуги от макушки = радиус в клетке)
    nr = 9
    prof = [(R * math.sin(phi_max * t) * (1 + 0.04 * math.sin(t * 3)), base + Hc * math.cos(phi_max * t)) for t in np.linspace(0.04, 1, nr)]
    cap_c = idx * 3
    top = lathe(bm, uvl, prof, lambda i, j: cell_uv(cap_c, 0.5 + 0.5 * (0.04 + 0.96 * i / (nr - 1)) * math.cos(2 * math.pi * j / SEG),
                                                    0.5 + 0.5 * (0.04 + 0.96 * i / (nr - 1)) * math.sin(2 * math.pi * j / SEG)))
    apex = bm.verts.new((0, base + Hc, 0))
    for j in range(SEG):
        f = bm.faces.new((apex, top[0][j + 1], top[0][j]))
        f.loops[0][uvl].uv = cell_uv(cap_c, 0.5, 0.5)
        for loop, jj in zip(f.loops[1:], (j + 1, j)):
            loop[uvl].uv = cell_uv(cap_c, 0.5 + 0.02 * math.cos(2 * math.pi * jj / SEG), 0.5 + 0.02 * math.sin(2 * math.pi * jj / SEG))
    # Низ шляпки: от кромки внутрь к ножке
    rim_r = prof[-1][0]
    nu = 4
    uprof = [(rim_r + (rs * 1.15 - rim_r) * t, base + rim_y + (under_y - rim_y) * min(1, t * 2)) for t in np.linspace(0, 1, nu)]
    gill_c = idx * 3 + 1
    lathe(bm, uvl, uprof, lambda i, j: cell_uv(gill_c, 0.5 + 0.5 * (1 - 0.8 * i / (nu - 1)) * math.cos(2 * math.pi * j / SEG),
                                               0.5 + 0.5 * (1 - 0.8 * i / (nu - 1)) * math.sin(2 * math.pi * j / SEG)))
    # Ножка: от низа шляпки до земли (чуть уходит в землю), толще к низу
    ns = 7
    stem_top = base + under_y
    sprof = [(rs * (0.9 + 0.15 * t + 0.35 * t ** 3), stem_top - (stem_top + 0.01) * t) for t in np.linspace(0, 1, ns)]
    stem_c = idx * 3 + 2
    lathe(bm, uvl, sprof, lambda i, j: cell_uv(stem_c, j / SEG, 1 - i / (ns - 1)))
    me = bpy.data.meshes.new(f"m{idx}")
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(f"m{idx}", me)
    bpy.context.scene.collection.objects.link(ob)
    # Blender: Z вверх — у меня Y вверх в профиле; поворот X +90°, затем наклон гриба вокруг оси вперёд
    ob.rotation_euler = (math.radians(90), math.radians(tilt), 0)
    ob.location = (x, -z, 0)  # Blender: −Y — к камере концепта
    return ob


def noise(h, w, scale):
    g = rng.random((max(2, h // scale) + 2, max(2, w // scale) + 2))
    ys = np.linspace(0, g.shape[0] - 2, h)
    xs = np.linspace(0, g.shape[1] - 2, w)
    y0, x0 = ys.astype(int), xs.astype(int)
    fy, fx = (ys - y0)[:, None], (xs - x0)[None, :]
    a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; c = g[y0 + 1][:, x0]; d = g[y0 + 1][:, x0 + 1]
    return a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + c * (1 - fx) * fy + d * fx * fy


def paint():
    tex = np.ones((TEX, TEX, 3), np.float32) * np.array(STEM, np.float32)
    yy, xx = np.mgrid[0:CELL, 0:CELL].astype(np.float32)
    m = 0.03
    u = ((xx + 0.5) / CELL - m) / (1 - 2 * m)
    v = ((yy + 0.5) / CELL - m) / (1 - 2 * m)
    du, dv = u - 0.5, v - 0.5
    rr = np.sqrt(du * du + dv * dv) * 2          # 0 макушка … 1 кромка
    th = np.arctan2(dv, du)
    for idx, spec in enumerate(SHROOMS):
        color, spots = np.array(spec[8], np.float32), spec[9]
        # Шляпка: светлее к макушке и сверху-слева (свет концепта), мазки по кругу, крапины, тёмная кромка
        light = 1.12 - 0.32 * rr ** 1.6 + 0.08 * np.clip(-du - dv, -1, 1)
        strokes = 1 + 0.07 * (noise(CELL, CELL, 6) - 0.5) + 0.05 * np.sin(th * 7 + rr * 9 + noise(CELL, CELL, 12) * 4)
        cap = color[None, None] * (light * strokes)[..., None]
        for _ in range(spots):
            sr, sa = rng.uniform(0.2, 0.7), rng.uniform(0, 2 * math.pi)
            px, py = 0.5 + 0.5 * sr * math.cos(sa), 0.5 + 0.5 * sr * math.sin(sa)
            size = rng.uniform(0.03, 0.055)
            k = np.clip((size - np.sqrt((u - px) ** 2 + ((v - py) * 1.25) ** 2)) / 0.015, 0, 1)[..., None]
            cap = cap * (1 - k) + np.array(SPOT, np.float32) * k
        edge = np.clip((rr - 0.88) / 0.08, 0, 1)[..., None]
        cap = cap * (1 - edge * 0.75) + np.array(RIM, np.float32) * edge * 0.75
        # Низ: пластинки — тёмные лучи, темнее к ножке
        gills = np.array(GILLS, np.float32)[None, None] * (0.82 + 0.18 * rr)[..., None]
        gills *= (1 - 0.12 * (np.sin(th * 46) > 0.4))[..., None]
        # Ножка: v — высота (1 — под шляпкой), темнее у земли и в тени шляпки, вертикальные мазки
        shade = 0.88 + 0.12 * np.clip(v * 3, 0, 1) - 0.14 * np.clip((v - 0.85) / 0.15, 0, 1)
        stem = np.array(STEM, np.float32)[None, None] * (shade * (1 + 0.06 * (noise(CELL, CELL, 4).T - 0.5)))[..., None]
        for c, img in ((idx * 3, cap), (idx * 3 + 1, gills), (idx * 3 + 2, stem)):
            cx, cy = c % GRID, c // GRID
            tex[cy * CELL:(cy + 1) * CELL, cx * CELL:(cx + 1) * CELL] = img
    return np.clip(tex, 0, 1)


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
objs = [build(i, s) for i, s in enumerate(SHROOMS)]
bpy.ops.object.select_all(action="DESELECT")
for o in objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
obj.name = obj.data.name = NAME
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.object.shade_smooth()

tex = paint()
img = bpy.data.images.new(NAME + "_BaseColor", TEX, TEX, alpha=False)
img.pixels.foreach_set(np.concatenate([tex, np.ones((TEX, TEX, 1), np.float32)], -1).ravel())
tex_path = os.path.join(OUT_DIR, NAME + "_BaseColor.png")
img.filepath_raw = tex_path; img.file_format = "PNG"; img.save()
mat = bpy.data.materials.new(NAME); mat.use_nodes = True
tn = mat.node_tree.nodes.new("ShaderNodeTexImage"); tn.image = img
bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
mat.node_tree.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
obj.data.materials.append(mat)

bpy.ops.object.select_all(action="DESELECT"); obj.select_set(True)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT_DIR, NAME + ".fbx"), use_selection=True, object_types={"MESH"},
                         mesh_smooth_type="FACE", apply_scale_options="FBX_SCALE_ALL", path_mode="STRIP", bake_space_transform=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, NAME + ".blend"))

# Снимки: спереди (как концепт) и с игровой камеры (38°)
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "TEXTURE"; sh.background_type = "WORLD"
scene.world = scene.world or bpy.data.worlds.new("W"); scene.world.color = (0.75, 0.75, 0.75)
scene.render.resolution_x, scene.render.resolution_y = 600, 450
cd = bpy.data.cameras.new("C"); cd.type = "ORTHO"; cd.ortho_scale = 0.55
cam = bpy.data.objects.new("C", cd); scene.collection.objects.link(cam); scene.camera = cam
for name, yaw, pitch in (("front", 0, 12), ("game", 35, 38), ("back", 180, 15)):
    y, p = math.radians(yaw), math.radians(pitch)
    d = (math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p))
    cam.location = (d[0] * 2, d[1] * 2, 0.15 + d[2] * 2)
    cam.rotation_euler = (math.pi / 2 - p, 0, y)
    scene.render.filepath = os.path.join(OUT_DIR, f"check_{name}.png")
    bpy.ops.render.render(write_still=True)
print("TRIS", sum(len(p.vertices) - 2 for p in obj.data.polygons), "SIZE", tuple(round(v, 3) for v in obj.dimensions))
