"""Чистка сгенерированного персонажа (Tripo / Meshy) до игровой модели на скелете UAL — фоновый Blender.

    blender -b --factory-startup --python Tools/Blender/clean_generated_character.py -- <вход.fbx|glb> <выход.blend> <выход.fbx> [треугольников] [базовый_цвет.png|-] [цепочек_плаща] [цепочек_юбки] [body|-] [цепочек_пелерины]

Шаги (время каждого — в отчёте):
 1. Импорт, лицом в +Y (как манекен UAL), ноги на 0, рост тела без шляпы 1,8 м (макушка — по профилю ширины:
    шея — самое узкое место между плечами и полями шляпы).
 2. Упрощение сетки до заданного числа треугольников (по умолчанию 15 000).
 3. Скелет манекена UAL (Mannequin_F.fbx) подгоняется под модель: высоты — кусочно по ориентирам (ноги, плечи,
    шея, макушка), руки — поворот и длина цепочки до кончиков пальцев модели.
 4. Автоматические веса (тепловые) — модель на этом скелете, анимации UAL подходят; юбка и плащ — по высоте.
    Если задано число цепочек плаща (6-й аргумент) — сгенерированный плащ заменяется новым (чистая сетка, свои кости).
    Если задано число цепочек юбки (7-й) — юбка генератора заменяется новой (чистая сетка-труба, цепочки по столбцам;
    в Unity её ведут бёдра и качает пружина). 9-й — цепочки пелерины (от воротника; ведут плечи, руки отталкивают).
    «body» (8-й) — веса не тепловые, а с тела манекена UAL, подогнанного под скелет модели (перенос с ближайшей
    поверхности); голова с волосами и шляпой — жёстко на Head, ремень и сумка — на тазе; бёдра манекена — под юбкой.
 5. Текстура: если задан базовый цвет (после Tools/Textures/fix_generated_texture.py) — подставляется в материал.
 6. Экспорт FBX (скелет + сетка, без анимаций) — для Unity.
Отчёт — строкой REPORT_JSON в выводе.
"""
import json
import os
import math
import sys
import time

import bmesh
import bpy
from mathutils import Matrix, Vector

MANNEQUIN = r"C:/Unity_Projects/StealthCastle/Assets/ThirdParty/Quaternius/UniversalAnimationLibrary/Mannequin_F.fbx"
BODY_HEIGHT = 1.8

args = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT_BLEND, OUT_FBX = args[0], args[1], args[2]
TARGET_TRIS = int(args[3]) if len(args) > 3 else 15000
CAPE_CHAINS = int(args[5]) if len(args) > 5 else 0  # Цепочки костей плаща (0 — без них); каждая — CAPE_BONES костей
CAPE_BONES = 3
SKIRT_CHAINS = int(args[6]) if len(args) > 6 else 0  # Цепочки костей юбки (0 — юбка на тазе и бёдрах)
SKIRT_BONES = 3
# Новая юбка: столбцов сетки (по кругу), строк, складок; пелерина — цепочек от воротника
SKIRT_COLUMNS, SKIRT_ROWS, SKIRT_FOLDS = 48, 14, 8
CAPELET_CHAINS = int(args[8]) if len(args) > 8 else 0
# «body» — веса с тела манекена UAL (подогнанного под скелет модели), голова и сумка — жёстко; бёдра манекена — под юбкой
BODY_MODE = len(args) > 7 and args[7] == "body"
# Новый плащ (вместо сгенерированного): охват спины ±°, сетка, складки, расширение к подолу (м)
CAPE_SPAN_DEG, CAPE_COLUMNS, CAPE_ROWS, CAPE_FOLDS, CAPE_FLARE = 96, 37, 22, 5.5, 0.09
BASECOLOR = args[4] if len(args) > 4 and args[4] != "-" else None  # "-" — оставить текстуру генератора

report = {"steps": {}}
t0 = time.time()


def step(name):
    global t0
    now = time.time()
    report["steps"][name] = round(now - t0, 1)
    t0 = now


bpy.ops.wm.read_homefile(use_empty=True)
if SRC.lower().endswith((".glb", ".gltf")):
    bpy.ops.import_scene.gltf(filepath=SRC)
else:
    bpy.ops.import_scene.fbx(filepath=SRC)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
for o in bpy.data.objects:
    if o.type != "MESH":
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
mesh = bpy.context.view_layer.objects.active
mesh.name = "Character"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
report["source_tris"] = sum(len(p.vertices) - 2 for p in mesh.data.polygons)

# --- 1. Направление и масштаб ---------------------------------------------------------------------------

def verts_world():
    return [mesh.matrix_world @ v.co for v in mesh.data.vertices]


# Генератор отдаёт лицом в −Y; манекен UAL смотрит в +Y → поворот на 180° вокруг Z
mesh.data.transform(Matrix.Rotation(math.pi, 4, "Z"))
pts = verts_world()
zmin = min(p.z for p in pts)
cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2
cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
mesh.data.transform(Matrix.Translation((-cx, -cy, -zmin)))


def width_profile(points, slices=200):
    top = max(p.z for p in points)
    prof = []
    for i in range(slices):
        z0, z1 = top * i / slices, top * (i + 1) / slices
        xs = [p.x for p in points if z0 <= p.z < z1]
        prof.append(((z0 + z1) / 2, (max(xs) - min(xs)) if xs else 0.0))
    return prof, top


pts = verts_world()
prof, top = width_profile(pts)
# Поля шляпы — самое широкое место в верхней трети; кисти рук — самое широкое ниже полей; шея — самое узкое между ними
upper = [(z, w) for z, w in prof if z > top * 0.6]
brim_z = max(upper, key=lambda zw: zw[1])[0]
arms = [(z, w) for z, w in prof if top * 0.45 < z < brim_z - top * 0.08]
arm_z = max(arms, key=lambda zw: zw[1])[0]
between = [(z, w) for z, w in prof if arm_z < z < brim_z - top * 0.02]
neck_z = min(between, key=lambda zw: zw[1])[0]
head_top = brim_z + (brim_z - neck_z) * 0.35
scale = BODY_HEIGHT / head_top
mesh.data.transform(Matrix.Scale(scale, 4))
report["landmarks_m"] = {k: round(v * scale, 3) for k, v in
                         {"top_with_hat": top, "brim": brim_z, "arm_line": arm_z, "neck": neck_z, "head_top": head_top}.items()}
step("1_orient_scale")

# --- 2. Упрощение ---------------------------------------------------------------------------------------

ratio = min(1.0, TARGET_TRIS / max(1, report["source_tris"]))
mod = mesh.modifiers.new("Decimate", "DECIMATE")
mod.ratio = ratio
mod.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier=mod.name)
report["tris"] = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
for p in mesh.data.polygons:
    p.use_smooth = True
step("2_decimate")

# --- 3. Скелет UAL под модель -------------------------------------------------------------------------

before = set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=MANNEQUIN)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o not in before)
body = None
for o in [o for o in bpy.data.objects if o not in before and o.type == "MESH"]:
    if BODY_MODE and body is None:
        body = o; body.name = "MannequinBody"; continue
    bpy.data.objects.remove(o, do_unlink=True)
arm.name = "Armature"
bpy.context.view_layer.objects.active = arm
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
if body:
    # Тело манекена — в мировые координаты (как скелет), без модификаторов: дальше его гнёт подгонка костей
    bpy.ops.object.select_all(action="DESELECT"); body.select_set(True); bpy.context.view_layer.objects.active = body
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for m_ in list(body.modifiers): body.modifiers.remove(m_)
    old_bones = {b.name: (b.matrix_local.copy(), b.length) for b in arm.data.bones}
    bpy.ops.object.select_all(action="DESELECT"); arm.select_set(True); bpy.context.view_layer.objects.active = arm

