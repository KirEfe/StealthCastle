"""Текстура пропа с концепт-картинки (модель из генератора 3D без текстур) — фоновый Blender.

    blender -b --factory-startup --python Tools/Blender/concept_texture_prop.py -- <модель.glb|fbx> <концепт[@угол][,концепт2@угол…]> <папка> <имя> <высота_м> [треугольников] [текстура_px] [воксели] [сглаживание]

Шаги (время — в отчёте REPORT_JSON):
 1. Импорт, один меш, центр, низ на 0, высота. Пересборка сетки вокселями (генераторы отдают «суп» с дублями
    граней) и упрощение до заданного числа треугольников.
    [воксели] — сколько вокселей на ширину/высоту; по умолчанию auto: подбирается так, чтобы после вокселей было
    ~REMESH_RATIO × [треугольников] (2,5). [сглаживание] — проходов Лапласа до упрощения (по умолчанию 6).
    Почему: при старом постоянном 220 упрощение шло 0,3–1,9 млн → 3–9 тыс. (в 50–280 раз) и мяло поверхность
    в «фольгу» — складки, мелкие треугольники загнуты от камеры (в игре: тёмные щербинки, в OccluderLit — светлые
    искры). При ×2,5 и сглаживании — мягкие комья, вывернутых треугольников < 1 %. Тонкие детали (ножки, ручки,
    прутья) крупный воксель может слепить — сверять снимки check_* со старой сборкой; для таких задать число явно.
    В отчёте: folds (рёбра с изломом > 110°, у острых пропов это норма) и flipped (грани против нормалей вершин —
    признак смятия); flipped > 2 % — WARNING.
 2. Развёртка (Smart UV Project).
 3. Камера концепта: перебор поворота и наклона — силуэт модели (ортографическая проекция) совмещается с силуэтом
    на картинке (фон белый); масштаб и сдвиг — по рамке силуэта. Мера — пересечение/объединение (IoU).
 4. Проекция: каждая точка текстуры берёт цвет с концепта, если видна камере концепта (буфер глубины) и смотрит
    на неё. Невидимые стороны — тот же рисунок с других направлений (сзади — зеркально, с боков), с меньшим весом:
    для пней, камней, бочек (почти симметричных) это правдоподобно. Пустое — заливка соседним цветом.
 5. Экспорт FBX (сетка, оси запечены), PNG текстуры, .blend, снимки для проверки.
"""
import json
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
SRC, CONCEPT, OUT_DIR, NAME, HEIGHT = args[0], args[1], args[2], args[3], float(args[4])
TARGET_TRIS = int(args[5]) if len(args) > 5 else 6000
TEX = int(args[6]) if len(args) > 6 else 2048
VOXELS = args[7] if len(args) > 7 else "auto"
SMOOTH = int(args[8]) if len(args) > 8 else 6
REMESH_RATIO = 2.5    # После вокселей во столько раз больше треугольников, чем нужно в итоге (auto)
PROBE_VOXELS = 220    # Пробная пересборка для auto: по её числу треугольников считается нужный воксель
MIN_VOXELS = 24       # Не крупнее: иначе пропадают целые части
FLIPPED_WARN = 0.02   # Доля вывернутых граней, с которой отчёт предупреждает (= GeneratedProps3D.FlippedWarn в Unity)
# Дополнительные проекции: (поворот от камеры концепта, °; зеркально; вес). Камера концепта — вес 1
EXTRA_VIEWS = [(180, True, 0.55), (90, True, 0.45), (-90, True, 0.45), (135, False, 0.3), (-135, False, 0.3), (45, True, 0.3), (-45, True, 0.3)]
FACING_POWER = 3.0
os.makedirs(OUT_DIR, exist_ok=True)
report = {"steps": {}}
t0 = time.time()


def step(name):
    global t0
    report["steps"][name] = round(time.time() - t0, 1)
    t0 = time.time()


