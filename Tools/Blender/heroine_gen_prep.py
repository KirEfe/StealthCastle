# Героиня v2 (вариант «gen»): тело из генератора -> лёгкая сетка с запечённым цветом. Работает в фоне:
#   blender.exe --background --factory-startup --python Tools/Blender/heroine_gen_prep.py -- <in.glb> <out.blend>
# Почему так: сетка генератора — 2 млн треугольников и 8802 куска по швам развёртки; простое упрощение по старым швам
# рвёт сетку и текстуру. Поэтому: склеить куски -> упростить форму -> новая развёртка -> запечь цвет с исходника.
# Берётся только цвет (06_ART: цвет + мягкий AO, без запечённого света); шероховатость и нормали генератора не нужны.
import bpy, bmesh, sys, math, os

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = argv[0], argv[1]
# необязательно: готовая лёгкая сетка (ретопология сервиса, в том же пространстве, что исходник) и файл разделения на
# части (по нему ниже помечаются грани волос). Без лёгкой сетки — своё упрощение исходника.
LOW = argv[2] if len(argv) > 2 and argv[2] != "-" else None
SEG = argv[3] if len(argv) > 3 and argv[3] != "-" else None
P = dict(height=1.67,      # рост тела, м (как у пробы MPFB: масштаб игры подгоняет до 1,8)
         merge=0.0004,     # склейка кусков по швам, м
         tris=7000,        # цель по треугольникам (тело ≈ 6–7 тыс., 07 §8; волосы пока внутри тела)
         tex=2048, margin=8, extrusion=0.01, ray=0.03)

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=SRC)
hi = [o for o in bpy.data.objects if o.type == "MESH"][0]
hi.name = "Gen_High"
# масштаб и положение: ноги на 0, центр по x/y
zs = [(hi.matrix_world @ v.co) for v in hi.data.vertices]
zmin = min(w.z for w in zs); zmax = max(w.z for w in zs)
cx = (min(w.x for w in zs) + max(w.x for w in zs)) / 2; cy = (min(w.y for w in zs) + max(w.y for w in zs)) / 2
k = P["height"] / (zmax - zmin)
for v in hi.data.vertices:
    w = hi.matrix_world @ v.co
    v.co = ((w.x - cx) * k, (w.y - cy) * k, (w.z - zmin) * k)
hi.matrix_world.identity()
hi.data.update()

def import_same_space(path):
    """Импорт glb и тот же сдвиг/масштаб, что у исходника (сервис отдаёт части в пространстве исходника)"""
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=path)
    objs = [o for o in bpy.data.objects if o.name not in before and o.type == "MESH"]
    for o in objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            v.co = ((w.x - cx) * k, (w.y - cy) * k, (w.z - zmin) * k)
        o.parent = None; o.matrix_world.identity(); o.data.update()
    for o in [o for o in bpy.data.objects if o.name not in before and o.type != "MESH"]:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()  # иначе в списке слоя остаются удалённые объекты
    return objs


tris0 = sum(len(p.vertices) - 2 for p in hi.data.polygons)
REFINE = len(argv) > 4 and argv[4] == "refine"
KEEP = len(argv) > 4 and argv[4] == "keeptex"   # лёгкая сетка уже с развёрткой и текстурой сервиса
QF = LOW == "quadriflow"


def fit_to_high(obj):
    """Прижать сетку к поверхности исходника (каждая вершина — в ближайшую точку): рисунок ложится точнее"""
    sw = obj.modifiers.new("fit", "SHRINKWRAP"); sw.target = hi; sw.wrap_method = "NEAREST_SURFACEPOINT"
    for o in bpy.context.scene.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier="fit")


if QF:
    # Вариант А: QuadriFlow (встроенная ретопология Blender) — четырёхугольники, петли по изгибам поверхности.
    # На 2 млн треугольников он слишком медленный, поэтому сначала грубое упрощение до ~150 тыс.
    lo = hi.copy(); lo.data = hi.data.copy(); lo.name = "Heroine_Body"; lo.data.name = "Heroine_Body"
    bpy.context.scene.collection.objects.link(lo)
    bm = bmesh.new(); bm.from_mesh(lo.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=P["merge"])
    bm.to_mesh(lo.data); bm.free()
    for o in bpy.context.scene.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = lo; lo.select_set(True)
    # QuadriFlow требует цельную сетку без дыр (руководство Blender) — Voxel Remesh пересобирает объём целиком
    # упрощение после него снова рвёт цельность — поэтому вместо упрощения крупнее воксель
    lo.data.remesh_voxel_size = 0.007
    bpy.ops.object.voxel_remesh()
    print("QF> voxel tris", sum(len(p.vertices) - 2 for p in lo.data.polygons))
    while lo.data.uv_layers:
        lo.data.uv_layers.remove(lo.data.uv_layers[0])
    bpy.ops.object.quadriflow_remesh(target_faces=P["tris"] // 2, use_mesh_symmetry=True, use_preserve_sharp=False,
                                     use_preserve_boundary=False, smooth_normals=False, mode="FACES", seed=0)
    fit_to_high(lo)
    LOW = "quadriflow"