pts = verts_world()
M = {"foot": 0.0, "thigh": 0.932, "shoulder": 1.441, "neck": 1.488, "top": 1.808}  # Манекен (Blender, м)
neck_m = neck_z * scale
arm_m = arm_z * scale
# Самая широкая линия под шляпой — кончики пальцев (руки опущены), не плечи: плечи — от шеи, как у манекена
shoulder_m = neck_m - (M["neck"] - M["shoulder"]) * BODY_HEIGHT / M["top"]
G = {"foot": 0.0, "thigh": M["thigh"] / M["shoulder"] * shoulder_m, "shoulder": shoulder_m, "neck": neck_m, "top": BODY_HEIGHT}
keys = ["foot", "thigh", "shoulder", "neck", "top"]


def map_z(z):
    for a, b in zip(keys, keys[1:]):
        if z <= M[b] or b == "top":
            t = (z - M[a]) / (M[b] - M[a])
            return G[a] + t * (G[b] - G[a])
    return z


def chain(side):
    names = [f"clavicle_{side}", f"upperarm_{side}", f"lowerarm_{side}", f"hand_{side}"]
    names += [b.name for b in arm.data.bones if b.name.endswith("_" + side) and b.name.split("_")[0] in ("index", "middle", "ring", "pinky", "thumb")]
    return set(names)


left, right = chain("l"), chain("r")
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
fits = {}
# Исходные точки — снимком до правок: у соединённых костей сдвиг головы тянет хвост родителя, и при правке
# по месту часть костей сдвигалась бы дважды (кисть и пальцы выворачивало)
orig = {b.name: (b.head.copy(), b.tail.copy()) for b in eb}
# Сначала тело: высоты по ориентирам
for b in eb:
    if b.name in left or b.name in right:
        continue
    h, t = orig[b.name]
    b.head = Vector((h.x, h.y, map_z(h.z)))
    b.tail = Vector((t.x, t.y, map_z(t.z)))
# Руки: поворот и масштаб цепочки от плеча до кончика пальцев модели
for side, names, sign in (("l", left, -1.0), ("r", right, 1.0)):
    root = eb[f"upperarm_{side}"]
    clav = eb[f"clavicle_{side}"]
    old_root = orig[root.name][0]
    new_root = Vector((old_root.x, old_root.y, map_z(old_root.z)))
    tip_old = max((orig[n][1] for n in names), key=lambda v: sign * v.x)
    # Кончик руки модели: самая дальняя по X точка на своей стороне
    tip_new = max(pts, key=lambda p: sign * p.x)
    d_old = (tip_old - old_root)
    d_new = (tip_new - new_root)
    rot = d_old.rotation_difference(d_new).to_matrix()
    k = d_new.length / max(d_old.length, 1e-4)
    for n in names:
        if n.startswith("clavicle"):
            continue
        b = eb[n]
        h, t = orig[n]
        b.head = new_root + rot @ ((h - old_root) * k)
        b.tail = new_root + rot @ ((t - old_root) * k)
    h = orig[clav.name][0]
    clav.head = Vector((h.x, h.y, map_z(h.z)))
    clav.tail = new_root
    fits[side] = {"tip": [round(c, 3) for c in tip_new], "angle_deg": round(math.degrees(d_old.angle(d_new)), 1), "scale": round(k, 3)}
bpy.ops.object.mode_set(mode="OBJECT")
report["arms"] = fits
step("3_fit_skeleton")

if body:
    # --- 3б. Тело манекена — под подогнанный скелет: каждая вершина движется вместе со своими костями
    # (из старой позы покоя в новую, длина кости — растяжением вдоль неё)
    xf = {}
    for b in arm.data.bones:
        mo, lo = old_bones[b.name]
        S = Matrix.Diagonal((1.0, b.length / max(lo, 1e-6), 1.0, 1.0))
        xf[b.name] = b.matrix_local @ S @ mo.inverted()
    gidx = {g.index: g.name for g in body.vertex_groups}
    for v in body.data.vertices:
        acc = Vector((0.0, 0.0, 0.0)); tw = 0.0
        for g in v.groups:
            n = gidx[g.group]
            if n in xf and g.weight > 0:
                acc += (xf[n] @ v.co) * g.weight; tw += g.weight
        if tw > 0: v.co = acc / tw
    body.data.update()
    step("3b_body_fit")

# --- 4. Веса ----------------------------------------------------------------------------------------



def vertex_colors(res=512):
    """Цвет базовой текстуры в каждой вершине (по UV) — для разметки частей одежды"""
    import numpy as np
    img = None
    for m_ in mesh.data.materials:
        bsdf_ = m_ and m_.use_nodes and next((n for n in m_.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        ln = bsdf_ and next((l for l in m_.node_tree.links if l.to_socket == bsdf_.inputs["Base Color"]), None)
        if ln and ln.from_node.type == "TEX_IMAGE" and ln.from_node.image:
            img = ln.from_node.image.copy(); break
    img.scale(res, res)
    px_ = np.empty(res * res * 4, np.float32); img.pixels.foreach_get(px_); px_ = px_.reshape(res, res, 4)
    uvd = mesh.data.uv_layers.active.data
    cols, uvs = {}, {}
    for poly in mesh.data.polygons:
        for li in poly.loop_indices:
            vi = mesh.data.loops[li].vertex_index
            if vi in cols: continue
            u_, v_ = uvd[li].uv
            uvs[vi] = (u_, v_)
            cols[vi] = px_[min(res - 1, max(0, int(v_ % 1 * res))), min(res - 1, max(0, int(u_ % 1 * res))), :3]
    return cols, uvs


bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
if not body:
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
else:
    # Веса — с ближайшей точки поверхности тела манекена (веса манекена сделаны человеком: плечи, локти, колени)
    bpy.ops.object.select_all(action="DESELECT"); mesh.select_set(True); bpy.context.view_layer.objects.active = mesh
    dt = mesh.modifiers.new("Weights", "DATA_TRANSFER")
    dt.object = body
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"
    dt.layers_vgroup_select_src = "ALL"
    dt.layers_vgroup_select_dst = "NAME"
    bpy.ops.object.datalayout_transfer(modifier=dt.name)
    bpy.ops.object.modifier_apply(modifier=dt.name)
    mesh.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE")
    # Жёсткие части: голова (с волосами и шляпой) — кость Head; ремень и сумка — таз
    vcols, vuvs = vertex_colors()
    groups_ = {g.name: g for g in mesh.vertex_groups}
    def grp(n):
        return groups_.get(n) or groups_.setdefault(n, mesh.vertex_groups.new(name=n))
    gname_ = {g.index: g.name for g in mesh.vertex_groups}
    neck_world = neck_z * scale
    n_head = n_bag = 0
    for v in mesh.data.vertices:
        p = mesh.matrix_world @ v.co
        c = vcols.get(v.index)
        if c is None: continue
        share, target = 0.0, None
        hairish = c[0] > c[2] + 0.03 and c[0] >= c[1] - 0.01 and max(c) < 0.5
        if p.z > neck_world + 0.03 or (p.z > neck_world - 0.2 and abs(p.x) < 0.25 and hairish and p.y < 0.05):
            share, target = 1.0, "Head"
        elif p.z > neck_world - 0.03:
            share, target = (p.z - (neck_world - 0.03)) / 0.06, "Head"
        elif c[0] - c[2] > 0.2 and c[0] > c[1] > c[2] and 0.8 < p.z < 1.25 and abs(p.x) < 0.35:
            share, target = 1.0, "pelvis"
        if target is None: continue
        old = {gname_[g.group]: g.weight for g in v.groups}
        for g in list(v.groups): mesh.vertex_groups[g.group].remove([v.index])
        tot = {n: w * (1 - share) for n, w in old.items()}
        tot[target] = tot.get(target, 0) + share
        s_ = sum(tot.values()) or 1.0
        for n, w in tot.items():
            if w > 1e-4: grp(n).add([v.index], w / s_, "REPLACE")
        if target == "Head" and share >= 1: n_head += 1
        if target == "pelvis": n_bag += 1
    report["body_mode"] = {"head_rigid_verts": n_head, "belt_bag_verts": n_bag}
# --- 4б. Одежда: тепловые веса рвут юбку между ногами и тянут плащ за руками ---------------------------------
# Юбка и плащ (между подолом и талией) — за таз и спину по высоте, бёдра — лишь доля внизу (без разрыва);
# всё, что дальше от кости руки, чем толщина руки, — без влияния рук (плащ не уходит за рукой)
bw = {b.name: (arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local) for b in arm.data.bones}
waist_z = bw["spine_01"][0].z
pts = [p for p in verts_world() if abs(p.x) < 0.45]  # Без кистей рук — иначе «юбка» шириной в размах рук
prof, _ = width_profile(pts, 120)
below = [(z, w) for z, w in prof if 0.15 < z < waist_z]
skirt_w = max(w for z, w in below)
hem_z = max((z for z, w in below if w < 0.6 * skirt_w and z < waist_z - 0.1), default=0.4)
ARM_BONES = [n for n in bw if any(n.startswith(k) for k in ("upperarm", "lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb"))]


def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-8)))
    return (p - (a + ab * t)).length