# --- 1. Сетка -------------------------------------------------------------------------------------------------
bpy.ops.wm.read_homefile(use_empty=True)
(bpy.ops.import_scene.gltf if SRC.lower().endswith((".glb", ".gltf")) else bpy.ops.import_scene.fbx)(filepath=SRC)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
for o in [o for o in bpy.data.objects if o.type != "MESH"]:
    bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action="DESELECT")
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1: bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
obj.name = NAME
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = obj.data
report["source_tris"] = sum(len(p.vertices) - 2 for p in me.polygons)
co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
mn, mx = co.min(0), co.max(0)
k = HEIGHT / (mx[2] - mn[2])
co = (co - np.array([(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]])) * k
me.vertices.foreach_set("co", co.ravel()); me.update()
for m in list(me.materials): pass
me.materials.clear()
dense_pts = co.copy()  # Точки исходной плотной сетки — для подгонки силуэта
step("1a_import_scale")

SPAN = max(HEIGHT, (mx[0] - mn[0]) * k)


def remesh(o, voxels):
    """Пересборка вокселями (сетка становится цельной) + удаление мелких кусков и пузырей внутри — ДО упрощения:
    иначе на них уходит бюджет треугольников. Возвращает число треугольников"""
    o.data.remesh_voxel_size = SPAN / voxels
    bpy.ops.object.voxel_remesh()
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    seen = set(); parts = []
    for v in bm.verts:
        if v.index in seen: continue
        comp, st = [], [v]
        while st:
            x = st.pop()
            if x.index in seen: continue
            seen.add(x.index); comp.append(x)
            st.extend(e.other_vert(x) for e in x.link_edges)
        parts.append(comp)
    big = max(len(c) for c in parts)
    bmesh.ops.delete(bm, geom=[v for c in parts if len(c) < big * 0.02 for v in c], context="VERTS")
    bm.to_mesh(o.data); bm.free()
    report["loose_parts_removed"] = len(parts) - sum(1 for c in parts if len(c) >= big * 0.02)
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


if VOXELS == "auto":
    source = obj.data.copy()
    probe = remesh(obj, PROBE_VOXELS)
    voxels = max(MIN_VOXELS, min(PROBE_VOXELS, PROBE_VOXELS * math.sqrt(REMESH_RATIO * TARGET_TRIS / max(1, probe))))
    old = obj.data; obj.data = source; bpy.data.meshes.remove(old)
    report["probe_tris"] = probe
else:
    voxels = float(VOXELS)
report["voxels"] = round(voxels, 1); report["smooth"] = SMOOTH
report["remesh_tris"] = remesh(obj, voxels)
me = obj.data
if SMOOTH > 0:  # Шум поверхности генератора — до упрощения, иначе он становится складками
    sm = obj.modifiers.new("Smooth", "LAPLACIANSMOOTH")
    sm.iterations = SMOOTH; sm.lambda_factor = 0.5; sm.use_volume_preserve = True; sm.use_normalized = True
    bpy.ops.object.modifier_apply(modifier=sm.name)
cur_tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
mod = obj.modifiers.new("Decimate", "DECIMATE"); mod.ratio = min(1.0, TARGET_TRIS / max(1, cur_tris))
bpy.ops.object.modifier_apply(modifier=mod.name)
me = obj.data
for p in me.polygons: p.use_smooth = True
me.calc_loop_triangles()
report["tris"] = len(me.loop_triangles)
# Проверка складок: рёбра с изломом > 110° и грани, смотрящие против сглаженных нормалей вершин
bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
folds = sum(1 for e in bm.edges if len(e.link_faces) == 2 and e.link_faces[0].normal.dot(e.link_faces[1].normal) < -0.34)
flipped = sum(1 for f in bm.faces if f.normal.dot(sum((v.normal for v in f.verts), Vector())) < 0)
report["folds"] = round(folds / max(1, len(bm.edges)), 4); report["flipped"] = round(flipped / max(1, len(bm.faces)), 4)
bm.free()
if report["flipped"] > FLIPPED_WARN:
    print(f"WARNING: {NAME}: складок {report['folds']:.1%}, вывернутых {report['flipped']:.1%} — поверхность смята; "
          f"крупнее воксель (меньше [воксели]) или сильнее [сглаживание]")
step("1b_remesh_decimate")

