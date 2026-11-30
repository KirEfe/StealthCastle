"""Общие функции для мебели, собираемой из досок и простых тел (Blender, bpy).

Запуск конкретного предмета — из живого Blender (MCP) или фоном:
    blender -b --factory-startup --python Tools/Blender/furniture/<предмет>.py
Все размеры — в метрах. Перед (лицо) предмета смотрит в −Y, верх — +Z.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = "C:/Unity_Projects/StealthCastle"
TEX = ROOT + "/Assets/Art/Generated/Textures/House/"


def srgb(c):
    """Цвет из «экранного» sRGB 0..1 → линейный (так Blender считает цвета материалов)."""
    return tuple(x ** 2.2 for x in c)


def work_scene(name):
    """Своя сцена под предмет — сцену пользователя не трогаем."""
    sc = bpy.data.scenes.get(name) or bpy.data.scenes.new(name)
    for o in list(sc.collection.all_objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(sc.collection.children):
        bpy.data.collections.remove(c)
    return sc


def material(name, color, tex=None, rough=0.85, emission=None, tex_mix=0.7):
    """color — sRGB; при tex цвет умножается на текстуру (тон дерева без перерисовки текстуры)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = rough
    nt.links.new(bs.outputs[0], out.inputs[0])
    lin = (*srgb(color), 1.0)
    if tex:
        tn = nt.nodes.new('ShaderNodeTexImage')
        tn.image = bpy.data.images.load(TEX + tex, check_existing=True)
        # Волокна только меняют яркость: серое значение / средняя яркость текстуры → множитель ≈1.
        # Так оттенок остаётся ровно color (наложение по яркости тёмной текстуры уводило его в красный).
        import numpy as np
        px = np.empty(len(tn.image.pixels), dtype=np.float32)
        tn.image.pixels.foreach_get(px)
        px = px.reshape(-1, 4)[:, :3]
        mean = float((px @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)).mean()) or 0.5
        bw = nt.nodes.new('ShaderNodeRGBToBW')
        nt.links.new(tn.outputs['Color'], bw.inputs['Color'])
        gain = nt.nodes.new('ShaderNodeMath')
        gain.operation = 'MULTIPLY'
        gain.inputs[1].default_value = 1.0 / mean
        nt.links.new(bw.outputs['Val'], gain.inputs[0])
        mul = nt.nodes.new('ShaderNodeMixRGB')
        mul.blend_type = 'MULTIPLY'
        mul.inputs['Fac'].default_value = tex_mix
        mul.inputs['Color1'].default_value = lin
        nt.links.new(gain.outputs[0], mul.inputs['Color2'])
        nt.links.new(mul.outputs['Color'], bs.inputs['Base Color'])
    else:
        bs.inputs['Base Color'].default_value = lin
    if emission:
        bs.inputs['Emission Color'].default_value = (*srgb(emission), 1.0)
        bs.inputs['Emission Strength'].default_value = 3.0
    m.diffuse_color = lin
    return m


def new_object(col, name, bm, mats):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def add_cube(bm, size, center=(0, 0, 0), mi=0, matrix=None):
    """Кубоид в общий bmesh; matrix — поворот/сдвиг всей детали после размещения."""
    r = bmesh.ops.create_cube(bm, size=1.0)
    vs = r['verts']
    for v in vs:
        v.co = Vector((v.co.x * size[0] + center[0], v.co.y * size[1] + center[1], v.co.z * size[2] + center[2]))
        if matrix is not None:
            v.co = matrix @ v.co
    for f in {f for v in vs for f in v.link_faces}:
        f.material_index = mi
    return vs


def add_cyl(bm, r1, r2, h, center=(0, 0, 0), seg=10, mi=0, matrix=None, cap=True):
    """Цилиндр/конус вдоль Z: r1 — низ, r2 — верх."""
    res = bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=h)
    vs = res['verts']
    for v in vs:
        v.co = v.co + Vector(center)
        if matrix is not None:
            v.co = matrix @ v.co
    for f in {f for v in vs for f in v.link_faces}:
        f.material_index = mi
    return vs


def add_blob(bm, size, center, mi=0, matrix=None, subdiv=1):
    """Сплюснутая сфера (лист, капля воска)."""
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=0.5)
    vs = res['verts']
    for v in vs:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        if matrix is not None:
            v.co = matrix @ v.co
        v.co = v.co + Vector(center)
    for f in {f for v in vs for f in v.link_faces}:
        f.material_index = mi
    return vs