knee_z = (bw["calf_l"][0].z + bw["calf_r"][0].z) / 2
chain_z = [("pelvis", bw["pelvis"][0].z), ("spine_01", waist_z), ("spine_02", bw["spine_02"][0].z), ("spine_03", bw["spine_03"][0].z)]
groups = {g.name: g for g in mesh.vertex_groups}


def group(name):
    # Без кэша: после объединения сеток (плащ, юбка) старые ссылки на группы перестают быть верными
    return mesh.vertex_groups.get(name) or mesh.vertex_groups.new(name=name)


fixed_skirt = fixed_arm = 0
for v in mesh.data.vertices:
    p = mesh.matrix_world @ v.co
    w = {}
    leg = min(seg_dist(p, *bw[n]) for n in ("thigh_l", "calf_l", "thigh_r", "calf_r"))
    is_leg = leg < 0.095 and p.z < knee_z  # Голень под юбкой — тепловые веса ног (выше колена ногу прячет юбка)
    if hem_z < p.z < waist_z and abs(p.x) < skirt_w * 0.5 + 0.05 and not is_leg:
        # Юбка и низ плаща
        for (b0, z0), (b1, z1) in zip(chain_z, chain_z[1:]):
            if p.z <= z0:
                w[b0] = w.get(b0, 0) + 1.0; break
            if z0 <= p.z <= z1:
                t = (p.z - z0) / (z1 - z0); w[b0] = w.get(b0, 0) + 1 - t; w[b1] = w.get(b1, 0) + t; break
        down = max(0.0, min(1.0, (waist_z - p.z) / max(waist_z - hem_z, 0.01))) * 0.45
        if down > 0:
            for k in w: w[k] *= 1 - down
            right = max(0.0, min(1.0, 0.5 + p.x / 0.16))
            w["thigh_r"] = w.get("thigh_r", 0) + down * right
            w["thigh_l"] = w.get("thigh_l", 0) + down * (1 - right)
        fixed_skirt += 1
    else:
        cur = {mesh.vertex_groups[g.group].name: g.weight for g in v.groups}
        arm_w = sum(cur.get(n, 0) for n in ARM_BONES)
        total_w = sum(cur.values()) or 1.0
        if arm_w > 0:
            # Рука — где руки больше половины влияния; ткань (плащ, пелерина) с частью руки — отвязать
            if arm_w / total_w < 0.5 and abs(p.x) < 0.45:
                # Ткань у руки, но не рука — к ключице и спине
                for n in ARM_BONES: cur.pop(n, None)
                side = "clavicle_r" if p.x > 0 else "clavicle_l"
                cur[side] = cur.get(side, 0) + arm_w * 0.4
                cur["spine_03"] = cur.get("spine_03", 0) + arm_w * 0.6
                fixed_arm += 1
                w = cur
    if w:
        total = sum(w.values()) or 1.0
        for g in list(v.groups):
            mesh.vertex_groups[g.group].remove([v.index])
        for name, val in w.items():
            if val > 1e-4: group(name).add([v.index], val / total, "REPLACE")
report["garment"] = {"waist_z": round(waist_z, 3), "hem_z": round(hem_z, 3), "skirt_width": round(skirt_w, 3), "skirt_verts": fixed_skirt, "cloth_off_arms": fixed_arm}
step("4b_garment_weights")

