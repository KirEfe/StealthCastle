"""Леший «Дед в шкуре медведя» (02 В1, поднявшийся; решение автора 2026-12-04) — модель из генератора → игра.
Вход: Concepts/Characters/_source/Leshy/leshy_bearhood_gen_source.glb (автор прогнал leshy/gen_input через генератор).

    blender -b --factory-startup --python Tools/Blender/leshy_gen_build.py -- [--export]

Шаги:
1) исходник: 50 тыс. треуг., текстура 4096, лицом в −Y — так и остаётся (как Mixamo и героиня v2: в Unity лицом в +Z),
   меняется только рост P.height. Скелет UAL у старой модели смотрел в +Y (объект повёрнут на 180°) — поворот снят:
   с ним Unity строил эталон Humanoid «спиной вперёд», и любой клип сворачивал деда в ком (проверено 2026-12-04);
2) лёгкая сетка: склейка швов → упрощение до P.tris (симметрично по X) → новая развёртка → запекание цвета с исходника
   (только цвет, 06 §1: свет не рисуем) → Assets/Art/Characters/Leshy/Leshy_BaseColor.png;
3) маска свечения глаз (янтарные пиксели атласа) → Leshy_Emission.png: светятся только глаза деда (06 §5.4);
4) скелет — UAL из старой модели (ual_skeleton_src.fbx): имена костей те же, поэтому аватар Humanoid в Leshy.fbx.meta,
   Leshy.controller и клипы UAL работают без переделки. Суставы переставлены по пропорциям деда (таблица J);
   поза покоя — А-поза, как у листа и у героини v2;
5) веса — автоматические (тепловые) + правки: шкура на спине и рога — только корпус и голова (руки шкуру не тянут).
Превью: Concepts/Characters/leshy/blender_gen_*.png (покой и проверочная поза).
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = "C:/Unity_Projects/StealthCastle"
SRC = ROOT + "/Concepts/Characters/_source/Leshy/leshy_bearhood_gen_source.glb"
SKELETON_FBX = ROOT + "/Concepts/Characters/_source/Leshy/ual_skeleton_src.fbx"
EXPORT_DIR = ROOT + "/Assets/Art/Characters/Leshy"
CONCEPT_DIR = ROOT + "/Concepts/Characters/leshy"
BLEND = ROOT + "/Concepts/Characters/_source/Leshy/leshy_gen.blend"
EXPORT = "--export" in sys.argv

P = dict(
    height=1.70,      # до кончиков рогов, м (капюшон ≈ 1,45, ниже героини 1,8 — «ещё мал», 03 §5)
    src_height=1.112, # высота исходника генератора (для таблицы суставов J — в его единицах)
    merge=0.0005,     # склейка швов развёртки, м
    tris=12000,       # 07 §8: персонаж до 20 тыс.; с 15 м хватает 10–12
    tex=2048, margin=8, extrusion=0.012, ray=0.04,
    # маска глаз: янтарь/оранж, яркий и насыщенный (в атласе глаза — единственное такое место)
    eye_hue=(0.03, 0.13), eye_sat=0.55, eye_val=0.55,
)

# Суставы в единицах и осях ИСХОДНИКА (лицом в −Y, левая рука персонажа — +X). Сняты срезами сетки:
# плечо ≈ z 0,60, кисть до x 0,435 на z 0,38–0,47 (руки опущены ≈ на 37°), лапти до z 0,08, носок y −0,156.
J = {
    "pelvis": ((0, 0.0, 0.36), (0, 0.0, 0.42)),
    "spine_01": ((0, 0.0, 0.42), (0, 0.0, 0.48)),
    "spine_02": ((0, 0.0, 0.48), (0, 0.0, 0.55)),
    "spine_03": ((0, 0.0, 0.55), (0, 0.0, 0.62)),
    "neck_01": ((0, -0.01, 0.62), (0, -0.02, 0.70)),
    "Head": ((0, -0.02, 0.70), (0, -0.02, 0.88)),
    "clavicle_l": ((0.02, 0.0, 0.60), (0.16, -0.03, 0.61)),
    "upperarm_l": ((0.17, -0.04, 0.60), (0.285, -0.06, 0.515)),
    "lowerarm_l": ((0.285, -0.06, 0.515), (0.375, -0.08, 0.45)),
    "hand_l": ((0.375, -0.08, 0.45), (0.43, -0.09, 0.40)),
    "thigh_l": ((0.11, -0.01, 0.37), (0.12, -0.02, 0.21)),
    "calf_l": ((0.12, -0.02, 0.21), (0.122, 0.0, 0.075)),
    "foot_l": ((0.122, 0.0, 0.075), (0.122, -0.10, 0.02)),
    "ball_l": ((0.122, -0.10, 0.02), (0.122, -0.15, 0.02)),
    "ball_leaf_l": ((0.122, -0.15, 0.02), (0.122, -0.19, 0.02)),
}
for n in list(J):
    if n.endswith("_l"):
        (a, b) = J[n]
        J[n[:-2] + "_r"] = ((-a[0], a[1], a[2]), (-b[0], b[1], b[2]))
K = P["height"] / P["src_height"]


def to_world(s):
    """исходник → мир модели: только масштаб (оси те же: лицом в −Y, левая рука — +X)"""
    return Vector((s[0] * K, s[1] * K, s[2] * K))


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def load_skeleton():
    bpy.ops.import_scene.fbx(filepath=SKELETON_FBX)
    arm = None
    for o in list(bpy.data.objects):
        if o.type == 'ARMATURE':
            arm = o
        elif o.type != 'MESH' or o.name.startswith("Spirit"):
            bpy.data.objects.remove(o, do_unlink=True)
    arm.name = "Armature"
    arm.rotation_euler = (0, 0, 0)   # скелет лицом в −Y, как модель (см. шаг 1)
    bpy.context.view_layer.update()
    return arm


def load_source():
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=SRC)
    new = [o for o in bpy.data.objects if o.name not in before]
    hi = [o for o in new if o.type == "MESH"][0]
    for o in new:
        if o is not hi:
            bpy.data.objects.remove(o, do_unlink=True)
    hi.name = "Gen_High"
    mw = hi.matrix_world.copy()
    for v in hi.data.vertices:
        w = mw @ v.co
        v.co = to_world((w.x, w.y, w.z))
    hi.parent = None
    hi.matrix_world = Matrix.Identity(4)
    hi.data.update()
    return hi


def select_only(o):
    for x in bpy.context.view_layer.objects:
        x.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def make_low(hi):
    lo = hi.copy()
    lo.data = hi.data.copy()
    lo.name = lo.data.name = "Leshy_Body"
    bpy.context.scene.collection.objects.link(lo)
    bm = bmesh.new()
    bm.from_mesh(lo.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=P["merge"])
    bm.to_mesh(lo.data)
    bm.free()
    select_only(lo)
    cur = sum(len(p.vertices) - 2 for p in lo.data.polygons)
    d = lo.modifiers.new("dec", "DECIMATE")
    d.decimate_type = "COLLAPSE"
    d.ratio = min(1.0, P["tris"] / cur)
    d.use_symmetry = True
    d.symmetry_axis = "X"
    bpy.ops.object.modifier_apply(modifier="dec")
    for p in lo.data.polygons:
        p.use_smooth = True
    while lo.data.uv_layers:
        lo.data.uv_layers.remove(lo.data.uv_layers[0])
    lo.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004)
    bpy.ops.object.mode_set(mode="OBJECT")
    return lo


def bake_color(hi, lo):
    img = bpy.data.images.new("Leshy_BaseColor", P["tex"], P["tex"])
    mat = bpy.data.materials.new("Leshy_Body")
    mat.use_nodes = True
    nt = mat.node_tree
    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = img
    nt.nodes.active = tn
    lo.data.materials.clear()
    lo.data.materials.append(mat)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 4
    bk = sc.render.bake
    bk.use_selected_to_active = True
    bk.cage_extrusion = P["extrusion"]
    bk.max_ray_distance = P["ray"]
    bk.margin = P["margin"]
    bk.use_pass_direct = False
    bk.use_pass_indirect = False
    bk.use_pass_color = True
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    hi.select_set(True)
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})
    # маска глаз → эмиссия
    px = np.array(img.pixels[:], dtype=np.float32).reshape(-1, 4)
    rgb = px[:, :3]
    mx = rgb.max(1)
    mn = rgb.min(1)
    sat = np.where(mx > 1e-5, (mx - mn) / np.maximum(mx, 1e-5), 0)
    r, g, b = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    d = np.maximum(mx - mn, 1e-5)
    hue = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6.0
    eye = (hue > P["eye_hue"][0]) & (hue < P["eye_hue"][1]) & (sat > P["eye_sat"]) & (mx > P["eye_val"])
    em = np.zeros_like(px)
    em[:, 3] = 1.0
    em[eye, :3] = rgb[eye]
    emi = bpy.data.images.new("Leshy_Emission", P["tex"], P["tex"])
    emi.pixels[:] = em.ravel()
    print("EYE pixels", int(eye.sum()))
    return img, emi


def fit_skeleton(arm):
    select_only(arm)
    bpy.ops.object.mode_set(mode="EDIT")
    inv = arm.matrix_world.inverted()
    eb = arm.data.edit_bones
    # пальцы едут вместе с кистью: матрица «старая кисть → новая»
    old = {s: (eb["hand_" + s].matrix.copy(), eb["hand_" + s].length) for s in ("l", "r")}
    for n, (a, b) in J.items():
        e = eb[n]
        e.use_connect = False
        e.head = inv @ to_world(a)
        e.tail = inv @ to_world(b)
    for s in ("l", "r"):
        m0, l0 = old[s]
        h = eb["hand_" + s]
        sc = h.length / l0
        xf = h.matrix @ Matrix.Diagonal((sc, sc, sc, 1)) @ m0.inverted()
        for e in eb:
            if e.parent and e.name.endswith("_" + s) and any(e.name.startswith(f) for f in ("index", "middle", "ring", "pinky", "thumb")):
                e.use_connect = False
                hd, tl = xf @ e.head, xf @ e.tail
                e.head, e.tail = hd, tl
    bpy.ops.object.mode_set(mode="OBJECT")
    W = arm.matrix_world
    far = [(b.name, round((W @ b.tail_local).x, 2)) for b in arm.data.bones if abs((W @ b.tail_local).x) > 0.75]
    print("FIT far bones", far[:8])


def skin(arm, lo):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    lo.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    vg = lo.vertex_groups
    # правки: шкура на спине (сзади корпуса), рога и всё выше плеч — только корпус/шея/голова
    body = {"pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "Head"}
    W = lo.matrix_world
    back_y = 0.02 * K    # мир: лицом в −Y, спина — y больше этого (за осью корпуса)
    fixed = 0
    for v in lo.data.vertices:
        w = W @ v.co
        behind = w.y > back_y + 0.06 and abs(w.x) < 0.30 * K and w.z > 0.25 * K
        antler = w.z > 0.90 * K
        # всё выше плеч (капюшон, веточки на плечах) — без костей рук: в Unity рука опускается из А-позы
        # и тянула веточку правого плеча в серый «осколок» над рогом (2026-12-04)
        above = w.z > 0.68 * K
        if not (behind or antler or above):
            continue
        keep = [(vg[g.group].name, g.weight) for g in v.groups if vg[g.group].name in body and g.weight > 0]
        if not keep:
            # ближайшая кость корпуса по высоте
            z = w.z / K
            name = "Head" if z > 0.70 else "neck_01" if z > 0.62 else "spine_03" if z > 0.55 else "spine_02" if z > 0.48 else "spine_01" if z > 0.42 else "pelvis"
            keep = [(name, 1.0)]
        s = sum(x[1] for x in keep)
        for g in list(v.groups):
            vg[g.group].remove([v.index])
        for name, wt in keep:
            vg[name].add([v.index], wt / s, "REPLACE")
        fixed += 1
    print("SKIN fixed", fixed, "groups", len(vg))


def render(sc, out, views, pose=None, arm=None):
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.color_type = "TEXTURE"
    sc.render.resolution_x, sc.render.resolution_y = 700, 900
    w = sc.world or bpy.data.worlds.new("W")
    sc.world = w
    w.color = (0.55, 0.65, 0.66)
    sc.view_settings.view_transform = "Standard"
    cam = bpy.data.objects.get("PrevCam") or bpy.data.objects.new("PrevCam", bpy.data.cameras.new("PrevCam"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.2
    t = Vector((0, 0, 0.85))
    for i, ang in enumerate(views):
        r = math.radians(ang)
        cam.location = t + Vector((math.cos(r), math.sin(r), 0.35)) * 6
        cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f"{out}_{i}.png"
        bpy.ops.render.render(write_still=True)


def test_pose(arm, on):
    pb = arm.pose.bones
    for b in pb:
        b.rotation_mode = "XYZ"
        b.rotation_euler = (0, 0, 0)
    if on:
        pb["upperarm_l"].rotation_euler = (0, 0, math.radians(-50))
        pb["lowerarm_r"].rotation_euler = (math.radians(-60), 0, 0)
        pb["thigh_r"].rotation_euler = (math.radians(-45), 0, 0)
        pb["calf_r"].rotation_euler = (math.radians(60), 0, 0)
        pb["spine_02"].rotation_euler = (math.radians(15), 0, 0)
        pb["Head"].rotation_euler = (0, math.radians(25), 0)
    bpy.context.view_layer.update()


def export(arm, lo):
    for o in bpy.context.view_layer.objects:
        o.select_set(o in (arm, lo))
    bpy.context.view_layer.objects.active = arm
    path = EXPORT_DIR + "/Leshy.fbx"
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"},
                             use_mesh_modifiers=True, add_leaf_bones=False, bake_anim=False,
                             mesh_smooth_type="FACE", apply_scale_options="FBX_SCALE_ALL", path_mode='STRIP')
    return path


clear()
arm = load_skeleton()
hi = load_source()
lo = make_low(hi)
print("TRIS", sum(len(p.vertices) - 2 for p in lo.data.polygons))
img, emi = bake_color(hi, lo)
os.makedirs(EXPORT_DIR, exist_ok=True)
for im, name in ((img, "Leshy_BaseColor"), (emi, "Leshy_Emission")):
    im.filepath_raw = f"{EXPORT_DIR}/{name}.png"
    im.file_format = "PNG"
    im.save()
hi.hide_render = True
fit_skeleton(arm)
skin(arm, lo)
sc = bpy.context.scene
test_pose(arm, False)
render(sc, CONCEPT_DIR + "/blender_gen_rest", (-90, 0, 90, -45))
test_pose(arm, True)
render(sc, CONCEPT_DIR + "/blender_gen_pose", (-90, 0, 90, -45))
test_pose(arm, False)
if EXPORT:
    print("FBX", export(arm, lo))
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
