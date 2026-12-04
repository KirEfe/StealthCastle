"""Леший — поднялся (02 В1, второе состояние): сутулый, ростом с человека, длинные узловатые руки, ноги-корни,
моховой плащ на плечах и спине до колен, рога, грустное доброе лицо, тёплые янтарные глаза.
Концепт: Concepts/Characters/leshy/leshy_concept.png, справа (вариант B, выбор автора 2026-12-03).

Сборка (фоном, по образцу furniture/*.py):
    blender -b --factory-startup --python Tools/Blender/leshy_risen.py -- [--export]
Скелет — UAL из старой модели (Concepts/Characters/_source/Leshy/ual_skeleton_src.fbx): клипы и Leshy.controller
работают без переделки. Каждая деталь жёстко на своей кости (как spirit_kit.py): Леший двигается как коряга.
Поза покоя: Т-поза, лицом в +Y (как старая Spirit_Forest), рост манекена 1,8 м; рост в игре задаёт префаб.

Почему так (читаемость с камеры 38°/15 м):
- конечности толще, чем на концепте (автор выбрал B; палки старого духа с камеры читались прутиком);
- плащ мха — одна крупная масса на спине: именно он даёт силуэт сверху;
- глаза крупнее концептных и светятся (часть Glow): ночью Лешего видно прежде всего по глазам (06 §5.4);
- рога — те же, что торчат из груды (furniture/leshy_parts.antler): игрок узнаёт, кто поднялся.
Текстура — цвет + мягкий AO в один атлас (06 §1: свет не рисуем).
"""
import math
import os
import random
import sys

sys.path.insert(0, "C:/Unity_Projects/StealthCastle/Tools/Blender/furniture")
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
import altar_parts as A  # noqa: E402
import furn_lib as L  # noqa: E402
import leshy_parts as LP  # noqa: E402

ROOT = "C:/Unity_Projects/StealthCastle"
SKELETON_FBX = ROOT + "/Concepts/Characters/_source/Leshy/ual_skeleton_src.fbx"
EXPORT_DIR = ROOT + "/Assets/Art/Characters/Leshy"
CONCEPT_DIR = ROOT + "/Concepts/Characters/leshy"
BLEND = ROOT + "/Concepts/Characters/_source/Leshy/leshy_risen.blend"

P = dict(
    # радиусы сегментов (у начала, у конца); узлы на суставах — в 1,25 раза толще
    torso=(0.12, 0.14, 0.16), neck=0.065,
    upperarm=(0.075, 0.064), lowerarm=(0.068, 0.056), hand=0.055,
    thigh=(0.10, 0.082), calf=(0.084, 0.064), foot=0.055,
    finger=(0.022, 0.012), finger_stretch=1.5,   # пальцы длиннее манекенных — «сучья»
    knot=1.25,
    head=(0.23, 0.25, 0.33), eye_r=0.046, eye_dx=0.064,
    antler_scale=0.62,
    cloak_len=0.95,          # плащ мха: от плеч вниз (м)
    twigs=7, seed=5,
    ink=0.012, tex=2048,
)
WOOD = (0.46, 0.44, 0.39)
WOOD_LT = (0.58, 0.55, 0.48)
FACE = (0.52, 0.57, 0.55)
MOSS = (0.45, 0.53, 0.24)
MOSS_DK = (0.34, 0.41, 0.18)
SOCKET = (0.10, 0.09, 0.09)
EYE = (1.00, 0.66, 0.22)       # тёплые янтарные глаза


class Part:
    """bmesh + диапазоны вершин → кость (жёстко). Индексы, а не ссылки: create_icosphere сбрасывает ссылки."""
    def __init__(self):
        self.bm = bmesh.new()
        self.ranges = []

    def put(self, bone, fn, *a, **kw):
        n0 = len(self.bm.verts)
        fn(self.bm, *a, **kw)
        self.ranges.append((n0, len(self.bm.verts), bone))


