# Героиня v2: плащ, сшитый как ткань по выкройке концепта (heroine_v2/16_cloak_flat, 06_cloak_on).
#   blender.exe --background <file.blend> --python Tools/Blender/heroine_v2_cloak_cloth.py -- <папка текстур> [<сохранить как .blend>] [upto=1|2|3] [имя=значение …]
#   upto — только прогон ткани до детали (1 полотнище, 2 + пелерина, 3 + капюшон), без LOD, росписи и весов — подбор драпировки.
# Почему так (автор 2026-12-04): плащ из генератора отклонён — жёсткие трубчатые складки, ворот стоял трубой на 12 см выше шеи,
#   пелерина в 2,5 раза длиннее, плащ запахнут как пальто. Здесь — как у портного, тем же способом, что юбка (heroine_v2_skirt_cloth):
#  1. детали выкройки: полотнище (трапеция с вырезом под шею) — за спиной, позади рук; пелерина-полумесяц — поверх, до груди;
#     капюшон — опущен, лежит на спине поверх пелерины. Все пришиты к одному вороту у основания шеи (сзади выше, спереди ниже — к броши);
#  2. стартовая форма детали — «накинута сверху»: по каждому направлению от шеи ткань ложится на плечи/спину с зазором и дальше
#     висит отвесно (наибольший радиус сверху); покой ткани (rest shape key) — гладкая выкройка шире этой формы (расклёш), складки
#     рождаются сами под весом. Детали считаются по очереди: полотнище -> (застывшее полотнище — препятствие) пелерина -> капюшон;
#  3. развёртка — сама выкройка (u — вдоль ткани, v — поперёк), каждая деталь — свой остров;
#  4. LOD0 «витрина» — сетка прогона + толщина ткани; LOD1 «игра» — один слой, упрощён (материал двусторонний).
# Рубаха НЕ препятствие целиком: о её открытый низ ткань мнётся (урок юбки) — берётся копия без низа (z > blouse_cut).
# Переделка 2026-12-04 (замечание автора: «бумажный», рубаха пролезает, «крылья» в idle):
#  5. плотная шерсть: тяжёлая и жёсткая на изгиб ткань (mass, bending) — складки крупные; толщина thickness видна на обеих
#     детализациях: LOD0 — Solidify наружу от посчитанной поверхности (зазор до рубахи не съедается), LOD1 — один слой по
#     наружной стороне + кромка-подворот по открытым краям (lip);
#  6. препятствие — ВСЕ рубахи комплекта разом (under): плащ ложится поверх самой объёмной в каждой точке;
#  7. пелерина и капюшон шьются в позе игры sew_pose (idle, руки вниз), полотнище — в А-позе (почему — у настроек
#     cape_start / capelet_start). Потом форма покоя пелерины возвращается в А-позу обратным скиннингом (unpose): в idle
#     она лежит ровно так, как её посчитала ткань; веса пелерины — с рукава рубахи под ней (arm_w=sleeve);
#  8. LOD1 полотнища и пелерины — прореженная сетка выкройки (каждый k-й ряд и столбец), не Decimate: край остаётся ровным.
import bpy, bmesh, math, os
exec(open(r"C:\Unity_Projects\StealthCastle\Tools\Blender\heroine_v2_outfit_lib.py", encoding="utf8").read())

_pos = [a for a in ARGV if "=" not in a]
TEX_DIR = _pos[0] if _pos and not _pos[0].endswith(".blend") else None
SAVE_AS = next((a for a in _pos if a.endswith(".blend")), None)
NAME = "Heroine_Cloak"
REPO_BL = r"C:\Unity_Projects\StealthCastle\Tools\Blender" + "\\"
P = dict(upto=0,
         cy=0.02,                                   # ось плаща (y), м — середина шеи/спины
         collar_back=0.017, collar_front=-0.018,    # ворот от кости Neck: сзади выше, спереди ниже (у броши), м
         sew_pose="idle", pose_frames=40,           # поза, в которую скелет приходит за pose_frames кадров прогона (POSES в outfit_lib; rest — остаётся А-поза)
         # рубахи-препятствия — все варианты слоя ниже (игровые сетки); первая — источник весов рукава. Витринную (_LOD0) сюда
         # нельзя: у неё два слоя с толщиной, ткань зажимает между ними (полотнище улетало комом)
         under="Heroine_Upper_BlouseCloth,Heroine_Upper_Blouse",
         collar_gap=0.012, gap=0.016,               # ворот над шеей/рубахой; ткань над телом — больше зоны столкновения
         blouse_cut=1.06,                           # рубаха-препятствие — только выше, м (низ заправлен, открытый край мнёт ткань)
         cape_th=75.0, cape_cols=73,                # полотнище: ±угол от середины спины (75° — края позади рук в А-позе)
         cape_hem=0.16,                             # подол над щиколоткой, м (концепт: ~0,2 м от земли; ткань оттягивается ~4 см)
         cape_hem_len=1.25, cape_folds=6,           # длина подола поперёк (концепт: дуга ~1 м + мягкие складки), стартовых складок
         flare_pow=1.5,                             # расклёш набирается к подолу (t^flare_pow): у поясницы лишняя ткань мялась мелкой рябью
         hull_smooth=6,                             # проходов сглаживания стартовой формы
         fold_cap=0.03,                             # стартовая глубина складок не больше, м: остальное ткань доберёт сама (покой шире)
         row_step=0.02,
         yoke=0.12, yoke_fade=0.10,                 # кокетка полотнища: от ворота по ткани держится формой плеч, м (под пелериной)
         yoke_th=180.0,                             # кокетка держит ткань только в ± градусов от середины спины (спад 20°); 180 — всю
         # Кто в какой позе шьётся (проверено 2026-12-04):
         #  полотнище — в А-позе (rest): оно за спиной, идёт за позвоночником и от рук не зависит. В idle рукава зажимают его
         #    края — ткань не успокаивается (lower: 20–60 мм за 10 кадров при любой кокетке);
         #  пелерина — сразу в позе sew_pose (pose): ложится на опущенные рукава. Из А-позы с опусканием рук (rest) её форма
         #    покоя помнит отведённую руку — стоит полкой
         cape_start="rest", capelet_start="pose",
         capelet_th=165.0, capelet_cols=121,        # пелерина: почти по кругу, спереди — разрез у броши (172° — края лопастей ехали по планке рубахи зубцами)
         capelet_len=0.17, capelet_len_front=0.22,  # пелерина по ткани от ворота: плечи/спина и лопасти спереди (концепт: до груди)
         capelet_full=1.08, capelet_folds=6, capelet_gap=0.015, capelet_bending=40.0,  # двойная шерсть — жёстче, без мелкой ряби (40 — лопасти стояли полкой)
         capelet_yoke=0.07, capelet_yoke_fade=0.10,   # у ворота держится формой: о открытые края воротника рубахи и верха полотнища мялась
         hood=0,                             # плащ без капюшона — утверждено автором 2026-12-04 (комок на загривке портил вид); 1 — с капюшоном
         hood_rows=16, hood_cols=24, hood_len=0.21, hood_w=0.13,      # капюшон: рядов, вершин на слой, длина до острия, полуширина у ворота, м
         hood_drop=0.06, hood_open=0.035, hood_bulge=0.025, hood_gap=0.024,   # край выреза ниже ворота; раскрытие полости; толщина мешка
         hood_frames=40, hood_bending=50.0,
         hood_dist=0.019,                           # капюшон лежит на пелерине: её толщина + своя (обе наружу от посчитанной поверхности) + 1 мм
         hood_tip=0.03, hood_pin=(1.0, 0.9, 0.75, 0.6, 0.45, 0.3, 0.2, 0.1),
         # плотная шерсть: mass 0.2 / bending 10 давали мелкие острые заломы («бумага»); тяжёлая ткань тянет складку вниз,
         # жёсткая на изгиб — не даёт ей сломаться мелко
         frames=120, quality=15, mass=0.6, tension=40.0, compression=40.0, shear=15.0, bending=50.0, air=8.0,
         body_dist=0.008,                           # + 3 мм зоны ткани = зазор до рубахи 11 мм (требование ≥ 1 см); он же — место под толщину слоя плаща ниже
         self_dist=0.003, self_coll=1, coll=31,   # coll — препятствия полотнища битами (отладка): тело, рубаха, юбка, пояс, сапоги
         brooch_r=0.014, brooch_out=0.006, brooch_down=0.008,    # брошь: радиус янтаря, вперёд от ворота, ниже ворота, м
         chains=9, bones=4, chain_span=110.0, chain_top=1.12, chain_blend=0.12,   # цепочки костей полотнища
         arm_from=0.15, arm_share=0.6,       # arm_w=share: пелерина дальше |x| — доля веса плечевой кости (рука вверх не прокалывает)
         arm_w="sleeve",                     # sleeve — веса плаща выше chain_top с рубахи под ним (слои двигаются вместе); share — прежняя схема (с тела)
         cape_w="sleeve",                    # полотнище выше chain_top: sleeve — тоже с рубахи (в А-позе, где оно сшито); body — с тела без рук.
                                             # С тела без рук рубаха в игровом idle выезжала сквозь полотнище на лопатках и у локтя
         w_bones="Spine,Shoulder",           # кости тела, за которыми идёт плащ выше chain_top (+ плечевая Arm у пелерины). Без шеи (Neck):
                                             # плащ висит на плечах; с шеей наклон головы в игровом idle задирал ворот и капюшон
         w_smooth=4,                         # проходов сглаживания весов по сетке: с ближайшей точки рукава соседние вершины уходили
                                             # за разными костями — в игровой позе ткань рвалась на осколки
         reweight=0,                         # 1 — не шить заново: взять готовый плащ из файла и только пересчитать веса
         capelet_relax=4,                    # проходов сглаживания пелерины после прогона (мелкая рябь на «фонариках»)
         edge_smooth=6,                      # проходов сглаживания открытого края пелерины и полотнища вдоль края (мелкие зубцы)
         thickness=0.009,                    # толщина ткани, м: LOD0 — Solidify наружу, LOD1 — высота кромки
         lip_depth=0.014,                    # LOD1: ширина подворота-изнанки за кромкой, м
         lip_smooth=6,                       # проходов сглаживания направления кромки вдоль края (по нормали каждой вершины она шла зубцами)
         lod1_hood_lip=0.0,                  # кромка у капюшона LOD1, доля толщины (0 — без кромки)
         lod1_cape_rows=22, lod1_cape_cols=37, lod1_capelet_rows=9, lod1_capelet_cols=41, lod1_hood_tris=700,
         lod1_tris=3600, tex=1024)
