"""Рябина v2 («Осенняя ведьма», 06_ART §5.3) — игровая модель из сетки генератора 3D, фоновый Blender.

    blender -b --factory-startup --python Tools/Blender/rjabina_v2_build.py -- [--src high.glb] [--export] [--render <папка>]

Вход: `high.glb` генератора по `Concepts/Characters/rjabina_v2/gen_input` (Т-поза, 50 тыс. треуг., текстуры 2048).
Шаги:
 1. Импорт, сварка швов UV (генератор режет сетку на ~1200 кусков по швам — упрощение иначе рвёт их).
 2. Рост P.height, ноги на 0, лицом в −Y (в Unity +Z).
 3. Чистка: мелкие оторванные куски (веточка у уха) — по размеру острова; кончики пальцев в текстуре
    перекрашиваются цветом кожи (там тёмные пятна генератора).
 4. Поза покоя прямо в сетке (скелета нет, как у заглушки: призрак плывёт, шейдер Ghost3D качает его сам):
    рука поворачивается вниз вокруг плеча на P.arm_down, а висящее полотнище рукава остаётся висеть отвесно —
    точка крепления едет с рукой, смещение вниз от неё сохраняется. Между трубой рукава и полотнищем — плавный переход.
    Граница «тело / рукав» на каждой высоте ищется по разрыву в сечении (между юбкой и рукавом есть щель).
 5. Упрощение до P.tris (бюджет персонажа — до 20 тыс., 07_PIPELINE §8).
 6. Выгрузка: FBX + цвет (только базовый цвет: свет в текстуру не кладём, 06_ART §1), цвет вершин белый
    (шейдер Ghost3D умножает текстуру на цвет вершин).
Все настройки — в P.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

P = dict(
    src="Concepts/Characters/_source/Rjabina/rjabina_v2_gen_source.glb",  # исходник генератора (был high.glb в Загрузках); путь от корня проекта
    height=1.80,            # рост (м); героиня 1,67 — мать выше
    weld=1e-5,              # сварка швов UV (в долях роста)
    tiny_island=0.012,      # остров меньше этого (доля роста по большей стороне) после сварки — мусор
    stick_clamp=[(1.505, 1.565, 0.155)],  # веточки у ушей: (z от, z до, край волос |x|) в метрах при росте 1,80
    arm_down=50.0,          # на сколько градусов опустить руки из Т-позы
    shoulder=(0.125, 0.757),  # плечевой шарнир: |x| и z в долях роста
    shoulder_blend=0.025,   # ширина перехода «тело → рука» у плеча (доля роста)
    tube_z=(0.690, 0.718),  # ниже первого — полотнище висит отвесно, выше второго — жёстко с рукой (доли роста)
    sleeve_min_z=0.27,      # ниже рукавов нет — только юбка
    flap_push=0.015,        # полотнище чуть наружу от юбки (доля роста) — чтобы не входило в подол
    tris=18000,
    fingertip=0.035,        # кончики пальцев: последние столько (доля роста) от края руки перекрашиваются
    out_dir="C:/Unity_Projects/StealthCastle/Assets/Art/Characters/RjabinaGhost",
    out_name="Rjabina_v2",
)
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if "--src" in ARGS:
    P["src"] = ARGS[ARGS.index("--src") + 1]
EXPORT = "--export" in ARGS
RENDER = ARGS[ARGS.index("--render") + 1] if "--render" in ARGS else None


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def load():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=P["src"])
    ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    ob.name = P["out_name"]
    ob.data.name = P["out_name"]
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return ob


def normalize(ob):
    """Ноги на 0, центр по X/Y, рост P.height."""
    co = np.array([v.co[:] for v in ob.data.vertices])
    lo, hi = co.min(0), co.max(0)
    k = P["height"] / (hi[2] - lo[2])
    co = (co - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]) * k
    ob.data.vertices.foreach_set("co", co.ravel())
    ob.data.update()


def weld_and_clean(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    n0 = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=P["weld"] * P["height"])
    # острова
    bm.verts.ensure_lookup_table()
    seen, removed = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        comp, stack = [], [v]
        seen.add(v.index)
        while stack:
            a = stack.pop()
            comp.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index)
                    stack.append(b)
        ps = np.array([c.co[:] for c in comp])
        ext = (ps.max(0) - ps.min(0)).max()
        if ext < P["tiny_island"] * P["height"]:
            removed.append((len(comp), [round(x, 3) for x in ps.mean(0)]))
            bmesh.ops.delete(bm, geom=comp, context="VERTS")
    print("WELD", n0, "->", len(bm.verts), "removed islands:", len(removed), removed[:12])
    bm.to_mesh(ob.data)
    bm.free()
    flatten_sticks(ob)


def flatten_sticks(ob):
    """Веточки с ягодой торчат из волос вбок у ушей (сетка цельная — не отрезать): в их полосе высот
    вершины дальше края волос по |x| прижимаются к краю. Полоса и край — P.stick_clamp (найдены по сечениям)."""
    co = np.array([v.co[:] for v in ob.data.vertices])
    n = 0
    for z0, z1, xmax in P["stick_clamp"]:
        over = (co[:, 2] >= z0) & (co[:, 2] < z1) & (np.abs(co[:, 0]) > xmax)
        co[over, 0] = np.sign(co[over, 0]) * xmax
        n += int(over.sum())
    ob.data.vertices.foreach_set("co", co.ravel())
    ob.data.update()
    print("STICKS flattened verts", n)


def body_gap_table(co, H):
    """Для каждой высоты: |x|, где кончается тело (юбка) и начинается рукав. None — рукава на этой высоте нет."""
    table = {}
    zs = np.linspace(P["sleeve_min_z"], P["tube_z"][1], 60)
    for z in zs:
        band = co[np.abs(co[:, 2] / H - z) < 0.006]
        for side in (1, -1):
            xs = np.sort(band[:, 0][band[:, 0] * side > 0] * side) / H
            gap = None
            for a, b in zip(xs[:-1], xs[1:]):
                if b - a > 0.012 and 0.05 < a < 0.22:
                    gap = (a + b) / 2
                    break
            table[(round(z, 4), side)] = gap
    return zs, table


def pose_arms(ob):
    H = P["height"]
    co = np.array([v.co[:] for v in ob.data.vertices])
    zs, table = body_gap_table(co, H)
    sx, sz = P["shoulder"][0] * H, P["shoulder"][1] * H
    th = math.radians(P["arm_down"])
    z_lo, z_hi = P["tube_z"][0] * H, P["tube_z"][1] * H
    out = co.copy()
    moved = 0
    for i, (x, y, z) in enumerate(co):
        s = 1 if x > 0 else -1
        ax = abs(x)
        # принадлежность руке
        if z >= z_hi:
            w = smooth(sx - P["shoulder_blend"] * H, sx + P["shoulder_blend"] * H, ax)
        elif z < P["sleeve_min_z"] * H:
            w = 0.0
        else:
            zk = zs[np.argmin(np.abs(zs - z / H))]
            gap = table.get((round(zk, 4), s))
            w = 1.0 if (gap is not None and ax / H > gap) else 0.0
            if gap is None and ax > sx + P["shoulder_blend"] * H:
                w = 1.0
        if w <= 0:
            continue
        phi = -th * s * w

        def rot(px, pz):
            dx, dz = px - s * sx, pz - sz
            return (s * sx + dx * math.cos(phi) - dz * math.sin(phi), sz + dx * math.sin(phi) + dz * math.cos(phi))

        rx, rz = rot(x, z)
        # отвесное полотнище: точка крепления на линии z_lo едет с рукой, смещение вниз сохраняется
        ax_, az_ = rot(x, z_lo)
        hx, hz = ax_ + s * P["flap_push"] * H, az_ + (z - z_lo)
        b = smooth(z_lo, z_hi, z)
        out[i] = (b * rx + (1 - b) * hx, y, b * rz + (1 - b) * hz)
        moved += 1
    ob.data.vertices.foreach_set("co", out.ravel())
    ob.data.update()
    print("POSE moved", moved, "of", len(co))


def fix_fingertips(ob, co_tpose):
    """Тёмные пятна генератора на кончиках пальцев → цвет кожи (берётся с тыльной стороны кисти)."""
    mat = ob.data.materials[0]
    img = None
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            lk = n.inputs["Base Color"].links
            if lk and lk[0].from_node.type == "TEX_IMAGE":
                img = lk[0].from_node.image
    W, Hh = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(Hh, W, 4)
    H = P["height"]
    tip = co_tpose[:, 0].max()
    uv = ob.data.uv_layers.active.data
    # кожа: средний цвет кисти чуть ближе к запястью
    skin, tips = [], []
    for poly in ob.data.polygons:
        for li in poly.loop_indices:
            vi = ob.data.loops[li].vertex_index
            ax = abs(co_tpose[vi, 0])
            u, v = uv[li].uv
            p = (min(Hh - 1, int(v * Hh)), min(W - 1, int(u * W)))
            if tip - P["fingertip"] * H * 2.2 < ax < tip - P["fingertip"] * H * 1.2:
                skin.append(px[p][:3])
            elif ax > tip - P["fingertip"] * H:
                tips.append((poly.index, p))
    skin_col = np.median(np.array(skin), 0)
    # перекрашиваем треугольники кончиков в UV целиком
    painted = 0
    for poly in ob.data.polygons:
        lis = list(poly.loop_indices)
        if all(abs(co_tpose[ob.data.loops[li].vertex_index, 0]) > tip - P["fingertip"] * H for li in lis):
            us = np.array([uv[li].uv[:] for li in lis])
            x0, y0 = (us.min(0) * [W, Hh]).astype(int) - 2
            x1, y1 = (us.max(0) * [W, Hh]).astype(int) + 2
            reg = px[max(0, y0):y1, max(0, x0):x1]
            dark = reg[..., :3].mean(-1) < skin_col.mean() * 0.8
            reg[dark, :3] = skin_col
            painted += int(dark.sum())
    img.pixels[:] = px.ravel()
    print("FINGERTIPS skin", [round(float(c), 3) for c in skin_col], "pixels", painted)
    return img


def decimate(ob):
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    m = ob.modifiers.new("dec", "DECIMATE")
    m.ratio = min(1.0, P["tris"] / tris)
    m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=m.name)
    print("DECIMATE", tris, "->", sum(len(p.vertices) - 2 for p in ob.data.polygons))


def white_vertex_colors(ob):
    me = ob.data
    for a in list(me.color_attributes):
        me.color_attributes.remove(a)
    ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    ca.data.foreach_set("color", [1.0] * (len(ca.data) * 4))


def render(ob, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "FLAT"
    sc.display.shading.color_type = "TEXTURE"
    sc.render.resolution_x = sc.render.resolution_y = 1024
    sc.display.shading.background_type = "VIEWPORT"
    sc.display.shading.background_color = (1, 1, 1)
    sc.view_settings.view_transform = "Standard"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    cd = bpy.data.cameras.new("cam")
    cd.type = "ORTHO"
    cd.ortho_scale = P["height"] * 1.1
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    c = Vector((0, 0, P["height"] / 2))
    views = {"front": Vector((0, -1, 0)), "side": Vector((-1, 0, 0)), "back": Vector((0, 1, 0)),
             "game": Vector((0.55, -0.55, 0.62)).normalized()}
    for name, d in views.items():
        cam.location = c + d * 6
        cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(out_dir, f"v2_{name}.png")
        bpy.ops.render.render(write_still=True)
    print("RENDERED", out_dir)


def export(ob, img):
    os.makedirs(P["out_dir"], exist_ok=True)
    tex_path = os.path.join(P["out_dir"], P["out_name"] + "_BaseColor.png")
    img.filepath_raw = tex_path
    img.file_format = "PNG"
    img.save()
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    fbx = os.path.join(P["out_dir"], P["out_name"] + ".fbx")
    bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, apply_scale_options="FBX_SCALE_UNITS",
                             axis_forward="-Z", axis_up="Y", bake_space_transform=True,
                             mesh_smooth_type="FACE", colors_type="SRGB", add_leaf_bones=False,
                             path_mode="STRIP", embed_textures=False)
    print("EXPORTED", fbx, tex_path)


def main():
    ob = load()
    normalize(ob)
    weld_and_clean(ob)
    co_t = np.array([v.co[:] for v in ob.data.vertices])
    img = fix_fingertips(ob, co_t)
    pose_arms(ob)
    decimate(ob)
    white_vertex_colors(ob)
    co = np.array([v.co[:] for v in ob.data.vertices])
    print("DIMS", [round(float(x), 3) for x in co.max(0) - co.min(0)])
    if RENDER:
        render(ob, RENDER)
    if EXPORT:
        export(ob, img)


main()