def add_torus(bm, R, r, center=(0, 0, 0), seg=16, ring=6, mi=0, matrix=None, arc=2 * math.pi):
    """Тор в плоскости XY (кольцо, ручка, обруч, верёвка): R — радиус кольца, r — толщина; arc < 2π — дуга."""
    closed = arc >= 2 * math.pi - 1e-6
    n = seg if closed else seg + 1
    rows = []
    for i in range(n):
        a = arc * i / seg
        c = Vector((math.cos(a) * R, math.sin(a) * R, 0))
        out = Vector((math.cos(a), math.sin(a), 0))
        row = []
        for j in range(ring):
            b = 2 * math.pi * j / ring
            p = c + out * (math.cos(b) * r) + Vector((0, 0, math.sin(b) * r))
            if matrix is not None:
                p = matrix @ p
            row.append(bm.verts.new(p + Vector(center)))
        rows.append(row)
    faces = []
    for i in range(n if closed else n - 1):
        r0, r1 = rows[i], rows[(i + 1) % n]
        for j in range(ring):
            f = bm.faces.new((r0[j], r1[j], r1[(j + 1) % ring], r0[(j + 1) % ring]))
            f.material_index = mi
            faces.append(f)
    if not closed:
        for row in (rows[0], rows[-1]):
            f = bm.faces.new(row if row is rows[-1] else list(reversed(row)))
            f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return [v for row in rows for v in row]


def board(col, name, size, loc, mat, cuts=(0, 0, 0), warp=None, rot=(0, 0, 0)):
    """Доска с разрезами (для изгиба) и функцией warp(co, size) → co в локальных метрах."""
    bm = bmesh.new()
    add_cube(bm, size)
    for axis, n in enumerate(cuts):
        for i in range(1, n + 1):
            t = -size[axis] / 2 + size[axis] * i / (n + 1)
            co = [0.0, 0.0, 0.0]
            co[axis] = t
            no = [0.0, 0.0, 0.0]
            no[axis] = 1.0
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    if warp:
        for v in bm.verts:
            v.co = warp(v.co.copy(), size)
    ob = new_object(col, name, bm, [mat])
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def bevel(ob, width=0.006, segments=2):
    m = ob.modifiers.new("Bevel", 'BEVEL')
    m.width = width
    m.segments = segments
    m.limit_method = 'ANGLE'
    m.harden_normals = False
    return m


def box_uv(ob, grain=2, scale=1.0, offset=(0.0, 0.0)):
    """Коробочная развёртка в метрах (1 UV = 1 м), волокна текстуры (V) — вдоль оси grain."""
    me = ob.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    for p in me.polygons:
        ax = max(range(3), key=lambda i: abs(p.normal[i]))
        oth = [i for i in range(3) if i != ax]
        if grain in oth:
            vax, uax = grain, [i for i in oth if i != grain][0]
        else:
            uax, vax = oth
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co[uax] * scale + offset[0], co[vax] * scale + offset[1])


def shear_all(objs, lean_x):
    """Общий крен предмета: x += lean_x * z (в мировых координатах) — «кривизна» без поломки стыков."""
    for ob in objs:
        mw = ob.matrix_world.copy()
        inv = mw.inverted()
        for v in ob.data.vertices:
            w = mw @ v.co
            w.x += lean_x * w.z
            v.co = inv @ w