for _a in ARGV:
    if "=" in _a and _a.split("=", 1)[0] in P:
        _k, _v = _a.split("=", 1)
        P[_k] = _v if isinstance(P[_k], str) else type(P[_k])(float(_v)) if not isinstance(P[_k], tuple) else tuple(float(x) for x in _v.split(","))
P["upto"] = int(P["upto"])


# ---------------- геометрия
def make_bvh(parts):
    """parts: [(объект, фильтр грани (obj, poly) -> bool)] -> BVH в мировых координатах"""
    co, polys = [], []
    for o, keep in parts:
        if o is None:
            continue
        base = len(co); mw = o.matrix_world
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())      # в позе шитья (скелет), а не в покое
        src = ev.data if len(ev.data.vertices) == len(o.data.vertices) else o.data
        co += [mw @ v.co for v in src.vertices]
        polys += [tuple(base + i for i in f.vertices) for f in o.data.polygons if keep(o, f)]
    return BVHTree.FromPolygons(co, polys)


def arm_faces(o):
    return {i for i, m in enumerate(o.data.materials) if m and m.name.endswith(("Z_Arms", "Z_Hands"))}


def under_names(p):
    return [n for n in p["under"].split(",") if n in bpy.data.objects]


def blouse_proxy(p):
    """препятствия для ткани (временные объекты): каждая рубаха слоя ниже без заправленного низа, на скелете (идёт за позой).
    Плащ обязан лечь поверх любой рубахи комплекта — значит, поверх самой объёмной в каждой точке"""
    rest(); out = []
    for i, n in enumerate(under_names(p)):
        bl = bpy.data.objects[n]
        o = bl.copy(); o.data = bl.data.copy(); o.name = "_blouse_coll%d" % i
        bpy.context.scene.collection.objects.link(o)
        mw = bl.matrix_world
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (mw @ f.calc_center_median()).z < p["blouse_cut"]], context="FACES")
        bm.to_mesh(o.data); bm.free()
        out.append(o)
    bpy.context.view_layer.update()
    return out


def pose_keys(p, on):
    """скелет: кадр 1 — А-поза, кадр pose_frames — поза sew_pose (ключи на время прогона ткани); on=False — убрать ключи,
    оставить позу sew_pose"""
    r = rig(); pose = POSES.get(p.get("sew_pose", "rest"), {})    # чужие словари настроек (рубаха) позы не задают
    r.animation_data_clear()
    if on and pose:
        for fr, k in ((1, 0.0), (int(p.get("pose_frames", 40)), 1.0)):
            for b_, (x, y, z) in pose.items():
                pb = r.pose.bones[PFX + b_]; pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler((math.radians(x) * k, math.radians(y) * k, math.radians(z) * k))
                pb.keyframe_insert("rotation_euler", frame=fr)
        bpy.context.scene.frame_set(1)
    else:
        set_pose(p.get("sew_pose", "rest"))


def ray_r(bvh, C, z, d, R=0.7):
    h = bvh.ray_cast(Vector((C.x + d.x * R, C.y + d.y * R, z)), -d, R)
    return R - h[3] if h[0] is not None else 0.0


def column_profile(bvh, C, d, z0, zend, r0, gap, dz=0.003):
    """ткань накинута сверху: от ворота по поверхности (с зазором) и дальше отвесно — радиус не убывает вниз"""
    pts = [(r0, z0)]; r = r0; z = z0
    while z > zend + 1e-6:
        z = max(z - dz, zend); r = max(r, ray_r(bvh, C, z, d) + gap); pts.append((r, z))
    return pts


def resample(pts, Ls):
    acc = [0.0]
    for a, b in zip(pts, pts[1:]):
        acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    out, j = [], 0
    for L in Ls:
        while j < len(acc) - 2 and acc[j + 1] < L:
            j += 1
        t = 0 if acc[j + 1] == acc[j] else min(1, max(0, (L - acc[j]) / (acc[j + 1] - acc[j])))
        out.append((pts[j][0] + (pts[j + 1][0] - pts[j][0]) * t, pts[j][1] + (pts[j + 1][1] - pts[j][1]) * t))
    return out, acc[-1]


def plen(row, wrap=False):
    return sum((a - b).length for a, b in zip(row, row[1:] + (row[:1] if wrap else [])))


