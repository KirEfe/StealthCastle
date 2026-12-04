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


def solidify(o, thickness, offset=-1.0, rim=True, even=True, clamp=0.0):
    """clamp > 0 — ограничить толщину у острых/вырожденных вершин (у смятой ткани «ровная толщина» выстреливала иглами)"""
    select_only(o)
    so = o.modifiers.new("sol", "SOLIDIFY"); so.thickness = thickness; so.offset = offset
    so.use_rim = rim; so.use_even_offset = even; so.thickness_clamp = clamp
    bpy.ops.object.modifier_apply(modifier="sol")


def thicken(o, thickness, smooth=4):
    """толщина ткани наружу от сетки — вместо Solidify для смятой ткани: сдвиг идёт по СГЛАЖЕННЫМ нормалям вершин.
    У Solidify нормаль вершины на открытом крае считается по 1–2 граням и скачет от вершины к вершине — срез выходил
    зубцами и «бахромой» (плащ, 2026-12-04). Развёртка наружной стороны и торца — та же, что у исходной"""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
    uvl = bm.loops.layers.uv.active
    n = {v: v.normal.copy() for v in bm.verts}
    for _ in range(int(smooth)):
        n = {v: ((n[v] + sum((n[e.other_vert(v)] for e in v.link_edges), Vector()) / max(len(v.link_edges), 1)).normalized()
                 if v.link_edges else n[v]) for v in bm.verts}
    verts, faces = list(bm.verts), list(bm.faces)
    border = [(e.verts[0], e.verts[1]) for e in bm.edges if e.is_boundary]
    vuv = {}
    if uvl:
        for a_, b_ in border:
            for v in (a_, b_):
                if v not in vuv:
                    vuv[v] = next(l[uvl].uv.copy() for l in v.link_loops)
    vmap = bmesh.ops.duplicate(bm, geom=verts + list(bm.edges) + faces)["vert_map"]
    for v in verts:
        vmap[v].co = v.co + n[v] * thickness
    bmesh.ops.reverse_faces(bm, faces=faces)          # исходная сторона становится изнанкой
    for a_, b_ in border:
        f = bm.faces.new((a_, b_, vmap[b_], vmap[a_])); f.smooth = True
        if uvl:
            for l, src in zip(f.loops, (a_, b_, b_, a_)):
                l[uvl].uv = vuv[src]
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(o.data); bm.free(); o.data.update()


