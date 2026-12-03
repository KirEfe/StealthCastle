# Героиня v2: общее для вещей одежды (07_PIPELINE §9.1). Подключается из скриптов вещей:
#   exec(open(r"<repo>/Tools/Blender/heroine_v2_outfit_lib.py", encoding="utf8").read())
# Что здесь: кости тела по имени, веса с тела (ближайшая точка, барицентрически), привязка к скелету, материал,
# кромка-«подворот» вместо полной толщины (дешевле вдвое), роспись (через heroine_v2_paint), проверка протыканий
# в позах (присед, шаг, поднятая рука) и рендер «спереди/сбоку/сзади» для сверки с концептом.
import bpy, bmesh, math, os, sys, json
import numpy as np
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc

REPO = r"C:\Unity_Projects\StealthCastle"
PFX = "mixamorig:"
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def body():
    return bpy.data.objects["Heroine_Body"]


def rig():
    return bpy.data.objects["Heroine_Rig"]


def bh(name):
    """голова кости (мировые координаты, поза покоя)"""
    r = rig(); return r.matrix_world @ r.data.bones[(PFX + name) if not name.startswith(("skirt_", "cloak_", "hat_", "bag_", "broom_")) else name].head_local


def bt(name):
    r = rig(); return r.matrix_world @ r.data.bones[PFX + name].tail_local


def rest():
    for b in rig().pose.bones:
        b.matrix_basis.identity()
    bpy.context.view_layer.update()


def replace_obj(name, me):
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def select_only(o):
    for x in bpy.context.view_layer.objects:
        x.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True)


def flip_outward(me, center_fn):
    """нормали наружу от оси (center_fn(co) -> точка оси)"""
    out = sum(1 for f in me.polygons if (f.center - center_fn(f.center)).dot(f.normal) > 0)
    if out < len(me.polygons) / 2:
        for f in me.polygons:
            f.flip()


def body_weights_fn(src=None, only=None):
    """функция: мировая точка -> {кость: вес} с ближайшей грани тела (src), барицентрически.
    only — фильтр имён костей (например, без пальцев)."""
    src = src or body()
    dg = bpy.context.evaluated_depsgraph_get()
    rest()
    bvh = BVHTree.FromObject(src, dg, deform=False)
    me = src.data
    gi = {g.index: g.name for g in src.vertex_groups}
    vw = [{gi[g.group]: g.weight for g in v.groups} for v in me.vertices]
    imw = src.matrix_world.inverted()

    def f(w):
        loc, nrm, fi, dist = bvh.find_nearest(imw @ w)
        poly = me.polygons[fi]
        cos = [me.vertices[i].co for i in poly.vertices]
        ws = poly_3d_calc(cos, loc)
        acc = {}
        for i, x in zip(poly.vertices, ws):
            for n, y in vw[i].items():
                if only is None or only(n):
                    acc[n] = acc.get(n, 0) + x * y
        return acc
    return f


def set_weights(o, per_vertex, keep=4):
    """per_vertex: список {кость: вес}; нормирование, не больше keep костей на вершину (Unity берёт 4)"""
    for g in list(o.vertex_groups):
        o.vertex_groups.remove(g)
    clean = []
    for d in per_vertex:
        top = sorted(((n, x) for n, x in d.items() if x > 0.004), key=lambda kv: -kv[1])[:keep]
        t = sum(x for _, x in top) or 1
        clean.append({n: x / t for n, x in top})
    names = sorted({n for d in clean for n in d})
    vg = {n: o.vertex_groups.new(name=n) for n in names}
    for i, d in enumerate(clean):
        for n, x in d.items():
            vg[n].add([i], x, "REPLACE")
    return len(names)


def weights_from_body(o, src=None, only=None):
    f = body_weights_fn(src, only)
    mw = o.matrix_world
    return set_weights(o, [f(mw @ v.co) for v in o.data.vertices])


def attach(o, mat_name):
    """родитель — скелет, модификатор Armature, один материал"""
    r = rig()
    o.parent = r; o.matrix_parent_inverse = r.matrix_world.inverted()
    am = o.modifiers.get("Armature") or o.modifiers.new("Armature", "ARMATURE"); am.object = r
    mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    o.data.materials.clear(); o.data.materials.append(mat)
    for f in o.data.polygons:
        f.use_smooth = True
    return mat