def push_out(rows, dirs, bvh, gap, iters=6):
    """зазор по нормали — сдвигом наружу по своему направлению (радиально), не к ближайшей точке:
    к ближайшей точке соседние вершины слипались в одну (ребро нулевой длины — ткань «взрывалась»)"""
    for _ in range(iters):
        n = 0
        for row in rows:
            for i, q in enumerate(row):
                loc, nrm, fi, dist = bvh.find_nearest(q, gap * 3)
                if loc is None:
                    continue
                dd = (q - loc).dot(nrm)
                if dist > 1e-5 and abs(dd) < 0.7 * dist:
                    continue          # ближайшее — открытый край (подол юбки, низ рубахи): нормаль там врёт
                if dd < gap:
                    row[i] = q + dirs[i] * ((gap - dd) / max(dirs[i].dot(nrm), 0.35)) * 0.6; n += 1
        if not n:
            break


def piece(name, hull_bvh, push_bvh, C, ths, zcol_fn, zend, Lcut, r0_fn, gap, W_end, folds, row_step, uv_rect, pin_len=0.0, pin_fade=0.05, wrap=False, W_fn=None, post=None, pin_th=None):
    """деталь выкройки сеткой rows × cols: старт (накинута + складки), покой (гладкая выкройка шириной W), развёртка"""
    dirs = [Vector((math.sin(t), math.cos(t), 0)) for t in ths]     # 0 — середина спины (+y), ±180 — перед
    prof = [column_profile(hull_bvh, C, d, zcol_fn(t), zend, r0_fn(t, d), gap) for t, d in zip(ths, dirs)]
    tot = [resample(pr, [0])[1] for pr in prof]
    Lc = [min(Lcut(t), L) if Lcut else L for t, L in zip(ths, tot)]
    n = max(4, round(max(Lc) / row_step) + 1)
    hull = [[None] * len(ths) for _ in range(n)]
    for c, (pr, d) in enumerate(zip(prof, dirs)):
        rz, _ = resample(pr, [Lc[c] * k / (n - 1) for k in range(n)])
        for k, (r, z) in enumerate(rz):
            hull[k][c] = Vector((C.x + d.x * r, C.y + d.y * r, z))
            if post:
                hull[k][c] = post(k, c, hull[k][c], d)
    # сглаживание «накинутой» формы по рядам и столбцам: соседние лучи то задевают плечо/сумку, то нет — сетка шла зубцами
    m = len(ths)
    for _ in range(int(P["hull_smooth"])):
        new = [row[:] for row in hull]
        for k in range(2, n):
            for c in range(m):
                nb = [hull[k][c2 % m] for c2 in (c - 1, c + 1) if wrap or 0 <= c2 < m] + [hull[k2][c] for k2 in (k - 1, k + 1) if k2 < n]
                new[k][c] = hull[k][c] * 0.5 + sum(nb, Vector()) * (0.5 / len(nb))
        hull = new
    if post:      # и после сглаживания: оно тянуло заправленный низ рубахи вверх к напуску — низ вылезал из-под пояса юбки
        hull = [[post(k, c, q, dirs[c]) for c, q in enumerate(row)] for k, row in enumerate(hull)]
    push_out(hull[2:], dirs, push_bvh, gap * 0.8)
    W0 = plen(hull[0], wrap)
    m = len(ths); g = [0.5 - 0.5 * math.cos(2 * math.pi * folds * c / (m if wrap else m - 1)) for c in range(m)]
    start, flat = [], []
    for k, row in enumerate(hull):
        t = k / (n - 1)
        W = W_fn(k, t, row) if W_fn else max(plen(row), W0 + (W_end - W0) * t ** P["flare_pow"])
        # складки на старте — плавные выпуклости наружу (по радиусу), глубина растёт от ворота к подолу; кромки на месте.
        # Не добор до W: длина ряда «накинутой» формы скачет от ряда к ряду, и складки шли горизонтальными валиками
        a = P["fold_cap"] * smoothstep(0.08, 0.6, t) if k >= 2 else 0.0
        start.append([q + dirs[c] * a * g[c] for c, q in enumerate(row)])
        sc = W / plen(row, wrap)
        flat.append([Vector((C.x + (q.x - C.x) * sc, C.y + (q.y - C.y) * sc, q.z)) for q in row])
    bm = bmesh.new()
    V = [[bm.verts.new(q) for q in row] for row in start]
    uvl = bm.loops.layers.uv.new("UVMap")
    idx = {v: (k, c) for k, row in enumerate(V) for c, v in enumerate(row)}
    u0, u1, v0, v1 = uv_rect
    span = m if wrap else m - 1
    for k in range(n - 1):
        for c in range(span):
            c2 = (c + 1) % m
            f = bm.faces.new((V[k][c], V[k][c2], V[k + 1][c2], V[k + 1][c]))
            for l in f.loops:
                kk, cc = idx[l.vert]
                if wrap and c2 == 0 and cc == 0 and l.vert in (V[k][0], V[k + 1][0]):
                    cc = m                       # шов развёртки: последний столбец замыкается на 1.0
                l[uvl].uv = (u1 - (u1 - u0) * kk / (n - 1), v0 + (v1 - v0) * cc / span)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = replace_obj(name, me)
    flip_outward(me, lambda q: Vector((C.x, C.y, q.z)))
    for f in me.polygons:
        f.use_smooth = True
    o.shape_key_add(name="Basis"); kf = o.shape_key_add(name="flat")
    for k, row in enumerate(flat):
        for c, q in enumerate(row):
            kf.data[k * m + c].co = q
    pin = o.vertex_groups.new(name="pin")
    pin.add(list(range(m)), 1.0, "REPLACE"); pin.add(list(range(m, 2 * m)), 0.6, "REPLACE")
    # кокетка: ткань на плечах держится по форме (у настоящего плаща её держат ворот, пелерина и трение о плечи;
    # без этого тяжёлое полотнище сползало с покатых плеч к середине спины и уезжало вбок)
    if pin_len > 0:
        for k in range(2, n):
            for c in range(m):
                L = Lc[c] * k / (n - 1)
                w = 1.0 - smoothstep(pin_len, pin_len + pin_fade, L)
                if pin_th is not None:
                    w *= 1.0 - smoothstep(pin_th, pin_th + math.radians(20), abs(ths[c]))
                if w > 1e-3:
                    pin.add([k * m + c], w, "REPLACE")
    info = {"rows": n, "cols": m, "L": [round(min(Lc), 3), round(max(Lc), 3)], "W0": round(W0, 3), "W_end": round(W_end, 3),
            "hull_end": round(plen(hull[-1], wrap), 3)}
    def emin(G):
        e = [(G[k][c] - G[k][c + 1]).length for k in range(n) for c in range(m - 1)]
        f = [(G[k][c] - G[k + 1][c]).length for k in range(n - 1) for c in range(m)]
        ke = max(range(len(e)), key=lambda i: e[i]); kf_ = max(range(len(f)), key=lambda i: f[i])
        return [round(min(e), 4), round(max(e), 4), round(min(f), 4), round(max(f), 4),
                "v@", divmod(kf_, m), "h@", divmod(ke, m - 1)]
    info["edge_start"] = emin(start); info["edge_flat"] = emin(flat); info["edge_hull"] = emin(hull)
    return o, kf, info