def rot_matrix(rx=0.0, ry=0.0, rz=0.0, loc=(0, 0, 0)):
    return Matrix.Translation(Vector(loc)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X')


def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def render_views(sc, target, dist, views, out_prefix, res=(900, 1100), height=0.35):
    """Камера и свет только в рабочей сцене; views — список углов вокруг Z (0 = спереди)."""
    col = sc.collection
    cam = bpy.data.objects.get("FL_Cam") or bpy.data.objects.new("FL_Cam", bpy.data.cameras.new("FL_Cam"))
    if cam.name not in col.objects:
        col.objects.link(cam)
    cam.data.lens = 50
    sun = bpy.data.objects.get("FL_Sun") or bpy.data.objects.new("FL_Sun", bpy.data.lights.new("FL_Sun", 'SUN'))
    if sun.name not in col.objects:
        col.objects.link(sun)
    sun.data.energy = 4.0
    sun.data.angle = math.radians(8)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    if sc.world is None:
        sc.world = bpy.data.worlds.new("FL_World")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (1, 1, 1, 1)
    bg.inputs[1].default_value = 0.65
    sc.camera = cam
    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            pass
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    paths = []
    for i, yaw in enumerate(views):
        a = math.radians(yaw)
        cam.location = Vector(target) + Vector((math.sin(a) * dist, -math.cos(a) * dist, dist * height + 0.0))
        look_at(cam, target)
        sc.render.filepath = f"{out_prefix}_{i}.png"
        with bpy.context.temp_override(scene=sc):
            bpy.ops.render.render(write_still=True, scene=sc.name)
        paths.append(sc.render.filepath)
    return paths


# ----------------------------------------------------------------------------------------------------------------
# Контур-предпросмотр и запекание в одну текстуру для Unity
# ----------------------------------------------------------------------------------------------------------------

def ink_preview(objs, width, color=(0.05, 0.04, 0.05)):
    """Вывернутая оболочка, как шейдер Outline3D в игре. Только для рендера в Blender — в FBX не идёт
    (в игре контур вешает WorldInk3D вторым материалом)."""
    ink = bpy.data.materials.get("FL_InkPreview") or bpy.data.materials.new("FL_InkPreview")
    ink.use_nodes = True
    bs = ink.node_tree.nodes.get("Principled BSDF")
    bs.inputs['Base Color'].default_value = (*srgb(color), 1)
    bs.inputs['Roughness'].default_value = 1.0
    ink.use_backface_culling = True
    for ob in objs:
        if ob.type != 'MESH':
            continue
        if ink.name not in [m.name for m in ob.data.materials if m]:
            ob.data.materials.append(ink)
        md = ob.modifiers.get("InkPreview") or ob.modifiers.new("InkPreview", 'SOLIDIFY')
        md.thickness = width
        md.offset = 1.0
        md.use_flip_normals = True
        md.use_rim = False
        md.use_even_offset = True
        md.material_offset = len(ob.data.materials) - 1 - 0  # все грани оболочки → последний слот (контур)
        md.material_offset_rim = md.material_offset
        md.show_render = True
        md.show_viewport = True


def set_ink(objs, on):
    for ob in objs:
        md = ob.modifiers.get("InkPreview") if ob.type == 'MESH' else None
        if md:
            md.show_render = on
            md.show_viewport = on


def bake_to_atlas(src_objs, name, out_dir, tex=2048, ao_strength=0.55, ao_distance=0.25, margin=8, parts=None, turn_deg=180.0,
                  meta=None, origin=(0.0, 0.0, 0.0)):
    """Склеить предмет в один меш, развернуть в атлас и запечь цвет + мягкие тени (AO) в одну текстуру.
    parts — {"Frame": [объекты], "Contents": [...]}: после запекания сетка делится на эти части (общая текстура),
    чтобы в Unity у каждой был свой контур. Без parts — одна сетка (формат GeneratedProps3D).
    Результат — <out_dir>/<name>.fbx и <name>_BaseColor.png."""
    import os

    import numpy as np
    set_ink(src_objs, False)
    sc = bpy.data.scenes.get(name + "_Game") or bpy.data.scenes.new(name + "_Game")
    for o in list(sc.collection.all_objects):
        bpy.data.objects.remove(o, do_unlink=True)
    wins = bpy.context.window_manager.windows
    win = bpy.context.window or (wins[0] if len(wins) else None)   # в фоновом Blender (-b) окна нет
    prev_scene = win.scene if win else None
    if win:
        win.scene = sc
    wkw = {"window": win} if win else {}
    vl = sc.view_layers[0]
    # граф именно сцены предмета: граф контекста в фоновом Blender её не содержит — модификаторы (фаски) не применялись
    dg = sc.view_layers[0].depsgraph if src_objs and src_objs[0].name in sc.objects else None
    if dg is None:
        src_scene = src_objs[0].users_scene[0]
        dg = src_scene.view_layers[0].depsgraph
    dg.update()
    # склейка без операторов: общий bmesh, слоты материалов сводятся в один список
    bm = bmesh.new()
    part_layer = bm.faces.layers.int.new("part")
    part_names = list(parts.keys()) if parts else [name]
    part_of = {o.name: i for i, k in enumerate(part_names) for o in (parts[k] if parts else src_objs)}
    mats = []
    for ob in src_objs:
        if ob.type != 'MESH':
            continue
        ev = ob.evaluated_get(dg)
        tmp = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
        tmp.transform(ob.matrix_world)
        remap = []
        for m in tmp.materials:
            if m is None or m.name.startswith("FL_InkPreview"):   # контур-предпросмотр в игру не идёт
                remap.append(0)
                continue
            if m not in mats:
                mats.append(m)
            remap.append(mats.index(m))
        n0 = len(bm.faces)
        bm.from_mesh(tmp)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[n0:]:
            f.material_index = remap[f.material_index] if remap else 0
            f[part_layer] = part_of.get(ob.name, 0)
        bpy.data.meshes.remove(tmp)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    # Лицо предмета в Blender смотрит в −Y; после FBX в Unity оно оказалось бы спиной к камере — разворот по Z
    turn = Matrix.Rotation(math.radians(turn_deg), 4, 'Z') @ Matrix.Translation(-Vector(origin))
    me.transform(turn)   # origin — точка хвата/опоры (у ручных предметов) → начало координат
    obj = bpy.data.objects.new(name, me)
    sc.collection.objects.link(obj)

    def ctx(**kw):
        return bpy.context.temp_override(**wkw, scene=sc, view_layer=vl, active_object=obj, object=obj,
                                         selected_objects=[obj], selected_editable_objects=[obj], **kw)
    for o in vl.objects:
        o.select_set(o == obj)
    vl.objects.active = obj
    me = obj.data
    if not me.uv_layers:                      # у однотонных деталей развёртки нет — для запекания хватит пустой
        me.uv_layers.new(name="UVMap")
    src_uv = me.uv_layers.get("UVMap") or me.uv_layers[0]
    src_uv.active_render = True
    atlas = me.uv_layers.new(name="Atlas")
    me.uv_layers.active = atlas
    with ctx():
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.003)
        bpy.ops.object.mode_set(mode='OBJECT')

    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.render.bake.margin = margin

    def bake_into(img, btype, samples, **kw):
        for m in me.materials:
            nt = m.node_tree
            n = nt.nodes.get("FL_BakeTarget") or nt.nodes.new('ShaderNodeTexImage')
            n.name = "FL_BakeTarget"
            n.image = img
            nt.nodes.active = n
        sc.cycles.samples = samples
        with ctx():
            bpy.ops.object.bake(type=btype, **kw)

    col_img = bpy.data.images.new(name + "_col", tex, tex, alpha=False)
    ao_img = bpy.data.images.new(name + "_ao", tex, tex, alpha=False)
    ao_img.colorspace_settings.name = 'Non-Color'
    bake_into(col_img, 'DIFFUSE', 1, pass_filter={'COLOR'})
    sc.world = sc.world or bpy.data.worlds.new("FL_BakeWorld")
    bpy.data.worlds[sc.world.name].light_settings.distance = ao_distance
    bake_into(ao_img, 'AO', 24)
    col = np.empty(tex * tex * 4, np.float32)
    col_img.pixels.foreach_get(col)
    ao = np.empty(tex * tex * 4, np.float32)
    ao_img.pixels.foreach_get(ao)
    col = col.reshape(-1, 4)
    ao = ao.reshape(-1, 4)[:, :1]
    col[:, :3] *= 1.0 - ao_strength * (1.0 - ao)        # углы, щели между книгами, глубина полок — темнее
    out = bpy.data.images.new(name + "_BaseColor", tex, tex, alpha=False)
    out.pixels.foreach_set(col.ravel())
    os.makedirs(out_dir, exist_ok=True)
    out.filepath_raw = os.path.join(out_dir, name + "_BaseColor.png")
    out.file_format = 'PNG'
    out.save()

    # один материал с атласом, одна развёртка
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o_ = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = 0.9
    tn = nt.nodes.new('ShaderNodeTexImage')
    tn.image = out
    nt.links.new(tn.outputs['Color'], bs.inputs['Base Color'])
    nt.links.new(bs.outputs[0], o_.inputs[0])
    me.materials.clear()
    me.materials.append(m)
    for p in me.polygons:
        p.material_index = 0
    me.uv_layers.remove(me.uv_layers["UVMap"])
    me.uv_layers["Atlas"].active_render = True
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    # деление на части по слою «part»
    out_objs = [obj]
    if parts:
        out_objs = []
        for i, pn in enumerate(part_names):
            bmp = bmesh.new()
            bmp.from_mesh(me)
            lay = bmp.faces.layers.int.get("part")
            bmesh.ops.delete(bmp, geom=[f for f in bmp.faces if f[lay] != i], context='FACES')
            mp = bpy.data.meshes.new(pn)
            bmp.to_mesh(mp)
            bmp.free()
            mp.materials.append(m)
            op = bpy.data.objects.new(pn, mp)
            sc.collection.objects.link(op)
            out_objs.append(op)
        bpy.data.objects.remove(obj, do_unlink=True)
    for o in sc.collection.all_objects:
        o.select_set(o in out_objs)
    vl.objects.active = out_objs[0]
    with bpy.context.temp_override(**wkw, scene=sc, view_layer=vl, active_object=out_objs[0], object=out_objs[0],
                                   selected_objects=out_objs, selected_editable_objects=out_objs):
        bpy.ops.export_scene.fbx(filepath=os.path.join(out_dir, name + ".fbx"), use_selection=True, object_types={'MESH'},
                                 mesh_smooth_type='FACE', apply_scale_options='FBX_SCALE_ALL', path_mode='STRIP',
                                 bake_space_transform=True)
    for img in (col_img, ao_img):
        bpy.data.images.remove(img)
    if win:
        win.scene = prev_scene
    if meta is not None:
        # Точки крепления (огонь, хват) — в координатах Unity (как FBX после разворота и смены осей)
        import json

        def to_unity(p):
            q = turn @ Vector(p)
            return [round(-q.x, 4), round(q.z, 4), round(-q.y, 4)]
        out = dict(meta)
        out["sockets"] = {k: to_unity(v) for k, v in meta.get("sockets", {}).items()}
        with open(os.path.join(out_dir, name + ".json"), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
    set_ink(src_objs, True)
    return {"fbx": os.path.join(out_dir, name + ".fbx"), "tris": tris, "parts": [o.name for o in out_objs], "scene": sc.name}


def finish(sc, name, P, frame_prefixes, concept_dir, target, dist, views=(-28, 28), height=0.3, version="v1",
           export=False, meta=None, origin=(0.0, 0.0, 0.0), res=(900, 1100), glow_prefixes=()):
    """Общий конец скрипта предмета: контур-предпросмотр (каркас толстый, остальное тонкое), рендеры для сравнения
    с концептом и, если export, запекание и FBX в Assets/Art/Generated/Furniture/<name>/.
    frame_prefixes — имена объектов внешнего силуэта (толстый контур); пусто — всё тонкое (мелкие предметы).
    glow_prefixes — светящиеся объекты (руна, варево): отдельная часть «Glow», в Unity — излучение без контура (2026-11-30)."""
    objs = [o for o in sc.collection.all_objects if o.type == 'MESH']
    glow = [o for o in objs if glow_prefixes and o.name.startswith(tuple(glow_prefixes))]
    frame = [o for o in objs if frame_prefixes and o.name.startswith(tuple(frame_prefixes)) and o not in glow]
    fine = [o for o in objs if o not in frame and o not in glow]
    ink_preview(frame, P.get('ink', 0.05))
    ink_preview(fine, P.get('ink_fine', 0.012))
    out = {"objects": len(objs)}
    out["renders"] = render_views(sc, target, dist, list(views), f"{concept_dir}/blender_{version}", res=res, height=height)
    if export:
        parts = {"Frame": frame, "Contents": fine} if frame and fine else None
        if glow:   # свечение — всегда отдельной частью; остальные части — только непустые
            parts = {k: v for k, v in (("Frame", frame), ("Contents", fine), ("Glow", glow)) if v}
        out["export"] = bake_to_atlas(objs, name, ROOT + "/Assets/Art/Generated/Furniture/" + name, parts=parts,
                                      meta=meta if meta is not None else {}, origin=origin)
    return out


def want_export():
    """Выгрузка: из живого Blender — EXPORT=True в globals запуска; из фонового — аргумент --export после «--»."""
    import sys
    import __main__
    return bool(getattr(__main__, "EXPORT", False)) or "--export" in sys.argv