# --- 4в. Кости плаща -------------------------------------------------------------------------------------------
# Плащ — ткань цвета плаща (сине-зелёная: G и B выше R) за спиной, ниже лопаток и выше подола, не рука.
# Принадлежность к плащу (0..1) сглаживается по рёбрам сетки: пятна другого цвета внутри плаща (генератор рисует
# ремень прямо по плащу) становятся плащом, а переход к соседней ткани — мягким.
# Цепочки свисают от спины (родитель spine_03) веером; вес — между двумя соседними цепочками по углу и между
# костями по высоте. В Unity их раскачивает пружина (ClothSpring3D)
if CAPE_CHAINS > 0:
    import numpy as np
    img = None
    for m in mesh.data.materials:
        bsdf = m and m.use_nodes and next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        link = bsdf and next((l for l in m.node_tree.links if l.to_socket == bsdf.inputs["Base Color"]), None)
        if link and link.from_node.type == "TEX_IMAGE" and link.from_node.image:
            img = link.from_node.image.copy(); break
    img.scale(512, 512)
    px = np.empty(512 * 512 * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(512, 512, 4)
    uv = mesh.data.uv_layers.active.data
    vcol = {}
    for poly in mesh.data.polygons:
        for li in poly.loop_indices:
            vi = mesh.data.loops[li].vertex_index
            if vi in vcol: continue
            u, w_ = uv[li].uv
            vcol[vi] = px[min(511, max(0, int(w_ % 1 * 512))), min(511, max(0, int(u % 1 * 512))), :3]
    top_z = bw["spine_03"][0].z  # Корни цепочек — на уровне лопаток (выше — пелерина и спина)
    adj = {}
    for e in mesh.data.edges:
        a_, b_ = e.vertices
        adj.setdefault(a_, []).append(b_); adj.setdefault(b_, []).append(a_)
    world = {v.index: mesh.matrix_world @ v.co for v in mesh.data.vertices}
    member, fixed0, zone = {}, set(), set()
    for v in mesh.data.vertices:
        p = world[v.index]; c = vcol.get(v.index)
        if c is None or not (hem_z - 0.15 < p.z < top_z): continue
        teal = c[1] - c[0] > 0.015 and c[2] - c[0] > 0.015
        if p.y > 0.0 and p.z > waist_z: continue  # Пелерина на груди — не плащ
        if p.y > 0.12 and not teal: continue      # Перед юбки
        names = {mesh.vertex_groups[g.group].name: g.weight for g in v.groups}
        arm_w = sum(names.get(n, 0) for n in ARM_BONES) / (sum(names.values()) or 1.0)
        zone.add(v.index)
        leg = min(seg_dist(p, *bw[n]) for n in ("calf_l", "calf_r", "foot_l", "foot_r"))
        if (leg < 0.075 and p.z < knee_z + 0.05) or (arm_w > 0.6 and not teal):
            fixed0.add(v.index)  # Чулки и руки (рукав, кисть) — никогда не плащ
            member[v.index] = 0.0
        else:
            # Плащ, в том числе куски, куда «протекли» веса руки: в А-позе он рядом с рукой, но висит от плеч
            member[v.index] = 1.0 if teal else 0.0
    seeds = {vi for vi, m in member.items() if m == 1.0}
    for _ in range(8):  # Сглаживание: семена (явный цвет плаща) держат 1, чулки — 0, остальное — среднее соседей
        nxt = {}
        for vi in zone:
            if vi in seeds or vi in fixed0: nxt[vi] = member[vi]; continue
            nb = [member[n] for n in adj.get(vi, ()) if n in zone]
            nxt[vi] = (member[vi] + sum(nb)) / (1 + len(nb))
        member = nxt

    # --- 4в-1. Новый плащ вместо сгенерированного --------------------------------------------------------------
    # Сетка генератора у плаща толстая, сросшаяся с юбкой и чулками, в А-позе растопырена вслед за руками — тканью
    # её не сделать (симуляция мнёт и рвёт). Поэтому: старый плащ удаляется (дыры под ним закрываются), новый
    # строится чистой сеткой из четырёхугольников: висит от лопаток, огибает спину и юбку (по профилю тела
    # без плаща и рук, ниже самого широкого места — отвесно), расширяется к подолу, мягкие складки; краска —
    # гуашевая, цвет — средний цвет старого плаща. Цепочки костей лежат по столбцам сетки: веса точные
    core_vs = [vi for vi, m in member.items() if m > 0.5]
    zs = sorted(world[vi].z for vi in core_vs)
    z_hem = zs[int(len(zs) * 0.03)]
    z_top = top_z
    seed_cols = np.array([vcol[vi] for vi in seeds])
    cape_rgb = np.median(seed_cols, axis=0)

    # Профиль тела без плаща и рук: радиус по углу (0 — спина) и высоте
    span = math.radians(CAPE_SPAN_DEG)
    NA, DZ = 41, 0.03
    nz = int((z_top - z_hem) / DZ) + 2
    prof_r = [[0.0] * nz for _ in range(NA)]
    for v in mesh.data.vertices:
        if member.get(v.index, 0) > 0.55: continue  # Всё, что останется после удаления старого плаща (иначе проступит)
        p = world[v.index]
        if not (z_hem - 0.05 < p.z < z_top + 0.05): continue
        g = {mesh.vertex_groups[x.group].name: x.weight for x in v.groups}
        if sum(g.get(n, 0) for n in ARM_BONES) / (sum(g.values()) or 1) > 0.4: continue
        a = math.atan2(p.x, -p.y)
        if abs(a) > span + 0.2: continue
        ai = min(NA - 1, max(0, round((a + span) / (2 * span) * (NA - 1))))
        zi = min(nz - 1, max(0, int((z_top - p.z) / DZ)))
        prof_r[ai][zi] = max(prof_r[ai][zi], math.hypot(p.x, p.y))
    fallback = max(0.12, min(r for col in prof_r for r in col if r > 0))
    drape = []
    for ai in range(NA):
        col, run = [], 0.0
        for zi in range(nz):  # Сверху вниз: ткань висит отвесно ниже самого широкого места
            run = max(run, prof_r[ai][zi])
            col.append(run if run > 0 else fallback)
        drape.append(col)
    kern = [math.exp(-d * d / 8.0) for d in range(-4, 5)]
    drape = [[sum(drape[min(NA - 1, max(0, ai + d))][zi] * kern[d + 4] for d in range(-4, 5)) / sum(kern)
              for zi in range(nz)] for ai in range(NA)]  # Сглаживание по углу

    def drape_r(a, z):
        fa = (a + span) / (2 * span) * (NA - 1); fz = (z_top - z) / DZ
        a0 = min(NA - 2, max(0, int(fa))); z0 = min(nz - 2, max(0, int(fz)))
        ta = min(1, max(0, fa - a0)); tz = min(1, max(0, fz - z0))
        top = drape[a0][z0] * (1 - ta) + drape[a0 + 1][z0] * ta
        bot = drape[a0][z0 + 1] * (1 - ta) + drape[a0 + 1][z0 + 1] * ta
        return top * (1 - tz) + bot * tz

    NC, NR = CAPE_COLUMNS, CAPE_ROWS
    grid = []
    for r in range(NR):
        v_ = r / (NR - 1)
        row = []
        for c in range(NC):
            u_ = c / (NC - 1)
            a = -span + 2 * span * u_
            z = z_top + (z_hem - z_top) * v_ + 0.012 * math.sin(a * 9 + 1.3) * v_ ** 3  # Неровный подол
            fold = (0.5 + 0.5 * math.sin(CAPE_FOLDS * u_ * 2 * math.pi + 0.5)) * (0.004 + 0.03 * v_ ** 1.3)
            edge = abs(u_ - 0.5) * 2  # 0 — середина спины, 1 — край у руки: края не расходятся «крыльями»
            rad = drape_r(a, z) + 0.022 + CAPE_FLARE * v_ ** 1.5 * (1 - 0.7 * edge ** 2) + fold
            if r == 0: rad = drape_r(a, z) + 0.008  # Верх — под пелериной, прижат к спине
            row.append(Vector((math.sin(a) * rad, -math.cos(a) * rad, z)))
        grid.append(row)
    cme = bpy.data.meshes.new("Cape")
    cme.from_pydata([p for row in grid for p in row], [],
                    [(r * NC + c, r * NC + c + 1, (r + 1) * NC + c + 1, (r + 1) * NC + c) for r in range(NR - 1) for c in range(NC - 1)])
    cuv = cme.uv_layers.new(name="UVMap")
    for poly in cme.polygons:
        for li in poly.loop_indices:
            vi = cme.loops[li].vertex_index
            cuv.data[li].uv = ((vi % NC) / (NC - 1), 1 - (vi // NC) / (NR - 1))
    pc = cme.polygons[(NR // 2) * (NC - 1) + NC // 2]  # Нормали — наружу от оси тела
    if pc.normal.dot(Vector((pc.center.x, pc.center.y, 0))) < 0: cme.flip_normals()
    for poly in cme.polygons: poly.use_smooth = True
    cobj = bpy.data.objects.new("Cape", cme)
    bpy.context.scene.collection.objects.link(cobj)

    # Гуашевая краска плаща: цвет старого плаща, мазки вдоль ткани, свет на гребнях складок, темнее к подолу и под пелериной
    W_, H_ = 512, 1024
    rng = np.random.default_rng(7)

    def blur(a, sx, sy):
        for _ in range(3):
            if sx > 0:
                c_ = np.cumsum(np.pad(a, ((0, 0), (sx, sx)), mode="wrap"), 1)
                a = (c_[:, 2 * sx:] - c_[:, :-2 * sx]) / (2 * sx)
            if sy > 0:
                c_ = np.cumsum(np.pad(a, ((sy, sy), (0, 0)), mode="edge"), 0)
                a = (c_[2 * sy:] - c_[:-2 * sy]) / (2 * sy)
        return a
    uu = np.linspace(0, 1, W_)[None, :]
    vv = np.linspace(0, 1, H_)[:, None]  # 0 — подол (низ картинки), 1 — верх
    streak = blur(rng.standard_normal((H_, W_)), 3, 40); streak = streak[:H_, :W_]; streak /= streak.std() + 1e-6
    patch = blur(rng.standard_normal((H_, W_)), 40, 60); patch = patch[:H_, :W_]; patch /= patch.std() + 1e-6
    down = 1 - vv
    light = 1 + 0.16 * np.sin(CAPE_FOLDS * uu * 2 * np.pi + 0.5) * (0.3 + down)
    value = light * (0.82 + 0.18 * np.clip(vv * 4, 0, 1)) * (1 - 0.25 * down ** 2) * (1 + 0.05 * streak)
    value = value * np.where(vv < 0.025, 0.6, 1.0)  # Тёмная кромка подола
    rgb = np.clip(cape_rgb[None, None, :] * value[..., None] + np.stack([np.zeros_like(patch), 0.012 * patch, -0.012 * patch], -1), 0, 1)
    cimg = bpy.data.images.new("CapePaint", W_, H_, alpha=True)
    cimg.pixels.foreach_set(np.concatenate([rgb, np.ones((H_, W_, 1))], -1).astype(np.float32).ravel())
    cape_png = OUT_BLEND.rsplit(".", 1)[0] + "_cape.png"
    cimg.filepath_raw = cape_png; cimg.file_format = "PNG"; cimg.save()
    cmat = bpy.data.materials.new("Cape"); cmat.use_nodes = True
    ctex = cmat.node_tree.nodes.new("ShaderNodeTexImage"); ctex.image = cimg
    cbsdf = next(n for n in cmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    cmat.node_tree.links.new(ctex.outputs["Color"], cbsdf.inputs["Base Color"])
    cbsdf.inputs["Roughness"].default_value = 0.9
    cme.materials.append(cmat)

    # Кости: цепочки по столбцам сетки, суставы — по строкам
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    chain_cols = [round(i * (NC - 1) / (CAPE_CHAINS - 1)) for i in range(CAPE_CHAINS)]
    joint_rows = [round(k * (NR - 1) / CAPE_BONES) for k in range(CAPE_BONES + 1)]

    def inward(p):
        return p - Vector((p.x, p.y, 0)).normalized() * 0.01
    chains = []
    for ci, col in enumerate(chain_cols):
        parent = eb["spine_03"]; names = []
        for k in range(CAPE_BONES):
            b = eb.new(f"cape_{ci}_{k}")
            b.head, b.tail = inward(grid[joint_rows[k]][col]), inward(grid[joint_rows[k + 1]][col])
            b.parent = parent; b.use_connect = k > 0; parent = b; names.append(b.name)
        chains.append(names)
    bpy.ops.object.mode_set(mode="OBJECT")
    cgroups = {}

    def cg(n):
        return cgroups.get(n) or cgroups.setdefault(n, cobj.vertex_groups.new(name=n))
    for vi in range(NR * NC):
        r, c = divmod(vi, NC)
        f = c / (NC - 1) * (CAPE_CHAINS - 1); c0 = min(CAPE_CHAINS - 2, int(f)); fa = f - c0
        t = r / (NR - 1) * CAPE_BONES; k0 = min(CAPE_BONES - 1, int(t)); ft = t - k0
        bw_ = {k0: 1.0}
        if ft > 0.5 and k0 + 1 < CAPE_BONES: bw_ = {k0: 1.5 - ft, k0 + 1: ft - 0.5}
        elif ft < 0.5 and k0 > 0: bw_ = {k0: 0.5 + ft, k0 - 1: 0.5 - ft}
        top = max(0.0, 1 - t / 0.35)  # Верх — со спиной
        w = {"spine_03": top}
        for ci, cw in ((c0, 1 - fa), (c0 + 1, fa)):
            for k, kw in bw_.items():
                n = chains[ci][k]; w[n] = w.get(n, 0) + cw * kw * (1 - top)
        for n, x in w.items():
            if x > 1e-4: cg(n).add([vi], x, "REPLACE")
    sol = cobj.modifiers.new("Solidify", "SOLIDIFY"); sol.thickness = 0.012; sol.offset = -1.0; sol.use_rim = True
    bpy.ops.object.select_all(action="DESELECT")
    cobj.select_set(True); bpy.context.view_layer.objects.active = cobj
    bpy.ops.object.modifier_apply(modifier=sol.name)

    # Старый плащ — удалить; дыры под ним — закрыть цветом соседней ткани (UV точки края — на всю заплатку)
    bm = bmesh.new(); bm.from_mesh(mesh.data)
    # Выше пояса край старого плаща у плеч (наполовину «плащ») тоже убирается — иначе торчит лоскутами при взмахе рук
    dead = [f for f in bm.faces if sum(member.get(v.index, 0) for v in f.verts) / len(f.verts) > 0.55
            or (f.calc_center_median().z > waist_z and max(member.get(v.index, 0) for v in f.verts) > 0.25)]
    n_dead = len(dead)
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    # Обрезки старого плаща (мелкие оторванные куски у плеч и подола) — убрать: иначе висят «лоскутами»
    bm.verts.ensure_lookup_table()
    seen, scraps = set(), []
    for v in bm.verts:
        if v.index in seen: continue
        comp, st_ = [], [v]
        while st_:
            x = st_.pop()
            if x.index in seen: continue
            seen.add(x.index); comp.append(x)
            st_.extend(e.other_vert(x) for e in x.link_edges)
        if len(comp) < len(bm.verts) * 0.005 and any(member.get(x.index, 0) > 0.05 for x in comp):
            scraps.extend(comp)
    n_scraps = len(scraps)
    bmesh.ops.delete(bm, geom=scraps, context="VERTS")
    boundary = [e for e in bm.edges if e.is_boundary]
    filled = bmesh.ops.holes_fill(bm, edges=boundary, sides=0)["faces"]
    fill_set = set(filled)
    if filled:
        fill_set |= set(bmesh.ops.triangulate(bm, faces=filled)["faces"])
    uvl = bm.loops.layers.uv.active
    vert_uv = {}
    for f in bm.faces:
        if f in fill_set: continue
        for l in f.loops: vert_uv.setdefault(l.vert.index, l[uvl].uv.copy())
    mesh.data.materials.append(cmat)
    n_fill = 0
    for f in bm.faces:
        if f in fill_set:
            uv0 = next((vert_uv[v.index] for v in f.verts if v.index in vert_uv), None)
            if uv0 is None: continue
            n_fill += 1
            for l in f.loops: l[uvl].uv = uv0
    bm.to_mesh(mesh.data); bm.free()

    # Плащ — в одну сетку с телом (один скин в Unity, материалов два)
    cobj.data.materials.clear(); cobj.data.materials.append(cmat)
    bpy.ops.object.select_all(action="DESELECT")
    cobj.select_set(True); mesh.select_set(True)
    bpy.context.view_layer.objects.active = mesh
    bpy.ops.object.join()
    report["cape"] = {"old_faces_removed": n_dead, "scrap_verts_removed": n_scraps, "holes_filled_faces": n_fill, "grid": [NC, NR],
                      "chains": CAPE_CHAINS, "bones_per_chain": CAPE_BONES, "top_z": round(z_top, 3), "hem_z": round(z_hem, 3),
                      "color": [round(float(x), 3) for x in cape_rgb], "texture": cape_png}
    step("4c_cape_rebuild")

# --- 4г. Новая юбка (чистая сетка) и цепочки пелерины ---------------------------------------------------------------
# Юбка генератора — толстая оболочка без ног под ней; при приседе колено проходит насквозь. Поэтому, как с плащом:
# старая юбка (фиолетовая ткань между поясом и подолом) удаляется, новая строится сеткой-трубой по её профилю
# (ниже самого широкого места — отвесно), складки, гуашевая краска её цвета. Цепочки — по столбцам сетки; в Unity
# их корни ведут бёдра (ClothSpring3D, followBones), поэтому юбка ложится на поднятое колено, а не протыкается.
# Пелерина остаётся своей (капюшон, брошь), но получает цепочки от воротника к краю — их ведут плечевые кости
# частично, а руки отталкивают: в покое опущенная рука не утягивает пелерину внутрь


def gouache_texture(base_rgb, folds, path, w_=512, h_=1024, seed=7, darken_down=0.25, hem_band=0.025):
    """Гуашевая краска ткани: основной цвет, мазки вдоль ткани, свет на гребнях складок, темнее к низу, тёмная кромка"""
    import numpy as np
    rng = np.random.default_rng(seed)

    def blur(a, sx, sy):
        for _ in range(3):
            if sx > 0:
                c_ = np.cumsum(np.pad(a, ((0, 0), (sx, sx)), mode="wrap"), 1); a = (c_[:, 2 * sx:] - c_[:, :-2 * sx]) / (2 * sx)
            if sy > 0:
                c_ = np.cumsum(np.pad(a, ((sy, sy), (0, 0)), mode="edge"), 0); a = (c_[2 * sy:] - c_[:-2 * sy]) / (2 * sy)
        return a
    uu = np.linspace(0, 1, w_)[None, :]; vv = np.linspace(0, 1, h_)[:, None]
    streak = blur(rng.standard_normal((h_, w_)), 3, 40)[:h_, :w_]; streak /= streak.std() + 1e-6
    patch = blur(rng.standard_normal((h_, w_)), 40, 60)[:h_, :w_]; patch /= patch.std() + 1e-6
    down = 1 - vv
    light = 1 + 0.16 * np.sin(folds * uu * 2 * np.pi + 0.5) * (0.3 + down)
    value = light * (0.82 + 0.18 * np.clip(vv * 4, 0, 1)) * (1 - darken_down * down ** 2) * (1 + 0.05 * streak)
    value = value * np.where(vv < hem_band, 0.7, 1.0)
    rgb = np.clip(np.asarray(base_rgb)[None, None, :] * value[..., None] + np.stack([0.008 * patch, -0.006 * patch, 0.008 * patch], -1), 0, 1)
    img = bpy.data.images.new(os.path.basename(path), w_, h_, alpha=True)
    img.pixels.foreach_set(np.concatenate([rgb, np.ones((h_, w_, 1))], -1).astype(np.float32).ravel())
    img.filepath_raw = path; img.file_format = "PNG"; img.save()
    mat = bpy.data.materials.new(os.path.splitext(os.path.basename(path))[0]); mat.use_nodes = True
    tn = mat.node_tree.nodes.new("ShaderNodeTexImage"); tn.image = img
    bs = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    mat.node_tree.links.new(tn.outputs["Color"], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.9
    return mat


if SKIRT_CHAINS > 0:
    import numpy as np
    vcols, vuvs = vertex_colors()
    world = {v.index: mesh.matrix_world @ v.co for v in mesh.data.vertices}
    gname = {g.index: g.name for g in mesh.vertex_groups}
    cx, cy = bw["pelvis"][0].x, bw["pelvis"][0].y
    s_top = waist_z

    def purple(c):
        return c[0] - c[1] > 0.015 and c[2] - c[1] > -0.02

    skirt_vs = set()
    for v in mesh.data.vertices:
        p = world[v.index]; c = vcols.get(v.index)
        if c is None or not (hem_z - 0.12 < p.z < s_top + 0.03): continue
        names_ = {gname[g.group]: g.weight for g in v.groups}
        if any(n.startswith("cape_") for n in names_): continue
        # Кисти и предплечья в А-позе висят у пояса — не юбка (иначе юбка вверху раздувается «бочкой»)
        if sum(w for n, w in names_.items() if n in ARM_BONES) / (sum(names_.values()) or 1) > 0.3: continue
        if purple(c): skirt_vs.add(v.index)
    zs_ = sorted(world[i].z for i in skirt_vs)
    s_hem = max(zs_[int(len(zs_) * 0.01)], hem_z - 0.03)  # Подол — как у исходной юбки (изнанка генератора свисает ниже)
    NA, DZ = 48, 0.03
    nz = int((s_top - s_hem) / DZ) + 2
    bins = [[[] for _ in range(nz)] for _ in range(NA)]
    for i in skirt_vs:
        p = world[i]
        a = math.atan2(p.x - cx, -(p.y - cy)) % (2 * math.pi)
        ai = int(a / (2 * math.pi) * NA) % NA
        zi = min(nz - 1, max(0, int((s_top - p.z) / DZ)))
        bins[ai][zi].append(math.hypot(p.x - cx, p.y - cy))
    # 90-й процент радиуса в ячейке — одиночные выбросы (складки, обрезки) не раздувают юбку
    prof = [[(sorted(b_)[int(len(b_) * 0.9)] if b_ else 0.0) for b_ in col] for col in bins]
    fb = min(r for col in prof for r in col if r > 0)
    drape = []
    for ai in range(NA):
        col, run = [], 0.0
        for zi in range(nz):
            run = max(run, prof[ai][zi]); col.append(run if run > 0 else fb)
        drape.append(col)
    kern = [math.exp(-d * d / 6.0) for d in range(-3, 4)]
    drape = [[sum(drape[(ai + d) % NA][zi] * kern[d + 3] for d in range(-3, 4)) / sum(kern) for zi in range(nz)] for ai in range(NA)]

    def drape_r(a, z):
        fa = (a % (2 * math.pi)) / (2 * math.pi) * NA; fz = (s_top - z) / DZ
        a0 = int(fa) % NA; a1 = (a0 + 1) % NA; ta = fa - int(fa)
        z0 = min(nz - 2, max(0, int(fz))); tz = min(1, max(0, fz - z0))
        top = drape[a0][z0] * (1 - ta) + drape[a1][z0] * ta
        bot = drape[a0][z0 + 1] * (1 - ta) + drape[a1][z0 + 1] * ta
        return top * (1 - tz) + bot * tz

    NC, NR = SKIRT_COLUMNS, SKIRT_ROWS
    grid = []
    for r in range(NR):
        v_ = r / (NR - 1); row = []
        for c in range(NC + 1):  # Последний столбец = первый (шов развёртки)
            u_ = c / NC; a = u_ * 2 * math.pi
            z = s_top + (s_hem - s_top) * v_ + 0.01 * math.sin(a * 7 + 0.7) * v_ ** 3
            fold = (0.5 + 0.5 * math.sin(SKIRT_FOLDS * a + 0.3)) * (0.003 + 0.02 * v_ ** 1.3)
            rad = drape_r(a, z) + 0.012 + fold
            if r == 0: rad = drape_r(a, z) + 0.004
            row.append(Vector((cx + math.sin(a) * rad, cy - math.cos(a) * rad, z)))
        grid.append(row)
    W = NC + 1
    sme = bpy.data.meshes.new("Skirt")
    sme.from_pydata([p for row in grid for p in row], [],
                    [(r * W + c, r * W + c + 1, (r + 1) * W + c + 1, (r + 1) * W + c) for r in range(NR - 1) for c in range(NC)])
    suv = sme.uv_layers.new(name="UVMap")
    for poly in sme.polygons:
        for li in poly.loop_indices:
            vi = sme.loops[li].vertex_index
            suv.data[li].uv = ((vi % W) / NC, 1 - (vi // W) / (NR - 1))
    pc = sme.polygons[(NR // 2) * NC]
    if pc.normal.dot(Vector((pc.center.x - cx, pc.center.y - cy, 0))) < 0: sme.flip_normals()
    for poly in sme.polygons: poly.use_smooth = True
    sobj = bpy.data.objects.new("Skirt", sme); bpy.context.scene.collection.objects.link(sobj)
    sc_ = np.array([vcols[i] for i in skirt_vs]); lum_ = sc_ @ np.array([0.2126, 0.7152, 0.0722])
    skirt_rgb = np.median(sc_[lum_ >= np.percentile(lum_, 80)], axis=0)  # Освещённая ткань, не тени
    # Юбке — без сильного затемнения к подолу (иначе низ читается подвёрнутым, «тыквой»)
    smat = gouache_texture(skirt_rgb, SKIRT_FOLDS, OUT_BLEND.rsplit(".", 1)[0] + "_skirt.png", 1024, 512, seed=11,
                           darken_down=0.06, hem_band=0.012)
    sme.materials.append(smat)

    # Кости юбки: цепочки по столбцам, суставы по строкам, родитель — таз
    bpy.ops.object.select_all(action="DESELECT"); arm.select_set(True); bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    joint_rows = [round(k * (NR - 1) / SKIRT_BONES) for k in range(SKIRT_BONES + 1)]
    skirt_chains = []
    for ci in range(SKIRT_CHAINS):
        col = round(ci * NC / SKIRT_CHAINS)
        parent = eb["pelvis"]; names = []
        for k in range(SKIRT_BONES):
            def inw(p_):
                d_ = Vector((p_.x - cx, p_.y - cy, 0)); return p_ - d_.normalized() * 0.01
            b = eb.new(f"skirt_{ci}_{k}"); b.head, b.tail = inw(grid[joint_rows[k]][col]), inw(grid[joint_rows[k + 1]][col])
            b.parent = parent; b.use_connect = k > 0; parent = b; names.append(b.name)
        skirt_chains.append(names)
    bpy.ops.object.mode_set(mode="OBJECT")
    sg = {}

    def sgrp(n):
        return sg.get(n) or sg.setdefault(n, sobj.vertex_groups.new(name=n))
    for vi in range(NR * W):
        r, c = divmod(vi, W)
        f = (c % NC) / NC * SKIRT_CHAINS; c0 = int(f) % SKIRT_CHAINS; c1 = (c0 + 1) % SKIRT_CHAINS; fa = f - int(f)
        t = r / (NR - 1) * SKIRT_BONES; k0 = min(SKIRT_BONES - 1, int(t)); ft = t - k0
        bw_ = {k0: 1.0}
        if ft > 0.5 and k0 + 1 < SKIRT_BONES: bw_ = {k0: 1.5 - ft, k0 + 1: ft - 0.5}
        elif ft < 0.5 and k0 > 0: bw_ = {k0: 0.5 + ft, k0 - 1: 0.5 - ft}
        top = max(0.0, 1 - t / 0.3)
        w = {"pelvis": top}
        for ci, cw in ((c0, 1 - fa), (c1, fa)):
            for k, kw in bw_.items():
                n = skirt_chains[ci][k]; w[n] = w.get(n, 0) + cw * kw * (1 - top)
        for n, x in w.items():
            if x > 1e-4: sgrp(n).add([vi], x, "REPLACE")
    # Без толщины: у кромки толщина сглаживается вместе с нижним рядом, и низ юбки читается подвёрнутым («тыква»).
    # Изнанка — двусторонним материалом в Unity (Render Face: Both)

    # Старая юбка — удалить (грани, где ≥ 2 вершины — фиолетовая ткань юбки); обрезки и дыры — как у плаща
    bm = bmesh.new(); bm.from_mesh(mesh.data); bm.verts.ensure_lookup_table()
    dead = [f for f in bm.faces if sum(1 for v in f.verts if v.index in skirt_vs) >= 2]
    n_dead = len(dead)
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    bm.verts.ensure_lookup_table()
    seen, scraps = set(), []
    for v in bm.verts:
        if v.index in seen: continue
        comp, st_ = [], [v]
        while st_:
            x = st_.pop()
            if x.index in seen: continue
            seen.add(x.index); comp.append(x); st_.extend(e.other_vert(x) for e in x.link_edges)
        if len(comp) < len(bm.verts) * 0.005: scraps.extend(comp)
    bmesh.ops.delete(bm, geom=scraps, context="VERTS")
    filled = bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)["faces"]
    fill_set = set(filled)
    if filled: fill_set |= set(bmesh.ops.triangulate(bm, faces=filled)["faces"])
    uvl = bm.loops.layers.uv.active
    vert_uv = {}
    for f in bm.faces:
        if f in fill_set: continue
        for l in f.loops: vert_uv.setdefault(l.vert.index, l[uvl].uv.copy())
    for f in fill_set:
        if not f.is_valid: continue
        uv0 = next((vert_uv[v.index] for v in f.verts if v.index in vert_uv), None)
        if uv0 is None: continue
        f.material_index = 0
        for l in f.loops: l[uvl].uv = uv0
    bm.to_mesh(mesh.data); bm.free()
    bpy.ops.object.select_all(action="DESELECT"); sobj.select_set(True); mesh.select_set(True)
    bpy.context.view_layer.objects.active = mesh
    bpy.ops.object.join()
    report["skirt"] = {"old_faces_removed": n_dead, "scraps": len(scraps), "grid": [NC, NR], "chains": SKIRT_CHAINS,
                       "bones_per_chain": SKIRT_BONES, "top_z": round(s_top, 3), "hem_z": round(s_hem, 3),
                       "color": [round(float(x), 3) for x in skirt_rgb]}
    step("4d_skirt_rebuild")

if CAPELET_CHAINS > 0:
    # Пелерина: сине-зелёная ткань между низом пелерины и шеей, не голова (жёсткая), не плащ, не юбка
    vcols, vuvs = vertex_colors()
    world = {v.index: mesh.matrix_world @ v.co for v in mesh.data.vertices}
    gname = {g.index: g.name for g in mesh.vertex_groups}
    neck_w = neck_z * scale
    nx, ny = bw["spine_03"][0].x, bw["spine_03"][0].y
    N0 = Vector((nx, ny, neck_w))
    cap = []
    for v in mesh.data.vertices:
        p = world[v.index]; c = vcols.get(v.index)
        if c is None or not (waist_z + 0.05 < p.z < neck_w + 0.03): continue
        names = {gname[g.group]: g.weight for g in v.groups}
        if names.get("Head", 0) > 0.5 or any(n.startswith(("cape_", "skirt_")) for n in names): continue
        if not (c[1] - c[0] > 0.015 and c[2] - c[0] > 0.015): continue
        d = (p - N0).length
        cap.append((v.index, p, math.atan2(p.x - nx, -(p.y - ny)) % (2 * math.pi), d))
    step_a = 2 * math.pi / CAPELET_CHAINS
    bpy.ops.object.select_all(action="DESELECT"); arm.select_set(True); bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    cap_chains, cap_range = [], []
    for ci in range(CAPELET_CHAINS):
        ca = ci * step_a
        sec = [(p, d) for _, p, a, d in cap if min(abs(a - ca), 2 * math.pi - abs(a - ca)) < step_a * 0.6]
        if len(sec) < 6: sec = [(p, d) for _, p, a, d in cap]
        sec.sort(key=lambda x: x[1])
        d0, d1 = sec[int(len(sec) * 0.05)][1], sec[int(len(sec) * 0.97)][1]

        def at(dd):
            band = [p for p, d in sec if abs(d - dd) < 0.03] or [sec[len(sec) // 2][0]]
            return sum(band, Vector()) / len(band)
        joints = [at(d0), at((d0 + d1) / 2), at(d1)]
        parent = eb["spine_03"]; names = []
        for k in range(2):
            b = eb.new(f"capelet_{ci}_{k}"); b.head, b.tail = joints[k], joints[k + 1]
            if (b.tail - b.head).length < 0.02: b.tail = b.head + Vector((0, 0, -0.03))
            b.parent = parent; b.use_connect = k > 0; parent = b; names.append(b.name)
        cap_chains.append(names); cap_range.append((d0, d1))
    bpy.ops.object.mode_set(mode="OBJECT")
    for vi, p, a, d in cap:
        v = mesh.data.vertices[vi]
        f = a / step_a; c0 = int(f) % CAPELET_CHAINS; c1 = (c0 + 1) % CAPELET_CHAINS; fa = f - int(f)
        d0 = cap_range[c0][0] * (1 - fa) + cap_range[c1][0] * fa; d1 = cap_range[c0][1] * (1 - fa) + cap_range[c1][1] * fa
        t = max(0.0, min(0.999, (d - d0) / max(d1 - d0, 0.01))) * 2
        k0 = min(1, int(t)); ft = t - k0
        bw_ = {k0: 1.0}
        if k0 == 0 and ft > 0.5: bw_ = {0: 1.5 - ft, 1: ft - 0.5}
        elif k0 == 1 and ft < 0.5: bw_ = {1: 0.5 + ft, 0: 0.5 - ft}
        new = {}
        for ci, cw in ((c0, 1 - fa), (c1, fa)):
            for k, kw in bw_.items():
                n = cap_chains[ci][k]; new[n] = new.get(n, 0) + cw * kw
        blend = min(1.0, t / 0.5)  # У воротника — со спиной и шеей (прежние веса)
        old = {gname[g.group]: g.weight for g in v.groups}
        for g in list(v.groups): mesh.vertex_groups[g.group].remove([vi])
        tot = {n: w * (1 - blend) for n, w in old.items()}
        for n, w in new.items(): tot[n] = tot.get(n, 0) + w * blend
        s_ = sum(tot.values()) or 1.0
        for n, w in tot.items():
            if w > 1e-4: group(n).add([vi], w / s_, "REPLACE")
    report["capelet"] = {"verts": len(cap), "chains": CAPELET_CHAINS}
    step("4d_capelet_bones")

if body:
    # --- 4д. Бёдра манекена — под юбку: когда юбка взлетает, под ней ноги, а не пустота (у генератора ног под
    # юбкой нет). Только бёдра выше колена, чуть внутрь (не протыкают чулки), цвет — чулок модели (UV точки чулка)
    vcols, vuvs = vertex_colors()
    calf = [bw["calf_l"], bw["calf_r"]]
    st = [vi for vi, c in vcols.items()
          if knee_z - 0.22 < (mesh.matrix_world @ mesh.data.vertices[vi].co).z < knee_z - 0.06
          and min(seg_dist(mesh.matrix_world @ mesh.data.vertices[vi].co, *b_) for b_ in calf) < 0.07]
    st.sort(key=lambda vi: float(sum(vcols[vi])))
    stocking_uv = vuvs[st[len(st) // 2]] if st else (0.5, 0.5)
    bgi = {g.index: g.name for g in body.vertex_groups}
    bm = bmesh.new(); bm.from_mesh(body.data); bm.verts.ensure_lookup_table()
    dl = bm.verts.layers.deform.active
    kill = []
    for v in bm.verts:
        d = v[dl]
        top_g = max(d.items(), key=lambda kv: kv[1])[0] if d else None
        if top_g is None or bgi[top_g] not in ("thigh_l", "thigh_r") or not (knee_z - 0.02 < v.co.z < waist_z - 0.05):
            kill.append(v)
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    bm.normal_update()
    for v in bm.verts: v.co -= v.normal * 0.006
    uvl = bm.loops.layers.uv.active
    for f in bm.faces:
        for l in f.loops: l[uvl].uv = stocking_uv
    bm.to_mesh(body.data); bm.free()
    n_thigh = len(body.data.vertices)
    body.data.materials.clear(); body.data.materials.append(mesh.data.materials[0])
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True); mesh.select_set(True); bpy.context.view_layer.objects.active = mesh
    bpy.ops.object.join()
    report["body_mode"]["thigh_verts_added"] = n_thigh
    step("4e_body_thighs")

# Страховка: вершина без весов берёт их у соседей по рёбрам (иначе в игре она стоит на месте и тянет сетку)
nb_ = {}
for e in mesh.data.edges:
    a_, b_ = e.vertices; nb_.setdefault(a_, []).append(b_); nb_.setdefault(b_, []).append(a_)
gl_ = {g.index: g.name for g in mesh.vertex_groups}
fixed_unw = 0
for _ in range(10):
    empty = [v.index for v in mesh.data.vertices if not v.groups]
    if not empty: break
    for vi in empty:
        acc = {}
        for n in nb_.get(vi, ()):
            for g in mesh.data.vertices[n].groups: acc[gl_[g.group]] = acc.get(gl_[g.group], 0) + g.weight
        if acc:
            s_ = sum(acc.values())
            for n, w in acc.items(): group(n).add([vi], w / s_, "REPLACE")
            fixed_unw += 1
left_ = [v.index for v in mesh.data.vertices if not v.groups]
if left_:  # Без соседей с весами (отдельные островки) — веса ближайшей по расстоянию вершины
    from mathutils import kdtree
    kd = kdtree.KDTree(len(mesh.data.vertices))
    for v in mesh.data.vertices:
        if v.groups: kd.insert(v.co, v.index)
    kd.balance()
    for vi in left_:
        _, src, _ = kd.find(mesh.data.vertices[vi].co)
        for g in mesh.data.vertices[src].groups: group(gl_[g.group]).add([vi], g.weight, "REPLACE")
        fixed_unw += 1
report["unweighted_fixed"] = fixed_unw
unweighted = sum(1 for v in mesh.data.vertices if not v.groups)
report["unweighted_verts"] = unweighted
report["verts"] = len(mesh.data.vertices)

# --- 5. Текстура ------------------------------------------------------------------------------------------
if BASECOLOR:
    img = bpy.data.images.load(BASECOLOR, check_existing=True)
    for m in mesh.data.materials:
        if not (m and m.use_nodes) or m.name.startswith("Cape"):
            continue
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        link = next((l for l in m.node_tree.links if l.to_socket == bsdf.inputs["Base Color"]), None)
        tex = link.from_node if link and link.from_node.type == "TEX_IMAGE" else m.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = img
        m.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    report["basecolor"] = BASECOLOR
else:
    # Текстура генератора (часто упакована в FBX) — рядом с .blend PNG-файлом: вход для Unity и fix_generated_texture.py
    for m in mesh.data.materials:
        bsdf = m and m.use_nodes and next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        link = bsdf and next((l for l in m.node_tree.links if l.to_socket == bsdf.inputs["Base Color"]), None)
        if link and link.from_node.type == "TEX_IMAGE" and link.from_node.image:
            img = link.from_node.image
            img.filepath_raw = OUT_BLEND.rsplit(".", 1)[0] + "_basecolor.png"
            img.file_format = "PNG"
            img.save()
            report["basecolor"] = img.filepath_raw
            break
step("5_texture")

# --- 6. Экспорт ---------------------------------------------------------------------------------------------
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True); arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.fbx(
    filepath=OUT_FBX, use_selection=True, object_types={"ARMATURE", "MESH"},
    use_mesh_modifiers=True, add_leaf_bones=False, bake_anim=False,
    mesh_smooth_type="FACE", apply_scale_options="FBX_SCALE_ALL", path_mode="STRIP",
)
report["fbx"] = OUT_FBX
step("6_export")

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
report["head_bone_z"] = round((arm.matrix_world @ arm.data.bones["Head"].head_local).z, 4)
print("REPORT_JSON " + json.dumps(report, ensure_ascii=False))
