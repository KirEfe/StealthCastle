# Героиня v2: зоны тела (07 §9.1) по весам костей Mixamo — для любого тела. Работает в фоне:
#   blender.exe --background <file.blend> --python Tools/Blender/heroine_v2_zones.py
# Зона = слот материала Heroine_Body_Z_<имя> (копия материала тела с той же текстурой). Одежда прячет зоны под собой:
# так тело не протыкает ткань у самого пояса, где пружина не успевает (проверено в Play 2026-12-02 на теле из генератора).
# Сборка ищет зону по ИМЕНИ материала: FBX меняет порядок подсеток.
import bpy

ZONES = [("Z_Head", ("Head", "Neck")), ("Z_Torso", ("Spine", "Shoulder")), ("Z_Hips", ("Hips", "UpLeg")),
         ("Z_Arms", ("Arm",)), ("Z_Hands", ("Hand",)), ("Z_Shins", ("Leg",)), ("Z_Feet", ("Foot", "Toe")),
         ("Z_Knees", ())]      # верх голени под юбкой — не по кости, а по высоте (см. P)

P = dict(knees_below_joint=0.11)   # Z_Knees: грани голени выше «колено − это, м» (на 5–6 см выше подола юбки). Юбка прячет эту зону:
                                   # в игровом idle нога выставлена вперёд и протыкала ткань над подолом даже с пружиной (2026-12-04)


def zone_of(bone):
    n = bone.replace("mixamorig:", "")
    if "Hand" in n:
        return "Z_Hands"
    if "UpLeg" in n:
        return "Z_Hips"
    if "Leg" in n:
        return "Z_Shins"
    if "Arm" in n:
        return "Z_Arms"
    for z, keys in ZONES:
        if any(n.startswith(k) or k in n for k in keys):
            return z
    return "Z_Torso"


def run():
    body = bpy.data.objects["Heroine_Body"]
    base = body.material_slots[0].material if body.material_slots else None
    names = {g.index: g.name for g in body.vertex_groups}
    me = body.data
    vz = []
    for v in me.vertices:
        acc = {}
        for g in v.groups:
            z = zone_of(names[g.group]); acc[z] = acc.get(z, 0) + g.weight
        vz.append(acc)
    if base is None or base.name.startswith("Heroine_Body_Z_"):
        base = bpy.data.materials.get("Heroine_Body_Mat") or base
    me.materials.clear()
    idx = {}
    for z, _ in ZONES:
        m = bpy.data.materials.get("Heroine_Body_" + z)
        if m is None:
            m = base.copy(); m.name = "Heroine_Body_" + z
        me.materials.append(m); idx[z] = len(me.materials) - 1
    rig = bpy.data.objects["Heroine_Rig"]; mw = body.matrix_world
    knee = min((rig.matrix_world @ rig.data.bones["mixamorig:" + n].head_local).z for n in ("LeftLeg", "RightLeg"))
    zcut = knee - P["knees_below_joint"]
    cnt = {}
    for p in me.polygons:
        acc = {}
        for vi in p.vertices:
            for z, w in vz[vi].items():
                acc[z] = acc.get(z, 0) + w
        z = max(acc, key=acc.get) if acc else "Z_Torso"
        if z == "Z_Shins" and all((mw @ me.vertices[vi].co).z > zcut for vi in p.vertices):
            z = "Z_Knees"
        p.material_index = idx[z]; cnt[z] = cnt.get(z, 0) + len(p.vertices) - 2
    bpy.ops.wm.save_mainfile()
    return cnt


print("ZONES>", run())
