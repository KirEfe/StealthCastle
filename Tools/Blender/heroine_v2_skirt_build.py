# Героиня v2: юбка под любое тело на скелете Mixamo — форма, одна прогонка ткани, толщина, развёртка, роспись.
# Работает в фоне (в .blend должны быть Heroine_Body и Heroine_Rig):
#   blender.exe --background <file.blend> --python Tools/Blender/heroine_v2_skirt_build.py -- <папка текстур>
# Все высоты — от костей модели (не числами под одну героиню):
#   пояс = голова кости Spine + 3 см; линия бёдер (откуда расклёш) = сустав бедра − 3,5 см;
#   подол = щиколотка + 46% до колена (середина икры, как на концепте heroine_v2/03_skirt_on).
# Почему одна прогонка ткани и плотная ткань: складки — от настоящей драпировки, а не нарисованы; тонкая ткань
# схлопывается сбоку в трубу (проверено на пробе MPFB), плотная («шерсть») держит колокол как на концепте.
# Заморозка на 10-м кадре: замерено 2026-12-02 — глубина подола 0,56 -> 0,43 (кадр 10) -> 0,33 м (кадр 20+), ширина
# держится; к 20-му кадру колокол спереди/сзади опадает в трубу. На 10-м складки уже легли, колокол — как на концепте.
import bpy, math, bmesh, sys, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TEX_DIR = ARGV[0] if ARGV else None
PFX = "mixamorig:"
P = dict(top_above_spine=0.03, band=0.06, hip_below_joint=0.035, hem_frac=0.46,
         hem_rx=0.31, hem_ry=0.25,            # подол по ширине/глубине для роста 1,67 м (масштабируется по росту)
         gap=0.014, pleats=12, pleat_amp=0.03, segments=48, row_step=0.035,
         frames=10, thickness=0.004)   # frames — кадр заморозки прогона ткани (см. ниже)


def bone_head(rig, name):
    return rig.matrix_world @ rig.data.bones[PFX + name].head_local