def simulate(o, kf, colliders, p, over=None, pose="sew"):
    """pose: sew — скелет стоит в sew_pose; lower — за первые pose_frames кадров переходит из А-позы в sew_pose
    (препятствия на скелете идут за ним); rest — А-поза"""
    p = dict(p, **(over or {}))
    if pose == "rest":
        rig().animation_data_clear(); rest()
    else:
        pose_keys(p, pose == "lower")
    # закреплённые вершины Blender ведёт к форме ПОКОЯ (rest shape key), а не к стартовой: заправленный низ рубахи раздувало
    # на напуск, горловину — на свободу по груди. Покой закреплённых = старт (по весу закрепления)
    gi = o.vertex_groups["pin"].index; base = o.data.shape_keys.key_blocks[0]
    for v in o.data.vertices:
        w = next((g_.weight for g_ in v.groups if g_.group == gi), 0.0)
        if w > 0:
            kf.data[v.index].co = kf.data[v.index].co.lerp(base.data[v.index].co, w)
    cols = []
    for co_ in colliders:
        if co_ is None:
            continue
        m_ = co_.modifiers.new("Collision", "COLLISION"); cols.append((co_, m_))
        co_.collision.thickness_outer = p["body_dist"]; co_.collision.cloth_friction = 5
    cl = o.modifiers.new("Cloth", "CLOTH"); st = cl.settings
    st.quality = int(p["quality"]); st.mass = p["mass"]; st.tension_stiffness = p["tension"]; st.compression_stiffness = p["compression"]
    st.shear_stiffness = p["shear"]; st.bending_stiffness = p["bending"]; st.air_damping = p["air"]
    st.vertex_group_mass = "pin"; st.pin_stiffness = 5; st.rest_shape_key = kf
    cs = cl.collision_settings; cs.distance_min = 0.003; cs.collision_quality = 4
    cs.use_self_collision = bool(p["self_coll"]); cs.self_distance_min = p["self_dist"]; cs.self_friction = 5
    sc = bpy.context.scene
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = p["frames"]; sc.frame_start = 1; sc.frame_end = p["frames"]
    prev = None; moves = []
    for fr in range(1, p["frames"] + 1):
        sc.frame_set(fr)
        if fr % 10 == 0:
            cur = [v.co.copy() for v in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]
            if prev:
                moves.append(round(sum((a - b).length for a, b in zip(cur, prev)) / len(cur) * 1000, 2))
            prev = cur
    res = [v.co.copy() for v in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]
    o.modifiers.remove(cl); o.shape_key_clear()
    for v, q in zip(o.data.vertices, res):
        v.co = q
    o.data.update()
    for co_, m_ in cols:
        co_.modifiers.remove(m_)
    o.vertex_groups.remove(o.vertex_groups["pin"])
    sc.frame_set(1)
    if pose == "lower":
        pose_keys(p, False)
    return moves


def build_hood(p, C, zcol, support, colliders):
    """капюшон опущен: мешок из двух слоёв, лежит на спине поверх пелерины. Внутренний слой пришит к вороту (сзади ±угол),
    наружный начинается от края лицевого выреза — он лежит дугой ниже ворота (концепт: верх ~на 6 см ниже основания шеи),
    между слоями — полость капюшона (видна сверху тёмной щелью). Слои сшиты по бокам и сходятся в острие на лопатках."""
    sup = make_bvh([(o, lambda o, f: True) for o in support])
    def ysurf(x, z):
        h = sup.ray_cast(Vector((x, 0.6, z)), Vector((0, -1, 0)), 0.8)
        return h[0].y if h[0] is not None else 0.12
    n, M = int(p["hood_rows"]), int(p["hood_cols"])
    zc0 = zcol(0); ztip = zc0 - p["hood_len"]
    def width(v):          # полуширина мешка по высоте (концепт сзади: у ворота ±13, шире на трети, к острию — скругление)
        return p["hood_w"] * (1 + 0.15 * math.sin(math.pi * min(v / 0.6, 1))) * math.sqrt(max(1 - max(v - 0.55, 0) / 0.45, 0) ** 1.3 + 1e-6)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    rows = []
    for k in range(n):
        v = k / (n - 1); w = max(width(v), p["hood_tip"])   # острие скруглено: узкие ряды давали рёбра 0,3 мм — ткань сжималась в ком
        ring = []
        for layer in (0, 1):
            for j in range(M + 1):
                if layer == 1 and j in (0, M):
                    continue                  # боковые швы — общие вершины слоёв
                jj = j if layer == 0 else M - j
                x = -w + 2 * w * jj / M; e = 1 - (x / w) ** 2
                # внутренний слой: от ворота (по углу на этом x) к острию
                th = math.asin(max(-1, min(1, x / max(p["hood_w"] * 1.05, 1e-3))))
                z = zcol(th) + (ztip - zcol(th)) * v
                if layer == 1:          # наружный: от края выреза — ниже ворота дугой, сходит на нет к острию и к швам
                    z -= p["hood_drop"] * (1 - v) ** 1.5 * e
                y = ysurf(x, z) + p["hood_gap"]
                if layer == 1:
                    y += (p["hood_open"] * (1 - v) ** 2 + p["hood_bulge"] * math.sin(math.pi * min(v, 1))) * math.sqrt(max(e, 0))
                ring.append(bm.verts.new((x, y, z)))
        rows.append(ring)
    L = len(rows[0])
    for k in range(n - 1):
        for j in range(L):
            j2 = (j + 1) % L
            if j == M:           # между правым швом и наружным слоем — обычная грань; полость сверху открыта (ряд 0)
                pass
            f = bm.faces.new((rows[k][j], rows[k][j2], rows[k + 1][j2], rows[k + 1][j]))
            for l in f.loops:
                kk = next(i for i in (k, k + 1) if l.vert in rows[i]); jj = rows[kk].index(l.vert)
                if jj == 0 and l.vert in (rows[k][j2], rows[k + 1][j2]) and j2 == 0:
                    jj = L
                l[uvl].uv = (0.82 + 0.18 * kk / (n - 1), 0.6 * jj / L)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    me = bpy.data.meshes.new(NAME + "_hood"); bm.to_mesh(me); bm.free()
    o = replace_obj(NAME + "_hood", me)
    for f in me.polygons:
        f.use_smooth = True
    # нормали наружу: от середины полости
    cen = sum((v.co for v in me.vertices), Vector()) / len(me.vertices)
    flip_outward(me, lambda q: Vector((cen.x, cen.y, q.z)))
    o.shape_key_add(name="Basis"); kf = o.shape_key_add(name="flat")
    pin = o.vertex_groups.new(name="pin")
    # верх держится формой: у ворота сходятся три шва (полотнище, пелерина, капюшон) — там открытые края,
    # о них ткань сминалась в ком (2026-12-04); дальше вниз — свободно
    for k, w in enumerate(p["hood_pin"]):
        pin.add(list(range(k * L, k * L + L)), w, "REPLACE")
    pin.add(list(range(M + 1)), 1.0, "REPLACE")          # шов ворота — намертво
    return o, kf


def preview_mat(o, rgb):
    mat = bpy.data.materials.get("_cloak_prev") or bpy.data.materials.new("_cloak_prev")
    mat.diffuse_color = (*[c / 255 for c in rgb], 1)
    o.data.materials.clear(); o.data.materials.append(mat)


