# Героиня v2: сапоги (слой 4 «Обувь», 07_PIPELINE §9.1) под любое тело на скелете Mixamo. Работает в фоне:
#   blender.exe --background <file.blend> --python Tools/Blender/heroine_v2_boots_build.py -- <папка текстур>
# Как строится (концепт heroine_v2/04_boots_on, 17_accessories_flat — рабочий ботинок с отворотом):
#  - колодка — СВОЯ форма, а не обтяжка стопы (обтяжка повторяет пальцы и выглядит носком, не ботинком):
#    горизонтальные сечения-суперэллипсы — след с широким тупым носом и узкой пяткой; нос — высокий «стакан»
#    со скруглённым верхом; выше — подъём к прямому просторному голенищу. Стопа тела задаёт только минимум
#    (вершина не ближе min_gap к телу);
#  - толстая подошва с рантом (шире верха), выемка под сводом между каблуком и носком, нос чуть приподнят;
#  - отворот наружу и вниз — высокий (на концепте около четверти голенища);
#  - шнуровка, швы, протектор — росписью: с 15 м они моделью не читаются, а грани стоят дорого;
#  - веса с тела (стопа, носок, голень).
# Прячет зону Z_Feet. Голень (Z_Shins) НЕ прячет: голенище до середины икры, выше нога в чулке видна
# под юбкой при шаге — если прятать голень, там будет дыра.
import bpy, bmesh, math
exec(open(r"C:\Unity_Projects\StealthCastle\Tools\Blender\heroine_v2_outfit_lib.py", encoding="utf8").read())

TEX_DIR = ARGV[0] if ARGV else None
NAME = "Heroine_Feet_Boots"
P = dict(top_frac=0.55,                  # верх голенища: щиколотка + доля до колена (концепт: середина икры)
         sole=0.036, welt=0.007, toe_spring=0.010, arch=0.016,   # подошва, рант, подъём носка, выемка под сводом
         toe_len=0.032, ball_w=0.016, heel_w=0.008, heel_back=0.012,  # след больше стопы: нос, ширина, пятка
         toe_box=0.040, toe_round=0.060, n_exp=2.3,                   # высота «стакана» носка, скругление, «квадратность»
         shaft_from=0.175, shaft_gap=0.008, flare=0.005,
         cuff_up=0.008, cuff_out=0.007, cuff_down=0.078, cuff_flare=0.016,   # отворот
         segments=20, min_gap=0.006,
         pal=dict(leather=(98, 68, 48), cuff=(84, 58, 44), sole=(44, 33, 28), welt=(112, 82, 58),
                  lace=(56, 40, 32), seam=(70, 50, 38)))


def leg_axis(side, z):
    a, b = bh(side + "Leg"), bh(side + "Foot")   # колено -> щиколотка
    t = (z - b.z) / (a.z - b.z)
    return b + (a - b) * t


def foot_dims(side_x):
    """точки ноги тела (одна сторона), носок, пятка, полуширина у пальцев и у пятки, середина по x"""
    b = body(); me = b.data
    zi = {i for i, m in enumerate(me.materials) if m.name.endswith(("Z_Feet", "Z_Shins"))}
    vs = {v for f in me.polygons if f.material_index in zi for v in f.vertices}
    pts = [b.matrix_world @ me.vertices[i].co for i in vs]
    pts = [q for q in pts if q.x * side_x > 0]
    foot = [q for q in pts if q.z < 0.06]
    tip = min(q.y for q in foot); back = max(q.y for q in foot)
    L = back - tip
    cx = sum(q.x for q in foot) / len(foot)
    ball = [abs(q.x - cx) for q in foot if q.y < tip + 0.45 * L]
    heel = [abs(q.x - cx) for q in foot if q.y > back - 0.25 * L]
    return pts, tip, back, max(ball), max(heel), cx


def section(n, cx, yf, yb, wf, wb, ex):
    """горизонтальное сечение-суперэллипс; начало — перед (−y), по кругу через +x"""
    pts = []
    ym, hl = (yf + yb) / 2, (yb - yf) / 2
    for k in range(n):
        ph = 2 * math.pi * k / n
        s_, c_ = math.sin(ph), math.cos(ph)
        w = wb + (wf - wb) * (0.5 + 0.5 * c_)
        pts.append((cx + w * math.copysign(abs(s_) ** (2 / ex), s_), ym - hl * math.copysign(abs(c_) ** (2 / ex), c_)))
    return pts


DIMS = {}


