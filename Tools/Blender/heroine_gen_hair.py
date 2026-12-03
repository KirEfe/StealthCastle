# Героиня v2 (вариант «gen»): отделить волосы от тела + вариант «под шляпу» (07 §9.1). Работает в фоне:
#   blender.exe --background heroine_v2_gen.blend --python Tools/Blender/heroine_gen_hair.py
# Почему: у тела из генератора волосы слиты с головой, а по §9.1 волосы — отдельная сетка с двумя вариантами:
# «свободные» и «под шляпу» (шляпа выбирает вариант). Волосы находятся по цвету запечённой текстуры; брови и карие
# радужки того же цвета отсекаются тем, что берётся только самый большой связный кусок волос.
# Под волосами у сетки генератора нет черепа: тело без волос имеет дыру на макушке. Это допустимо, пока один из
# вариантов волос надет всегда (так и задумано: слот волос не пустеет).
import bpy, bmesh, numpy as np, math

P = dict(min_sat=0.38, max_val=0.78,       # цвет волос: насыщенный тёплый, не светлый (кожа светлее)
         smooth_iters=3,                   # сглаживание границы волос по соседним граням
         hat_band_below_top=0.075,          # линия шляпы: столько ниже макушки (концепт heroine_v2/01_hat_on)
         hat_press=0.022)                   # на столько макушка прижимается к голове под шляпой, м


def image_pixels(img):
    w, h = img.size
    return np.array(img.pixels[:], np.float32).reshape(h, w, 4)[..., :3], w, h


def hairlike(c):
    mx, mn = c.max(), c.min()
    sat = (mx - mn) / max(mx, 1e-4)
    return c[0] >= c[1] >= c[2] * 0.85 and sat > P["min_sat"] and 0.08 < mx < P["max_val"]


def run():
    body = bpy.data.objects["Heroine_Body"]; rig = bpy.data.objects["Heroine_Rig"]
    for o in ("Heroine_Hair_Free", "Heroine_Hair_Hat"):
        if o in bpy.data.objects:
            raise SystemExit(f"{o} уже есть — волосы уже отделены")
    img = None
    for s in body.material_slots:
        for n in s.material.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                img = n.image; break
        if img:
            break
    px, W, H = image_pixels(img)
    head_z = (rig.matrix_world @ rig.data.bones["mixamorig:Neck"].head_local).z
    bm = bmesh.new(); bm.from_mesh(body.data); bm.faces.ensure_lookup_table()
    uvl = bm.loops.layers.uv.active
    hair = {}
    for f in bm.faces:
        c = f.calc_center_median()
        if c.z < head_z - 0.12:
            hair[f.index] = False; continue
        uv = sum((l[uvl].uv for l in f.loops), type(f.loops[0][uvl].uv)((0, 0))) / len(f.loops)
        x = min(W - 1, max(0, int(uv.x * W))); y = min(H - 1, max(0, int(uv.y * H)))
        hair[f.index] = hairlike(px[y, x])
    # если есть отметка из разделения сервиса (heroine_gen_prep.py, атрибут is_hair) — она надёжнее цвета
    seg = body.data.attributes.get("is_hair")
    if seg is not None:
        for f in bm.faces:
            hair[f.index] = bool(seg.data[f.index].value)
    # сглаживание: грань — волосы, если так большинство соседей (блики и тени прядей не дырявят)
    for _ in range(P["smooth_iters"]):
        new = {}
        for f in bm.faces:
            nb = {g.index for e in f.edges for g in e.link_faces if g.index != f.index}
            if not nb:
                new[f.index] = hair[f.index]; continue
            k = sum(hair[i] for i in nb) / len(nb)
            new[f.index] = True if k >= 0.67 else False if k <= 0.33 else hair[f.index]
        hair = new
    # самый большой связный кусок — волосы (брови, радужки — мелкие острова)
    seen = set(); best = []
    for f in bm.faces:
        if not hair[f.index] or f.index in seen:
            continue
        comp = []; st = [f]
        while st:
            g = st.pop()
            if g.index in seen:
                continue
            seen.add(g.index); comp.append(g.index)
            for e in g.edges:
                for h in e.link_faces:
                    if hair[h.index] and h.index not in seen:
                        st.append(h)
        if len(comp) > len(best):
            best = comp
    sel = set(best)
    bm.free()
    # отделение: выделить грани волос и Separate (веса, развёртка, модификатор скелета переезжают вместе)
    me = body.data
    for p in me.polygons:
        p.select = p.index in sel
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = body; body.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_mode(type="FACE")
    bpy.ops.object.mode_set(mode="OBJECT")
    for p in me.polygons:
        p.select = p.index in sel
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.separate(type="SELECTED"); bpy.ops.object.mode_set(mode="OBJECT")
    hair_o = [o for o in bpy.context.selected_objects if o != body][0]
    hair_o.name = "Heroine_Hair_Free"; hair_o.data.name = "Heroine_Hair_Free"
    # материал волос: одна копия материала тела (та же текстура)
    base = hair_o.material_slots[0].material
    m = bpy.data.materials.get("Heroine_Hair_Free_Mat") or base.copy()
    m.name = "Heroine_Hair_Free_Mat"
    hair_o.data.materials.clear(); hair_o.data.materials.append(m)
    # чистка пустых слотов у тела не нужна: зоны остаются по именам
    # вариант «под шляпу»: макушка выше линии шляпы прижата к голове (к центру головы), бока не трогаются
    hat = hair_o.copy(); hat.data = hair_o.data.copy(); hat.name = "Heroine_Hair_Hat"; hat.data.name = "Heroine_Hair_Hat"
    bpy.context.scene.collection.objects.link(hat)
    top = max((hat.matrix_world @ v.co).z for v in hat.data.vertices)
    band = top - P["hat_band_below_top"]
    head = rig.matrix_world @ rig.data.bones["mixamorig:Head"].head_local
    centre = head.copy(); centre.z = band - 0.01
    imw = hat.matrix_world.inverted()
    for v in hat.data.vertices:
        w = hat.matrix_world @ v.co
        t = min(1.0, max(0.0, (w.z - (band - 0.03)) / 0.05)); t = t * t * (3 - 2 * t)
        if t <= 0:
            continue
        d = w - centre
        if d.length < 1e-4:
            continue
        v.co = imw @ (w - d.normalized() * P["hat_press"] * t)
    bpy.ops.wm.save_mainfile()
    tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
    return {"hair_faces": len(sel), "hair_tris": tri(hair_o), "body_tris": tri(body), "band_z": round(band, 3)}


print("HAIR>", run())
