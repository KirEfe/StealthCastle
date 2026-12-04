# Героиня v2: выгрузка FBX (тело, волосы, вещи одежды) на общем скелете. Работает в фоне:
#   blender.exe --background heroine_v2_probe.blend --python Tools/Blender/heroine_v2_export.py -- [папка] [имена через запятую]
#   без списка имён — всё, что есть: тело, оба варианта волос и все вещи ITEMS
# Правила выгрузки (07_PIPELINE §9.1):
#  - Тело и волосы — со скелетом только из костей mixamorig:* (без skirt_*, bag_0 …): доп. кости приносит сама вещь.
#  - Вещь — с полным скелетом: её свои кости крепятся к телу по имени родителя.
#  - Поза покоя в FBX должна смотреть туда же, куда Unity-Humanoid ставит тело в анимации. Проверено 2026-12-02:
#    модель «лицом в −Y» (как в Blender) в анимации разворачивалась на 180° относительно позы покоя, а пружина ткани
#    (ClothSpring3D запоминает перед/зад в позе покоя) путала перед юбки с задом. Настройка оси «вперёд» экспортёра
#    в Unity не действует — поэтому скелет со всеми сетками поворачивается на 180° вокруг вертикали В ДАННЫХ на время
#    выгрузки (как у манекенов UAL: в Unity они смотрят в −Z, §9).
import bpy, os, math, sys

_ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = _ARGV[0] if _ARGV else r"C:\Unity_Projects\StealthCastle\Assets\Art\Characters\HeroineV2Probe"  # папка FBX варианта
AXIS_FORWARD, AXIS_UP = "-Z", "Y"   # по умолчанию экспортёра
TURN = math.pi                        # поворот скелета на время выгрузки (см. выше)
ONLY = set(_ARGV[1].split(",")) if len(_ARGV) > 1 else None
# вещи: LOD1 «игра» и LOD0 «витрина» (инвентарь, крупный план) — §9.1
ITEMS = tuple(n + lod for n in ("Heroine_Lower_Skirt", "Heroine_Upper_Blouse", "Heroine_Upper_BlouseCloth",
                                "Heroine_Feet_Boots", "Heroine_Belt_Satchel", "Heroine_Cloak", "Heroine_Hat_Witch",
                                "Heroine_Broom") for lod in ("", "_LOD0"))


def want(n):
    return bpy.data.objects.get(n) is not None and (ONLY is None or n in ONLY)


def fbx(path, objs, arm):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    arm.select_set(True)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"},
                             apply_scale_options="FBX_SCALE_ALL", axis_forward=AXIS_FORWARD, axis_up=AXIS_UP,
                             mesh_smooth_type="FACE", use_mesh_modifiers=True, add_leaf_bones=False,
                             primary_bone_axis="Y", secondary_bone_axis="X", bake_anim=False,
                             path_mode="STRIP", armature_nodetype="NULL")


def run():
    rig = bpy.data.objects["Heroine_Rig"]
    for b in rig.pose.bones:
        b.matrix_basis.identity()
    rot0 = rig.rotation_euler.z
    rig.rotation_euler.z = rot0 + TURN; bpy.context.view_layer.update()
    try:
        return _export(rig)
    finally:
        rig.rotation_euler.z = rot0; bpy.context.view_layer.update()


def _export(rig):
    done = []
    for n in ITEMS:
        if want(n):
            fbx(os.path.join(OUT, n + ".fbx"), [bpy.data.objects[n]], rig); done.append(n)
    if not any(want(n) for n in ("Heroine_Body", "Heroine_Hair_Free", "Heroine_Hair_Hat")):
        return done
    # скелет тела без костей одежды
    body_rig = rig.copy(); body_rig.data = rig.data.copy(); body_rig.name = "Heroine_Rig_BodyOnly"  # копия — с тем же поворотом
    bpy.context.scene.collection.objects.link(body_rig)
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = body_rig; body_rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for b in [b for b in body_rig.data.edit_bones if not b.name.startswith("mixamorig:")]:
        body_rig.data.edit_bones.remove(b)
    bpy.ops.object.mode_set(mode="OBJECT")
    for n in ("Heroine_Body", "Heroine_Hair_Free", "Heroine_Hair_Hat"):  # волосы — два варианта (§9.1)
        o = bpy.data.objects.get(n)
        if o is None or not want(n):
            continue  # волосы могут быть частью тела (модель из генератора)
        c = o.copy(); c.data = o.data; bpy.context.scene.collection.objects.link(c)
        c.parent = body_rig; c.modifiers["Armature"].object = body_rig
        o.name = n + "_src"; c.name = n                      # имя узла сетки в FBX = имя объекта
        fbx(os.path.join(OUT, n + ".fbx"), [c], body_rig)
        bpy.data.objects.remove(c, do_unlink=True); o.name = n; done.append(n)
    arm_data = body_rig.data
    bpy.data.objects.remove(body_rig, do_unlink=True)
    bpy.data.armatures.remove(arm_data)
    return done


print("EXPORT>", run())
