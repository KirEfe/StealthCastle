# Героиня v2 (вариант «gen»): скелет Mixamo по суставам тела + веса + перевод в А-позу. Работает в фоне:
#   blender.exe --background heroine_v2_gen.blend --python Tools/Blender/heroine_gen_rig.py
# Почему свой скелет, а не сайт Mixamo: модель не уходит во внешний сервис; имена костей — как у Mixamo,
# поэтому Unity собирает Humanoid сам и профиль пружины юбки (ClothSpringProfile3D_SkirtMixamo) подходит без правок.
# Суставы ищутся по срезам тела в Т-позе (лицом в −Y, левая сторона +X). Пальцы не нужны: с 15 м кисть — 2–3 px.
import bpy, math
from mathutils import Vector, Matrix

PFX = "mixamorig:"


def landmarks(me, mw):
    V = [mw @ v.co for v in me.vertices]
    zmax = max(w.z for w in V)
    arm = [w for w in V if abs(w.x) > 0.45]
    z_arm = sorted(w.z for w in arm)[len(arm) // 2]                  # ось рук в Т-позе
    x_tip = max(abs(w.x) for w in V)
    # торс под мышкой — его полуширина: где кончается тело и начинается рука
    torso = [abs(w.x) for w in V if z_arm - 0.16 < w.z < z_arm - 0.10]
    half_torso = sorted(torso)[int(len(torso) * 0.97)]
    # промежность: самая низкая точка тела на средней линии выше колен
    mid = [w.z for w in V if abs(w.x) < 0.012 and 0.45 < w.z < 1.1]
    crotch = min(mid)
    H = max(w.z for w in V) - min(w.z for w in V)
    if not 0.46 * H <= crotch <= 0.50 * H:
        # у ретопологии сервиса бёдра почти сомкнуты — «низшая точка на средней линии» попадает между ногами;
        # тогда — по пропорции этой героини (48,2% роста: замерено на её упрощённой сетке)
        crotch = 0.482 * H
    # шея: самое узкое место между плечами и макушкой
    best = (9, z_arm)
    for i in range(40):
        z = z_arm + 0.02 + i * 0.005
        xs = [abs(w.x) for w in V if abs(w.z - z) < 0.004]
        if xs and max(xs) < best[0]:
            best = (max(xs), z)
    neck_z = best[1]

    def grow(pick, d):  # у лёгкой сетки мало вершин: слой расширяется, пока в него не попадут точки
        for _ in range(8):
            pts = pick(d)
            if len(pts) >= 4:
                return pts
            d *= 1.6
        return pick(d)

    def slab_center(z, side, dz=0.01):
        pts = grow(lambda d: [w for w in V if abs(w.z - z) < d and (w.x > 0.005 if side > 0 else w.x < -0.005) and abs(w.x) < 0.3], dz)
        return Vector(((min(p.x for p in pts) + max(p.x for p in pts)) / 2, (min(p.y for p in pts) + max(p.y for p in pts)) / 2, z))

    def mid_center(z, dz=0.01):
        pts = grow(lambda d: [w for w in V if abs(w.z - z) < d and abs(w.x) < 0.25], dz)
        return Vector((0.0, (min(p.y for p in pts) + max(p.y for p in pts)) / 2, z))

    def arm_center(x, side, dx=0.01):
        pts = grow(lambda d: [w for w in V if abs(w.x - side * x) < d and abs(w.z - z_arm) < 0.08], dx)
        return Vector((side * x, (min(p.y for p in pts) + max(p.y for p in pts)) / 2, (min(p.z for p in pts) + max(p.z for p in pts)) / 2))

    L = dict(zmax=zmax, z_arm=z_arm, x_tip=x_tip, half_torso=half_torso, crotch=crotch, neck_z=neck_z)
    hip_z = crotch + 0.07
    ankle_z = 0.075
    knee_z = ankle_z + 0.52 * (hip_z - ankle_z)
    sh_x = half_torso + 0.045   # сустав плеча — снаружи груди, у дельтовидной мышцы
    hand_len = 0.105 * P_HEIGHT(V)
    wrist_x = x_tip - hand_len
    elbow_x = sh_x + 0.50 * (wrist_x - sh_x)
    J = {}
    J["Hips"] = mid_center(hip_z + 0.03)
    J["Spine"] = mid_center(hip_z + 0.12)
    J["Spine1"] = mid_center(hip_z + 0.24)
    J["Spine2"] = mid_center(hip_z + 0.36)
    J["Neck"] = mid_center(neck_z - 0.03)
    J["Head"] = mid_center(neck_z + 0.04)
    J["HeadTop"] = Vector((0, J["Head"].y, zmax))
    for s, side in (("Left", 1), ("Right", -1)):
        J[s + "Shoulder"] = Vector((side * 0.03, J["Spine2"].y, z_arm + 0.02))
        J[s + "Arm"] = arm_center(sh_x, side)
        J[s + "ForeArm"] = arm_center(elbow_x, side)
        J[s + "Hand"] = arm_center(wrist_x, side)
        J[s + "HandEnd"] = arm_center(x_tip - 0.02, side)
        J[s + "UpLeg"] = slab_center(crotch - 0.06, side); J[s + "UpLeg"].z = hip_z
        J[s + "Leg"] = slab_center(knee_z, side)
        J[s + "Foot"] = slab_center(ankle_z + 0.01, side, 0.01); J[s + "Foot"].z = ankle_z
        foot = [w for w in V if w.z < 0.05 and (w.x > 0 if side > 0 else w.x < 0)]
        toe = min(foot, key=lambda w: w.y)
        J[s + "ToeBase"] = Vector((J[s + "Foot"].x, toe.y + 0.065, 0.025))
        J[s + "ToeEnd"] = Vector((J[s + "Foot"].x, toe.y, 0.02))
    return J, L


def P_HEIGHT(V):
    return max(w.z for w in V) - min(w.z for w in V)


def build_rig(J):
    arm_data = bpy.data.armatures.new("Heroine_Rig"); rig = bpy.data.objects.new("Heroine_Rig", arm_data)
    bpy.context.scene.collection.objects.link(rig)
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = rig; rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def bone(name, head, tail, parent=None, connect=False):
        b = eb.new(PFX + name); b.head = head; b.tail = tail
        if parent:
            b.parent = eb[PFX + parent]; b.use_connect = connect
        return b

    bone("Hips", J["Hips"], J["Spine"])
    bone("Spine", J["Spine"], J["Spine1"], "Hips", True)
    bone("Spine1", J["Spine1"], J["Spine2"], "Spine", True)
    bone("Spine2", J["Spine2"], J["Neck"], "Spine1", True)
    bone("Neck", J["Neck"], J["Head"], "Spine2", True)
    bone("Head", J["Head"], J["HeadTop"], "Neck", True)
    for s in ("Left", "Right"):
        bone(s + "Shoulder", J[s + "Shoulder"], J[s + "Arm"], "Spine2")
        bone(s + "Arm", J[s + "Arm"], J[s + "ForeArm"], s + "Shoulder", True)
        bone(s + "ForeArm", J[s + "ForeArm"], J[s + "Hand"], s + "Arm", True)
        bone(s + "Hand", J[s + "Hand"], J[s + "HandEnd"], s + "ForeArm", True)
        bone(s + "UpLeg", J[s + "UpLeg"], J[s + "Leg"], "Hips")
        bone(s + "Leg", J[s + "Leg"], J[s + "Foot"], s + "UpLeg", True)
        bone(s + "Foot", J[s + "Foot"], J[s + "ToeBase"], s + "Leg", True)
        bone(s + "ToeBase", J[s + "ToeBase"], J[s + "ToeEnd"], s + "Foot", True)
    # крены: колени и локти сгибаются в правильную сторону
    for b in eb:
        b.roll = 0
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def skin(body, rig):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    body.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    empty = sum(1 for v in body.data.vertices if not v.groups)
    if empty > len(body.data.vertices) * 0.05:
        # Автовеса (heat) не справились: сетка из нескольких кусков (глаза отдельно), наложения после прижатия к
        # исходнику. Запасной путь: веса на временной ЦЕЛЬНОЙ копии (Voxel Remesh), перенос на сетку по ближайшей
        # поверхности (Data Transfer).
        proxy = body.copy(); proxy.data = body.data.copy(); proxy.name = "WeightProxy"
        bpy.context.scene.collection.objects.link(proxy)
        proxy.parent = None
        for m in list(proxy.modifiers):
            proxy.modifiers.remove(m)
        for g in list(proxy.vertex_groups):
            proxy.vertex_groups.remove(g)
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        bpy.context.view_layer.objects.active = proxy; proxy.select_set(True)
        proxy.data.remesh_voxel_size = 0.008
        bpy.ops.object.voxel_remesh()
        rig.select_set(True); bpy.context.view_layer.objects.active = rig
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
        for g in list(body.vertex_groups):
            body.vertex_groups.remove(g)
        for g in proxy.vertex_groups:
            body.vertex_groups.new(name=g.name)
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        bpy.context.view_layer.objects.active = body; body.select_set(True)
        dt = body.modifiers.new("dt", "DATA_TRANSFER"); dt.object = proxy; dt.use_vert_data = True
        dt.data_types_verts = {"VGROUP_WEIGHTS"}; dt.vert_mapping = "POLYINTERP_NEAREST"
        dt.layers_vgroup_select_src = "ALL"; dt.layers_vgroup_select_dst = "NAME"
        while body.modifiers[0].name != "dt":
            bpy.ops.object.modifier_move_up(modifier="dt")
        bpy.ops.object.modifier_apply(modifier="dt")
        bpy.ops.object.vertex_group_normalize_all(lock_active=False)
        bpy.data.objects.remove(proxy, do_unlink=True)
        empty = sum(1 for v in body.data.vertices if not v.groups)
        print("RIG> heat failed on mesh -> weights via voxel proxy")
    if 0 < empty:
        # мелкие куски без весов (глаза, обрывки) — веса ближайшей вершины с весами
        from mathutils.kdtree import KDTree
        wv = [v for v in body.data.vertices if v.groups]
        kd = KDTree(len(wv))
        for i, v in enumerate(wv):
            kd.insert(v.co, i)
        kd.balance()
        names = {g.index: g.name for g in body.vertex_groups}
        for v in body.data.vertices:
            if v.groups:
                continue
            src = wv[kd.find(v.co)[1]]
            for g in src.groups:
                body.vertex_groups[names[g.group]].add([v.index], g.weight, "REPLACE")
        empty = sum(1 for v in body.data.vertices if not v.groups)
    groups = {g.name for g in body.vertex_groups}
    return len(groups), empty


def to_apose(body, rig):
    """Руки прямые, 45° вниз; поза запекается в сетку и становится позой покоя (07 §9.1)"""
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    pb = rig.pose.bones
    s = math.sqrt(0.5)
    for side, sx in (("Left", 1), ("Right", -1)):
        for n in ("Arm", "ForeArm", "Hand"):
            b = pb[PFX + side + n]; bpy.context.view_layer.update()
            m = rig.matrix_world @ b.matrix; head = m.translation
            d = (rig.matrix_world.to_3x3() @ (b.tail - b.head)).normalized()
            q = d.rotation_difference(Vector((sx * s, 0, -s)))
            R = Matrix.Translation(head) @ q.to_matrix().to_4x4() @ Matrix.Translation(-head)
            b.matrix = rig.matrix_world.inverted() @ R @ m
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = body; body.select_set(True)
    arm_mod = [m for m in body.modifiers if m.type == "ARMATURE"][0]
    bpy.ops.object.modifier_apply(modifier=arm_mod.name)
    body.select_set(False); bpy.context.view_layer.objects.active = rig; rig.select_set(True)
    bpy.ops.object.mode_set(mode="POSE"); bpy.ops.pose.armature_apply(selected=False); bpy.ops.object.mode_set(mode="OBJECT")
    m = body.modifiers.new("Armature", "ARMATURE"); m.object = rig


def run():
    body = bpy.data.objects["Heroine_Body"]
    old = bpy.data.objects.get("Heroine_Rig")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    for g in list(body.vertex_groups):
        body.vertex_groups.remove(g)
    for m in list(body.modifiers):
        body.modifiers.remove(m)
    body.parent = None
    J, L = landmarks(body.data, body.matrix_world)
    rig = build_rig(J)
    ng, empty = skin(body, rig)
    to_apose(body, rig)
    bpy.ops.wm.save_mainfile()
    return {"landmarks": {k: round(v, 3) for k, v in L.items()}, "groups": ng, "verts_without_weights": empty,
            "joints": {k: [round(x, 3) for x in v] for k, v in J.items() if k in ("Hips", "Neck", "Head", "LeftArm", "LeftForeArm", "LeftHand", "LeftUpLeg", "LeftLeg", "LeftFoot")}}


print("RIG>", run())