# ---------------- детали
def calm_edge(o, n, m, iters, sides=True):
    """открытый край детали (подол и боковые кромки сетки n × m) сглаживается ВДОЛЬ края: мелкие зубцы — неуспокоенные
    вершины края; крупные складки (длина волны в 10+ вершин) три соседа не трогают"""
    vs = o.data.vertices
    lines = [[(n - 1) * m + c for c in range(m)], [(n - 2) * m + c for c in range(m)]]
    if sides:
        lines += [[k * m for k in range(2, n)], [k * m + m - 1 for k in range(2, n)],
                  [k * m + 1 for k in range(2, n)], [k * m + m - 2 for k in range(2, n)]]
    for _ in range(int(iters)):
        for ln in lines:
            cs = [vs[i].co.copy() for i in ln]
            for j in range(1, len(ln) - 1):
                vs[ln[j]].co = cs[j] * 0.5 + (cs[j - 1] + cs[j + 1]) * 0.25
    o.data.update()


def relax_grid(o, n, m, iters, from_row=2):
    """мягкое сглаживание посчитанной детали по сетке n × m: мелкая рябь (волна в 2–3 вершины, 2–4 см) у плотной шерсти
    невозможна, а на подробной сетке витрины читается «бахромой». Крупные складки остаются. Край сглаживается только
    вдоль себя — деталь не садится"""
    vs = o.data.vertices
    for _ in range(int(iters)):
        cs = [v.co.copy() for v in vs]
        for k in range(from_row, n):
            for c in range(m):
                nb = []
                if 0 < c < m - 1:
                    nb += [cs[k * m + c - 1], cs[k * m + c + 1]]
                if k < n - 1 and (0 < c < m - 1 or not nb):
                    nb += [cs[(k - 1) * m + c], cs[(k + 1) * m + c]]
                if c in (0, m - 1) and k < n - 1:
                    nb = [cs[(k - 1) * m + c], cs[(k + 1) * m + c]]
                if nb:
                    vs[k * m + c].co = cs[k * m + c] * 0.5 + sum(nb, Vector()) * (0.5 / len(nb))
    o.data.update()


def grid_lod(o, n, m, rows, cols, name):
    """LOD1 детали — прореженная сетка выкройки: rows × cols из n × m (первые и последние ряд/столбец остаются).
    Decimate рвал ровный край в зубцы и ломал складку поперёк; здесь грани идут вдоль ткани, развёртка та же"""
    rows, cols = min(int(rows), n), min(int(cols), m)
    ks = sorted({round(i * (n - 1) / (rows - 1)) for i in range(rows)})
    cs = sorted({round(j * (m - 1) / (cols - 1)) for j in range(cols)})
    uv = {}
    for l, d in zip(o.data.loops, o.data.uv_layers[0].data):
        uv[l.vertex_index] = d.uv.copy()
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    V = [[bm.verts.new(o.matrix_world @ o.data.vertices[k * m + c].co) for c in cs] for k in ks]
    src = {V[i][j]: ks[i] * m + cs[j] for i in range(len(ks)) for j in range(len(cs))}
    for i in range(len(ks) - 1):
        for j in range(len(cs) - 1):
            f = bm.faces.new((V[i][j], V[i][j + 1], V[i + 1][j + 1], V[i + 1][j]))
            for l in f.loops:
                l[uvl].uv = uv[src[l.vert]]
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    g = replace_obj(name, me)
    # ориентация граней — как у исходной детали (наружу)
    a = o.data.polygons[len(o.data.polygons) // 2]
    best = min(me.polygons, key=lambda f: (f.center - o.matrix_world @ a.center).length)
    if best.normal.dot(o.matrix_world.to_3x3() @ a.normal) < 0:
        for f in me.polygons:
            f.flip()
    for f in me.polygons:
        f.use_smooth = True
    return g, len(cs)


def shift_normal(o, d):
    """сдвиг вершин по нормали на d (LOD1 — один слой по наружной стороне ткани; капюшон — внутрь полости)"""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * d
    bm.to_mesh(o.data); bm.free()


def build(p=P):
    rest()
    b = body(); C = Vector((0, p["cy"], 0))
    nz = bh("Neck").z; zb, zf = nz + p["collar_back"], nz + p["collar_front"]
    zcol = lambda t: zb - (zb - zf) * (1 - math.cos(t)) / 2
    ankle = (bh("LeftFoot").z + bh("RightFoot").z) / 2
    zhem = ankle + p["cape_hem"]
    am = arm_faces(b)
    blc = blouse_proxy(p)
    skirt = bpy.data.objects.get("Heroine_Lower_Skirt"); belt = bpy.data.objects.get("Heroine_Belt_Satchel")
    boots = bpy.data.objects.get("Heroine_Feet_Boots")
    ALL = lambda o, f: True
    under = [(skirt, ALL), (belt, ALL), (boots, ALL)]
    info = {"zcol": [round(zb, 3), round(zf, 3)], "zhem": round(zhem, 3)}
    # 1. полотнище — за спиной: руки в «накидку» не входят (края лягут позади них), рукава тоже
    hull1 = make_bvh([(b, lambda o, f: f.material_index not in am)] +
                     [(x, lambda o, f: abs((o.matrix_world @ f.center).x) < 0.19) for x in blc] + under)
    push1 = make_bvh([(b, ALL)] + [(x, ALL) for x in blc] + under)
    N1 = p["cape_cols"]; th1 = math.radians(p["cape_th"])
    ths = [-th1 + 2 * th1 * c / (N1 - 1) for c in range(N1)]
    cape, kf, i1 = piece(NAME + "_cape", hull1, push1, C, ths, zcol, zhem, None,
                         lambda t, d: ray_r(hull1, C, zcol(t), d) + p["collar_gap"], p["gap"],
                         p["cape_hem_len"], p["cape_folds"], p["row_step"], (0.0, 0.60, 0.0, 1.0), p["yoke"], p["yoke_fade"],
                         pin_th=math.radians(p["yoke_th"]))
    preview_mat(cape, (52, 74, 72))
    i1["moves"] = simulate(cape, kf, [o for i, grp in enumerate([[b], blc, [skirt], [belt], [boots]]) if int(p["coll"]) >> i & 1 for o in grp],
                           p, pose=p["cape_start"])
    calm_edge(cape, i1["rows"], i1["cols"], p["edge_smooth"])
    info["cape"] = i1
    parts = [cape]
    if p["upto"] in (0, 2, 3):
        # 2. пелерина — поверх полотнища, накрывает плечи (руки — да: шапочка на плече)
        cap_rest = p["capelet_start"] == "rest"
        cape_col = cape if cap_rest else cape_posed_copy(cape, p)
        rest() if cap_rest else set_pose(p["sew_pose"])
        hull2 = make_bvh([(b, ALL)] + [(x, ALL) for x in blc] + [(cape_col, ALL)])
        N2 = p["capelet_cols"]; th2 = math.radians(p["capelet_th"])
        ths = [-th2 + 2 * th2 * c / (N2 - 1) for c in range(N2)]
        r0 = lambda t, d: ray_r(hull2, C, zcol(t), d) + p["collar_gap"]
        # ширина края пелерины — capelet_full × обхват «накинутой» формы на её длине
        Lcap = lambda t: p["capelet_len"] + (p["capelet_len_front"] - p["capelet_len"]) * smoothstep(math.radians(110), math.radians(170), abs(t))
        tmp, _, ti = piece("_capelet_probe", hull2, hull2, C, ths, zcol, zcol(0) - 0.45, Lcap, r0,
                           p["capelet_gap"], 1.0, 0, p["row_step"], (0, 1, 0, 1))
        W2 = p["capelet_full"] * ti["hull_end"]
        bpy.data.objects.remove(tmp, do_unlink=True)
        capelet, kf2, i2 = piece(NAME + "_capelet", hull2, hull2, C, ths, zcol, zcol(0) - 0.45, Lcap, r0,
                                 p["capelet_gap"], W2, p["capelet_folds"], p["row_step"] * 0.6, (0.62, 0.80, 0.0, 1.0),
                                 p["capelet_yoke"], p["capelet_yoke_fade"])
        preview_mat(capelet, (52, 74, 72))
        i2["moves"] = simulate(capelet, kf2, [b] + blc + [cape_col], p, {"bending": p["capelet_bending"]}, pose="lower" if cap_rest else "sew")
        relax_grid(capelet, i2["rows"], i2["cols"], p["capelet_relax"])
        calm_edge(capelet, i2["rows"], i2["cols"], p["edge_smooth"])
        info["capelet"] = i2
        parts.append(capelet)
    if p["upto"] in (0, 3) and int(p["hood"]):
        set_pose(p["sew_pose"])
        hood, kf3 = build_hood(p, C, zcol, [capelet, cape_col, b], [b] + blc + [cape_col, capelet])
        preview_mat(hood, (52, 74, 72))
        if p["hood_frames"] > 0:
            info["hood_moves"] = simulate(hood, kf3, [b, capelet], p,
                                          {"frames": int(p["hood_frames"]), "bending": p["hood_bending"], "body_dist": p["hood_dist"], "self_coll": 0})
        else:
            hood.shape_key_clear(); hood.vertex_groups.clear()
        parts.append(hood)
    for x in blc + [x for x in [bpy.data.objects.get("_cape_posed")] if x]:
        bpy.data.objects.remove(x, do_unlink=True)
    set_pose(p["sew_pose"])
    for o in parts:
        W = [o.matrix_world @ v.co for v in o.data.vertices]
        info[o.name.split("_")[-1] + "_box"] = [round(min(q.x for q in W), 3), round(max(q.x for q in W), 3),
                                               round(min(q.y for q in W), 3), round(max(q.y for q in W), 3),
                                               round(min(q.z for q in W), 3), round(max(q.z for q in W), 3)]
    return parts, info


# ---------------- сборка: брошь, LOD0/LOD1, роспись, кости и веса
PAL_C = dict(cloak=(52, 74, 72), amber=(214, 132, 38), gold=(176, 138, 64))   # концепт 06: бирюзово-зелёный (46–58, 68–78, 70–73)


def brooch(p, capelet, segs):
    """брошь у ворота спереди — где сходятся лопасти пелерины: янтарь в золотом ободке. Развёртка — свой уголок текстуры"""
    m = int(p["capelet_cols"]); vs = capelet.data.vertices
    a, b_ = capelet.matrix_world @ vs[0].co, capelet.matrix_world @ vs[m - 1].co
    c = (a + b_) / 2 + Vector((0, -p["brooch_out"], -p["brooch_down"]))
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    R = p["brooch_r"]
    for r1, r2, dep, off, v0 in ((R * 1.25, R * 1.15, 0.004, 0.0, 0.78), (R, R * 0.7, 0.007, -0.003, 0.66)):
        geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r1, radius2=r2, depth=dep)["verts"]
        bmesh.ops.rotate(bm, verts=geom, cent=Vector(), matrix=Matrix.Rotation(math.pi / 2, 3, "X"))   # ось конуса — вперёд (−y)
        bmesh.ops.translate(bm, verts=geom, vec=c + Vector((0, off, 0)))
        gs = set(geom)
        for f in bm.faces:
            if all(v in gs for v in f.verts):
                for l in f.loops:
                    q = l.vert.co - c
                    l[uvl].uv = (0.86 + 0.08 * (q.x / (2 * R * 1.3) + 0.5), v0 + 0.08 * (q.z / (2 * R * 1.3) + 0.5))
    me = bpy.data.meshes.new("_brooch"); bm.to_mesh(me); bm.free()
    return replace_obj("_brooch%d" % segs, me)