def load_skeleton():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.import_scene.fbx(filepath=SKELETON_FBX)
    arm = None
    for o in list(bpy.data.objects):
        if o.type == 'ARMATURE':
            arm = o
        else:
            bpy.data.objects.remove(o, do_unlink=True)
    arm.name = "Armature"
    return arm


def build(arm):
    rnd = random.Random(P['seed'])
    W = arm.matrix_world
    bones = arm.data.bones

    def H(n):
        return W @ bones[n].head_local

    def T(n):
        return W @ bones[n].tail_local

    m = {
        "wood": L.material("LR_Wood", WOOD, tex="T_bark_stump.jpg"),
        "woodlt": L.material("LR_WoodLight", WOOD_LT, tex="T_bark_stump.jpg"),
        "face": L.material("LR_Face", FACE, tex="T_bark_stump.jpg", tex_mix=0.35),
        "moss": L.material("LR_Moss", MOSS, tex="T_bark_moss.jpg"),
        "mossdk": L.material("LR_MossDark", MOSS_DK, tex="T_bark_moss.jpg"),
        "socket": L.material("LR_Socket", SOCKET, rough=1.0),
    }
    order = list(m.keys())
    mi = {k: i for i, k in enumerate(order)}
    body = Part()
    glow = Part()
    k = P['knot']

    def seg(bone, a, b, r0, r1, mat="wood", stretch=1.0, overlap=0.03, ring=8):
        a, b = Vector(a), Vector(b)
        d = (b - a)
        a2 = a - d.normalized() * min(overlap, d.length * 0.25)
        b2 = a + d * stretch
        mid = (a2 + b2) / 2 + d.orthogonal().normalized() * d.length * 0.03 * rnd.uniform(-1, 1)
        body.put(bone, A.add_tube, [a2, mid, b2], [r0, (r0 + r1) / 2 * 0.92, r1], ring=ring, mi=mi[mat])

    def knot(bone, c, r, mat="woodlt"):
        body.put(bone, A.add_rock, (r * 2, r * 2, r * 2), Vector(c), seed=rnd.randint(0, 999), subdiv=1, amp=0.18,
                 mi=mi[mat], flat_bottom=False)

    # --- туловище: таз → грудь, грудь шире; кора-«рёбра» спереди ---
    tr = P['torso']
    seg("pelvis", H("pelvis") + Vector((0, 0, -0.04)), T("pelvis"), tr[0], tr[0] * 1.05)
    seg("spine_01", H("spine_01"), T("spine_01"), tr[0], tr[1])
    seg("spine_02", H("spine_02"), T("spine_02"), tr[1], tr[2])
    seg("spine_03", H("spine_03"), T("spine_03") + Vector((0, 0, -0.02)), tr[2], tr[2] * 0.75)
    for side in (-1, 1):   # рёбра-сучья поперёк груди
        for z, bone in ((1.22, "spine_02"), (1.31, "spine_02"), (1.40, "spine_03")):
            body.put(bone, A.add_tube, [Vector((0.0, 0.13, z)), Vector((side * 0.10, 0.10, z - 0.03)),
                                        Vector((side * 0.16, 0.0, z - 0.06))], [0.028, 0.024, 0.016], ring=6,
                     mi=mi["woodlt"])
    # --- шея вперёд (голова выдвинута — сутулость), голова ---
    seg("neck_01", H("neck_01"), T("neck_01") + Vector((0, 0.03, 0)), P['neck'], P['neck'] * 0.9)
    hb = H("Head")
    sx, sy, sz = P['head']
    hc = hb + Vector((0, 0.05, 0.10))
    body.put("Head", A.add_rock, (sx, sy, sz), hc, seed=21, subdiv=2, amp=0.06, mi=mi["face"], flat_bottom=False)
    # вытянутая морда-подбородок вперёд-вниз (длинное лицо концепта)
    body.put("Head", A.add_rock, (sx * 0.72, sy * 0.7, sz * 0.5), hc + Vector((0, 0.05, -0.12)), seed=22, subdiv=2,
             amp=0.08, mi=mi["face"], flat_bottom=False)
    fy = hc.y + sy * 0.45
    ez = hc.z + 0.03
    for side in (-1, 1):
        body.put("Head", L.add_blob, (P['eye_r'] * 2.6, 0.03, P['eye_r'] * 2.2),
                 (hc.x + side * P['eye_dx'], fy - 0.012, ez), mi=mi["socket"], subdiv=2)
        glow.put("Head", L.add_blob, (P['eye_r'] * 2, P['eye_r'] * 1.2, P['eye_r'] * 1.7),
                 (hc.x + side * P['eye_dx'], fy + 0.004, ez - 0.004), mi=0, subdiv=2)
        # надбровья — грустные: к вискам опущены
        body.put("Head", A.add_tube, [Vector((hc.x + side * 0.02, fy - 0.005, ez + 0.055)),
                                      Vector((hc.x + side * 0.10, fy - 0.03, ez + 0.02))], 0.02, ring=6, mi=mi["face"])
    body.put("Head", A.add_tube, [hc + Vector((-0.04, sy * 0.48, -0.13)), hc + Vector((0.04, sy * 0.48, -0.135))],
             0.008, ring=5, mi=mi["socket"])   # рот — тёмная щель
    # --- рога: от темени, как у груды ---
    for side in (-1, 1):
        base = hc + Vector((side * 0.07, -0.02, sz * 0.38))
        body.put("Head", LP.antler, base, (side, -0.1, 0), mi=mi["woodlt"], scale=P['antler_scale'], seed=side + 5)

    # --- руки: длинные, узловатые; кисть и пальцы-сучья ---
    for s in ("l", "r"):
        seg(f"clavicle_{s}", H(f"clavicle_{s}"), T(f"clavicle_{s}"), 0.07, P['upperarm'][0])
        seg(f"upperarm_{s}", H(f"upperarm_{s}"), T(f"upperarm_{s}"), *P['upperarm'])
        knot(f"lowerarm_{s}", H(f"lowerarm_{s}"), P['upperarm'][1] * k)
        seg(f"lowerarm_{s}", H(f"lowerarm_{s}"), T(f"lowerarm_{s}"), *P['lowerarm'], stretch=1.08)
        seg(f"hand_{s}", H(f"hand_{s}"), T(f"hand_{s}"), P['hand'], P['hand'] * 0.85, mat="woodlt")
        for f in ("index", "middle", "ring", "pinky", "thumb"):
            a = H(f"{f}_01_{s}")
            b = H(f"{f}_04_leaf_{s}") if f"{f}_04_leaf_{s}" in bones else T(f"{f}_03_{s}")
            b = a + (b - a) * P['finger_stretch']
            mid = (a + b) / 2 + Vector((0, 0, -0.012))
            body.put(f"{f}_02_{s}" if f"{f}_02_{s}" in bones else f"{f}_01_{s}", A.add_tube, [a, mid, b],
                     [P['finger'][0], P['finger'][0] * 0.85, P['finger'][1]], ring=6, mi=mi["woodlt"])
        # --- ноги-корни: бедро, колено-узел, голень, ступня и пальцы-корни ---
        seg(f"thigh_{s}", H(f"thigh_{s}"), T(f"thigh_{s}"), *P['thigh'])
        knot(f"calf_{s}", H(f"calf_{s}"), P['thigh'][1] * k)
        seg(f"calf_{s}", H(f"calf_{s}"), T(f"calf_{s}"), *P['calf'])
        seg(f"foot_{s}", H(f"foot_{s}") + Vector((0, -0.04, 0)), T(f"foot_{s}"), P['foot'] * 1.1, P['foot'], mat="woodlt")
        bl = H(f"ball_{s}")
        for da in (-0.45, 0.0, 0.45):   # три корня-пальца веером вперёд
            d = Vector((math.sin(da) * (1 if s == "r" else -1) * 0.6, math.cos(da), -0.05)).normalized()
            body.put(f"ball_{s}", A.add_tube, [bl, bl + d * 0.08 + Vector((0, 0, 0.01)), bl + d * 0.16 + Vector((0, 0, -0.012))],
                     [0.026, 0.02, 0.011], ring=6, mi=mi["woodlt"])

    # --- моховой плащ: на плечах и спине, вниз до колен; три массы на трёх костях (сгибается вместе с телом) ---
    def moss(bone, size, c, seed, mat="moss", amp=0.22):
        body.put(bone, A.add_rock, size, Vector(c), seed=seed, subdiv=3, amp=amp, freq=2.2, mi=mi[mat], flat_bottom=False)
    moss("spine_03", (0.66, 0.46, 0.32), (0.0, -0.05, 1.48), 31)          # оплечье
    moss("spine_03", (0.42, 0.16, 0.20), (0.0, 0.10, 1.42), 37)           # мох переваливается на грудь
    for side in (-1, 1):
        moss(f"clavicle_{'l' if side < 0 else 'r'}", (0.24, 0.26, 0.20), (side * 0.20, -0.01, 1.47), 32 + side)
    moss("spine_02", (0.56, 0.30, 0.42), (0.0, -0.15, 1.27), 34)          # спина
    moss("pelvis", (0.58, 0.28, 0.50), (0.0, -0.20, 0.95), 35, "mossdk")  # поясница
    low = 1.47 - P['cloak_len']
    moss("pelvis", (0.80, 0.24, 0.46), (0.04, -0.25, low + 0.20), 36, "mossdk", amp=0.3)   # подол плаща — до колен
    for side in (-1, 1):   # мох на предплечьях
        s = "l" if side < 0 else "r"
        c = (H(f"lowerarm_{s}") + T(f"lowerarm_{s}")) / 2 + Vector((0, -0.02, 0.03))
        moss(f"lowerarm_{s}", (0.16, 0.11, 0.09), c, 40 + side)
    # --- веточки, прилипшие из груды: из плеч и спины вверх-наружу ---
    for i in range(P['twigs']):
        side = -1 if i % 2 else 1
        bone = "spine_03" if i < 4 else "spine_02"
        start = Vector((side * rnd.uniform(0.1, 0.3), -0.12, 1.48 if i < 4 else 1.25))
        d = Vector((side * rnd.uniform(0.4, 0.9), rnd.uniform(-0.4, -0.1), rnd.uniform(0.6, 1.0)))
        body.put(bone, LP.branch, start, d, rnd.uniform(0.28, 0.42), 0.022, mi=mi["wood"], seed=60 + i, forks=1)

    # --- объекты: тело (все материалы) и глаза (Glow) — веса жёстко по кости ---
    out = []
    for name, part, mats in (("Leshy_Body", body, [m[k_] for k_ in order]),
                             ("Leshy_Glow", glow, [L.material("LR_Eye", EYE, emission=EYE)])):
        bone_of = [(i, bone) for s0, s1, bone in part.ranges for i in range(s0, s1)]
        me = bpy.data.meshes.new(name)
        part.bm.to_mesh(me)
        part.bm.free()
        for mt in mats:
            me.materials.append(mt)
        for poly in me.polygons:
            poly.use_smooth = True
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        groups = {}
        for i, bone in bone_of:
            g = groups.get(bone) or ob.vertex_groups.new(name=bone)
            groups[bone] = g
            g.add([i], 1.0, "REPLACE")
        ob.parent = arm
        ob.matrix_parent_inverse = arm.matrix_world.inverted()
        mod = ob.modifiers.new("Armature", "ARMATURE")
        mod.object = arm
        if name == "Leshy_Body":
            L.box_uv(ob, scale=0.8)
        out.append(ob)
    return out