elif LOW:
    # готовая лёгкая сетка (ретопология с ровными петлями на суставах — лучше своего упрощения)
    lo = import_same_space(LOW)[0]
    lo.name = "Heroine_Body"; lo.data.name = "Heroine_Body"
    bm = bmesh.new(); bm.from_mesh(lo.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=P["merge"])
    if REFINE:
        # Вариант Б: голова (лицо и волосы) делится один раз — там нужна плотность под рисунок; суставы не трогаются
        head_z = P["height"] * 0.83
        faces = [f for f in bm.faces if f.calc_center_median().z > head_z]
        edges = list({e for f in faces for e in f.edges})
        bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.to_mesh(lo.data); bm.free()
    if REFINE:
        fit_to_high(lo)   # вся сетка — к поверхности исходника (сервис отходит на сантиметры)
    for o in bpy.context.scene.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = lo; lo.select_set(True)
else:
    # своё упрощение: копия -> склейка -> упрощение
    lo = hi.copy(); lo.data = hi.data.copy(); lo.name = "Heroine_Body"; lo.data.name = "Heroine_Body"
    bpy.context.scene.collection.objects.link(lo)
    bm = bmesh.new(); bm.from_mesh(lo.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=P["merge"])
    bm.to_mesh(lo.data); bm.free()
    for o in bpy.context.scene.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = lo; lo.select_set(True)
    for ratio in (0.05, None):
        cur = sum(len(p.vertices) - 2 for p in lo.data.polygons)
        d = lo.modifiers.new("dec", "DECIMATE"); d.decimate_type = "COLLAPSE"
        d.ratio = ratio if ratio else P["tris"] / cur
        d.use_symmetry = True; d.symmetry_axis = "X"
        bpy.ops.object.modifier_apply(modifier="dec")

if SEG:
    # разделение сервиса: часть с самой высокой макушкой — волосы. Грань лёгкой сетки — волосы, если ближайшая к ней
    # поверхность принадлежит части волос. Отметка — атрибут граней is_hair (его читает heroine_gen_hair.py)
    from mathutils.bvhtree import BVHTree
    parts = import_same_space(SEG)
    top = lambda o: max(v.co.z for v in o.data.vertices)
    hair_part = max(parts, key=top)
    dg = bpy.context.evaluated_depsgraph_get()
    bvh_h = BVHTree.FromObject(hair_part, dg)
    others = [BVHTree.FromObject(o, dg) for o in parts if o is not hair_part]
    attr = lo.data.attributes.get("is_hair") or lo.data.attributes.new("is_hair", "BOOLEAN", "FACE")
    nh = 0
    for p in lo.data.polygons:
        c = p.center
        dh = bvh_h.find_nearest(c)[3]
        do = min((b.find_nearest(c)[3] for b in others), default=9)
        attr.data[p.index].value = dh is not None and dh < (do if do is not None else 9)
        nh += attr.data[p.index].value
    for o in parts:
        bpy.data.objects.remove(o, do_unlink=True)
    print("SEG> hair faces", nh)
    bpy.context.view_layer.update()
    for o in bpy.context.scene.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = lo; lo.select_set(True)
for p in lo.data.polygons:
    p.use_smooth = True