def smart_uv(o, angle=1.15, margin=0.01):
    select_only(o)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=angle, island_margin=margin)
    bpy.ops.object.mode_set(mode="OBJECT")


def solidify(o, thickness, offset=-1.0, rim=True):
    select_only(o)
    so = o.modifiers.new("sol", "SOLIDIFY"); so.thickness = thickness; so.offset = offset
    so.use_rim = rim; so.use_even_offset = True
    bpy.ops.object.modifier_apply(modifier="sol")


def lip(o, thickness=0.004, depth=0.015):
    """кромка-подворот вместо полной толщины: от края ткани — торец (внутрь по нормали на thickness) и полоса изнанки
    шириной depth вглубь вещи. На срезе (ворот, манжета, край плаща) видна толщина и изнанка, граней втрое меньше,
    чем у Solidify на всю вещь."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
    edges = [e for e in bm.edges if e.is_boundary]
    bverts = {v for e in edges for v in e.verts}
    info = {}
    for v in bverts:
        inner = [e.other_vert(v) for e in v.link_edges if not e.is_boundary]
        d = (sum((x.co for x in inner), Vector()) / len(inner) - v.co) if inner else -v.normal
        d = d - v.normal * d.dot(v.normal)
        info[v] = (v.normal.copy(), d.normalized() if d.length > 1e-6 else Vector((0, 0, 0)))
    lay = bm.faces.layers.int.get("lip") or bm.faces.layers.int.new("lip")
    r = bmesh.ops.extrude_edge_only(bm, edges=edges)
    for g in r["geom"]:
        if isinstance(g, bmesh.types.BMFace):
            g[lay] = 1
    m1 = {}
    for g in r["geom"]:
        if isinstance(g, bmesh.types.BMVert):
            src = [e.other_vert(g) for e in g.link_edges if e.other_vert(g) in info]
            if src:
                n, d = info[src[0]]; g.co = src[0].co - n * thickness; m1[g] = (n, d)
    e2 = [e for e in bm.edges if e.is_boundary]
    r2 = bmesh.ops.extrude_edge_only(bm, edges=e2)
    for g in r2["geom"]:
        if isinstance(g, bmesh.types.BMFace):
            g[lay] = 1
    for g in r2["geom"]:
        if isinstance(g, bmesh.types.BMVert):
            src = [e.other_vert(g) for e in g.link_edges if e.other_vert(g) in m1]
            if src:
                n, d = m1[src[0]]; g.co = src[0].co + d * depth
    bm.to_mesh(o.data); bm.free()


def ring_loop(bm, verts, center, normal, bvh_world, gap, rmin=0.0):
    """ровный край: вершины края кладутся в плоскость (center, normal) на расстояние «тело + gap» от оси.
    Край зоны тела рваный (зона — по граням), а ворот, манжета и голенище должны быть ровными."""
    n = normal.normalized()
    for v in verts:
        d = v.co - center; d = d - n * d.dot(n)
        if d.length < 1e-6:
            continue
        d.normalize()
        h = bvh_world.ray_cast(center, d, 1.0)
        r = (h[0] - center).length if h[0] is not None else (v.co - center).length
        v.co = center + d * max(r + gap, rmin)


def body_bvh_world():
    """BVH тела в мировых координатах (поза покоя)"""
    b = body(); me = b.data
    return BVHTree.FromPolygons([b.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])


def body_zone_bmesh(zones, keep=None):
    """bmesh из граней зон тела (мировые координаты, без весов). keep(face_center, zone) — доп. отбор."""
    b = body(); me = b.data
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(b.matrix_world)
    for lay in list(bm.verts.layers.deform):
        bm.verts.layers.deform.remove(lay)
    zn = [m.name.replace("Heroine_Body_", "") for m in me.materials]
    kill = []
    for f in bm.faces:
        z = zn[f.material_index]
        ok = z in zones if keep is None else keep(f.calc_center_median(), z)
        if not ok:
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    # сетка сервиса разрезана по швам развёртки: сварить, иначе у вещи трещины и лишние «края»
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    for f in bm.faces:
        f.material_index = 0
    return bm


def relax(bm, bvw, gap_fn, iters, pick=lambda v: True, k=0.5):
    """сглаживание + выталкивание из тела: ткань/кожа перекрывает впадины (пальцы, грудь, лопатки)"""
    border = {v for e in bm.edges if e.is_boundary for v in e.verts}
    vs = [v for v in bm.verts if v not in border and pick(v)]
    for _ in range(iters):
        new = {v: v.co * (1 - k) + sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) * k for v in vs}
        for v, c in new.items():
            v.co = c
        push_out(bm, bvw, gap_fn)


def push_out(bm, bvw, gap_fn):
    """каждая вершина не ближе gap_fn(co) к телу (по нормали ближайшей точки)"""
    for v in bm.verts:
        loc, nrm, fi, dist = bvw.find_nearest(v.co)
        d = (v.co - loc).dot(nrm); g = gap_fn(v.co)
        if d < g:
            v.co = v.co + nrm * (g - d)


def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


# ---------- роспись (палитра и мазки — как у тела и юбки, heroine_v2_paint.py)
_PAINT = None


def paint_ns():
    global _PAINT
    if _PAINT is None:
        g = {"__name__": "paint", "PAINT_RUN": False}
        exec(open(REPO + r"\Tools\Blender\heroine_v2_paint.py", encoding="utf8").read(), g)
        _PAINT = g
    return _PAINT


def paint_item(o, color_fn, size, seed, out_dir, ao=True, ao_exclude=()):
    """color_fn(P, N, M) -> цвета (линейные 0–1) на тексели; плоские цвета + мазки + мягкий AO; PNG и узел в материале"""
    g = paint_ns(); g["OUT"] = out_dir
    att = o.data.attributes.get("lip")
    tmp = []
    if att is not None:            # M = значение метки грани (1 — кромка-подворот/изнанка, 2… — части вещи), 0 — лицо
        vals = [0] * len(o.data.polygons); att.data.foreach_get("value", vals)
        tmp = [bpy.data.materials.new("_lip%d" % i) for i in range(max(vals))]
        for m in tmp:
            o.data.materials.append(m)
        for f, x in zip(o.data.polygons, vals):
            f.material_index = x
    I, P, N, M = g["raster_mat"](o, size)
    if att is not None:
        for f in o.data.polygons:
            f.material_index = 0
        for m in tmp:
            o.data.materials.pop(index=1); bpy.data.materials.remove(m)
    col = color_fn(P, N, M)
    tex, f = g["splat"](size, I, col)
    # AO без тела под вещью: тело под ней спрятано (зоны), а грани в 3–8 мм от тела дают в AO чёрные пятна
    hid = [x for x in (bpy.data.objects.get(n) for n in ao_exclude) if x and not x.hide_render]
    for x in hid:
        x.hide_render = True
    try:
        aom = g["bake_ao"](o, size) if ao else np.ones((size, size), np.float32)
    finally:
        for x in hid:
            x.hide_render = False
    tex = g["finish"](tex, f, aom, seed, size)
    name = o.name + "_BaseColor"
    im = g["save"](name, tex)
    mat = o.data.materials[0]; nt = mat.node_tree
    for n in [n for n in nt.nodes if n.type == "TEX_IMAGE"]:
        nt.nodes.remove(n)
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = im
    nt.links.new(tn.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return im.filepath_raw


def lin(c):
    return paint_ns()["lin"](c)


# ---------- позы проверки (кости Mixamo, повороты в локальных осях кости, градусы)
POSES = {
    "crouch": {"LeftUpLeg": (-95, 0, 0), "RightUpLeg": (-95, 0, 0), "LeftLeg": (120, 0, 0), "RightLeg": (120, 0, 0),
               "LeftFoot": (-25, 0, 0), "RightFoot": (-25, 0, 0), "Spine": (20, 0, 0), "Spine1": (10, 0, 0)},
    "step": {"LeftUpLeg": (-45, 0, 0), "LeftLeg": (40, 0, 0), "RightUpLeg": (25, 0, 0), "RightLeg": (15, 0, 0),
             "LeftArm": (0, 0, 0), "RightArm": (0, 0, 0)},
    "arm_up": {"LeftArm": (0, 0, -120), "RightShoulder": (0, 0, 0), "LeftForeArm": (0, 0, -20)},
}


def set_pose(name):
    rest()
    if name in (None, "rest"):
        return
    r = rig()
    for b, (x, y, z) in POSES[name].items():
        pb = r.pose.bones[PFX + b]
        pb.rotation_mode = "XYZ"; pb.rotation_euler = Euler((math.radians(x), math.radians(y), math.radians(z)))
    bpy.context.view_layer.update()


def posed_mesh_world(o):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg); me = ev.to_mesh()
    co = [o.matrix_world @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    mats = [p.material_index for p in me.polygons]
    ev.to_mesh_clear()
    return co, polys, mats


def poke(inner, outer, inner_mask=None, near=0.05, tol=0.0015):
    """сколько вершин inner (видимых: inner_mask(vertex_index, material_names)) выходит наружу outer в текущей позе.
    Вершина «снаружи», если ближайшая точка outer ближе near и вершина по нормали outer дальше tol."""
    co_o, polys_o, _ = posed_mesh_world(outer)
    bvh = BVHTree.FromPolygons(co_o, polys_o)
    co_i, polys_i, mats_i = posed_mesh_world(inner)
    vis = set()
    for p, m in zip(polys_i, mats_i):
        if inner_mask is None or inner_mask(m):
            vis.update(p)
    bad = []
    for i in vis:
        loc, nrm, fi, d = bvh.find_nearest(co_i[i], near)
        if loc is not None and (co_i[i] - loc).dot(nrm) > tol:
            bad.append(i)
    return bad, co_i


# ---------- рендер для сверки (Workbench, текстура, орто-камера)
HIDES = {"Heroine_Upper_Blouse": ("Z_Torso", "Z_Arms"), "Heroine_Lower_Skirt": ("Z_Hips",), "Heroine_Feet_Boots": ("Z_Feet",)}


def render_views(path, objs, views=("front", "side", "back"), res=(420, 760), center=None, ortho=1.9, pose=None, light="STUDIO"):
    sc = bpy.context.scene
    hide = {z for o in objs for z in HIDES.get(o, ())}
    if hide and "Heroine_Body" in objs:   # зоны тела под одеждой — невидимы (как в игре)
        b = body(); tmp = b.copy(); tmp.data = b.data.copy(); tmp.name = "_body_vis"
        sc.collection.objects.link(tmp)
        bm = bmesh.new(); bm.from_mesh(tmp.data)
        dead = [f for f in bm.faces if any(tmp.data.materials[f.material_index].name.endswith(z) for z in hide)]
        bmesh.ops.delete(bm, geom=dead, context="FACES"); bm.to_mesh(tmp.data); bm.free()
        objs = [x for x in objs if x != "Heroine_Body"] + ["_body_vis"]
    vis = {o.name: o.hide_render for o in bpy.data.objects}
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.hide_render = o.name not in objs
    set_pose(pose)
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light = light; sh.color_type = "TEXTURE"; sh.show_object_outline = True; sh.show_shadows = False
    sh.show_cavity = False
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.world = sc.world or bpy.data.worlds.new("W")
    cam_d = bpy.data.cameras.new("_cam"); cam_d.type = "ORTHO"; cam_d.ortho_scale = ortho
    cam = bpy.data.objects.new("_cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
    c = Vector(center or (0, 0, 0.84))
    dirs = {"front": Vector((0, -1, 0)), "back": Vector((0, 1, 0)), "side": Vector((1, 0, 0)), "side_l": Vector((-1, 0, 0)),
            "iso": Vector((1, -1, 1.1)).normalized(), "iso_back": Vector((-1, 1, 1.1)).normalized(), "top": Vector((0, -0.25, 1)).normalized()}
    imgs = []
    tmp = os.path.join(os.path.dirname(path), "_v.png")
    for v in views:
        d = dirs[v]
        cam.location = c + d * 6
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tmp, check_existing=False)
        a = np.array(im.pixels[:], np.float32).reshape(res[1], res[0], 4)
        bpy.data.images.remove(im)
        imgs.append(a)
    os.remove(tmp)
    out = np.concatenate(imgs, 1)
    im = bpy.data.images.new("_out", out.shape[1], out.shape[0])
    im.pixels[:] = out.ravel(); im.filepath_raw = path; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)
    bpy.data.objects.remove(cam); bpy.data.cameras.remove(cam_d)
    for o in bpy.data.objects:
        if o.name in vis:
            o.hide_render = vis[o.name]
    t = bpy.data.objects.get("_body_vis")
    if t:
        me = t.data; bpy.data.objects.remove(t); bpy.data.meshes.remove(me)
    rest()
    return path


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def report(tag, d):
    print(tag + ">", json.dumps(d, ensure_ascii=False))