def join(objs, name):
    select_only(objs[0])
    for o in objs[1:]:
        o.select_set(True)
    bpy.ops.object.join()
    o = objs[0]; o.name = name; o.data.name = name
    return o


def paint(obj, size, p):
    import numpy as np
    g = {"__name__": "paint", "PAINT_RUN": False}
    exec(open(REPO_BL + "heroine_v2_paint.py", encoding="utf8").read(), g)
    g["OUT"] = TEX_DIR
    I, P_, N_, M_ = g["raster_mat"](obj, size)
    u = (I[:, 0] + 0.5) / size; v = (I[:, 1] + 0.5) / size
    lin = g["lin"]
    col = np.tile(lin(PAL_C["cloak"]), (len(u), 1))
    rng = np.random.default_rng(9); ph = rng.random(5) * 6.28
    s_ = sum(np.sin(2 * np.pi * v * k + ph[i]) for i, k in enumerate((5, 9, 14, 23, 33))) / 5      # мазки вдоль ткани
    col *= (1 + 0.07 * s_)[:, None]
    br = u > 0.855
    col[br & (v > 0.655) & (v < 0.745)] = lin(PAL_C["amber"])
    col[br & (v > 0.775) & (v < 0.865)] = lin(PAL_C["gold"])
    tex, f = g["splat"](size, I, col)
    # AO — только от того, что под плащом и рядом; копии вещей (вторая детализация) и старый плащ не затеняют
    keep = {obj.name, "Heroine_Body", (under_names(p) or [""])[0], "Heroine_Lower_Skirt", "Heroine_Belt_Satchel",
            "Heroine_Feet_Boots", "Heroine_Hair_Free"}
    was = {x.name: x.hide_render for x in bpy.data.objects}
    for x in bpy.data.objects:
        if x.type == "MESH":
            x.hide_render = x.name not in keep
    ao = g["bake_ao"](obj, size)
    for x in bpy.data.objects:
        x.hide_render = was.get(x.name, x.hide_render)
    tex = g["finish"](tex, f, ao, 41, size)
    # брошь пришивается после росписи (у неё нет толщины ткани) — её уголок красится прямо в текстуре
    for (v0, v1), c in (((0.655, 0.745), "amber"), ((0.775, 0.865), "gold")):
        tex[int(v0 * size):int(v1 * size), int(0.855 * size):int(0.945 * size)] = lin(PAL_C[c])
    return tex, g


def bone_ok(p, arm=False):
    """кости тела, за которыми идёт плащ выше chain_top; arm — ещё и плечевая (Arm, не предплечье)"""
    base = lambda n: any(t in n for t in p["w_bones"].split(",")) and "Arm" not in n
    return (lambda n: base(n) or (n.endswith("Arm") and "Fore" not in n)) if arm else base