if not KEEP:
    # новая развёртка
    while lo.data.uv_layers:
        lo.data.uv_layers.remove(lo.data.uv_layers[0])
    lo.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004)
    bpy.ops.object.mode_set(mode="OBJECT")

    # запекание цвета с высокой на низкую
    img = bpy.data.images.new("Heroine_Body_BaseColor", P["tex"], P["tex"])
    mat = bpy.data.materials.new("Heroine_Body_Mat"); mat.use_nodes = True
    nt = mat.node_tree
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img; nt.nodes.active = tn
    lo.data.materials.clear(); lo.data.materials.append(mat)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = 4
    try:
        sc.cycles.device = "GPU"
    except Exception:
        pass
    bk = sc.render.bake
    bk.use_selected_to_active = True; bk.cage_extrusion = P["extrusion"]; bk.max_ray_distance = P["ray"]
    bk.margin = P["margin"]; bk.use_pass_direct = False; bk.use_pass_indirect = False; bk.use_pass_color = True
    def bake_into(obj, image, extrusion, ray):
        tn.image = image; nt.nodes.active = tn
        bk.cage_extrusion = extrusion; bk.max_ray_distance = ray
        for o in bpy.context.scene.objects:
            o.select_set(False)
        hi.select_set(True); obj.select_set(True); bpy.context.view_layer.objects.active = obj
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})


    if not LOW:
        bake_into(lo, img, P["extrusion"], P["ray"])
    else:
        # Ретопология сервиса отходит от исходника на сантиметры, треугольники крупные. Один проход не годится:
        #  - большой отступ на изогнутом лице сводит лучи под углом — глаза двоятся;
        #  - копия, прижатая к исходнику (вершины — в ближайшую точку), с маленьким отступом даёт чёткое лицо,
        #    но середины крупных треугольников на изгибах промахиваются — чёрные пятна.
        # Поэтому: точный проход (прижатая копия), а его промахи (контрольный пурпурный) — из прохода с большим отступом.
        import numpy as np
        def magenta(name):
            im = bpy.data.images.new(name, P["tex"], P["tex"]); im.generated_color = (1, 0, 1, 1); return im
        proxy = lo.copy(); proxy.data = lo.data.copy(); proxy.name = "BakeProxy"
        bpy.context.scene.collection.objects.link(proxy)
        sw = proxy.modifiers.new("sw", "SHRINKWRAP"); sw.target = hi; sw.wrap_method = "NEAREST_SURFACEPOINT"
        for o in bpy.context.scene.objects:
            o.select_set(False)
        bpy.context.view_layer.objects.active = proxy; proxy.select_set(True)
        bpy.ops.object.modifier_apply(modifier="sw")
        a_img, b_img = magenta("bake_exact"), magenta("bake_wide")
        bake_into(proxy, a_img, 0.005, 0.02)
        bake_into(lo, b_img, 0.04, 0.10)
        bpy.data.objects.remove(proxy, do_unlink=True)
        A = np.array(a_img.pixels[:], np.float32).reshape(-1, 4); Bw = np.array(b_img.pixels[:], np.float32).reshape(-1, 4)
        # промах Blender пишет чёрным (или прозрачным); настоящие тёмные цвета (легинсы, зрачки) светлее порога
        miss = ((A[:, 0] > 0.95) & (A[:, 1] < 0.05) & (A[:, 2] > 0.95)) | (A[:, :3].max(1) < 0.02) | (A[:, 3] < 0.5)
        A[miss] = Bw[miss]
        img.pixels[:] = A.ravel()
        tn.image = img
        print("BAKE> miss exact:", int(miss.sum()), "of", len(A))
        # Голова — «фотопроекцией»: точка текстуры снимается ПРЯМЫМ лучом снаружи по главной оси, куда смотрит грань
        # (лицо — спереди, бока — сбоку, макушка — сверху). Проверено 2026-12-02: лучи по нормали на изогнутом лице
        # сходятся (глаза двоятся), а «ближайшая точка» цепляет внутренности глазниц и рта (глаза — каракули).
        # Параллельные лучи снаружи видят ровно то, что видит камера, и внутрь не залезают.
        import time
        from mathutils.bvhtree import BVHTree
        from mathutils.interpolate import poly_3d_calc
        from mathutils import Vector
        t0 = time.time()
        src_img = None
        for n in hi.material_slots[0].material.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image and n.image.colorspace_settings.name == "sRGB":
                src_img = n.image; break
        sw_, sh_ = src_img.size
        SRC_PX = np.array(src_img.pixels[:], np.float32).reshape(sh_, sw_, 4)
        dg = bpy.context.evaluated_depsgraph_get()
        bvh = BVHTree.FromObject(hi, dg)
        hme = hi.data; huv = hme.uv_layers.active.data
        # проекцией — всё тело, если сетка прижата к исходнику (refine): проекция чище склейки двух проходов на швах
        head_z = 0.0 if REFINE else P["height"] * 0.83
        lme = lo.data; luv = lme.uv_layers.active.data; lme.calc_loop_triangles()
        T = P["tex"]
        OUTPX = A.reshape(T, T, 4)
        done = 0
        for tri in lme.loop_triangles:
            vs = [lme.vertices[i].co for i in tri.vertices]
            if max(v.z for v in vs) < head_z:
                continue
            n_ = tri.normal
            if n_.z < -0.5 and max(v.z for v in vs) > P["height"] * 0.75:
                continue  # низ волос: луч снизу попадает в воротник трико — оставить прежнее запекание
            k_ = max(range(3), key=lambda i: abs(n_[i]))
            axis = Vector((0, 0, 0)); axis[k_] = -1.0 if n_[k_] > 0 else 1.0   # луч идёт внутрь, навстречу нормали
            u = np.array([luv[l].uv[:] for l in tri.loops]) * T - 0.5
            x0, y0 = np.floor(u.min(0)).astype(int); x1, y1 = np.ceil(u.max(0)).astype(int)
            M = np.array([u[1] - u[0], u[2] - u[0]]).T
            if abs(np.linalg.det(M)) < 1e-12:
                continue
            for yy in range(max(0, y0), min(T, y1 + 1)):
                for xx in range(max(0, x0), min(T, x1 + 1)):
                    b = np.linalg.solve(M, np.array([xx, yy]) - u[0])
                    w = (1 - b[0] - b[1], b[0], b[1])
                    if min(w) < -0.02:
                        continue
                    pnt = vs[0] * w[0] + vs[1] * w[1] + vs[2] * w[2]
                    loc, nrm, fi, dist = bvh.ray_cast(pnt - axis * 0.06, axis, 0.12)  # старт близко: издалека луч ловит плечо под волосами
                    if fi is None:
                        continue
                    poly = hme.polygons[fi]
                    ws = poly_3d_calc([hme.vertices[i].co for i in poly.vertices], loc)
                    uvp = sum((Vector(huv[l].uv) * ww for l, ww in zip(poly.loop_indices, ws)), Vector((0, 0)))
                    sx = min(sw_ - 1, max(0, int(uvp.x * sw_))); sy = min(sh_ - 1, max(0, int(uvp.y * sh_)))
                    OUTPX[yy, xx, :3] = SRC_PX[sy, sx, :3]; OUTPX[yy, xx, 3] = 1
                    done += 1
        img.pixels[:] = OUTPX.ravel()
        print("BAKE> head projected texels:", done, "sec", round(time.time() - t0, 1))
