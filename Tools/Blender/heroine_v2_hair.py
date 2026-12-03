# Героиня v2: волосы «каре» сплошной оболочкой (Heroine_Hair_Free). Запуск внутри heroine_v2_probe.blend:
#   exec(open(r"<repo>/Tools/Blender/heroine_v2_hair.py", encoding="utf8").read())
# Почему оболочка, а не волосы MakeHuman: те — полупрозрачные пластины, контур «тушью» на них не ложится,
# а гуашь читает волосы одной массой с крупными прядями. Форма — лучами от центра головы на череп + объём,
# ниже ушей — висит вниз; вырез под лицо аркой; пряди — волны по кругу, растут к концам; прямой пробор;
# концы подкручены внутрь (как на концепте heroine_v2/00_body_tpose).
import bpy, math, bmesh, random
from mathutils import Vector
from mathutils.bvhtree import BVHTree

P = dict(
    center=(0.0, -0.045, 1.555),  # центр головы (м)
    segments=40,                  # делений по кругу
    volume=0.022,                 # толщина массы волос над черепом
    crown=1.45,                   # множитель объёма на макушке
    strands=14, strand_amp=0.009, # пряди: число и глубина у концов
    part_depth=0.006, part_width=9.0,  # пробор: глубина (м) и полуширина (°)
    bottom=-0.155, flare=0.035,   # низ каре от центра (м) и разлёт концов
    curl_in=0.018, curl_up=0.012, # подкрутка концов внутрь и вверх
    thickness=0.012, seed=7)


def build(p=P):
    rnd = random.Random(p["seed"])
    body = bpy.data.objects["Heroine_Body"]
    dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(body, dg)
    C = Vector(p["center"])

    def hit(o, d, default):
        h = bvh.ray_cast(o, d)
        return (h[0] - o).length if h[0] is not None else default

    def A(z):  # полуширина выреза под лицо, ° (арка: узко у лба, шире к щекам)
        pts = [(C.z + 0.098, 0), (C.z + 0.085, 18), (C.z + 0.07, 28), (C.z + 0.045, 40), (C.z + 0.01, 50), (C.z - 0.04, 56), (C.z - 0.16, 62)]
        if z >= pts[0][0]:
            return 0
        for (z0, a0), (z1, a1) in zip(pts, pts[1:]):
            if z1 <= z <= z0:
                return a0 + (a1 - a0) * (z0 - z) / (z0 - z1)
        return pts[-1][1]

    NT = p["segments"]; vol = p["volume"]
    phases = [rnd.uniform(-0.6, 0.6) for _ in range(p["strands"])]

    def strand(th_deg, t):  # t: 0 у макушки … 1 у концов
        k = p["strands"]; x = th_deg / 360 * k
        i = int(x) % k
        w = 0.5 + 0.5 * math.cos(2 * math.pi * (x + phases[i] * 0.15))
        return p["strand_amp"] * (t ** 1.3) * w

    def part(th_deg, e_deg):
        d = min(abs(th_deg), abs(360 - th_deg))
        if e_deg < 35 or d > p["part_width"]:
            return 0.0
        return -p["part_depth"] * (1 - d / p["part_width"]) * min(1, (e_deg - 35) / 20)

    rows = []
    elevs = [86, 78, 68, 58, 48, 38, 28, 18, 8]
    lower = [-0.03, -0.065, -0.10, -0.13, p["bottom"]]
    nrows = len(elevs) + len(lower)
    for ri, e in enumerate(elevs):
        re_ = math.radians(e); a = A(C.z + 0.11 * math.sin(re_)); t = ri / (nrows - 1)
        row = []
        for i in range(NT + 1):
            th = a + (360 - 2 * a) * i / NT
            r = math.radians(th)
            d = Vector((math.cos(re_) * math.sin(r), -math.cos(re_) * math.cos(r), math.sin(re_)))
            rr = hit(C, d, 0.1) + vol * (0.8 + (p["crown"] - 0.8) * math.sin(re_)) + strand(th, t) + part(th, e)
            row.append(C + d * rr)
        rows.append(row)
    for k, dz in enumerate(lower):
        z = C.z + dz; a = A(z); t = (len(elevs) + k) / (nrows - 1)
        o = Vector((C.x, C.y + 0.01, z))
        fl = p["flare"] * (k / (len(lower) - 1)) ** 1.5
        row = []
        for i in range(NT + 1):
            th = a + (360 - 2 * a) * i / NT; r = math.radians(th)
            d = Vector((math.sin(r), -math.cos(r), 0))
            rr = max(hit(o, d, 0.07), 0.075) + vol * 0.9 + fl + strand(th, t)
            row.append(o + d * rr)
        rows.append(row)
    # подкрутка концов: ещё ряд — внутрь и вверх
    last = rows[-1]; curl = []
    a_last = A(C.z + p["bottom"])
    for i, q in enumerate(last):
        flat = Vector((q.x - C.x, q.y - C.y - 0.01, 0))
        n = flat.normalized()
        th = a_last + (360 - 2 * a_last) * i / NT
        edge = min(th - a_last, 360 - a_last - th)       # ° до края выреза под лицо
        k = min(1.0, edge / 45.0) ** 1.5                   # у лица концы не подкручиваем — иначе залом в щёку
        curl.append(q - n * p["curl_in"] * k + Vector((0, 0, p["curl_up"] * k)))
    rows.append(curl)

    b = bmesh.new()
    V = [[b.verts.new(q) for q in row] for row in rows]
    top = b.verts.new(C + Vector((0, 0, hit(C, Vector((0, 0, 1)), 0.11) + vol * p["crown"])))
    for i in range(NT):
        b.faces.new((top, V[0][i], V[0][i + 1]))
    for r in range(len(V) - 1):
        for i in range(NT):
            b.faces.new((V[r][i], V[r][i + 1], V[r + 1][i + 1], V[r + 1][i]))
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.002)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    # нормали наружу (от центра головы)
    out = sum(1 for f in b.faces if (f.calc_center_median() - C).dot(f.normal) > 0)
    if out < len(b.faces) / 2:
        bmesh.ops.reverse_faces(b, faces=b.faces)
    bmesh.ops.solidify(b, geom=b.faces[:], thickness=p["thickness"])  # толщина внутрь (наружу смотрит исходная)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)

    rig = bpy.data.objects["Heroine_Rig"]
    old = bpy.data.objects.get("Heroine_Hair_Free")
    mats = list(old.data.materials) if old else []
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new("Heroine_Hair_Free"); b.to_mesh(me); b.free()
    o = bpy.data.objects.new("Heroine_Hair_Free", me); bpy.context.scene.collection.objects.link(o)
    for m in mats:
        me.materials.append(m)
    for f in me.polygons:
        f.use_smooth = True
    o.parent = rig
    vg = o.vertex_groups.new(name="mixamorig:Head"); vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    am = o.modifiers.new("Armature", "ARMATURE"); am.object = rig
    # развёртка
    for x in bpy.context.selected_objects:
        x.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.01)
    bpy.ops.object.mode_set(mode="OBJECT")
    return o


_hair = build()