def build(p=P):
    body = bpy.data.objects["Heroine_Body"]; rig = bpy.data.objects["Heroine_Rig"]
    height = max((body.matrix_world @ v.co).z for v in body.data.vertices)
    k = height / 1.67
    hips = bone_head(rig, "Hips")
    CX, CY = hips.x, hips.y
    ztop = bone_head(rig, "Spine").z + p["top_above_spine"]
    zband = ztop - p["band"]
    hipj = (bone_head(rig, "LeftUpLeg").z + bone_head(rig, "RightUpLeg").z) / 2
    zhip = hipj - p["hip_below_joint"]
    knee = (bone_head(rig, "LeftLeg").z + bone_head(rig, "RightLeg").z) / 2
    ankle = (bone_head(rig, "LeftFoot").z + bone_head(rig, "RightFoot").z) / 2
    zhem = ankle + p["hem_frac"] * (knee - ankle)
    dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(body, dg)
    N = p["segments"]
    dirs = [Vector((math.sin(2 * math.pi * i / N), -math.cos(2 * math.pi * i / N), 0)) for i in range(N)]

    def body_r(z, d):
        # луч ИЗНУТРИ наружу: первым попадается торс. Снаружи внутрь луч в А-позе упирается в кисти рук
        o = Vector((CX, CY, z))
        h = bvh.ray_cast(o, d, 0.5)
        return (h[0] - o).length if h[0] is not None else 0.1

    rows = [ztop, ztop - 0.03, zband]
    z = zband
    while z - 0.03 > zhip + 1e-4:
        z -= 0.03; rows.append(z)
    rows.append(zhip)
    z = zhip
    while z - p["row_step"] > zhem + 0.01:
        z -= p["row_step"]; rows.append(z)
    rows.append(zhem)
    rhip = [max(body_r(zhip, d), body_r(zhip + 0.03, d)) + p["gap"] for d in dirs]
    hx, hy = p["hem_rx"] * k, p["hem_ry"] * k
    b = bmesh.new()
    V = []
    for z in rows:
        row = []
        for i, d in enumerate(dirs):
            th = 2 * math.pi * i / N
            if z >= zhip - 1e-4:
                r = body_r(z, d) + p["gap"]
                if z <= zhip + 0.11:
                    r = max(r, rhip[i] * 0.97)
            else:
                t = (zhip - z) / (zhip - zhem)
                rh = max(math.hypot(hx * math.sin(th), hy * math.cos(th)), rhip[i] + 0.05)
                s = 1 - (1 - t) ** 1.6
                r = rhip[i] + (rh - rhip[i]) * s + p["pleat_amp"] * t * (0.5 + 0.5 * math.cos(p["pleats"] * th))
            row.append(b.verts.new((CX + d.x * r, CY + d.y * r, z)))
        V.append(row)
    for r_ in range(len(V) - 1):
        for i in range(N):
            j = (i + 1) % N
            b.faces.new((V[r_][i], V[r_][j], V[r_ + 1][j], V[r_ + 1][i]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    old = bpy.data.objects.get("Heroine_Lower_Skirt")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new("Heroine_Lower_Skirt"); b.to_mesh(me); b.free()
    s = bpy.data.objects.new("Heroine_Lower_Skirt", me); bpy.context.scene.collection.objects.link(s)
    out = sum(1 for f in me.polygons if (f.center - Vector((CX, CY, f.center.z))).dot(f.normal) > 0)
    if out < len(me.polygons) / 2:
        for f in me.polygons:
            f.flip()
    for f in me.polygons:
        f.use_smooth = True
    pin = s.vertex_groups.new(name="pin")
    for v in me.vertices:
        w = 1.0 if v.co.z >= zhip + 0.065 else max(0.0, (v.co.z - zhip + 0.02) / 0.045)
        if w > 0:
            pin.add([v.index], min(w, 1.0), "REPLACE")
    # одна прогонка ткани: тело — препятствие, пояс приколот
    col = body.modifiers.get("Collision") or body.modifiers.new("Collision", "COLLISION")
    body.collision.thickness_outer = 0.008; body.collision.cloth_friction = 5
    cl = s.modifiers.new("Cloth", "CLOTH"); st = cl.settings
    st.quality = 10; st.mass = 0.3; st.tension_stiffness = 30; st.compression_stiffness = 30; st.shear_stiffness = 8
    st.bending_stiffness = 4.0; st.air_damping = 2.0; st.vertex_group_mass = "pin"; st.pin_stiffness = 3
    cs = cl.collision_settings; cs.distance_min = 0.006; cs.use_self_collision = False; cs.collision_quality = 3
    sc = bpy.context.scene
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = p["frames"]; sc.frame_start = 1; sc.frame_end = p["frames"]
    for fr in range(1, p["frames"] + 1):
        sc.frame_set(fr)
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = s; s.select_set(True)
    bpy.ops.object.modifier_apply(modifier="Cloth")
    so = s.modifiers.new("sol", "SOLIDIFY"); so.thickness = p["thickness"]; so.offset = -1; so.use_rim = True; so.use_even_offset = True
    bpy.ops.object.modifier_apply(modifier="sol")
    body.modifiers.remove(body.modifiers["Collision"])
    s.vertex_groups.remove(s.vertex_groups["pin"])
    sc.frame_set(1)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.01)
    bpy.ops.object.mode_set(mode="OBJECT")
    s.parent = rig; s.matrix_parent_inverse = rig.matrix_world.inverted()
    am = s.modifiers.new("Armature", "ARMATURE"); am.object = rig
    mat = bpy.data.materials.get("Heroine_Lower_Skirt_Mat") or bpy.data.materials.new("Heroine_Lower_Skirt_Mat")
    mat.use_nodes = True; me.materials.clear(); me.materials.append(mat)
    return {"ztop": round(ztop, 3), "zhip": round(zhip, 3), "zhem": round(zhem, 3), "rows": len(rows),
            "tris": sum(len(f.vertices) - 2 for f in me.polygons)}


def paint():
    """Роспись юбки — та же, что у пробы (плоский цвет концепта, кайма, пояс, мазки, AO)"""
    g = {"__name__": "paint", "PAINT_RUN": False}
    exec(open(r"C:\Unity_Projects\StealthCastle\Tools\Blender\heroine_v2_paint.py", encoding="utf8").read(), g)
    g["OUT"] = TEX_DIR
    tex = g["paint_skirt"]()
    im = g["save"]("Heroine_Lower_Skirt_BaseColor", tex)
    mat = bpy.data.materials["Heroine_Lower_Skirt_Mat"]; nt = mat.node_tree
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = im
    nt.links.new(tn.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return im.filepath_raw


res = build()
if TEX_DIR:
    res["texture"] = paint()
bpy.ops.wm.save_mainfile()
print("SKIRT_BUILD>", res)