def build(p=P):
    rest()
    ankle = (bh("LeftFoot").z + bh("RightFoot").z) / 2; knee = (bh("LeftLeg").z + bh("RightLeg").z) / 2
    top = ankle + p["top_frac"] * (knee - ankle)
    bvw = body_bvh_world()
    bm = bmesh.new()
    lay = bm.faces.layers.int.new("lip")    # 1 = отворот, 2 = подошва (свой цвет); слой — до граней (рвёт ссылки)
    N = p["segments"]; S0 = p["sole"]
    info = {}
    for side, sx in (("Left", 1), ("Right", -1)):
        pts, tip, back, wball, wheel, cx = foot_dims(sx)
        yf0 = tip - p["toe_len"]; yb0 = back + p["heel_back"]
        wf0 = wball + p["ball_w"]; wb0 = min(wheel, wball * 0.8) + p["heel_w"]   # пятка уже носка (у щиколотки тело шире)

        # голенище: эллипс по реальному сечению голени (икра сзади оси костей — круг от оси вышел бы вдвое толще)
        lv = []
        z = p["shaft_from"]
        while z <= top + 1e-4:
            sl = [q for q in pts if abs(q.z - z) < 0.03 and q.z > 0.1]   # сетка тела редкая: окно ±3 см
            if not sl:
                z += 0.02; continue
            lv.append((z, (min(q.x for q in sl) + max(q.x for q in sl)) / 2, (min(q.y for q in sl) + max(q.y for q in sl)) / 2,
                       (max(q.x for q in sl) - min(q.x for q in sl)) / 2, (max(q.y for q in sl) - min(q.y for q in sl)) / 2))
            z += 0.02
        rx = max(l[3] for l in lv) + p["shaft_gap"]; ry = max(l[4] for l in lv) + p["shaft_gap"]
        rs = (rx + ry) / 2

        def leg_c(z):
            z = min(max(z, lv[0][0]), lv[-1][0])
            for a_, b_ in zip(lv, lv[1:]):
                if a_[0] <= z <= b_[0]:
                    t = (z - a_[0]) / (b_[0] - a_[0])
                    return Vector((a_[1] + (b_[1] - a_[1]) * t, a_[2] + (b_[2] - a_[2]) * t, z))
            return Vector((lv[-1][1], lv[-1][2], z))
        zt = S0 + p["toe_box"]
        zs = [S0, S0 + 0.012, S0 + 0.024, S0 + 0.036, zt, zt + 0.018, zt + 0.04, zt + 0.065, p["shaft_from"]]
        z = p["shaft_from"]
        while z + 0.04 < top:
            z += 0.04; zs.append(z)
        zs.append(top)
        rings = []
        for z in zs:
            lc = leg_c(z)
            if z <= zt:                                   # нос — «стакан»: перед уходит назад по дуге к верху
                t = (z - S0) / p["toe_box"]
                yf = yf0 + p["toe_round"] * (1 - math.sqrt(max(0.0, 1 - t * t)))
                wf = wf0 * (1 - 0.12 * t * t); yb, wb, ex, cxx = yb0, wb0, p["n_exp"], cx
            else:                                          # подъём: от верха носка к прямому голенищу
                u = smoothstep(zt, p["shaft_from"], z)
                yf = (yf0 + p["toe_round"]) * (1 - u) + (lc.y - ry) * u
                yb = yb0 * (1 - u) + (lc.y + ry) * u
                wf = wf0 * 0.88 * (1 - u) + rx * u; wb = wb0 * (1 - u) + rx * u
                ex = p["n_exp"] * (1 - u) + 2.0 * u; cxx = cx * (1 - u) + lc.x * u
                if z > p["shaft_from"]:
                    fl = p["flare"] * smoothstep(p["shaft_from"], top, z)
                    yf, yb, wf, wb, cxx, ex = lc.y - ry - fl, lc.y + ry + fl, rx + fl, rx + fl, lc.x, 2.0
            rings.append([bm.verts.new((x, y, z)) for x, y in section(N, cxx, yf, yb, wf, wb, ex)])
        # подошва: рант шире следа, выемка под сводом, приподнятый нос
        fp = section(N, cx, yf0, yb0, wf0, wb0, p["n_exp"])
        ymid = (yf0 + yb0) / 2

        def welt(q):
            dx, dy = q[0] - cx, q[1] - ymid
            L_ = math.hypot(dx, dy) or 1
            return q[0] + dx / L_ * p["welt"], q[1] + dy / L_ * p["welt"]
        sole_top = [bm.verts.new((*welt(q), S0)) for q in fp]
        sole_bot = []
        for q in fp:
            x, y = welt(q)
            f = (y - yf0) / (yb0 - yf0)                    # 0 — нос, 1 — пятка
            zb = p["toe_spring"] * smoothstep(0.18, 0.0, f) + p["arch"] * (smoothstep(0.42, 0.52, f) - smoothstep(0.62, 0.70, f))
            sole_bot.append(bm.verts.new((x, y, zb)))
        allr = [sole_bot, sole_top] + rings
        for i in range(len(allr) - 1):
            for k in range(N):
                fc = bm.faces.new((allr[i][k], allr[i][(k + 1) % N], allr[i + 1][(k + 1) % N], allr[i + 1][k]))
                if i < 2:
                    fc[lay] = 2
        bm.faces.new(list(reversed(sole_bot)))[lay] = 2
        info[side] = (leg_c(top), rs)
        DIMS[side] = [round(x, 3) for x in (tip, back, wball, wheel, cx, rx, ry)]
    bm.normal_update()
    push_out(bm, bvw, lambda c: p["min_gap"])        # колодка своя, но стопа внутри обязана поместиться
    # отворот наружу и вниз
    for side, sx in (("Left", 1), ("Right", -1)):
        c = info[side][0]
        for step in (0, 1):
            edges = [e for e in bm.edges if e.is_boundary and all(x.co.x * sx > 0 and x.co.z > 0.1 for x in e.verts)]
            r = bmesh.ops.extrude_edge_only(bm, edges=edges)
            for g in r["geom"]:
                if isinstance(g, bmesh.types.BMVert):
                    d = g.co - c; d.z = 0; d.normalize()
                    if step == 0:
                        g.co = g.co + d * p["cuff_out"] + Vector((0, 0, p["cuff_up"]))
                    else:
                        g.co = g.co + d * p["cuff_flare"] - Vector((0, 0, p["cuff_up"] + p["cuff_down"]))
                elif isinstance(g, bmesh.types.BMFace):
                    g[lay] = 1
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.normal_update()
    me = bpy.data.meshes.new(NAME); bm.to_mesh(me); bm.free()
    o = replace_obj(NAME, me)

    def axis_pt(cc):
        side = "Left" if cc.x > 0 else "Right"
        a = leg_axis(side, min(max(cc.z, ankle), top)); a.z = cc.z
        if cc.z < p["shaft_from"]:      # в стопе ось идёт вдоль стопы
            a.y = min(max(cc.y, bh(side + "ToeBase").y - 0.03), bh(side + "Foot").y); a.z = max(cc.z, 0.035)
        return a
    flip_outward(me, axis_pt)
    smart_uv(o)
    attach(o, NAME + "_Mat")
    n = weights_from_body(o)
    return {"tris": tris(o), "groups": n, "top": round(top, 3), "shaft_r": round(info["Left"][1], 3), "dims": DIMS}