def bake(body):
    """Цвет + мягкий AO в один атлас (как furn_lib.bake_to_atlas, но с сохранением групп вершин и скелета)."""
    import numpy as np
    sc = bpy.context.scene
    me = body.data
    src_uv = me.uv_layers[0]
    src_uv.active_render = True
    src_name = src_uv.name   # ссылка на слой устаревает после uv_layers.new — берём имя
    atlas = me.uv_layers.new(name="Atlas")
    me.uv_layers.active = atlas
    vl = bpy.context.view_layer
    for o in vl.objects:
        o.select_set(o == body)
    vl.objects.active = body
    with bpy.context.temp_override(active_object=body, object=body, selected_objects=[body],
                                   selected_editable_objects=[body]):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.003)
        bpy.ops.object.mode_set(mode='OBJECT')
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.render.bake.margin = 8
    tex = P['tex']

    def bake_into(img, btype, samples, **kw):
        for mt in me.materials:
            nt = mt.node_tree
            n = nt.nodes.get("FL_BakeTarget") or nt.nodes.new('ShaderNodeTexImage')
            n.name = "FL_BakeTarget"
            n.image = img
            nt.nodes.active = n
        sc.cycles.samples = samples
        with bpy.context.temp_override(active_object=body, object=body, selected_objects=[body],
                                       selected_editable_objects=[body]):
            bpy.ops.object.bake(type=btype, **kw)
    body.modifiers["Armature"].show_render = False   # печём в Т-позе
    col_img = bpy.data.images.new("LR_col", tex, tex, alpha=False)
    ao_img = bpy.data.images.new("LR_ao", tex, tex, alpha=False)
    ao_img.colorspace_settings.name = 'Non-Color'
    bake_into(col_img, 'DIFFUSE', 1, pass_filter={'COLOR'})
    sc.world = sc.world or bpy.data.worlds.new("LR_World")
    sc.world.light_settings.distance = 0.2
    bake_into(ao_img, 'AO', 24)
    body.modifiers["Armature"].show_render = True
    c = np.empty(tex * tex * 4, np.float32)
    col_img.pixels.foreach_get(c)
    ao = np.empty(tex * tex * 4, np.float32)
    ao_img.pixels.foreach_get(ao)
    c = c.reshape(-1, 4)
    c[:, :3] *= 1.0 - 0.5 * (1.0 - ao.reshape(-1, 4)[:, :1])
    out = bpy.data.images.new("Leshy_BaseColor", tex, tex, alpha=False)
    out.pixels.foreach_set(c.ravel())
    os.makedirs(EXPORT_DIR, exist_ok=True)
    out.filepath_raw = EXPORT_DIR + "/Leshy_BaseColor.png"
    out.file_format = 'PNG'
    out.save()
    mt = bpy.data.materials.new("Leshy_Body")
    mt.use_nodes = True
    nt = mt.node_tree
    bs = nt.nodes.get("Principled BSDF")
    tn = nt.nodes.new('ShaderNodeTexImage')
    tn.image = out
    nt.links.new(tn.outputs['Color'], bs.inputs['Base Color'])
    me.materials.clear()
    me.materials.append(mt)
    for p in me.polygons:
        p.material_index = 0
    me.uv_layers.remove(me.uv_layers[src_name])
    me.uv_layers["Atlas"].active_render = True