def cape_posed_copy(cape, p):
    """полотнище сшито в А-позе, а пелерина и капюшон шьются поверх него в позе sew_pose. Верх полотнища пойдёт за
    рубахой (cape_w=sleeve) — значит, препятствием для них должно быть полотнище, каким оно БУДЕТ в этой позе:
    временная копия, вершины перенесены теми же весами (ближайшая точка рубахи в А-позе, спад к chain_top)"""
    o = replace_obj("_cape_posed", cape.data.copy()); o.matrix_world = cape.matrix_world.copy()
    if p["cape_w"] != "sleeve" or p["arm_w"] != "sleeve" or not under_names(p) or p["sew_pose"] == "rest":
        return o
    rest()
    ws = posed_weights_fn(bpy.data.objects[under_names(p)[0]], bone_ok(p, True))
    set_pose(p["sew_pose"])
    r = rig(); rw = r.matrix_world; irw = rw.inverted(); mw = o.matrix_world; imw = mw.inverted()
    M = {pb.name: pb.matrix @ pb.bone.matrix_local.inverted() for pb in r.pose.bones}
    I = Matrix.Identity(4); ztop = p["chain_top"]
    for v in o.data.vertices:
        q = mw @ v.co
        al = smoothstep(ztop - p["chain_blend"], ztop, q.z)
        if al <= 0:
            continue
        d = ws(q); t = sum(d.values())
        if t <= 1e-6:
            continue
        S = I * (1 - al)
        for n, x in d.items():
            S = S + M[n] * (al * x / t)
        v.co = imw @ (rw @ (S @ (irw @ q)))
    o.data.update()
    return o


def cape_verts(ob):
    """вершины полотнища — по острову развёртки (u < 0.61; пелерина, капюшон и брошь — правее)"""
    out = set(); uv = ob.data.uv_layers[0].data
    for l in ob.data.loops:
        if uv[l.index].uv.x < 0.61:
            out.add(l.vertex_index)
    return out


def posed_weights_fn(src, only=None):
    """как body_weights_fn, но ближайшая точка ищется на вещи src В ТЕКУЩЕЙ ПОЗЕ (плащ сшит в позе idle)"""
    co, polys, _ = posed_mesh_world(src)
    bvh = BVHTree.FromPolygons(co, polys)
    gi = {g.index: g.name for g in src.vertex_groups}
    vw = [{gi[g.group]: g.weight for g in v.groups} for v in src.data.vertices]

    def f(w):
        loc, nrm, fi, dist = bvh.find_nearest(w)
        ws_ = poly_3d_calc([co[i] for i in polys[fi]], loc)
        acc = {}
        for i, x in zip(polys[fi], ws_):
            for n, y in vw[i].items():
                if only is None or only(n):
                    acc[n] = acc.get(n, 0) + x * y
        return acc
    return f


def smooth_weights(ob, per, iters):
    """веса сглаживаются по рёбрам сетки (каждая вершина — пополам со средним соседей)"""
    nb = [[] for _ in per]
    for e in ob.data.edges:
        a, b = e.vertices; nb[a].append(b); nb[b].append(a)
    for _ in range(int(iters)):
        new = []
        for i, d in enumerate(per):
            if not nb[i]:
                new.append(d); continue
            acc = {k: x * 0.5 for k, x in d.items()}
            f = 0.5 / len(nb[i])
            for j in nb[i]:
                for k, x in per[j].items():
                    acc[k] = acc.get(k, 0) + x * f
            new.append(acc)
        per = new
    return per


def unpose(ob, pose, skip=()):
    """обратный скиннинг: вещь сшита в позе pose, а сетка в файле должна стоять в позе покоя (А-поза). Каждая вершина
    переносится матрицей, обратной её смеси костей, — тогда в позе pose скелет вернёт ровно посчитанную ткань.
    Возвращает наибольшую ошибку возврата в позу, мм"""
    if pose in (None, "rest"):
        return 0.0
    set_pose(pose)
    r = rig(); rw = r.matrix_world; irw = rw.inverted(); mw = ob.matrix_world; imw = mw.inverted()
    M = {pb.name: pb.matrix @ pb.bone.matrix_local.inverted() for pb in r.pose.bones}
    gn = {g.index: g.name for g in ob.vertex_groups}
    posed = [mw @ v.co for v in ob.data.vertices]
    for v in ob.data.vertices:
        if v.index in skip:           # сшито в позе покоя — уже на месте
            continue
        S = Matrix(((0,) * 4,) * 4); tot = 0.0
        for g in v.groups:
            m_ = M.get(gn[g.group])
            if m_ is not None and g.weight > 0:
                S = S + m_ * g.weight; tot += g.weight
        if tot > 1e-6:
            v.co = imw @ (rw @ ((S * (1.0 / tot)).inverted() @ (irw @ posed[v.index])))
    ob.data.update()
    am = ob.modifiers.get("Armature") or ob.modifiers.new("Armature", "ARMATURE"); am.object = r
    bpy.context.view_layer.update()
    co, _, _ = posed_mesh_world(ob)
    return round(max((a - b).length for i, (a, b) in enumerate(zip(co, posed)) if i not in skip) * 1000, 3)


def cloak_bones_weights(objs, p):
    """цепочки cloak_<цепь>_<кость> (родитель Spine2) по полотнищу; выше chain_top — веса с тела (спина, шея, ключицы,
    без рук и головы): пелерина и капюшон идут за плечами, полотнище качают свои цепочки (пружины в коде)"""
    W = [objs[0].matrix_world @ v.co for v in objs[0].data.vertices]
    yc = bh("Spine").y
    ang = lambda q: math.degrees(math.atan2(q.x, q.y - yc))      # 0 — спина, ±180 — перед
    N, K = int(p["chains"]), int(p["bones"])
    angs = [-p["chain_span"] + 2 * p["chain_span"] * i / (N - 1) for i in range(N)]
    ztop = p["chain_top"]; hem = min(q.z for q in W)
    zj = [ztop - (ztop - hem) * k / K for k in range(K + 1)]
    step = 2 * p["chain_span"] / (N - 1)
    joints = []
    for a in angs:
        js = []
        for z in zj:
            sl = [q for q in W if abs(((ang(q) - a + 180) % 360) - 180) < step / 2 and abs(q.z - z) < 0.05]
            if not sl:
                sl = sorted(W, key=lambda q: abs(((ang(q) - a + 180) % 360) - 180) + abs(q.z - z) * 100)[:6]
            js.append(Vector((sum(q.x for q in sl) / len(sl), sum(q.y for q in sl) / len(sl), z)))
        joints.append(js)
    r = rig(); select_only(r)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = r.data.edit_bones
    for b_ in [b_ for b_ in eb if b_.name.startswith("cloak_")]:
        eb.remove(b_)
    imw = r.matrix_world.inverted()
    for c, js in enumerate(joints):
        prev = eb[PFX + "Spine2"]
        for k in range(K):
            b_ = eb.new("cloak_%d_%d" % (c, k)); b_.head = imw @ js[k]; b_.tail = imw @ js[k + 1]
            b_.parent = prev; b_.use_connect = k > 0; b_.use_deform = True; prev = b_
    bpy.ops.object.mode_set(mode="OBJECT")
    allowed = bone_ok(p)
    wf = body_weights_fn(only=allowed)
    # пелерина над плечом частично идёт за плечевой костью (Arm, не предплечье): без этого поднятая рука её прокалывала
    arm_ok = bone_ok(p, True)
    wfa = body_weights_fn(only=arm_ok)
    # arm_w=sleeve: пелерина и капюшон берут веса с рубахи ПОД ними (ближайшая точка рукава в позе шитья) — слои двигаются
    # вместе, рукав не выходит из-под пелерины ни при какой позе руки. Полотнище — по-прежнему с тела без рук: оно позади рук
    sleeve = p["arm_w"] == "sleeve" and under_names(p)
    rest()
    ws_rest = posed_weights_fn(bpy.data.objects[under_names(p)[0]], arm_ok) if sleeve and p["cape_w"] == "sleeve" else None
    set_pose(p["sew_pose"])
    ws = posed_weights_fn(bpy.data.objects[under_names(p)[0]], arm_ok) if sleeve else None
    err = []
    for ob in objs:
        per = []
        ucape = cape_verts(ob)
        for vi, q in enumerate(ob.matrix_world @ v.co for v in ob.data.vertices):
            al = smoothstep(ztop - p["chain_blend"], ztop, q.z)
            wts = {}
            src = ws_rest if vi in ucape else ws       # полотнище сшито в А-позе, остальное — в позе sew_pose
            if al > 0 and src:
                for k_, x in (src(q) or {PFX + "Spine2": 1.0}).items():
                    wts[k_] = wts.get(k_, 0) + x * al
            elif al > 0:
                ax = p["arm_share"] * smoothstep(p["arm_from"], p["arm_from"] + 0.09, abs(q.x))
                for fn, sh_ in ((wf, 1 - ax), (wfa, ax)):
                    if sh_ <= 0:
                        continue
                    for k_, x in (fn(q) or {PFX + "Spine2": 1.0}).items():
                        wts[k_] = wts.get(k_, 0) + x * al * sh_
            if al < 1:
                a = max(min(ang(q), angs[-1]), angs[0])
                ci = min(int((a - angs[0]) / step), N - 2); fa = (a - angs[ci]) / step
                t = (ztop - q.z) / (ztop - hem) * K
                hats = [max(0.0, 1 - abs(t - (k + 0.5))) for k in range(K)]
                if t <= 0.5: hats[0] = 1.0
                if t >= K - 0.5: hats[-1] = 1.0
                sh = sum(hats) or 1.0
                for cc, wc in ((ci, 1 - fa), (ci + 1, fa)):
                    for k, hk in enumerate(hats):
                        x = (1 - al) * wc * hk / sh
                        if x > 1e-3:
                            n_ = "cloak_%d_%d" % (cc, k); wts[n_] = wts.get(n_, 0) + x
            per.append(wts)
        set_weights(ob, smooth_weights(ob, per, p["w_smooth"]))
        err.append(unpose(ob, p["sew_pose"], skip=ucape))
    rest()
    return {"chains": N, "bones": K, "hem": round(hem, 3), "unpose_err_mm": err}