# --- 2. Развёртка ---------------------------------------------------------------------------------------------
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004)
bpy.ops.object.mode_set(mode="OBJECT")
me = obj.data
me.calc_loop_triangles()
step("2_unwrap")

nv = len(me.vertices); nt = len(me.loop_triangles)
V = np.empty(nv * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
VN = np.empty(nv * 3); me.vertex_normals.foreach_get("vector", VN); VN = VN.reshape(-1, 3)
T = np.empty(nt * 3, np.int64); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)
TL = np.empty(nt * 3, np.int64); me.loop_triangles.foreach_get("loops", TL); TL = TL.reshape(-1, 3)
UVL = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get("uv", UVL); UVL = UVL.reshape(-1, 2)

# --- 3. Камеры концептов ----------------------------------------------------------------------------------------
# Концептов может быть несколько: «спереди.png@0,сзади.png@180» — у каждого своя камера. «@угол» у первого —
# поворот модели (силуэты спереди и сзади совпадают, без подсказки лицо может уйти на затылок), у остальных —
# угол относительно первого. Без «@» — перебор всех поворотов


def view_axes(yaw, pitch):
    cy_, sy_ = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    # Модель повёрнута на yaw вокруг Z; камера смотрит с −Y, приподнята на pitch
    R = np.array([[cy_, -sy_, 0], [sy_, cy_, 0], [0, 0, 1]])
    right = np.array([1, 0, 0]); up = np.array([0, sp, cp]); to_cam = np.array([0, -cp, sp])
    return R, right, up, to_cam


def project(P, yaw, pitch):
    R, right, up, to_cam = view_axes(yaw, pitch)
    Q = P @ R.T
    return Q @ right, Q @ up, Q @ to_cam


def load_concept(path):
    cimg = bpy.data.images.load(path)
    CW, CH = cimg.size
    px = np.empty(CW * CH * 4, np.float32); cimg.pixels.foreach_get(px)
    px = px.reshape(CH, CW, 4)[::-1]
    C = px[:, :, :3] * px[:, :, 3:4] + (1 - px[:, :, 3:4])  # Прозрачное — на белый
    fg = np.sqrt(((1 - C) ** 2).sum(-1)) > 0.10
    # Фон — только связанный с краем белый (светлые места внутри фигуры — не фон): заливка от краёв на уменьшенной сетке
    ds = 4
    small = fg[::ds, ::ds]
    bg = np.zeros_like(small)
    bg[0, :] = ~small[0, :]; bg[-1, :] = ~small[-1, :]; bg[:, 0] = ~small[:, 0]; bg[:, -1] = ~small[:, -1]
    while True:
        grow = bg.copy()
        grow[1:] |= bg[:-1]; grow[:-1] |= bg[1:]; grow[:, 1:] |= bg[:, :-1]; grow[:, :-1] |= bg[:, 1:]
        grow &= ~small
        if (grow == bg).all(): break
        bg = grow
    mask_small = ~bg
    ys, xs = np.nonzero(mask_small)
    er = np.repeat(np.repeat(mask_small, ds, 0), ds, 1)[:CH, :CW]
    for _ in range(6):  # Эрозия: края силуэта (чёрная обводка) не берём
        e2 = er.copy(); e2[1:] &= er[:-1]; e2[:-1] &= er[1:]; e2[:, 1:] &= er[:, :-1]; e2[:, :-1] &= er[:, 1:]; er = e2
    return {"C": C, "CW": CW, "CH": CH, "ds": ds, "small": mask_small, "valid": er,
            "cb": (xs.min() * ds, ys.min() * ds, xs.max() * ds, ys.max() * ds)}


sample = dense_pts[np.random.default_rng(1).choice(len(dense_pts), min(60000, len(dense_pts)), replace=False)]