def export(arm, objs):
    vl = bpy.context.view_layer
    for o in vl.objects:
        o.select_set(o == arm or o in objs)
    vl.objects.active = arm
    path = EXPORT_DIR + "/Leshy.fbx"
    with bpy.context.temp_override(active_object=arm, object=arm, selected_objects=[arm] + objs):
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"},
                                 use_mesh_modifiers=True, add_leaf_bones=False, bake_anim=False,
                                 mesh_smooth_type="FACE", apply_scale_options="FBX_SCALE_ALL", path_mode='STRIP')
    return path


arm = load_skeleton()
objs = build(arm)
tris = sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)
print("TRIS", tris)
sc = bpy.context.scene
L.ink_preview(objs[:1], P['ink'])
LP.render_light(sc, (0, 0, 1.0), 4.2, [150, 205], CONCEPT_DIR + "/blender_risen_v3", res=(800, 1100), height=0.25)
if "--export" in sys.argv:
    L.set_ink(objs[:1], False)
    for o in objs:
        md = o.modifiers.get("InkPreview")
        if md:
            o.modifiers.remove(md)
        o.data.materials.pop(index=len(o.data.materials) - 1) if any(
            mt and mt.name.startswith("FL_InkPreview") for mt in o.data.materials) else None
    bake(objs[0])
    print("FBX", export(arm, objs))
os.makedirs(os.path.dirname(BLEND), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