def paint():
    pal = {k: lin(v) for k, v in P["pal"].items()}
    ankle = (bh("LeftFoot").z + bh("RightFoot").z) / 2; knee = (bh("LeftLeg").z + bh("RightLeg").z) / 2
    top = ankle + P["top_frac"] * (knee - ankle)
    S0 = P["sole"]

    def col(Pp, N, M):
        c = np.tile(pal["leather"], (len(Pp), 1))
        side = np.where(Pp[:, 0] > 0, 1, -1)
        lx = Pp[:, 0] - np.where(side > 0, bh("LeftFoot").x, bh("RightFoot").x)
        c[M == 1] = pal["cuff"]
        c[M == 2] = pal["sole"]
        c[(M == 2) & (N[:, 2] > 0.5)] = pal["welt"]                         # верх ранта светлый (концепт)
        up = M == 0
        toe_y = np.where(side > 0, bh("LeftToeBase").y, bh("RightToeBase").y)
        cap = up & (np.abs(Pp[:, 1] - (toe_y - 0.012)) < 0.0035) & (Pp[:, 2] < S0 + P["toe_box"] + 0.01)
        c[cap] = pal["seam"]                                                  # шов накладки носка
        front = up & (N[:, 1] < -0.3) & (Pp[:, 2] > S0 + P["toe_box"] - 0.005) & (Pp[:, 2] < top - 0.004) & (np.abs(lx) < 0.022)
        k = 38.0
        cross = (np.abs(((Pp[:, 2] * k + lx * k * 1.8) % 1) - 0.5) > 0.39) | (np.abs(((Pp[:, 2] * k - lx * k * 1.8) % 1) - 0.5) > 0.39)
        c[front & cross] = pal["lace"]                                        # шнуровка крест-накрест
        c[front & (np.abs(np.abs(lx) - 0.02) < 0.0025)] = pal["seam"]          # края планки
        heel = up & (N[:, 1] > 0.6) & (Pp[:, 2] < S0 + 0.06)
        c[heel] = c[heel] * 0.88                                              # задник
        toe = up & (N[:, 2] > 0.35) & (Pp[:, 2] < S0 + P["toe_box"] + 0.01)
        c[toe] = c[toe] * 1.12                                                # потёртый верх носка
        return c
    return paint_item(bpy.data.objects[NAME], col, 512, 51, TEX_DIR, ao_exclude=("Heroine_Body",))


res = build()
if TEX_DIR:
    res["texture"] = paint()
bpy.ops.wm.save_mainfile()
report("BOOTS", res)