def lip(o, thickness=0.004, depth=0.015, pick=None, sharp=False, smooth=0):
    """кромка-подворот вместо полной толщины: от края ткани — торец (внутрь по нормали на thickness) и полоса изнанки
    шириной depth вглубь вещи. На срезе (ворот, манжета, край плаща) видна толщина и изнанка, граней втрое меньше,
    чем у Solidify на всю вещь. pick(ребро) — отбор рёбер края (например, без ворота); sharp — рёбра кромки жёсткие
    (без этого сглаживание нормалей размывает срез в «подушку»)."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
    edges = [e for e in bm.edges if e.is_boundary and (pick is None or pick(e))]
    bverts = {v for e in edges for v in e.verts}
    info = {}
    for v in bverts:
        inner = [e.other_vert(v) for e in v.link_edges if not e.is_boundary]
        d = (sum((x.co for x in inner), Vector()) / len(inner) - v.co) if inner else -v.normal
        d = d - v.normal * d.dot(v.normal)
        info[v] = (v.normal.copy(), d.normalized() if d.length > 1e-6 else Vector((0, 0, 0)))
    # smooth: нормаль и направление подворота сглаживаются вдоль края — на смятой ткани нормаль краевой вершины скачет,
    # и кромка выходила зубцами (плащ в Unity, 2026-12-04)
    for _ in range(int(smooth)):
        new = {}
        for v in bverts:
            nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary and e.other_vert(v) in info]
            if len(nb) < 2:
                new[v] = info[v]; continue
            n_ = (info[v][0] * 2 + sum((info[x][0] for x in nb), Vector())).normalized()
            d_ = info[v][1] * 2 + sum((info[x][1] for x in nb), Vector())
            new[v] = (n_, d_.normalized() if d_.length > 1e-6 else info[v][1])
        info = new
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
    # второй шаг — только от дальнего края торца (при отборе рёбер у полосы есть ещё и боковые края)
    e2 = [e for e in bm.edges if e.is_boundary] if pick is None else \
        [g for g in r["geom"] if isinstance(g, bmesh.types.BMEdge) and all(v in m1 for v in g.verts)]
    if sharp:
        for e in edges + e2:
            e.smooth = False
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
IDLE_ARM = 30  # опускание рук от А-позы покоя к idle игры (локальная X плеча; Z у этого скелета — мах вперёд-назад)
POSES = {
    "crouch": {"LeftUpLeg": (-95, 0, 0), "RightUpLeg": (-95, 0, 0), "LeftLeg": (120, 0, 0), "RightLeg": (120, 0, 0),
               "LeftFoot": (-25, 0, 0), "RightFoot": (-25, 0, 0), "Spine": (20, 0, 0), "Spine1": (10, 0, 0)},
    "step": {"LeftUpLeg": (-45, 0, 0), "LeftLeg": (40, 0, 0), "RightUpLeg": (25, 0, 0), "RightLeg": (15, 0, 0),
             "LeftArm": (0, 0, 0), "RightArm": (0, 0, 0)},
    "arm_up": {"LeftArm": (0, 0, -120), "RightShoulder": (0, 0, 0), "LeftForeArm": (0, 0, -20)},
    # руки вдоль тела, как idle в игре (из А-позы покоя): здесь видно, как слои одежды на плечах ложатся друг на друга
    "idle": {"LeftArm": (-IDLE_ARM, 0, 0), "RightArm": (-IDLE_ARM, 0, 0)},
    # приближение игрового idle (анимация в Unity): кроме рук опущены плечевые кости и наклонена спина. Здесь ломались веса
    # плаща, которых в позе idle не видно (осколки у пелерины, рубаха сквозь полотнище на лопатках, 2026-12-04)
    "idle_game": {"LeftArm": (-48, 0, 12), "RightArm": (-48, 0, 12), "LeftShoulder": (-12, 0, 0), "RightShoulder": (-12, 0, 0),
                  "Spine": (10, 0, 0), "Spine1": (8, 0, 0), "Spine2": (4, 0, 0), "Neck": (-8, 0, 0),
                  "LeftForeArm": (0, 0, 18), "RightForeArm": (0, 0, 18)},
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
HIDES = {"Heroine_Upper_Blouse": ("Z_Torso", "Z_Arms"), "Heroine_Upper_BlouseCloth": ("Z_Torso", "Z_Arms"), "Heroine_Lower_Skirt": ("Z_Hips", "Z_Knees"), "Heroine_Feet_Boots": ("Z_Feet",)}


def render_views(path, objs, views=("front", "side", "back"), res=(420, 760), center=None, ortho=1.9, pose=None, light="STUDIO"):
    sc = bpy.context.scene
    hide = {z for o in objs for z in HIDES.get(o.replace("_LOD0", ""), ())}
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
    sh.show_specular_highlight = False     # без блика: концепт матовый (гуашь), блик просмотрщика выдавал ткань за пластик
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


# ---------- вещи из генератора с готовой текстурой (2026-12-04): посадка лёгкой сетки + запекание цвета ----------
def import_gen(path, name):
    """импорт glb генератора как есть (с материалом и развёрткой), трансформ — в данные; объект <name>"""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    mesh = [o for o in new if o.type == "MESH"][0]
    bpy.context.view_layer.update()
    mw = mesh.matrix_world.copy()
    for o in new:
        if o is not mesh:
            bpy.data.objects.remove(o, do_unlink=True)
    mesh.parent = None
    mesh.data.transform(mw); mesh.matrix_world.identity()
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    mesh.name = name; mesh.data.name = name
    return mesh


def bake_from(hi, lo, name, size, out_dir, exact=(0.004, 0.02), wide=(0.04, 0.10)):
    """цвет (альбедо) с модели генератора hi на лёгкую сетку lo (развёртка уже есть) -> PNG <name>_BaseColor.
    Два прохода, как у тела (heroine_gen_prep.py): копия lo, прижатая к hi, с малым отступом даёт чёткий рисунок;
    её промахи (на изгибах) берутся из прохода по самой lo с большим отступом."""
    sc = bpy.context.scene
    eng = sc.render.engine
    sc.render.engine = "CYCLES"; sc.cycles.samples = 1
    bk = sc.render.bake
    bk.use_selected_to_active = True; bk.margin = 16
    bk.use_pass_direct = False; bk.use_pass_indirect = False; bk.use_pass_color = True
    tmpm = bpy.data.materials.new("_bake"); tmpm.use_nodes = True
    nt = tmpm.node_tree; tn = nt.nodes.new("ShaderNodeTexImage")
    mats = list(lo.data.materials)

    def magenta(n):
        im = bpy.data.images.new(n, size, size); im.generated_color = (1, 0, 1, 1); return im

    def bake_into(obj, image, ext, ray):
        obj.data.materials.clear(); obj.data.materials.append(tmpm)
        tn.image = image; nt.nodes.active = tn
        bk.cage_extrusion = ext; bk.max_ray_distance = ray
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        hi.select_set(True); obj.select_set(True); bpy.context.view_layer.objects.active = obj
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})

    # exact=None — один проход лучами снаружи (от оболочки, вынесенной на ext): у полых моделей генератора прижатая
    # копия цепляет изнанку (пятна на сапоге 2026-12-04), а луч снаружи первым встречает лицевую сторону
    proxy = None
    if exact:
        proxy = bpy.data.objects.new("_bake_proxy", lo.data.copy()); sc.collection.objects.link(proxy)
        proxy.matrix_world = lo.matrix_world
        select_only(proxy)
        sw = proxy.modifiers.new("sw", "SHRINKWRAP"); sw.target = hi; sw.wrap_method = "NEAREST_SURFACEPOINT"
        bpy.ops.object.modifier_apply(modifier="sw")
    a, b = magenta("_bake_a"), magenta("_bake_b")
    if exact:
        bake_into(proxy, a, *exact)
    bake_into(lo, b, *wide)
    if not exact:
        a.pixels[:] = b.pixels[:]
    A = np.array(a.pixels[:], np.float32).reshape(-1, 4); Bw = np.array(b.pixels[:], np.float32).reshape(-1, 4)
    miss = ((A[:, 0] > 0.95) & (A[:, 1] < 0.05) & (A[:, 2] > 0.95)) | (A[:, :3].max(1) < 0.004) | (A[:, 3] < 0.5)
    A[miss] = Bw[miss]
    # пустое между островками развёртки — средним цветом вещи: чёрный фон подтекает в края при фильтрации текстуры
    # (сотни мелких островков на LOD0 сапога дали «камуфляжные» пятна, 2026-12-04)
    empty = ((A[:, 0] > 0.95) & (A[:, 1] < 0.05) & (A[:, 2] > 0.95)) | (A[:, :3].max(1) < 0.004)
    if (~empty).any():
        A[empty, :3] = A[~empty, :3].mean(0); A[empty, 3] = 1.0
    old = bpy.data.images.get(name + "_BaseColor")   # всегда новая: старая могла быть упакованной копией текстуры
    if old:                                            # генератора — рендер брал её вместо запечённой (2026-12-04)
        bpy.data.images.remove(old)
    img = bpy.data.images.new(name + "_BaseColor", size, size)
    img.pixels[:] = A.ravel()
    if out_dir:
        img.filepath_raw = os.path.join(out_dir, name + "_BaseColor.png"); img.file_format = "PNG"; img.save()
    if proxy is not None:
        me_p = proxy.data
        bpy.data.objects.remove(proxy, do_unlink=True); bpy.data.meshes.remove(me_p)
    for im in (a, b):
        bpy.data.images.remove(im)
    lo.data.materials.clear()
    for m in mats:
        lo.data.materials.append(m)
    bpy.data.materials.remove(tmpm)
    sc.render.engine = eng
    return img, int(miss.sum()) / len(A)


def use_texture(o, img):
    """картинка — в цвет основы материала вещи (после attach)"""
    mat = o.data.materials[0]; nt = mat.node_tree
    tn = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None) or nt.nodes.new("ShaderNodeTexImage")
    tn.image = img
    nt.links.new(tn.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])


# ---------- LOD0 «витрина» (инвентарь, крупный план; решение автора 2026-12-04) ----------
# Две детализации на вещь: LOD0 — почти сетка генератора с её родной развёрткой и текстурой (крупный план в инвентаре),
# LOD1 — лёгкая игровая (камера 15 м; бюджет комплекта 20 тыс. — только для неё). Посадка и скелет общие.
def mirror_x(o):
    """добавить зеркальную по x копию геометрии (развёртка та же)"""
    bm = bmesh.new(); bm.from_mesh(o.data)
    geom = bmesh.ops.duplicate(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces))["geom"]
    for g in geom:
        if isinstance(g, bmesh.types.BMVert):
            g.co.x = -g.co.x
    bmesh.ops.reverse_faces(bm, faces=[g for g in geom if isinstance(g, bmesh.types.BMFace)])
    bm.normal_update(); bm.to_mesh(o.data); bm.free()


def gen_texture(hi, name, size, out_dir):
    """картинка цвета основы из материала модели генератора -> PNG <name>_BaseColor (size×size)"""
    mat = hi.data.materials[0]; nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    lk = bsdf.inputs["Base Color"].links
    src = lk[0].from_node.image if lk and lk[0].from_node.type == "TEX_IMAGE" else \
        next(n.image for n in nt.nodes if n.type == "TEX_IMAGE" and n.image and n.image.colorspace_settings.name == "sRGB")
    img = src.copy(); img.name = name + "_BaseColor"
    if tuple(img.size) != (size, size):
        img.scale(size, size)
    if out_dir:
        img.filepath_raw = os.path.join(out_dir, name + "_BaseColor.png"); img.file_format = "PNG"; img.save()
    return img


def make_lod0(hi, name, tris_n, gap, bvw=None, mirror=False, tex=1024, out_dir=None, z_from=-1.0, bake=True):
    """LOD0 из посаженной модели генератора hi: сварка, упрощение, выталкивание из bvw только НАРУЖНЫХ вершин
    (модели полые: внутреннюю стенку тело касается — её не видно), зеркальная копия, материал. Веса — за вызывающим.
    bake=True — своя развёртка + запекание с hi: упрощение по родной развёртке рвёт текстуру на швах (заплатки,
    тёмные щепки — проверено на сапоге 2026-12-04); bake=False — родная развёртка и текстура как есть."""
    me = hi.data.copy(); me.name = name
    o = replace_obj(name, me)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(me); bm.free()
    if tris(o) > tris_n:
        select_only(o)
        d = o.modifiers.new("dec", "DECIMATE"); d.ratio = tris_n / tris(o); d.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="dec")
    pushed = 0
    if bvw is not None:
        bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
        for _ in range(2):
            for v in bm.verts:
                if v.co.z < z_from:
                    continue
                loc, nrm, fi, dist = bvw.find_nearest(v.co, 0.05)
                if loc is None or v.normal.dot(nrm) <= 0.2:
                    continue
                dd = (v.co - loc).dot(nrm)
                if -0.04 < dd < gap:
                    v.co += nrm * (gap - dd); pushed += 1
        bm.normal_update(); bm.to_mesh(o.data); bm.free()
    o.data.materials.clear()
    if bake:
        while o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers[0])
        smart_uv(o, margin=0.004)
        img, _ = bake_from(hi, o, name, tex, out_dir, exact=(0.002, 0.01), wide=(0.02, 0.05))
    else:
        img = gen_texture(hi, name, tex, out_dir)
    if mirror:
        mirror_x(o)
    attach(o, name + "_Mat"); use_texture(o, img)
    return o, pushed


def surface_points(objs_filters):
    """[(точка, нормаль)] вершин внутренних слоёв (мир); objs_filters: [(объект, фильтр(o, мир_точка) или None)]"""
    out = []
    for o, flt in objs_filters:
        me = o.data
        used = {v for f in me.polygons for v in f.vertices}
        m3 = o.matrix_world.to_3x3()
        for i in used:
            v = me.vertices[i]; w = o.matrix_world @ v.co
            if flt is None or flt(o, w):
                out.append((w, (m3 @ v.normal).normalized()))
    return out


def reverse_push(o, pts, gap, iters=4, smooth=True, max_out=0.03):
    """обратная проверка для тонкой оболочки (плащ, рубаха): точка внутреннего слоя, которая ближе всего к ЛИЦЕВОЙ
    стороне вещи (нормаль грани смотрит туда же, куда нормаль точки) и не глубже gap под ней, — пролезла сквозь
    крупную грань; эта грань отодвигается наружу. Потом мягкое сглаживание сдвинутых (без возврата протыкания)."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    mw = o.matrix_world; imw = mw.inverted()
    shifted = set(); total = 0
    for it in range(iters):
        bm.faces.ensure_lookup_table(); bm.normal_update()
        bvb = BVHTree.FromBMesh(bm)
        hit = 0
        for q, nq in pts:
            ql = imw @ q
            loc, nrm, fi, dist = bvb.find_nearest(ql, 0.06)
            if loc is None:
                continue
            f = bm.faces[fi]
            if f.normal.dot(nq) <= 0.3:          # ближе изнанка — точка под вещью, всё в порядке
                continue
            dd = (ql - loc).dot(f.normal)         # > -gap: точка снаружи лица или почти на нём
            lateral = ((ql - loc) - f.normal * dd).length
            # только точка ПОД гранью (проекция внутри, не за краем) и неглубоко снаружи: у края вещи (открытый перед
            # плаща) внутренний слой законно лежит снаружи — без этих условий полы выталкивало вперёд (2026-12-04)
            if -gap < dd < max_out and lateral < 1e-3:
                for v in f.verts:
                    v.co += nq * (dd + gap); shifted.add(v)
                hit += 1
        total += hit
        if not hit:
            break
        if smooth and it < iters - 1:
            zone = shifted | {e.other_vert(v) for v in shifted for e in v.link_edges}
            new = {v: v.co * 0.6 + sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) * 0.4
                   for v in zone if v.link_edges and not v.is_boundary}
            for v, c in new.items():
                v.co = c
    bm.normal_update(); bm.to_mesh(o.data); bm.free()
    return total