def finish(parts, info, p=P):
    cape, capelet = parts[:2]; hood = parts[2] if len(parts) > 2 else None
    br0 = brooch(p, capelet, 20); br1 = brooch(p, capelet, 8)
    for name in ("Heroine_Cloak_Base", "Heroine_Cloak_Base_LOD0", NAME, NAME + "_LOD0"):   # старый плащ генератора (отклонён)
        o = bpy.data.objects.get(name)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    th = p["thickness"]
    # LOD1 «игра»: полотнище и пелерина — прореженная сетка выкройки, капюшон (мешок) — упрощение. Один слой стоит по НАРУЖНОЙ
    # стороне ткани (сдвиг на толщину), по открытым краям — кромка-подворот внутрь: с камеры виден толстый срез, а не лист.
    # Край у ворота (ряд 0) без кромки: он под капюшоном и волосами
    g1, c1 = grid_lod(cape, info["cape"]["rows"], info["cape"]["cols"], p["lod1_cape_rows"], p["lod1_cape_cols"], "_lod1_cape")
    g2, c2 = grid_lod(capelet, info["capelet"]["rows"], info["capelet"]["cols"], p["lod1_capelet_rows"], p["lod1_capelet_cols"], "_lod1_capelet")
    g3 = None
    if hood:
        g3 = replace_obj("_lod1_hood", hood.data.copy())
        select_only(g3)
        d = g3.modifiers.new("dec", "DECIMATE"); d.ratio = p["lod1_hood_tris"] / tris(g3)
        bpy.ops.object.modifier_apply(modifier="dec")
    for g_, cols_ in ((g1, c1), (g2, c2)):
        shift_normal(g_, th)
        lip(g_, th, p["lip_depth"], pick=lambda e, n_=cols_: not all(v.index < n_ for v in e.verts), sharp=True,
            smooth=p["lip_smooth"])
    if g3 and p["lod1_hood_lip"] > 0:      # край капюшона: кромка в полость. На упрощённой сетке край рваный — кромка шла осколками
        lip(g3, th * p["lod1_hood_lip"], p["lip_depth"] * p["lod1_hood_lip"], sharp=True, smooth=p["lip_smooth"])
    info["lod1_parts"] = [tris(x) for x in (g1, g2, g3, br1) if x]
    lod1 = join([x for x in (g1, g2, g3, br1) if x], NAME)
    # LOD0 «витрина»: сетка прогона + толщина НАРУЖУ (посчитанная поверхность — изнанка: зазор до рубахи остаётся;
    # место под толщину между слоями плаща — body_dist и hood_dist)
    lod0 = join([x for x in (cape, capelet, hood) if x], NAME + "_LOD0")
    attach(lod0, NAME + "_LOD0_Mat")
    if TEX_DIR:
        tex, gp = paint(lod0, p["tex"], p)        # до толщины: изнанка делит развёртку с лицом, в тени — затемняла бы
    thicken(lod0, th)          # не Solidify: у него срез на смятом крае выходил зубцами (см. thicken в outfit_lib)
    lod0 = join([lod0, br0], NAME + "_LOD0")
    info["weights"] = cloak_bones_weights([lod1, lod0], p)
    attach(lod1, NAME + "_Mat"); attach(lod0, NAME + "_LOD0_Mat")
    for o in (lod0, lod1):
        o.data.materials[0].use_backface_culling = False          # один слой ткани — видна изнанка (в Unity — двусторонний)
    info.update({"lod0_tris": tris(lod0), "lod1_tris": tris(lod1)})
    if TEX_DIR:
        import numpy as np
        im0 = gp["save"](NAME + "_LOD0_BaseColor", tex)
        t1 = tex.reshape(p["tex"] // 2, 2, p["tex"] // 2, 2, 3).mean((1, 3))
        im1 = gp["save"](NAME + "_BaseColor", t1)
        use_texture(lod0, im0); use_texture(lod1, im1)
        info["tex_mid_lin"] = [round(float(x), 3) for x in tex[300:700, 100:500].reshape(-1, 3).mean(0)]
    return lod0, lod1


def reweight(p=P):
    """готовый плащ из файла: вернуть сшитую форму (скелет в позе шитья), пересчитать веса, снова вернуть в А-позу"""
    objs = [bpy.data.objects[NAME], bpy.data.objects[NAME + "_LOD0"]]
    set_pose(p["sew_pose"])
    for ob in objs:
        co, _, _ = posed_mesh_world(ob); imw = ob.matrix_world.inverted()
        for v, q in zip(ob.data.vertices, co):
            v.co = imw @ q
        ob.vertex_groups.clear(); ob.data.update()
    return {"weights": cloak_bones_weights(objs, p)}


if globals().get("CLOAK_RUN", True) and int(P["reweight"]):
    info = reweight()
    bpy.ops.wm.save_as_mainfile(filepath=SAVE_AS, copy=True) if SAVE_AS else bpy.ops.wm.save_mainfile()
    report("CLOAKCLOTH", info)
elif globals().get("CLOAK_RUN", True):     # False — только загрузить функции (рубаха-проба берёт их отсюда)
    parts, info = build()
    if P["upto"] == 0:
        finish(parts, info)
    if SAVE_AS:
        bpy.ops.wm.save_as_mainfile(filepath=SAVE_AS, copy=True)
    elif P["upto"] == 0:
        bpy.ops.wm.save_mainfile()
    report("CLOAKCLOTH", info)