def fit_concept(c, yaw_fixed=None):
    SM = c["small"].astype(np.float32); h_, w_ = SM.shape; cb = c["cb"]; ds = c["ds"]

    def fit_score(yaw, pitch):
        x, y, _ = project(sample, yaw, pitch)
        bw, bh = x.max() - x.min(), y.max() - y.min()
        s = ((cb[2] - cb[0]) / bw + (cb[3] - cb[1]) / bh) / 2
        ox = (cb[0] + cb[2]) / 2 - s * (x.max() + x.min()) / 2
        oy = (cb[1] + cb[3]) / 2 + s * (y.max() + y.min()) / 2
        u = ((ox + s * x) / ds).astype(int); v = ((oy - s * y) / ds).astype(int)
        ok = (u >= 0) & (u < w_) & (v >= 0) & (v < h_)
        sil = np.zeros_like(SM)
        sil[v[ok], u[ok]] = 1
        for _ in range(2):  # Точки → сплошной силуэт
            s2 = sil.copy(); s2[1:] = np.maximum(s2[1:], sil[:-1]); s2[:-1] = np.maximum(s2[:-1], sil[1:])
            s2[:, 1:] = np.maximum(s2[:, 1:], sil[:, :-1]); s2[:, :-1] = np.maximum(s2[:, :-1], sil[:, 1:]); sil = s2
        inter = (sil * SM).sum(); union = np.maximum(sil, SM).sum()
        return inter / union, (s, ox, oy)

    best = (-1, None, None, None)
    yaws = range(-180, 180, 10) if yaw_fixed is None else [yaw_fixed]
    for yd in yaws:
        for pd in (0, 10, 20, 30, 40, 50):
            sc, cam = fit_score(math.radians(yd), math.radians(pd))
            if sc > best[0]: best = (sc, yd, pd, cam)
    ys_ = np.arange(best[1] - 8, best[1] + 9, 2) if yaw_fixed is None else [yaw_fixed]
    for yd in ys_:
        for pd in np.arange(max(0, best[2] - 8), best[2] + 9, 2):
            sc, cam = fit_score(math.radians(yd), math.radians(pd))
            if sc > best[0]: best = (sc, float(yd), float(pd), cam)
    c.update(iou=float(best[0]), yaw=float(best[1]), pitch=float(best[2]), scale=best[3][0], ox=best[3][1], oy=best[3][2])
    return c


concepts = []
for i, spec in enumerate(CONCEPT.split(",")):
    path, _, hint = spec.partition("@")
    c = load_concept(path.strip())
    fixed = None if not hint else (float(hint) if i == 0 else concepts[0]["yaw"] + float(hint))
    concepts.append(fit_concept(c, fixed))
c0 = concepts[0]
C, CW, CH, valid = c0["C"], c0["CW"], c0["CH"], c0["valid"]
IOU, YAW, PITCH, SCALE, OX, OY = c0["iou"], c0["yaw"], c0["pitch"], c0["scale"], c0["ox"], c0["oy"]
report["camera_fit"] = [{"iou": round(c["iou"], 3), "yaw_deg": c["yaw"], "pitch_deg": c["pitch"]} for c in concepts]
step("3_camera_fit")

# --- 4. Проекция --------------------------------------------------------------------------------------------------
# Точки текстуры: положение и нормаль — растеризацией треугольников в пространстве развёртки
Tuv = UVL[TL] * (TEX - 1)  # (nt, 3, 2)
texP = np.zeros((TEX, TEX, 3), np.float32); texN = np.zeros((TEX, TEX, 3), np.float32); used = np.zeros((TEX, TEX), bool)


def raster(tri2d):
    """Пиксели внутри треугольника: (ys, xs, барицентрические веса)"""
    x0, y0 = np.floor(tri2d.min(0)).astype(int); x1, y1 = np.ceil(tri2d.max(0)).astype(int)
    xs_, ys_ = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
    a, b, c = tri2d
    den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
    if abs(den) < 1e-12: return None
    w0 = ((b[1] - c[1]) * (xs_ - c[0]) + (c[0] - b[0]) * (ys_ - c[1])) / den
    w1 = ((c[1] - a[1]) * (xs_ - c[0]) + (a[0] - c[0]) * (ys_ - c[1])) / den
    w2 = 1 - w0 - w1
    inside = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
    return ys_[inside], xs_[inside], np.stack([w0[inside], w1[inside], w2[inside]], -1)


