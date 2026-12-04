"""Общие детали дара Земля (В5, В6): корень-трубка по кривой, светящаяся прожилка (цвет Земли — земляничный),
лист, цветок и ягода земляники. Используют root_bridge.py, root_bridge_hanging.py, earth_roots_grab.py.
Решение автора 2026-12-03: цвет Земли — земляничный (малиново-розовое свечение), концепт — Concepts/FX/earth/.
furn_lib и nat_parts_* не меняет — только пользуется.
"""
import math
import random

import bmesh
from mathutils import Vector

import furn_lib as L
import nat_parts_trees as T

# Цвета (sRGB). Кора корня — тёплая умбра концепта; прожилка — земляничная, светится.
ROOT = (0.56, 0.43, 0.31)
ROOT_DARK = (0.44, 0.33, 0.24)
GLOW = (1.00, 0.42, 0.62)
LEAF = (0.36, 0.52, 0.22)
PETAL = (0.95, 0.93, 0.86)
HEART = (0.93, 0.78, 0.30)
BERRY = (0.86, 0.20, 0.22)


def materials(prefix):
    """Материалы корней: [кора, тёмная кора, лист, лепесток, сердцевина, ягода] и отдельно свечение."""
    m = [L.material(f"{prefix}_Root", ROOT, tex="T_bark_stump.jpg", tex_mix=0.6),
         L.material(f"{prefix}_RootDark", ROOT_DARK, tex="T_bark_stump.jpg", tex_mix=0.6),
         L.material(f"{prefix}_Leaf", LEAF),
         L.material(f"{prefix}_Petal", PETAL, rough=0.7),
         L.material(f"{prefix}_Heart", HEART),
         L.material(f"{prefix}_Berry", BERRY, rough=0.5)]
    glow = L.material(f"{prefix}_Glow", GLOW, emission=GLOW)
    return m, glow


def path(ctrl, step=0.22):
    """Гладкая кривая через ctrl с шагом ~step м."""
    ctrl = [Vector(p) for p in ctrl]
    length = sum((ctrl[i + 1] - ctrl[i]).length for i in range(len(ctrl) - 1))
    return T.catmull(ctrl, max(4, int(length / step) + 1))


def root(bm, pts, r0, r1, seg=7, mi=0, seed=0, tip_pow=0.8, fat_end=0.0):
    """Корень вдоль pts: толщина r0 → r1 (кончик острее). fat_end — утолщение у начала (вход в землю)."""
    n = len(pts)
    radii = []
    for i in range(n):
        u = i / (n - 1)
        r = r0 + (r1 - r0) * u ** tip_pow
        r *= 1 + fat_end * max(0.0, 1 - u * 6)
        radii.append(r)
    T.rtube(bm, pts, radii, seg=seg, mi=mi, ridges=3, ridge_amp=0.10, twist=1.3, jitter=0.05, seed=seed,
            cap0=True, cap1=True, uv_scale=1.0)
    return radii


def vein(bm, pts, radii, side=Vector((0, 0, 1)), a=0.15, b=0.75, r=0.013, mi=0):
    """Светящаяся прожилка по поверхности корня (pts/radii — сам корень) на отрезке [a, b] его длины.
    side — с какой стороны (обычно вверх: прожилку видно с камеры)."""
    n = len(pts)
    i0, i1 = int(a * (n - 1)), max(int(a * (n - 1)) + 2, int(b * (n - 1)))
    i1 = min(i1, n - 1)
    out = []
    for i in range(i0, i1 + 1):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        s = (side - t * side.dot(t))
        s = s.normalized() if s.length > 1e-6 else Vector((0, 0, 1))
        out.append(pts[i] + s * (radii[i] * 0.98))
    if len(out) >= 2:
        T.rtube(bm, out, [r] * len(out), seg=5, mi=mi, cap0=True, cap1=True)


def leaf3(bm, at, up=Vector((0, 0, 1)), yaw=0.0, size=0.08, mi=2):
    """Лист земляники: три зубчатых округлых листочка веером (плоские комки)."""
    for k in (-1, 0, 1):
        a = yaw + k * 0.95
        d = Vector((math.cos(a), math.sin(a), 0.0))
        c = Vector(at) + d * size * 0.75 + Vector(up) * size * 0.12
        T.ellipsoid(bm, c, size * 0.62, size * 0.42, size * 0.12, yaw=a, tilt=-0.15, flat=0.2, nu=8, nv=4, mi=mi)


def flower(bm, at, size=0.045, mi_petal=3, mi_heart=4, yaw=0.0):
    """Цветок земляники: пять круглых белых лепестков и жёлтая серединка."""
    for k in range(5):
        a = yaw + k * 2 * math.pi / 5
        c = Vector(at) + Vector((math.cos(a), math.sin(a), 0)) * size * 0.55
        T.ellipsoid(bm, c, size * 0.42, size * 0.36, size * 0.10, yaw=a, flat=0.2, nu=7, nv=3, mi=mi_petal)
    L.add_blob(bm, (size * 0.42,) * 2 + (size * 0.25,), Vector(at) + Vector((0, 0, size * 0.08)), mi=mi_heart)


def berry(bm, at, size=0.04, mi=5):
    """Ягода земляники: капля остриём вниз."""
    L.add_blob(bm, (size, size, size * 1.25), Vector(at) - Vector((0, 0, size * 0.6)), mi=mi)


def deco(bm, rnd, spots, leaf=0.08, flower_p=0.45, berry_p=0.35):
    """Листья с цветками и ягодами в точках spots [(точка, «вверх»)]."""
    for at, up in spots:
        leaf3(bm, at, up, yaw=rnd.uniform(0, 2 * math.pi), size=leaf * rnd.uniform(0.85, 1.2))
        if rnd.random() < flower_p:
            flower(bm, Vector(at) + Vector((rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), leaf * 0.35)),
                   size=leaf * 0.55, yaw=rnd.uniform(0, 6.3))
        elif rnd.random() < berry_p:
            berry(bm, Vector(at) + Vector((rnd.uniform(-0.06, 0.06), rnd.uniform(-0.06, 0.06), -0.02)), size=leaf * 0.42)


def finish_bm(bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def rng(seed):
    return random.Random(seed)


def render_light(sc, target, dist, views, out_prefix, res=(900, 1100), height=0.35):
    """Предпросмотр на Workbench с отсечением задних граней (как beacon_cairn --light): в EEVEE оболочка
    контура-предпросмотра заливает тонкие корни чёрным. Подменяет L.render_views в скриптах Земли."""
    import bpy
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
    sh.background_color = (0.82, 0.86, 0.84)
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
