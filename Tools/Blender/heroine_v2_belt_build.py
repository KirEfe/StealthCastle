# Героиня v2: пояс + сумка (слой 5 «Пояс», 07_PIPELINE §9.1). Работает в фоне:
#   blender.exe --background <file.blend> --python Tools/Blender/heroine_v2_belt_build.py -- <папка текстур>
# Как строится (концепт heroine_v2/05_belt_satchel_on, 17_accessories_flat):
#  - пояс — лента по поясу юбки: лучи от оси таза до внешней поверхности юбки + зазор (внешняя вещь проверяется
#    на теле со всеми базовыми вещами внутренних слоёв, §9.1), толщина настоящая (замкнутая лента);
#  - пряжка — рамка спереди (сквозь неё видно ремень), сумка — скруглённая коробка с клапаном и пуговицей на левом
#    бедре (как на концепте: справа от зрителя), висит на двух петлях;
#  - веса пояса — только с костей таза и спины (бёдра пояс не растягивают); сумка и петли — на своей кости bag_0
#    (родитель Hips): код может дать ей пружину, без пружины она просто идёт за тазом.
import bpy, bmesh, math
exec(open(r"C:\Unity_Projects\StealthCastle\Tools\Blender\heroine_v2_outfit_lib.py", encoding="utf8").read())

TEX_DIR = ARGV[0] if ARGV else None
NAME = "Heroine_Belt_Satchel"
P = dict(center_below_skirt_top=0.032, width=0.05, thick=0.007, gap=0.003, segments=32,
         shell=0.05,                                    # толщина «пачки» внутренних слоёв по лучу; дальше — уже руки
         buckle=(0.058, 0.056, 0.007, 0.010),           # ширина, высота, толщина, ширина рамки
         bag_angle=52,                                  # где сумка: градусы от переда к левому боку
         bag=(0.12, 0.15, 0.05), bag_drop=0.028, bag_gap=0.004, bevel=0.020,
         flap=0.095,                                    # высота клапана
         pal=dict(belt=(176, 104, 40), belt_edge=(132, 74, 28), brass=(196, 160, 80), bag=(178, 106, 44),
                  bag_dark=(140, 80, 32), strap=(150, 86, 32), button=(150, 92, 40)))