for i in range(nt):
    r = raster(Tuv[i])
    if r is None: continue
    ys_, xs_, w = r
    ok = (xs_ >= 0) & (xs_ < TEX) & (ys_ >= 0) & (ys_ < TEX)
    ys_, xs_, w = ys_[ok], xs_[ok], w[ok]
    texP[ys_, xs_] = w @ V[T[i]]
    texN[ys_, xs_] = w @ VN[T[i]]
    used[ys_, xs_] = True
texN /= np.linalg.norm(texN, axis=-1, keepdims=True) + 1e-9
step("4a_texels")

DB = 1024  # Буфер глубины на камеру
# Главный концепт и его «додуманные» стороны (зеркально, слабее, если есть настоящие виды); остальные концепты — свои камеры
extra_k = 1.0 if len(concepts) == 1 else 0.3
views = [(0, 0.0, False, 1.0)] + [(0, float(a), m, w * extra_k) for a, m, w in EXTRA_VIEWS] + [(ci, 0.0, False, 1.0) for ci in range(1, len(concepts))]
acc = np.zeros((TEX, TEX, 3), np.float32); wsum = np.zeros((TEX, TEX), np.float32)
P = texP[used]; N = texN[used]
for ci, off, mirror, bias in views:
    cc = concepts[ci]
    yaw = math.radians(cc["yaw"] + off); pitch = math.radians(cc["pitch"])
    SCALE_, OX_, OY_, CW_, CH_ = cc["scale"], cc["ox"], cc["oy"], cc["CW"], cc["CH"]
    # Буфер глубины: меш в координатах камеры, ближе к камере — больше depth
    x, y, d = project(V, yaw, pitch)
    ix = (OX_ + SCALE_ * x) * DB / CW_; iy = (OY_ - SCALE_ * y) * DB / CW_
    zb = np.full((int(CH_ * DB / CW_) + 2, DB + 2), -1e9, np.float32)
    for i in range(nt):
        tri = np.stack([ix[T[i]], iy[T[i]]], -1)
        r = raster(tri)
        if r is None: continue
        ys_, xs_, w = r
        ok = (xs_ >= 0) & (xs_ < zb.shape[1]) & (ys_ >= 0) & (ys_ < zb.shape[0])
        np.maximum.at(zb, (ys_[ok], xs_[ok]), w[ok] @ d[T[i]])
    px_, py_, pd_ = project(P, yaw, pitch)
    R, _, _, to_cam = view_axes(yaw, pitch)
    facing = (N @ R.T) @ to_cam
    u = OX_ + SCALE_ * px_; v = OY_ - SCALE_ * py_
    zi = np.clip((v * DB / CW_).astype(int), 0, zb.shape[0] - 1); zj = np.clip((u * DB / CW_).astype(int), 0, zb.shape[1] - 1)
    visible = pd_ >= zb[zi, zj] - HEIGHT * 0.015
    ui = np.clip(u.astype(int), 0, CW_ - 1); vi = np.clip(v.astype(int), 0, CH_ - 1)
    if mirror: ui = CW_ - 1 - ui
    col = cc["C"][vi, ui]
    # Белое внутри силуэта (просвет под ручкой, фон между прутьями) — не краска: туда — цвет соседей
    inside = cc["valid"][vi, ui] & (np.sqrt(((1 - col) ** 2).sum(-1)) > 0.12)
    w = np.where(visible & inside & (facing > 0.05), np.maximum(facing, 0) ** FACING_POWER * bias, 0).astype(np.float32)
    a_ = acc[used]; a_ += col * w[:, None]; acc[used] = a_
    ws = wsum[used]; ws += w; wsum[used] = ws
    report.setdefault("view_cover", {})[f"c{ci}{off:+.0f}{'m' if mirror else ''}"] = round(float((w > 0).mean()), 3)
step("4b_project")

