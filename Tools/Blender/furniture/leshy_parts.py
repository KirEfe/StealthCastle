"""Общие детали Лешего (В1): рога и сучья — одни и те же в груде v1 (архив: Concepts/_OldConcepts/leshy_v1/leshy_heap_v1.py) и в поднявшемся (Tools/Blender/leshy_risen.py).
Почему общие: игрок должен узнать в поднявшемся ту же груду — по рогам, торчащим из валежника.
Концепт — Concepts/Characters/leshy/leshy_concept.png (вариант B, выбор автора 2026-12-03)."""
import math
import random

from mathutils import Matrix, Vector

import altar_parts as A


def antler(bm, base, out, mi=0, scale=1.0, seed=0, r=0.045):
    """Ветвистый рог оленя: основной ствол дугой вверх-наружу + 3 отростка вверх.
    base — точка у черепа, out — направление «наружу» (вектор в плоскости XY), scale — длина.
    Возвращает вершины (для привязки к кости)."""
    rnd = random.Random(seed)
    out = Vector(out).normalized()
    up = Vector((0, 0, 1))
    pts = [Vector(base)]
    p = Vector(base)
    for k in range(5):   # дуга: сначала наружу, потом вверх и чуть назад
        d = (out * (0.16 - k * 0.02) + up * (0.035 + k * 0.025) + Vector((0, 0.012 * k, 0))) * scale
        p = p + d
        pts.append(p.copy())
    vs = A.add_tube(bm, pts, [r * scale, r * 0.9 * scale, r * 0.8 * scale, r * 0.68 * scale, r * 0.55 * scale, r * 0.4 * scale],
                    ring=7, mi=mi)
    for j, k in enumerate((1, 2, 3, 4)):  # отростки: длинные, веером вверх; ближний к черепу — вперёд (надглазный)
        a = pts[k]
        tip_len = (0.20 + 0.025 * k) * scale * rnd.uniform(0.9, 1.1)
        fwd = -0.45 if j == 0 else (0.15 if j % 2 else -0.15)
        d = (up + out * (0.12 - 0.08 * j) + Vector((0, fwd, 0))).normalized()   # отросток — вверх от ствола, ствол — вбок
        mid = a + d * tip_len * 0.5 + out * 0.025 * scale
        tip = a + d * tip_len + up * 0.02 * scale
        vs += A.add_tube(bm, [a, mid, tip], [r * 0.6 * scale, r * 0.42 * scale, r * 0.2 * scale], ring=6, mi=mi)
    return vs


def branch(bm, start, direction, length, r0, mi=0, seed=0, forks=2, ring=6):
    """Сухой сук: кривой ствол + forks коротких развилок. r0 — радиус у основания (кончик не тоньше 1 см:
    тоньше контур с камеры съест)."""
    rnd = random.Random(seed)
    d = Vector(direction).normalized()
    side = d.orthogonal().normalized()
    pts, radii = [], []
    n = 4
    for i in range(n + 1):
        t = i / n
        bend = side * math.sin(t * math.pi) * length * 0.08 * rnd.uniform(-1, 1)
        pts.append(Vector(start) + d * length * t + bend)
        radii.append(max(r0 * (1.0 - 0.7 * t), 0.011))
    vs = A.add_tube(bm, pts, radii, ring=ring, mi=mi)
    for f in range(forks):
        k = rnd.randint(1, n - 1)
        a = pts[k]
        rot = Matrix.Rotation(rnd.uniform(0.5, 0.9) * rnd.choice((-1, 1)), 3, side.cross(d))
        fd = (rot @ d).normalized()
        fl = length * rnd.uniform(0.25, 0.4)
        vs += A.add_tube(bm, [a, a + fd * fl * 0.5, a + fd * fl], [radii[k] * 0.7, radii[k] * 0.5, 0.011], ring=5, mi=mi)
    return vs


def render_light(sc, target, dist, views, out_prefix, res=(900, 1100), height=0.35):
    """Предпросмотр на Workbench (флаг --light), копия приёма из beacon_cairn.py: в EEVEE Blender 5.2 оболочка
    контура-предпросмотра закрывает модель целиком (рендер чёрный), а на Workbench работает отсечение задних граней."""
    import bpy
    import furn_lib as L
    col = sc.collection
    cam = bpy.data.objects.get("FL_Cam") or bpy.data.objects.new("FL_Cam", bpy.data.cameras.new("FL_Cam"))
    if cam.name not in col.objects:
        col.objects.link(cam)
    cam.data.lens = 50
    sc.camera = cam
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light, sh.color_type = 'STUDIO', 'MATERIAL'
    sh.show_cavity, sh.show_shadows, sh.background_type = True, True, 'VIEWPORT'
    sh.background_color = (0.55, 0.65, 0.66)
    sh.show_backface_culling = True
    ink = bpy.data.materials.get("FL_InkPreview")
    if ink:
        ink.diffuse_color = (0.02, 0.015, 0.02, 1)
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = 'Standard'
    paths = []
    for i, yaw in enumerate(views):
        r = math.radians(yaw)
        cam.location = Vector(target) + Vector((math.sin(r) * dist, -math.cos(r) * dist, dist * height))
        L.look_at(cam, target)
        sc.render.filepath = f"{out_prefix}_{i}.png"
        with bpy.context.temp_override(scene=sc):
            bpy.ops.render.render(write_still=True, scene=sc.name)
        paths.append(sc.render.filepath)
    return paths