def outer_bvh():
    """внешняя поверхность внутренних слоёв: юбка + рубаха (+ тело, если вещей нет)"""
    objs = [o for o in (bpy.data.objects.get(n) for n in ("Heroine_Lower_Skirt", "Heroine_Upper_Blouse")) if o] or [body()]
    co, polys = [], []
    for o in objs:
        base = len(co)
        co += [o.matrix_world @ v.co for v in o.data.vertices]
        polys += [tuple(base + i for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(co, polys)


def box(bm, center, x, y, z, size, lay=None, tag=0):
    """прямоугольный брус в осях x, y, z (единичные векторы), size = (по x, по y, по z)"""
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    vs = [bm.verts.new(center + x * sx * hx + y * sy * hy + z * sz * hz) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    out = [bm.faces.new([vs[i] for i in f]) for f in F]
    if lay is not None:
        for f in out:
            f[lay] = tag
    return vs


def skirt_top_z():
    """верх юбки (пояса-ленты) — по самой юбке: юбка из ткани (2026-12-04) сидит выше старой (Spine + 6,5 см)"""
    s_ = bpy.data.objects.get("Heroine_Lower_Skirt")
    if s_ is None:
        return bh("Spine").z + 0.03
    return max((s_.matrix_world @ v.co).z for v in s_.data.vertices)


def build(p=P):
    rest()
    skirt_top = skirt_top_z()
    zc = skirt_top - p["center_below_skirt_top"]; z0, z1 = zc - p["width"] / 2, zc + p["width"] / 2
    hips = bh("Hips"); ax = Vector((hips.x, hips.y, 0))
    bvh = outer_bvh()
    bm = bmesh.new()
    part = bm.faces.layers.int.new("part")      # 0 пояс, 1 пряжка, 2 сумка, 3 клапан, 4 петли, 5 пуговица
    N = p["segments"]

    def r_at(z, d):
        # от оси наружу: все попадания по порядку; внешняя поверхность внутренних слоёв — последнее попадание
        # в пределах shell от первого (рубаха и юбка — оболочки по 2 попадания). Луч снаружи внутрь не годится:
        # на высоте талии в А-позе первыми попадаются рукава — пояс садился кольцом через руки (2026-12-02)
        o = Vector((ax.x, ax.y, z)); hits = []; start = o.copy()
        for _ in range(10):
            h = bvh.ray_cast(start, d, 0.4)
            if h[0] is None:
                break
            hits.append((h[0] - o).length); start = h[0] + d * 1e-4
        if not hits:
            return 0.17
        return max(r for r in hits if r < hits[0] + p["shell"])

    rings = []
    dirs = [Vector((math.sin(2 * math.pi * i / N), -math.cos(2 * math.pi * i / N), 0)) for i in range(N)]
    rad = [max(r_at(z0, d), r_at(zc, d), r_at(z1, d)) + p["gap"] for d in dirs]
    for z, dr in ((z0, 0), (z1, 0), (z1, -p["thick"]), (z0, -p["thick"])):   # снаружи низ, верх, внутри верх, низ
        rings.append([bm.verts.new(Vector((ax.x, ax.y, z)) + d * (rad[i] + p["thick"] + dr)) for i, d in enumerate(dirs)])
    for a in range(4):
        b_ = (a + 1) % 4
        for i in range(N):
            j = (i + 1) % N
            bm.faces.new((rings[a][i], rings[a][j], rings[b_][j], rings[b_][i]))[part] = 0
    # пряжка: рамка на переде
    bw, bh_, bt, fr = p["buckle"]
    front = Vector((ax.x, ax.y, zc)) + dirs[0] * (rad[0] + p["thick"] + bt / 2)
    X, Y, Z = Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, 1))
    for cx, cz, sx, sz in ((0, (bh_ - fr) / 2, bw, fr), (0, -(bh_ - fr) / 2, bw, fr), ((bw - fr) / 2, 0, fr, bh_ - 2 * fr), (-(bw - fr) / 2, 0, fr, bh_ - 2 * fr)):
        box(bm, front + X * cx + Z * cz, X, Y, Z, (sx, bt, sz), part, 1)
    # сумка: скруглённая коробка на левом боку, задняя стенка — по внешней поверхности юбки
    th = math.radians(p["bag_angle"])
    d = Vector((math.sin(th), -math.cos(th), 0)); side = Vector((math.cos(th), math.sin(th), 0))   # наружу и вбок
    W, H, D = p["bag"]
    ztop = z0 - p["bag_drop"]; zbot = ztop - H
    back = max(r_at(z, d2) for z in (ztop, (ztop + zbot) / 2, zbot) for d2 in (d, (d + side * 0.35).normalized(), (d - side * 0.35).normalized()))
    c = Vector((ax.x, ax.y, (ztop + zbot) / 2)) + d * (back + p["bag_gap"] + D / 2)
    before = set(bm.faces)
    M3 = Matrix((side, d, Z)).transposed()
    vs = box(bm, c, side, d, Z, (W, D, H))
    bedges = list({e for v in vs for e in v.link_edges})
    bmesh.ops.bevel(bm, geom=bedges + vs, offset=p["bevel"], segments=3, affect="EDGES", profile=0.7)
    for f in bm.faces:
        if f not in before:
            f[part] = 2
    # клапан: тонкая пластина спереди-сверху с небольшим нависанием
    fc = c + d * (D / 2 + 0.003) + Z * (H / 2 - p["flap"] / 2 + 0.004)
    box(bm, fc, side, d, Z, (W + 0.006, 0.005, p["flap"]), part, 3)
    box(bm, c + Z * (H / 2 + 0.002), side, d, Z, (W + 0.006, D + 0.012, 0.005), part, 3)     # верх клапана
    # пуговица
    box(bm, fc + d * 0.005 - Z * (p["flap"] / 2 - 0.012), side, d, Z, (0.014, 0.006, 0.014), part, 5)
    # петли: от пояса к сумке
    # петли: от верха сумки вверх через ремень (лежат на ремне, верх загнут за него), не выше ремня
    r_belt = r_at(zc, d) + p["gap"] + p["thick"]
    for s in (-1, 1):
        lz0, lz1 = ztop - 0.012, z1 - 0.003
        for (za, zb, rr) in ((lz0, z0 + 0.004, back + p["bag_gap"] + 0.004), (z0 + 0.004, lz1, r_belt + 0.003)):
            lc = Vector((ax.x, ax.y, (za + zb) / 2)) + d * rr + side * s * (W / 2 - 0.024)
            box(bm, lc, side, d, Z, (0.016, 0.005, zb - za), part, 4)
    bm.normal_update()
    me = bpy.data.meshes.new(NAME); bm.to_mesh(me); bm.free()
    o = replace_obj(NAME, me)
    smart_uv(o, margin=0.015)
    attach(o, NAME + "_Mat")
    # кость сумки
    r = rig(); select_only(r)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = r.data.edit_bones
    for b in [b for b in eb if b.name.startswith("bag_")]:
        eb.remove(b)
    imw = r.matrix_world.inverted()
    bb = eb.new("bag_0"); bb.head = imw @ (c + Z * (H / 2 + p["bag_drop"])); bb.tail = imw @ (c - Z * (H / 2)); bb.roll = 0
    bb.parent = eb[PFX + "Hips"]; bb.use_deform = True
    bpy.ops.object.mode_set(mode="OBJECT")
    # веса: пояс и пряжка — таз и спина с тела; сумка, клапан, пуговица, петли — bag_0
    wf = body_weights_fn(only=lambda n: ("Hips" in n or "Spine" in n) and "UpLeg" not in n)
    vals = [0] * len(me.polygons); me.attributes["part"].data.foreach_get("value", vals)
    vpart = {}
    for f, x in zip(me.polygons, vals):
        for v in f.vertices:
            vpart[v] = x
    per = []
    for v in me.vertices:
        if vpart.get(v.index, 0) >= 2:
            per.append({"bag_0": 1.0})
        else:
            per.append(wf(o.matrix_world @ v.co) or {PFX + "Hips": 1.0})
    set_weights(o, per)
    return {"tris": tris(o), "zc": round(zc, 3), "bag_center": [round(x, 3) for x in c]}


def paint():
    pal = {k: lin(v) for k, v in P["pal"].items()}
    o = bpy.data.objects[NAME]
    # цвет по частям: временно part -> индекс материала (raster_mat отдаёт его в M)
    me = o.data; vals = [0] * len(me.polygons); me.attributes["part"].data.foreach_get("value", vals)
    tmp = [bpy.data.materials.new("_p%d" % i) for i in range(5)]
    for m in tmp:
        me.materials.append(m)
    for f, x in zip(me.polygons, vals):
        f.material_index = x
    skirt_top = skirt_top_z()
    zc = skirt_top - P["center_below_skirt_top"]

    def col(Pp, N, M):
        c = np.tile(pal["belt"], (len(Pp), 1))
        edge = np.abs(Pp[:, 2] - zc) > P["width"] / 2 - 0.006
        c[(M == 0) & edge] = pal["belt_edge"]                                   # строчка по краю ремня
        c[M == 1] = pal["brass"]
        c[M == 2] = pal["bag"]
        c[M == 3] = pal["bag_dark"] * 1.12
        c[M == 4] = pal["strap"]
        c[M == 5] = pal["brass"]
        return c
    g = paint_ns(); g["OUT"] = TEX_DIR
    I, Pp, N, M = g["raster_mat"](o, 256)
    for f in me.polygons:
        f.material_index = 0
    for _ in tmp:
        me.materials.pop(index=1)
    for m in tmp:
        bpy.data.materials.remove(m)
    tex, fl = g["splat"](256, I, col(Pp, N, M))
    tex = g["finish"](tex, fl, g["bake_ao"](o, 256), 61, 256)
    im = g["save"](NAME + "_BaseColor", tex)
    mat = me.materials[0]; nt = mat.node_tree
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = im
    nt.links.new(tn.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return im.filepath_raw


res = build()
if TEX_DIR:
    res["texture"] = paint()
bpy.ops.wm.save_mainfile()
report("BELT", res)