tex = np.where(wsum[..., None] > 1e-6, acc / np.maximum(wsum, 1e-6)[..., None], 0)
have = wsum > 1e-6
report["covered"] = round(float(have[used].mean()), 3)
# Пустое (низ, не видный ни одной камере) и поля вокруг кусков развёртки — «push-pull»: цвет с уменьшенных копий
# текстуры (среднее по закрашенному), от грубой к точной — закрывает всё, без чёрных пятен и швов на мип-картах
def push_pull(col, w):
    if min(col.shape[:2]) <= 2:
        m = (col * w[..., None]).sum((0, 1)) / max(w.sum(), 1e-6)
        return np.broadcast_to(m, col.shape).copy()
    h2, w2 = col.shape[0] // 2, col.shape[1] // 2
    cw = (col * w[..., None])[:h2 * 2, :w2 * 2].reshape(h2, 2, w2, 2, 3).sum((1, 3))
    ww = w[:h2 * 2, :w2 * 2].reshape(h2, 2, w2, 2).sum((1, 3))
    coarse = push_pull(np.where(ww[..., None] > 0, cw / np.maximum(ww, 1e-6)[..., None], 0), np.minimum(ww, 1.0))
    up = np.repeat(np.repeat(coarse, 2, 0), 2, 1)
    up = np.pad(up, ((0, col.shape[0] - up.shape[0]), (0, col.shape[1] - up.shape[1]), (0, 0)), mode="edge")
    a_ = np.clip(w, 0, 1)[..., None]
    return col * a_ + up * (1 - a_)


tex = push_pull(tex.astype(np.float32), have.astype(np.float32))
step("4c_fill")

img = bpy.data.images.new(NAME + "_BaseColor", TEX, TEX, alpha=False)
img.pixels.foreach_set(np.concatenate([tex, np.ones((TEX, TEX, 1))], -1).astype(np.float32).ravel())
tex_path = os.path.join(OUT_DIR, NAME + "_BaseColor.png")
img.filepath_raw = tex_path; img.file_format = "PNG"; img.save()
mat = bpy.data.materials.new(NAME); mat.use_nodes = True
tn = mat.node_tree.nodes.new("ShaderNodeTexImage"); tn.image = img
bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
mat.node_tree.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.9
obj.data.materials.append(mat)

# --- 5. Экспорт и снимки -------------------------------------------------------------------------------------------
bpy.ops.object.select_all(action="DESELECT"); obj.select_set(True)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT_DIR, NAME + ".fbx"), use_selection=True, object_types={"MESH"},
                         mesh_smooth_type="FACE", apply_scale_options="FBX_SCALE_ALL", path_mode="STRIP", bake_space_transform=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, NAME + ".blend"))
step("5_export")

scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "FLAT"; sh.color_type = "TEXTURE"; sh.background_type = "WORLD"
scene.world = scene.world or bpy.data.worlds.new("W"); scene.world.color = (1, 1, 1)
scene.render.resolution_x, scene.render.resolution_y = 600, int(600 * CH / CW)
cd = bpy.data.cameras.new("C"); cd.type = "ORTHO"
cam = bpy.data.objects.new("C", cd); scene.collection.objects.link(cam); scene.camera = cam
cd.ortho_scale = CW / SCALE
shots = []
for name, off in (("concept_view", 0), ("back", 180), ("left", 90), ("right", -90)):
    yaw = math.radians(YAW + off); pitch = math.radians(PITCH)
    R, right, up, to_cam = view_axes(yaw, pitch)
    # Камера в мире модели: направление на камеру — R^T · to_cam
    d = Vector(R.T @ to_cam); upw = Vector(R.T @ up)
    center_img = np.array([CW / 2, CH / 2])
    cx = (center_img[0] - OX) / SCALE; cy = (OY - center_img[1]) / SCALE
    target = Vector(R.T @ (right * cx + up * cy))
    cam.location = target + d * 10
    rot = d.to_track_quat("Z", "Y")  # Камера смотрит по −Z
    cam.rotation_euler = (Vector(-d)).to_track_quat("-Z", "Y").to_euler()
    # Выровнять «верх» камеры с up кадра концепта
    cam.rotation_euler = cam.rotation_euler
    scene.render.filepath = os.path.join(OUT_DIR, f"check_{name}.png")
    bpy.ops.render.render(write_still=True)
    shots.append(scene.render.filepath)
report["shots"] = shots
report["texture"] = tex_path
print("REPORT_JSON " + json.dumps(report, ensure_ascii=False))