else:
    # Готовая текстура сервиса (его ретопология + развёртка + запекание): своё запекание на неё хуже (проверено
    # 2026-12-02 — у сервиса развёртка подогнана под его сетку, лицо чище). Берём его развёртку и цвет как есть.
    src_mat = lo.material_slots[0].material if lo.material_slots else None
    src_img = None
    if src_mat:
        for n in src_mat.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image and n.image.colorspace_settings.name == "sRGB":
                src_img = n.image; break
    img = bpy.data.images.new("Heroine_Body_BaseColor", src_img.size[0], src_img.size[1])
    img.pixels[:] = src_img.pixels[:]
    mat = bpy.data.materials.new("Heroine_Body_Mat"); mat.use_nodes = True
    nt = mat.node_tree
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img; nt.nodes.active = tn
    lo.data.materials.clear(); lo.data.materials.append(mat)
    while len(lo.data.uv_layers) > 1:
        lo.data.uv_layers.remove(lo.data.uv_layers[-1])
    lo.data.uv_layers[0].name = "UVMap"
out_dir = os.path.dirname(OUT)
img.filepath_raw = os.path.splitext(OUT)[0] + "_BaseColor.png"; img.file_format = "PNG"; img.save()  # своя текстура у каждого варианта
# материал низкой — показать запечённое
bs = nt.nodes.get("Principled BSDF")
nt.links.new(tn.outputs["Color"], bs.inputs["Base Color"])
# высокую убираем из файла (исходник — glb рядом), чтобы .blend был лёгким
bpy.data.objects.remove(hi, do_unlink=True)
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print("PREP>", {"src_tris": tris0, "tris": sum(len(p.vertices) - 2 for p in lo.data.polygons),
                "verts": len(lo.data.vertices), "scale": round(k, 3)})
